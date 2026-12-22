"""DockShift 網頁服務：上傳文件 → 回傳精簡 Markdown 與 token 統計。

啟動：uvicorn server:app --host 0.0.0.0 --port 8765
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse
from starlette.background import BackgroundTask
from fastapi.staticfiles import StaticFiles
from markitdown import MarkItDown

import audio
import fetch
import json
import media
import ocr
from convert import OCR_MODES, SUPPORTED, count_tokens, to_markdown
from errors import DocError, classify

# 單檔大小上限（MB）；本機部署預設 0＝不限制
MAX_MB = int(os.environ.get("DOCKSHIFT_MAX_MB", "0"))
STATIC = Path(__file__).parent / "static"

app = FastAPI(title="DockShift", docs_url=None, redoc_url=None)
media.startup()  # 清掉上次留下的轉檔暫存、啟動定期清理


@app.middleware("http")
async def revalidate_static(request, call_next):
    """網頁的 JS／CSS 每次都向伺服器確認（沒變就回 304），更新後不會卡在舊版"""
    resp = await call_next(request)
    p = request.url.path
    if p.startswith("/static/") and not p.startswith("/static/vendor/"):
        resp.headers["Cache-Control"] = "no-cache"
    return resp
# Font Awesome 等前端資源打包在映像內，不依賴外部 CDN（離線可用，也不會向第三方發出請求）
VENDOR = Path(os.environ.get("DOCKSHIFT_VENDOR_DIR", STATIC / "vendor"))
if VENDOR.is_dir():
    app.mount("/static/vendor", StaticFiles(directory=VENDOR), name="vendor")
app.mount("/static", StaticFiles(directory=STATIC), name="static")


# 所有錯誤都回傳 {"code", "params", "error"}；前端依 code 用介面語言顯示
@app.exception_handler(DocError)
async def doc_error_handler(request: Request, e: DocError):
    return JSONResponse(e.to_dict(), status_code=e.status)


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, e: RequestValidationError):
    fields = {str(err.get("loc", ["", ""])[-1]) for err in e.errors()}
    err = DocError("upload_missing") if "file" in fields else DocError("bad_param", name=", ".join(sorted(fields)))
    return JSONResponse(err.to_dict(), status_code=err.status)


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-cache"})


@app.get("/favicon.ico", include_in_schema=False)
def favicon():  # 有些瀏覽器不看 <link rel="icon">，直接要根目錄的 favicon.ico
    return FileResponse(Path(__file__).parent / "static" / "favicon.ico")


@app.get("/healthz")
def healthz():
    return {"ok": True}


@app.get("/api/formats")
def formats():
    return {"formats": sorted(SUPPORTED), "max_mb": MAX_MB,
            "ocr": ocr.available(), "ocr_lang": ocr.DEFAULT_LANG, "ocr_langs": ocr.lang_choices(),
            "asr": audio.available(), "asr_model": audio.MODEL, "asr_langs": list(audio.ASR_LANGS),
            "diarization": audio.diarization_ready(),
            "audio_formats": sorted(audio.AUDIO_EXTS)}


def _convert(path: Path, keep_images: bool, repeat_threshold: int, header: str, ocr_mode: str,
             ocr_lang: str, asr_lang: str, timestamps: bool, speakers: str, url: str = ""):
    if url:  # 先把網址內容下載到同一個暫存資料夾
        path = fetch.download(url, path, SUPPORTED)
    md = MarkItDown(enable_plugins=False)  # 每個請求各自建立，避免多執行緒共用狀態
    raw_text, text, info = to_markdown(
        md, path, keep_images=keep_images, repeat_threshold=repeat_threshold, header=header,
        ocr_mode=ocr_mode, ocr_lang=ocr_lang, asr_lang=asr_lang, timestamps=timestamps, speakers=speakers,
        source_url=url or None,
    )
    name = path.name
    if info.get("title"):
        name = fetch._safe_name(info["title"]) + path.suffix
    return {"name": name, "size": path.stat().st_size, "raw_tokens": count_tokens(raw_text), "tokens": count_tokens(text), "markdown": text,
            "pages": info["pages"], "ocr_pages": info["ocr_pages"],
            "ocr_lang": info["lang"], "ocr_lang_label": ocr.lang_label(info["lang"]) if info["lang"] else "",
            "audio": info["audio"]}


@app.post("/api/convert")
async def convert(
    file: UploadFile | None = File(None),
    url: str = Form(""),
    keep_images: bool = Form(False),
    repeat_threshold: int = Form(0),
    header: str = Form("title"),
    ocr_mode: str = Form("auto"),
    ocr_lang: str = Form(ocr.DEFAULT_LANG),
    asr_lang: str = Form("auto"),
    timestamps: bool = Form(True),
    speakers: str = Form("auto"),
):
    url = url.strip()
    if not file and not url:
        raise DocError("upload_missing")
    if url:
        name = fetch.validate(url)
    else:
        name = Path(file.filename or "upload").name  # 去掉路徑，只留檔名
        ext = Path(name).suffix.lower()
        if ext not in SUPPORTED:
            raise DocError("unsupported_format", ext=ext or "(none)")
    if header not in {"title", "comment", "none"}:
        raise DocError("bad_param", name="header")
    if speakers not in audio.SPEAKER_CHOICES:
        raise DocError("bad_param", name="speakers")
    if asr_lang not in audio.ASR_LANGS:
        raise DocError("bad_param", name="asr_lang")
    if ocr_mode not in OCR_MODES:
        raise DocError("bad_param", name="ocr_mode")
    if ocr_mode != "off" and ocr.available():
        ocr_lang = ocr.validate_lang(ocr_lang)

    with tempfile.TemporaryDirectory() as tmp:
        if url:
            dst = Path(tmp)  # _convert 會把網址下載到這個資料夾
        else:
            dst = Path(tmp) / name
            size = 0
            with dst.open("wb") as f:
                while chunk := await file.read(1 << 20):
                    size += len(chunk)
                    if MAX_MB > 0 and size > MAX_MB * 1024 * 1024:
                        raise DocError("too_large", max=MAX_MB)
                    f.write(chunk)
        try:
            result = await run_in_threadpool(_convert, dst, keep_images, repeat_threshold, header, ocr_mode, ocr_lang,
                                           asr_lang, timestamps, speakers, url)
        except Exception as e:
            err = classify(e)
            return JSONResponse({"name": name, **err.to_dict()}, status_code=err.status)

    return result


# ---------------- 音訊／影片／圖片轉檔 ----------------
@app.get("/api/media/formats")
def media_formats():
    return media.formats()


@app.post("/api/media/jobs")
async def media_submit(
    file: UploadFile | None = File(None),
    kind: str = Form(...),
    target: str = Form(...),
    options: str = Form("{}"),
):
    if not file:
        raise DocError("upload_missing")
    try:
        opts = json.loads(options or "{}")
        assert isinstance(opts, dict)
    except (ValueError, AssertionError):
        raise DocError("bad_param", name="options")
    name = Path(file.filename or "upload").name
    media.ROOT.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=media.ROOT, prefix="up-")
    size = 0
    try:
        with os.fdopen(fd, "wb") as f:
            while chunk := await file.read(1 << 20):
                size += len(chunk)
                if MAX_MB > 0 and size > MAX_MB * 1024 * 1024:
                    raise DocError("too_large", max=MAX_MB)
                f.write(chunk)
        job = media.submit(kind, target, opts, Path(tmp), name)
    finally:
        Path(tmp).unlink(missing_ok=True)
    return job.public()


@app.get("/api/media/jobs/{jid}")
def media_status(jid: str):
    return media.get(jid).public()


@app.get("/api/media/jobs/{jid}/file")
def media_file(jid: str):
    job = media.get(jid)
    if job.status != "done" or not job.out:
        raise DocError("job_not_found")
    return FileResponse(job.out, filename=job.out.name)


@app.delete("/api/media/jobs/{jid}")
def media_delete(jid: str):
    media.cancel(jid)
    return {"ok": True}


@app.get("/api/media/zip")
def media_zip(ids: str):
    path = media.zip_jobs([i for i in ids.split(",") if i][:500])
    return FileResponse(path, filename="DockShift.zip", media_type="application/zip",
                        background=BackgroundTask(path.unlink, missing_ok=True))
