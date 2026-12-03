"""Monitor detection and continuous multi-monitor spans.

``detect_monitors()`` asks the compositor for the real monitor layout (Hyprland, Sway, KDE
Plasma via kscreen-doctor, then RandR via xrandr, which also covers XWayland). A panorama
rendered at the layout's bounding box is cut along the real monitor rectangles, so a picture
runs continuously across screens of different sizes and positions, and every monitor gets the
slice that sits in front of it.
"""

import json
import os
import re
import shutil
import subprocess

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


def _run(cmd, timeout=3):
    try:
        return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                              timeout=timeout).stdout
    except Exception:
        return ""


def _from_hyprland():
    if not (os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") and shutil.which("hyprctl")):
        return []
    try:
        data = json.loads(_run(["hyprctl", "monitors", "-j"]) or "[]")
    except ValueError:
        return []
    out = []
    for m in data:
        scale = float(m.get("scale", 1.0) or 1.0)
        w, h = int(m["width"]), int(m["height"])
        if int(m.get("transform", 0)) % 2:
            w, h = h, w
        # positions are in logical (scaled) pixels; keep physical size for the image
        out.append({"name": m["name"], "x": int(m["x"]), "y": int(m["y"]), "w": w, "h": h,
                    "lw": int(round(w / scale)), "lh": int(round(h / scale)), "primary": bool(m.get("focused"))})
    return out


def _from_sway():
    if not (os.environ.get("SWAYSOCK") and shutil.which("swaymsg")):
        return []
    try:
        data = json.loads(_run(["swaymsg", "-t", "get_outputs", "-r"]) or "[]")
    except ValueError:
        return []
    out = []
    for o in data:
        if not o.get("active"):
            continue
        r = o["rect"]
        mode = o.get("current_mode") or {}
        w, h = int(mode.get("width", r["width"])), int(mode.get("height", r["height"]))
        if str(o.get("transform", "normal")) in ("90", "270", "flipped-90", "flipped-270"):
            w, h = h, w
        out.append({"name": o["name"], "x": int(r["x"]), "y": int(r["y"]), "w": w, "h": h,
                    "lw": int(r["width"]), "lh": int(r["height"]), "primary": bool(o.get("focused"))})
    return out


def _from_kscreen():
    if not shutil.which("kscreen-doctor"):
        return []
    try:
        data = json.loads(_run(["kscreen-doctor", "-j"], timeout=5) or "{}")
    except ValueError:
        return []
    out = []
    for o in data.get("outputs", []):
        if not (o.get("enabled") and o.get("connected")):
            continue
        mode = next((m for m in o.get("modes", []) if m.get("id") == o.get("currentModeId")), None)
        if not mode:
            continue
        w, h = int(mode["size"]["width"]), int(mode["size"]["height"])
        if int(o.get("rotation", 1)) in (2, 8):
            w, h = h, w
        scale = float(o.get("scale", 1.0) or 1.0)
        pos = o.get("pos", {"x": 0, "y": 0})
        out.append({"name": o.get("name", "?"), "x": int(pos["x"]), "y": int(pos["y"]), "w": w, "h": h,
                    "lw": int(round(w / scale)), "lh": int(round(h / scale)), "primary": bool(o.get("priority") == 1)})
    return out


_XRANDR_MON = re.compile(r"^\s*(\d+):\s+\+?(\*?)(\S+)\s+(\d+)/\d+x(\d+)/\d+\+(-?\d+)\+(-?\d+)\s+(\S+)", re.M)


def _from_xrandr():
    if not (os.environ.get("DISPLAY") and shutil.which("xrandr")):
        return []
    out = []
    for m in _XRANDR_MON.finditer(_run(["xrandr", "--listmonitors"])):
        idx, star, _name, w, h, x, y, output = m.groups()
        out.append({"name": output, "x": int(x), "y": int(y), "w": int(w), "h": int(h), "lw": int(w), "lh": int(h),
                    "primary": bool(star), "index": int(idx)})
    return out


def detect_monitors():
    """Return the active monitors as dicts {name, x, y, w, h, lw, lh, primary}, left to right.

    ``x``/``y`` and ``lw``/``lh`` are the layout position and size in logical pixels; ``w``/``h``
    are physical pixels. Returns [] when nothing can be detected.
    """
    for probe in (_from_hyprland, _from_sway, _from_kscreen, _from_xrandr):
        mons = probe()
        if mons:
            return sorted(mons, key=lambda m: (m["x"], m["y"]))
    return []


def span_size(mons, min_height=0):
    """Pixel size of a panorama that covers every monitor at (at least) its physical density.

    Returns (W, H, scale): the layout's logical bounding box times ``scale``.
    """
    if not mons:
        return 0, 0, 1.0
    x0, y0 = min(m["x"] for m in mons), min(m["y"] for m in mons)
    x1, y1 = max(m["x"] + m["lw"] for m in mons), max(m["y"] + m["lh"] for m in mons)
    scale = max(1.0, max(m["w"] / max(1, m["lw"]) for m in mons))
    bw, bh = x1 - x0, y1 - y0
    if min_height and bh * scale < min_height:
        scale = min_height / bh
    return int(round(bw * scale)), int(round(bh * scale)), scale


def describe(mons):
    """Short human-readable layout, e.g. 'DP-1 2560×1440 + HDMI-A-1 1920×1080 (rotated)'."""
    return " + ".join(f"{m['name']} {m['w']}×{m['h']}" for m in mons)


def split_by_monitors(png_path, mons):
    """Cut a panorama along the monitor rectangles. Returns [(monitor, part_path), ...].

    The panorama may be any size: rectangles are mapped from the layout's bounding box to the
    image, and each slice is resized to the monitor's physical resolution.
    """
    if not HAS_PIL or not mons or not os.path.exists(png_path):
        return []
    x0, y0 = min(m["x"] for m in mons), min(m["y"] for m in mons)
    bw = max(m["x"] + m["lw"] for m in mons) - x0
    bh = max(m["y"] + m["lh"] for m in mons) - y0
    base, ext = os.path.splitext(png_path)
    out = []
    with Image.open(png_path) as im:
        sx, sy = im.width / max(1, bw), im.height / max(1, bh)
        for i, m in enumerate(mons):
            box = (int(round((m["x"] - x0) * sx)), int(round((m["y"] - y0) * sy)),
                   int(round((m["x"] - x0 + m["lw"]) * sx)), int(round((m["y"] - y0 + m["lh"]) * sy)))
            part = im.crop(box)
            if part.size != (m["w"], m["h"]):
                part = part.resize((m["w"], m["h"]), Image.LANCZOS)
            safe = re.sub(r"[^\w.-]+", "_", m["name"])
            path = f"{base}-mon{i + 1}-{safe}{ext}"
            part.save(path, "PNG")
            out.append((m, path))
    return out


def set_span_wallpaper(panorama, parts):
    """Apply a continuous span: per-monitor slices where the desktop supports it, otherwise the
    panorama in 'spanned' mode (GNOME, Cinnamon, MATE). Returns a short description."""
    de = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()
    pano = os.path.abspath(panorama)
    if "gnome" in de or "ubuntu" in de or "unity" in de:
        uri = f"file://{pano}"
        for key in ("picture-uri", "picture-uri-dark"):
            subprocess.run(["gsettings", "set", "org.gnome.desktop.background", key, uri], check=False)
        subprocess.run(["gsettings", "set", "org.gnome.desktop.background", "picture-options", "spanned"],
                       check=False)
        return "GNOME spanned"
    if "cinnamon" in de:
        subprocess.run(["gsettings", "set", "org.cinnamon.desktop.background", "picture-uri", f"file://{pano}"],
                       check=False)
        subprocess.run(["gsettings", "set", "org.cinnamon.desktop.background", "picture-options", "spanned"],
                       check=False)
        return "Cinnamon spanned"
    if not parts:
        from .system_io import set_linux_wallpaper
        set_linux_wallpaper(pano)
        return "single image"
    parts = [(m, os.path.abspath(p)) for m, p in parts]
    if "kde" in de or "plasma" in de:
        table = ", ".join(f'"{m["x"]},{m["y"]}": "file://{p}"' for m, p in parts)
        script = (
            f'var imgs = {{{table}}}; var ds = desktops(); for (var i = 0; i < ds.length; i++) {{ '
            'var d = ds[i]; var g = screenGeometry(d.screen); var u = imgs[g.x + "," + g.y]; if (!u) continue; '
            'd.wallpaperPlugin = "org.kde.image"; '
            'd.currentConfigGroup = Array("Wallpaper", "org.kde.image", "General"); d.writeConfig("Image", u); }')
        qdbus = shutil.which("qdbus6") or shutil.which("qdbus") or "qdbus"
        subprocess.run([qdbus, "org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell.evaluateScript", script],
                       check=False)
        return "KDE per screen"
    if shutil.which("swww") and (os.environ.get("WAYLAND_DISPLAY") or "hyprland" in de or "sway" in de):
        for m, p in parts:
            subprocess.run(["swww", "img", "-o", m["name"], p, "--transition-type", "fade"], check=False)
        return "swww per output"
    if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") and shutil.which("hyprctl"):
        for m, p in parts:
            subprocess.run(["hyprctl", "hyprpaper", "preload", p], check=False)
            subprocess.run(["hyprctl", "hyprpaper", "wallpaper", f"{m['name']},{p}"], check=False)
        return "hyprpaper per output"
    if os.environ.get("SWAYSOCK") and shutil.which("swaybg"):
        cmd = ["swaybg"]
        for m, p in parts:
            cmd += ["-o", m["name"], "-i", p, "-m", "fill"]
        subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
        return "swaybg per output"
    if shutil.which("feh") and os.environ.get("DISPLAY"):
        # feh assigns images to Xinerama screens in index order
        ordered = sorted(parts, key=lambda mp: mp[0].get("index", 0))
        subprocess.run(["feh", "--no-fehbg", "--bg-fill"] + [p for _m, p in ordered], check=False)
        return "feh per screen"
    from .system_io import set_linux_wallpaper
    set_linux_wallpaper(pano)
    return "single image"
