<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="branding/dockshift-wordmark-dark.png">
    <img src="branding/dockshift-wordmark-light.png" alt="DockShift" width="420">
  </picture>
</p>

<p align="center">
  自分のコンピュータの Docker 上で、書類・Web ページ・録音を簡潔な Markdown に変換。<br>
  音声・動画・画像の形式変換もできます。ファイルがこのコンピュータの外に出ることはありません。
</p>

<p align="center">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white">
  <img alt="License" src="https://img.shields.io/badge/License-MIT-blue">
</p>

<p align="center">
  <a href="README.md">繁體中文</a> ·
  <a href="README.zh-Hans.md">简体中文</a> ·
  <a href="README.en.md">English</a> ·
  <b>日本語</b>
</p>

---

## 目次

- [機能一覧](#機能一覧)
- [クイックスタート](#クイックスタート)
- [書類を Markdown に変換](#書類を-markdown-に変換)
- [スキャン文書の OCR](#スキャン文書の-ocr)
- [録音の文字起こし（Whisper）](#録音の文字起こしwhisper)
- [リンクの貼り付け](#リンクの貼り付け)
- [音声・動画・画像の変換](#音声動画画像の変換)
- [コマンドラインでの一括変換](#コマンドラインでの一括変換)
- [設定（環境変数）](#設定環境変数)
- [プライバシーとセキュリティ](#プライバシーとセキュリティ)
- [メンテナンス用コマンド](#メンテナンス用コマンド)
- [既知の制限](#既知の制限)
- [プロジェクト構成](#プロジェクト構成)
- [ライセンス](#ライセンス)

## 機能一覧

| タブ | できること |
|---|---|
| **書類 → MD** | PDF、Word、PowerPoint、Excel、Web ページ、スキャン文書 → 簡潔な Markdown。AI に渡すときのトークンを節約できます |
| **文字起こし** | マイク録音、またはアップロードした録音・動画 → Markdown の文字起こし。中国語と英語の混在、話者の区別、タイムスタンプに対応 |
| **音声変換** | MP3、M4A、FLAC、WAV、Opus などを相互変換。先頭／末尾のカット、フェードイン／アウト、音量の正規化も可能 |
| **動画変換** | MP4（H.264／H.265／AV1）、WebM、MOV、MKV、GIF、WebP アニメーションなど。圧縮、解像度の縮小、音声の削除も可能 |
| **画像変換** | JPG、PNG、WebP、AVIF、HEIC、JPEG XL、ICO、PDF など。iPhone の写真、SVG、カメラの RAW に対応 |

その他の特長：

- スキャンした PDF と画像の **OCR**：英語、繁体字中国語、簡体字中国語、日本語に対応し、言語を自動検出
- **URL を貼り付ける**だけで変換：Web ページ、YouTube、PDF などのファイルへのリンク
- Web 画面：Apple 風のデザイン、レスポンシブ対応（スマートフォン／タブレット／デスクトップ）、自動／ライト／ダーク、4 つの表示言語（繁體中文、简体中文、English、日本語）
- 処理はすべてオフライン。Web 画面は `127.0.0.1` のみで待ち受けます

## クイックスタート

[Docker Desktop](https://www.docker.com/products/docker-desktop/)（または Docker Engine＋Compose）が必要です。

```bash
git clone https://github.com/Yucheng0208/Dockshift.git
```

```bash
cd Dockshift
```

```bash
docker compose up -d --build
```

<http://localhost:8765> を開き、ファイルをドラッグすると変換が始まります。

**文字起こし**を使う場合は、最初にモデルのダウンロードが必要です（約 1.7 GB、1 回だけ。Docker volume に保存されるため、再ビルドしても再ダウンロードは不要です）：

```bash
docker compose run --rm setup
```

> 初回のビルドでは LibreOffice、Tesseract、ffmpeg などをインストールするため、数分かかります。旧形式の Office（`.doc` `.ppt` `.xls`）が不要なら、`docker build --build-arg WITH_LIBREOFFICE=false -t dockshift .` でイメージを小さくできます。

## 書類を Markdown に変換

### 対応形式

| 種類 | 拡張子 |
|---|---|
| 新形式の Office | `.docx` `.pptx` `.xlsx` |
| 旧形式の Office／ODF（LibreOffice を使用） | `.doc` `.ppt` `.xls` `.odt` `.odp` `.ods` |
| その他の書類 | `.pdf` `.html` `.csv` `.json` `.xml` `.epub` `.ipynb` `.msg` `.rtf` `.txt` |
| 画像（OCR を使用） | `.png` `.jpg` `.jpeg` `.tif` `.tiff` `.bmp` `.webp` `.gif` |
| 録音／動画（Whisper を使用） | `.mp3` `.m4a` `.wav` `.flac` `.ogg` `.opus` `.aac` `.mp4` `.mov` など |

変換には Microsoft の [markitdown](https://github.com/microsoft/markitdown) を使い、その後に簡潔化の処理を加えています。

### 簡潔化の内容

- base64 画像と HTML コメントを削除し、画像は代替テキストだけを残す
- PowerPoint のスライド番号 `<!-- Slide number: 3 -->` を `## [S3]` に変換
- ページ番号だけの行（`- 3 -`、`Page 2 of 5`、`第 3 頁`）を削除
- 表の余分な空白を詰め、Excel の `NaN` / `Unnamed: 0` を消し、空の行を削除
- PDF で改行により途切れた中国語の文をつなぎ直す（PDF のみ）
- 連続する空行をまとめ、余分な空白（全角スペースを含む）を詰める

変換が終わると、ファイルごとに変換前後のトークン数が表示されます。1 件ずつプレビュー、コピー、ダウンロードできるほか、「一括ダウンロード」で全件をまとめた `_ALL.md` を取得できます。

### AI で使う

- **AI コーディングアシスタント**：出力された `.md` をプロジェクトに置き、ファイルパスで参照
- **Web 版の AI チャット**：`_ALL.md` をアップロードするか、内容を貼り付け

## スキャン文書の OCR

Tesseract を使用し、**英語、繁体字中国語、簡体字中国語、日本語**を標準で備えています。

**言語は既定で自動検出されます**。認識が必要な最初のページを 4 つの言語でそれぞれ認識し、信頼度が最も高い言語を選んだうえで、文書全体を「その言語＋英語」で認識します。言語を間違えると正解率は 0～60% まで下がり、4 言語を同時に使うと時間が倍かかるうえに精度も落ちるため、この方式を採用しています。検出が違う場合は、Web 画面の「OCR の言語」またはコマンドラインの `--ocr-lang` で指定できます。

| 実測 | 自動検出の結果 | 文字の正解率 |
|---|---|---|
| 繁体字中国語 | 繁体字中国語＋英語 | 97.5% |
| 簡体字中国語（画像／スキャン PDF） | 簡体字中国語＋英語 | 90.4%／100% |
| 日本語（画像／スキャン PDF） | 日本語＋英語 | 100%／100% |
| 英語 | 英語 | 100% |

| モード | 説明 |
|---|---|
| **自動（既定）** | PDF のテキスト層をページごとに確認し、文字がほとんどないページだけを OCR。混在型の PDF も必要なページだけ認識します |
| **すべてのページ** | PDF にテキスト層があるのに、取り出した文字が文字化けする場合に使用 |
| **オフ** | OCR を一切行いません（画像ファイルの変換は失敗します） |

認識の前に低解像度の画像を拡大してノイズを除去し、複数ページを並列で処理します（1 ページ約 2 秒）。OCR を行ったファイルには「OCR 2/5 ページ」のように表示されます。

> **OCR には必ず誤認識があります**。特に太字の見出し、手書き、表、ぼやけたり傾いたりしたスキャンでは注意が必要です。重要な数字は原本で確認してください。

## 録音の文字起こし（Whisper）

「**文字起こし**」タブで使います（「書類 → MD」タブに録音を入れても文字起こしされ、設定はこのタブのものが使われます）。`.mp3` `.m4a` `.wav` `.flac` `.ogg` `.opus` `.aac` `.wma` `.amr` と、動画の `.mp4` `.mov` `.mkv` `.m4v` `.avi` `.webm`（音声のみ使用）に対応しています。

- [faster-whisper](https://github.com/SYSTRAN/faster-whisper)（既定は `large-v3-turbo`）をローカルの CPU で実行
- **中国語と英語の自然な切り替え**：言語を「自動」にすると区間ごとに検出するため、両言語が混ざる会議でも手動の切り替えは不要です。中国語は**台湾の繁体字**で出力されます（OpenCC `s2twp`）。中国語（繁体字／簡体字）、英語、日本語に固定することもできます
- **話者の区別**：[sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx)（pyannote による分割＋3D-Speaker の声紋）で `Speaker 1`、`Speaker 2`…と表示します。人数は自動判定または 2～6 人を指定でき、1 人だけの場合はラベルを付けません
- **タイムスタンプ**：話者の交代と間に合わせて自動で段落を分け、各段落の先頭に `[mm:ss]` を付けます。オフにするとさらにトークンを節約できます
- **マイク録音**：Web 画面で直接録音でき（一時停止・破棄も可能）、停止すると自動で文字起こしが始まります
- 文字起こしには専用の一覧があり、1 件ずつプレビュー、コピー、ダウンロードできるほか、1 つの Markdown にまとめてダウンロードできます
- 文字起こしは CPU を使い切るため一度に 1 件だけ処理し、残りは順番待ちになります。実測の速度は実時間の約 1～1.3 倍です
- モデルが未ダウンロードの場合は、実行すべきコマンドがタブの上部に表示されます

出力例（3 人の会議、中国語と英語の混在。概要の行は常に中国語で出力されます）：

```markdown
# 週會

> 逐字稿（Whisper large-v3-turbo）· 語言 zh+en · 長度 00:39 · 3 位說話者

[00:00] **Speaker 1:** 大家好，我們開始今天的週會，首先請Daniel報告一下project的進度。

[00:07] **Speaker 2:** Thanks, the backend migration is almost done, we finished about 90% of the API tests last week.

[00:15] **Speaker 1:** 很好，那前端的部分呢？上線日期還是3月15號嗎？

[00:21] **Speaker 3:** 前端還需要兩週，我們遇到一些performance的問題，正在最佳化。
```

## リンクの貼り付け

「書類 → MD」タブでは、ファイルを選ぶほかに URL を貼り付けることもできます（一度に複数でも構いません。`http(s)://` のリンクをすべて自動で取り出します）：

- **Web ページ**：内容を取得して Markdown に変換。ページのタイトルをファイル名にし、先頭に元の URL を付けます
- **YouTube**：タイトル、説明、字幕（動画に字幕がある場合）
- **ファイルの URL**：PDF、Office、画像、録音などをダウンロードし、アップロードしたファイルと同じ流れで処理します
- ログインが必要なページ（Google Docs、社内ネットワークなど）は取得できません。先にファイルとしてダウンロードしてからアップロードしてください

## 音声・動画・画像の変換

ファイルをドラッグして出力形式を選ぶと変換されます。1 件ずつ、または「すべてダウンロード (ZIP)」でダウンロードできます。

| タブ | 出力形式 | 調整できる項目 |
|---|---|---|
| 音声 | MP3、M4A (AAC)、AAC、WAV、FLAC、ALAC、OGG (Vorbis)、Opus、AIFF、WMA、AC3 | 先頭／末尾のカット、フェードイン／アウト、ビットレート、サンプリングレート、チャンネル、音量の正規化（EBU R128） |
| 動画 | MP4（H.264／H.265／AV1）、WebM（VP9／AV1）、MOV（H.264／ProRes 422）、MKV、AVI、WMV、GIF、WebP アニメーション | 画質、解像度（4K～360p、縮小のみ）、フレームレート、音声の削除 |
| 画像 | JPG、PNG、WebP、AVIF、HEIC、JPEG XL、GIF、BMP、TIFF、ICO、PDF | 品質、最大サイズ、可逆圧縮（WebP／JPEG XL）、EXIF と GPS の削除 |

- **音声のカット**：時間は `0:15`、`1:02:03`、`83.5`（秒）のように書けます。末尾のカットは最後の数秒を取り除く方式なので、長さの違うファイルをまとめて変換するときにも使えます
- **読み込める形式**：音声タブに動画を入れて音声だけを取り出せます。画像タブは iPhone の HEIC、SVG、PSD、カメラの RAW（DNG、CR2/CR3、NEF、ARW、RAF、ORF、RW2…）に対応しています
- **写真の処理**：EXIF の向き情報に従って自動で回転します。透過画像を JPG／BMP／PDF に変換するときは白い背景を付けます。GIF、WebP、APNG のアニメーションは、対応する形式への変換なら保持されます
- **順番待ちと進捗**：音声・動画は同時に 2 件まで変換し、残りは順番待ちになります。進捗も表示されます
- **一時保存**：変換したファイルは **2 時間後に自動で削除**されます。コンテナを再起動したときも消去されます
- 動画の変換は CPU に大きな負荷がかかり、H.265 と AV1 は H.264 よりかなり遅くなります。長い動画はまず H.264 で試すことをおすすめします

## コマンドラインでの一括変換

任意の場所にあるファイルやフォルダを直接変換できます（初回はイメージが自動でビルドされます）：

```bash
./dockshift.sh ~/Downloads/仕様書.pdf
```

```bash
./dockshift.sh ~/Documents/プロジェクト ~/Documents/プロジェクト_md --merge
```

- 単一のファイル → 同じディレクトリの `md/` に出力
- フォルダ → 既定では `<フォルダ>_md/` に出力し、サブフォルダの構造も保持
- 出力ファイル名には元の拡張子を残します：`報告書.pdf` → `報告書.pdf.md`（`報告書.docx` との重複を避けるため）
- 変更のあったファイルだけを変換します（キャッシュは出力フォルダの `.dockshift-cache.json`）

`input/` にファイルを入れて `docker compose run --rm cli` を実行する方法もあります。結果は `output/` に出力されます。

| オプション | 説明 |
|---|---|
| `--merge` | まとめたファイル `_ALL.md` も出力 |
| `--force` | キャッシュを無視してすべて変換し直す |
| `--repeat-threshold 5` | 5 回以上繰り返す短い行（PDF のヘッダーやフッター）を削除。**全ページにある本文も消える可能性がある**ため、既定ではオフ |
| `--keep-images` | 画像リンクを残す（既定では代替テキストのみ） |
| `--raw` | 簡潔化せず、markitdown の結果をそのまま出力 |
| `--no-header` / `--comment-header` | 先頭の見出しを付けない／代わりに `<!-- src: ファイル名 -->` を使う |
| `--no-join-cjk` | PDF で途切れた中国語の行をつなぎ直さない |
| `--ocr auto\|always\|off` | OCR モード（既定は `auto`） |
| `--ocr-lang auto` | OCR の言語：`auto`、`chi_tra+eng`、`chi_sim+eng`、`jpn+eng`、`eng` |
| `--asr-lang auto` | 録音の言語：`auto`、`zh-Hant`、`zh-Hans`、`en`、`ja` |
| `--speakers auto` | 話者の区別：`auto`、`2`～`6`、`off` |
| `--no-timestamps` | 文字起こしにタイムスタンプを付けない |

## 設定（環境変数）

`docker-compose.yml` の `web` → `environment:` に追加し、`docker compose up -d` を実行します。

| 変数 | 既定値 | 説明 |
|---|---|---|
| `DOCKSHIFT_MAX_MB` | `0` | 1 ファイルの上限サイズ（MB）。`0` は無制限 |
| `DOCKSHIFT_OCR_LANG` | `auto` | OCR の既定の言語。他の言語（韓国語など）は `Dockerfile` に `tesseract-ocr-kor` を追加してから `kor+eng` を指定 |
| `DOCKSHIFT_OCR_PSM` | `4` | レイアウト解析モード。段組み（新聞、2 段組みの論文）では `3` に変更 |
| `DOCKSHIFT_OCR_MAX_PAGES` | `500` | 1 ファイルで OCR する最大ページ数 |
| `DOCKSHIFT_WHISPER_MODEL` | `large-v3-turbo` | Whisper のモデル。`small` は速いものの精度が下がります。変更後は `setup` を再実行 |
| `DOCKSHIFT_ZH_SCRIPT` | `hant` | 中国語を自動検出したときの出力：`hant`（繁体字）または `hans`（簡体字） |
| `DOCKSHIFT_SPEAKER_THRESHOLD` | `0.5` | 話者を分類するしきい値。1 人が 2 人に分かれるときは上げ、別の人が 1 人にまとまるときは下げます |
| `DOCKSHIFT_MEDIA_WORKERS` | `2` | 音声・動画の同時変換数 |
| `DOCKSHIFT_MEDIA_TTL` | `7200` | 変換結果を保持する秒数 |

## プライバシーとセキュリティ

- `127.0.0.1:8765` のみで待ち受けるため、LAN 内の他のコンピュータからは接続できません
- 変換はすべてローカルのコンテナ内で行われます。ネットワークを使うのは、リンクの貼り付けと最初のモデルのダウンロードだけです
- アップロードした書類は変換後すぐに削除され、音声・動画・画像の変換結果は 2 時間後に削除されます
- コンテナは非 root ユーザー、読み取り専用のファイルシステムで動作し、コマンドラインモードはネットワークに一切接続しません（`--network none`）
- Font Awesome のアイコンはビルド時にイメージへ組み込むため、実行時に外部ネットワークへ接続しません
- マイク録音にはブラウザの許可が必要で、`localhost` または HTTPS でのみ使えます

## メンテナンス用コマンド

| 操作 | コマンド |
|---|---|
| 状態を確認 | `docker compose ps` |
| ログを表示 | `docker compose logs -f web` |
| 停止 | `docker compose down` |
| コードの更新後に再デプロイ | `docker compose up -d --build` |
| モデルを再ダウンロード | `docker compose run --rm setup` |

`restart: unless-stopped` を設定しているため、Docker Desktop の起動時に自動で起動します（Docker Desktop で *Start Docker Desktop when you sign in* を有効にしてください）。

## 既知の制限

- OCR の結果に誤字が含まれるのは正常です。グラフやフローチャートなど、画像の内容は文字に変換されません
- 複雑なレイアウトの PDF（段組み、ページをまたぐ表）は構造が崩れることがあります。重要な書類は抜き取りで確認してください
- 複数の人が同時に話す、声が似ている、マイクとの距離が大きく違うといった場合は、話者を間違えやすくなります。人名や専門用語にも誤字が出ることがあります
- 表示されるトークン数は `cl100k` エンコーディングによる推定値で、比較用です。各 AI の実際の値とは異なります
- 文字起こしは CPU で実行するため、長い録音には時間がかかります

## プロジェクト構成

```
.
├── Dockerfile             イメージの定義（Python 3.12、LibreOffice、Tesseract、ffmpeg）
├── docker-compose.yml     web（Web 画面）、cli（一括変換）、setup（モデルのダウンロード）の 3 サービス
├── dockshift.sh           コマンドライン用のラッパースクリプト
├── requirements.txt
├── app/
│   ├── server.py          FastAPI の Web サーバーと API
│   ├── convert.py         書類の Markdown 変換と簡潔化、コマンドラインの入口
│   ├── ocr.py             Tesseract OCR と言語検出
│   ├── audio.py           Whisper の文字起こし、話者の区別、モデルのダウンロード
│   ├── media.py           音声／動画／画像の変換とジョブキュー
│   ├── fetch.py           URL のダウンロード
│   ├── errors.py          エラーコードとメッセージ
│   └── static/            Web 画面（HTML、CSS、JS、アイコン）
└── branding/              ロゴ（SVG、PNG、favicon）
```

## ライセンス

[MIT License](LICENSE)

使用しているオープンソースコンポーネントには、それぞれのライセンスが適用されます：markitdown（MIT）、faster-whisper（MIT）、sherpa-onnx（Apache-2.0）、Tesseract（Apache-2.0）、ffmpeg（LGPL/GPL）、LibreOffice（MPL-2.0）、Font Awesome Free（アイコン CC BY 4.0、フォント SIL OFL 1.1）。
