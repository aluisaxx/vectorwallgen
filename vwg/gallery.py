"""Favourites gallery: starred recipes with a thumbnail and a preview.

Each favourite is three files in ``~/.config/vectorwallgen/gallery``:

* ``<id>.json``: the full recipe (engine, palette, seed, size, look) plus a title and a date;
* ``<id>.png``: a 384 px thumbnail for the gallery grid;
* ``<id>-preview.png``: a larger preview (1280 px), so a click shows the picture at once.
"""

import json
import os
import time

from .i18n import CONFIG_DIR

GALLERY_DIR = os.path.join(CONFIG_DIR, "gallery")
THUMB_W = 384
PREVIEW_W = 1280


def _paths(fid):
    base = os.path.join(GALLERY_DIR, fid)
    return base + ".json", base + ".png", base + "-preview.png"


def add(recipe, image, title=""):
    """Store ``recipe`` (a preset dict) with ``image`` (a PIL image). Returns the new id."""
    from PIL import Image
    os.makedirs(GALLERY_DIR, exist_ok=True)
    fid = time.strftime("%Y%m%d-%H%M%S") + f"-{int(time.time() * 1000) % 1000:03d}"
    jpath, tpath, ppath = _paths(fid)
    img = image.convert("RGB")
    prev = img.copy()
    prev.thumbnail((PREVIEW_W, PREVIEW_W), Image.LANCZOS)
    prev.save(ppath, "PNG")
    thumb = img.copy()
    thumb.thumbnail((THUMB_W, THUMB_W), Image.LANCZOS)
    thumb.save(tpath, "PNG")
    entry = {"id": fid, "title": title, "added": time.strftime("%Y-%m-%d %H:%M"), "recipe": recipe}
    with open(jpath, "w", encoding="utf-8") as fh:
        json.dump(entry, fh, indent=1)
    return fid


def entries():
    """All favourites, newest first: dicts with id, title, added, recipe, thumb, preview."""
    out = []
    try:
        names = os.listdir(GALLERY_DIR)
    except OSError:
        return out
    for name in names:
        if not name.endswith(".json"):
            continue
        jpath, tpath, ppath = _paths(name[:-5])
        try:
            with open(jpath, "r", encoding="utf-8") as fh:
                e = json.load(fh)
        except (OSError, ValueError):
            continue
        e["thumb"] = tpath if os.path.exists(tpath) else None
        e["preview"] = ppath if os.path.exists(ppath) else None
        out.append(e)
    out.sort(key=lambda e: e.get("id", ""), reverse=True)
    return out


def remove(fid):
    for p in _paths(fid):
        try:
            os.remove(p)
        except OSError:
            pass


def contains(recipe):
    """Id of a favourite with the same engine, palette, seed and look as ``recipe``, else None."""
    keys = ("engine", "palette", "seed", "symmetry", "mood", "sim_drive", "stroke_scale", "custom_colors")
    want = {k: recipe.get(k) for k in keys}
    for e in entries():
        r = e.get("recipe", {})
        if {k: r.get(k) for k in keys} == want:
            return e["id"]
    return None
