@echo off
echo =======================================================
echo   StrongTerm - Gathering Resources from sbemail marathon
echo =======================================================

where yt-dlp >nul 2>nul
if %errorlevel% neq 0 (
    echo [!] yt-dlp not found. Attempting install via pip...
    pip install yt-dlp
)

where ffmpeg >nul 2>nul
if %errorlevel% neq 0 (
    echo [!] ffmpeg not found in PATH.
    echo     Please install ffmpeg using: winget install Gyan.FFmpeg
    echo     Or download it from https://ffmpeg.org and add to PATH.
    pause
    exit /b 1
)

python extract_resources.py
pause
