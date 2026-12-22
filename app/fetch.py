"""下載網址內容到暫存檔，交給原本的轉換流程處理（網頁、PDF、Office、錄音…都適用）。"""
from __future__ import annotations

import mimetypes
import re
from pathlib import Path
from urllib.parse import unquote, urlparse

from errors import DocError

TIMEOUT = (15, 120)  # 連線、讀取逾時（秒）
UA = "Mozilla/5.0 (compatible; DockShift)"
_MIME_EXT = {
    "text/html": ".html", "application/xhtml+xml": ".html", "text/plain": ".txt", "text/csv": ".csv",
    "text/markdown": ".md", "application/json": ".json", "application/xml": ".xml", "text/xml": ".xml",
    "application/pdf": ".pdf", "audio/mpeg": ".mp3", "audio/mp4": ".m4a", "audio/x-m4a": ".m4a",
    "audio/wav": ".wav", "audio/x-wav": ".wav", "audio/ogg": ".ogg", "audio/webm": ".webm",
    "video/mp4": ".mp4", "video/webm": ".webm", "video/quicktime": ".mov",
    "image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp", "image/gif": ".gif",
}


def validate(url: str) -> str:
    url = url.strip()
    p = urlparse(url)
    if p.scheme not in {"http", "https"} or not p.netloc:
        raise DocError("url_invalid")
    return url


def _safe_name(name: str) -> str:
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", unquote(name)).strip(" .")
    return name[:120] or "page"


def download(url: str, folder: Path, supported: set[str]) -> Path:
    """下載到 folder，依 Content-Disposition／網址／Content-Type 決定副檔名。回傳檔案路徑。"""
    import requests

    url = validate(url)
    try:
        r = requests.get(url, stream=True, timeout=TIMEOUT, headers={"User-Agent": UA}, allow_redirects=True)
        r.raise_for_status()
    except requests.HTTPError as e:
        raise DocError("url_fetch_failed", detail=f"HTTP {e.response.status_code}")
    except requests.RequestException as e:
        raise DocError("url_fetch_failed", detail=type(e).__name__)

    with r:
        ctype = r.headers.get("Content-Type", "").split(";")[0].strip().lower()
        final = urlparse(r.url)
        cd = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^";]+)', r.headers.get("Content-Disposition", ""), re.I)
        name = cd.group(1) if cd else Path(final.path).name
        stem, ext = Path(_safe_name(name)).stem, Path(name).suffix.lower()
        if ext not in supported:  # 網址沒有副檔名（或是 .php 之類），改看 Content-Type
            ext = _MIME_EXT.get(ctype) or mimetypes.guess_extension(ctype) or ""
        if ext in {".htm", ".xhtml"}:
            ext = ".html"
        if ext not in supported:
            raise DocError("unsupported_format", ext=ext or ctype or "(none)")
        if ext == ".html" or not stem or stem == "_":
            stem = _safe_name(final.netloc + final.path.rstrip("/").replace("/", "_"))
        dst = folder / f"{stem}{ext}"
        try:
            with open(dst, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
        except requests.RequestException as e:
            raise DocError("url_fetch_failed", detail=type(e).__name__)
    return dst
