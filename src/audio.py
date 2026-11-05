"""
Authentic mechanical keyboard sound effects, retro bells, and sbemail voice clips for StrongTerm.

Includes a persistent low-latency PulseAudio/PipeWire raw PCM streaming engine (`pacat` / `pw-cat`)
specifically designed so WSLg's `RDPSink` stays in `RUNNING` state (preventing the 200ms RDP
audio sink wake-up cutoff that otherwise swallows short keystroke clicks) and so `play_key()`
executes in < 5 microseconds on the GTK UI thread without spawning subprocesses per keystroke.
"""

import collections
import math
import os
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
import wave

try:
    import winsound
except ImportError:
    winsound = None

SAMPLE_RATE = 22050


def _samples_to_pcm(samples):
    """Convert float samples [-1.0, 1.0] to 16-bit mono little-endian PCM bytes."""
    frames = bytearray()
    for s in samples:
        clamped = max(-1.0, min(1.0, s))
        frames.extend(struct.pack("<h", int(clamped * 32767)))
    return bytes(frames)


def _write_wav(path, samples):
    """Write normalized float samples to a 16-bit mono PCM WAV file."""
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(_samples_to_pcm(samples))


def _read_wav_pcm(path):
    """Read 16-bit mono PCM bytes from a WAV file, or return None on mismatch."""
    if not path or not os.path.isfile(path):
        return None
    try:
        with wave.open(path, "rb") as wf:
            if wf.getnchannels() == 1 and wf.getsampwidth() == 2 and wf.getframerate() == SAMPLE_RATE:
                return wf.readframes(wf.getnframes())
    except Exception:
        pass
    return None


def _synth_mechanical_click(style="compy", variation=0, seed=123):
    """
    Synthesize a crisp, punchy vintage mechanical keyboard switch click + keycap bottom-out thock.
    Duration is ~38ms of active acoustic transient plus 12ms clean decay so it is clearly audible
    across all desktop and WSLg audio sinks.
    """
    rng = random.Random(seed + variation * 31)

    if style == "lappy":
        duration = 0.042
        f_thock = 240.0 + variation * 18.0
        f_body = 520.0 + variation * 30.0
        f_stem = 1150.0 + variation * 50.0
        f_snap = 2400.0 + variation * 90.0
        decay_thock = 95.0
        decay_body = 170.0
        decay_snap = 420.0
    elif style == "tandy":
        duration = 0.050
        f_thock = 165.0 + variation * 14.0
        f_body = 330.0 + variation * 22.0
        f_stem = 740.0 + variation * 35.0
        f_snap = 1650.0 + variation * 70.0
        decay_thock = 75.0
        decay_body = 135.0
        decay_snap = 340.0
    else:  # compy 386 IBM Model M buckling-spring style
        duration = 0.046
        f_thock = 195.0 + variation * 16.0
        f_body = 390.0 + variation * 25.0
        f_stem = 890.0 + variation * 45.0
        f_snap = 1950.0 + variation * 80.0
        decay_thock = 85.0
        decay_body = 150.0
        decay_snap = 380.0

    n = int(SAMPLE_RATE * duration)
    samples = []
    attack_n = max(1, int(SAMPLE_RATE * 0.0005))
    # Secondary bottom-out impulse at 4.5ms (simulating switch actuation followed by keycap hitting plate)
    bot_idx = int(SAMPLE_RATE * 0.0045)

    for i in range(n):
        t = i / SAMPLE_RATE
        att = math.sin((math.pi / 2.0) * (i / attack_n)) if i < attack_n else 1.0
        env_thock = att * math.exp(-t * decay_thock)
        env_body = att * math.exp(-t * decay_body)
        env_snap = att * math.exp(-t * decay_snap)

        # Primary switch click + resonant keycap cavity
        thock = math.sin(2.0 * math.pi * f_thock * t) * 0.55
        body = math.sin(2.0 * math.pi * f_body * t) * 0.55 + math.sin(2.0 * math.pi * f_stem * t) * 0.35
        snap = math.sin(2.0 * math.pi * f_snap * t) * 0.45 + (rng.random() * 2.0 - 1.0) * 0.35

        val = thock * env_thock + body * env_body + snap * env_snap

        # Secondary bottom-out thock at 4.5ms
        if i >= bot_idx:
            tb = (i - bot_idx) / SAMPLE_RATE
            env_b = math.exp(-tb * (decay_thock * 1.1))
            val += math.sin(2.0 * math.pi * (f_thock * 0.85) * tb) * 0.45 * env_b

        val *= 0.95
        if i > n - 40:
            val *= (n - i) / 40.0
        samples.append(max(-1.0, min(1.0, val)))

    return samples


def _synth_heavy_clack(is_space=False):
    """Synthesize carriage-return Enter thwack or wide Spacebarstabilizer wire clunk."""
    duration = 0.065 if is_space else 0.058
    n = int(SAMPLE_RATE * duration)
    samples = []
    rng = random.Random(99 if is_space else 55)
    f_thud = 145.0 if is_space else 185.0
    f_bar = 290.0 if is_space else 420.0
    f_click = 1250.0 if is_space else 1650.0
    attack_n = max(1, int(SAMPLE_RATE * 0.0006))

    for i in range(n):
        t = i / SAMPLE_RATE
        att = math.sin((math.pi / 2.0) * (i / attack_n)) if i < attack_n else 1.0
        env_thud = att * math.exp(-t * 85.0)
        env_click = att * math.exp(-t * 260.0)

        thud = math.sin(2.0 * math.pi * f_thud * t) * 0.72 + math.sin(2.0 * math.pi * f_bar * t) * 0.40
        click = math.sin(2.0 * math.pi * f_click * t) * 0.40 + (rng.random() * 2.0 - 1.0) * 0.28

        val = (thud * env_thud + click * env_click) * 0.96
        if i > n - 45:
            val *= (n - i) / 45.0
        samples.append(max(-1.0, min(1.0, val)))

    return samples


def _synth_sbemail_error_bell():
    """Synthesize classic Strong Bad 'DELETED! / BZZT-BOOP!' error buzzer."""
    duration = 0.32
    n = int(SAMPLE_RATE * duration)
    samples = []
    for i in range(n):
        t = i / SAMPLE_RATE
        if t < 0.075:
            freq = 740.0
            local_t = t
            env = math.exp(-local_t * 16.0)
        elif t < 0.15:
            freq = 554.37
            local_t = t - 0.075
            env = math.exp(-local_t * 16.0)
        else:
            freq = 165.0 - (t - 0.15) * 120.0
            local_t = t - 0.15
            env = math.exp(-local_t * 9.5)

        s1 = 1.0 if math.sin(2.0 * math.pi * freq * t) >= 0 else -1.0
        s2 = 1.0 if math.sin(2.0 * math.pi * (freq * 1.5) * t) >= 0 else -1.0
        mod = 0.85 + 0.15 * math.sin(2.0 * math.pi * 45.0 * t)
        val = (s1 * 0.50 + s2 * 0.25) * mod * env * 0.85
        samples.append(val)
    return samples


def _synth_the_paper():
    """Synthesize The Paper's iconic 'Preeeeow!' descending/rising pitch sweep with paper flap."""
    duration = 0.45
    n = int(SAMPLE_RATE * duration)
    samples = []
    rng = random.Random(42)
    for i in range(n):
        t = i / float(n)
        freq = 680.0 - 340.0 * math.sin(t * math.pi * 0.8) + 60.0 * math.sin(t * math.pi * 2.5)
        phase = 2.0 * math.pi * freq * (i / float(SAMPLE_RATE))
        tone = math.sin(phase) * 0.65 + math.sin(phase * 2.0) * 0.20
        flap = (rng.random() * 2.0 - 1.0) * 0.15 * (1.0 - t)
        env = max(0.0, math.sin(math.pi * t)) ** 0.6
        samples.append(float((tone + flap) * env * 0.8))
    return samples


def _synth_startup_chime():
    """Synthesize retro 4-tone ascending PC speaker boot chime (C5 -> E5 -> G5 -> C6)."""
    notes = [523.25, 659.25, 783.99, 1046.50]
    samples = []
    tone_dur = 0.09
    n_tone = int(SAMPLE_RATE * tone_dur)
    for freq in notes:
        for i in range(n_tone):
            t = i / SAMPLE_RATE
            env = math.exp(-t * 12.0)
            sq = 1.0 if math.sin(2.0 * math.pi * freq * t) >= 0 else -1.0
            samples.append(sq * env * 0.45)
    return samples


def _synth_explosion_crash():
    """Synthesize Tandy 400 'a splode' crash explosion."""
    duration = 0.65
    n = int(SAMPLE_RATE * duration)
    samples = []
    rng = random.Random(77)
    for i in range(n):
        t = i / SAMPLE_RATE
        noise = rng.random() * 2.0 - 1.0
        env = math.exp(-t * 7.5)
        rumble = math.sin(2.0 * math.pi * (85.0 - t * 60.0) * t) * 0.6
        val = (noise * 0.6 + rumble * 0.4) * env * 0.9
        samples.append(val)
    return samples


class StrongBadAudio:
    """
    Non-blocking sound effect manager for StrongTerm typing noises, voice bites, and bells.
    Uses a persistent `pacat` / `pw-cat` / `aplay` raw PCM pipe in a background thread so:
    1) WSLg's `RDPSink` stays in `RUNNING` state (0ms wake-up delay, no dropped short clicks).
    2) `play_key()` never spawns a subprocess on the GTK UI thread (eliminating key-repeat stalls).
    """

    def __init__(self, typing_enabled=True, bell_enabled=True, voice_enabled=None, typing_volume=0.85, computer="compy386"):
        self.typing_enabled = typing_enabled
        self.voice_enabled = bell_enabled if voice_enabled is None else voice_enabled
        self.typing_volume = max(0.05, min(1.0, float(typing_volume)))
        self.computer = computer
        self._last_bell_sound = 0.0
        self._running = True

        self._backend, self._player_cmd = self._detect_backend()
        self._stream_cmd = self._detect_stream_cmd()

        self._tmpdir = tempfile.mkdtemp(prefix="strong-term-sfx-")
        self._key_wavs = []
        self._key_pcms = []
        self._enter_wav = os.path.join(self._tmpdir, "enter.wav")
        self._enter_pcm = b""
        self._space_wav = os.path.join(self._tmpdir, "space.wav")
        self._space_pcm = b""
        self._bell_wav = os.path.join(self._tmpdir, "bell.wav")
        self._paper_wav = os.path.join(self._tmpdir, "the_paper.wav")
        self._new_paper_wav = os.path.join(self._tmpdir, "new_paper.wav")
        self._startup_wav = os.path.join(self._tmpdir, "startup.wav")
        self._lappy_startup_wav = os.path.join(self._tmpdir, "lappy_startup.wav")
        self._asplode_wav = os.path.join(self._tmpdir, "asplode.wav")
        self._virus_wav = os.path.join(self._tmpdir, "virus.wav")
        self._deleted_pool = []

        self._load_or_generate_assets()

        # Persistent streaming worker for zero-latency keystroke clicks
        self._pcm_queue = collections.deque(maxlen=16)
        self._wake_event = threading.Event()
        self._stream_proc = None
        self._stream_thread = None
        if self._stream_cmd:
            self._stream_thread = threading.Thread(target=self._stream_worker, daemon=True)
            self._stream_thread.start()

    @property
    def bell_enabled(self):
        return self.voice_enabled

    @bell_enabled.setter
    def bell_enabled(self, val):
        self.voice_enabled = bool(val)

    def set_typing_volume(self, volume):
        """Update keyboard click volume (0.05..1.0) and regenerate in-memory PCM click buffers."""
        self.typing_volume = max(0.05, min(1.0, float(volume)))
        self._load_or_generate_assets()

    def is_available(self):
        """Return True if an audio output backend or player command is detected."""
        return bool(self._stream_cmd) or self._backend == "winsound" or bool(self._player_cmd)

    def get_player_name(self):
        """Return human-readable name of active audio engine."""
        if self._stream_cmd:
            return self._stream_cmd[0]
        if self._player_cmd:
            return self._player_cmd[0]
        if self._backend == "winsound":
            return "winsound"
        return None

    def _detect_stream_cmd(self):
        """Detect persistent raw PCM streaming binary (`pacat`, `paplay --raw`, `pw-cat`, `aplay`)."""
        if shutil.which("pacat"):
            return [
                "pacat",
                "--playback",
                "--raw",
                "--format=s16le",
                f"--rate={SAMPLE_RATE}",
                "--channels=1",
                "--latency-msec=25",
            ]
        if shutil.which("paplay"):
            return [
                "paplay",
                "--raw",
                "--format=s16le",
                f"--rate={SAMPLE_RATE}",
                "--channels=1",
                "--latency-msec=25",
            ]
        if shutil.which("aplay"):
            return [
                "aplay",
                "-q",
                "-t",
                "raw",
                "-f",
                "S16_LE",
                "-r",
                str(SAMPLE_RATE),
                "-c",
                "1",
                "--buffer-size=1024",
            ]
        return None

    def _detect_backend(self):
        """Detect Linux/WSL file player for long voice clips, falling back to Windows winsound."""
        linux_candidates = (
            ["paplay"],
            ["pw-play"],
            ["aplay", "-q"],
            ["play", "-q"],
            ["gst-play-1.0", "--no-interactive"],
            ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet"],
            ["mpv", "--no-video", "--really-quiet"],
            ["canberra-gtk-play", "-f"],
        )
        for candidate in linux_candidates:
            if shutil.which(candidate[0]):
                return "cli", candidate

        if sys.platform == "win32" and winsound is not None:
            return "winsound", None

        return "none", None

    def _stream_worker(self):
        """
        Background thread that maintains a live PCM connection to PulseAudio/ALSA so
        WSLg's `RDPSink` stays in `RUNNING` state and keystrokes play with zero startup delay.
        """
        keepalive_silence = b"\x00\x00" * int(SAMPLE_RATE * 0.025)  # 25ms silent keepalive
        env = dict(os.environ)
        if "PULSE_SERVER" not in env and os.path.exists("/mnt/wslg/PulseServer"):
            env["PULSE_SERVER"] = "unix:/mnt/wslg/PulseServer"

        while self._running:
            try:
                if self._stream_proc is None or self._stream_proc.poll() is not None:
                    self._stream_proc = subprocess.Popen(
                        self._stream_cmd,
                        stdin=subprocess.PIPE,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        env=env,
                        bufsize=0,
                    )
                    # Wake up RDPSink immediately on startup
                    self._stream_proc.stdin.write(keepalive_silence)
                    self._stream_proc.stdin.flush()

                # Wait up to 0.35s for a keystroke; if idle, write a tiny silent frame to keep RDPSink RUNNING
                triggered = self._wake_event.wait(timeout=0.35)
                self._wake_event.clear()

                if not self._running:
                    break

                if triggered and self._pcm_queue:
                    while self._pcm_queue:
                        pcm = self._pcm_queue.popleft()
                        self._stream_proc.stdin.write(pcm)
                    self._stream_proc.stdin.flush()
                else:
                    self._stream_proc.stdin.write(keepalive_silence)
                    self._stream_proc.stdin.flush()
            except Exception:
                if self._stream_proc is not None:
                    try:
                        self._stream_proc.kill()
                    except Exception:
                        pass
                    self._stream_proc = None
                time.sleep(0.5)

    def _find_resource_sound(self, rel_path):
        """Search for audio file in workspace resources or /usr/share/strong-term/resources."""
        candidates = [
            os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "resources", "sounds", rel_path),
            os.path.join("/usr/share/strong-term", "resources", "sounds", rel_path),
            os.path.join("/usr/local/share/strong-term", "resources", "sounds", rel_path),
        ]
        for p in candidates:
            if os.path.isfile(p):
                return p
        return None

    def _load_or_generate_assets(self):
        """Load authentic WAV assets and synthesize crisp mechanical typing PCM buffers."""
        style = "lappy" if "lappy" in self.computer else ("tandy" if "tandy" in self.computer else "compy")
        vol = getattr(self, "typing_volume", 0.85)

        # 1. Typing clicks (always generate in-memory PCM buffers tailored to current computer style & volume)
        self._key_wavs = []
        self._key_pcms = []
        for idx in range(4):
            samples = [s * vol for s in _synth_mechanical_click(style, idx, seed=500)]
            pcm = _samples_to_pcm(samples)
            p = os.path.join(self._tmpdir, f"key_{style}_{idx}.wav")
            _write_wav(p, samples)
            self._key_wavs.append(p)
            self._key_pcms.append(pcm)

        # 2. Enter and Space clacks
        enter_samples = [s * vol for s in _synth_heavy_clack(is_space=False)]
        self._enter_pcm = _samples_to_pcm(enter_samples)
        _write_wav(self._enter_wav, enter_samples)

        space_samples = [s * vol for s in _synth_heavy_clack(is_space=True)]
        self._space_pcm = _samples_to_pcm(space_samples)
        _write_wav(self._space_wav, space_samples)

        # 3. Bell / DELETED sounds pool
        self._deleted_pool = []
        del_candidates = [
            "deleted_strongbad.wav",
            "deleted_homestar_baleeted.wav",
            "deleted_delteated.wav",
            "deleted_delorted.wav",
            "deleted_buzzer.wav",
        ]
        for name in del_candidates:
            p = self._find_resource_sound(os.path.join("common", name))
            if p:
                self._deleted_pool.append(p)

        if not self._deleted_pool:
            _write_wav(self._bell_wav, _synth_sbemail_error_bell())
            self._deleted_pool.append(self._bell_wav)

        self._bell_wav = self._deleted_pool[0]

        # 4. The Paper & Lappy New Paper
        res_paper = self._find_resource_sound(os.path.join("common", "the_paper.wav"))
        if res_paper:
            self._paper_wav = res_paper
        else:
            _write_wav(self._paper_wav, _synth_the_paper())

        res_new_paper = self._find_resource_sound(os.path.join("lappy-486", "new_paper.wav"))
        if res_new_paper:
            self._new_paper_wav = res_new_paper
        else:
            self._new_paper_wav = self._paper_wav

        # 5. Startup chimes, Virus, & Asplode
        res_startup = self._find_resource_sound(os.path.join("compy-386", "compy_startup_chime.wav")) or \
                      self._find_resource_sound(os.path.join("compy-386", "synth_compy_startup_chime.wav"))
        if res_startup:
            self._startup_wav = res_startup
        else:
            _write_wav(self._startup_wav, _synth_startup_chime())

        res_lappy_start = self._find_resource_sound(os.path.join("lappy-486", "lappy_power_on.wav"))
        if res_lappy_start:
            self._lappy_startup_wav = res_lappy_start
        else:
            self._lappy_startup_wav = self._startup_wav

        res_asplode = self._find_resource_sound(os.path.join("tandy-400", "tandy_explosion_crash.wav")) or \
                      self._find_resource_sound(os.path.join("tandy-400", "synth_tandy_explosion_crash.wav"))
        if res_asplode:
            self._asplode_wav = res_asplode
        else:
            _write_wav(self._asplode_wav, _synth_explosion_crash())

        res_virus = self._find_resource_sound(os.path.join("compy-386", "compy_flagrant_error.wav")) or \
                    self._find_resource_sound(os.path.join("compy-386", "synth_compy_flagrant_error.wav"))
        if res_virus:
            self._virus_wav = res_virus
        else:
            self._virus_wav = self._bell_wav

    def set_computer(self, computer):
        """Switch model-specific key sounds (Compy vs Tandy vs Lappy)."""
        self.computer = computer
        self._load_or_generate_assets()

    def _play_async(self, wav_path):
        """Play a WAV file asynchronously on a background thread without blocking the GTK main loop."""
        if not self.is_available() or not wav_path or not os.path.exists(wav_path):
            return

        # If streaming pipe is active and the WAV is 22050Hz mono 16-bit, we can also play via _player_cmd in a thread
        def _runner():
            if self._player_cmd:
                try:
                    env = dict(os.environ)
                    if "PULSE_SERVER" not in env and os.path.exists("/mnt/wslg/PulseServer"):
                        env["PULSE_SERVER"] = "unix:/mnt/wslg/PulseServer"
                    subprocess.Popen(
                        self._player_cmd + [wav_path],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        env=env,
                    )
                    return
                except OSError:
                    pass
            if self._backend == "winsound" and winsound:
                try:
                    winsound.PlaySound(wav_path, winsound.SND_FILENAME | winsound.SND_ASYNC)
                except Exception:
                    pass

        threading.Thread(target=_runner, daemon=True).start()

    def play_key(self, is_heavy=False, is_space=False):
        """Play authentic mechanical typing noise with zero GTK thread blocking."""
        if not self.typing_enabled or not self.is_available():
            return

        if self._stream_cmd and self._stream_thread is not None:
            if is_space:
                pcm = self._space_pcm
            elif is_heavy:
                pcm = self._enter_pcm
            else:
                pcm = random.choice(self._key_pcms)
            self._pcm_queue.append(pcm)
            self._wake_event.set()
            return

        # Fallback if no streaming binary is present
        if is_space:
            self._play_async(self._space_wav)
        elif is_heavy:
            self._play_async(self._enter_wav)
        else:
            self._play_async(random.choice(self._key_wavs))

    def play_bell(self):
        """Play Strong Bad 'DELETED!' / 'BALEETED!' or buzzer error sound on terminal bell."""
        if not self.bell_enabled or not self.is_available():
            return
        now = time.monotonic()
        if now - self._last_bell_sound < 0.18:
            return
        self._last_bell_sound = now
        chosen = random.choice(self._deleted_pool) if self._deleted_pool else self._bell_wav
        self._play_async(chosen)

    def play_deleted(self):
        """Play iconic DELETED shout / buzzer."""
        self.play_bell()

    def play_paper(self):
        """Play The Paper's 'Preeeeow!' sound (or Lappy 486's New Paper inkjet sound)."""
        if self.bell_enabled and self.is_available():
            if "lappy" in self.computer and os.path.exists(self._new_paper_wav):
                self._play_async(self._new_paper_wav)
            else:
                self._play_async(self._paper_wav)

    def play_startup(self):
        """Play computer boot chime."""
        if self.bell_enabled and self.is_available():
            if "lappy" in self.computer and os.path.exists(self._lappy_startup_wav):
                self._play_async(self._lappy_startup_wav)
            else:
                self._play_async(self._startup_wav)

    def play_virus(self):
        """Play Compy 386 'Computer over. Virus = Very Yes.' audio clip."""
        if self.bell_enabled and self.is_available():
            self._play_async(self._virus_wav)

    def play_asplode(self):
        """Play Tandy 400 'a splode' explosion crash."""
        if self.bell_enabled and self.is_available():
            self._play_async(self._asplode_wav)

    def cleanup(self):
        self._running = False
        self._wake_event.set()
        if self._stream_proc is not None:
            try:
                self._stream_proc.terminate()
            except Exception:
                pass
        shutil.rmtree(self._tmpdir, ignore_errors=True)
