"""掃描版 PDF / 圖片的 OCR（Tesseract）。

策略：逐頁檢查 PDF 有沒有文字層，只有「幾乎沒有文字」的頁面才渲染成圖片送 OCR，
所以一般 PDF 不受影響、混合型 PDF（部分頁面是掃描）也只辨識需要的頁面。

語言：預設自動偵測——拿第一張要辨識的頁面，分別用繁中／簡中／日文／英文模型辨識，
選平均信心分數最高者，整份文件再用「該語言＋英文」辨識。
實測選錯語言時正確率會掉到 0～60%，而四種語言一起開又慢一倍且較不準，所以採用偵測。
"""
from __future__ import annotations

import functools
import os
import re
import shutil
import subprocess
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from errors import DocError

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp", ".gif"}
DEFAULT_LANG = os.environ.get("DOCKSHIFT_OCR_LANG", "auto")
MAX_PAGES = int(os.environ.get("DOCKSHIFT_OCR_MAX_PAGES", "500"))
MIN_CHARS = 25   # 一頁的文字層少於這麼多個非空白字元，就當作掃描頁
DPI = 300        # Tesseract 建議 300 dpi
# 版面分析模式：4＝單欄、字級不一（預設，最不會打亂字句順序）；3＝全自動（多欄排版用）
PSM = os.environ.get("DOCKSHIFT_OCR_PSM", "4")
WORKERS = max(1, min(os.cpu_count() or 2, 8))

# 介面上提供的語言選項（代碼 → 顯示名稱）
LANG_LABELS = {
    "auto": "自動偵測",
    "chi_tra+eng": "繁體中文＋英文",
    "chi_sim+eng": "簡體中文＋英文",
    "jpn+eng": "日文＋英文",
    "eng": "英文",
}
_DETECT_CANDIDATES = ("chi_tra", "chi_sim", "jpn", "eng")

# pdfium 本身不是執行緒安全的；網頁服務會同時處理多個請求，所有 pdfium 操作都要上鎖
_PDFIUM_LOCK = threading.Lock()

# 中日文字元：CJK 標點、平假名、片假名、漢字、相容漢字、全形字元
_CJK = r"　-〿぀-ヿ㐀-鿿豈-﫿＀-￯"
# Tesseract 常在中日文字之間插入空白，要拿掉
RE_CJK_SPACE = re.compile(rf"(?<=[{_CJK}]) +(?=[{_CJK}])")
# 中日文後面的半形逗號/分號/冒號改成全形
RE_CJK_PUNCT = re.compile(rf"(?<=[{_CJK}])\s*([,;:])\s*")
_FULL = {",": "，", ";": "；", ":": "："}


@dataclass
class OcrInfo:
    pages: int = 0                                      # 總頁數
    ocr_pages: list[int] = field(default_factory=list)  # 有做 OCR 的頁碼（從 1 起算）
    lang: str = ""                                      # 實際使用的語言


def available() -> bool:
    return shutil.which("tesseract") is not None


@functools.cache
def installed_langs() -> frozenset[str]:
    if not available():
        return frozenset()
    out = subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True).stdout
    return frozenset(l.strip() for l in out.splitlines()[1:] if l.strip() and l.strip() != "osd")


def lang_choices() -> dict[str, str]:
    """只列出已安裝語言包的選項。"""
    have = installed_langs()
    return {k: v for k, v in LANG_LABELS.items()
            if k == "auto" or all(p in have for p in k.split("+"))}


def validate_lang(lang: str) -> str:
    """接受 auto 或 tesseract 語言代碼（可用 + 串接），不合法就丟 DocError。"""
    lang = (lang or "auto").strip()
    if lang == "auto":
        return lang
    have = installed_langs()
    parts = lang.split("+")
    if not all(re.fullmatch(r"[a-z_]{3,16}", p) for p in parts):
        raise DocError("lang_format", lang=lang)
    missing = [p for p in parts if p not in have]
    if missing:
        raise DocError("lang_missing", missing=", ".join(missing), installed=", ".join(sorted(have)))
    return lang


def lang_label(lang: str) -> str:
    return LANG_LABELS.get(lang, lang)


def _clean(text: str) -> str:
    text = text.replace("\f", "").replace("\r\n", "\n").replace("\r", "\n")
    text = RE_CJK_SPACE.sub("", text)
    text = RE_CJK_PUNCT.sub(lambda m: _FULL[m.group(1)], text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def preprocess(img):
    """灰階 → 解析度不足就放大 → 3x3 中值濾波去掉掃描雜點（300 dpi 下筆畫遠粗於 3px，不會傷到字）。"""
    from PIL import Image, ImageFilter

    img = img.convert("L")
    # 低解析度掃描、截圖：放大到約 A4@300dpi 的尺寸（長邊 3300px），最多 3 倍；實測 200dpi 掃描放大後錯字明顯減少
    k = min(3.0, 3300 / max(img.size))
    if k > 1.15:
        img = img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS)
    return img.filter(ImageFilter.MedianFilter(3))


def _tesseract(path: Path, lang: str, *extra: str) -> str:
    r = subprocess.run(
        ["tesseract", str(path), "stdout", "-l", lang, "--psm", PSM,
         "-c", "preserve_interword_spaces=1", *extra],
        capture_output=True, text=True, timeout=600,
        # 平行處理多頁時，每個 tesseract 只用一個執行緒，避免互搶 CPU
        env={**os.environ, "OMP_THREAD_LIMIT": "1"},
    )
    if r.returncode != 0:
        raise DocError("ocr_failed", detail=r.stderr.strip()[-300:])
    return r.stdout


def ocr_image(path: Path, lang: str) -> str:
    return _clean(_tesseract(path, lang))


def _mean_conf(path: Path, lang: str) -> float:
    """以 tsv 輸出計算單字平均信心分數（0–100）。"""
    rows = [l.split("\t") for l in _tesseract(path, lang, "tsv").splitlines()[1:]]
    confs = [float(r[10]) for r in rows if len(r) > 11 and r[11].strip() and float(r[10]) >= 0]
    return sum(confs) / len(confs) if confs else 0.0


def detect_lang(path: Path) -> str:
    """四種語言各辨識一次，選平均信心最高者（四個 tesseract 平行跑，約 1 秒）。"""
    cands = [l for l in _DETECT_CANDIDATES if l in installed_langs()]
    if not cands:
        raise DocError("no_ocr_langs")
    with ThreadPoolExecutor(len(cands)) as ex:
        scores = dict(zip(cands, ex.map(lambda l: _mean_conf(path, l), cands)))
    best = max(scores, key=scores.get)
    return best if best == "eng" or "eng" not in cands else f"{best}+eng"


def _prepared(img, tmpdir: str, tag: str) -> Path:
    path = Path(tmpdir) / f"{tag}.png"
    preprocess(img).save(path)
    return path


def _ocr_pil(img, lang: str, tmpdir: str, tag: str) -> str:
    path = _prepared(img, tmpdir, tag)
    try:
        return ocr_image(path, lang)
    finally:
        path.unlink(missing_ok=True)  # 辨識完就刪，避免暫存區被大量頁面塞滿


def _resolve_lang(lang: str, sample_img, tmpdir: str) -> str:
    lang = validate_lang(lang)
    if lang != "auto":
        return lang
    path = _prepared(sample_img, tmpdir, "detect")
    try:
        return detect_lang(path)
    finally:
        path.unlink(missing_ok=True)


def _visible_chars(text: str) -> int:
    return len(re.sub(r"\s", "", text))


def _render(src: Path, i: int):
    import pypdfium2 as pdfium

    with _PDFIUM_LOCK:
        pdf = pdfium.PdfDocument(str(src))
        try:
            page = pdf[i]
            img = page.render(scale=DPI / 72, grayscale=True).to_pil()
            page.close()
        finally:
            pdf.close()
    return img


def pdf_to_text(src: Path, mode: str = "auto", lang: str = DEFAULT_LANG) -> tuple[str | None, OcrInfo]:
    """mode: auto（只辨識沒有文字層的頁面）/ always（每頁都辨識）。
    回傳 (文字, 資訊)；auto 模式下若每頁都有文字層，文字為 None，交給 markitdown 處理。"""
    import pypdfium2 as pdfium

    info = OcrInfo()
    with _PDFIUM_LOCK:
        pdf = pdfium.PdfDocument(str(src))
        try:
            info.pages = len(pdf)
            texts = []
            for i in range(info.pages):
                page = pdf[i]
                tp = page.get_textpage()
                texts.append(tp.get_text_bounded())
                tp.close(); page.close()
        finally:
            pdf.close()

    need = [mode == "always" or _visible_chars(t) < MIN_CHARS for t in texts]
    idxs = [i for i, n in enumerate(need) if n]
    if not idxs:
        return None, info
    if len(idxs) > MAX_PAGES:
        raise DocError("too_many_pages", pages=len(idxs), max=MAX_PAGES)

    results: dict[int, str] = {}
    with tempfile.TemporaryDirectory() as tmp:
        first = _render(src, idxs[0])
        info.lang = _resolve_lang(lang, first, tmp)

        def work(i: int) -> tuple[int, str]:
            img = first if i == idxs[0] else _render(src, i)
            return i, _ocr_pil(img, info.lang, tmp, f"p{i + 1:04d}")

        with ThreadPoolExecutor(WORKERS) as ex:
            for i, text in ex.map(work, idxs):
                results[i] = text

    info.ocr_pages = [i + 1 for i in idxs]
    parts = []
    for i in range(info.pages):
        body = results[i] if need[i] else _pdfminer_page(src, i, texts[i])
        parts.append(f"## [P{i + 1}]\n{body}" if info.pages > 1 else body)
    return "\n\n".join(parts) + "\n", info


def _pdfminer_page(src: Path, i: int, fallback: str) -> str:
    """有文字層的頁面用 pdfminer 取文字（會保留段落空行，pdfium 不會）。"""
    try:
        from pdfminer.high_level import extract_text

        return extract_text(str(src), page_numbers=[i]).strip()
    except Exception:
        return fallback.replace("\r\n", "\n").strip()


def image_to_text(src: Path, lang: str = DEFAULT_LANG) -> tuple[str, str]:
    """回傳 (文字, 實際使用的語言)。"""
    from PIL import Image, ImageOps

    with Image.open(src) as im, tempfile.TemporaryDirectory() as tmp:
        frames = getattr(im, "n_frames", 1)  # 多頁 TIFF / GIF
        parts = []
        used = ""
        for n in range(frames):
            im.seek(n)
            frame = ImageOps.exif_transpose(im) if frames == 1 else im.copy()  # 手機照片的旋轉資訊
            if not used:
                used = _resolve_lang(lang, frame, tmp)
            text = _ocr_pil(frame, used, tmp, f"f{n}")
            parts.append(f"## [P{n + 1}]\n{text}" if frames > 1 else text)
        return "\n\n".join(parts) + "\n", used
