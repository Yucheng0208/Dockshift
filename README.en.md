<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="branding/dockshift-wordmark-dark.png">
    <img src="branding/dockshift-wordmark-light.png" alt="DockShift" width="420">
  </picture>
</p>

<p align="center">
  Turn documents, web pages and recordings into lean Markdown with Docker on your own computer,<br>
  and convert between audio, video and image formats. Your files never leave your machine.
</p>

<p align="center">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white">
  <img alt="License" src="https://img.shields.io/badge/License-MIT-blue">
</p>

<p align="center">
  <a href="README.md">繁體中文</a> ·
  <a href="README.zh-Hans.md">简体中文</a> ·
  <b>English</b> ·
  <a href="README.ja.md">日本語</a>
</p>

---

## Contents

- [Features](#features)
- [Quick start](#quick-start)
- [Documents to Markdown](#documents-to-markdown)
- [OCR for scans](#ocr-for-scans)
- [Recordings to transcripts (Whisper)](#recordings-to-transcripts-whisper)
- [Pasting links](#pasting-links)
- [Audio, video and image conversion](#audio-video-and-image-conversion)
- [Command-line batch mode](#command-line-batch-mode)
- [Configuration (environment variables)](#configuration-environment-variables)
- [Privacy and security](#privacy-and-security)
- [Maintenance commands](#maintenance-commands)
- [Known limitations](#known-limitations)
- [Project structure](#project-structure)
- [License](#license)

## Features

| Tab | What it does |
|---|---|
| **Docs → MD** | PDF, Word, PowerPoint, Excel, web pages, scans → lean Markdown that uses fewer tokens when given to an AI |
| **Transcribe** | Microphone recordings or uploaded audio and video → Markdown transcripts, with mixed Chinese and English, speaker labels and timestamps |
| **Audio** | Convert between MP3, M4A, FLAC, WAV, Opus and more; trim the start or end, fade in and out, normalize volume |
| **Video** | MP4 (H.264 / H.265 / AV1), WebM, MOV, MKV, GIF, animated WebP and more; compress, lower the resolution, remove sound |
| **Images** | JPG, PNG, WebP, AVIF, HEIC, JPEG XL, ICO, PDF and more; supports iPhone photos, SVG and camera RAW |

Also included:

- **OCR** for scanned PDFs and images: English, Traditional Chinese, Simplified Chinese and Japanese, with automatic language detection
- **Paste a URL** directly: web pages, YouTube, and links to files such as PDFs
- Web interface: Apple-style, responsive (phone / tablet / desktop), auto / light / dark themes, four interface languages (繁體中文, 简体中文, English, 日本語)
- All processing happens offline; the web interface binds only to `127.0.0.1`

## Quick start

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/) (or Docker Engine + Compose).

```bash
git clone https://github.com/Yucheng0208/Dockshift.git
```

```bash
cd Dockshift
```

```bash
docker compose up -d --build
```

Open <http://localhost:8765> and drag files in to start converting.

To use **transcription**, download the models first (about 1.7 GB, needed only once; they are stored in a Docker volume, so rebuilding does not download them again):

```bash
docker compose run --rm setup
```

> The first build installs LibreOffice, Tesseract, ffmpeg and more, so it takes a few minutes. If you don't need legacy Office support (`.doc` `.ppt` `.xls`), you can shrink the image with `docker build --build-arg WITH_LIBREOFFICE=false -t dockshift .`.

## Documents to Markdown

### Supported formats

| Type | Extensions |
|---|---|
| Modern Office | `.docx` `.pptx` `.xlsx` |
| Legacy Office / ODF (via LibreOffice) | `.doc` `.ppt` `.xls` `.odt` `.odp` `.ods` |
| Other documents | `.pdf` `.html` `.csv` `.json` `.xml` `.epub` `.ipynb` `.msg` `.rtf` `.txt` |
| Images (via OCR) | `.png` `.jpg` `.jpeg` `.tif` `.tiff` `.bmp` `.webp` `.gif` |
| Audio / video (via Whisper) | `.mp3` `.m4a` `.wav` `.flac` `.ogg` `.opus` `.aac` `.mp4` `.mov` and more |

Conversion is built on Microsoft [markitdown](https://github.com/microsoft/markitdown), followed by a cleanup pass.

### What the cleanup does

- Removes base64 images and HTML comments; keeps only the alt text of images
- Turns PowerPoint slide markers `<!-- Slide number: 3 -->` into `## [S3]`
- Deletes lines that contain only a page number (`- 3 -`, `Page 2 of 5`, `第 3 頁`)
- Compacts extra whitespace in tables, clears Excel's `NaN` / `Unnamed: 0`, and drops empty rows
- Rejoins Chinese sentences broken by hard line breaks in PDFs (PDFs only)
- Merges consecutive blank lines and collapses extra whitespace (including full-width spaces)

Each converted file shows its token count before and after. You can preview, copy or download files one by one, or use **Download All** to get everything in a single `_ALL.md`.

### Using the output with AI

- **AI coding assistants**: put the resulting `.md` files in your project and reference their paths
- **Web-based AI chats**: upload `_ALL.md` or paste the content

## OCR for scans

OCR uses Tesseract, with **English, Traditional Chinese, Simplified Chinese and Japanese** built in.

**The language is detected automatically by default**: the first page that needs OCR is recognized in each of the four languages, the one with the highest confidence is chosen, and the whole document is then recognized with that language + English. Choosing the wrong language drops accuracy to 0–60%, and enabling all four at once is twice as slow and less accurate, hence the detection step. If it gets the language wrong, set it yourself with **OCR Language** in the web interface or `--ocr-lang` on the command line.

| Test | Detected as | Character accuracy |
|---|---|---|
| Traditional Chinese | Traditional Chinese + English | 97.5% |
| Simplified Chinese (image / scanned PDF) | Simplified Chinese + English | 90.4% / 100% |
| Japanese (image / scanned PDF) | Japanese + English | 100% / 100% |
| English | English | 100% |

| Mode | Description |
|---|---|
| **Automatic (default)** | Checks each PDF page for a text layer and runs OCR only on pages with almost no text; mixed PDFs are recognized only where needed |
| **Every Page** | For PDFs that have a text layer but produce garbled text |
| **Off** | No OCR at all (image files will fail to convert) |

Before recognition, low-resolution images are enlarged and noise is removed. Pages are processed in parallel (about 2 seconds per page). Files that went through OCR are labeled, for example "OCR 2/5 pages".

> **OCR always makes some mistakes**, especially with bold headings, handwriting, tables, and blurry or skewed scans. Check important figures against the original.

## Recordings to transcripts (Whisper)

Use the **Transcribe** tab (recordings dropped into the Docs → MD tab are transcribed too, using the settings from this tab). Supports `.mp3` `.m4a` `.wav` `.flac` `.ogg` `.opus` `.aac` `.wma` `.amr`, plus video files `.mp4` `.mov` `.mkv` `.m4v` `.avi` `.webm` (audio only).

- Runs [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (`large-v3-turbo` by default) on your local CPU
- **Natural switching between Chinese and English**: with the language set to Auto, each segment is detected separately, so mixed-language meetings need no manual switching. Chinese is written in **Traditional Chinese (Taiwan)** (OpenCC `s2twp`). You can also fix the language to Chinese (Traditional / Simplified), English or Japanese
- **Speaker identification**: [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) (pyannote segmentation + 3D-Speaker voiceprints) labels `Speaker 1`, `Speaker 2`, and so on. The number of speakers can be detected automatically or set to 2–6; no labels are added when there is only one speaker
- **Timestamps**: paragraphs are split at speaker changes and pauses, each starting with `[mm:ss]`; turn them off to save a few more tokens
- **Microphone recording**: record right in the web page (with pause and discard); transcription starts when you stop
- Transcripts have their own list, where you can preview, copy or download each one, or download them all in one combined Markdown file
- Only one file is transcribed at a time (transcription uses the full CPU) and the rest wait in a queue; measured speed is about 1–1.3× real time
- If the models haven't been downloaded yet, the top of the tab shows the command to run

Sample output (a three-person meeting mixing Chinese and English; the summary line is always written in Chinese):

```markdown
# 週會

> 逐字稿（Whisper large-v3-turbo）· 語言 zh+en · 長度 00:39 · 3 位說話者

[00:00] **Speaker 1:** 大家好，我們開始今天的週會，首先請Daniel報告一下project的進度。

[00:07] **Speaker 2:** Thanks, the backend migration is almost done, we finished about 90% of the API tests last week.

[00:15] **Speaker 1:** 很好，那前端的部分呢？上線日期還是3月15號嗎？

[00:21] **Speaker 3:** 前端還需要兩週，我們遇到一些performance的問題，正在最佳化。
```

## Pasting links

Besides choosing files, you can paste URLs into the Docs → MD tab (several at once is fine; every `http(s)://` link is picked up):

- **Web pages**: the content is fetched and converted to Markdown, named after the page title, with the source URL at the top
- **YouTube**: title, description and captions (when the video has them)
- **File URLs**: PDFs, Office files, images, recordings and so on are downloaded and handled just like uploads
- Pages that require signing in (Google Docs, company intranets, etc.) can't be fetched; download them as files and upload those instead

## Audio, video and image conversion

Drop in files and pick an output format to convert them. Download results one by one or use **Download All (ZIP)**.

| Tab | Output formats | Options |
|---|---|---|
| Audio | MP3, M4A (AAC), AAC, WAV, FLAC, ALAC, OGG (Vorbis), Opus, AIFF, WMA, AC3 | Trim start / end, fade in / out, bitrate, sample rate, channels, volume normalization (EBU R128) |
| Video | MP4 (H.264 / H.265 / AV1), WebM (VP9 / AV1), MOV (H.264 / ProRes 422), MKV, AVI, WMV, GIF, animated WebP | Quality, resolution (4K–360p, only scales down), frame rate, remove sound |
| Images | JPG, PNG, WebP, AVIF, HEIC, JPEG XL, GIF, BMP, TIFF, ICO, PDF | Quality, maximum size, lossless (WebP / JPEG XL), remove EXIF and GPS |

- **Trimming audio**: write times as `0:15`, `1:02:03` or `83.5` (seconds). Trimming the end removes the last few seconds, so it also works for a batch of files of different lengths
- **Input formats**: the Audio tab also accepts videos and extracts their sound; the Images tab supports iPhone HEIC, SVG, PSD and camera RAW (DNG, CR2/CR3, NEF, ARW, RAF, ORF, RW2…)
- **Photo handling**: photos are rotated upright using EXIF orientation; transparent areas become white when converting to JPG / BMP / PDF; GIF, WebP and APNG animations are preserved when the output format supports animation
- **Queue and progress**: up to 2 audio or video conversions run at once; the rest wait in a queue with progress shown
- **Temporary storage**: converted files are **deleted automatically after 2 hours**, and also when the container restarts
- Video conversion is CPU-intensive, and H.265 and AV1 are much slower than H.264; for long videos, try H.264 first

## Command-line batch mode

Convert files or folders anywhere on your computer (the image is built automatically on first run):

```bash
./dockshift.sh ~/Downloads/spec.pdf
```

```bash
./dockshift.sh ~/Documents/project ~/Documents/project_md --merge
```

- Single file → written to `md/` in the same directory
- Folder → written to `<folder>_md/` by default, preserving the subfolder structure
- Output names keep the original extension: `report.pdf` → `report.pdf.md` (so it doesn't clash with `report.docx`)
- Only changed files are converted (the cache is `.dockshift-cache.json` in the output folder)

You can also put files in `input/` and run `docker compose run --rm cli`; the results appear in `output/`.

| Option | Description |
|---|---|
| `--merge` | Also write a combined file, `_ALL.md` |
| `--force` | Ignore the cache and convert everything again |
| `--repeat-threshold 5` | Delete short lines that appear 5 or more times (PDF headers and footers); **may remove body text that appears on every page**, off by default |
| `--keep-images` | Keep image links (only alt text is kept by default) |
| `--raw` | Skip the cleanup and output markitdown's raw result |
| `--no-header` / `--comment-header` | Omit the title at the top of the file / use `<!-- src: filename -->` instead |
| `--no-join-cjk` | Don't rejoin broken Chinese lines from PDFs |
| `--ocr auto\|always\|off` | OCR mode (default `auto`) |
| `--ocr-lang auto` | OCR language: `auto`, `chi_tra+eng`, `chi_sim+eng`, `jpn+eng`, `eng` |
| `--asr-lang auto` | Recording language: `auto`, `zh-Hant`, `zh-Hans`, `en`, `ja` |
| `--speakers auto` | Speaker identification: `auto`, `2`–`6`, `off` |
| `--no-timestamps` | Leave timestamps out of transcripts |

## Configuration (environment variables)

Add these under `web` → `environment:` in `docker-compose.yml`, then run `docker compose up -d`.

| Variable | Default | Description |
|---|---|---|
| `DOCKSHIFT_MAX_MB` | `0` | Maximum size per file (MB); `0` means no limit |
| `DOCKSHIFT_OCR_LANG` | `auto` | Default OCR language. For other languages (Korean, for example), install `tesseract-ocr-kor` in the `Dockerfile`, then set `kor+eng` |
| `DOCKSHIFT_OCR_PSM` | `4` | Page segmentation mode; use `3` for multi-column layouts (newspapers, two-column papers) |
| `DOCKSHIFT_OCR_MAX_PAGES` | `500` | Maximum number of pages to OCR per file |
| `DOCKSHIFT_WHISPER_MODEL` | `large-v3-turbo` | Whisper model; `small` is faster but less accurate. Run `setup` again after changing it |
| `DOCKSHIFT_ZH_SCRIPT` | `hant` | Script used when Chinese is auto-detected: `hant` (Traditional) or `hans` (Simplified) |
| `DOCKSHIFT_SPEAKER_THRESHOLD` | `0.5` | Speaker clustering threshold; raise it if one person is split into two, lower it if different people are merged |
| `DOCKSHIFT_MEDIA_WORKERS` | `2` | Number of simultaneous audio / video conversions |
| `DOCKSHIFT_MEDIA_TTL` | `7200` | How long converted files are kept, in seconds |

## Privacy and security

- Binds only to `127.0.0.1:8765`, so other computers on your network can't connect
- All conversion happens in containers on your computer; only pasted links and the initial model download use the internet
- Uploaded documents are deleted as soon as they are converted; converted audio, video and images are deleted after 2 hours
- Containers run as a non-root user with a read-only file system; command-line mode has no network access at all (`--network none`)
- Font Awesome icons are bundled into the image at build time, so nothing is loaded from external networks at runtime
- Microphone recording needs browser permission and only works on `localhost` or over HTTPS

## Maintenance commands

| Action | Command |
|---|---|
| Check status | `docker compose ps` |
| View logs | `docker compose logs -f web` |
| Stop | `docker compose down` |
| Redeploy after updating the code | `docker compose up -d --build` |
| Download the models again | `docker compose run --rm setup` |

With `restart: unless-stopped` set, DockShift starts along with Docker Desktop (enable *Start Docker Desktop when you sign in* in Docker Desktop).

## Known limitations

- Some OCR errors are normal; the content of charts, flowcharts and other pictures is not turned into text
- PDFs with complex layouts (multiple columns, tables across pages) may lose their structure; spot-check important documents
- Speaker identification can fail when people talk at the same time, sound alike, or are at very different distances from the microphone; names and technical terms may also be misspelled
- Token counts are estimated with the `cl100k` encoding and are only for comparison; actual counts differ between AI services
- Transcription runs on the CPU, so long recordings take time

## Project structure

```
.
├── Dockerfile             Image definition (Python 3.12, LibreOffice, Tesseract, ffmpeg)
├── docker-compose.yml     Three services: web (interface), cli (batch), setup (model download)
├── dockshift.sh           Command-line wrapper script
├── requirements.txt
├── app/
│   ├── server.py          FastAPI web server and API
│   ├── convert.py         Document-to-Markdown conversion, cleanup and CLI entry point
│   ├── ocr.py             Tesseract OCR and language detection
│   ├── audio.py           Whisper transcription, speaker identification, model download
│   ├── media.py           Audio / video / image conversion and job queue
│   ├── fetch.py           URL downloads
│   ├── errors.py          Error codes and messages
│   └── static/            Web interface (HTML, CSS, JS, icons)
└── branding/              Logos (SVG, PNG, favicon)
```

## License

[MIT License](LICENSE)

The open-source components used have their own licenses: markitdown (MIT), faster-whisper (MIT), sherpa-onnx (Apache-2.0), Tesseract (Apache-2.0), ffmpeg (LGPL/GPL), LibreOffice (MPL-2.0), Font Awesome Free (icons CC BY 4.0, fonts SIL OFL 1.1).
