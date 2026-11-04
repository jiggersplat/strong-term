"""
Synthesized Homestar Runner / Strong Bad retro sound effects for StrongTerm.

Generates authentic in-memory WAV files on startup:
- Retro mechanical CRT key clacks + Compy/Tandy PC-speaker chirp when typing
- Spacebar / Enter heavy "clunk" sound
- Iconic Strong Bad "DELETED! / BZZT-BOOP!" two-tone descending retro error buzzer for terminal bell
"""

import math
import os
import random
import shutil
import struct
import subprocess
import tempfile
import time
import wave

SAMPLE_RATE = 22050


def _write_wav(path, samples):
    """Write normalized float samples [-1.0, 1.0] to a 16-bit mono PCM WAV file."""
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        frames = bytearray()
        for s in samples:
            clamped = max(-1.0, min(1.0, s))
            frames.extend(struct.pack("<h", int(clamped * 32767)))
        wf.writeframes(bytes(frames))


def _synth_key_click(pitch_hz=1250.0, duration=0.024):
    """
    Synthesize a Homestar Runner Compy 386 / Tandy 400 typing sound:
    A crisp mechanical switch click + short square-wave PC speaker blip.
    """
    n = int(SAMPLE_RATE * duration)
    samples = []
    rng = random.Random(int(pitch_hz))
    for i in range(n):
        t = i / SAMPLE_RATE
        env = math.exp(-t * 165.0)
        # Short mechanical transient burst in first 4ms
        noise = (rng.random() * 2.0 - 1.0) * math.exp(-t * 420.0) * 0.55
        # Retro square-ish wave chirp
        sq = 1.0 if math.sin(2.0 * math.pi * pitch_hz * t) >= 0 else -1.0
        sub = math.sin(2.0 * math.pi * (pitch_hz * 0.42) * t)
        val = (noise + (sq * 0.32 + sub * 0.25) * env) * 0.48
        samples.append(val)
    return samples


def _synth_enter_clack():
    """Synthesize a heavier carriage-return / boxing-glove thwack for Enter/Space."""
    duration = 0.045
    n = int(SAMPLE_RATE * duration)
    samples = []
    rng = random.Random(42)
    for i in range(n):
        t = i / SAMPLE_RATE
        env = math.exp(-t * 95.0)
        noise = (rng.random() * 2.0 - 1.0) * math.exp(-t * 240.0) * 0.65
        thump = math.sin(2.0 * math.pi * 310.0 * t) * 0.5
        chirp = (1.0 if math.sin(2.0 * math.pi * 880.0 * t) >= 0 else -1.0) * 0.22
        samples.append((noise + thump + chirp) * env * 0.55)
    return samples


def _synth_sbemail_error_bell():
    """
    Synthesize a classic Strong Bad Compy 386 / Tandy 400 'DELETED! / BZZT-BOOP!' error bell:
    A three-step retro PC speaker alarm + grumpy low square-wave 'BZZT!' rasp
    when hitting Backspace on an empty line or triggering the terminal bell.
    """
    duration = 0.28
    n = int(SAMPLE_RATE * duration)
    samples = []
    for i in range(n):
        t = i / SAMPLE_RATE
        # Three distinct retro cartoon/computer notes: High blip -> Mid blip -> Low grumpy buzz
        if t < 0.065:
            freq = 740.0  # F#5
            local_t = t
            env = math.exp(-local_t * 18.0)
        elif t < 0.13:
            freq = 554.37  # C#5
            local_t = t - 0.065
            env = math.exp(-local_t * 18.0)
        else:
            # Classic Strong Bad "BZZT / DELETED" low saw/square rasp
            freq = 165.0 - (t - 0.13) * 140.0
            local_t = t - 0.13
            env = math.exp(-local_t * 10.5)

        # Square wave + harmonic overtone for authentic 386 PC speaker character
        s1 = 1.0 if math.sin(2.0 * math.pi * freq * t) >= 0 else -1.0
        s2 = 1.0 if math.sin(2.0 * math.pi * (freq * 1.5) * t) >= 0 else -1.0
        mod = 0.85 + 0.15 * math.sin(2.0 * math.pi * 45.0 * t)
        val = (s1 * 0.45 + s2 * 0.20) * mod * env * 0.52
        samples.append(val)
    return samples


class StrongBadAudio:
    """Non-blocking sound effect manager for StrongTerm typing noises and error bell."""

    def __init__(self, typing_enabled=True, bell_enabled=True):
        self.typing_enabled = typing_enabled
        self.bell_enabled = bell_enabled
        self._last_type_sound = 0.0
        self._last_bell_sound = 0.0
        self._player_cmd = self._detect_player()
        self._tmpdir = tempfile.mkdtemp(prefix="strong-term-sfx-")
        self._key_wavs = []
        self._enter_wav = os.path.join(self._tmpdir, "enter.wav")
        self._bell_wav = os.path.join(self._tmpdir, "bell.wav")
        self._generate_assets()

    def _detect_player(self):
        for candidate in (
            ["pw-play"],
            ["paplay"],
            ["aplay", "-q"],
            ["canberra-gtk-play", "-f"],
        ):
            if shutil.which(candidate[0]):
                return candidate
        return None

    def _generate_assets(self):
        # 4 slightly varied pitches so rapid typing sounds lively like Homestar cartoons
        for idx, pitch in enumerate((1120.0, 1260.0, 1380.0, 1510.0)):
            p = os.path.join(self._tmpdir, f"key_{idx}.wav")
            _write_wav(p, _synth_key_click(pitch_hz=pitch))
            self._key_wavs.append(p)
        _write_wav(self._enter_wav, _synth_enter_clack())
        _write_wav(self._bell_wav, _synth_sbemail_error_bell())

    def _play_async(self, wav_path):
        if not self._player_cmd or not os.path.exists(wav_path):
            return
        try:
            subprocess.Popen(
                self._player_cmd + [wav_path],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
        except OSError:
            pass

    def play_key(self, is_heavy=False):
        """Play Homestar Runner typing noise (rate-limited to avoid audio overlap flood)."""
        if not self.typing_enabled:
            return
        now = time.monotonic()
        if now - self._last_type_sound < 0.025:
            return
        self._last_type_sound = now
        if is_heavy:
            self._play_async(self._enter_wav)
        else:
            self._play_async(random.choice(self._key_wavs))

    def play_bell(self):
        """Play Strong Bad 'DELETED! / BZZT!' error sound on terminal bell."""
        if not self.bell_enabled:
            return
        now = time.monotonic()
        if now - self._last_bell_sound < 0.18:
            return
        self._last_bell_sound = now
        self._play_async(self._bell_wav)

    def cleanup(self):
        shutil.rmtree(self._tmpdir, ignore_errors=True)
