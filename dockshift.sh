#!/usr/bin/env bash
# 用法：./dockshift.sh <來源檔案或資料夾> [輸出資料夾] [其他選項...]
#   ./dockshift.sh ~/Downloads/規格書.pdf
#   ./dockshift.sh ~/Documents/專案資料 ~/Documents/專案資料_md --merge
set -euo pipefail

if [ $# -lt 1 ]; then
  sed -n '2,4p' "$0"; exit 1
fi

SRC="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
if [ $# -ge 2 ] && [[ "$2" != --* ]]; then OUT="$2"; shift 2; else OUT="${SRC%/}_md"; [ -f "$SRC" ] && OUT="$(dirname "$SRC")/md"; shift 1; fi
mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"

if ! docker image inspect dockshift:latest >/dev/null 2>&1; then
  echo "首次使用，建置映像中…"; docker build -t dockshift:latest "$(dirname "$0")"
fi

if [ -f "$SRC" ]; then
  MOUNT=(-v "$(dirname "$SRC"):/data/input:ro"); TARGET="/data/input/$(basename "$SRC")"
else
  MOUNT=(-v "$SRC:/data/input:ro"); TARGET="/data/input"
fi

docker run --rm --network none "${MOUNT[@]}" -v "$OUT:/data/output" dockshift:latest "$TARGET" -o /data/output "$@"
echo "輸出位置：$OUT"
