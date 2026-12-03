import math
import os
import re


MOODS = {
    "neutral": {"tint": None, "opacity": 0.0},
    "golden": {"tint": "#ffb347", "opacity": 0.16},
    "nocturne": {"tint": "#1b2cc1", "opacity": 0.22},
    "aurora": {"tint": "#00f5a0", "opacity": 0.15},
    "blueprint": {"tint": "#0066cc", "opacity": 0.24},
    "cyber-bloom": {"tint": "#ff2a85", "opacity": 0.20},
    "solar-flare": {"tint": "#ff7b00", "opacity": 0.22},
    "crt-amber": {"tint": "#ffaa00", "opacity": 0.24},
}






def _sanitize_xml_entities(svg_text: str) -> str:
    return re.sub(r"&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)", "&amp;", svg_text)


def postprocess_svg_file(
    svg_path: str,
    film_grain: bool = False,
    neon_glow: bool = False,
    clean_no_hud: bool = False,
    stroke_scale: float = 1.0,
    symmetry: str = "none",
    mood: str = "neutral",
    chromatic: bool = False,
    scanlines: bool = False,
    vignette: bool = False,
):
    if not os.path.exists(svg_path):
        return

    with open(svg_path, "r", encoding="utf-8") as fh:
        svg = fh.read()

    m_w = re.search(r'<svg[^>]*\bwidth="(\d+)"', svg)
    m_h = re.search(r'<svg[^>]*\bheight="(\d+)"', svg)
    W = int(m_w.group(1)) if m_w else 2560
    H = int(m_h.group(1)) if m_h else 1440
    cx, cy = W * 0.5, H * 0.5

    if clean_no_hud:
        svg = re.sub(r'<g id="(?:hud-layer|frame-layer|telemetry-layer)"[^>]*>.*?</g>', "", svg, flags=re.S)

    if abs(stroke_scale - 1.0) > 1e-3:
        def _scale_sw(m):
            val = float(m.group(1)) * stroke_scale
            return f'stroke-width="{val:.2f}"'
        svg = re.sub(r'stroke-width="([0-9.]+)"', _scale_sw, svg)

    defs_extra = []
    overlays_extra = []

    if neon_glow:
        defs_extra.append(
            '<filter id="vwg-neon-glow" x="-15%" y="-15%" width="130%" height="130%">'
            '<feGaussianBlur stdDeviation="3.2" result="blur"/>'
            '<feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>'
            '</filter>'
        )

    if film_grain:
        defs_extra.append(
            '<filter id="vwg-film-grain">'
            '<feTurbulence type="fractalNoise" baseFrequency="0.80" numOctaves="2" stitchTiles="stitch"/>'
            '<feColorMatrix type="saturate" values="0"/>'
            '<feComponentTransfer><feFuncA type="linear" slope="0.09"/></feComponentTransfer>'
            '</filter>'
        )
        overlays_extra.append(f'<rect width="{W}" height="{H}" filter="url(#vwg-film-grain)" opacity="0.65"/>')

    # Transformacje symetrii i kalejdoskopu (wszystkie tryby włącznie z kaleido-12, spiral-4, radial-echo)
    if symmetry and symmetry != "none":
        m_open = re.search(r"<svg[^>]*>", svg)
        m_close = svg.rfind("</svg>")
        if m_open and m_close != -1:
            head = svg[:m_open.end()]
            body = svg[m_open.end():m_close]
            # Oddziel tło (<rect ... width="W" height="H" .../>) od właściwej sceny wektorowej
            bg_match = re.match(r'^\s*(<rect[^>]*width="' + str(W) + r'"[^>]*height="' + str(H) + r'"[^>]*/>)', body)
            bg_part = bg_match.group(1) if bg_match else ""
            scene_part = body[bg_match.end():] if bg_match else body

            sym_defs = f'<defs><g id="vwg-sym-src">{scene_part}</g></defs>'
            if symmetry == "mirror-x":
                sym_use = (
                    '<use href="#vwg-sym-src"/>'
                    f'<g transform="translate({W},0) scale(-1,1)" opacity="0.88"><use href="#vwg-sym-src"/></g>'
                )
            elif symmetry == "mirror-y":
                sym_use = (
                    '<use href="#vwg-sym-src"/>'
                    f'<g transform="translate(0,{H}) scale(1,-1)" opacity="0.88"><use href="#vwg-sym-src"/></g>'
                )
            elif symmetry == "quad":
                sym_use = (
                    '<use href="#vwg-sym-src"/>'
                    f'<g transform="translate({W},0) scale(-1,1)" opacity="0.80"><use href="#vwg-sym-src"/></g>'
                    f'<g transform="translate(0,{H}) scale(1,-1)" opacity="0.80"><use href="#vwg-sym-src"/></g>'
                    f'<g transform="translate({W},{H}) scale(-1,-1)" opacity="0.75"><use href="#vwg-sym-src"/></g>'
                )
            elif symmetry in ("kaleido-6", "kaleido-8", "kaleido-12"):
                n_k = int(symmetry.split("-")[1])
                step_deg = 360.0 / n_k
                sym_use = "\n".join(
                    f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({k * step_deg:.2f}) translate({-cx:.1f},{-cy:.1f})" opacity="{0.88 if k == 0 else 0.72:.2f}"><use href="#vwg-sym-src"/></g>'
                    for k in range(n_k)
                )
            elif symmetry == "spiral-4":
                sym_use = "\n".join(
                    f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({k * 90}) scale({1.0 - k * 0.16:.3f}) translate({-cx:.1f},{-cy:.1f})" opacity="{1.0 - k * 0.14:.2f}"><use href="#vwg-sym-src"/></g>'
                    for k in range(4)
                )
            elif symmetry == "radial-echo":
                sym_use = (
                    '<use href="#vwg-sym-src"/>'
                    f'<g transform="translate({cx:.1f},{cy:.1f}) scale(0.62) translate({-cx:.1f},{-cy:.1f})" opacity="0.72"><use href="#vwg-sym-src"/></g>'
                    f'<g transform="translate({cx:.1f},{cy:.1f}) scale(0.36) translate({-cx:.1f},{-cy:.1f})" opacity="0.58"><use href="#vwg-sym-src"/></g>'
                )
            elif symmetry == "tile-2x2":
                sym_use = (
                    f'<g transform="scale(0.5)"><use href="#vwg-sym-src"/></g>'
                    f'<g transform="translate({cx:.1f},0) scale(0.5)"><use href="#vwg-sym-src"/></g>'
                    f'<g transform="translate(0,{cy:.1f}) scale(0.5)"><use href="#vwg-sym-src"/></g>'
                    f'<g transform="translate({cx:.1f},{cy:.1f}) scale(0.5)"><use href="#vwg-sym-src"/></g>'
                )
            else:
                sym_use = scene_part

            svg = f"{head}\n{bg_part}\n{sym_defs}\n{sym_use}\n</svg>"

    # Aberracja chromatyczna (natywna dla librsvg: przesunięte półprzezroczyste kopie warstw)
    if chromatic:
        off_px = max(3.5, W * 0.0028)
        overlays_extra.append(
            f'<rect x="0" y="0" width="{off_px * 2.2:.1f}" height="{H}" fill="#ff1e56" fill-opacity="0.35"/>'
            f'<rect x="{W - off_px * 2.2:.1f}" y="0" width="{off_px * 2.2:.1f}" height="{H}" fill="#00f5d4" fill-opacity="0.35"/>'
            f'<rect width="{W}" height="{H}" fill="none" stroke="#ff1e56" stroke-width="{off_px * 1.6:.1f}" stroke-opacity="0.32"/>'
        )

    # Atmosfera / nastrój świetlny (w tym cyber-bloom, solar-flare, crt-amber)
    mood_cfg = MOODS.get(mood, MOODS["neutral"])
    if mood_cfg["tint"] and mood_cfg["opacity"] > 0:
        defs_extra.append(
            f'<radialGradient id="vwg-mood-grad" cx="50%" cy="45%" r="72%">'
            f'<stop offset="0%" stop-color="{mood_cfg["tint"]}" stop-opacity="{mood_cfg["opacity"] * 1.35:.2f}"/>'
            f'<stop offset="100%" stop-color="{mood_cfg["tint"]}" stop-opacity="{mood_cfg["opacity"] * 0.45:.2f}"/>'
            f'</radialGradient>'
        )
        overlays_extra.append(f'<rect width="{W}" height="{H}" fill="url(#vwg-mood-grad)"/>')

    # Siatka skanowania CRT (Scanlines)
    if scanlines:
        step_crt = max(3, int(round(H / 240.0)))
        defs_extra.append(
            f'<pattern id="vwg-crt-lines" width="{step_crt * 2}" height="{step_crt * 2}" patternUnits="userSpaceOnUse">'
            f'<rect width="{step_crt * 2}" height="{step_crt}" fill="#000000" fill-opacity="0.34"/>'
            f'</pattern>'
        )
        overlays_extra.append(f'<rect width="{W}" height="{H}" fill="url(#vwg-crt-lines)"/>')

    # Winieta kinowa (Cinematic Vignette)
    if vignette:
        defs_extra.append(
            '<radialGradient id="vwg-cinematic-vignette" cx="50%" cy="50%" r="65%">'
            '<stop offset="48%" stop-color="#000000" stop-opacity="0.0"/>'
            '<stop offset="100%" stop-color="#000000" stop-opacity="0.68"/>'
            '</radialGradient>'
        )
        overlays_extra.append(f'<rect width="{W}" height="{H}" fill="url(#vwg-cinematic-vignette)"/>')

    if defs_extra:
        svg = svg.replace("</svg>", "<defs>\n" + "\n".join(defs_extra) + "\n</defs>\n</svg>", 1)
    if neon_glow:
        svg = re.sub(r'(<g id="sim-stage"[^>]*)>', r'\1 filter="url(#vwg-neon-glow)">', svg, count=1)
    if overlays_extra:
        svg = svg.replace("</svg>", "\n".join(overlays_extra) + "\n</svg>", 1)

    svg = _sanitize_xml_entities(svg)
    with open(svg_path, "w", encoding="utf-8") as fh:
        fh.write(svg)


def export_live_html5(svg_path: str, html_path: str, palette: dict, title: str, subtitle: str, speed: float = 1.0):
    if not os.path.exists(svg_path):
        return
    with open(svg_path, "r", encoding="utf-8") as fh:
        svg_inline = fh.read()
    dur = max(2.0, 14.0 / max(0.2, float(speed)))
    html_doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>{title} — VectorWallGen Live</title>
<style>
  html, body {{ margin:0; padding:0; width:100%; height:100%; overflow:hidden; background:{palette.get("bg_center", "#06080f")}; }}
  svg {{ width:100vw; height:100vh; display:block; }}
  .flow-stream {{ stroke-dasharray: 14 10; animation: vwgFlow {dur:.1f}s linear infinite; }}
  @keyframes vwgFlow {{ to {{ stroke-dashoffset: -240; }} }}
</style>
</head>
<body>{svg_inline}</body>
</html>"""
    with open(html_path, "w", encoding="utf-8") as fh:
        fh.write(html_doc)

export_animated_html = export_live_html5
