#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

FFMPEG_EXE="$(command -v ffmpeg || true)"
FFPROBE_EXE="$(command -v ffprobe || true)"
if [[ -z "$FFMPEG_EXE" || -z "$FFPROBE_EXE" ]]; then
  echo "FFmpeg/FFprobe were not found. Install them first with: brew install ffmpeg" >&2
  exit 1
fi

python -m pip install --upgrade pip
python -m pip install -r requirements-build.txt
python -m PyInstaller \
  --noconfirm --clean --windowed --name "MusicFinderApp" \
  --icon "music_finder.icns" \
  --collect-all shazamio --collect-all yt_dlp --collect-all certifi \
  --add-binary "$FFMPEG_EXE:." --add-binary "$FFPROBE_EXE:." \
  gui.py

echo "Build complete: dist/MusicFinderApp.app"
