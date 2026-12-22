"""錄音／影片轉文字（faster-whisper，在本機 CPU 執行）。

- 模型放在 Docker volume（DOCKSHIFT_WHISPER_DIR），用 `docker compose run --rm setup` 下載一次，之後離線可用
- 語言自動偵測（或手動指定）；中文先給「繁體＋標點」提示，再用 OpenCC 轉成臺灣用語的繁體
- 依停頓分段，每段開頭可加時間戳記，方便回頭對照錄音
"""
from __future__ import annotations

import os
import threading
from dataclasses import dataclass
from pathlib import Path

from errors import DocError

AUDIO_EXTS = {".mp3", ".m4a", ".wav", ".flac", ".ogg", ".oga", ".opus", ".aac", ".wma", ".amr",
              ".webm", ".mp4", ".mov", ".mkv", ".m4v", ".avi"}
MODEL = os.environ.get("DOCKSHIFT_WHISPER_MODEL", "large-v3-turbo")
MODEL_DIR = os.environ.get("DOCKSHIFT_WHISPER_DIR", "/opt/whisper")
# 自動偵測到中文時要輸出繁體（hant）還是簡體（hans）
ZH_SCRIPT = os.environ.get("DOCKSHIFT_ZH_SCRIPT", "hant")

# 介面選項 → (Whisper 語言代碼, 中文字形)
ASR_LANGS = {
    "auto": (None, None),
    "zh-Hant": ("zh", "hant"),
    "zh-Hans": ("zh", "hans"),
    "en": ("en", None),
    "ja": ("ja", None),
}
# 提示詞：讓 Whisper 輸出標點符號、偏向指定字形
_PROMPTS = {
    "hant": "以下是一段會議錄音的逐字稿，使用繁體中文，並加上標點符號。",
    "hans": "以下是一段会议录音的逐字稿，使用简体中文，并加上标点符号。",
    "ja": "以下は会議の録音の書き起こしです。句読点を付けてください。",
}
PARA_GAP = 1.2      # 停頓超過幾秒就分段
PARA_MAX = 300      # 一段最多約幾個字元

_model = None
_model_lock = threading.Lock()
# 轉錄是吃滿 CPU 的工作，一次只跑一個，避免多個請求互搶反而更慢
_run_lock = threading.Lock()


@dataclass
class AsrInfo:
    language: str = ""   # 偵測或指定的語言（zh / en / ja …）
    duration: float = 0.0
    model: str = MODEL
    speakers: int = 0    # 辨識出的說話者人數（0 = 沒有區分）


def available() -> bool:
    try:
        import faster_whisper  # noqa: F401
    except ImportError:
        return False
    return model_ready()


def model_ready() -> bool:
    """模型檔已下載到 volume 裡。"""
    return any(Path(MODEL_DIR).glob("models--*/snapshots/*/model.bin"))


def _get_model():
    global _model
    with _model_lock:
        if _model is None:
            from faster_whisper import WhisperModel

            _model = WhisperModel(MODEL, device="cpu", compute_type="int8", cpu_threads=os.cpu_count() or 4,
                                  download_root=MODEL_DIR, local_files_only=True)
        return _model


def _ts(sec: float) -> str:
    sec = int(sec)
    h, m, s = sec // 3600, sec % 3600 // 60, sec % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def decode(src: Path):
    """用 PyAV 解碼成 16 kHz 單聲道 float32。
    不用 faster_whisper.decode_audio：它呼叫的 av.open(metadata_errors=…) 在新版 PyAV 已移除。"""
    import av
    import numpy as np

    resampler = av.AudioResampler(format="s16", layout="mono", rate=16000)
    chunks = []
    with av.open(str(src), mode="r") as container:
        if not container.streams.audio:
            raise DocError("no_speech")  # 例如沒有聲音的影片
        stream = container.streams.audio[0]
        for frame in container.decode(stream):
            chunks.extend(f.to_ndarray() for f in resampler.resample(frame))
        chunks.extend(f.to_ndarray() for f in resampler.resample(None))
    if not chunks:
        return np.zeros(0, dtype=np.float32)
    return np.concatenate(chunks, axis=1).reshape(-1).astype(np.float32) / 32768.0


_FW = str.maketrans({",": "，", "?": "？", "!": "！", ":": "：", ";": "；"})
_CJK = r"[぀-ヿ㐀-鿿]"


def _fullwidth_punct(text: str) -> str:
    """中文句子裡的半形標點改全形（Whisper 常輸出半形逗號）；英文句子、時間戳記、數字不動。"""
    import re

    text = re.sub(rf"(?<={_CJK})\.(?!\d)", "。", text)
    return re.sub(rf"(?<={_CJK})[,?!:;]|[,?!:;](?={_CJK})", lambda m: m.group().translate(_FW), text)


def _convert_script(text: str, script: str | None) -> str:
    if not script:
        return text
    import opencc

    return opencc.OpenCC("s2twp" if script == "hant" else "t2s").convert(text)


def _join(parts: list[str]) -> str:
    """接起逐字稿片段：中日文之間不加空白，英文（或中英交界的英文側）加空白。"""
    out = ""
    for p in parts:
        p = p.strip()
        if not p:
            continue
        if out and (out[-1].isascii() and out[-1] not in "([" or p[0].isascii() and p[0].isalnum()):
            out += " "
        out += p
    return out


def _guess_lang(text: str) -> str:
    """依文字判斷這段是哪種語言（中英夾雜時用來標示）。"""
    import re

    kana = len(re.findall(r"[぀-ヿ]", text))
    han = len(re.findall(r"[㐀-鿿]", text))
    latin = len(re.findall(r"[A-Za-z]", text))
    if kana > 2:
        return "ja"
    return "zh" if han * 2 >= latin else "en"


# ---------------- 說話者辨識（sherpa-onnx：pyannote 分段 + 3D-Speaker 聲紋，離線執行） ----------------
DIAR_DIR = Path(MODEL_DIR) / "diarization"
_SEG_MODEL = DIAR_DIR / "sherpa-onnx-pyannote-segmentation-3-0" / "model.onnx"
_EMB_MODEL = DIAR_DIR / "embedding.onnx"
DIAR_THRESHOLD = float(os.environ.get("DOCKSHIFT_SPEAKER_THRESHOLD", "0.5"))  # 越小越容易分成更多人
SPEAKER_CHOICES = ["off", "auto", "2", "3", "4", "5", "6"]


def diarization_ready() -> bool:
    try:
        import sherpa_onnx  # noqa: F401
    except ImportError:
        return False
    return _SEG_MODEL.is_file() and _EMB_MODEL.is_file()


def _diarize(audio, num_speakers: int = 0) -> list[tuple[float, float, int]]:
    import sherpa_onnx

    n = os.cpu_count() or 4
    cfg = sherpa_onnx.OfflineSpeakerDiarizationConfig(
        segmentation=sherpa_onnx.OfflineSpeakerSegmentationModelConfig(
            pyannote=sherpa_onnx.OfflineSpeakerSegmentationPyannoteModelConfig(model=str(_SEG_MODEL)), num_threads=n),
        embedding=sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=str(_EMB_MODEL), num_threads=n),
        clustering=sherpa_onnx.FastClusteringConfig(num_clusters=num_speakers or -1, threshold=DIAR_THRESHOLD),
        min_duration_on=0.3, min_duration_off=0.5,
    )
    sd = sherpa_onnx.OfflineSpeakerDiarization(cfg)
    return [(r.start, r.end, r.speaker) for r in sd.process(audio).sort_by_start_time()]


def _speaker_at(turns, start: float, end: float) -> int | None:
    """這個字和哪位說話者的時段重疊最多；沒有重疊就找最近的。"""
    best, best_ov = None, 0.0
    for s, e, spk in turns:
        if s > end:
            break
        ov = min(e, end) - max(s, start)
        if ov > best_ov:
            best, best_ov = spk, ov
    if best is None and turns:
        mid = (start + end) / 2
        best = min(turns, key=lambda t: min(abs(t[0] - mid), abs(t[1] - mid)))[2]
    return best


_SENT_END = tuple("。？！，、；：.?!,;:")


def _snap_speaker_changes(pieces, look_back: float = 2.5):
    """字的時間戳記常比說話者分段早一點，換人點會落在句子中間（下一位的前幾個字被算給上一位）。
    往回找最近的標點或停頓，把換人點移到那裡。"""
    pieces = list(pieces)
    for i in range(1, len(pieces)):
        if pieces[i][2] == pieces[i - 1][2]:
            continue
        new_spk = pieces[i][2]
        j = i - 1
        while j >= 0 and pieces[i][0] - pieces[j][0] <= look_back and pieces[j][2] == pieces[i - 1][2]:
            pause = pieces[j + 1][0] - pieces[j][1] >= 0.3
            if pieces[j][3].strip().endswith(_SENT_END) or pause:
                if j + 1 < i:
                    for k in range(j + 1, i):
                        s, e, _, w = pieces[k]
                        pieces[k] = (s, e, new_spk, w)
                break
            j -= 1
    return pieces


def transcribe(src: Path, lang: str = "auto", timestamps: bool = True,
               speakers: str = "auto") -> tuple[str, AsrInfo]:
    """speakers: off / auto（自動判斷人數）/ 2～6（指定人數）。"""
    if lang not in ASR_LANGS:
        raise DocError("bad_param", name="asr_lang")
    if speakers not in SPEAKER_CHOICES:
        raise DocError("bad_param", name="speakers")
    if not available():
        raise DocError("asr_unavailable")
    model = _get_model()
    whisper_lang, script = ASR_LANGS[lang]
    use_diar = speakers != "off" and diarization_ready()
    with _run_lock:
        audio = decode(src)
        if audio.size == 0:
            raise DocError("no_speech")
        if whisper_lang is None:
            # 自動：每段各自偵測語言，中英文自然切換（固定成中文時，英文句子會被漏掉或翻成中文）
            kw = dict(language=None, multilingual=True)
        else:
            kw = dict(language=whisper_lang,
                      initial_prompt=_PROMPTS.get(script) if whisper_lang == "zh" else _PROMPTS.get(whisper_lang))
        segments, info = model.transcribe(audio, vad_filter=True, beam_size=5, word_timestamps=use_diar, **kw)
        segments = list(segments)
        turns = _diarize(audio, int(speakers) if speakers.isdigit() else 0) if use_diar and segments else []
    if whisper_lang is None and info.language == "zh":
        script = ZH_SCRIPT

    # 片段 →（開始時間, 說話者, 文字）
    pieces: list[tuple[float, float, int | None, str]] = []
    if turns and len({t[2] for t in turns}) > 1:
        for seg in segments:
            for w in seg.words or []:
                pieces.append((w.start, w.end, _speaker_at(turns, w.start, w.end), w.word))
        pieces = _snap_speaker_changes(pieces)
    else:
        turns = []
        pieces = [(seg.start, seg.end, None, seg.text) for seg in segments if seg.text.strip()]
    if not pieces:
        raise DocError("no_speech")

    # 換人、停頓太久或太長就分段；說話者依出場順序編為 Speaker 1、2、3…
    paras: list[tuple[float, int | None, str]] = []
    order: dict[int, int] = {}
    buf: list[str] = []
    p_start, p_spk, last_end = 0.0, None, None
    word_mode = bool(turns)

    def flush():
        if buf:
            text = "".join(buf).strip() if word_mode else _join(buf)
            if text:
                paras.append((p_start, p_spk, text))

    for st, en, spk, text in pieces:
        gap = st - last_end if last_end is not None else 0
        new_para = buf and (spk != p_spk or (not word_mode and gap >= PARA_GAP)
                            or len("".join(buf)) >= PARA_MAX and (word_mode and gap >= 0.4 or not word_mode))
        if new_para:
            flush(); buf = []
        if not buf:
            p_start, p_spk = st, spk
        buf.append(text)
        last_end = en
    flush()
    for _, spk, _ in paras:
        if spk is not None and spk not in order:
            order[spk] = len(order) + 1

    lines = []
    for t, spk, text in paras:
        head = f"[{_ts(t)}] " if timestamps else ""
        if spk is not None:
            head += f"**Speaker {order[spk]}:** "
        lines.append(head + text)
    body = "\n\n".join(lines)
    if script or info.language == "zh" or whisper_lang is None:
        body = _fullwidth_punct(_convert_script(body, script))

    # 自動模式下若中英夾雜，語言標成 zh+en
    if whisper_lang is None:
        seen = []
        for _, _, text in paras:
            g = _guess_lang(text)
            if g not in seen:
                seen.append(g)
        language = "+".join(seen) if len(seen) > 1 else (seen[0] if seen else info.language)
    else:
        language = whisper_lang
    meta = f"> 逐字稿（Whisper {MODEL}）· 語言 {language} · 長度 {_ts(info.duration)}"
    if order:
        meta += f" · {len(order)} 位說話者"
    return f"{meta}\n\n{body}\n", AsrInfo(language=language, duration=info.duration, speakers=len(order))


def download(model: str = MODEL, root: str = MODEL_DIR) -> None:
    """下載模型到 volume（docker compose run --rm setup）。"""
    from faster_whisper import WhisperModel

    print(f"下載 Whisper 模型 {model} 到 {root}（約 0.5～3 GB，視模型而定）…", flush=True)
    WhisperModel(model, device="cpu", compute_type="int8", download_root=root)
    download_diarization()
    print("完成", flush=True)


def download_diarization() -> None:
    import tarfile
    import urllib.request

    base = "https://github.com/k2-fsa/sherpa-onnx/releases/download/"
    DIAR_DIR.mkdir(parents=True, exist_ok=True)
    if not _SEG_MODEL.is_file():
        print("下載說話者分段模型…", flush=True)
        tmp = DIAR_DIR / "seg.tar.bz2"
        urllib.request.urlretrieve(base + "speaker-segmentation-models/sherpa-onnx-pyannote-segmentation-3-0.tar.bz2", tmp)
        with tarfile.open(tmp) as tf:
            tf.extractall(DIAR_DIR, filter="data")
        tmp.unlink()
    if not _EMB_MODEL.is_file():
        print("下載聲紋模型…", flush=True)
        urllib.request.urlretrieve(
            base + "speaker-recongition-models/3dspeaker_speech_eres2net_base_sv_zh-cn_3dspeaker_16k.onnx", _EMB_MODEL)


if __name__ == "__main__":
    if model_ready():
        download_diarization()  # Whisper 已下載過，只補說話者模型
        print("完成", flush=True)
    else:
        download()
