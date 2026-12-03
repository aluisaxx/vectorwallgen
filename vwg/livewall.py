"""Live animated desktop wallpaper and simulation time-lapses.

The HTML5 export animates in a browser, but desktops want a video. This module renders a
seamless loop of the scene with the same motion the HTML5 viewer uses, encodes it, and plays it
behind the desktop icons.

Motion in each frame ``t`` in [0, 1):

* the simulation drive keeps flowing: two flow maps of the engine's simulation are mixed as
  ``cos(2 pi t) * D1 + sin(2 pi t) * D2``. Frame 0 is exactly the still wallpaper.
  Engines that are native simulations get a gentle water-surface shimmer instead.
* dashed streams flow (``.flow-stream``, ``.traffic-flow``, ``.metro-pulse``), nodes pulse
  (``.pulse-node``), orbiting bodies turn (``.orbit-body``), wave layers sway (``.wave-layer``)
  and contour lines breathe through a moving turbulence filter (``#layer-contours``).
  Every motion completes a whole number of cycles per loop, so the video loops without a seam.

Players, tried in order: ``mpvpaper`` (wlroots Wayland: Hyprland, Sway, river, ...),
``swww`` with an animated GIF (Wayland), ``xwinwrap`` + ``mpv`` (X11). GNOME and KDE have no
built-in video wallpaper; there the first frame is set as a still and the video path is
reported so it can be used with a video-wallpaper extension.
"""

import json
import math
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

LIVE_SECONDS = 18.0      # one loop; 18 s is the period of the HTML5 dash flow
LIVE_FPS = 15
_STATE_DIR = os.path.join(os.environ.get("XDG_CACHE_HOME", os.path.expanduser("~/.cache")), "vectorwallgen")
_STATE = os.path.join(_STATE_DIR, "live-wallpaper.json")
from .sandbox import IN_FLATPAK, host_config_dir, launch_command
_AUTOSTART = os.path.join(host_config_dir(), "autostart", "vectorwallgen-live.desktop")


# ----------------------------------------------------------------------------- frame building

def _cycles(loop_s, period_s):
    """Whole cycles of a motion with ``period_s`` that fit one loop (0 = too slow to show)."""
    n = loop_s / max(1e-6, period_s)
    return 0 if n < 0.5 else int(round(n))


def _animate_tags(svg, cls, fn):
    """Rewrite the start tag of every element whose class list holds ``cls``."""
    pat = re.compile(r'<[A-Za-z][\w:.-]*\b[^>]*\bclass="[^"]*\b' + re.escape(cls) + r'\b[^"]*"[^>]*>')
    idx = [0]

    def sub(m):
        tag = m.group(0)
        attrs = dict(re.findall(r'([\w:.-]+)\s*=\s*"([^"]*)"', tag))
        new_tf = fn(attrs, idx[0])
        idx[0] += 1
        if new_tf is None:
            return tag
        if re.search(r'\stransform="', tag):
            return re.sub(r'\stransform="[^"]*"', f' transform="{new_tf}"', tag, count=1)
        end = -2 if tag.endswith("/>") else -1
        return tag[:end] + f' transform="{new_tf}"' + tag[end:]
    return pat.sub(sub, svg)


def frame_svg(svg, t, loop_s=LIVE_SECONDS):
    """Return ``svg`` posed at loop phase ``t`` (CSS dashes/pulses, orbits, waves, contours)."""
    tau = 2.0 * math.pi
    flow = -180.0 * _cycles(loop_s, 18.0) * t
    metro = -180.0 * _cycles(loop_s, 12.0) * t
    traffic = -320.0 * _cycles(loop_s, 9.0) * t
    traffic_rev = 320.0 * _cycles(loop_s, 11.0) * t
    # softPulse: 0.45 -> 1.0, alternate (a full cycle is two periods)
    pulse = 0.725 - 0.275 * math.cos(tau * _cycles(loop_s, 7.6) * t)
    metro_pulse = 0.725 - 0.275 * math.cos(tau * _cycles(loop_s, 8.0) * t)
    style = ("<style>"
             f".flow-stream{{stroke-dashoffset:{flow:.2f}px}}"
             f".traffic-flow{{stroke-dashoffset:{traffic:.2f}px}}"
             f".traffic-flow-rev{{stroke-dashoffset:{traffic_rev:.2f}px}}"
             f".metro-pulse{{stroke-dashoffset:{metro:.2f}px;opacity:{metro_pulse:.3f}}}"
             f".pulse-node{{opacity:{pulse:.3f}}}"
             "</style>")
    svg = re.sub(r"(<svg\b[^>]*>)", lambda m: m.group(1) + style, svg, count=1)

    def orbit(a, _i):
        try:
            period = float(a.get("data-period", "120") or 120)
            cx, cy = float(a.get("data-cx", "0")), float(a.get("data-cy", "0"))
        except ValueError:
            return None
        turns = _cycles(loop_s, period)
        if not turns:
            return None
        return f'{a.get("transform", "")} rotate({360.0 * turns * t:.3f} {cx:.2f} {cy:.2f})'.strip()
    svg = _animate_tags(svg, "orbit-body", orbit)

    def wave(a, i):
        try:
            amp = float(a.get("data-amp", "10") or 10)
            speed = float(a.get("data-speed", "14") or 14)
        except ValueError:
            return None
        nx, ny = max(1, _cycles(loop_s, speed)), max(1, _cycles(loop_s, speed * 1.3))
        dx = math.sin(tau * nx * t + i * 1.1) * amp
        dy = math.cos(tau * ny * t + i * 1.1) * amp * 0.25
        return f'{a.get("transform", "")} translate({dx:.2f}, {dy:.2f})'.strip()
    svg = _animate_tags(svg, "wave-layer", wave)

    if 'id="layer-contours"' in svg:
        bfx = 0.004 + math.sin(tau * t) * 0.0008
        bfy = 0.007 + math.cos(tau * t) * 0.0008
        filt = ('<filter id="vwgLiveContour" x="-5%" y="-5%" width="110%" height="110%" '
                'color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" '
                f'baseFrequency="{bfx:.5f} {bfy:.5f}" numOctaves="2" seed="3" result="noise"/>'
                '<feDisplacementMap in="SourceGraphic" in2="noise" scale="11" '
                'xChannelSelector="R" yChannelSelector="G"/></filter>')
        svg = re.sub(r"(<svg\b[^>]*>)", lambda m: m.group(1) + "<defs>" + filt + "</defs>", svg, count=1)
        svg = re.sub(r'<g id="layer-contours"(?![^>]*\bfilter=)',
                     '<g id="layer-contours" filter="url(#vwgLiveContour)"', svg)
    return svg


def _mix_flow(f1, f2, a, b):
    gw, gh, cell, d1x, d1y = f1
    _, _, _, d2x, d2y = f2
    try:
        import numpy as np
        return (gw, gh, cell, (a * np.asarray(d1x) + b * np.asarray(d2x)).tolist(),
                (a * np.asarray(d1y) + b * np.asarray(d2y)).tolist())
    except ImportError:
        mx = [[a * p + b * q for p, q in zip(r1, r2)] for r1, r2 in zip(d1x, d2x)]
        my = [[a * p + b * q for p, q in zip(r1, r2)] for r1, r2 in zip(d1y, d2y)]
        return gw, gh, cell, mx, my


_WORKER_CACHE = {}


def _render_frame(task):
    """Worker: pose -> drive -> post-process -> rasterise one frame. Returns (index, error or None)."""
    from .postprocess import postprocess_svg_file
    from .simdrive import drive_svg_text
    from .composer import write_svg
    i, t = task["index"], task["t"]
    try:
        key = task["base"]
        if _WORKER_CACHE.get("key") != key:
            with open(key, "r", encoding="utf-8") as fh:
                base = fh.read()
            flows = None
            if task.get("flows") and os.path.exists(task["flows"]):
                with open(task["flows"], "r", encoding="utf-8") as fh:
                    flows = json.load(fh)
            _WORKER_CACHE.clear()
            _WORKER_CACHE.update(key=key, base=base, flows=flows)
        if task.get("timelapse"):
            # time-lapse: the scene stands still while the simulation runs for longer and longer
            svg = _WORKER_CACHE["base"]
            if task["strength"] > 0:
                from .simdrive import simulate_flowmap, svg_size
                W, H = svg_size(svg)
                svg, _n = drive_svg_text(svg, simulate_flowmap(W, H, task["seed"], task["mode"], task["strength"]),
                                         style=task.get("style"), rigid=task["mode"] == "wave")
            flows = None
        else:
            svg = frame_svg(_WORKER_CACHE["base"], t, task["loop_s"])
            flows = _WORKER_CACHE["flows"]
        if flows:
            ang = 2.0 * math.pi * t
            if flows["native"]:   # still frame has no drive: start from rest, shimmer, come back
                a, b = math.sin(ang), 0.5 * (1.0 - math.cos(ang))
            else:                 # still frame is D1: rotate between two flow states
                a, b = math.cos(ang), math.sin(ang)
            svg, _n = drive_svg_text(svg, _mix_flow(flows["f1"], flows["f2"], a, b),
                                     style=flows.get("style"), rigid=flows.get("mode") == "wave")
        frame = os.path.join(task["dir"], f"frame-{i:05d}")
        write_svg(frame + ".svg", svg)
        postprocess_svg_file(frame + ".svg", palette=task["palette"], **task["fx"])
        from .raster import rasterize
        rasterize(frame + ".svg", frame + ".png", task["w"], task["h"], timeout=240)
        os.remove(frame + ".svg")
        return i, None
    except Exception as exc:  # reported back, never raised across the pool
        return i, f"{type(exc).__name__}: {exc}"


def render_live_loop(job, out_path, seconds=LIVE_SECONDS, fps=LIVE_FPS, progress=None, workers=None, log=None):
    """Render ``job`` (a render_worker job dict) as a seamless looping MP4 at ``out_path``.

    ``progress(fraction)`` and ``log(text)`` are optional callbacks. Returns
    ``{"ok", "video", "poster", "frames", "secs", "error"}``.
    """
    from .engines_3d_pro import get_all_renderers
    from .simdrive import SIM_DRIVE_DEFAULT, sim_mode_for, simulate_flowmap, svg_size, drive_style
    from .postprocess import _find_group

    t0 = time.time()
    res = {"ok": False, "video": None, "poster": None, "frames": 0, "secs": 0.0, "error": None}
    say = log or (lambda _m: None)
    from .raster import available as _raster_ok
    if not _raster_ok():
        res["error"] = "rsvg-convert is not installed"
        return res
    seconds = max(4.0, min(60.0, float(seconds)))
    fps = max(6, min(30, int(fps)))
    n = int(round(seconds * fps))
    tmp = tempfile.mkdtemp(prefix="vwg-live-")
    try:
        engine, seed = job["mode_type"], job["seed"]
        fx = dict(job.get("fx", {}))
        drive = float(fx.pop("sim_drive", SIM_DRIVE_DEFAULT) or 0.0)
        look = fx.pop("sim_look", "auto")
        base_path = os.path.join(tmp, "base.svg")
        get_all_renderers(gpx_path=job.get("gpx", ""))[engine](job["width"], job["height"], seed,
                                                                job["palette"], base_path)
        with open(base_path, "r", encoding="utf-8") as fh:
            base = fh.read()
        flows_path = None
        mode, gain = sim_mode_for(engine)
        native = mode is None
        if native:
            mode, gain = "wave", 0.35
        strength = max(0.0, min(1.5, drive)) * gain
        style = drive_style(mode, look)
        if style is not None and strength > 0 and _find_group(base, "sim-stage"):
            W, H = svg_size(base)
            f1 = simulate_flowmap(W, H, seed, mode, strength)
            f2 = simulate_flowmap(W, H, seed + 7919, mode, strength)
            flows_path = os.path.join(tmp, "flows.json")
            with open(flows_path, "w", encoding="utf-8") as fh:
                json.dump({"native": native, "mode": mode, "style": style, "f1": list(f1), "f2": list(f2)}, fh)
        say(f"[LIVE] {engine}: {n} frames, {seconds:.0f} s loop at {fps} fps, motion: {mode}")
        tasks = [{"index": i, "t": i / n, "loop_s": seconds, "base": base_path, "flows": flows_path,
                  "dir": tmp, "palette": job["palette"], "fx": fx, "w": job["width"], "h": job["height"]}
                 for i in range(n)]
        _run_and_encode(tasks, tmp, fps, out_path, res, progress, workers)
        return res
    except Exception as exc:
        res["error"] = f"{type(exc).__name__}: {exc}"
        return res
    finally:
        res["secs"] = time.time() - t0
        shutil.rmtree(tmp, ignore_errors=True)


def _run_and_encode(tasks, tmp, fps, out_path, res, progress=None, workers=None, poster_index=0, hold_s=0.0):
    """Render ``tasks`` on a process pool, then encode. Fills ``res`` in place."""
    from concurrent.futures import ProcessPoolExecutor
    import multiprocessing
    n = len(tasks)
    workers = workers or max(1, min(6, os.cpu_count() or 2))
    done = 0
    errors = []
    try:
        pool = ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn"))
    except Exception:
        pool = None
    if pool is None:
        results = map(_render_frame, tasks)
    else:
        results = pool.map(_render_frame, tasks, chunksize=max(1, n // (workers * 8)))
    try:
        for _i, err in results:
            done += 1
            if err:
                errors.append(err)
            if progress:
                progress(0.92 * done / n)
    finally:
        if pool is not None:
            pool.shutdown(wait=True)
    if errors:
        res["error"] = errors[0]
        return
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    poster = os.path.splitext(out_path)[0] + ".png"
    shutil.copyfile(os.path.join(tmp, f"frame-{poster_index:05d}.png"), poster)
    res["poster"], res["frames"] = poster, n
    err = encode_video(tmp, fps, out_path, hold_s=hold_s)
    if err:
        res["error"] = err
        return
    if progress:
        progress(1.0)
    res["ok"], res["video"] = True, out_path


def render_timelapse(job, out_path, seconds=6.0, fps=24, hold_s=1.5, progress=None, workers=None, log=None):
    """Time-lapse of the simulation drive: strength 0 -> the job's sim_drive, eased, then held.

    Every frame runs the engine's simulation for longer, so the artwork visibly flows into its
    final shape. ``out_path`` ending in .gif writes a GIF, anything else an MP4. Returns the same
    dict as :func:`render_live_loop`.
    """
    from .engines_3d_pro import get_all_renderers
    from .simdrive import SIM_DRIVE_DEFAULT, sim_mode_for, drive_style

    t0 = time.time()
    res = {"ok": False, "video": None, "poster": None, "frames": 0, "secs": 0.0, "error": None}
    say = log or (lambda _m: None)
    engine = job["mode_type"]
    mode, gain = sim_mode_for(engine)
    fx = dict(job.get("fx", {}))
    target = max(0.0, min(1.5, float(fx.pop("sim_drive", SIM_DRIVE_DEFAULT) or 0.0)))
    style = drive_style(mode, fx.pop("sim_look", "auto")) or drive_style(mode, "auto")
    if mode is None:
        res["error"] = f"{engine} is a native simulation: there is no simulation drive to time-lapse"
        return res
    if target <= 0:
        res["error"] = "simulation drive is 0: raise it to make a time-lapse"
        return res
    from .raster import available as _raster_ok
    if not _raster_ok():
        res["error"] = "rsvg-convert is not installed"
        return res
    seconds = max(2.0, min(30.0, float(seconds)))
    fps = max(6, min(30, int(fps)))
    n = int(round(seconds * fps))
    tmp = tempfile.mkdtemp(prefix="vwg-lapse-")
    try:
        base_path = os.path.join(tmp, "base.svg")
        get_all_renderers(gpx_path=job.get("gpx", ""))[engine](job["width"], job["height"], job["seed"],
                                                                job["palette"], base_path)
        say(f"[LAPSE] {engine}: {n} frames, drive 0 -> {target:.2f} ({mode}), {seconds:.0f} s at {fps} fps")
        tasks = []
        for i in range(n):
            u = i / max(1, n - 1)
            e = u * u * (3 - 2 * u)            # smoothstep: starts and lands gently
            tasks.append({"index": i, "t": u, "timelapse": True, "strength": target * gain * e, "mode": mode, "style": style,
                          "seed": job["seed"], "loop_s": seconds, "base": base_path, "flows": None, "dir": tmp,
                          "palette": job["palette"], "fx": fx, "w": job["width"], "h": job["height"]})
        _run_and_encode(tasks, tmp, fps, out_path, res, progress, workers, poster_index=n - 1, hold_s=hold_s)
        return res
    except Exception as exc:
        res["error"] = f"{type(exc).__name__}: {exc}"
        return res
    finally:
        res["secs"] = time.time() - t0
        shutil.rmtree(tmp, ignore_errors=True)


def encode_video(frame_dir, fps, out_path, hold_s=0.0):
    """Encode frame-%05d.png to H.264 MP4 (or an animated GIF if the path ends in .gif). Returns an error or None."""
    pattern = os.path.join(frame_dir, "frame-%05d.png")
    if out_path.lower().endswith(".gif") or not shutil.which("ffmpeg"):
        if not out_path.lower().endswith(".gif"):
            return "ffmpeg is not installed (needed for MP4); export a .gif instead"
        if shutil.which("ffmpeg"):   # one shared palette: far smaller and steadier than per-frame
            vf = "split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=sierra2_4a"
            if hold_s > 0:
                vf = f"tpad=stop_mode=clone:stop_duration={hold_s:.2f}," + vf
            try:
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", pattern,
                                "-vf", vf, "-loop", "0", out_path], check=True, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, text=True, timeout=900)
                return None
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                pass
        return _encode_gif(frame_dir, fps, out_path, hold_s)
    vf = "pad=ceil(iw/2)*2:ceil(ih/2)*2"
    if hold_s > 0:
        vf += f",tpad=stop_mode=clone:stop_duration={hold_s:.2f}"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", pattern,
           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
           "-vf", vf, "-movflags", "+faststart", out_path]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=900)
    except subprocess.CalledProcessError as err:
        return "ffmpeg: " + (err.stderr or "").strip()[-300:]
    except subprocess.TimeoutExpired:
        return "ffmpeg timed out"
    return None


def _encode_gif(frame_dir, fps, out_path, hold_s=0.0):
    try:
        from PIL import Image
    except ImportError:
        return "Pillow is needed for GIF export"
    names = sorted(f for f in os.listdir(frame_dir) if f.startswith("frame-") and f.endswith(".png"))
    frames = [Image.open(os.path.join(frame_dir, f)).convert("RGB").quantize(256) for f in names]
    if not frames:
        return "no frames"
    durations = [int(round(1000 / fps))] * len(frames)
    durations[-1] += int(hold_s * 1000)
    frames[0].save(out_path, save_all=True, append_images=frames[1:], duration=durations,
                   loop=0, optimize=False, disposal=1)
    return None


def video_to_gif(video, gif, width=1920, fps=15):
    """Make an animated GIF from the loop video (for swww). Returns an error or None."""
    if not shutil.which("ffmpeg"):
        return "ffmpeg is not installed"
    vf = (f"fps={fps},scale={width}:-1:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];"
          "[b][p]paletteuse=dither=sierra2_4a")
    try:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-vf", vf, "-loop", "0", gif],
                       check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=900)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as err:
        return f"gif: {err}"
    return None


# ----------------------------------------------------------------------------- playback

def _desktop():
    return os.environ.get("XDG_CURRENT_DESKTOP", "").lower()


def _is_wayland():
    return bool(os.environ.get("WAYLAND_DISPLAY")) or os.environ.get("XDG_SESSION_TYPE") == "wayland"


def pick_backend():
    """Name the player that will be used here: mpvpaper, swww, xwinwrap, or None."""
    de = _desktop()
    big_de = any(k in de for k in ("gnome", "kde", "plasma", "ubuntu", "cinnamon"))
    if _is_wayland():
        if shutil.which("mpvpaper") and not big_de:
            return "mpvpaper"
        if shutil.which("swww") and not big_de:
            return "swww"
        return None
    if os.environ.get("DISPLAY") and shutil.which("xwinwrap") and shutil.which("mpv"):
        return "xwinwrap"
    return None


def _screen_geometry():
    try:
        out = subprocess.run(["xrandr", "--current"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             text=True, timeout=3).stdout
        m = re.search(r"current (\d+) x (\d+)", out)
        if m:
            return f"{m.group(1)}x{m.group(2)}+0+0"
    except Exception:
        pass
    return "1920x1080+0+0"


def _read_state():
    try:
        with open(_STATE, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def _alive(pid):
    try:
        os.kill(int(pid), 0)
        return True
    except (OSError, ValueError, TypeError):
        return False


def live_status():
    """Return the saved state ({"backend", "pid", "video"}) if a live wallpaper is playing, else None."""
    st = _read_state()
    if st.get("backend") == "swww":
        return st if st.get("video") else None
    return st if st.get("pid") and _alive(st["pid"]) else None


def stop_live_wallpaper(keep_autostart=False):
    """Stop the player this module started. Returns True if something was stopped."""
    st = _read_state()
    stopped = False
    if st.get("audio_pid") and _alive(st["audio_pid"]):
        try:
            os.kill(int(st["audio_pid"]), signal.SIGTERM)
        except OSError:
            pass
    if st.get("pid") and _alive(st["pid"]):
        try:
            os.killpg(int(st["pid"]), signal.SIGTERM)
        except OSError:
            try:
                os.kill(int(st["pid"]), signal.SIGTERM)
            except OSError:
                pass
        stopped = True
    elif IN_FLATPAK and st.get("backend") in ("mpvpaper", "xwinwrap"):
        # started by an earlier run of the sandbox: its pid is gone, the host player is not
        subprocess.run(["pkill", "-x", st["backend"]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       check=False)
        stopped = True
    try:
        os.remove(_STATE)
    except OSError:
        pass
    if not keep_autostart:
        set_autostart(None)
    return stopped


def start_live_wallpaper(video, poster=None, autostart=True, audio=False):
    """Play ``video`` as the desktop background. Returns {"ok", "backend", "message"}.

    With ``audio`` (mpvpaper / xwinwrap only) the loop reacts to the music the computer plays.
    """
    video = os.path.abspath(video)
    if not os.path.exists(video):
        return {"ok": False, "backend": None, "message": f"video not found: {video}"}
    stop_live_wallpaper(keep_autostart=True)
    try:
        from .themepair import stop_theme_pair
        stop_theme_pair()   # a colour-scheme watcher would paint over the video
    except Exception:
        pass
    backend = pick_backend()
    cmd = None
    ipc = None
    if audio and backend in ("mpvpaper", "xwinwrap"):
        from .audioreact import available as _audio_ok, socket_path
        if _audio_ok():
            ipc = socket_path()
            try:
                os.remove(ipc)
            except OSError:
                pass
    if backend == "mpvpaper":
        opts = "no-audio loop panscan=1.0 hwdec=auto" + (f" input-ipc-server={ipc}" if ipc else "")
        cmd = ["mpvpaper", "-o", opts, "ALL", video]
    elif backend == "xwinwrap":
        cmd = ["xwinwrap", "-g", _screen_geometry(), "-ni", "-s", "-nf", "-b", "-un", "-ov", "-fdt", "-argb",
               "--", "mpv", "-wid", "WID", "--loop", "--no-audio", "--no-osc", "--no-osd-bar", "--no-input-default-bindings",
               "--panscan=1.0", "--hwdec=auto", "--really-quiet"] + ([f"--input-ipc-server={ipc}"] if ipc else []) + [video]
    elif backend == "swww":
        gif = os.path.splitext(video)[0] + ".gif"
        if not os.path.exists(gif) or os.path.getmtime(gif) < os.path.getmtime(video):
            err = video_to_gif(video, gif)
            if err:
                return {"ok": False, "backend": backend, "message": err}
        subprocess.run(["swww", "img", gif, "--transition-type", "fade"], check=False)
        _save_state({"backend": "swww", "pid": None, "video": video})
        set_autostart(video if autostart else None)
        return {"ok": True, "backend": "swww", "message": f"swww is playing {os.path.basename(gif)}"}
    if cmd is None:
        # No video player for this desktop: set the first frame as a still, report the video.
        still = poster if poster and os.path.exists(poster) else None
        if still:
            from .system_io import set_linux_wallpaper
            try:
                set_linux_wallpaper(still)
            except Exception:
                pass
        hint = ("install mpvpaper (Wayland) or xwinwrap + mpv (X11)" if not any(
            k in _desktop() for k in ("gnome", "kde", "plasma")) else
            "GNOME/KDE need a video wallpaper extension (e.g. Hidamari, Smart Video Wallpaper)")
        return {"ok": False, "backend": None,
                "message": f"No live wallpaper player found: {hint}. Video: {video}"}
    log = open(os.devnull, "wb")
    proc = subprocess.Popen(cmd, stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True)
    time.sleep(0.4)
    if proc.poll() is not None:
        return {"ok": False, "backend": backend, "message": f"{backend} exited with code {proc.returncode}"}
    st = {"backend": backend, "pid": proc.pid, "video": video, "audio": bool(ipc)}
    note = ""
    if ipc:
        from .audioreact import start_reactor
        st["audio_pid"] = start_reactor()
        note = ", reacting to music"
    elif audio:
        note = " (music reaction needs mpvpaper or xwinwrap + mpv, and parec or pw-record)"
    _save_state(st)
    set_autostart(video if autostart else None, audio=bool(ipc))
    return {"ok": True, "backend": backend, "message": f"{backend} is playing {os.path.basename(video)}{note}"}


def _save_state(st):
    os.makedirs(_STATE_DIR, exist_ok=True)
    with open(_STATE, "w", encoding="utf-8") as fh:
        json.dump(st, fh)


def set_autostart(video, audio=False):
    """Write (or with None remove) an XDG autostart entry that resumes the live wallpaper at login."""
    if not video:
        try:
            os.remove(_AUTOSTART)
        except OSError:
            pass
        return
    os.makedirs(os.path.dirname(_AUTOSTART), exist_ok=True)
    with open(_AUTOSTART, "w", encoding="utf-8") as fh:
        fh.write("[Desktop Entry]\nType=Application\nName=VectorWallGen live wallpaper\n"
                 f"Exec={launch_command()} --live-play \"{video}\"{' --live-audio' if audio else ''}\n"
                 "X-GNOME-Autostart-enabled=true\nNoDisplay=true\n")


def live_size(width, height, cap=3840):
    """Clamp a render size for video (keeps the aspect, even dimensions, at most ``cap`` wide)."""
    if width > cap:
        height = int(round(height * cap / width))
        width = cap
    return width - width % 2, height - height % 2


if __name__ == "__main__":  # pragma: no cover
    print(pick_backend() or "no player", file=sys.stderr)
