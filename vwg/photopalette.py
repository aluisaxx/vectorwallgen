"""A palette taken from a photo.

``colors_from_image()`` clusters the photo's pixels (k-means in a perceptual Lab space) and picks
the four colours the custom palette needs:

* background: the most common colour among the dark clusters (or the light ones for a bright
  photo), toned down so artwork stays readable on it;
* accent: the most vivid colour that is clearly different from the background;
* secondary: the next vivid colour, far from the accent in hue;
* ink: a near-white or near-black tinted with the background hue, at a readable contrast.

``palette_from_image()`` returns a full palette dict through ``build_custom_palette``.
"""

import colorsys
import os

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:  # pragma: no cover
    HAS_NUMPY = False

from .palettes import build_custom_palette

IMAGE_TYPES = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff")


def _hex(rgb):
    r, g, b = (max(0, min(255, int(round(v * 255)))) for v in rgb)
    return f"#{r:02X}{g:02X}{b:02X}"


def _lum(rgb):
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _to_lab(rgb):
    """sRGB (N x 3, 0..1) -> CIE Lab (D65)."""
    c = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ m.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])], axis=1)


def _kmeans(x, k, seed=7, iters=18):
    rng = np.random.default_rng(seed)
    # k-means++ seeding
    centers = [x[rng.integers(len(x))]]
    for _ in range(1, k):
        d = np.min([((x - c) ** 2).sum(1) for c in centers], axis=0)
        centers.append(x[rng.choice(len(x), p=d / d.sum())])
    centers = np.array(centers)
    for _ in range(iters):
        lab = np.argmin(((x[:, None, :] - centers[None]) ** 2).sum(2), axis=1)
        new = np.array([x[lab == i].mean(0) if np.any(lab == i) else centers[i] for i in range(k)])
        if np.allclose(new, centers, atol=0.05):
            break
        centers = new
    counts = np.bincount(lab, minlength=k)
    return centers, counts, lab


def _adjust(rgb, l=None, s=None, l_range=None, s_max=None):
    h, ll, ss = colorsys.rgb_to_hls(*rgb)
    if l is not None:
        ll = l
    if l_range:
        ll = min(max(ll, l_range[0]), l_range[1])
    if s is not None:
        ss = s
    if s_max is not None:
        ss = min(ss, s_max)
    return colorsys.hls_to_rgb(h, ll, ss)


def colors_from_image(path, k=8, max_side=160):
    """Return {"bg", "accent", "secondary", "ink"} hex colours picked from the image at ``path``."""
    from PIL import Image
    if not HAS_NUMPY:
        raise RuntimeError("numpy is needed to read a palette from a photo")
    with Image.open(path) as im:
        im = im.convert("RGB")
        im.thumbnail((max_side, max_side))
        px = np.asarray(im, dtype=np.float64).reshape(-1, 3) / 255.0
    if len(px) < k:
        raise ValueError("image is too small")
    lab = _to_lab(px)
    centers_lab, counts, labels = _kmeans(lab, k)
    rgb = np.array([px[labels == i].mean(0) if counts[i] else np.zeros(3) for i in range(k)])
    share = counts / counts.sum()
    light_l = centers_lab[:, 0]
    chroma = np.hypot(centers_lab[:, 1], centers_lab[:, 2])
    mean_l = float((light_l * share).sum())
    dark = mean_l < 58

    # background: the most common cluster on the photo's dark (or light) side
    side = light_l < 45 if dark else light_l > 70
    if not side.any():
        side = light_l <= np.median(light_l) if dark else light_l >= np.median(light_l)
    bg_i = int(np.argmax(np.where(side, share * (1.0 + 0.004 * (60 - chroma)), -1)))
    bg = _adjust(tuple(rgb[bg_i]), l_range=(0.05, 0.13) if dark else (0.90, 0.96), s_max=0.45)

    # accent / secondary: vivid clusters, scored by chroma and (a little) by how common they are
    hues = np.degrees(np.arctan2(centers_lab[:, 2], centers_lab[:, 1])) % 360
    score = chroma * (0.35 + np.sqrt(share))
    score[bg_i] = -1
    order = [int(i) for i in np.argsort(-score) if score[i] >= 0]
    acc_i = order[0]
    sec_i = next((i for i in order[1:] if min(abs(hues[i] - hues[acc_i]), 360 - abs(hues[i] - hues[acc_i])) > 35),
                 order[1] if len(order) > 1 else acc_i)
    accent = _adjust(tuple(rgb[acc_i]), l_range=(0.48, 0.66) if dark else (0.34, 0.50))
    h, l_, s_ = colorsys.rgb_to_hls(*accent)
    accent = colorsys.hls_to_rgb(h, l_, max(s_, 0.55))
    secondary = _adjust(tuple(rgb[sec_i]), l_range=(0.42, 0.62) if dark else (0.30, 0.48))
    h2, l2, s2 = colorsys.rgb_to_hls(*secondary)
    if sec_i == acc_i:   # a one-colour photo: rotate the hue for a companion colour
        h2 = (h2 + 0.12) % 1.0
    secondary = colorsys.hls_to_rgb(h2, l2, max(s2, 0.40))

    # ink: tinted near-white / near-black at a readable contrast
    hb = colorsys.rgb_to_hls(*bg)[0]
    ink = colorsys.hls_to_rgb(hb, 0.94 if dark else 0.12, 0.18)
    for c in (accent, secondary):
        if _contrast(c, bg) < 2.2:   # keep accents visible on the background
            h3, l3, s3 = colorsys.rgb_to_hls(*c)
            c2 = colorsys.hls_to_rgb(h3, min(0.8, l3 + 0.15) if dark else max(0.2, l3 - 0.15), s3)
            if c is accent:
                accent = c2
            else:
                secondary = c2
    return {"bg": _hex(bg), "accent": _hex(accent), "secondary": _hex(secondary), "ink": _hex(ink)}


def palette_from_image(path, label=None):
    """A full palette dict built from the photo at ``path``."""
    cols = colors_from_image(path)
    name = label or os.path.splitext(os.path.basename(path))[0].upper()[:14] or "PHOTO"
    return build_custom_palette(cols["bg"], cols["accent"], cols["secondary"], cols["ink"], name)
