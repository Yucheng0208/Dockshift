/* 音訊／影片／圖片轉檔分頁。共用 index.html 的 I18N、t、lang、$、store、toast、errText。 */
(() => {
"use strict";

/* ---------------- 文字 ---------------- */
const TXT = {
  "zh-Hant": {
    tabMd: "文件轉 MD", tabAudio: "音訊轉檔", tabVideo: "影片轉檔", tabImage: "圖片轉檔", tabsAria: "功能",
    audioTitle: "音訊轉檔", audioSub: "MP3、AAC、FLAC、WAV、Opus… 常見與新格式互轉，也能從影片取出聲音。",
    videoTitle: "影片轉檔", videoSub: "MP4、H.265、AV1、WebM、MOV… 轉格式、壓縮大小、調整解析度，或做成動圖。",
    imageTitle: "圖片轉檔", imageSub: "JPG、PNG、WebP、AVIF、HEIC、JPEG XL… 包含 iPhone 照片、SVG 與相機 RAW 檔。",
    mInputs: "可讀取 {list}", mTrimStart: "剪掉開頭", mTrimStartHint: "例如 0:15 代表去掉前 15 秒", mTrimEnd: "剪掉結尾", mTrimEndHint: "例如 0:30 代表去掉最後 30 秒", mFade: "淡入淡出", mFadeHint: "開頭與結尾約 2 秒音量漸變，避免突然開始或結束", mTarget: "輸出格式", lossless: "無損",
    mBitrate: "位元率", mBitrateHint: "數字越大音質越好、檔案越大", mAuto: "自動", mKeep: "維持原樣",
    mSampleRate: "取樣率", mSampleRateHint: "一般音樂 44.1 kHz、影片 48 kHz、語音 16 kHz 就夠",
    mChannels: "聲道", mMono: "單聲道", mStereo: "立體聲",
    mNormalize: "音量標準化", mNormalizeHint: "把忽大忽小的音量調整到一致（EBU R128）",
    mQuality: "畫質", mQHigh: "高畫質（檔案較大）", mQMed: "標準", mQSmall: "小檔案",
    mResolution: "解析度", mResHint: "只會縮小、不會放大；直式影片同樣適用",
    mFps: "影格率", mRemoveAudio: "移除聲音", mRemoveAudioHint: "輸出無聲影片",
    mImgQuality: "品質", mImgQualityHint: "數字越大越清楚、檔案越大",
    mMaxSize: "最大尺寸", mMaxSizeHint: "長邊超過時等比例縮小", mPx: "{n} px",
    mLossless: "無損壓縮", mLosslessHint: "只適用 WebP、JPEG XL；畫質完全不變",
    mStrip: "移除拍攝資訊", mStripHint: "刪除 EXIF（含 GPS 位置、相機型號）",
    mUploading: "上傳中 {p}%", mQueued: "排隊中", mConverting: "轉檔中 {p}%", mConvertingNoP: "轉檔中…",
    mDownload: "下載", mCancel: "取消", mRemove: "移除", mZip: "全部下載 (ZIP)", mClear: "清除",
    mSummary: "完成 {d}", mActive: "進行中 {n}", mSmaller: "小 {p}%", mLarger: "大 {p}%",
    mBusy: "還有檔案在轉檔，確定要離開嗎？", mFiles: "檔案",
    errMsg: { job_not_found: "找不到這個轉檔工作，可能已過期（2 小時）", no_audio_stream: "這個檔案裡沒有聲音",
              no_video_stream: "這個檔案裡沒有影像", media_failed: "轉檔失敗：{detail}", trim_too_long: "剪掉的長度超過音檔長度（{duration}）", bad_time: "時間格式不正確：{value}（請用 1:23 或 83）" },
    desc: {
      mp3: "相容性最好，幾乎所有裝置都能播", m4a: "音質比 MP3 好，Apple 裝置與手機常用", aac: "純 AAC 串流，部分播放器與廣播使用",
      wav: "未壓縮，檔案大，適合剪輯", flac: "無損壓縮，音質不變、比 WAV 小約一半", alac: "Apple 的無損格式，Apple Music 適用",
      ogg: "開放格式，遊戲與 Linux 常用", opus: "目前效率最好的格式，低位元率也清楚", aiff: "Apple 的未壓縮格式，Mac 剪輯軟體常用",
      wma: "Windows 舊版播放器使用", ac3: "杜比數位，家庭劇院與 DVD 使用",
      mp4: "相容性最好，手機、電腦、網站都能播", hevc: "同畫質檔案約小一半，新手機與 Apple 裝置支援",
      av1: "最新一代格式，檔案最小但轉檔最慢", webm: "網頁用的開放格式", mov: "Apple QuickTime 格式",
      prores: "專業剪輯用，畫質最好、檔案很大", mkv: "可放多音軌與字幕的容器", avi: "舊式格式，給老舊播放器使用",
      wmv: "Windows 舊版播放器使用", gif: "動圖，沒有聲音、最多 256 色", webpanim: "動圖，比 GIF 小很多、顏色更好",
      jpg: "相容性最好，適合照片", png: "無損、支援透明，適合截圖與圖示", webp: "比 JPG 小約三成，網頁常用",
      avif: "比 WebP 更小，新瀏覽器支援", heic: "iPhone 預設的照片格式", jxl: "新一代格式，畫質好、檔案小",
      bmp: "未壓縮點陣圖", tiff: "印刷與掃描常用，無損", ico: "網站與 Windows 圖示（內含多種尺寸）", pdf: "把圖片存成 PDF 文件",
    },
  },
  "zh-Hans": {
    tabMd: "文档转 MD", tabAudio: "音频转换", tabVideo: "视频转换", tabImage: "图片转换", tabsAria: "功能",
    audioTitle: "音频转换", audioSub: "MP3、AAC、FLAC、WAV、Opus… 常见与新格式互转，也能从视频提取声音。",
    videoTitle: "视频转换", videoSub: "MP4、H.265、AV1、WebM、MOV… 转格式、压缩大小、调整分辨率，或做成动图。",
    imageTitle: "图片转换", imageSub: "JPG、PNG、WebP、AVIF、HEIC、JPEG XL… 包括 iPhone 照片、SVG 与相机 RAW 文件。",
    mInputs: "可读取 {list}", mTrimStart: "剪掉开头", mTrimStartHint: "例如 0:15 表示去掉前 15 秒", mTrimEnd: "剪掉结尾", mTrimEndHint: "例如 0:30 表示去掉最后 30 秒", mFade: "淡入淡出", mFadeHint: "开头与结尾约 2 秒音量渐变，避免突然开始或结束", mTarget: "输出格式", lossless: "无损",
    mBitrate: "码率", mBitrateHint: "数字越大音质越好、文件越大", mAuto: "自动", mKeep: "保持原样",
    mSampleRate: "采样率", mSampleRateHint: "一般音乐 44.1 kHz、视频 48 kHz、语音 16 kHz 就够",
    mChannels: "声道", mMono: "单声道", mStereo: "立体声",
    mNormalize: "音量标准化", mNormalizeHint: "把忽大忽小的音量调整到一致（EBU R128）",
    mQuality: "画质", mQHigh: "高画质（文件较大）", mQMed: "标准", mQSmall: "小文件",
    mResolution: "分辨率", mResHint: "只会缩小、不会放大；竖屏视频同样适用",
    mFps: "帧率", mRemoveAudio: "移除声音", mRemoveAudioHint: "输出无声视频",
    mImgQuality: "质量", mImgQualityHint: "数字越大越清晰、文件越大",
    mMaxSize: "最大尺寸", mMaxSizeHint: "长边超过时等比例缩小", mPx: "{n} px",
    mLossless: "无损压缩", mLosslessHint: "仅适用 WebP、JPEG XL；画质完全不变",
    mStrip: "移除拍摄信息", mStripHint: "删除 EXIF（含 GPS 位置、相机型号）",
    mUploading: "上传中 {p}%", mQueued: "排队中", mConverting: "转换中 {p}%", mConvertingNoP: "转换中…",
    mDownload: "下载", mCancel: "取消", mRemove: "移除", mZip: "全部下载 (ZIP)", mClear: "清除",
    mSummary: "完成 {d}", mActive: "进行中 {n}", mSmaller: "小 {p}%", mLarger: "大 {p}%",
    mBusy: "还有文件在转换，确定要离开吗？", mFiles: "文件",
    errMsg: { job_not_found: "找不到这个转换任务，可能已过期（2 小时）", no_audio_stream: "这个文件里没有声音",
              no_video_stream: "这个文件里没有画面", media_failed: "转换失败：{detail}", trim_too_long: "剪掉的长度超过音频长度（{duration}）", bad_time: "时间格式不正确：{value}（请用 1:23 或 83）" },
    desc: {
      mp3: "兼容性最好，几乎所有设备都能播放", m4a: "音质比 MP3 好，Apple 设备与手机常用", aac: "纯 AAC 流，部分播放器与广播使用",
      wav: "未压缩，文件大，适合剪辑", flac: "无损压缩，音质不变、比 WAV 小约一半", alac: "Apple 的无损格式，Apple Music 适用",
      ogg: "开放格式，游戏与 Linux 常用", opus: "目前效率最高的格式，低码率也清晰", aiff: "Apple 的未压缩格式，Mac 剪辑软件常用",
      wma: "Windows 旧版播放器使用", ac3: "杜比数字，家庭影院与 DVD 使用",
      mp4: "兼容性最好，手机、电脑、网站都能播放", hevc: "同画质文件约小一半，新手机与 Apple 设备支持",
      av1: "最新一代格式，文件最小但转换最慢", webm: "网页用的开放格式", mov: "Apple QuickTime 格式",
      prores: "专业剪辑用，画质最好、文件很大", mkv: "可放多音轨与字幕的容器", avi: "旧式格式，给老旧播放器使用",
      wmv: "Windows 旧版播放器使用", gif: "动图，没有声音、最多 256 色", webpanim: "动图，比 GIF 小很多、颜色更好",
      jpg: "兼容性最好，适合照片", png: "无损、支持透明，适合截图与图标", webp: "比 JPG 小约三成，网页常用",
      avif: "比 WebP 更小，新浏览器支持", heic: "iPhone 默认的照片格式", jxl: "新一代格式，画质好、文件小",
      bmp: "未压缩位图", tiff: "印刷与扫描常用，无损", ico: "网站与 Windows 图标（包含多种尺寸）", pdf: "把图片存成 PDF 文档",
    },
  },
  en: {
    tabMd: "Docs → MD", tabAudio: "Audio", tabVideo: "Video", tabImage: "Images", tabsAria: "Tools",
    audioTitle: "Audio Converter", audioSub: "Convert between MP3, AAC, FLAC, WAV, Opus and more — or pull the audio out of a video.",
    videoTitle: "Video Converter", videoSub: "MP4, H.265, AV1, WebM, MOV and more. Change format, shrink file size, resize, or make an animation.",
    imageTitle: "Image Converter", imageSub: "JPG, PNG, WebP, AVIF, HEIC, JPEG XL and more — including iPhone photos, SVG and camera RAW.",
    mInputs: "Reads {list}", mTrimStart: "Trim Start", mTrimStartHint: "For example, 0:15 removes the first 15 seconds", mTrimEnd: "Trim End", mTrimEndHint: "For example, 0:30 removes the last 30 seconds", mFade: "Fade In and Out", mFadeHint: "Ramps the volume over about 2 seconds so it doesn’t start or stop abruptly", mTarget: "Output Format", lossless: "lossless",
    mBitrate: "Bitrate", mBitrateHint: "Higher sounds better but makes bigger files", mAuto: "Automatic", mKeep: "Keep original",
    mSampleRate: "Sample Rate", mSampleRateHint: "44.1 kHz for music, 48 kHz for video, 16 kHz is enough for speech",
    mChannels: "Channels", mMono: "Mono", mStereo: "Stereo",
    mNormalize: "Normalize Volume", mNormalizeHint: "Even out loud and quiet parts (EBU R128)",
    mQuality: "Quality", mQHigh: "High (larger file)", mQMed: "Standard", mQSmall: "Small file",
    mResolution: "Resolution", mResHint: "Only scales down, never up. Works for vertical video too.",
    mFps: "Frame Rate", mRemoveAudio: "Remove Audio", mRemoveAudioHint: "Output a silent video",
    mImgQuality: "Quality", mImgQualityHint: "Higher looks sharper but makes bigger files",
    mMaxSize: "Maximum Size", mMaxSizeHint: "Scales down proportionally if the long side is larger", mPx: "{n} px",
    mLossless: "Lossless", mLosslessHint: "WebP and JPEG XL only. Quality stays exactly the same.",
    mStrip: "Remove Photo Details", mStripHint: "Delete EXIF data, including GPS location and camera model",
    mUploading: "Uploading {p}%", mQueued: "Waiting", mConverting: "Converting {p}%", mConvertingNoP: "Converting…",
    mDownload: "Download", mCancel: "Cancel", mRemove: "Remove", mZip: "Download All (ZIP)", mClear: "Clear",
    mSummary: "{d} done", mActive: "{n} in progress", mSmaller: "{p}% smaller", mLarger: "{p}% larger",
    mBusy: "Files are still converting. Leave anyway?", mFiles: "Files",
    errMsg: { job_not_found: "This conversion couldn’t be found. It may have expired (after 2 hours).",
              no_audio_stream: "This file has no audio", no_video_stream: "This file has no video",
              media_failed: "Conversion failed: {detail}", trim_too_long: "You’re trimming more than the whole recording ({duration})", bad_time: "Invalid time: {value}. Use a format like 1:23 or 83." },
    desc: {
      mp3: "Plays almost everywhere", m4a: "Better sound than MP3; common on Apple devices and phones", aac: "Raw AAC stream used by some players and broadcasts",
      wav: "Uncompressed and large; good for editing", flac: "Lossless and about half the size of WAV", alac: "Apple’s lossless format, for Apple Music",
      ogg: "Open format common in games and on Linux", opus: "The most efficient format; clear even at low bitrates", aiff: "Apple’s uncompressed format for Mac editing apps",
      wma: "For older Windows players", ac3: "Dolby Digital, for home theater and DVD",
      mp4: "Plays on phones, computers and websites", hevc: "About half the size at the same quality; newer phones and Apple devices",
      av1: "Newest format; smallest files but slowest to convert", webm: "Open format for the web", mov: "Apple QuickTime format",
      prores: "For professional editing; best quality, very large", mkv: "Container that holds multiple audio tracks and subtitles", avi: "Legacy format for old players",
      wmv: "For older Windows players", gif: "Animation with no sound, up to 256 colors", webpanim: "Animation far smaller than GIF with better color",
      jpg: "Works everywhere; best for photos", png: "Lossless with transparency; best for screenshots and icons", webp: "About 30% smaller than JPG; common on the web",
      avif: "Even smaller than WebP; supported by newer browsers", heic: "The iPhone’s default photo format", jxl: "Next-generation format with great quality and small files",
      bmp: "Uncompressed bitmap", tiff: "Lossless; used for print and scanning", ico: "Website and Windows icons (several sizes inside)", pdf: "Save images as a PDF document",
    },
  },
  ja: {
    tabMd: "書類 → MD", tabAudio: "音声変換", tabVideo: "動画変換", tabImage: "画像変換", tabsAria: "機能",
    audioTitle: "音声変換", audioSub: "MP3、AAC、FLAC、WAV、Opus など定番と新しい形式を相互変換。動画から音声だけ取り出すこともできます。",
    videoTitle: "動画変換", videoSub: "MP4、H.265、AV1、WebM、MOV など。形式の変換、容量の圧縮、解像度の変更、アニメーション作成に。",
    imageTitle: "画像変換", imageSub: "JPG、PNG、WebP、AVIF、HEIC、JPEG XL など。iPhone の写真、SVG、カメラの RAW にも対応。",
    mInputs: "読み込み可能：{list}", mTrimStart: "先頭をカット", mTrimStartHint: "例：0:15 で最初の 15 秒を削除", mTrimEnd: "末尾をカット", mTrimEndHint: "例：0:30 で最後の 30 秒を削除", mFade: "フェードイン／アウト", mFadeHint: "始まりと終わりの約 2 秒で音量を徐々に変えます", mTarget: "出力形式", lossless: "ロスレス",
    mBitrate: "ビットレート", mBitrateHint: "大きいほど高音質、ファイルも大きくなります", mAuto: "自動", mKeep: "元のまま",
    mSampleRate: "サンプリングレート", mSampleRateHint: "音楽は 44.1 kHz、動画は 48 kHz、音声は 16 kHz で十分です",
    mChannels: "チャンネル", mMono: "モノラル", mStereo: "ステレオ",
    mNormalize: "音量の正規化", mNormalizeHint: "大きさがばらつく音量をそろえます（EBU R128）",
    mQuality: "画質", mQHigh: "高画質（ファイル大）", mQMed: "標準", mQSmall: "小さいファイル",
    mResolution: "解像度", mResHint: "縮小のみで拡大はしません。縦長の動画にも対応",
    mFps: "フレームレート", mRemoveAudio: "音声を削除", mRemoveAudioHint: "無音の動画を出力します",
    mImgQuality: "品質", mImgQualityHint: "大きいほど鮮明、ファイルも大きくなります",
    mMaxSize: "最大サイズ", mMaxSizeHint: "長辺が超える場合は縦横比を保って縮小", mPx: "{n} px",
    mLossless: "ロスレス圧縮", mLosslessHint: "WebP と JPEG XL のみ。画質はまったく変わりません",
    mStrip: "撮影情報を削除", mStripHint: "EXIF（GPS の位置情報やカメラの機種など）を削除します",
    mUploading: "アップロード中 {p}%", mQueued: "待機中", mConverting: "変換中 {p}%", mConvertingNoP: "変換中…",
    mDownload: "ダウンロード", mCancel: "キャンセル", mRemove: "削除", mZip: "すべてダウンロード (ZIP)", mClear: "クリア",
    mSummary: "{d} 件完了", mActive: "{n} 件処理中", mSmaller: "{p}% 小さく", mLarger: "{p}% 大きく",
    mBusy: "変換中のファイルがあります。ページを離れますか？", mFiles: "ファイル",
    errMsg: { job_not_found: "この変換が見つかりません。有効期限（2 時間）が切れた可能性があります",
              no_audio_stream: "このファイルには音声がありません", no_video_stream: "このファイルには映像がありません",
              media_failed: "変換できませんでした：{detail}", trim_too_long: "カットする長さが音声の長さ（{duration}）を超えています", bad_time: "時刻の形式が正しくありません：{value}（1:23 や 83 のように入力してください）" },
    desc: {
      mp3: "ほぼすべての機器で再生できます", m4a: "MP3 より高音質。Apple 製品やスマートフォンで定番", aac: "AAC のストリーム。一部のプレーヤーや放送で使用",
      wav: "非圧縮で大きい。編集向け", flac: "ロスレス圧縮。WAV の約半分のサイズ", alac: "Apple のロスレス形式。Apple Music 向け",
      ogg: "オープンな形式。ゲームや Linux で定番", opus: "最も効率のよい形式。低ビットレートでもクリア", aiff: "Apple の非圧縮形式。Mac の編集ソフトで定番",
      wma: "古い Windows のプレーヤー向け", ac3: "ドルビーデジタル。ホームシアターや DVD 向け",
      mp4: "スマホ、パソコン、Web で再生できます", hevc: "同じ画質でサイズは約半分。新しいスマホや Apple 製品が対応",
      av1: "最新の形式。最小サイズだが変換は最も遅い", webm: "Web 向けのオープンな形式", mov: "Apple QuickTime 形式",
      prores: "プロの編集向け。最高画質でサイズは非常に大きい", mkv: "複数の音声トラックや字幕を入れられるコンテナ", avi: "古いプレーヤー向けの旧形式",
      wmv: "古い Windows のプレーヤー向け", gif: "アニメーション。音声なし、最大 256 色", webpanim: "GIF よりずっと小さく色もきれいなアニメーション",
      jpg: "どこでも使えます。写真向け", png: "ロスレスで透過に対応。スクリーンショットやアイコン向け", webp: "JPG より約 3 割小さい。Web で定番",
      avif: "WebP よりさらに小さい。新しいブラウザが対応", heic: "iPhone の標準の写真形式", jxl: "次世代形式。高画質で小さい",
      bmp: "非圧縮のビットマップ", tiff: "ロスレス。印刷やスキャンで使用", ico: "Web サイトと Windows のアイコン（複数サイズ入り）", pdf: "画像を PDF 文書として保存",
    },
  },
};
for (const [l, d] of Object.entries(TXT)) {
  if (!I18N[l]) continue;
  const { errMsg, ...rest } = d;
  Object.assign(I18N[l], rest);
  I18N[l].errMsg = { ...(I18N[l].errMsg || {}), ...errMsg };
}
const TIME_RE = /^\d+(\.\d+)?$|^\d+:[0-5]?\d(\.\d+)?$|^\d+:[0-5]?\d:[0-5]?\d(\.\d+)?$/;
const desc = (key) => (I18N[lang].desc || {})[key] ?? I18N["zh-Hant"].desc[key] ?? "";

/* ---------------- 分頁設定 ---------------- */
const opt = (v, k, raw) => ({ v, k, raw });
const KINDS = {
  audio: {
    icon: "fa-music", ft: "fa-file-audio", cls: "audio", def: "mp3",
    rows: [
      { id: "trim_start", type: "time", icon: "fa-backward-step", color: "pink", label: "mTrimStart", hint: "mTrimStartHint", def: "", persist: false },
      { id: "trim_end", type: "time", icon: "fa-forward-step", color: "pink", label: "mTrimEnd", hint: "mTrimEndHint", def: "", persist: false },
      { id: "fade", type: "switch", icon: "fa-arrow-trend-up", color: "pink", label: "mFade", hint: "mFadeHint", def: false },
      { id: "bitrate", type: "select", icon: "fa-gauge-high", color: "indigo", label: "mBitrate", hint: "mBitrateHint", def: "auto",
        options: [opt("auto", "mAuto"), ...[64, 96, 128, 160, 192, 256, 320].map(n => opt(String(n), null, `${n} kbps`))],
        off: (o) => o.lossless },
      { id: "sample_rate", type: "select", icon: "fa-wave-square", color: "teal", label: "mSampleRate", hint: "mSampleRateHint", def: "keep",
        options: [opt("keep", "mKeep"), ...[48000, 44100, 32000, 22050, 16000].map(n => opt(String(n), null, `${n / 1000} kHz`))] },
      { id: "channels", type: "select", icon: "fa-headphones", color: "orange", label: "mChannels", def: "keep",
        options: [opt("keep", "mKeep"), opt("2", "mStereo"), opt("1", "mMono")] },
      { id: "normalize", type: "switch", icon: "fa-volume-high", color: "pink", label: "mNormalize", hint: "mNormalizeHint", def: false },
    ],
  },
  video: {
    icon: "fa-film", ft: "fa-file-video", cls: "video", def: "mp4",
    rows: [
      { id: "quality", type: "select", icon: "fa-sliders", color: "indigo", label: "mQuality", def: "medium",
        options: [opt("high", "mQHigh"), opt("medium", "mQMed"), opt("small", "mQSmall")], off: (o) => o.id === "mov-prores" },
      { id: "resolution", type: "select", icon: "fa-expand", color: "teal", label: "mResolution", hint: "mResHint", def: "keep",
        options: [opt("keep", "mKeep"), opt("2160", null, "4K (2160p)"), ...["1440", "1080", "720", "480", "360"].map(n => opt(n, null, `${n}p`))] },
      { id: "fps", type: "select", icon: "fa-gauge", color: "orange", label: "mFps", def: "keep",
        options: [opt("keep", "mKeep"), ...["60", "30", "24", "15", "12"].map(n => opt(n, null, `${n} fps`))] },
      { id: "audio", type: "switch", icon: "fa-volume-xmark", color: "pink", label: "mRemoveAudio", hint: "mRemoveAudioHint", def: false,
        off: (o) => o.id === "gif" || o.id === "webp", value: (on) => on ? "remove" : "keep" },
    ],
  },
  image: {
    icon: "fa-image", ft: "fa-file-image", cls: "image", def: "jpg",
    rows: [
      { id: "quality", type: "range", icon: "fa-sliders", color: "indigo", label: "mImgQuality", hint: "mImgQualityHint", def: 85,
        off: (o, s) => o.lossless || ["ico", "pdf"].includes(o.id) || (s.lossless && ["webp", "jxl"].includes(o.id)) },
      { id: "max_size", type: "select", icon: "fa-expand", color: "teal", label: "mMaxSize", hint: "mMaxSizeHint", def: "keep",
        options: [opt("keep", "mKeep"), ...["3840", "2560", "1920", "1280", "1024", "800", "512", "256"].map(n => opt(n, null, `${n} px`))] },
      { id: "lossless", type: "switch", icon: "fa-gem", color: "orange", label: "mLossless", hint: "mLosslessHint", def: false,
        off: (o) => !["webp", "jxl"].includes(o.id) },
      { id: "strip_meta", type: "switch", icon: "fa-location-dot", color: "pink", label: "mStrip", hint: "mStripHint", def: false },
    ],
  },
};

let FORMATS = null;
const views = {};
const items = [];       // 所有分頁的工作
let seq = 0, uploading = 0;
const MAX_UPLOADS = 2;
const upQueue = [];

const fmtSize = (b) => {
  if (b == null) return "";
  const u = ["B", "KB", "MB", "GB", "TB"]; let i = 0;
  while (b >= 1024 && i < u.length - 1) { b /= 1024; i++; }
  return `${b.toFixed(i && b < 10 ? 1 : 0)} ${u[i]}`;
};
const esc = (s) => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const extOfName = (n) => { const i = n.lastIndexOf("."); return i > 0 ? n.slice(i).toLowerCase() : ""; };

/* ---------------- 建立分頁畫面 ---------------- */
function buildView(kind) {
  const K = KINDS[kind];
  const v = document.createElement("div");
  v.className = "view mview"; v.id = "view-" + kind; v.hidden = true; v.dataset.kind = kind;
  v.innerHTML = `
  <section class="hero mhero">
    <div class="mhero-icon ${K.cls}"><i class="fa-solid ${K.icon}" aria-hidden="true"></i></div>
    <h1 data-i18n="${kind}Title"></h1>
    <p data-i18n="${kind}Sub"></p>
  </section>
  <section class="card mdrop" tabindex="0" role="button" data-i18n-aria="dropAria">
    <div class="icon ${K.cls}"><i class="fa-solid fa-arrow-up-from-bracket" aria-hidden="true"></i></div>
    <h2 data-i18n="dropTitle"></h2>
    <p class="or" data-i18n="dropOr"></p>
    <span class="btn primary"><i class="fa-regular fa-folder-open" aria-hidden="true"></i><span data-i18n="choose"></span></span>
    <p class="formats minputs"></p>
  </section>
  <input type="file" multiple hidden class="mpicker">
  <h3 class="section-title"><i class="fa-solid fa-sliders" aria-hidden="true"></i><span data-i18n="settings"></span></h3>
  <section class="card group msettings">
    <div class="row-set">
      <div class="ico"><i class="fa-solid fa-right-left" aria-hidden="true"></i></div>
      <label class="label"><span data-i18n="mTarget"></span><small class="mdesc"></small></label>
      <span class="select-wrap"><select class="mtarget"></select></span>
    </div>
  </section>
  <div class="mfiles" hidden>
    <div class="mbar">
      <h3 class="section-title"><i class="fa-regular fa-folder-open" aria-hidden="true"></i><span data-i18n="mFiles"></span><span class="msum"></span></h3>
      <button class="btn mclear"><i class="fa-solid fa-trash-can" aria-hidden="true"></i><span data-i18n="mClear"></span></button>
      <button class="btn primary mzip"><i class="fa-solid fa-file-zipper" aria-hidden="true"></i><span data-i18n="mZip"></span></button>
    </div>
    <section class="card group mlist" aria-live="polite"></section>
  </div>`;
  const settings = v.querySelector(".msettings");
  for (const r of K.rows) {
    const row = document.createElement("div");
    row.className = "row-set"; row.dataset.opt = r.id;
    const fid = `m-${kind}-${r.id}`;
    let ctl = "";
    if (r.type === "select") ctl = `<span class="select-wrap"><select id="${fid}"></select></span>`;
    if (r.type === "switch") ctl = `<span class="switch"><input type="checkbox" id="${fid}" role="switch"><span></span></span>`;
    if (r.type === "range") ctl = `<span class="mrange"><input type="range" id="${fid}" min="1" max="100" step="1"><output></output></span>`;
    if (r.type === "time") ctl = `<input class="mtime" type="text" id="${fid}" inputmode="decimal" placeholder="0:00" autocomplete="off" spellcheck="false">`;
    row.innerHTML = `<div class="ico ${r.color}"><i class="fa-solid ${r.icon}" aria-hidden="true"></i></div>
      <label class="label" for="${fid}"><span data-i18n="${r.label}"></span>${r.hint ? `<small data-i18n="${r.hint}"></small>` : ""}</label>${ctl}`;
    settings.append(row);
    const el = row.querySelector("input, select");
    const saved = r.persist === false ? null : store.get(`m.${kind}.${r.id}`);
    if (r.type === "switch") el.checked = saved !== null ? saved === "1" : r.def;
    if (r.type === "range") { el.value = saved ?? r.def; row.querySelector("output").textContent = el.value; }
    el.addEventListener("input", () => {
      if (r.type === "time") el.classList.toggle("invalid", !!el.value.trim() && !TIME_RE.test(el.value.trim()));
      if (r.persist !== false) store.set(`m.${kind}.${r.id}`, r.type === "switch" ? (el.checked ? "1" : "0") : el.value);
      if (r.type === "range") row.querySelector("output").textContent = el.value;
      refreshRows(kind);
    });
  }
  const tgt = v.querySelector(".mtarget");
  tgt.addEventListener("change", () => { store.set(`m.${kind}.target`, tgt.value); refreshRows(kind); });

  const picker = v.querySelector(".mpicker"), drop = v.querySelector(".mdrop");
  drop.addEventListener("click", () => picker.click());
  drop.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); picker.click(); } });
  picker.addEventListener("change", () => { addMedia(kind, picker.files); picker.value = ""; });
  v.querySelector(".mzip").addEventListener("click", () => zipAll(kind));
  v.querySelector(".mclear").addEventListener("click", () => clearAll(kind));
  document.querySelector("main footer").before(v);
  views[kind] = v;
  return v;
}

function fillSelects(kind) {
  const v = views[kind], K = KINDS[kind];
  const tgt = v.querySelector(".mtarget");
  const cur = tgt.value || store.get(`m.${kind}.target`) || K.def;
  tgt.innerHTML = "";
  for (const o of (FORMATS?.[kind]?.outputs || [])) {
    const el = document.createElement("option");
    el.value = o.id; el.textContent = o.label + (o.lossless ? ` · ${t("lossless")}` : "");
    tgt.append(el);
  }
  tgt.value = [...tgt.options].some(o => o.value === cur) ? cur : K.def;
  for (const r of K.rows.filter(r => r.type === "select")) {
    const sel = v.querySelector(`#m-${kind}-${r.id}`);
    const val = sel.value || store.get(`m.${kind}.${r.id}`) || r.def;
    sel.innerHTML = "";
    for (const o of r.options) {
      const el = document.createElement("option"); el.value = o.v; el.textContent = o.k ? t(o.k) : o.raw; sel.append(el);
    }
    sel.value = [...sel.options].some(o => o.value === val) ? val : r.def;
  }
  const ins = (FORMATS?.[kind]?.inputs || []).join(" ");
  v.querySelector(".minputs").textContent = ins ? t("mInputs", { list: ins }) : "";
  // 加上 MIME 類型：只列副檔名時，macOS 檔案選擇器可能把 HEIC 等格式變灰選不到
  const MIME = { audio: ["audio/*"], video: ["video/*"], image: ["image/*", "image/heic", "image/heif", "image/avif", "image/jxl"] };
  v.querySelector(".mpicker").accept = [...MIME[kind], ...(FORMATS?.[kind]?.inputs || [])].join(",");
  refreshRows(kind);
}

function settingsOf(kind) {
  const v = views[kind], s = {};
  for (const r of KINDS[kind].rows) {
    const el = v.querySelector(`#m-${kind}-${r.id}`);
    s[r.id] = r.type === "switch" ? (r.value ? r.value(el.checked) : el.checked) : r.type === "range" ? +el.value
      : r.type === "time" ? el.value.trim().replace(/：/g, ":") : el.value;
  }
  return s;
}

function refreshRows(kind) {
  const v = views[kind], K = KINDS[kind];
  const id = v.querySelector(".mtarget").value;
  const o = (FORMATS?.[kind]?.outputs || []).find(x => x.id === id) || { id };
  v.querySelector(".mdesc").textContent = desc(o.key || id);
  const s = {};
  for (const r of K.rows) { const el = v.querySelector(`#m-${kind}-${r.id}`); s[r.id] = r.type === "switch" ? el.checked : el.value; }
  for (const r of K.rows) {
    const off = r.off ? r.off(o, s) : false;
    const row = v.querySelector(`[data-opt="${r.id}"]`);
    row.classList.toggle("off", off);
    row.querySelector("input, select").disabled = off;
  }
}

/* ---------------- 工作 ---------------- */
function addMedia(kind, files) {
  for (const file of files) {
    const it = { id: ++seq, kind, file, name: file.name, status: "pending", progress: 0, srcSize: file.size };
    it.target = views[kind].querySelector(".mtarget").value;
    it.opts = settingsOf(kind);
    const ext = extOfName(file.name);
    if (FORMATS && !FORMATS[kind].inputs.includes(ext)) {
      it.status = "error"; it.err = { code: "unsupported_format", params: { ext: ext || "(none)" } };
    } else {
      upQueue.push(it);
    }
    it.el = rowEl(it);
    views[kind].querySelector(".mlist").prepend(it.el);
    items.push(it);
    render(it);
  }
  updateBar(kind);
  pumpUploads();
}

const IMG_PREVIEW = /\.(jpe?g|png|gif|webp|avif|bmp|ico|svg)$/i;
function rowEl(it) {
  const K = KINDS[it.kind];
  const el = document.createElement("div");
  el.className = "file mfile";
  const thumb = it.kind === "image" && IMG_PREVIEW.test(it.name);
  if (thumb) it.thumb = URL.createObjectURL(it.file);
  el.innerHTML = `<div class="file-row">
    <div class="ftype ${K.cls}">${thumb ? `<img alt="" src="${it.thumb}">` : `<i class="fa-regular ${K.ft}" aria-hidden="true"></i>`}</div>
    <div class="finfo"><div class="fname"></div><div class="fmeta"></div><div class="mprog" hidden><span></span></div></div>
    <div class="factions">
      <button class="icon-btn" data-a="dl"><i class="fa-solid fa-arrow-down" aria-hidden="true"></i></button>
      <button class="icon-btn" data-a="x"><i class="fa-solid fa-xmark" aria-hidden="true"></i></button>
    </div></div>`;
  el.querySelector(".fname").textContent = it.name;
  el.querySelector(".fname").title = it.name;
  el.querySelector(".factions").addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    if (b.dataset.a === "dl" && it.status === "done") downloadJob(it);
    if (b.dataset.a === "x") removeItem(it);
  });
  return el;
}

function render(it) {
  const el = it.el, meta = el.querySelector(".fmeta"), bar = el.querySelector(".mprog");
  el.classList.toggle("err", it.status === "error");
  meta.innerHTML = "";
  const add = (cls, text) => { const s = document.createElement("span"); if (cls) s.className = cls; s.textContent = text; meta.append(s); return s; };
  const fmt = (FORMATS?.[it.kind]?.outputs || []).find(o => o.id === it.target);
  const busy = ["pending", "uploading", "queued", "running"].includes(it.status);
  let p = null;
  if (it.status === "pending" || it.status === "queued") add("", t("mQueued"));
  if (it.status === "uploading") { p = it.progress; add("", t("mUploading", { p: Math.floor(it.progress * 100) })); }
  if (it.status === "running") {
    p = it.kind === "image" ? null : it.progress;
    add("", p == null || p <= 0 ? t("mConvertingNoP") : t("mConverting", { p: Math.floor(p * 100) }));
  }
  if (busy) { add("", "→ " + (fmt ? fmt.label : it.target)); add("", fmtSize(it.srcSize)); }
  if (it.status === "done") {
    add("tok", "→ " + it.outName);
    add("", `${fmtSize(it.srcSize)} → ${fmtSize(it.outSize)}`);
    if (it.srcSize && it.outSize) {
      const d = Math.round((1 - it.outSize / it.srcSize) * 100);
      if (d > 0) add("saved", t("mSmaller", { p: d })); else if (d < 0) add("", t("mLarger", { p: -d }));
    }
    if (it.kind === "image" && !it.outThumb && IMG_PREVIEW.test(it.outName || "")) {  // 換成轉檔後的縮圖
      it.outThumb = `/api/media/jobs/${it.jobId}/file`;
      const box = el.querySelector(".ftype"); const img = new Image(); img.alt = "";
      img.onload = () => { box.innerHTML = ""; box.append(img); }; img.src = it.outThumb;
    }
  }
  if (it.status === "error") {
    const s = add("", ""); s.innerHTML = '<i class="fa-solid fa-circle-exclamation" aria-hidden="true"></i> ';
    s.append(errText(it.err));
  }
  bar.hidden = !(busy && it.status !== "pending" && it.status !== "queued");
  bar.classList.toggle("indet", p == null || p <= 0);
  bar.querySelector("span").style.width = p == null ? "" : `${Math.max(2, p * 100)}%`;
  const dl = el.querySelector('[data-a="dl"]'), x = el.querySelector('[data-a="x"]');
  dl.disabled = it.status !== "done";
  dl.title = t("mDownload"); dl.setAttribute("aria-label", t("mDownload") + " " + it.name);
  x.title = busy ? t("mCancel") : t("mRemove"); x.setAttribute("aria-label", x.title + " " + it.name);
}

function pumpUploads() {
  while (uploading < MAX_UPLOADS && upQueue.length) {
    const it = upQueue.shift();
    if (it.status !== "pending") continue;
    uploading++; it.status = "uploading"; render(it);
    const fd = new FormData();
    fd.append("file", it.file); fd.append("kind", it.kind); fd.append("target", it.target);
    fd.append("options", JSON.stringify(it.opts));
    const xhr = new XMLHttpRequest(); it.xhr = xhr;
    xhr.open("POST", "/api/media/jobs");
    xhr.responseType = "json";
    xhr.upload.onprogress = (e) => { if (e.lengthComputable) { it.progress = e.loaded / e.total; render(it); } };
    xhr.onload = () => {
      const d = xhr.response || {};
      if (xhr.status >= 200 && xhr.status < 300) { it.jobId = d.id; apply(it, d); }
      else { it.status = "error"; it.err = d.code ? d : { code: "http", params: { status: xhr.status } }; }
    };
    xhr.onerror = () => { it.status = "error"; it.err = { code: "network" }; };
    xhr.onloadend = () => { it.xhr = null; uploading--; render(it); updateBar(it.kind); pumpUploads(); ensurePolling(); };
    xhr.send(fd);
  }
}

function apply(it, d) {
  it.status = d.status === "canceled" ? "error" : d.status;
  it.progress = d.progress || 0;
  if (d.out_name) { it.outName = d.out_name; it.outSize = d.out_size; }
  if (d.error) it.err = d.error;
}

let pollTimer = null;
function ensurePolling() {
  if (pollTimer) return;
  pollTimer = setInterval(async () => {
    const act = items.filter(i => i.jobId && (i.status === "queued" || i.status === "running"));
    if (!act.length) { clearInterval(pollTimer); pollTimer = null; return; }
    await Promise.all(act.map(async (it) => {
      try {
        const r = await fetch(`/api/media/jobs/${it.jobId}`, { cache: "no-store" });
        const d = await r.json();
        if (!r.ok) { it.status = "error"; it.err = d.code ? d : { code: "http", params: { status: r.status } }; }
        else apply(it, d);
      } catch { /* 下次再試 */ }
      render(it); updateBar(it.kind);
    }));
  }, 800);
}

function clickDownload(href, name) {
  const a = document.createElement("a"); a.href = href; if (name) a.download = name;
  document.body.append(a); a.click(); a.remove();
}
function downloadJob(it) { clickDownload(`/api/media/jobs/${it.jobId}/file`, it.outName); }

function removeItem(it) {
  if (it.xhr) it.xhr.abort();
  if (it.jobId) fetch(`/api/media/jobs/${it.jobId}`, { method: "DELETE" }).catch(() => {});
  const q = upQueue.indexOf(it); if (q >= 0) upQueue.splice(q, 1);
  it.status = "removed";
  if (it.thumb) URL.revokeObjectURL(it.thumb);
  it.el.remove();
  items.splice(items.indexOf(it), 1);
  updateBar(it.kind);
}
function clearAll(kind) { items.filter(i => i.kind === kind).forEach(removeItem); }
function zipAll(kind) {
  const done = items.filter(i => i.kind === kind && i.status === "done");
  if (done.length === 1) return downloadJob(done[0]);
  if (done.length) clickDownload(`/api/media/zip?ids=${done.map(i => i.jobId).join(",")}`, "DockShift.zip");
}

function updateBar(kind) {
  const v = views[kind], mine = items.filter(i => i.kind === kind);
  v.querySelector(".mfiles").hidden = !mine.length;
  const done = mine.filter(i => i.status === "done").length;
  const act = mine.filter(i => ["pending", "uploading", "queued", "running"].includes(i.status)).length;
  v.querySelector(".msum").textContent = " · " + t("mSummary", { d: done }) + (act ? " · " + t("mActive", { n: act }) : "");
  v.querySelector(".mzip").disabled = !done;
  const tab = document.querySelector(`.tabs [data-tab="${kind}"] .tab-count`);
  if (tab) { tab.textContent = act || ""; tab.hidden = !act; }
}

/* ---------------- 分頁切換 ---------------- */
const TABS = ["md", "asr", "audio", "video", "image"];
const MD_TABS = ["md", "asr"];  // 這兩個分頁用 index.html 的轉換流程
function showTab(tab, push = true) {
  if (!TABS.includes(tab)) tab = "md";
  document.body.dataset.tab = tab;
  $("#view-md").hidden = tab !== "md";
  $("#view-asr").hidden = tab !== "asr";
  for (const k of Object.keys(views)) views[k].hidden = k !== tab;
  document.querySelectorAll(".tabs [data-tab]").forEach(b => {
    const on = b.dataset.tab === tab; b.setAttribute("aria-selected", on); b.tabIndex = on ? 0 : -1;
    if (on) b.scrollIntoView({ inline: "nearest", block: "nearest" });  // 手機上分頁列可橫向捲動
  });
  store.set("tab", tab);
  if (push && location.hash !== "#" + tab) history.replaceState(null, "", tab === "md" ? location.pathname : "#" + tab);
  window.scrollTo({ top: 0 });
  if (window.updateDock) updateDock();
}
document.querySelectorAll(".tabs [data-tab]").forEach(b => b.addEventListener("click", () => showTab(b.dataset.tab)));
document.querySelector(".tabs").addEventListener("keydown", (e) => {
  if (!["ArrowLeft", "ArrowRight"].includes(e.key)) return;
  const i = TABS.indexOf(document.body.dataset.tab), n = TABS[(i + (e.key === "ArrowRight" ? 1 : TABS.length - 1)) % TABS.length];
  showTab(n); document.querySelector(`.tabs [data-tab="${n}"]`).focus();
});
window.addEventListener("hashchange", () => showTab(location.hash.slice(1) || "md", false));

/* 拖放：交給目前分頁 */
window.mediaDropEl = () => views[document.body.dataset.tab]?.querySelector(".mdrop") || null;
window.mediaDrop = (files) => {
  const tab = document.body.dataset.tab;
  if (!tab || MD_TABS.includes(tab) || !views[tab]) return false;
  addMedia(tab, files); return true;
};
window.mediaApplyLang = () => {
  for (const k of Object.keys(views)) { fillSelects(k); updateBar(k); }
  items.forEach(render);
};
window.addEventListener("beforeunload", (e) => {
  if (items.some(i => ["pending", "uploading", "queued", "running"].includes(i.status))) { e.preventDefault(); e.returnValue = t("mBusy"); }
});

/* ---------------- 啟動 ---------------- */
for (const k of Object.keys(KINDS)) buildView(k);
applyLang();
showTab(location.hash.slice(1) || store.get("tab") || "md", false);
fetch("/api/media/formats").then(r => r.json()).then(d => {
  FORMATS = d;
  for (const k of Object.keys(KINDS)) fillSelects(k);
}).catch(() => {});
})();
