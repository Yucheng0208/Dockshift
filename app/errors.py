"""統一的錯誤代碼。

網頁 API 回傳 {"code", "params", "error"}：前端依 code + params 用介面語言組出訊息；
error 是繁體中文的預設訊息，給命令列與沒有翻譯的情況使用。
"""
from __future__ import annotations

import subprocess

# 代碼 → (HTTP 狀態碼, 繁中預設訊息範本)
CODES: dict[str, tuple[int, str]] = {
    "unsupported_format":    (415, "不支援 {ext} 格式"),
    "bad_param":             (400, "參數 {name} 的值不正確"),
    "upload_missing":        (400, "沒有收到檔案"),
    "lang_format":           (400, "語言代碼格式錯誤：{lang}"),
    "lang_missing":          (400, "未安裝語言包：{missing}（已安裝：{installed}）"),
    "too_large":             (413, "檔案超過 {max} MB 上限"),
    "needs_libreoffice":     (422, "{ext} 格式需要 LibreOffice，但映像建置時沒有安裝"),
    "office_convert_failed": (422, "LibreOffice 無法轉換這個檔案，檔案可能已損壞或有密碼保護"),
    "image_needs_ocr":       (422, "圖片檔需要 OCR，但 OCR 已關閉或未安裝"),
    "ocr_failed":            (422, "OCR 辨識失敗：{detail}"),
    "no_ocr_langs":          (422, "沒有可用的 OCR 語言包"),
    "too_many_pages":        (422, "需要 OCR 的頁數 {pages} 超過上限 {max}"),
    "corrupt_file":          (422, "無法讀取檔案，檔案可能已損壞、有密碼保護，或副檔名與內容不符"),
    "timeout":               (422, "處理逾時，檔案可能太大或太複雜"),
    "asr_unavailable":       (422, "Whisper 模型尚未下載，請先執行 docker compose run --rm setup"),
    "no_speech":             (422, "錄音中沒有偵測到語音"),
    "url_invalid":           (400, "網址格式不正確，請輸入 http:// 或 https:// 開頭的連結"),
    "url_fetch_failed":      (422, "無法下載這個連結：{detail}"),
    "job_not_found":         (404, "找不到這個轉檔工作，可能已過期或已刪除"),
    "no_audio_stream":       (422, "這個檔案裡沒有聲音"),
    "no_video_stream":       (422, "這個檔案裡沒有影像"),
    "media_failed":          (422, "轉檔失敗：{detail}"),
    "trim_too_long":         (422, "剪掉的長度超過音檔長度（{duration}）"),
    "bad_time":              (400, "時間格式不正確：{value}（請用 1:23 或 83 這種寫法）"),
    "conversion_failed":     (422, "轉換失敗：{detail}"),
}


class DocError(Exception):
    def __init__(self, code: str, **params):
        self.code = code
        self.params = {k: str(v) for k, v in params.items()}
        self.status, template = CODES.get(code, CODES["conversion_failed"])
        super().__init__(template.format_map(_Missing(self.params)))

    def to_dict(self) -> dict:
        return {"code": self.code, "params": self.params, "error": str(self)}


class _Missing(dict):
    def __missing__(self, key):
        return "{" + key + "}"


# 讀不了檔案時第三方套件丟出的例外（用類別名稱比對，避免依賴各套件的內部模組路徑）
_CORRUPT = {
    "UnidentifiedImageError",            # Pillow：不是圖片
    "PdfiumError",                       # pypdfium2：PDF 損壞或加密
    "PDFSyntaxError", "PSEOF",           # pdfminer
    "PDFPasswordIncorrect", "PDFEncryptionError",
    "FileConversionException",           # markitdown
    "UnsupportedFormatException",
    "BadZipFile", "PackageNotFoundError",  # docx / pptx / xlsx 不是正確的 Office 檔
    "XLRDError", "InvalidFileException",
    "InvalidDataError",                  # PyAV：不是有效的音訊／影片
}


def classify(e: BaseException) -> DocError:
    """把任何例外轉成 DocError。"""
    if isinstance(e, DocError):
        return e
    if isinstance(e, subprocess.TimeoutExpired):
        return DocError("timeout")
    if isinstance(e, subprocess.CalledProcessError):
        return DocError("office_convert_failed")
    names = {c.__name__ for c in type(e).__mro__}
    if names & _CORRUPT:
        return DocError("corrupt_file")
    detail = f"{type(e).__name__}: {e}".strip()
    return DocError("conversion_failed", detail=detail[:300])
