"""Audio-reactive live wallpaper.

While the live wallpaper plays in mpv (mpvpaper on Wayland, xwinwrap + mpv on X11), a small
background process listens to what the computer is playing (the monitor of the default output,
through ``parec`` or ``pw-record``; never the microphone) and steers the player over mpv's JSON IPC
socket:

* loudness speeds the flow up (``speed`` 0.6x when quiet, up to about 2.4x when loud);
* bass kicks flash the picture a little brighter and more saturated (``brightness``, ``saturation``).

Levels are normalised against a slowly decaying running peak, so quiet and loud music both move
the picture. In silence the wallpaper goes back to normal speed within a few seconds. Nothing is
recorded or stored: each 46 ms block of samples is reduced to two numbers and dropped.
"""

import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import time

RATE = 22050
BLOCK = 1024           # samples per analysis block (~46 ms)


def socket_path():
    """Where mpv's IPC socket lives (a folder both the sandbox and the host can see)."""
    from .sandbox import IN_FLATPAK
    if IN_FLATPAK:
        base = os.path.join(os.path.expanduser("~"), ".var", "app",
                            os.environ.get("FLATPAK_ID", "io.github.aluisaxx.VectorWallGen"), "cache")
    else:
        base = os.environ.get("XDG_RUNTIME_DIR") or os.path.join(os.path.expanduser("~"), ".cache")
    os.makedirs(os.path.join(base, "vectorwallgen"), exist_ok=True)
    path = os.path.join(base, "vectorwallgen", "live-mpv.sock")
    if len(path.encode()) > 100:   # unix socket paths are limited to ~107 bytes
        import tempfile
        path = os.path.join(tempfile.gettempdir(), f"vwg-{os.getuid()}-mpv.sock")
    return path


def capture_command():
    """Command that writes the system's output audio as raw s16le mono to stdout, or None."""
    if shutil.which("parec"):
        return ["parec", "-d", "@DEFAULT_MONITOR@", "--format=s16le", f"--rate={RATE}", "--channels=1", "--raw",
                "--latency-msec=40"]
    if shutil.which("pw-record"):
        return ["pw-record", "-P", "{ stream.capture.sink=true }", "--format", "s16", "--rate", str(RATE),
                "--channels", "1", "-"]
    return None


def available():
    return capture_command() is not None


class _Mpv:
    def __init__(self, path):
        self.path, self.sock = path, None

    def send(self, *cmds):
        for _ in range(2):
            try:
                if self.sock is None:
                    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                    s.settimeout(0.5)
                    s.connect(self.path)
                    self.sock = s
                self.sock.sendall(b"".join(json.dumps({"command": c}).encode() + b"\n" for c in cmds))
                return True
            except OSError:
                try:
                    if self.sock:
                        self.sock.close()
                except OSError:
                    pass
                self.sock = None
        return False


class Analyzer:
    """Turns blocks of samples into smoothed (level, kick) values in 0..1."""

    def __init__(self):
        import numpy as np
        self.np = np
        self.win = np.hanning(BLOCK)
        freqs = np.fft.rfftfreq(BLOCK, 1.0 / RATE)
        self.bass = (freqs >= 30) & (freqs <= 160)
        self.peak_l, self.peak_b = 1e-3, 1e-3
        self.level, self.kick, self.bass_avg = 0.0, 0.0, 0.0
        self.quiet_blocks = 1000   # blocks of silence in a row

    def feed(self, raw):
        np = self.np
        x = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
        if len(x) < BLOCK:
            x = np.pad(x, (0, BLOCK - len(x)))
        rms = float(np.sqrt(np.mean(x * x)))
        self.quiet_blocks = self.quiet_blocks + 1 if rms <= 4e-4 else 0
        spec = np.abs(np.fft.rfft(x[:BLOCK] * self.win))
        bass = float(spec[self.bass].mean())
        # running peaks: jump up at once, decay over ~20 s
        self.peak_l = max(rms, self.peak_l * 0.9977, 2e-3)
        self.peak_b = max(bass, self.peak_b * 0.9977, 1e-2)
        lvl = min(1.0, rms / self.peak_l) if rms > 4e-4 else 0.0
        b = min(1.0, bass / self.peak_b) if rms > 4e-4 else 0.0
        # level: fast attack, slow release; kick: bass above its recent average
        self.level += (lvl - self.level) * (0.5 if lvl > self.level else 0.06)
        self.bass_avg += (b - self.bass_avg) * 0.08
        k = max(0.0, b - self.bass_avg * 1.05) * 4.0
        self.kick = max(min(1.0, k), self.kick * 0.78)
        return self.level, self.kick

    @property
    def silent(self):
        return self.quiet_blocks > 32   # ~1.5 s


def mapping(level, kick, silent=False):
    """mpv property values for a (level, kick) pair; normal playback in silence."""
    if silent:
        return {"speed": 1.0, "brightness": 0.0, "saturation": 0.0}
    return {"speed": round(0.6 + 1.8 * level ** 1.3, 3),
            "brightness": round(14.0 * kick, 1),
            "saturation": round(18.0 * kick + 8.0 * level, 1)}


def run(sock_path=None, duration=None, log=None):
    """Listen and steer mpv until killed (or ``duration`` seconds). Returns an exit code."""
    say = log or (lambda _m: None)
    cmd = capture_command()
    if cmd is None:
        say("no audio capture tool (parec or pw-record)")
        return 2
    sock_path = sock_path or socket_path()
    mpv = _Mpv(sock_path)
    an = Analyzer()
    stop = {"now": False}

    def on_term(_sig, _frm):
        stop["now"] = True
    signal.signal(signal.SIGTERM, on_term)
    signal.signal(signal.SIGINT, on_term)
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    t0, last_send, missing_since = time.time(), 0.0, None
    try:
        while not stop["now"]:
            raw = proc.stdout.read(BLOCK * 2)
            if not raw:
                say("audio capture ended")
                break
            level, kick = an.feed(raw)
            now = time.time()
            if now - last_send >= 1 / 15.0:
                props = mapping(level, kick, an.silent)
                ok = mpv.send(*(["set_property", k, v] for k, v in props.items()))
                last_send = now
                if ok:
                    missing_since = None
                elif missing_since is None:
                    missing_since = now
                elif now - missing_since > 20:   # the player is gone: stop listening
                    say("mpv socket gone")
                    break
            if duration and now - t0 > duration:
                break
    finally:
        mpv.send(["set_property", "speed", 1.0], ["set_property", "brightness", 0],
                 ["set_property", "saturation", 0])
        try:
            proc.terminate()
            proc.wait(timeout=2)
        except Exception:
            pass
    return 0


def start_reactor():
    """Start the listener as a detached process. Returns its pid, or None."""
    if not available():
        return None
    script = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "ultimatum_studio.py"))
    proc = subprocess.Popen([sys.executable or "python3", script, "--live-audio-run", socket_path()],
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            start_new_session=True)
    return proc.pid
