#!/usr/bin/env python3
"""DockShift: 將 PDF / PPT / Word / Excel / HTML 等文件批次轉成精簡的 Markdown，
方便提供給 AI 並節省 token。

用法（容器內）:
    dockshift /data/input -o /data/output
    dockshift /data/input -o /data/output --merge   # 另外合併成單一檔案
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from markitdown import MarkItDown

import audio
import ocr
from errors import DocError, classify

try:
    import tiktoken

    _ENC = tiktoken.get_encoding("cl100k_base")
except Exception:  # 離線或未安裝時退回粗估
    _ENC = None

# markitdown 原生支援的格式
NATIVE_EXTS = {
    ".pdf", ".docx", ".pptx", ".xlsx", ".xls", ".csv", ".html", ".htm",
    ".txt", ".md", ".json", ".xml", ".epub", ".ipynb", ".msg", ".rtf",
}
# 舊版 Office 格式：先用 LibreOffice 轉成新版再處理
LEGACY_MAP = {".doc": "docx", ".ppt": "pptx", ".odt": "docx", ".odp": "pptx", ".ods": "xlsx"}
# 圖片只能靠 OCR 取文字
SUPPORTED = NATIVE_EXTS | set(LEGACY_MAP) | ocr.IMAGE_EXTS | audio.AUDIO_EXTS
OCR_MODES = ("auto", "always", "off")

CACHE_NAME = ".dockshift-cache.json"


def count_tokens(text: str) -> int:
    """估算 token 數（cl100k，僅供比較；各家 AI 的實際值會略有差異）。"""
    if _ENC is not None:
        return len(_ENC.encode(text, disallowed_special=()))
    return max(1, len(text) // 3)


# ---------------------------------------------------------------- 精簡處理

RE_DATA_IMG = re.compile(r"!\[[^\]]*\]\(data:[^)]*\)")
RE_IMG = re.compile(r"!\[([^\]]*)\]\([^)]*\)")
RE_SLIDE = re.compile(r"<!--\s*Slide number:\s*(\d+)\s*-->")
RE_HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
RE_PAGE_NUM = re.compile(
    r"^\s*(?:-?\s*\d{1,4}\s*-?|page\s*\d+(\s*(of|/)\s*\d+)?|第\s*\d+\s*頁(\s*/?\s*共\s*\d+\s*頁)?|\d+\s*/\s*\d+)\s*$",
    re.I,
)
RE_TABLE_SEP = re.compile(r"^\|(\s*:?-+:?\s*\|)+\s*$")
RE_MULTI_SPACE = re.compile(r"[ \t　]{2,}")
# \u542b\u65e5\u6587\u5047\u540d\uff08\u3040-\u30ff\uff09\uff0c\u65e5\u6587 PDF \u7684\u786c\u65b7\u884c\u4e5f\u80fd\u63a5\u56de
RE_CJK_END = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uff0c\uff1b\uff1a\u3001]$")
RE_CJK_START = re.compile(r"^[\u3040-\u30ff\u3400-\u9fff]")


def _join_cjk_breaks(lines: list[str]) -> list[str]:
    """PDF 常把中文句子硬斷行：前一行以中文結尾、下一行以中文開頭時接回。
    標題、表格、引用不會被接，也不會接到它們後面。"""
    out: list[str] = []
    for line in lines:
        prev = out[-1] if out else ""
        if (prev and not prev.lstrip().startswith(("#", "|", ">"))
                and RE_CJK_END.search(prev) and RE_CJK_START.match(line)):
            out[-1] = prev + line
        else:
            out.append(line)
    return out


def _compact_table_line(line: str) -> str:
    if RE_TABLE_SEP.match(line):
        n = line.count("|") - 1
        return "|" + "---|" * n
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    # 把 NaN / None 這類空值清掉（Excel 轉出常見）
    cells = ["" if c in {"nan", "NaN", "None", "Unnamed"} or c.startswith("Unnamed:") else c for c in cells]
    return "| " + " | ".join(cells) + " |"


def _drop_repeated_lines(lines: list[str], min_repeat: int) -> list[str]:
    """移除重複出現的頁首/頁尾（短行、非標題、非表格、出現次數 >= min_repeat）。"""
    counts = Counter(
        l.strip() for l in lines
        if l.strip() and len(l.strip()) <= 80 and not l.lstrip().startswith(("#", "|", "-", "*"))
    )
    noisy = {t for t, c in counts.items() if c >= min_repeat}
    if not noisy:
        return lines
    return [l for l in lines if l.strip() not in noisy]


def slim(md: str, *, keep_images: bool = False, repeat_threshold: int = 4,
         join_cjk_lines: bool = True) -> str:
    md = md.replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ").replace("\u3000", " ")

    # 圖片：base64 一律移除；一般圖片只保留替代文字
    md = RE_DATA_IMG.sub("", md)
    if not keep_images:
        md = RE_IMG.sub(lambda m: f"[圖:{m.group(1)}]" if m.group(1).strip() else "", md)

    # 投影片編號改成短標記，其餘 HTML 註解移除
    md = RE_SLIDE.sub(lambda m: f"\n## [S{m.group(1)}]", md)
    md = RE_HTML_COMMENT.sub("", md)

    out: list[str] = []
    for line in md.split("\n"):
        s = line.rstrip()
        if RE_PAGE_NUM.match(s):
            continue
        if s.lstrip().startswith("|"):
            s = _compact_table_line(s)
            if re.fullmatch(r"\|(\s*\|)+", s.replace(" ", "")) or s.replace(" ", "") in {"||", "|"}:
                continue  # 整列空白的表格列
        else:
            # 保留縮排（清單階層），只壓縮內文多餘空白
            indent = len(s) - len(s.lstrip(" "))
            s = " " * min(indent, 4) + RE_MULTI_SPACE.sub(" ", s.strip())
        out.append(s)

    out = _drop_repeated_lines(out, repeat_threshold)
    if join_cjk_lines:
        out = _join_cjk_breaks(out)
    md = "\n".join(out)

    md = re.sub(r"\n{3,}", "\n\n", md)
    return md.strip() + "\n"


# ---------------------------------------------------------------- 轉檔

def legacy_to_modern(src: Path, workdir: Path) -> Path:
    target = LEGACY_MAP[src.suffix.lower()]
    if not shutil.which("soffice"):
        raise DocError("needs_libreoffice", ext=src.suffix)
    subprocess.run(
        # 每次用獨立的使用者設定檔，避免網頁服務同時轉多個檔案時互相鎖住
        ["soffice", f"-env:UserInstallation=file://{workdir}/lo-profile", "--headless",
         "--convert-to", target, "--outdir", str(workdir), str(src)],
        check=True, capture_output=True, timeout=300,
    )
    out = workdir / f"{src.stem}.{target}"
    if not out.exists():
        raise DocError("office_convert_failed")
    return out


@dataclass
class Result:
    src: Path
    dst: Path | None
    raw_tokens: int = 0
    slim_tokens: int = 0
    status: str = "ok"
    error: str = ""
    ocr_pages: int = 0
    ocr_lang: str = ""
    audio: dict | None = None


def file_hash(p: Path) -> str:
    h = hashlib.sha1()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def to_markdown(md: MarkItDown, src: Path, *, raw: bool = False, keep_images: bool = False,
                repeat_threshold: int = 0, join_cjk: bool = True, header: str = "title",
                ocr_mode: str = "auto", ocr_lang: str = ocr.DEFAULT_LANG,
                asr_lang: str = "auto", timestamps: bool = True, speakers: str = "auto",
                source_url: str | None = None) -> tuple[str, str, dict]:
    """把單一檔案轉成 Markdown，回傳 (原始輸出, 精簡後輸出, OCR／轉錄資訊)。
    asr_lang: 錄音語言 auto / zh-Hant / zh-Hans / en / ja；timestamps: 逐字稿每段加時間戳記。
    header: "title"（# 檔名）/ "comment"（<!-- src -->）/ "none"。
    ocr_mode: "auto"（只辨識沒有文字層的頁面）/ "always"（每頁都辨識）/ "off"。CLI 與網頁服務共用。"""
    ext = src.suffix.lower()
    ocr_info = {"pages": 0, "ocr_pages": [], "lang": "", "audio": None, "title": ""}
    use_ocr = ocr_mode != "off" and ocr.available()

    if ext in audio.AUDIO_EXTS:
        raw_text, ainfo = audio.transcribe(src, asr_lang, timestamps, speakers)
        ocr_info["audio"] = {"language": ainfo.language, "duration": round(ainfo.duration, 1), "model": ainfo.model,
                             "speakers": ainfo.speakers}
    elif ext in ocr.IMAGE_EXTS:
        if not use_ocr:
            raise DocError("image_needs_ocr")
        raw_text, used = ocr.image_to_text(src, ocr_lang)
        ocr_info.update(pages=1, ocr_pages=[1], lang=used)
    else:
        raw_text = None
        if ext == ".pdf" and use_ocr:
            raw_text, info = ocr.pdf_to_text(src, ocr_mode, ocr_lang)
            ocr_info.update(pages=info.pages, ocr_pages=info.ocr_pages, lang=info.lang)
        # 新版 Office 檔其實是 ZIP；不是的話 markitdown 會退回「當純文字讀」，產生一堆亂碼，所以先擋下
        if ext in {".docx", ".pptx", ".xlsx"} and not zipfile.is_zipfile(src):
            raise DocError("corrupt_file")
        if raw_text is None and source_url and ext == ".html":
            # 網頁：帶上原始網址，markitdown 才會套用 YouTube（字幕）、Wikipedia 等專用轉換
            from markitdown import StreamInfo

            with open(src, "rb") as f:
                res = md.convert_stream(f, stream_info=StreamInfo(url=source_url, extension=".html",
                                                                  mimetype="text/html"))
            raw_text = res.text_content or ""
            ocr_info["title"] = (res.title or "").strip()
            raw_text = f"> 來源：{source_url}\n\n{raw_text}"
        if raw_text is None:  # 不是 PDF，或 PDF 每頁都有文字層
            with tempfile.TemporaryDirectory() as tmp:
                real = legacy_to_modern(src, Path(tmp)) if ext in LEGACY_MAP else src
                raw_text = md.convert(str(real)).text_content or ""

    text = raw_text if raw else slim(
        raw_text,
        keep_images=keep_images,
        repeat_threshold=repeat_threshold if repeat_threshold > 0 else 10**9,
        # 只有 PDF 會把句子硬斷行；其他格式的換行是真的段落/條列，不可接
        # OCR 結果同樣會有硬斷行
        join_cjk_lines=(ext == ".pdf" or ext in ocr.IMAGE_EXTS) and join_cjk,
    )
    title = ocr_info["title"] or src.stem
    if header != "none" and not text.startswith(f"# {title}\n"):
        text = f"<!-- src: {source_url or src.name} -->\n{text}" if header == "comment" else f"# {title}\n\n{text}"
    return raw_text, text, ocr_info


def convert_one(md: MarkItDown, src: Path, dst: Path, args) -> Result:
    raw_text, text, info = to_markdown(
        md, src, raw=args.raw, keep_images=args.keep_images,
        repeat_threshold=args.repeat_threshold, join_cjk=not args.no_join_cjk,
        header="none" if args.no_header else ("comment" if args.comment_header else "title"),
        ocr_mode=args.ocr, ocr_lang=args.ocr_lang,
        asr_lang=args.asr_lang, timestamps=not args.no_timestamps, speakers=args.speakers,
    )
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(text, encoding="utf-8")
    return Result(src, dst, count_tokens(raw_text), count_tokens(text),
                  ocr_pages=len(info["ocr_pages"]), ocr_lang=info["lang"], audio=info["audio"])


def collect(inputs: list[Path]) -> list[tuple[Path, Path]]:
    """回傳 (檔案, 相對於輸入根目錄的路徑)。"""
    found = []
    for root in inputs:
        if root.is_file():
            found.append((root, Path(root.name)))
        elif root.is_dir():
            for p in sorted(root.rglob("*")):
                if p.is_file() and p.suffix.lower() in SUPPORTED and not p.name.startswith(("~$", ".")):
                    found.append((p, p.relative_to(root)))
        else:
            print(f"[略過] 找不到 {root}", file=sys.stderr)
    return found


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="dockshift", description="文件批次轉精簡 Markdown")
    ap.add_argument("inputs", nargs="+", type=Path, help="檔案或資料夾")
    ap.add_argument("-o", "--output", type=Path, default=Path("/data/output"))
    ap.add_argument("--merge", action="store_true", help="另外輸出合併檔 _ALL.md")
    ap.add_argument("--force", action="store_true", help="忽略快取，全部重轉")
    ap.add_argument("--raw", action="store_true", help="不做精簡，輸出 markitdown 原始結果")
    ap.add_argument("--keep-images", action="store_true", help="保留圖片連結")
    ap.add_argument("--no-join-cjk", action="store_true", help="不要接回中文斷行")
    ap.add_argument("--no-header", action="store_true", help="不在檔首加上來源標題")
    ap.add_argument("--comment-header", action="store_true", help="來源標記用 HTML 註解而非 # 標題")
    ap.add_argument("--repeat-threshold", type=int, default=0,
                    help="短行重複出現 N 次以上視為頁首/頁尾並刪除（預設 0 = 停用；"
                         "PDF 頁首頁尾很多時可設 5 左右，但可能誤刪每頁重複的內文）")
    ap.add_argument("--ocr", choices=OCR_MODES, default="auto",
                    help="掃描版 PDF 的 OCR：auto＝只辨識沒有文字層的頁面（預設）；"
                         "always＝每頁都辨識（文字層是亂碼時用）；off＝關閉")
    ap.add_argument("--ocr-lang", default=ocr.DEFAULT_LANG,
                    help="OCR 語言：auto（自動偵測，預設）、chi_tra+eng、chi_sim+eng、jpn+eng、eng，"
                         "或任何已安裝的 Tesseract 語言代碼以 + 串接")
    ap.add_argument("--asr-lang", choices=list(audio.ASR_LANGS), default="auto",
                    help="錄音的語言：auto（自動偵測，中文輸出繁體）、zh-Hant、zh-Hans、en、ja")
    ap.add_argument("--no-timestamps", action="store_true", help="逐字稿不加時間戳記（更省 token）")
    ap.add_argument("--speakers", choices=audio.SPEAKER_CHOICES, default="auto",
                    help="區分說話者（Speaker 1、2…）：auto 自動判斷人數、2～6 指定人數、off 關閉")
    args = ap.parse_args(argv)
    if args.ocr != "off" and not ocr.available():
        print("[提醒] 找不到 Tesseract，OCR 停用", file=sys.stderr)
    elif args.ocr != "off":
        try:
            args.ocr_lang = ocr.validate_lang(args.ocr_lang)
        except DocError as e:
            ap.error(str(e))

    files = collect(args.inputs)
    if not files:
        print("沒有找到可轉換的檔案。支援：" + " ".join(sorted(SUPPORTED)))
        return 1

    args.output.mkdir(parents=True, exist_ok=True)
    cache_path = args.output / CACHE_NAME
    cache = {} if args.force or not cache_path.exists() else json.loads(cache_path.read_text())

    md = MarkItDown(enable_plugins=False)
    results: list[Result] = []
    for src, rel in files:
        dst = args.output / rel.parent / (rel.name + ".md")  # 報告.pdf → 報告.pdf.md，避免撞名
        key = str(rel)
        h = f"{file_hash(src)}:{args.ocr}:{args.ocr_lang}:{args.asr_lang}:{args.no_timestamps}:{args.speakers}"  # 換設定要重轉
        if cache.get(key, {}).get("hash") == h and dst.exists():
            c = cache[key]
            results.append(Result(src, dst, c["raw"], c["slim"], "cached"))
            continue
        try:
            r = convert_one(md, src, dst, args)
            cache[key] = {"hash": h, "raw": r.raw_tokens, "slim": r.slim_tokens}
        except Exception as e:  # 單檔失敗不中斷整批
            r = Result(src, None, status="error", error=str(classify(e)))
        results.append(r)
        mark = {"ok": "✓", "error": "✗"}[r.status]
        extra = r.error if r.status == "error" else f"{r.raw_tokens:,} → {r.slim_tokens:,} tokens"
        if r.audio:
            d = int(r.audio["duration"])
            extra += f"（Whisper・{r.audio['language']}・{d // 60}:{d % 60:02d}）"
        if r.ocr_pages:
            extra += f"（OCR {r.ocr_pages} 頁・{ocr.lang_label(r.ocr_lang)}）"
        print(f"{mark} {rel}  {extra}", flush=True)

    cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1))

    ok = [r for r in results if r.status != "error"]
    if args.merge and ok:
        parts = [r.dst.read_text(encoding="utf-8") for r in ok]
        merged = "\n\n---\n\n".join(p.strip() for p in parts) + "\n"
        (args.output / "_ALL.md").write_text(merged, encoding="utf-8")
        print(f"→ 合併檔 _ALL.md（{count_tokens(merged):,} tokens）")

    raw_sum = sum(r.raw_tokens for r in ok)
    slim_sum = sum(r.slim_tokens for r in ok)
    cached = sum(r.status == "cached" for r in results)
    errors = [r for r in results if r.status == "error"]
    saved = (1 - slim_sum / raw_sum) * 100 if raw_sum else 0
    print("\n" + "─" * 48)
    print(f"檔案：{len(ok)} 成功（{cached} 沿用快取），{len(errors)} 失敗")
    print(f"Token：原始 {raw_sum:,} → 精簡後 {slim_sum:,}（省下約 {saved:.1f}%）")
    print("註：token 以 cl100k 估算，僅供比較，各家 AI 的實際計數會略有差異。")
    return 2 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
