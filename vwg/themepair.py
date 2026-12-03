"""Light/dark wallpaper pairs that follow the system colour scheme.

One recipe is rendered twice, with a light and a dark palette, and handed to the desktop:

* GNOME: natively, through ``picture-uri`` (light) and ``picture-uri-dark`` (dark).
* KDE Plasma: as a wallpaper package with ``contents/images`` and ``contents/images_dark``;
  Plasma picks the variant that matches the colour scheme.
* Everything else (Hyprland, Sway, X11 window managers, ...): a tiny watcher process reads the
  colour scheme from the XDG desktop portal (or GNOME's ``color-scheme`` key) and swaps the
  wallpaper when it changes. Without either, it follows the clock (light 07:00-19:00).
"""

import json
import os
import shutil
import signal
import subprocess
import sys
import time

# palettes that belong together; anything else pairs with SOL (light) or LUNA (dark)
PAIRS = {"sol": "luna", "midsol": "midluna", "parchment": "noir", "arctic": "blueprint",
         "monochrome": "eclipse", "sumie": "noir", "nordic": "lavender", "bauhaus": "noir"}

_STATE_DIR = os.path.join(os.environ.get("XDG_CACHE_HOME", os.path.expanduser("~/.cache")), "vectorwallgen")
_STATE = os.path.join(_STATE_DIR, "theme-pair.json")
_AUTOSTART = os.path.join(os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config")),
                          "autostart", "vectorwallgen-theme-pair.desktop")
_KDE_PKG_ROOT = os.path.join(os.environ.get("XDG_DATA_HOME", os.path.expanduser("~/.local/share")), "wallpapers")


def is_dark_palette(palette):
    c = palette.get("bg_center", "#000000").lstrip("#")
    try:
        r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        return True
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0 < 0.5


def pair_for(key, themes, palette=None):
    """Return (light_key, dark_key) for palette ``key`` (``palette`` is used for custom ones)."""
    rev = {v: k for k, v in PAIRS.items()}
    pal = palette or themes.get(key)
    if pal is None:
        return "sol", "luna"
    if is_dark_palette(pal):
        return rev.get(key, "sol"), key
    return key, PAIRS.get(key, "luna")


# ----------------------------------------------------------------------------- colour scheme

def system_prefers_dark():
    """True/False from the desktop portal or GNOME settings; None when nothing answers."""
    if shutil.which("gdbus"):
        try:
            out = subprocess.run(
                ["gdbus", "call", "--session", "--dest", "org.freedesktop.portal.Desktop",
                 "--object-path", "/org/freedesktop/portal/desktop",
                 "--method", "org.freedesktop.portal.Settings.Read", "org.freedesktop.appearance", "color-scheme"],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=3).stdout
            # "(<<uint32 1>>,)": 1 = prefer dark, 2 = prefer light, 0 = no preference
            digits = [ch for ch in out.split("uint32")[-1] if ch.isdigit()] if "uint32" in out else []
            if digits:
                v = int(digits[0])
                if v in (1, 2):
                    return v == 1
        except Exception:
            pass
    if shutil.which("gsettings"):
        try:
            out = subprocess.run(["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"],
                                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=3).stdout
            if out.strip():
                return "dark" in out
        except Exception:
            pass
    return None


def _clock_prefers_dark():
    h = time.localtime().tm_hour
    return not (7 <= h < 19)


# ----------------------------------------------------------------------------- applying

def _stop_watcher():
    try:
        with open(_STATE, "r", encoding="utf-8") as fh:
            st = json.load(fh)
    except (OSError, ValueError):
        return False
    pid = st.get("pid")
    if pid and pid != os.getpid():
        try:
            os.kill(int(pid), signal.SIGTERM)
            return True
        except OSError:
            pass
    return False


def stop_theme_pair():
    """Stop following the colour scheme (the current wallpaper stays)."""
    stopped = _stop_watcher()
    for path in (_STATE, _AUTOSTART):
        try:
            os.remove(path)
        except OSError:
            pass
    return stopped


def _kde_package(light, dark):
    """Write a Plasma wallpaper package with a light and a dark image; return its folder."""
    from PIL import Image
    os.makedirs(_KDE_PKG_ROOT, exist_ok=True)
    for name in os.listdir(_KDE_PKG_ROOT):
        if name.startswith("vectorwallgen-pair-"):
            shutil.rmtree(os.path.join(_KDE_PKG_ROOT, name), ignore_errors=True)
    pid = f"vectorwallgen-pair-{int(time.time())}"
    root = os.path.join(_KDE_PKG_ROOT, pid)
    for sub, src in (("images", light), ("images_dark", dark)):
        d = os.path.join(root, "contents", sub)
        os.makedirs(d, exist_ok=True)
        with Image.open(src) as im:
            size = im.size
        shutil.copyfile(src, os.path.join(d, f"{size[0]}x{size[1]}.png"))
    with open(os.path.join(root, "metadata.json"), "w", encoding="utf-8") as fh:
        json.dump({"KPlugin": {"Id": pid, "Name": "VectorWallGen light/dark", "License": "GPL-3.0",
                               "Authors": [{"Name": "VectorWallGen"}]}}, fh, indent=1)
    return root


def apply_theme_pair(light, dark, watch=True):
    """Set ``light``/``dark`` PNGs as a wallpaper pair. Returns a short description."""
    light, dark = os.path.abspath(light), os.path.abspath(dark)
    stop_theme_pair()
    try:
        from .livewall import stop_live_wallpaper
        stop_live_wallpaper()
    except Exception:
        pass
    de = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()
    if any(k in de for k in ("gnome", "ubuntu", "unity")):
        subprocess.run(["gsettings", "set", "org.gnome.desktop.background", "picture-uri", f"file://{light}"],
                       check=False)
        subprocess.run(["gsettings", "set", "org.gnome.desktop.background", "picture-uri-dark", f"file://{dark}"],
                       check=False)
        subprocess.run(["gsettings", "set", "org.gnome.desktop.background", "picture-options", "zoom"], check=False)
        return "GNOME light/dark"
    if "kde" in de or "plasma" in de:
        pkg = _kde_package(light, dark)
        script = (
            'var ds = desktops(); for (var i = 0; i < ds.length; i++) { var d = ds[i]; '
            'd.wallpaperPlugin = "org.kde.image"; '
            'd.currentConfigGroup = Array("Wallpaper", "org.kde.image", "General"); '
            f'd.writeConfig("Image", "file://{pkg}/"); }}')
        qdbus = shutil.which("qdbus6") or shutil.which("qdbus") or "qdbus"
        subprocess.run([qdbus, "org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell.evaluateScript", script],
                       check=False)
        return "KDE wallpaper package"
    from .system_io import set_linux_wallpaper
    dark_now = system_prefers_dark()
    if dark_now is None:
        dark_now = _clock_prefers_dark()
    set_linux_wallpaper(dark if dark_now else light)
    if not watch:
        return "set once"
    script = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "ultimatum_studio.py"))
    cmd = [sys.executable or "python3", script, "--pair-watch", light, dark]
    proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            start_new_session=True)
    os.makedirs(_STATE_DIR, exist_ok=True)
    with open(_STATE, "w", encoding="utf-8") as fh:
        json.dump({"pid": proc.pid, "light": light, "dark": dark}, fh)
    os.makedirs(os.path.dirname(_AUTOSTART), exist_ok=True)
    with open(_AUTOSTART, "w", encoding="utf-8") as fh:
        fh.write("[Desktop Entry]\nType=Application\nName=VectorWallGen light/dark wallpaper\n"
                 f"Exec=/usr/bin/env python3 \"{script}\" --pair-watch \"{light}\" \"{dark}\"\n"
                 "X-GNOME-Autostart-enabled=true\nNoDisplay=true\n")
    return "watcher (follows the colour scheme)"


def watch(light, dark, interval=15.0, once=False):
    """Swap between ``light`` and ``dark`` whenever the colour scheme changes (blocking)."""
    from .system_io import set_linux_wallpaper
    os.makedirs(_STATE_DIR, exist_ok=True)
    with open(_STATE, "w", encoding="utf-8") as fh:
        json.dump({"pid": os.getpid(), "light": light, "dark": dark}, fh)
    last = None
    while True:
        dark_now = system_prefers_dark()
        if dark_now is None:
            dark_now = _clock_prefers_dark()
        if dark_now != last:
            path = dark if dark_now else light
            if os.path.exists(path):
                try:
                    set_linux_wallpaper(path)
                except Exception:
                    pass
            last = dark_now
        if once:
            return last
        time.sleep(interval)
