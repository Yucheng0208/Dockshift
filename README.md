<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="branding/dockshift-wordmark-dark.png">
    <img src="branding/dockshift-wordmark-light.png" alt="DockShift" width="420">
  </picture>
</p>

<p align="center">
  在自己電腦的 Docker 裡，把文件、網頁、錄音轉成精簡的 Markdown，<br>
  也能互轉音訊、影片、圖片格式。檔案不會離開這台電腦。
</p>

<p align="center">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white">
  <img alt="License" src="https://img.shields.io/badge/License-MIT-blue">
</p>

<p align="center">
  <b>繁體中文</b> ·
  <a href="README.zh-Hans.md">简体中文</a> ·
  <a href="README.en.md">English</a> ·
  <a href="README.ja.md">日本語</a>
</p>

---

## 目錄

- [功能總覽](#功能總覽)
- [快速開始](#快速開始)
- [文件轉 Markdown](#文件轉-markdown)
- [掃描檔 OCR](#掃描檔-ocr)
- [錄音轉逐字稿（Whisper）](#錄音轉逐字稿whisper)
- [貼上連結](#貼上連結)
- [音訊／影片／圖片轉檔](#音訊影片圖片轉檔)
- [命令列批次模式](#命令列批次模式)
- [設定（環境變數）](#設定環境變數)
- [隱私與安全](#隱私與安全)
- [維護指令](#維護指令)
- [已知限制](#已知限制)
- [專案結構](#專案結構)
- [授權](#授權)

## 功能總覽

| 分頁 | 做什麼 |
|---|---|
| **文件轉 MD** | PDF、Word、PowerPoint、Excel、網頁、掃描檔 → 精簡 Markdown，提供給 AI 時更省 token |
| **錄音轉文字** | 麥克風錄音或上傳錄音、影片 → Markdown 逐字稿，中英混講、區分說話者、時間戳記 |
| **音訊轉檔** | MP3、M4A、FLAC、WAV、Opus 等互轉，可剪掉開頭／結尾、淡入淡出、音量標準化 |
| **影片轉檔** | MP4（H.264／H.265／AV1）、WebM、MOV、MKV、GIF、WebP 動畫等，可壓縮、縮小解析度、移除聲音 |
| **圖片轉檔** | JPG、PNG、WebP、AVIF、HEIC、JPEG XL、ICO、PDF 等，支援 iPhone 照片、SVG、相機 RAW |

其他特色：

- 掃描版 PDF 與圖片的 **OCR**：英文、繁體中文、簡體中文、日文，自動偵測語言
- 直接**貼上網址**：網頁、YouTube、PDF 等檔案連結
- 網頁介面：Apple 風格、響應式（手機／平板／桌機）、自動／淺色／深色、四種介面語言（繁中、简中、English、日本語）
- 全部離線處理；網頁只綁定 `127.0.0.1`

## 快速開始

需要 [Docker Desktop](https://www.docker.com/products/docker-desktop/)（或 Docker Engine＋Compose）。

```bash
git clone https://github.com/Yucheng0208/Dockshift.git
```

```bash
cd Dockshift
```

```bash
docker compose up -d --build
```

打開 <http://localhost:8765>，把檔案拖進去就會開始轉換。

要用**錄音轉文字**的話，第一次需要下載模型（約 1.7 GB，只需一次，存在 Docker volume 裡，重新建置不必重下載）：

```bash
docker compose run --rm setup
```

> 第一次建置會安裝 LibreOffice、Tesseract、ffmpeg 等，需要幾分鐘。不需要舊版 Office（`.doc` `.ppt` `.xls`）支援時，可用 `docker build --build-arg WITH_LIBREOFFICE=false -t dockshift .` 縮小映像。

## 文件轉 Markdown

### 支援格式

| 類型 | 副檔名 |
|---|---|
| 新版 Office | `.docx` `.pptx` `.xlsx` |
| 舊版 / ODF（透過 LibreOffice） | `.doc` `.ppt` `.xls` `.odt` `.odp` `.ods` |
| 其他文件 | `.pdf` `.html` `.csv` `.json` `.xml` `.epub` `.ipynb` `.msg` `.rtf` `.txt` |
| 圖片（透過 OCR） | `.png` `.jpg` `.jpeg` `.tif` `.tiff` `.bmp` `.webp` `.gif` |
| 錄音／影片（透過 Whisper） | `.mp3` `.m4a` `.wav` `.flac` `.ogg` `.opus` `.aac` `.mp4` `.mov` 等 |

底層使用 Microsoft [markitdown](https://github.com/microsoft/markitdown)，再加上一層精簡處理。

### 精簡處理做了什麼

- 移除 base64 圖片、HTML 註解；圖片只留替代文字
- PPT 投影片標記 `<!-- Slide number: 3 -->` → `## [S3]`
- 刪除單獨的頁碼行（`- 3 -`、`Page 2 of 5`、`第 3 頁`）
- 表格壓縮多餘空白、清掉 Excel 的 `NaN` / `Unnamed: 0`、刪除整列空白
- PDF 中被硬斷行的中文句子接回（只對 PDF 生效）
- 合併連續空行、壓縮多餘空白（含全形空白）

每個檔案轉完會顯示轉換前後的 token 數，可以逐一預覽、複製、下載，或「下載合併檔」一次拿到 `_ALL.md`。

### 提供給 AI 使用

- **AI 程式助手**：把輸出的 `.md` 放進專案，直接引用檔案路徑
- **網頁版 AI 聊天**：上傳 `_ALL.md` 或直接貼上內容

## 掃描檔 OCR

使用 Tesseract，內建**英文、繁體中文、簡體中文、日文**。

**語言預設為自動偵測**：拿第一張要辨識的頁面分別用四種語言辨識，選信心分數最高的語言，整份文件再用「該語言＋英文」辨識。選錯語言時正確率會掉到 0～60%，四種一起開又慢一倍且較不準，所以採用偵測。偵測錯誤時可以在網頁的「OCR 語言」或命令列的 `--ocr-lang` 手動指定。

| 實測 | 自動偵測結果 | 字元正確率 |
|---|---|---|
| 繁中 | 繁體中文＋英文 | 97.5% |
| 簡中（圖片／掃描 PDF） | 簡體中文＋英文 | 90.4%／100% |
| 日文（圖片／掃描 PDF） | 日文＋英文 | 100%／100% |
| 英文 | 英文 | 100% |

| 模式 | 說明 |
|---|---|
| **自動（預設）** | 逐頁檢查 PDF 有沒有文字層，只有幾乎沒有文字的頁面才 OCR；混合型 PDF 也只辨識需要的頁面 |
| **每頁都辨識** | PDF 有文字層但抽出來是亂碼時使用 |
| **關閉** | 完全不做 OCR（圖片檔會轉換失敗） |

辨識前會放大低解析度圖片、去除雜點，多頁平行處理（一頁約 2 秒）。做過 OCR 的檔案會標示「OCR 2/5 頁」。

> **OCR 一定會有錯字**，尤其是粗體標題、手寫、表格、模糊或歪斜的掃描。重要數字請對照原檔。

## 錄音轉逐字稿（Whisper）

在「**錄音轉文字**」分頁使用（文件轉 MD 分頁丟進錄音也會轉，設定沿用這一頁的）。支援 `.mp3` `.m4a` `.wav` `.flac` `.ogg` `.opus` `.aac` `.wma` `.amr`，以及影片 `.mp4` `.mov` `.mkv` `.m4v` `.avi` `.webm`（只取聲音）。

- 使用 [faster-whisper](https://github.com/SYSTRAN/faster-whisper)（預設 `large-v3-turbo`），在本機 CPU 執行
- **中英文自然切換**：語言設為「自動」時每一段各自偵測，中英夾雜的會議不用手動切換；中文一律輸出**臺灣繁體**（OpenCC `s2twp`）。也可固定為中文（繁體／簡體）、英文、日文
- **區分說話者**：用 [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx)（pyannote 分段＋3D-Speaker 聲紋）標示 `Speaker 1`、`Speaker 2`…，人數可自動判斷或指定 2～6 人；只有一個人時不加標籤
- **時間戳記**：依換人與停頓自動分段，每段開頭加上 `[mm:ss]`；關閉可再省一些 token
- **麥克風錄音**：網頁上直接錄（可暫停、捨棄），按停止後自動轉成逐字稿
- 逐字稿有自己的清單，可逐一預覽、複製、下載，或下載「逐字稿合併.md」
- 一次只轉錄一個檔案（轉錄會用滿 CPU），其他排隊；實測約 1～1.3 倍即時速度
- 模型還沒下載時，分頁上方會提示要執行的指令

輸出範例（三人會議、中英夾雜）：

```markdown
# 週會

> 逐字稿（Whisper large-v3-turbo）· 語言 zh+en · 長度 00:39 · 3 位說話者

[00:00] **Speaker 1:** 大家好，我們開始今天的週會，首先請Daniel報告一下project的進度。

[00:07] **Speaker 2:** Thanks, the backend migration is almost done, we finished about 90% of the API tests last week.

[00:15] **Speaker 1:** 很好，那前端的部分呢？上線日期還是3月15號嗎？

[00:21] **Speaker 3:** 前端還需要兩週，我們遇到一些performance的問題，正在最佳化。
```

## 貼上連結

文件轉 MD 分頁除了選擇檔案，也可以貼上網址（一次貼多個也可以，會自動抓出所有 `http(s)://` 連結）：

- **網頁**：抓取內容轉成 Markdown，以網頁標題命名，開頭附上來源網址
- **YouTube**：標題、說明與字幕（影片有字幕時）
- **檔案網址**：PDF、Office、圖片、錄音等直接下載後，走和上傳檔案一樣的流程
- 需要登入的頁面（Google Docs、公司內網等）抓不到，請先下載成檔案再上傳

## 音訊／影片／圖片轉檔

拖進檔案、選好輸出格式就會轉換，可以逐一下載或「全部下載 (ZIP)」。

| 分頁 | 輸出格式 | 可調整 |
|---|---|---|
| 音訊 | MP3、M4A (AAC)、AAC、WAV、FLAC、ALAC、OGG (Vorbis)、Opus、AIFF、WMA、AC3 | 剪掉開頭／結尾、淡入淡出、位元率、取樣率、聲道、音量標準化（EBU R128） |
| 影片 | MP4（H.264／H.265／AV1）、WebM（VP9／AV1）、MOV（H.264／ProRes 422）、MKV、AVI、WMV、GIF、WebP 動畫 | 畫質、解析度（4K～360p，只縮不放）、影格率、移除聲音 |
| 圖片 | JPG、PNG、WebP、AVIF、HEIC、JPEG XL、GIF、BMP、TIFF、ICO、PDF | 品質、最大尺寸、無損（WebP／JPEG XL）、移除 EXIF 與 GPS |

- **剪輯音訊**：時間可寫成 `0:15`、`1:02:03` 或 `83.5`（秒）。「剪掉結尾」是去掉最後幾秒，一次轉多個長度不同的檔案也適用
- **讀取格式**：音訊分頁也能直接丟影片取出聲音；圖片分頁支援 iPhone 的 HEIC、SVG、PSD、相機 RAW（DNG、CR2/CR3、NEF、ARW、RAF、ORF、RW2…）
- **照片處理**：依 EXIF 方向自動轉正；透明背景轉 JPG／BMP／PDF 時補白底；GIF、WebP、APNG 動畫轉成支援動畫的格式時保留動畫
- **排隊與進度**：影音同時最多轉 2 個，其餘排隊並顯示進度
- **暫存**：轉好的檔案 **2 小時後自動刪除**，重新啟動容器也會清空
- 影片轉檔很吃 CPU，H.265、AV1 比 H.264 慢很多；長影片建議先用 H.264 試

## 命令列批次模式

直接轉任意位置的檔案或資料夾（第一次執行會自動建置映像）：

```bash
./dockshift.sh ~/Downloads/規格書.pdf
```

```bash
./dockshift.sh ~/Documents/專案資料 ~/Documents/專案資料_md --merge
```

- 單一檔案 → 輸出到同目錄的 `md/`
- 資料夾 → 預設輸出到 `<資料夾>_md/`，子資料夾結構會保留
- 輸出檔名保留原副檔名：`報告.pdf` → `報告.pdf.md`（避免與 `報告.docx` 撞名）
- 只轉有變動的檔案（快取存在輸出資料夾的 `.dockshift-cache.json`）

也可以把檔案放進 `input/`，執行 `docker compose run --rm cli`，結果會在 `output/`。

| 選項 | 說明 |
|---|---|
| `--merge` | 另外輸出合併檔 `_ALL.md` |
| `--force` | 忽略快取全部重轉 |
| `--repeat-threshold 5` | 刪除重複出現 5 次以上的短行（PDF 頁首頁尾）；**可能誤刪每頁都有的內文**，預設關閉 |
| `--keep-images` | 保留圖片連結（預設只留替代文字） |
| `--raw` | 不精簡，輸出 markitdown 原始結果 |
| `--no-header` / `--comment-header` | 不加檔首標題 / 改用 `<!-- src: 檔名 -->` |
| `--no-join-cjk` | 不接回 PDF 的中文斷行 |
| `--ocr auto\|always\|off` | OCR 模式（預設 `auto`） |
| `--ocr-lang auto` | OCR 語言：`auto`、`chi_tra+eng`、`chi_sim+eng`、`jpn+eng`、`eng` |
| `--asr-lang auto` | 錄音語言：`auto`、`zh-Hant`、`zh-Hans`、`en`、`ja` |
| `--speakers auto` | 區分說話者：`auto`、`2`～`6`、`off` |
| `--no-timestamps` | 逐字稿不加時間戳記 |

## 設定（環境變數）

加在 `docker-compose.yml` 的 `web` → `environment:`，再執行 `docker compose up -d`。

| 變數 | 預設 | 說明 |
|---|---|---|
| `DOCKSHIFT_MAX_MB` | `0` | 單檔大小上限（MB），`0` 為不限制 |
| `DOCKSHIFT_OCR_LANG` | `auto` | 預設 OCR 語言。其他語言（例如韓文）需在 `Dockerfile` 加裝 `tesseract-ocr-kor`，再指定 `kor+eng` |
| `DOCKSHIFT_OCR_PSM` | `4` | 版面分析模式；多欄排版（報紙、雙欄論文）改成 `3` |
| `DOCKSHIFT_OCR_MAX_PAGES` | `500` | 單一檔案最多 OCR 幾頁 |
| `DOCKSHIFT_WHISPER_MODEL` | `large-v3-turbo` | Whisper 模型；`small` 較快但較不準。換模型後重新執行 `setup` |
| `DOCKSHIFT_ZH_SCRIPT` | `hant` | 自動偵測到中文時輸出 `hant`（繁體）或 `hans`（簡體） |
| `DOCKSHIFT_SPEAKER_THRESHOLD` | `0.5` | 說話者分群門檻；同一人被拆成兩人時調高，不同人被併在一起時調低 |
| `DOCKSHIFT_MEDIA_WORKERS` | `2` | 影音轉檔同時處理數 |
| `DOCKSHIFT_MEDIA_TTL` | `7200` | 轉檔結果保留秒數 |

## 隱私與安全

- 只綁定 `127.0.0.1:8765`，區網其他電腦連不到
- 所有轉換都在本機容器內完成；只有「貼上連結」與第一次下載模型會連網
- 上傳的文件轉完即刪；影音圖片轉檔結果 2 小時後刪除
- 容器以非 root 使用者、唯讀檔案系統執行；命令列模式完全不連網（`--network none`）
- Font Awesome 圖示在建置時打包進映像，執行時不連外部網路
- 麥克風錄音需要瀏覽器授權，只能在 `localhost` 或 HTTPS 下使用

## 維護指令

| 動作 | 指令 |
|---|---|
| 查看狀態 | `docker compose ps` |
| 查看紀錄 | `docker compose logs -f web` |
| 停止 | `docker compose down` |
| 更新程式後重新部署 | `docker compose up -d --build` |
| 重新下載模型 | `docker compose run --rm setup` |

設定了 `restart: unless-stopped`，Docker Desktop 啟動時會自動跟著啟動（需在 Docker Desktop 開啟 *Start Docker Desktop when you sign in*）。

## 已知限制

- OCR 的辨識結果有錯字是正常的；圖表、流程圖等圖片內容不會被轉成文字
- 複雜排版的 PDF（多欄、跨頁表格）結構可能跑掉，重要文件建議抽查
- 說話者辨識在多人同時說話、聲音相近或收音距離差很多時容易出錯；人名、專有名詞也可能有錯字
- 顯示的 token 數以 `cl100k` 編碼估算，只能用來比較，與各家 AI 的實際計數會有差異
- 錄音轉文字在 CPU 上執行，長錄音需要等待

## 專案結構

```
.
├── Dockerfile             映像定義（Python 3.12、LibreOffice、Tesseract、ffmpeg）
├── docker-compose.yml     web（網頁）、cli（批次）、setup（下載模型）三個服務
├── dockshift.sh           命令列包裝腳本
├── requirements.txt
├── app/
│   ├── server.py          FastAPI 網頁伺服器與 API
│   ├── convert.py         文件轉 Markdown 與精簡處理、命令列入口
│   ├── ocr.py             Tesseract OCR 與語言偵測
│   ├── audio.py           Whisper 轉錄、說話者辨識、模型下載
│   ├── media.py           音訊／影片／圖片轉檔與工作佇列
│   ├── fetch.py           網址下載
│   ├── errors.py          錯誤代碼與訊息
│   └── static/            網頁介面（HTML、CSS、JS、圖示）
└── branding/              LOGO（SVG、PNG、favicon）
```

## 授權

[MIT License](LICENSE)

使用的開源元件各有其授權：markitdown（MIT）、faster-whisper（MIT）、sherpa-onnx（Apache-2.0）、Tesseract（Apache-2.0）、ffmpeg（LGPL/GPL）、LibreOffice（MPL-2.0）、Font Awesome Free（圖示 CC BY 4.0、字型 SIL OFL 1.1）。
