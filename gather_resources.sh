#!/usr/bin/env bash
set -e

echo "======================================================="
echo "  StrongTerm - Gathering Resources from sbemail marathon"
echo "======================================================="

if ! command -v yt-dlp >/dev/null 2>&1; then
    echo "[!] yt-dlp not found. Attempting to install via pip/apt..."
    pip3 install --user yt-dlp || sudo apt install -y yt-dlp
fi

if ! command -v ffmpeg >/dev/null 2>&1; then
    echo "[!] ffmpeg not found. Installing via apt..."
    sudo apt update && sudo apt install -y ffmpeg
fi

python3 extract_resources.py
echo "[OK] Resource gathering completed."
