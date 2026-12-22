"""音訊／影片／圖片格式互轉。

- 音訊、影片用 ffmpeg；圖片用 Pillow（加上 HEIC、JPEG XL、SVG、相機 RAW 外掛）
- 以「工作」方式執行：上傳後立即回傳工作 ID，前端輪詢進度，完成後下載
- 檔案放在 /tmp（Docker volume），下載後或逾時自動清除
"""
from __future__ import annotations

import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from errors import DocError, classify

ROOT = Path(tempfile.gettempdir()) / "dockshift-media"
TTL = int(os.environ.get("DOCKSHIFT_MEDIA_TTL", "7200"))           # 完成的檔案保留幾秒
WORKERS = int(os.environ.get("DOCKSHIFT_MEDIA_WORKERS", "2"))      # 同時轉幾個影音檔
THREADS = str(max(1, (os.cpu_count() or 4) // WORKERS))

# ---------------- 格式表 ----------------
# 每個輸出格式：id → (副檔名, 顯示名稱, 說明鍵, 是否無損)
AUDIO_OUT = {
    "mp3":  (".mp3",  "MP3",  "mp3", False),
    "m4a":  (".m4a",  "M4A (AAC)", "m4a", False),
    "aac":  (".aac",  "AAC",  "aac", False),
    "wav":  (".wav",  "WAV",  "wav", True),
    "flac": (".flac", "FLAC", "flac", True),
    "alac": (".m4a",  "ALAC (Apple Lossless)", "alac", True),
    "ogg":  (".ogg",  "OGG (Vorbis)", "ogg", False),
    "opus": (".opus", "Opus", "opus", False),
    "aiff": (".aiff", "AIFF", "aiff", True),
    "wma":  (".wma",  "WMA",  "wma", False),
    "ac3":  (".ac3",  "AC3 (Dolby Digital)", "ac3", False),
}
VIDEO_OUT = {
    "mp4":      (".mp4",  "MP4 (H.264)", "mp4", False),
    "mp4-hevc": (".mp4",  "MP4 (H.265 / HEVC)", "hevc", False),
    "mp4-av1":  (".mp4",  "MP4 (AV1)", "av1", False),
    "webm":     (".webm", "WebM (VP9)", "webm", False),
    "webm-av1": (".webm", "WebM (AV1)", "av1", False),
    "mov":      (".mov",  "MOV (H.264)", "mov", False),
    "mov-prores": (".mov", "MOV (ProRes 422)", "prores", False),
    "mkv":      (".mkv",  "MKV (H.264)", "mkv", False),
    "avi":      (".avi",  "AVI (MPEG-4)", "avi", False),
    "wmv":      (".wmv",  "WMV", "wmv", False),
    "gif":      (".gif",  "GIF", "gif", False),
    "webp":     (".webp", "WebP（動畫）", "webpanim", False),
}
IMAGE_OUT = {
    "jpg":  (".jpg",  "JPG", "jpg", False),
    "png":  (".png",  "PNG", "png", True),
    "webp": (".webp", "WebP", "webp", False),
    "avif": (".avif", "AVIF", "avif", False),
    "heic": (".heic", "HEIC", "heic", False),
    "jxl":  (".jxl",  "JPEG XL", "jxl", False),
    "gif":  (".gif",  "GIF", "gif", True),
    "bmp":  (".bmp",  "BMP", "bmp", True),
    "tiff": (".tiff", "TIFF", "tiff", True),
    "ico":  (".ico",  "ICO", "ico", True),
    "pdf":  (".pdf",  "PDF", "pdf", False),
}
OUTPUTS = {"audio": AUDIO_OUT, "video": VIDEO_OUT, "image": IMAGE_OUT}

AUDIO_IN = {".mp3", ".m4a", ".aac", ".wav", ".flac", ".alac", ".ogg", ".oga", ".opus", ".aiff", ".aif", ".wma",
            ".ac3", ".eac3", ".amr", ".ape", ".wv", ".mka", ".caf", ".mid", ".au", ".dts", ".m4b", ".3ga", ".weba",
            # 影片也可以只取聲音
            ".mp4", ".mov", ".mkv", ".webm", ".avi", ".wmv", ".flv", ".m4v", ".3gp", ".mts", ".m2ts", ".ts", ".mpg",
            ".mpeg", ".vob", ".ogv"}
VIDEO_IN = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".wmv", ".flv", ".m4v", ".3gp", ".3g2", ".mts", ".m2ts",
            ".ts", ".mpg", ".mpeg", ".vob", ".ogv", ".f4v", ".asf", ".rm", ".rmvb", ".mxf", ".dv", ".gif", ".webp",
            ".apng"}
RAW_EXTS = {".dng", ".cr2", ".cr3", ".nef", ".arw", ".raf", ".orf", ".rw2", ".pef", ".srw", ".nrw", ".3fr", ".iiq"}
IMAGE_IN = {".jpg", ".jpeg", ".jfif", ".png", ".apng", ".webp", ".avif", ".heic", ".heif", ".jxl", ".gif", ".bmp",
            ".dib", ".tif", ".tiff", ".ico", ".icns", ".svg", ".svgz", ".psd", ".tga", ".ppm", ".pgm", ".pbm",
            ".pnm", ".dds", ".pcx", ".qoi", ".jp2", ".j2k", ".sgi", ".xbm", ".eps"} | RAW_EXTS
INPUTS = {"audio": AUDIO_IN, "video": VIDEO_IN, "image": IMAGE_IN}


def formats() -> dict:
    out = {}
    for kind, table in OUTPUTS.items():
        out[kind] = {"inputs": sorted(INPUTS[kind]),
                     "outputs": [{"id": k, "ext": v[0], "label": v[1], "key": v[2], "lossless": v[3]}
                                 for k, v in table.items()]}
    out["ffmpeg"] = shutil.which("ffmpeg") is not None
    return out


# ---------------- 工作佇列 ----------------
@dataclass
class Job:
    id: str
    kind: str
    target: str
    opts: dict
    src: Path
    name: str                       # 原始檔名
    status: str = "queued"          # queued / running / done / error / canceled
    progress: float = 0.0
    out: Path | None = None
    error: dict | None = None
    created: float = field(default_factory=time.time)
    finished: float = 0.0
    proc: subprocess.Popen | None = None

    def public(self) -> dict:
        d = {"id": self.id, "status": self.status, "progress": round(self.progress, 3), "name": self.name,
             "src_size": self.src.stat().st_size if self.src.exists() else 0}
        if self.out and self.out.exists():
            d.update(out_name=self.out.name, out_size=self.out.stat().st_size)
        if self.error:
            d["error"] = self.error
        return d


_jobs: dict[str, Job] = {}
_lock = threading.Lock()
_av_pool = ThreadPoolExecutor(WORKERS, thread_name_prefix="ffmpeg")
_img_pool = ThreadPoolExecutor(max(2, os.cpu_count() or 2), thread_name_prefix="image")


def _out_name(name: str, ext: str) -> str:
    stem = Path(name).stem or "file"
    return f"{stem}{ext}"


def submit(kind: str, target: str, opts: dict, upload_path: Path, name: str) -> Job:
    if kind not in OUTPUTS:
        raise DocError("bad_param", name="kind")
    if target not in OUTPUTS[kind]:
        raise DocError("bad_param", name="target")
    ext = Path(name).suffix.lower()
    if ext not in INPUTS[kind]:
        raise DocError("unsupported_format", ext=ext or "(none)")
    if kind == "audio":  # 時間格式先檢查，錯了立刻回報
        _seconds(opts.get("trim_start")); _seconds(opts.get("trim_end"))
    jid = uuid.uuid4().hex
    folder = ROOT / jid
    folder.mkdir(parents=True)
    src = folder / ("in" + ext)
    shutil.move(str(upload_path), src)
    job = Job(jid, kind, target, opts, src, name)
    with _lock:
        _jobs[jid] = job
    (_img_pool if kind == "image" else _av_pool).submit(_run, job)
    return job


def get(jid: str) -> Job:
    with _lock:
        job = _jobs.get(jid)
    if not job:
        raise DocError("job_not_found")
    return job


def cancel(jid: str) -> None:
    job = get(jid)
    job.status = "canceled" if job.status in {"queued", "running"} else job.status
    if job.proc and job.proc.poll() is None:
        job.proc.kill()
    _remove(job)


def _remove(job: Job) -> None:
    with _lock:
        _jobs.pop(job.id, None)
    shutil.rmtree(job.src.parent, ignore_errors=True)


def _run(job: Job) -> None:
    if job.status == "canceled":
        return
    job.status = "running"
    out = job.src.parent / "out" / _out_name(job.name, OUTPUTS[job.kind][job.target][0])
    out.parent.mkdir()
    try:
        if job.kind == "image":
            convert_image(job.src, out, job.target, job.opts)
        else:
            _ffmpeg(job, out)
        if job.status == "canceled":
            return
        job.out, job.progress, job.status = out, 1.0, "done"
    except Exception as e:  # noqa: BLE001
        if job.status != "canceled":
            job.status, job.error = "error", classify(e).to_dict()
    finally:
        job.finished = time.time()


def zip_jobs(ids: list[str]) -> Path:
    """把多個完成的工作打包成 ZIP（影音本身已壓縮，用 STORED 比較快）。"""
    jobs = [j for j in (get(i) for i in ids) if j.status == "done" and j.out]
    if not jobs:
        raise DocError("job_not_found")
    ROOT.mkdir(parents=True, exist_ok=True)
    path = ROOT / f"zip-{uuid.uuid4().hex}.zip"
    used: set[str] = set()
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED, allowZip64=True) as zf:
        for j in jobs:
            n, i = j.out.name, 1
            while n in used:  # 檔名重複時加上編號
                n = f"{j.out.stem} ({i}){j.out.suffix}"; i += 1
            used.add(n)
            zf.write(j.out, n)
    return path


def _janitor() -> None:
    while True:
        time.sleep(300)
        now = time.time()
        with _lock:
            old = [j for j in _jobs.values() if j.finished and now - j.finished > TTL]
        for j in old:
            _remove(j)
        for z in ROOT.glob("zip-*.zip"):
            if now - z.stat().st_mtime > 600:
                z.unlink(missing_ok=True)


def startup() -> None:
    shutil.rmtree(ROOT, ignore_errors=True)  # 重啟後舊工作已無效
    ROOT.mkdir(parents=True, exist_ok=True)
    threading.Thread(target=_janitor, daemon=True).start()


# ---------------- ffmpeg ----------------
def _probe(src: Path) -> dict:
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(src)],
                           capture_output=True, text=True, timeout=60)
        return json.loads(r.stdout or "{}")
    except (subprocess.TimeoutExpired, json.JSONDecodeError):
        return {}


_QUALITY = {  # 品質 high / medium / small → 各編碼器的參數
    "libx264": {"high": 18, "medium": 23, "small": 28},
    "libx265": {"high": 20, "medium": 26, "small": 30},
    "libvpx-vp9": {"high": 28, "medium": 33, "small": 39},
    "libsvtav1": {"high": 24, "medium": 32, "small": 40},
    "mpeg4": {"high": 2, "medium": 4, "small": 7},
    "wmv2": {"high": 2, "medium": 5, "small": 9},
}


def _scale_filter(res: str, codec_even: bool) -> str | None:
    """解析度：keep 或 2160/1440/1080/720/480/360（指較短邊，直式影片也適用）；不放大。"""
    if res and res != "keep" and res.isdigit():
        h = int(res)
        return (f"scale='if(gte(iw,ih),-2,min(iw,{h}))':'if(gte(iw,ih),min(ih,{h}),-2)'"
                if codec_even else f"scale='if(gte(iw,ih),-1,min(iw,{h}))':'if(gte(iw,ih),min(ih,{h}),-1)'")
    return "scale=trunc(iw/2)*2:trunc(ih/2)*2" if codec_even else None


def _audio_args(target: str, o: dict) -> list[str]:
    br = o.get("bitrate", "auto")
    br = f"{int(br)}k" if str(br).isdigit() else None
    a = {
        "mp3": ["-c:a", "libmp3lame"] + (["-b:a", br] if br else ["-q:a", "2"]),
        "m4a": ["-c:a", "aac", "-b:a", br or "192k", "-movflags", "+faststart"],
        "aac": ["-c:a", "aac", "-b:a", br or "192k", "-f", "adts"],
        "wav": ["-c:a", "pcm_s16le"],
        "flac": ["-c:a", "flac", "-compression_level", "8"],
        "alac": ["-c:a", "alac"],
        "ogg": ["-c:a", "libvorbis"] + (["-b:a", br] if br else ["-q:a", "6"]),
        "opus": ["-c:a", "libopus", "-b:a", br or "128k"],
        "aiff": ["-c:a", "pcm_s16be"],
        "wma": ["-c:a", "wmav2", "-b:a", br or "192k"],
        "ac3": ["-c:a", "ac3", "-b:a", br or "448k"],
    }[target]
    if o.get("sample_rate", "keep") not in ("keep", "", None):
        a += ["-ar", str(int(o["sample_rate"]))]
    if o.get("channels", "keep") in ("1", "2", 1, 2):
        a += ["-ac", str(o["channels"])]
    return a


def _video_args(target: str, o: dict, has_audio: bool) -> tuple[list[str], list[str]]:
    """回傳（影像濾鏡, 編碼參數）。"""
    q = o.get("quality", "medium") if o.get("quality") in ("high", "medium", "small") else "medium"
    fps = o.get("fps", "keep")
    fps_f = [f"fps={int(fps)}"] if str(fps).isdigit() else []
    keep_audio = has_audio and o.get("audio", "keep") != "remove"

    if target in ("gif", "webp"):  # 動畫：預設 12 fps、寬 480（不放大）
        res = o.get("resolution", "keep")
        width = {"2160": 1280, "1440": 960, "1080": 800, "720": 640, "480": 480, "360": 360}.get(str(res), 480)
        f = [f"fps={int(fps) if str(fps).isdigit() else 12}", f"scale='min(iw,{width})':-1:flags=lanczos"]
        if target == "gif":
            f.append("split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4")
            return f, ["-loop", "0", "-an"]
        return f, ["-c:v", "libwebp_anim", "-q:v", {"high": "80", "medium": "65", "small": "45"}[q],
                   "-loop", "0", "-an"]

    vcodec, acodec, extra = {
        "mp4": ("libx264", ["-c:a", "aac", "-b:a", "160k"], ["-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]),
        "mp4-hevc": ("libx265", ["-c:a", "aac", "-b:a", "160k"], ["-preset", "fast", "-pix_fmt", "yuv420p", "-tag:v", "hvc1", "-movflags", "+faststart", "-x265-params", "log-level=error"]),
        "mp4-av1": ("libsvtav1", ["-c:a", "aac", "-b:a", "160k"], ["-preset", "8", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]),
        "webm": ("libvpx-vp9", ["-c:a", "libopus", "-b:a", "128k"], ["-b:v", "0", "-deadline", "good", "-cpu-used", "4", "-row-mt", "1", "-pix_fmt", "yuv420p"]),
        "webm-av1": ("libsvtav1", ["-c:a", "libopus", "-b:a", "128k"], ["-preset", "8", "-pix_fmt", "yuv420p"]),
        "mov": ("libx264", ["-c:a", "aac", "-b:a", "160k"], ["-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]),
        "mov-prores": ("prores_ks", ["-c:a", "pcm_s16le"], ["-profile:v", "2", "-pix_fmt", "yuv422p10le"]),
        "mkv": ("libx264", ["-c:a", "aac", "-b:a", "160k"], ["-preset", "medium", "-pix_fmt", "yuv420p"]),
        "avi": ("mpeg4", ["-c:a", "libmp3lame", "-b:a", "192k"], ["-vtag", "xvid", "-pix_fmt", "yuv420p"]),
        "wmv": ("wmv2", ["-c:a", "wmav2", "-b:a", "192k"], ["-pix_fmt", "yuv420p"]),
    }[target]
    args = ["-c:v", vcodec] + extra
    qv = _QUALITY.get(vcodec, {}).get(q)
    if vcodec in ("libx264", "libx265", "libvpx-vp9", "libsvtav1"):
        args += ["-crf", str(qv)]
    elif vcodec in ("mpeg4", "wmv2"):
        args += ["-q:v", str(qv)]
    args += acodec if keep_audio else ["-an"]
    filters = fps_f + [f for f in [_scale_filter(o.get("resolution", "keep"), True)] if f]
    return filters, args


def _seconds(v) -> float:
    """「1:23」「01:02:03」「83.5」都可以；不合法或負數當 0。"""
    if v in (None, ""):
        return 0.0
    try:
        total = 0.0
        for part in str(v).strip().split(":"):
            total = total * 60 + float(part)
        return max(0.0, total)
    except ValueError:
        raise DocError("bad_time", value=str(v)[:20])


def _clock(sec: float) -> str:
    sec = int(round(sec))
    return f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}" if sec >= 3600 else f"{sec // 60}:{sec % 60:02d}"


def _ffmpeg(job: Job, out: Path) -> None:
    info = _probe(job.src)
    streams = info.get("streams", [])
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    has_video = any(s.get("codec_type") == "video" and s.get("disposition", {}).get("attached_pic") != 1
                    for s in streams)
    try:
        duration = float(info.get("format", {}).get("duration") or 0)
    except ValueError:
        duration = 0.0
    if not streams:
        raise DocError("corrupt_file")

    cmd = ["ffmpeg", "-hide_banner", "-nostdin", "-y", "-loglevel", "error", "-threads", THREADS]
    o = job.opts
    if job.kind == "audio":
        if not has_audio:
            raise DocError("no_audio_stream")
        # 剪掉開頭／結尾（秒）：-ss 放在 -i 前面快速跳轉，-t 指定保留長度
        start, cut_end = _seconds(o.get("trim_start")), _seconds(o.get("trim_end"))
        keep = duration - start - cut_end if duration else 0
        if (start or cut_end) and duration and keep < 0.5:
            raise DocError("trim_too_long", duration=_clock(duration))
        if start:
            cmd += ["-ss", f"{start:.3f}"]
        cmd += ["-i", str(job.src)]
        if cut_end and keep:
            cmd += ["-t", f"{keep:.3f}"]
        if start or cut_end:
            duration = keep or max(0.0, duration - start)
        af = []
        if o.get("fade") and duration:  # 剪接處淡入淡出，避免突然開始／結束的爆音
            f = min(2.0, duration / 4)
            af += [f"afade=t=in:st=0:d={f:.2f}", f"afade=t=out:st={max(0.0, duration - f):.3f}:d={f:.2f}"]
        if o.get("normalize"):
            af.append("loudnorm=I=-16:TP=-1.5:LRA=11")
        cmd += ["-map", "0:a:0", "-vn", "-map_metadata", "0"] + (["-af", ",".join(af)] if af else [])
        cmd += _audio_args(job.target, o)
    else:
        cmd += ["-i", str(job.src)]
        if not has_video:
            raise DocError("no_video_stream")
        filters, args = _video_args(job.target, o, has_audio)
        cmd += ["-map", "0:v:0"] + (["-map", "0:a:0"] if has_audio and "-an" not in args else [])
        cmd += ["-map_metadata", "0"]
        if filters:
            cmd += ["-vf", ",".join(filters)]
        cmd += args
    cmd += ["-progress", "pipe:1", "-nostats", str(out)]

    job.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    for line in job.proc.stdout:
        m = re.match(r"out_time_us=(\d+)", line)
        if m and duration > 0:
            job.progress = min(0.99, int(m.group(1)) / 1e6 / duration)
    err = job.proc.stderr.read()
    if job.proc.wait() != 0 and job.status != "canceled":
        raise DocError("media_failed", detail=(err.strip().splitlines() or ["ffmpeg"])[-1][:200])


# ---------------- 圖片 ----------------
_plugins_loaded = False


def _load_plugins() -> None:
    global _plugins_loaded
    if _plugins_loaded:
        return
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
    except ImportError:
        pass
    try:
        import pillow_jxl  # noqa: F401  註冊 JPEG XL
    except ImportError:
        pass
    _plugins_loaded = True


def _open_image(src: Path, target_long: int | None):
    from PIL import Image

    ext = src.suffix.lower()
    if ext in {".svg", ".svgz"}:
        import cairosvg

        # 向量圖：沒有指定尺寸時以 2 倍輸出，避免太小
        kw = {"output_width": target_long} if target_long else {"scale": 2}
        return Image.open(io.BytesIO(cairosvg.svg2png(url=str(src), **kw)))
    if ext in RAW_EXTS:
        import rawpy

        with rawpy.imread(str(src)) as raw:
            return Image.fromarray(raw.postprocess(use_camera_wb=True))
    return Image.open(src)


def convert_image(src: Path, out: Path, target: str, o: dict) -> None:
    from PIL import Image, ImageOps, ImageSequence

    _load_plugins()
    quality = max(1, min(100, int(o.get("quality") or 85)))
    long_side = int(o["max_size"]) if str(o.get("max_size", "")).isdigit() else None
    strip = bool(o.get("strip_meta"))
    try:
        im = _open_image(src, long_side)
    except ImportError as e:
        raise DocError("media_failed", detail=str(e))

    icc = im.info.get("icc_profile")
    animated = getattr(im, "is_animated", False) and target in {"gif", "webp", "png", "avif", "pdf", "tiff"}

    def prep(frame):
        frame = ImageOps.exif_transpose(frame) if not animated else frame  # 依 EXIF 方向轉正
        if long_side and max(frame.size) > long_side:
            frame = frame.copy()
            frame.thumbnail((long_side, long_side), Image.LANCZOS)
        if target in {"jpg", "bmp", "pdf"} or (target == "ico" and frame.mode not in {"RGBA", "RGB"}):
            if frame.mode in {"RGBA", "LA", "P", "PA"} and target != "ico":
                frame = frame.convert("RGBA")
                bg = Image.new("RGB", frame.size, (255, 255, 255))  # 透明處填白
                bg.paste(frame, mask=frame.split()[-1])
                frame = bg
            elif frame.mode not in {"RGB", "L"} and target != "ico":
                frame = frame.convert("RGB")
        if frame.mode in {"I;16", "I", "F"} and target not in {"png", "tiff"}:
            frame = ImageOps.autocontrast(frame.convert("I")).convert("L") if frame.mode != "L" else frame
        if frame.mode == "CMYK" and target not in {"jpg", "tiff", "pdf"}:
            frame = frame.convert("RGB")
        if target in {"webp", "avif", "heic", "jxl"} and frame.mode not in {"RGB", "RGBA", "L"}:
            frame = frame.convert("RGBA" if frame.mode in {"LA", "PA", "P", "RGBa"} and (
                "A" in frame.mode or "transparency" in frame.info) else "RGB")
        if frame.mode not in {"RGB", "RGBA", "L", "LA", "P", "1", "CMYK", "I;16"}:
            frame = frame.convert("RGBA" if "A" in frame.mode or "transparency" in frame.info else "RGB")
        return frame

    frames = [prep(f.copy()) for f in ImageSequence.Iterator(im)] if animated else [prep(im)]
    first = frames[0]
    exif = None
    if not strip:  # 轉正之後才處理：方向標記改回「正常」，避免看圖軟體再轉一次
        ex = im.getexif()
        if len(ex):
            if ex.get(0x0112, 1) != 1:
                ex[0x0112] = 1
            exif = ex.tobytes()
    kw: dict = {}
    if exif and target in {"jpg", "webp", "png", "avif", "heic", "jxl", "tiff"}:
        kw["exif"] = exif
    if icc and not strip and target in {"jpg", "png", "webp", "avif", "heic", "tiff", "jxl"}:
        kw["icc_profile"] = icc
    if animated and len(frames) > 1:
        kw.update(save_all=True, append_images=frames[1:], loop=im.info.get("loop", 0),
                  duration=[f.info.get("duration", im.info.get("duration", 100)) for f in ImageSequence.Iterator(im)])

    fmt = {"jpg": "JPEG", "png": "PNG", "webp": "WEBP", "avif": "AVIF", "heic": "HEIF", "jxl": "JXL", "gif": "GIF",
           "bmp": "BMP", "tiff": "TIFF", "ico": "ICO", "pdf": "PDF"}[target]
    if target == "jpg":
        if first.mode not in {"RGB", "L", "CMYK"}:
            first = first.convert("RGB")
        kw.update(quality=quality, optimize=True, progressive=True, subsampling=0 if quality >= 90 else 2)
    elif target == "webp":
        kw.update(quality=quality, method=5, lossless=bool(o.get("lossless")))
    elif target in {"avif", "heic"}:
        kw.update(quality=quality)
    elif target == "jxl":
        kw.update(quality=quality, lossless=bool(o.get("lossless")))
    elif target == "png":
        kw.update(optimize=not animated)
    elif target == "tiff":
        kw.update(compression="tiff_lzw" if first.mode != "CMYK" else "tiff_adobe_deflate")
    elif target == "gif":
        if not animated:
            first = first.convert("RGBA").quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG)
        kw.update(optimize=True)
    elif target == "ico":
        first = first.convert("RGBA")
        w, h = first.size
        if w != h:  # ICO 需要正方形：置中放進透明方框
            s = max(w, h)
            sq = Image.new("RGBA", (s, s), (0, 0, 0, 0))
            sq.paste(first, ((s - w) // 2, (s - h) // 2))
            first = sq
        kw["sizes"] = [(n, n) for n in (16, 24, 32, 48, 64, 128, 256) if n <= max(first.size)] or [first.size]
    elif target == "pdf":
        kw.update(resolution=150.0)
    first.save(out, fmt, **kw)
