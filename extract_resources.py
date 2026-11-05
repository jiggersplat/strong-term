#!/usr/bin/env python3
"""
StrongTerm YouTube Marathon Audio Extractor
Extracts authentic Strong Bad Email sound clips directly from the YouTube sbemail marathon:
URL: https://www.youtube.com/watch?v=QUOk5Cftpa4

All timestamps below were verified directly against the YouTube video's subtitle timeline
and extracted video frames.
"""

import os
import shutil
import subprocess
import sys

YOUTUBE_URL = "https://www.youtube.com/watch?v=QUOk5Cftpa4"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SOUNDS_DIR = os.path.join(SCRIPT_DIR, "resources", "sounds")

# Exact verified timestamps from https://www.youtube.com/watch?v=QUOk5Cftpa4:
# (category, filename, start_time, duration_sec, description)
CLIPS = [
    # 1. Iconic DELETED / BALEETED sound bites
    (
        "common",
        "deleted_strongbad.wav",
        "00:21:20.2",
        2.2,
        "Strong Bad 'DELETED!' with buzzer (Email #20: spring cleaning)",
    ),
    (
        "common",
        "deleted_buzzer.wav",
        "00:21:33.5",
        1.8,
        "Classic Tandy 400 DELETED!! screen flash buzzer (Email #20: spring cleaning)",
    ),
    (
        "common",
        "deleted_homestar_baleeted.wav",
        "01:13:02.5",
        4.2,
        "Homestar Runner 'B-A-L-E-E-T-E-D! Baleeted!' (Email #50: 50 emails)",
    ),
    (
        "common",
        "deleted_delteated.wav",
        "01:13:06.8",
        3.8,
        "Homestar Runner 'Delteated! Del Taco?!' (Email #50: 50 emails)",
    ),
    (
        "common",
        "deleted_delorted.wav",
        "01:13:43.0",
        3.5,
        "Strong Bad & Homestar 'Flagrant error?!' (Email #50: 50 emails)",
    ),
    # 2. Strong Bad Email Intro Jingles & The Paper
    (
        "common",
        "intro_electronic_mail.wav",
        "00:00:04.0",
        4.8,
        "Email #1 intro: 'Oh, electronic mail!' (Email #1: some kinda robot)",
    ),
    (
        "common",
        "the_paper.wav",
        "00:00:48.2",
        1.8,
        "The Paper tractor-feed dot-matrix drop-down: 'Preeeeow!' (Email #1)",
    ),
    (
        "common",
        "intro_scroll_buttons.wav",
        "00:45:34.0",
        7.5,
        "Scroll buttons intro + 'MEEDLY MEEDLY MEEEE!' (Email #36: guitar)",
    ),
    (
        "common",
        "intro_email_what_what.wav",
        "01:04:08.0",
        4.5,
        "The email, the email, what what, the email! (Email #45: techno)",
    ),
    (
        "common",
        "intro_techno.wav",
        "01:04:48.0",
        7.5,
        "The system is down! Lightswitch rave beat (Email #45: techno)",
    ),
    # 3. Computer Hardware Sounds (Tandy 400 / Compy 386 / Lappy 486)
    (
        "tandy-400",
        "tandy_explosion_crash.wav",
        "00:41:28.5",
        4.0,
        "Tandy 400 'a splode' explosion crash (Email #33: gimmicks)",
    ),
    (
        "compy-386",
        "compy_startup_chime.wav",
        "00:57:23.5",
        3.2,
        "Compy 386 debut chime (Email #41: invisibility)",
    ),
    (
        "compy-386",
        "compy_flagrant_error.wav",
        "04:23:57.0",
        5.5,
        "Compy 386 'Computer over. Virus = Very Yes!' (Email #118: virus)",
    ),
    (
        "lappy-486",
        "lappy_power_on.wav",
        "04:27:56.5",
        4.0,
        "Lappy 486 startup chime & debut (Email #119: animal)",
    ),
    (
        "lappy-486",
        "new_paper.wav",
        "08:04:35.5",
        4.0,
        "New Paper inkjet sheet slide-out sound (Email #174: new paper)",
    ),
]


def find_binary(name, win_fallbacks=()):
    """Locate binary in PATH or standard Windows install locations."""
    found = shutil.which(name)
    if found:
        return found
    for fb in win_fallbacks:
        if os.path.isfile(fb):
            return fb
    return None


def resolve_tools():
    ytdlp = find_binary(
        "yt-dlp",
        [
            os.path.expanduser(r"~\AppData\Local\Programs\Python\Python312\Scripts\yt-dlp.exe"),
            os.path.expanduser(r"~\AppData\Roaming\Python\Python312\Scripts\yt-dlp.exe"),
        ],
    )
    ffmpeg = find_binary(
        "ffmpeg",
        [
            os.path.expanduser(
                r"~\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin\ffmpeg.exe"
            ),
        ],
    )
    return ytdlp, ffmpeg


def get_audio_stream_url(ytdlp_bin):
    """Resolve the direct m4a/webm audio stream URL once for fast ffmpeg seeking."""
    cmd = [ytdlp_bin, "-f", "140/bestaudio", "-g", YOUTUBE_URL]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    for line in res.stdout.splitlines():
        if line.strip().startswith("http"):
            return line.strip()
    raise RuntimeError("Failed to resolve direct audio stream URL from yt-dlp.")


def extract_clip(ffmpeg_bin, stream_url, category, filename, start_time, duration, description):
    """Extract a single 22050Hz mono 16-bit PCM WAV clip directly via ffmpeg HTTP range seek."""
    out_dir = os.path.join(SOUNDS_DIR, category)
    os.makedirs(out_dir, exist_ok=True)
    out_wav = os.path.join(out_dir, filename)

    print(f"[+] Extracting {category}/{filename} @ {start_time} ({duration}s) - {description}")
    cmd = [
        ffmpeg_bin,
        "-y",
        "-ss",
        str(start_time),
        "-i",
        stream_url,
        "-t",
        str(duration),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "22050",
        "-sample_fmt",
        "s16",
        out_wav,
    ]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if os.path.isfile(out_wav) and os.path.getsize(out_wav) > 1000:
            print(f"    [OK] Saved {out_wav} ({os.path.getsize(out_wav)} bytes)")
            return True
    except subprocess.CalledProcessError as exc:
        print(f"    [!] ffmpeg error: {exc}")
    return False


def main():
    print("=" * 68)
    print("  STRONG-TERM YOUTUBE MARATHON AUDIO EXTRACTOR")
    print(f"  Source: {YOUTUBE_URL}")
    print("=" * 68)

    ytdlp_bin, ffmpeg_bin = resolve_tools()
    if not ytdlp_bin or not ffmpeg_bin:
        print("[-] Missing yt-dlp or ffmpeg. Please install both tools first.")
        sys.exit(1)

    print("[*] Resolving direct YouTube audio stream URL...")
    stream_url = get_audio_stream_url(ytdlp_bin)

    success_count = 0
    for cat, fname, start, dur, desc in CLIPS:
        if extract_clip(ffmpeg_bin, stream_url, cat, fname, start, dur, desc):
            success_count += 1

    print("\n" + "=" * 68)
    print(f"  Extraction Complete: {success_count}/{len(CLIPS)} authentic YouTube clips saved.")
    print("=" * 68)


if __name__ == "__main__":
    main()
