"""SVG -> PNG rasterisation.

``rsvg-convert`` is used when it is installed. Without it (for example inside the Flatpak, whose
GNOME runtime ships librsvg but not its command-line tool) the same library renders in-process
through PyGObject, so the picture is identical.

``rasterize()`` raises the same exceptions callers already handle for the subprocess:
``FileNotFoundError`` when no renderer exists, ``subprocess.CalledProcessError`` on a render
error and ``subprocess.TimeoutExpired`` when ``rsvg-convert`` runs out of time.
"""

import os
import shutil
import subprocess

_GI = None


def _gi_modules():
    """Return (Rsvg, Gio, cairo) or None, importing PyGObject once."""
    global _GI
    if _GI is None:
        try:
            import gi
            gi.require_version("Rsvg", "2.0")
            from gi.repository import Rsvg, Gio
            import cairo
            _GI = (Rsvg, Gio, cairo)
        except Exception:
            _GI = False
    return _GI or None


def backend():
    """'rsvg-convert', 'librsvg (PyGObject)' or None."""
    if shutil.which("rsvg-convert"):
        return "rsvg-convert"
    if _gi_modules():
        return "librsvg (PyGObject)"
    return None


def available():
    return backend() is not None


def _svg_size(svg_path):
    import re
    with open(svg_path, "r", encoding="utf-8", errors="replace") as fh:
        head = fh.read(4096)
    m = re.search(r"<svg\b[^>]*>", head)
    tag = m.group(0) if m else ""
    w = re.search(r'\bwidth="([0-9.]+)', tag)
    h = re.search(r'\bheight="([0-9.]+)', tag)
    if w and h:
        return float(w.group(1)), float(h.group(1))
    vb = re.search(r'viewBox="[-0-9.]+[ ,]+[-0-9.]+[ ,]+([0-9.]+)[ ,]+([0-9.]+)"', tag)
    if vb:
        return float(vb.group(1)), float(vb.group(2))
    return 1920.0, 1080.0


def _render_gi(svg_path, png_path, width, height):
    Rsvg, Gio, cairo = _gi_modules()
    sw, sh = _svg_size(svg_path)
    if width and not height:
        height = sw and round(width * sh / sw)
    elif height and not width:
        width = sh and round(height * sw / sh)
    width, height = int(width or sw), int(height or sh)
    handle = Rsvg.Handle.new_from_gfile_sync(Gio.File.new_for_path(os.path.abspath(svg_path)),
                                             Rsvg.HandleFlags.FLAG_UNLIMITED, None)
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
    ctx = cairo.Context(surface)
    rect = Rsvg.Rectangle()
    rect.x, rect.y, rect.width, rect.height = 0, 0, width, height
    handle.render_document(ctx, rect)
    surface.flush()
    surface.write_to_png(png_path)


def rasterize(svg_path, png_path, width=None, height=None, timeout=240):
    """Render ``svg_path`` to ``png_path`` at ``width`` x ``height`` (either may be None)."""
    if shutil.which("rsvg-convert"):
        cmd = ["rsvg-convert", "--unlimited"]
        if width:
            cmd += ["-w", str(int(width))]
        if height:
            cmd += ["-h", str(int(height))]
        subprocess.run(cmd + [svg_path, "-o", png_path], check=True, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, text=True, timeout=timeout)
        return
    if not _gi_modules():
        raise FileNotFoundError("rsvg-convert")
    try:
        _render_gi(svg_path, png_path, width, height)
    except Exception as exc:
        raise subprocess.CalledProcessError(1, ["librsvg"], output="", stderr=f"{type(exc).__name__}: {exc}")
