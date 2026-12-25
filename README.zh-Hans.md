<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="branding/dockshift-wordmark-dark.png">
    <img src="branding/dockshift-wordmark-light.png" alt="DockShift" width="420">
  </picture>
</p>

<p align="center">
  在自己电脑的 Docker 里，把文档、网页、录音转成精简的 Markdown，<br>
  也能互转音频、视频、图片格式。文件不会离开这台电脑。
</p>

<p align="center">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white">
  <img alt="License" src="https://img.shields.io/badge/License-MIT-blue">
</p>

<p align="center">
  <a href="README.md">繁體中文</a> ·
  <b>简体中文</b> ·
  <a href="README.en.md">English</a> ·
  <a href="README.ja.md">日本語</a>
</p>

---

## 目录

- [功能总览](#功能总览)
- [快速开始](#快速开始)
- [文档转 Markdown](#文档转-markdown)
- [扫描件 OCR](#扫描件-ocr)
- [录音转逐字稿（Whisper）](#录音转逐字稿whisper)
- [粘贴链接](#粘贴链接)
- [音频／视频／图片转换](#音频视频图片转换)
- [命令行批量模式](#命令行批量模式)
- [设置（环境变量）](#设置环境变量)
- [隐私与安全](#隐私与安全)
- [维护命令](#维护命令)
- [已知限制](#已知限制)
- [项目结构](#项目结构)
- [许可证](#许可证)

## 功能总览

| 标签页 | 做什么 |
|---|---|
| **文档转 MD** | PDF、Word、PowerPoint、Excel、网页、扫描件 → 精简 Markdown，提供给 AI 时更省 token |
| **录音转文字** | 麦克风录音或上传录音、视频 → Markdown 逐字稿，中英混讲、区分说话人、时间戳 |
| **音频转换** | MP3、M4A、FLAC、WAV、Opus 等互转，可剪掉开头／结尾、淡入淡出、音量标准化 |
| **视频转换** | MP4（H.264／H.265／AV1）、WebM、MOV、MKV、GIF、WebP 动画等，可压缩、缩小分辨率、移除声音 |
| **图片转换** | JPG、PNG、WebP、AVIF、HEIC、JPEG XL、ICO、PDF 等，支持 iPhone 照片、SVG、相机 RAW |

其他特色：

- 扫描版 PDF 与图片的 **OCR**：英文、繁体中文、简体中文、日文，自动检测语言
- 直接**粘贴网址**：网页、YouTube、PDF 等文件链接
- 网页界面：Apple 风格、响应式（手机／平板／电脑）、自动／浅色／深色、四种界面语言（繁中、简中、English、日本语）
- 全部离线处理；网页只绑定 `127.0.0.1`

## 快速开始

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

打开 <http://localhost:8765>，把文件拖进去就会开始转换。

要用**录音转文字**的话，第一次需要下载模型（约 1.7 GB，只需一次，存在 Docker volume 里，重新构建不必重下载）：

```bash
docker compose run --rm setup
```

> 第一次构建会安装 LibreOffice、Tesseract、ffmpeg 等，需要几分钟。不需要旧版 Office（`.doc` `.ppt` `.xls`）支持时，可用 `docker build --build-arg WITH_LIBREOFFICE=false -t dockshift .` 缩小镜像。

## 文档转 Markdown

### 支持格式

| 类型 | 扩展名 |
|---|---|
| 新版 Office | `.docx` `.pptx` `.xlsx` |
| 旧版 / ODF（通过 LibreOffice） | `.doc` `.ppt` `.xls` `.odt` `.odp` `.ods` |
| 其他文档 | `.pdf` `.html` `.csv` `.json` `.xml` `.epub` `.ipynb` `.msg` `.rtf` `.txt` |
| 图片（通过 OCR） | `.png` `.jpg` `.jpeg` `.tif` `.tiff` `.bmp` `.webp` `.gif` |
| 录音／视频（通过 Whisper） | `.mp3` `.m4a` `.wav` `.flac` `.ogg` `.opus` `.aac` `.mp4` `.mov` 等 |

底层使用 Microsoft [markitdown](https://github.com/microsoft/markitdown)，再加上一层精简处理。

### 精简处理做了什么

- 移除 base64 图片、HTML 注释；图片只留替代文字
- PPT 幻灯片标记 `<!-- Slide number: 3 -->` → `## [S3]`
- 删除单独的页码行（`- 3 -`、`Page 2 of 5`、`第 3 頁`）
- 表格压缩多余空白、清掉 Excel 的 `NaN` / `Unnamed: 0`、删除整行空白
- PDF 中被硬断行的中文句子接回（只对 PDF 生效）
- 合并连续空行、压缩多余空白（含全角空白）

每个文件转完会显示转换前后的 token 数，可以逐一预览、复制、下载，或“下载合并文件”一次拿到 `_ALL.md`。

### 提供给 AI 使用

- **AI 编程助手**：把输出的 `.md` 放进项目，直接引用文件路径
- **网页版 AI 聊天**：上传 `_ALL.md` 或直接粘贴内容

## 扫描件 OCR

使用 Tesseract，内置**英文、繁体中文、简体中文、日文**。

**语言默认为自动检测**：拿第一张要识别的页面分别用四种语言识别，选置信度最高的语言，整份文档再用“该语言＋英文”识别。选错语言时正确率会掉到 0～60%，四种一起开又慢一倍且较不准，所以采用检测。检测错误时可以在网页的“OCR 语言”或命令行的 `--ocr-lang` 手动指定。

| 实测 | 自动检测结果 | 字符正确率 |
|---|---|---|
| 繁中 | 繁体中文＋英文 | 97.5% |
| 简中（图片／扫描 PDF） | 简体中文＋英文 | 90.4%／100% |
| 日文（图片／扫描 PDF） | 日文＋英文 | 100%／100% |
| 英文 | 英文 | 100% |

| 模式 | 说明 |
|---|---|
| **自动（默认）** | 逐页检查 PDF 有没有文字层，只有几乎没有文字的页面才 OCR；混合型 PDF 也只识别需要的页面 |
| **每页都识别** | PDF 有文字层但抽出来是乱码时使用 |
| **关闭** | 完全不做 OCR（图片文件会转换失败） |

识别前会放大低分辨率图片、去除噪点，多页并行处理（一页约 2 秒）。做过 OCR 的文件会标注“OCR 2/5 页”。

> **OCR 一定会有错字**，尤其是粗体标题、手写、表格、模糊或歪斜的扫描。重要数字请对照原文件。

## 录音转逐字稿（Whisper）

在“**录音转文字**”标签页使用（文档转 MD 标签页丢进录音也会转，设置沿用这一页的）。支持 `.mp3` `.m4a` `.wav` `.flac` `.ogg` `.opus` `.aac` `.wma` `.amr`，以及视频 `.mp4` `.mov` `.mkv` `.m4v` `.avi` `.webm`（只取声音）。

- 使用 [faster-whisper](https://github.com/SYSTRAN/faster-whisper)（默认 `large-v3-turbo`），在本机 CPU 运行
- **中英文自然切换**：语言设为“自动”时每一段各自检测，中英夹杂的会议不用手动切换；中文一律输出**台湾繁体**（OpenCC `s2twp`）。也可固定为中文（繁体／简体）、英文、日文
- **区分说话人**：用 [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx)（pyannote 分段＋3D-Speaker 声纹）标注 `Speaker 1`、`Speaker 2`…，人数可自动判断或指定 2～6 人；只有一个人时不加标签
- **时间戳**：依换人与停顿自动分段，每段开头加上 `[mm:ss]`；关闭可再省一些 token
- **麦克风录音**：网页上直接录（可暂停、丢弃），按停止后自动转成逐字稿
- 逐字稿有自己的列表，可逐一预览、复制、下载，或下载“逐字稿合并.md”
- 一次只转录一个文件（转录会用满 CPU），其他排队；实测约 1～1.3 倍实时速度
- 模型还没下载时，标签页上方会提示要运行的命令

输出示例（三人会议、中英夹杂，默认输出繁体中文）：

```markdown
# 週會

> 逐字稿（Whisper large-v3-turbo）· 語言 zh+en · 長度 00:39 · 3 位說話者

[00:00] **Speaker 1:** 大家好，我們開始今天的週會，首先請Daniel報告一下project的進度。

[00:07] **Speaker 2:** Thanks, the backend migration is almost done, we finished about 90% of the API tests last week.

[00:15] **Speaker 1:** 很好，那前端的部分呢？上線日期還是3月15號嗎？

[00:21] **Speaker 3:** 前端還需要兩週，我們遇到一些performance的問題，正在最佳化。
```

## 粘贴链接

文档转 MD 标签页除了选择文件，也可以粘贴网址（一次粘贴多个也可以，会自动抓出所有 `http(s)://` 链接）：

- **网页**：抓取内容转成 Markdown，以网页标题命名，开头附上来源网址
- **YouTube**：标题、说明与字幕（视频有字幕时）
- **文件网址**：PDF、Office、图片、录音等直接下载后，走和上传文件一样的流程
- 需要登录的页面（Google Docs、公司内网等）抓不到，请先下载成文件再上传

## 音频／视频／图片转换

拖进文件、选好输出格式就会转换，可以逐一下载或“全部下载 (ZIP)”。

| 标签页 | 输出格式 | 可调整 |
|---|---|---|
| 音频 | MP3、M4A (AAC)、AAC、WAV、FLAC、ALAC、OGG (Vorbis)、Opus、AIFF、WMA、AC3 | 剪掉开头／结尾、淡入淡出、比特率、采样率、声道、音量标准化（EBU R128） |
| 视频 | MP4（H.264／H.265／AV1）、WebM（VP9／AV1）、MOV（H.264／ProRes 422）、MKV、AVI、WMV、GIF、WebP 动画 | 画质、分辨率（4K～360p，只缩不放）、帧率、移除声音 |
| 图片 | JPG、PNG、WebP、AVIF、HEIC、JPEG XL、GIF、BMP、TIFF、ICO、PDF | 质量、最大尺寸、无损（WebP／JPEG XL）、移除 EXIF 与 GPS |

- **剪辑音频**：时间可写成 `0:15`、`1:02:03` 或 `83.5`（秒）。“剪掉结尾”是去掉最后几秒，一次转多个长度不同的文件也适用
- **读取格式**：音频标签页也能直接丢视频取出声音；图片标签页支持 iPhone 的 HEIC、SVG、PSD、相机 RAW（DNG、CR2/CR3、NEF、ARW、RAF、ORF、RW2…）
- **照片处理**：依 EXIF 方向自动转正；透明背景转 JPG／BMP／PDF 时补白底；GIF、WebP、APNG 动画转成支持动画的格式时保留动画
- **排队与进度**：音视频同时最多转 2 个，其余排队并显示进度
- **临时存储**：转好的文件 **2 小时后自动删除**，重新启动容器也会清空
- 视频转换很吃 CPU，H.265、AV1 比 H.264 慢很多；长视频建议先用 H.264 试

## 命令行批量模式

直接转任意位置的文件或文件夹（第一次运行会自动构建镜像）：

```bash
./dockshift.sh ~/Downloads/规格书.pdf
```

```bash
./dockshift.sh ~/Documents/项目资料 ~/Documents/项目资料_md --merge
```

- 单个文件 → 输出到同目录的 `md/`
- 文件夹 → 默认输出到 `<文件夹>_md/`，子文件夹结构会保留
- 输出文件名保留原扩展名：`报告.pdf` → `报告.pdf.md`（避免与 `报告.docx` 撞名）
- 只转有变动的文件（缓存存在输出文件夹的 `.dockshift-cache.json`）

也可以把文件放进 `input/`，运行 `docker compose run --rm cli`，结果会在 `output/`。

| 选项 | 说明 |
|---|---|
| `--merge` | 另外输出合并文件 `_ALL.md` |
| `--force` | 忽略缓存全部重转 |
| `--repeat-threshold 5` | 删除重复出现 5 次以上的短行（PDF 页眉页脚）；**可能误删每页都有的正文**，默认关闭 |
| `--keep-images` | 保留图片链接（默认只留替代文字） |
| `--raw` | 不精简，输出 markitdown 原始结果 |
| `--no-header` / `--comment-header` | 不加文件开头的标题 / 改用 `<!-- src: 文件名 -->` |
| `--no-join-cjk` | 不接回 PDF 的中文断行 |
| `--ocr auto\|always\|off` | OCR 模式（默认 `auto`） |
| `--ocr-lang auto` | OCR 语言：`auto`、`chi_tra+eng`、`chi_sim+eng`、`jpn+eng`、`eng` |
| `--asr-lang auto` | 录音语言：`auto`、`zh-Hant`、`zh-Hans`、`en`、`ja` |
| `--speakers auto` | 区分说话人：`auto`、`2`～`6`、`off` |
| `--no-timestamps` | 逐字稿不加时间戳 |

## 设置（环境变量）

加在 `docker-compose.yml` 的 `web` → `environment:`，再运行 `docker compose up -d`。

| 变量 | 默认 | 说明 |
|---|---|---|
| `DOCKSHIFT_MAX_MB` | `0` | 单个文件大小上限（MB），`0` 为不限制 |
| `DOCKSHIFT_OCR_LANG` | `auto` | 默认 OCR 语言。其他语言（例如韩语）需在 `Dockerfile` 加装 `tesseract-ocr-kor`，再指定 `kor+eng` |
| `DOCKSHIFT_OCR_PSM` | `4` | 版面分析模式；多栏排版（报纸、双栏论文）改成 `3` |
| `DOCKSHIFT_OCR_MAX_PAGES` | `500` | 单个文件最多 OCR 几页 |
| `DOCKSHIFT_WHISPER_MODEL` | `large-v3-turbo` | Whisper 模型；`small` 较快但较不准。换模型后重新运行 `setup` |
| `DOCKSHIFT_ZH_SCRIPT` | `hant` | 自动检测到中文时输出 `hant`（繁体）或 `hans`（简体） |
| `DOCKSHIFT_SPEAKER_THRESHOLD` | `0.5` | 说话人聚类阈值；同一人被拆成两人时调高，不同人被并在一起时调低 |
| `DOCKSHIFT_MEDIA_WORKERS` | `2` | 音视频转换同时处理数 |
| `DOCKSHIFT_MEDIA_TTL` | `7200` | 转换结果保留秒数 |

## 隐私与安全

- 只绑定 `127.0.0.1:8765`，局域网内其他电脑连不到
- 所有转换都在本机容器内完成；只有“粘贴链接”与第一次下载模型会联网
- 上传的文档转完即删；音视频图片转换结果 2 小时后删除
- 容器以非 root 用户、只读文件系统运行；命令行模式完全不联网（`--network none`）
- Font Awesome 图标在构建时打包进镜像，运行时不连外部网络
- 麦克风录音需要浏览器授权，只能在 `localhost` 或 HTTPS 下使用

## 维护命令

| 动作 | 命令 |
|---|---|
| 查看状态 | `docker compose ps` |
| 查看日志 | `docker compose logs -f web` |
| 停止 | `docker compose down` |
| 更新代码后重新部署 | `docker compose up -d --build` |
| 重新下载模型 | `docker compose run --rm setup` |

设置了 `restart: unless-stopped`，Docker Desktop 启动时会自动跟着启动（需在 Docker Desktop 打开 *Start Docker Desktop when you sign in*）。

## 已知限制

- OCR 的识别结果有错字是正常的；图表、流程图等图片内容不会被转成文字
- 复杂排版的 PDF（多栏、跨页表格）结构可能跑掉，重要文档建议抽查
- 说话人识别在多人同时说话、声音相近或收音距离差很多时容易出错；人名、专有名词也可能有错字
- 显示的 token 数以 `cl100k` 编码估算，只能用来比较，与各家 AI 的实际计数会有差异
- 录音转文字在 CPU 上运行，长录音需要等待

## 项目结构

```
.
├── Dockerfile             镜像定义（Python 3.12、LibreOffice、Tesseract、ffmpeg）
├── docker-compose.yml     web（网页）、cli（批量）、setup（下载模型）三个服务
├── dockshift.sh           命令行包装脚本
├── requirements.txt
├── app/
│   ├── server.py          FastAPI 网页服务器与 API
│   ├── convert.py         文档转 Markdown 与精简处理、命令行入口
│   ├── ocr.py             Tesseract OCR 与语言检测
│   ├── audio.py           Whisper 转录、说话人识别、模型下载
│   ├── media.py           音频／视频／图片转换与工作队列
│   ├── fetch.py           网址下载
│   ├── errors.py          错误代码与消息
│   └── static/            网页界面（HTML、CSS、JS、图标）
└── branding/              Logo（SVG、PNG、favicon）
```

## 许可证

[MIT License](LICENSE)

使用的开源组件各有其许可证：markitdown（MIT）、faster-whisper（MIT）、sherpa-onnx（Apache-2.0）、Tesseract（Apache-2.0）、ffmpeg（LGPL/GPL）、LibreOffice（MPL-2.0）、Font Awesome Free（图标 CC BY 4.0、字体 SIL OFL 1.1）。
