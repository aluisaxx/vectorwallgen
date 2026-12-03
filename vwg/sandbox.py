"""Running inside a Flatpak sandbox.

Setting a wallpaper means talking to the desktop: ``gsettings``, ``qdbus``, ``swww``, ``hyprctl``,
``mpvpaper``, ``feh``, ``xrandr``... None of those exist inside the sandbox, and the ones that do
(``gsettings``) would only change the sandbox's private settings. When the app runs as a Flatpak,
``setup_host_tools()`` asks the host once which of those tools it has, and puts a small shim for
each into a folder at the front of ``PATH``. A shim runs the real tool on the host through
``flatpak-spawn --host`` (allowed by ``--talk-name=org.freedesktop.Flatpak`` in the manifest), so
the rest of the code keeps calling ``subprocess.run(["swww", ...])`` unchanged.

Without host access (the permission removed with Flatseal, say), ``portal_set_wallpaper()`` falls
back to the XDG wallpaper portal, which GNOME and KDE implement.

Files that the host has to read (autostart entries, systemd units) must start the app through
``flatpak run``: ``launch_command()`` returns the right prefix for both cases.
"""

import os
import shlex
import shutil
import subprocess
import sys

IN_FLATPAK = os.path.exists("/.flatpak-info")
APP_ID = os.environ.get("FLATPAK_ID", "io.github.aluisaxx.VectorWallGen")

# Desktop tools that must run on the host. rsvg-convert, ffmpeg and python stay inside.
HOST_TOOLS = ("gsettings", "qdbus", "qdbus6", "kscreen-doctor", "hyprctl", "swaymsg", "swww", "swaybg",
              "feh", "xrandr", "mpvpaper", "xwinwrap", "mpv", "wl-copy", "xclip", "systemctl", "pkill",
              "parec", "pw-record")
# Session variables the host tools need; flatpak-spawn does not pass the environment on its own.
_PASS_ENV = ("WAYLAND_DISPLAY", "DISPLAY", "XDG_CURRENT_DESKTOP", "XDG_SESSION_TYPE", "XDG_RUNTIME_DIR",
             "HYPRLAND_INSTANCE_SIGNATURE", "SWAYSOCK", "DBUS_SESSION_BUS_ADDRESS", "XAUTHORITY")

_HOST_OK = None


def _shim_dir():
    base = os.environ.get("XDG_RUNTIME_DIR") or os.path.join(os.path.expanduser("~"), ".cache")
    return os.path.join(base, "app", APP_ID, "host-bin") if IN_FLATPAK else os.path.join(base, "vwg-host-bin")


def host_available():
    """True when flatpak-spawn can run commands on the host."""
    global _HOST_OK
    if _HOST_OK is None:
        _HOST_OK = False
        if IN_FLATPAK and shutil.which("flatpak-spawn"):
            try:
                _HOST_OK = subprocess.run(["flatpak-spawn", "--host", "true"], stdout=subprocess.DEVNULL,
                                          stderr=subprocess.DEVNULL, timeout=5).returncode == 0
            except Exception:
                _HOST_OK = False
    return _HOST_OK


def _write_shims(tools, folder):
    os.makedirs(folder, exist_ok=True)
    for name in os.listdir(folder):
        try:
            os.remove(os.path.join(folder, name))
        except OSError:
            pass
    for tool in tools:
        path = os.path.join(folder, tool)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("#!/bin/sh\n"
                     "# VectorWallGen: run this desktop tool on the host, outside the Flatpak sandbox\n"
                     'envs=""\n'
                     + "".join(f'[ -n "${{{v}}}" ] && envs="$envs --env={v}=${{{v}}}"\n' for v in _PASS_ENV)
                     + f'exec flatpak-spawn --host $envs {shlex.quote(tool)} "$@"\n')
        os.chmod(path, 0o755)


def setup_host_tools():
    """Inside a Flatpak, put host shims for the desktop tools first on PATH. Returns the tools shimmed."""
    if not IN_FLATPAK or not host_available():
        return []
    probe = "for t in " + " ".join(HOST_TOOLS) + "; do command -v \"$t\" >/dev/null 2>&1 && echo \"$t\"; done"
    try:
        out = subprocess.run(["flatpak-spawn", "--host", "sh", "-c", probe], stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, text=True, timeout=10).stdout
    except Exception:
        return []
    tools = [t for t in out.split() if t in HOST_TOOLS]
    folder = _shim_dir()
    _write_shims(tools, folder)
    path = os.environ.get("PATH", "")
    if folder not in path.split(os.pathsep):
        os.environ["PATH"] = folder + os.pathsep + path
    return tools


def launch_command():
    """Shell command (a string) that starts VectorWallGen from the host: for autostart/systemd files."""
    if IN_FLATPAK:
        return f"flatpak run {APP_ID}"
    script = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "ultimatum_studio.py"))
    return f"/usr/bin/env python3 \"{script}\""


def host_config_dir():
    """The user's real ~/.config (inside a Flatpak, XDG_CONFIG_HOME points into ~/.var/app)."""
    if IN_FLATPAK:
        return os.path.join(os.path.expanduser("~"), ".config")
    return os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config"))


def portal_set_wallpaper(png_path, target="background"):
    """Ask the XDG desktop portal to set the wallpaper (GNOME, KDE, ...). Returns True on success.

    The portal shows its own confirmation dialog on some desktops.
    """
    if not shutil.which("gdbus"):
        return False
    uri = "file://" + os.path.abspath(png_path)
    cmd = ["gdbus", "call", "--session", "--dest", "org.freedesktop.portal.Desktop",
           "--object-path", "/org/freedesktop/portal/desktop",
           "--method", "org.freedesktop.portal.Wallpaper.SetWallpaperURI",
           "", uri, "{'show-preview': <false>, 'set-on': <'%s'>}" % target]
    try:
        return subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20).returncode == 0
    except Exception:
        return False


def describe():
    """One line for --check."""
    if not IN_FLATPAK:
        return "no (native install)"
    if host_available():
        tools = [t for t in HOST_TOOLS if shutil.which(t) and os.path.dirname(shutil.which(t)) == _shim_dir()]
        return f"Flatpak {APP_ID}, host tools: {', '.join(tools) or 'none found'}"
    return f"Flatpak {APP_ID}, no host access: wallpaper portal only"


if __name__ == "__main__":  # pragma: no cover - manual check
    print(describe())
    sys.exit(0)
