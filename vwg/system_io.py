import os
import shutil
import subprocess
import sys
from . import APP_VERSION

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import tkinter as _tk
    HAS_TK = True
except ImportError:
    HAS_TK = False

HAS_NUMPY = False
try:
    import numpy as _np
    HAS_NUMPY = True
except ImportError:
    pass

def ensure_output_subdirs(base_dir: str) -> dict:
    base = os.path.expanduser(base_dir)
    dirs = {
        "base": base,
        "html": os.path.join(base, "html"),
        "png": os.path.join(base, "png"),
        "svg": os.path.join(base, "svg"),
    }
    for d in dirs.values():
        os.makedirs(d, exist_ok=True)
    return dirs


def resolve_output_suffix(dirs: dict, prefix: str, target_themes: list) -> str:
    def series_exists(suffix: str) -> bool:
        for t in target_themes:
            if os.path.exists(os.path.join(dirs["png"], f"{prefix}-{t}{suffix}.png")):
                return True
            if os.path.exists(os.path.join(dirs["svg"], f"{prefix}-{t}{suffix}.svg")):
                return True
            if os.path.exists(os.path.join(dirs["html"], f"{prefix}-{t}{suffix}.html")):
                return True
        return False

    if not series_exists(""):
        return ""
    counter = 1
    while series_exists(str(counter)):
        counter += 1
    return str(counter)


def split_panorama_png(png_path: str, cols: int) -> list:
    """Slice a panoramic PNG horizontally into `cols` monitor wallpapers."""
    if cols <= 1 or not HAS_PIL or not os.path.exists(png_path):
        return []
    out_paths = []
    base, ext = os.path.splitext(png_path)
    with Image.open(png_path) as im:
        w, h = im.size
        tile_w = w // cols
        for i in range(cols):
            x0 = i * tile_w
            x1 = w if i == cols - 1 else (i + 1) * tile_w
            crop = im.crop((x0, 0, x1, h))
            part_path = f"{base}-mon{i+1}{ext}"
            crop.save(part_path, "PNG")
            out_paths.append(part_path)
    return out_paths


def install_systemd_diurnal_timer(engine: str, width: int, height: int, out_dir: str,
                                  symmetry: str = "none", mood: str = "neutral", scene: bool = False,
                                  weather: str = ""):
    from .sandbox import host_config_dir, launch_command
    sys_dir = os.path.join(host_config_dir(), "systemd", "user")
    os.makedirs(sys_dir, exist_ok=True)
    service_path = os.path.join(sys_dir, "vectorwallgen-auto.service")
    timer_path = os.path.join(sys_dir, "vectorwallgen-auto.timer")

    scene_args = ""
    if scene:
        from .scenes import parse_location
        loc = parse_location(weather)
        scene_args = " --scene" + (f" --weather {loc[0]},{loc[1]}" if loc else "")
    service_unit = (
        "[Unit]\n"
        "Description=VectorWallGen Diurnal Procedural Wallpaper Update\n\n"
        "[Service]\n"
        "Type=oneshot\n"
        f"ExecStart={launch_command()} --auto-wallpaper "
        f"--type {engine} --mode auto --symmetry {symmetry} --mood {'neutral' if scene else mood} "
        f"--width {width} --height {height} --out \"{out_dir}\" --no-html{scene_args}\n"
    )
    timer_unit = (
        "[Unit]\n"
        "Description=Run VectorWallGen Diurnal Wallpaper Update Hourly\n\n"
        "[Timer]\n"
        "OnCalendar=hourly\n"
        "OnBootSec=2min\n"
        "Persistent=true\n\n"
        "[Install]\n"
        "WantedBy=timers.target\n"
    )
    with open(service_path, "w", encoding="utf-8") as fh:
        fh.write(service_unit)
    with open(timer_path, "w", encoding="utf-8") as fh:
        fh.write(timer_unit)

    subprocess.run(["systemctl", "--user", "daemon-reload"], check=True)
    subprocess.run(["systemctl", "--user", "enable", "--now", "vectorwallgen-auto.timer"], check=True)


def remove_systemd_diurnal_timer():
    subprocess.run(["systemctl", "--user", "disable", "--now", "vectorwallgen-auto.timer"], check=False)


def is_systemd_timer_active() -> bool:
    try:
        res = subprocess.run(
            ["systemctl", "--user", "is-active", "vectorwallgen-auto.timer"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=3)
        return res.stdout.strip() == "active"
    except Exception:
        return False


def _live_player() -> str:
    try:
        from .livewall import pick_backend
        return pick_backend() or "none (mpvpaper / swww / xwinwrap + mpv)"
    except Exception as exc:
        return f"? ({exc})"


def _sandbox_line() -> str:
    try:
        from .sandbox import describe
        return describe()
    except Exception as exc:
        return f"? ({exc})"


def run_environment_diagnostics() -> str:
    from .raster import backend as _raster_backend
    rsvg = shutil.which("rsvg-convert") or _raster_backend() or "MISSING"
    wl_copy = shutil.which("wl-copy") or shutil.which("xclip") or "MISSING"
    de = os.environ.get("XDG_CURRENT_DESKTOP", "unknown")
    session = os.environ.get("XDG_SESSION_TYPE", "unknown")
    lines = [
        f"VectorWallGen v{APP_VERSION} — Environment Check",
        f"  Python:        {sys.version.split()[0]}",
        f"  Desktop / Env: {de} ({session})",
        f"  tkinter (GUI): {'OK' if HAS_TK else 'MISSING'}",
        f"  rsvg-convert:  {rsvg}",
        f"  numpy accel:   {'OK' if HAS_NUMPY else 'stdlib fallback'}",
        f"  Pillow (PIL):  {'OK' if HAS_PIL else 'stdlib fallback'}",
        f"  Clipboard CLI: {wl_copy}",
        f"  ffmpeg (live): {shutil.which('ffmpeg') or 'MISSING'}",
        f"  Live player:   {_live_player()}",
        f"  Sandbox:       {_sandbox_line()}",
    ]
    return "\n".join(lines)


def set_linux_wallpaper(png_path: str):
    """Apply desktop wallpaper across Wayland (Hyprland, Sway, KDE, GNOME) and X11."""
    abs_path = os.path.abspath(png_path)
    uri = f"file://{abs_path}"
    de = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()

    from .sandbox import IN_FLATPAK, host_available, portal_set_wallpaper
    if IN_FLATPAK and not host_available():
        # sandbox without host access: the desktop portal is the only way out
        if portal_set_wallpaper(abs_path):
            return
        raise RuntimeError("The wallpaper portal refused the request. Allow host access "
                           "(org.freedesktop.Flatpak) for this app, e.g. with Flatseal.")

    if "hyprland" in de or os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        if shutil.which("swww"):
            subprocess.run(["swww", "img", abs_path, "--transition-type", "fade"], check=False)
            return
        if shutil.which("hyprctl"):
            subprocess.run(["hyprctl", "hyprpaper", "preload", abs_path], check=False)
            subprocess.run(["hyprctl", "hyprpaper", "wallpaper", f",{abs_path}"], check=False)
            return

    if "sway" in de or os.environ.get("SWAYSOCK"):
        if shutil.which("swww"):
            subprocess.run(["swww", "img", abs_path, "--transition-type", "fade"], check=False)
            return
        if shutil.which("swaybg"):
            subprocess.Popen(["swaybg", "-i", abs_path, "-m", "fill"])
            return

    if "gnome" in de or "ubuntu" in de or "cinnamon" in de:
        subprocess.run(["gsettings", "set", "org.gnome.desktop.background", "picture-uri", uri], check=False)
        subprocess.run(["gsettings", "set", "org.gnome.desktop.background", "picture-uri-dark", uri], check=False)
        # a monitor span leaves "spanned" behind; a single picture fills each screen
        subprocess.run(["gsettings", "set", "org.gnome.desktop.background", "picture-options", "zoom"], check=False)
    elif "kde" in de or "plasma" in de:
        script = (
            'var allDesktops = desktops(); for (i=0;i<allDesktops.length;i++) { '
            'd = allDesktops[i]; d.wallpaperPlugin = "org.kde.image"; '
            'd.currentConfigGroup = Array("Wallpaper", "org.kde.image", "General"); '
            f'd.writeConfig("Image", "{uri}"); }}'
        )
        qdbus_cmd = shutil.which("qdbus6") or shutil.which("qdbus") or "qdbus"
        subprocess.run([qdbus_cmd, "org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell.evaluateScript", script], check=False)
    else:
        if shutil.which("swww"):
            subprocess.run(["swww", "img", abs_path], check=False)
        elif shutil.which("feh"):
            subprocess.run(["feh", "--bg-fill", abs_path], check=False)


def copy_png_to_clipboard(png_path: str):
    abs_path = os.path.abspath(png_path)
    if os.environ.get("WAYLAND_DISPLAY") and shutil.which("wl-copy"):
        with open(abs_path, "rb") as fh:
            subprocess.run(["wl-copy", "--type", "image/png"], stdin=fh, check=True)
        return
    if shutil.which("xclip"):
        subprocess.run(["xclip", "-selection", "clipboard", "-t", "image/png", "-i", abs_path], check=True)
        return
    raise RuntimeError("Neither wl-copy nor xclip is installed.")



# ----------------------------------------------------------------------------- recipe inside PNG
PNG_RECIPE_KEY = "vectorwallgen"


def write_png_preset(png_path, data):
    """Store the generation recipe as a tEXt chunk just before IEND (no re-encode, ~instant)."""
    import json
    import struct
    import zlib
    payload = PNG_RECIPE_KEY.encode("latin-1") + b"\x00" + json.dumps(data, ensure_ascii=True,
                                                                     separators=(",", ":")).encode("ascii")
    chunk = struct.pack(">I", len(payload)) + b"tEXt" + payload
    chunk += struct.pack(">I", zlib.crc32(b"tEXt" + payload) & 0xFFFFFFFF)
    with open(png_path, "r+b") as fh:
        fh.seek(-12, os.SEEK_END)
        tail = fh.read(12)
        if tail[4:8] != b"IEND":
            raise ValueError("not a PNG with a trailing IEND chunk")
        fh.seek(-12, os.SEEK_END)
        fh.write(chunk + tail)


def read_png_preset(png_path):
    """Return the recipe dict stored by write_png_preset, or None (reads only the file tail)."""
    import json
    import struct
    marker = b"tEXt" + PNG_RECIPE_KEY.encode("latin-1") + b"\x00"
    with open(png_path, "rb") as fh:
        if fh.read(8) != b"\x89PNG\r\n\x1a\n":
            return None
        fh.seek(0, os.SEEK_END)
        size = fh.tell()
        fh.seek(max(0, size - 262144))
        tail = fh.read()
    i = tail.rfind(marker)
    if i < 4:
        return None
    length = struct.unpack(">I", tail[i - 4:i])[0]
    raw = tail[i + 4 + len(PNG_RECIPE_KEY) + 1:i + 4 + length]
    try:
        data = json.loads(raw.decode("latin-1"))
    except ValueError:
        return None
    return data if isinstance(data, dict) else None
