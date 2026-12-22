FROM python:3.12-slim

# 舊版 .doc / .ppt / .odt 需要 LibreOffice；不需要可用 --build-arg WITH_LIBREOFFICE=false 縮小映像
ARG WITH_LIBREOFFICE=true
RUN if [ "$WITH_LIBREOFFICE" = "true" ]; then \
      apt-get update && \
      apt-get install -y --no-install-recommends \
        libreoffice-writer-nogui libreoffice-impress-nogui libreoffice-calc-nogui && \
      rm -rf /var/lib/apt/lists/*; \
    fi

# 掃描版 PDF / 圖片的 OCR：英文、繁中、簡中、日文。要其他語言就加套件，例如 tesseract-ocr-kor（韓文），
# 再用 --ocr-lang kor+eng 或網頁 API 的 ocr_lang 指定（自動偵測只在英、繁、簡、日之間挑選）
RUN apt-get update && \
    apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng \
      tesseract-ocr-chi-tra tesseract-ocr-chi-sim tesseract-ocr-jpn \
      # 音訊／影片轉檔（ffprobe 也在裡面）；SVG 轉圖片需要 cairo
      ffmpeg libcairo2 && \
    rm -rf /var/lib/apt/lists/*

ENV PIP_NO_CACHE_DIR=1 \
    DOCKSHIFT_OCR_LANG=auto \
    DOCKSHIFT_OCR_PSM=4 \
    PYTHONUNBUFFERED=1 \
    TIKTOKEN_CACHE_DIR=/opt/tiktoken

COPY requirements.txt /tmp/requirements.txt
RUN pip install -r /tmp/requirements.txt \
 # 先下載 tokenizer 編碼檔，之後容器離線也能計算 token
 && python -c "import tiktoken; tiktoken.get_encoding('cl100k_base')"

# 錄音轉文字：Whisper 模型放在 Docker volume（/opt/whisper），不打包進映像，
# 重新建置時不必重新下載。第一次使用前執行：docker compose run --rm setup
ENV DOCKSHIFT_WHISPER_MODEL=large-v3-turbo \
    DOCKSHIFT_WHISPER_DIR=/opt/whisper

# 網頁圖示：Font Awesome Free（固定版本），建置時下載進映像，執行時不需連網
ARG FA_VERSION=6.5.2
RUN python - <<EOF
import urllib.request, pathlib
base = "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/${FA_VERSION}"
root = pathlib.Path("/opt/vendor/fontawesome")
files = ["css/all.min.css"] + [f"webfonts/{n}.{ext}" for n in
         ("fa-solid-900", "fa-regular-400", "fa-brands-400", "fa-v4compatibility") for ext in ("woff2", "ttf")]
for f in files:
    dst = root / f
    dst.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(f"{base}/{f}", timeout=60) as r:
        dst.write_bytes(r.read())
print("Font Awesome", "${FA_VERSION}", len(files), "files")
EOF
ENV DOCKSHIFT_VENDOR_DIR=/opt/vendor

COPY app/ /app/
RUN printf '#!/bin/sh\nexec python /app/convert.py "$@"\n' > /usr/local/bin/dockshift \
 && chmod +x /usr/local/bin/dockshift \
 && useradd -m -u 1000 dockshift \
 && mkdir -p /opt/whisper && chown dockshift:dockshift /opt/whisper
USER dockshift
ENV HOME=/home/dockshift

WORKDIR /data
EXPOSE 8765
# 預設是命令列模式（dockshift.sh 用）；網頁服務在 docker-compose.yml 以 entrypoint 覆寫
ENTRYPOINT ["dockshift"]
CMD ["/data/input", "-o", "/data/output"]
