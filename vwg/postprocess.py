"""Post-processing for rendered SVGs: symmetry, colour grading, optical FX and overlays.

Everything here is plain SVG 1.1 filters / gradients that librsvg and browsers both
understand, so the same look lands in the PNG export and in the live HTML5 wallpaper.
"""

import math
import os
import re
import sys


MOODS = {
    "neutral": {"tint": None, "opacity": 0.0},
    "golden": {"tint": "#ffb347", "opacity": 0.16},
    "nocturne": {"tint": "#1b2cc1", "opacity": 0.22},
    "aurora": {"tint": "#00f5a0", "opacity": 0.15},
    "blueprint": {"tint": "#0066cc", "opacity": 0.24},
    "cyber-bloom": {"tint": "#ff2a85", "opacity": 0.20},
    "solar-flare": {"tint": "#ff7b00", "opacity": 0.22},
    "crt-amber": {"tint": "#ffaa00", "opacity": 0.24},
    # v15: two-tone cinematic split grades (top tint -> bottom tint)
    "teal-orange": {"tint": "#00a6a6", "tint2": "#ff8a3d", "opacity": 0.18},
    "rose-dusk": {"tint": "#7b2ff7", "tint2": "#ff6f91", "opacity": 0.17},
    "deep-sea": {"tint": "#002f6c", "tint2": "#00c2c7", "opacity": 0.20},
    "ember": {"tint": "#3a0ca3", "tint2": "#ff5400", "opacity": 0.18},
}

SYMMETRY_MODES = ("none", "mirror-x", "mirror-y", "quad", "kaleido-6", "kaleido-8",
                  "kaleido-12", "spiral-4", "radial-echo", "tile-2x2")

# Default value of every optional effect. GUI / CLI / presets pass any subset of these.
FX_DEFAULTS = {
    "film_grain": False, "neon_glow": False, "clean_no_hud": False, "stroke_scale": 1.0,
    "symmetry": "none", "mood": "neutral", "chromatic": False, "scanlines": False,
    "vignette": False, "bloom": 0.0, "exposure": 0.0, "contrast": 0.0, "saturation": 0.0,
    "hue_shift": 0.0, "temperature": 0.0, "duotone": False, "paper": False,
}

_BARE_AMP = re.compile(r"&(?!(?:[A-Za-z][A-Za-z0-9]*|#\d+|#x[0-9a-fA-F]+);)")


def _sanitize_xml_entities(svg_text: str) -> str:
    return _BARE_AMP.sub("&amp;", svg_text)


def _find_group(svg: str, gid: str):
    """Return (start, inner_start, inner_end, end) of <g id="gid" ...>...</g>, honouring nesting."""
    m = re.search(r'<g\b[^>]*\bid="' + re.escape(gid) + r'"[^>]*>', svg)
    if not m:
        return None
    if m.group(0).endswith("/>"):
        return m.start(), m.end(), m.end(), m.end()
    depth = 1
    for t in re.finditer(r"<g\b[^>]*>|</g\s*>", svg[m.end():]):
        tok = t.group(0)
        if tok.startswith("</"):
            depth -= 1
            if depth == 0:
                return m.start(), m.end(), m.end() + t.start(), m.end() + t.end()
        elif not tok.endswith("/>"):
            depth += 1
    return None


def _strip_group(svg: str, gid: str) -> str:
    for _ in range(8):
        span = _find_group(svg, gid)
        if not span:
            break
        svg = svg[:span[0]] + svg[span[3]:]
    return svg


def _replace_last(text: str, old: str, new: str) -> str:
    idx = text.rfind(old)
    if idx == -1:
        return text + new
    return text[:idx] + new + text[idx + len(old):]


def _hex_rgb(hex_col: str):
    h = (hex_col or "#888888").lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    try:
        return int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0
    except ValueError:
        return 0.5, 0.5, 0.5


def _mat_mul(a, b):
    """Multiply two 5x5 colour matrices (row-major lists)."""
    return [[sum(a[i][k] * b[k][j] for k in range(5)) for j in range(5)] for i in range(5)]


def _grade_matrix(exposure=0.0, contrast=0.0, saturation=0.0, hue_shift=0.0, temperature=0.0):
    """One 4x5 feColorMatrix from photographic controls (all roughly -1..1, hue in degrees)."""
    ident = [[1.0 if i == j else 0.0 for j in range(5)] for i in range(5)]
    m = ident
    if abs(temperature) > 1e-3:
        t = max(-1.0, min(1.0, temperature)) * 0.12
        warm = [row[:] for row in ident]
        warm[0][0], warm[1][1], warm[2][2] = 1 + t, 1 + t * 0.25, 1 - t
        m = _mat_mul(warm, m)
    if abs(hue_shift) > 1e-3:
        a = math.radians(hue_shift)
        c, s = math.cos(a), math.sin(a)
        hue = [row[:] for row in ident]
        hue[0][:3] = [0.213 + c * 0.787 - s * 0.213, 0.715 - c * 0.715 - s * 0.715, 0.072 - c * 0.072 + s * 0.928]
        hue[1][:3] = [0.213 - c * 0.213 + s * 0.143, 0.715 + c * 0.285 + s * 0.140, 0.072 - c * 0.072 - s * 0.283]
        hue[2][:3] = [0.213 - c * 0.213 - s * 0.787, 0.715 - c * 0.715 + s * 0.715, 0.072 + c * 0.928 + s * 0.072]
        m = _mat_mul(hue, m)
    if abs(saturation) > 1e-3:
        sv = max(0.0, 1.0 + saturation)
        lr, lg, lb = 0.2126, 0.7152, 0.0722
        sat = [row[:] for row in ident]
        sat[0][:3] = [lr + (1 - lr) * sv, lg - lg * sv, lb - lb * sv]
        sat[1][:3] = [lr - lr * sv, lg + (1 - lg) * sv, lb - lb * sv]
        sat[2][:3] = [lr - lr * sv, lg - lg * sv, lb + (1 - lb) * sv]
        m = _mat_mul(sat, m)
    if abs(exposure) > 1e-3 or abs(contrast) > 1e-3:
        gain = 2.0 ** max(-2.0, min(2.0, exposure))
        k = max(0.2, 1.0 + contrast)
        lin = [row[:] for row in ident]
        for i in range(3):
            lin[i][i] = gain * k
            lin[i][4] = 0.5 * (1.0 - k)
        m = _mat_mul(lin, m)
    return " ".join(f"{m[i][j]:.4f}" for i in range(4) for j in range(5))


def _symmetry_markup(symmetry: str, W: int, H: int):
    """Return (extra_defs, markup) that re-composes #vwg-sym-src with true mirror / kaleidoscope cuts."""
    cx, cy = W * 0.5, H * 0.5
    use = '<use href="#vwg-sym-src" xlink:href="#vwg-sym-src"/>'
    defs = []
    if symmetry == "mirror-x":
        defs.append(f'<clipPath id="vwg-sym-half"><rect x="0" y="0" width="{cx:.1f}" height="{H}"/></clipPath>')
        out = (f'<g clip-path="url(#vwg-sym-half)">{use}</g>'
               f'<g transform="translate({W},0) scale(-1,1)"><g clip-path="url(#vwg-sym-half)">{use}</g></g>')
    elif symmetry == "mirror-y":
        defs.append(f'<clipPath id="vwg-sym-half"><rect x="0" y="0" width="{W}" height="{cy:.1f}"/></clipPath>')
        out = (f'<g clip-path="url(#vwg-sym-half)">{use}</g>'
               f'<g transform="translate(0,{H}) scale(1,-1)"><g clip-path="url(#vwg-sym-half)">{use}</g></g>')
    elif symmetry == "quad":
        defs.append(f'<clipPath id="vwg-sym-q"><rect x="0" y="0" width="{cx:.1f}" height="{cy:.1f}"/></clipPath>')
        piece = f'<g clip-path="url(#vwg-sym-q)">{use}</g>'
        out = (piece
               + f'<g transform="translate({W},0) scale(-1,1)">{piece}</g>'
               + f'<g transform="translate(0,{H}) scale(1,-1)">{piece}</g>'
               + f'<g transform="translate({W},{H}) scale(-1,-1)">{piece}</g>')
    elif symmetry in ("kaleido-6", "kaleido-8", "kaleido-12"):
        n = int(symmetry.split("-")[1])
        step = 360.0 / n
        half = step / 2.0
        # Take the source wedge around the long axis of the canvas, where the artwork reaches
        # farthest from the centre. Each copy must reach the far corners (radius hypot(cx, cy));
        # if the wedge's art runs out before that, scale the source up just enough.
        c = 0.0 if W >= H else 90.0
        hr = math.radians(half)
        if c == 0.0:
            reach = min(cx / math.cos(hr), cy / math.sin(hr))
        else:
            reach = min(cy / math.cos(hr), cx / math.sin(hr))
        k = max(1.0, math.hypot(cx, cy) / max(1.0, reach) * 1.01)
        src = use if k <= 1.0001 else (f'<g transform="translate({cx:.1f},{cy:.1f}) scale({k:.4f}) '
                                       f'translate({-cx:.1f},{-cy:.1f})">{use}</g>')
        rad = math.hypot(W, H)
        eps = 0.35  # degrees of overlap: hides anti-aliasing seams between wedges
        a1, a2 = math.radians(c - half - eps), math.radians(c + half + eps)
        p1 = (cx + math.cos(a1) * rad, cy + math.sin(a1) * rad)
        p2 = (cx + math.cos(a2) * rad, cy + math.sin(a2) * rad)
        defs.append(f'<clipPath id="vwg-sym-wedge"><polygon points="{cx:.1f},{cy:.1f} '
                    f'{p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"/></clipPath>')
        wedge = f'<g clip-path="url(#vwg-sym-wedge)">{src}</g>'
        edge = c + half   # the edge shared by wedge 0 and wedge 1
        pieces = []
        for j in range(n):
            if j % 2 == 0:
                tr = f"rotate({j * step:.3f} {cx:.1f} {cy:.1f})"
            else:  # mirror the wedge across its shared edge, then rotate into place
                tr = (f"rotate({(j - 1) * step + edge:.3f} {cx:.1f} {cy:.1f}) "
                      f"translate(0,{2 * cy:.1f}) scale(1,-1) rotate({-edge:.3f} {cx:.1f} {cy:.1f})")
            pieces.append(f'<g transform="{tr}">{wedge}</g>')
        out = "".join(pieces)
    elif symmetry == "spiral-4":
        out = "".join(
            f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({k * 90}) scale({1.0 - k * 0.16:.3f}) '
            f'translate({-cx:.1f},{-cy:.1f})" opacity="{1.0 - k * 0.14:.2f}">{use}</g>' for k in range(4))
    elif symmetry == "radial-echo":
        out = (use
               + f'<g transform="translate({cx:.1f},{cy:.1f}) scale(0.62) translate({-cx:.1f},{-cy:.1f})" opacity="0.72">{use}</g>'
               + f'<g transform="translate({cx:.1f},{cy:.1f}) scale(0.36) translate({-cx:.1f},{-cy:.1f})" opacity="0.58">{use}</g>')
    elif symmetry == "tile-2x2":
        out = (f'<g transform="scale(0.5)">{use}</g>'
               f'<g transform="translate({cx:.1f},0) scale(0.5)">{use}</g>'
               f'<g transform="translate(0,{cy:.1f}) scale(0.5)">{use}</g>'
               f'<g transform="translate({cx:.1f},{cy:.1f}) scale(0.5)">{use}</g>')
    else:
        return [], use
    return defs, out


def _apply_symmetry(svg: str, symmetry: str, W: int, H: int) -> str:
    """Mirror only the artwork (#sim-stage); frame, HUD and text stay readable."""
    defs, markup = _symmetry_markup(symmetry, W, H)
    span = _find_group(svg, "sim-stage")
    if span:
        start, inner_s, inner_e, end = span
        block = (f'<defs>{"".join(defs)}<g id="vwg-sym-src">{svg[inner_s:inner_e]}</g></defs>'
                 f'{svg[start:inner_s]}{markup}</g>')
        return svg[:start] + block + svg[end:]
    m_open = re.search(r"<svg[^>]*>", svg)
    m_close = svg.rfind("</svg>")
    if not m_open or m_close == -1:
        return svg
    body = svg[m_open.end():m_close]
    return (f'{svg[:m_open.end()]}<defs>{"".join(defs)}<g id="vwg-sym-src">{body}</g></defs>'
            f'{markup}</svg>')


def _ensure_xlink(svg: str) -> str:
    m = re.search(r"<svg\b[^>]*>", svg)
    if m and "xmlns:xlink" not in m.group(0):
        tag = m.group(0)
        svg = svg[:m.start()] + tag[:-1] + ' xmlns:xlink="http://www.w3.org/1999/xlink">' + svg[m.end():]
    return svg


_LEAF_RE = re.compile(r'<(line|circle|path|rect|polygon|polyline|ellipse)\b([^>]*?)/>')
_OPACITY_RE = re.compile(r'\sopacity="([0-9.]+)"')


def _flatten_leaf_opacity(svg: str) -> str:
    """Turn ``opacity`` on single shapes into ``fill-opacity`` / ``stroke-opacity``.

    rsvg-convert renders every element with ``opacity`` into its own offscreen surface, which made
    engines with thousands of translucent shapes up to 17x slower to rasterise. For a shape that is
    only stroked or only filled the result is the same. Pulsing shapes (whose opacity the live views
    animate) and shapes with an id, style or filter are left alone.
    """
    def fix(m):
        tag, attrs = m.group(1), m.group(2)
        om = _OPACITY_RE.search(attrs)
        if not om or "pulse" in attrs or any(k in attrs for k in (" id=", " style=", " filter=")):
            return m.group(0)
        fm = re.search(r'\sfill="([^"]*)"', attrs)
        sm = re.search(r'\sstroke="([^"]*)"', attrs)
        stroke_only = tag == "line" or (fm is not None and fm.group(1) == "none")
        fill_only = fm is not None and fm.group(1) != "none" and (sm is None or sm.group(1) == "none")
        if not (stroke_only or fill_only):
            return m.group(0)
        try:
            o = float(om.group(1))
        except ValueError:
            return m.group(0)
        a = attrs[:om.start()] + attrs[om.end():]
        for key in ("fill-opacity", "stroke-opacity"):
            km = re.search(r'\s%s="([0-9.]+)"' % key, a)
            if km:
                a = a[:km.start()] + ' %s="%.3g"' % (key, float(km.group(1)) * o) + a[km.end():]
            else:
                a += ' %s="%.3g"' % (key, o)
        return f"<{tag}{a}/>"
    return _LEAF_RE.sub(fix, svg)


def postprocess_svg_file(svg_path: str, palette: dict = None, **fx):
    """Apply symmetry, stage optics, colour grade and overlays to an SVG in place.

    Accepts every key of FX_DEFAULTS as a keyword argument; unknown keys are ignored
    so older presets and callers keep working.
    """
    opts = dict(FX_DEFAULTS)
    opts.update({k: v for k, v in fx.items() if k in FX_DEFAULTS and v is not None})

    if not os.path.exists(svg_path):
        print(f"[POSTFX][WARN] SVG not found, skipping post-processing: {svg_path}", file=sys.stderr)
        return

    with open(svg_path, "r", encoding="utf-8") as fh:
        svg = fh.read()

    m_w = re.search(r'<svg[^>]*\bwidth="(\d+)"', svg)
    m_h = re.search(r'<svg[^>]*\bheight="(\d+)"', svg)
    W = int(m_w.group(1)) if m_w else 2560
    H = int(m_h.group(1)) if m_h else 1440
    px = max(0.35, min(W, H) / 1440.0)  # resolution-relative unit: FX look the same at 1080p and 8K

    if opts["clean_no_hud"]:
        for gid in ("hud-chrome", "hud-layer", "frame-layer", "telemetry-layer"):
            svg = _strip_group(svg, gid)

    stroke_scale = float(opts["stroke_scale"] or 1.0)
    if abs(stroke_scale - 1.0) > 1e-3:
        svg = re.sub(r'stroke-width="([0-9.]+)"',
                     lambda m: f'stroke-width="{float(m.group(1)) * stroke_scale:.2f}"', svg)

    symmetry = opts["symmetry"] or "none"
    if symmetry != "none" and symmetry in SYMMETRY_MODES:
        svg = _apply_symmetry(_ensure_xlink(svg), symmetry, W, H)

    defs_extra = []
    overlays_extra = []
    full = f'x="0" y="0" width="{W}" height="{H}" filterUnits="userSpaceOnUse"'

    # ---------- Stage optics: neon glow -> bloom -> chromatic aberration (one chained filter)
    stage_prims = []
    cur = "SourceGraphic"
    if opts["neon_glow"]:
        stage_prims.append(f'<feGaussianBlur in="{cur}" stdDeviation="{3.2 * px:.2f}" result="ng"/>'
                           f'<feMerge result="ngm"><feMergeNode in="ng"/><feMergeNode in="{cur}"/></feMerge>')
        cur = "ngm"
    bloom = max(0.0, min(1.5, float(opts["bloom"] or 0.0)))
    if bloom > 0.01:
        stage_prims.append(
            f'<feGaussianBlur in="{cur}" stdDeviation="{6 * px:.2f}" result="bl1"/>'
            f'<feGaussianBlur in="{cur}" stdDeviation="{22 * px:.2f}" result="bl2"/>'
            f'<feMerge result="blm"><feMergeNode in="bl2"/><feMergeNode in="bl1"/></feMerge>'
            f'<feComponentTransfer in="blm" result="blk"><feFuncA type="linear" slope="{0.6 * bloom:.3f}"/></feComponentTransfer>'
            f'<feBlend in="{cur}" in2="blk" mode="screen" result="blo"/>')
        cur = "blo"
    if opts["chromatic"]:
        d = 2.6 * px
        stage_prims.append(
            f'<feColorMatrix in="{cur}" type="matrix" values="1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 0" result="car"/>'
            f'<feOffset in="car" dx="{d:.2f}" dy="{d * 0.35:.2f}" result="caro"/>'
            f'<feColorMatrix in="{cur}" type="matrix" values="0 0 0 0 0 0 1 0 0 0 0 0 0 0 0 0 0 0 1 0" result="cag"/>'
            f'<feColorMatrix in="{cur}" type="matrix" values="0 0 0 0 0 0 0 0 0 0 0 0 1 0 0 0 0 0 1 0" result="cab"/>'
            f'<feOffset in="cab" dx="{-d:.2f}" dy="{-d * 0.35:.2f}" result="cabo"/>'
            f'<feBlend in="caro" in2="cag" mode="screen" result="carg"/>'
            f'<feBlend in="carg" in2="cabo" mode="screen" result="ca"/>')
        cur = "ca"
    if stage_prims:
        defs_extra.append(f'<filter id="vwg-stage-fx" {full} color-interpolation-filters="sRGB">'
                          + "".join(stage_prims) + "</filter>")

    # ---------- Whole-frame colour grade
    grade_prims = []
    gvals = {k: float(opts[k] or 0.0) for k in ("exposure", "contrast", "saturation", "hue_shift", "temperature")}
    if any(abs(v) > 1e-3 for v in gvals.values()):
        grade_prims.append(f'<feColorMatrix in="SourceGraphic" type="matrix" values="{_grade_matrix(**gvals)}" result="gr"/>')
    if opts["duotone"]:
        pal = palette or {}
        lo = _hex_rgb(pal.get("bg_edge", "#0B0D13"))
        mid = _hex_rgb(pal.get("accent", "#D99B26"))
        hi = _hex_rgb(pal.get("text", "#F2F2F2"))
        src = "gr" if grade_prims else "SourceGraphic"
        grade_prims.append(
            f'<feColorMatrix in="{src}" type="matrix" values="0.2126 0.7152 0.0722 0 0 0.2126 0.7152 0.0722 0 0 '
            f'0.2126 0.7152 0.0722 0 0 0 0 0 1 0" result="lum"/>'
            f'<feComponentTransfer in="lum" result="duo">'
            + "".join(f'<feFunc{ch} type="table" tableValues="{lo[i]:.3f} {mid[i]:.3f} {hi[i]:.3f}"/>'
                      for i, ch in enumerate("RGB"))
            + '</feComponentTransfer>'
            f'<feComposite in="duo" in2="{src}" operator="arithmetic" k1="0" k2="0.82" k3="0.18" k4="0"/>')
    if grade_prims:
        defs_extra.append(f'<filter id="vwg-grade" {full} color-interpolation-filters="sRGB">'
                          + "".join(grade_prims) + "</filter>")

    # ---------- Overlays (drawn on top, outside the grade)
    if opts["paper"]:
        defs_extra.append(
            f'<filter id="vwg-paper" {full}>'
            f'<feTurbulence type="fractalNoise" baseFrequency="{0.045 / px:.4f}" numOctaves="4" seed="7" result="pn"/>'
            '<feDiffuseLighting in="pn" surfaceScale="1.6" lighting-color="#ffffff" result="pl">'
            '<feDistantLight azimuth="235" elevation="58"/></feDiffuseLighting>'
            '<feColorMatrix in="pl" type="matrix" values="0 0 0 0 0.42 0 0 0 0 0.38 0 0 0 0 0.32 '
            '-1.2 0 0 0 1.0"/>'
            '</filter>')
        overlays_extra.append(f'<rect width="{W}" height="{H}" filter="url(#vwg-paper)" opacity="0.6"/>')

    if opts["film_grain"]:
        defs_extra.append(
            f'<filter id="vwg-film-grain" {full}>'
            f'<feTurbulence type="fractalNoise" baseFrequency="{0.80 / max(1.0, px * 0.75):.3f}" numOctaves="2" stitchTiles="stitch"/>'
            '<feColorMatrix type="saturate" values="0"/>'
            '<feComponentTransfer><feFuncA type="linear" slope="0.09"/></feComponentTransfer>'
            '</filter>')
        overlays_extra.append(f'<rect width="{W}" height="{H}" filter="url(#vwg-film-grain)" opacity="0.65"/>')

    mood_cfg = MOODS.get(opts["mood"], MOODS["neutral"])
    if mood_cfg["tint"] and mood_cfg["opacity"] > 0:
        op = mood_cfg["opacity"]
        if mood_cfg.get("tint2"):
            defs_extra.append(
                '<linearGradient id="vwg-mood-grad" x1="0" y1="0" x2="0.35" y2="1">'
                f'<stop offset="0%" stop-color="{mood_cfg["tint"]}" stop-opacity="{op * 1.3:.2f}"/>'
                f'<stop offset="55%" stop-color="{mood_cfg["tint"]}" stop-opacity="{op * 0.25:.2f}"/>'
                f'<stop offset="100%" stop-color="{mood_cfg["tint2"]}" stop-opacity="{op * 1.4:.2f}"/>'
                '</linearGradient>')
        else:
            defs_extra.append(
                '<radialGradient id="vwg-mood-grad" cx="50%" cy="45%" r="72%">'
                f'<stop offset="0%" stop-color="{mood_cfg["tint"]}" stop-opacity="{op * 1.35:.2f}"/>'
                f'<stop offset="100%" stop-color="{mood_cfg["tint"]}" stop-opacity="{op * 0.45:.2f}"/>'
                '</radialGradient>')
        overlays_extra.append(f'<rect width="{W}" height="{H}" fill="url(#vwg-mood-grad)"/>')

    if opts["scanlines"]:
        step_crt = max(3, int(round(H / 240.0)))
        defs_extra.append(
            f'<pattern id="vwg-crt-lines" width="{step_crt * 2}" height="{step_crt * 2}" patternUnits="userSpaceOnUse">'
            f'<rect width="{step_crt * 2}" height="{step_crt}" fill="#000000" fill-opacity="0.34"/>'
            '</pattern>')
        overlays_extra.append(f'<rect width="{W}" height="{H}" fill="url(#vwg-crt-lines)"/>')

    if opts["vignette"]:
        defs_extra.append(
            '<radialGradient id="vwg-cinematic-vignette" cx="50%" cy="50%" r="65%">'
            '<stop offset="48%" stop-color="#000000" stop-opacity="0.0"/>'
            '<stop offset="100%" stop-color="#000000" stop-opacity="0.68"/>'
            '</radialGradient>')
        overlays_extra.append(f'<rect width="{W}" height="{H}" fill="url(#vwg-cinematic-vignette)"/>')

    # ---------- Assemble
    if stage_prims:
        svg = re.sub(r'(<g id="sim-stage"[^>]*?)>', r'\1 filter="url(#vwg-stage-fx)">', svg, count=1)
    if grade_prims:
        m_open = re.search(r"<svg\b[^>]*>", svg)
        close = svg.rfind("</svg>")
        if m_open and close != -1:
            svg = (svg[:m_open.end()] + '\n<g id="vwg-graded" filter="url(#vwg-grade)">'
                   + svg[m_open.end():close] + "</g>\n" + svg[close:])
    if defs_extra:
        svg = _replace_last(svg, "</svg>", "<defs>\n" + "\n".join(defs_extra) + "\n</defs>\n</svg>")
    if overlays_extra:
        svg = _replace_last(svg, "</svg>", '<g id="vwg-overlays">' + "\n".join(overlays_extra) + "</g>\n</svg>")

    svg = _flatten_leaf_opacity(svg)
    try:
        from .simdrive import smooth_polylines
        svg = smooth_polylines(svg)
    except Exception as exc:  # never lose a picture over smoothing
        print(f"[POSTFX][WARN] curve smoothing skipped: {exc}", file=sys.stderr)
    svg = _sanitize_xml_entities(svg)
    tmp_path = svg_path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as fh:
        fh.write(svg)
    os.replace(tmp_path, svg_path)


# HTML5 live wallpaper export lives in vwg/live_html.py (v10 behaviour restored).
# Re-exported here so `from .postprocess import export_animated_html` keeps working.
from .live_html import export_live_html5, export_animated_html, safe_filename  # noqa: E402,F401
