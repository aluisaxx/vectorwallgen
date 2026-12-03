import math
import os
import re
from .geometry import _fit_hud_width

_BARE_AMP = re.compile(r"&(?!(?:[A-Za-z][A-Za-z0-9]*|#\d+|#x[0-9A-Fa-f]+);)")


def xml_text(value) -> str:
    """Escape user/palette text for use inside SVG text nodes and attributes."""
    return (str(value).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def write_svg(path: str, text: str) -> None:
    """Write an SVG atomically, fixing bare '&' so librsvg/browsers never reject it."""
    text = _BARE_AMP.sub("&amp;", text)
    tmp = f"{path}.part"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.replace(tmp, path)

def svg_header_and_frame(W, H, sc, margin, palette):
    grid_step = max(90, int(180 * sc))
    cols = list(range(margin + grid_step, W - margin, grid_step))
    rows = list(range(margin + grid_step, H - margin, grid_step))

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        "<defs>",
        '  <radialGradient id="paperVignette" cx="50%" cy="46%" r="76%">',
        f'    <stop offset="0%" stop-color="{palette["bg_center"]}"/>',
        f'    <stop offset="62%" stop-color="{palette["bg_mid"]}"/>',
        f'    <stop offset="100%" stop-color="{palette["bg_edge"]}"/>',
        "  </radialGradient>",
        '  <pattern id="microDot" width="24" height="24" patternUnits="userSpaceOnUse">',
        f'    <circle cx="12" cy="12" r="{0.70 * sc:.2f}" fill="{palette["grid"]}" opacity="0.24"/>',
        "  </pattern>",
        '  <pattern id="diagHatch" width="12" height="12" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">',
        f'    <line x1="0" y1="0" x2="0" y2="12" stroke="{palette["grid"]}" stroke-width="{0.7*sc:.2f}" opacity="0.28"/>',
        "  </pattern>",
        '  <clipPath id="mapBounds">',
        f'    <rect x="{margin}" y="{margin}" width="{W - 2*margin}" height="{H - 2*margin}"/>',
        "  </clipPath>",
        "</defs>",
        f'<rect width="{W}" height="{H}" fill="url(#paperVignette)"/>',
        f'<rect width="{W}" height="{H}" fill="url(#microDot)"/>',
    ]

    parts.append(f'<g stroke="{palette["grid"]}" stroke-width="{0.4 * sc:.2f}" opacity="0.20" stroke-dasharray="2,4">')
    half = grid_step // 2
    for x in range(margin + half, W - margin, grid_step):
        parts.append(f'  <line x1="{x}" y1="{margin}" x2="{x}" y2="{H - margin}"/>')
    for y in range(margin + half, H - margin, grid_step):
        parts.append(f'  <line x1="{margin}" y1="{y}" x2="{W - margin}" y2="{y}"/>')
    parts.append("</g>")

    parts.append(f'<g stroke="{palette["grid"]}" stroke-width="{0.8 * sc:.2f}" opacity="0.40">')
    for x in cols:
        parts.append(f'  <line x1="{x}" y1="{margin}" x2="{x}" y2="{H - margin}"/>')
    for y in rows:
        parts.append(f'  <line x1="{margin}" y1="{y}" x2="{W - margin}" y2="{y}"/>')
    parts.append("</g>")

    font_xs = max(8, int(10 * sc))
    parts.append(f'<g font-family="JetBrains Mono, monospace" font-size="{font_xs}" fill="{palette["text"]}" opacity="0.54">')
    x_edges = [margin] + cols + [W - margin]
    y_edges = [margin] + rows + [H - margin]
    for idx_c in range(len(x_edges) - 1):
        cx_lbl = (x_edges[idx_c] + x_edges[idx_c + 1]) * 0.5
        col_letter = chr(65 + (idx_c % 26))
        parts.append(f'  <text x="{cx_lbl:.1f}" y="{margin - int(13 * sc)}" text-anchor="middle">{col_letter}-{idx_c+1:02d}</text>')
        parts.append(f'  <text x="{cx_lbl:.1f}" y="{H - margin + int(21 * sc)}" text-anchor="middle">{100 + idx_c * 15}E</text>')
    for idx_r in range(len(y_edges) - 1):
        cy_lbl = (y_edges[idx_r] + y_edges[idx_r + 1]) * 0.5 + 3
        parts.append(f'  <text x="{margin - int(13 * sc)}" y="{cy_lbl:.1f}" text-anchor="end">{idx_r+1:02d}</text>')
        parts.append(f'  <text x="{W - margin + int(13 * sc)}" y="{cy_lbl:.1f}" text-anchor="start">{900 - idx_r * 15}N</text>')
    parts.append("</g>")

    cross_arm = 6 * sc
    parts.append(f'<g stroke="{palette["cross"]}" stroke-width="{1.0 * sc:.2f}" opacity="0.52">')
    for x in cols:
        for y in rows:
            parts.append(f'  <line x1="{x - cross_arm:.1f}" y1="{y}" x2="{x + cross_arm:.1f}" y2="{y}"/>')
            parts.append(f'  <line x1="{x}" y1="{y - cross_arm:.1f}" x2="{x}" y2="{y + cross_arm:.1f}"/>')
    parts.append("</g>")

    return parts


def svg_footer_hud(W, H, sc, margin, palette, seed, mode_tag, bl_line1, bl_line2, br_line2, left_widget_svg=""):
    parts = ['<g id="hud-chrome">']
    parts.append(
        f'<rect x="{margin}" y="{margin}" width="{W - 2*margin}" height="{H - 2*margin}" '
        f'fill="none" stroke="{palette["frame"]}" stroke-width="{1.3 * sc:.2f}" opacity="0.72"/>'
    )
    outer_off = int(8 * sc)
    parts.append(
        f'<rect x="{margin - outer_off}" y="{margin - outer_off}" '
        f'width="{W - 2*(margin - outer_off)}" height="{H - 2*(margin - outer_off)}" '
        f'fill="none" stroke="{palette["frame"]}" stroke-width="{0.75 * sc:.2f}" opacity="0.46"/>'
    )
    reg_r = 11 * sc
    for rx, ry in [(margin - outer_off, margin - outer_off), (W - margin + outer_off, margin - outer_off),
                   (margin - outer_off, H - margin + outer_off), (W - margin + outer_off, H - margin + outer_off)]:
        parts.append(f'<circle cx="{rx}" cy="{ry}" r="{reg_r:.1f}" fill="none" stroke="{palette["accent"]}" stroke-width="{0.8*sc:.2f}" opacity="0.65"/>')

    tick_step = max(12, int(20 * sc))
    parts.append(f'<g stroke="{palette["frame"]}" stroke-width="{0.7 * sc:.2f}" opacity="0.52">')
    for idx_x, x in enumerate(range(margin, W - margin + 1, tick_step)):
        t_len = outer_off if idx_x % 5 == 0 else outer_off * 0.55
        parts.append(f'  <line x1="{x}" y1="{margin - t_len:.1f}" x2="{x}" y2="{margin}"/>')
        parts.append(f'  <line x1="{x}" y1="{H - margin}" x2="{x}" y2="{H - margin + t_len:.1f}"/>')
    for idx_y, y in enumerate(range(margin, H - margin + 1, tick_step)):
        t_len = outer_off if idx_y % 5 == 0 else outer_off * 0.55
        parts.append(f'  <line x1="{margin - t_len:.1f}" y1="{y}" x2="{margin}" y2="{y}"/>')
        parts.append(f'  <line x1="{W - margin}" y1="{y}" x2="{W - margin + t_len:.1f}" y2="{y}"/>')
    parts.append("</g>")

    if left_widget_svg:
        parts.append(left_widget_svg)

    hud_w = _fit_hud_width(
        int(345 * sc), sc, palette["celestial_title"], [palette["celestial_meta"]], extra_right_px=64.0
    )
    hud_h = int(106 * sc)
    hx = W - margin - hud_w - int(22 * sc)
    hy = margin + int(22 * sc)
    parts.append(
        f'<rect x="{hx}" y="{hy}" width="{hud_w}" height="{hud_h}" '
        f'fill="{palette["bg_edge"]}" fill-opacity="0.84" stroke="{palette["frame"]}" stroke-width="{1.0 * sc:.2f}"/>'
    )
    hor_y = hy + int(60 * sc)
    arc_w = hud_w - int(84 * sc)
    parts.append(
        f'<line x1="{hx + int(12*sc)}" y1="{hor_y}" x2="{hx + int(12*sc) + arc_w}" y2="{hor_y}" '
        f'stroke="{palette["grid"]}" stroke-width="{0.9 * sc:.2f}" stroke-dasharray="3,2"/>'
    )
    orb_pts = []
    for k in range(36):
        t = k / 35.0
        ox = hx + int(14 * sc) + t * (arc_w - int(4 * sc))
        oy = hor_y - math.sin(t * math.pi * 2 - 0.6) * int(22 * sc)
        orb_pts.append(f"{ox:.1f},{oy:.1f}")
    parts.append(f'<polyline points="{" ".join(orb_pts)}" fill="none" stroke="{palette["secondary"]}" stroke-width="{1.05 * sc:.2f}" opacity="0.68"/>')
    sun_t = palette["orb_pos"]
    sx_pos = hx + int(14 * sc) + sun_t * (arc_w - int(4 * sc))
    sy_pos = hor_y - math.sin(sun_t * math.pi * 2 - 0.6) * int(22 * sc)
    parts.append(f'<circle cx="{sx_pos:.1f}" cy="{sy_pos:.1f}" r="{7.5 * sc:.2f}" fill="{palette["accent"]}" opacity="0.32"/>')
    parts.append(f'<circle cx="{sx_pos:.1f}" cy="{sy_pos:.1f}" r="{3.5 * sc:.2f}" fill="{palette["accent"]}"/>')

    disc_x = hx + hud_w - int(36 * sc)
    disc_y = hy + int(52 * sc)
    disc_r = 17 * sc
    parts.append(f'<circle cx="{disc_x:.1f}" cy="{disc_y:.1f}" r="{disc_r:.1f}" fill="none" stroke="{palette["accent"]}" stroke-width="{1.2*sc:.2f}"/>')
    parts.append(f'<circle cx="{disc_x:.1f}" cy="{disc_y:.1f}" r="{disc_r*0.72:.1f}" fill="{palette["accent"]}" opacity="{palette["disc_fill_op"]}"/>')
    parts.append(f'<line x1="{disc_x - disc_r - 4*sc:.1f}" y1="{disc_y:.1f}" x2="{disc_x + disc_r + 4*sc:.1f}" y2="{disc_y:.1f}" stroke="{palette["grid"]}" stroke-width="{0.6*sc:.2f}"/>')
    parts.append(f'<line x1="{disc_x:.1f}" y1="{disc_y - disc_r - 4*sc:.1f}" x2="{disc_x:.1f}" y2="{disc_y + disc_r + 4*sc:.1f}" stroke="{palette["grid"]}" stroke-width="{0.6*sc:.2f}"/>')

    parts.append(
        f'<text x="{hx + int(12*sc)}" y="{hy + int(17*sc)}" font-family="JetBrains Mono, monospace" '
        f'font-size="{max(8, int(9.5*sc))}" font-weight="700" fill="{palette["accent"]}" letter-spacing="1.1">'
        f'{palette["celestial_title"]}</text>'
    )
    parts.append(
        f'<text x="{hx + int(12*sc)}" y="{hy + hud_h - int(9*sc)}" font-family="JetBrains Mono, monospace" '
        f'font-size="{max(7, int(8.2*sc))}" fill="{palette["text"]}" opacity="0.78" letter-spacing="0.8">'
        f'{palette["celestial_meta"]}</text>'
    )

    nx, ny = margin + int(38 * sc), H - margin - int(44 * sc)
    r_comp = 19 * sc
    parts.append(f'<circle cx="{nx}" cy="{ny}" r="{r_comp:.1f}" fill="none" stroke="{palette["frame"]}" stroke-width="{0.95*sc:.2f}" opacity="0.65"/>')
    parts.append(f'<line x1="{nx}" y1="{ny + r_comp + 4*sc}" x2="{nx}" y2="{ny - r_comp - 6*sc}" stroke="{palette["accent"]}" stroke-width="{1.4*sc:.2f}"/>')
    parts.append(f'<line x1="{nx - r_comp}" y1="{ny}" x2="{nx + r_comp}" y2="{ny}" stroke="{palette["frame"]}" stroke-width="{0.8*sc:.2f}" opacity="0.65"/>')
    parts.append(
        f'<polygon points="{nx},{ny - r_comp - 9*sc:.1f} {nx - 4*sc:.1f},{ny - r_comp + 1*sc:.1f} '
        f'{nx + 4*sc:.1f},{ny - r_comp + 1*sc:.1f}" fill="{palette["accent"]}"/>'
    )

    tx_bl = nx + int(32 * sc)
    parts.append(
        f'<text x="{tx_bl}" y="{ny - int(8*sc)}" font-family="JetBrains Mono, monospace" '
        f'font-size="{max(9, int(11*sc))}" font-weight="700" fill="{palette["text"]}" opacity="0.88" letter-spacing="1.3">'
        f'{bl_line1}</text>'
    )
    parts.append(
        f'<text x="{tx_bl}" y="{ny + int(9*sc)}" font-family="JetBrains Mono, monospace" '
        f'font-size="{max(8, int(9.5*sc))}" fill="{palette["secondary"]}" opacity="0.82" letter-spacing="1.0">'
        f'{bl_line2}</text>'
    )

    br_line1 = f'{palette["label"]} // [{mode_tag}]'
    br_full2 = f"SEED #{seed}  //  {W}×{H}  //  {br_line2}"
    bar_w = _fit_hud_width(int(345 * sc), sc, br_line1, [br_full2], title_px=12.0, sub_px=10.5, extra_right_px=12.0)
    lx = W - margin - bar_w - int(22 * sc)
    ly = H - margin - int(38 * sc)
    parts.append(f'<line x1="{lx}" y1="{ly}" x2="{lx + bar_w}" y2="{ly}" stroke="{palette["text"]}" stroke-width="{1.25*sc:.2f}" opacity="0.65"/>')
    for idx_t in range(5):
        tx_pos = lx + (bar_w * idx_t) / 4.0
        parts.append(f'<line x1="{tx_pos:.1f}" y1="{ly - 5*sc:.1f}" x2="{tx_pos:.1f}" y2="{ly + 5*sc:.1f}" stroke="{palette["text"]}" stroke-width="{1.25*sc:.2f}" opacity="0.65"/>')

    parts.append(
        f'<text x="{lx}" y="{ly - int(12*sc)}" font-family="JetBrains Mono, monospace" '
        f'font-size="{max(9, int(11.5*sc))}" font-weight="700" fill="{palette["accent"]}" letter-spacing="1.5">'
        f'{br_line1}</text>'
    )
    parts.append(
        f'<text x="{lx}" y="{ly + int(20*sc)}" font-family="JetBrains Mono, monospace" '
        f'font-size="{max(8, int(9.5*sc))}" fill="{palette["secondary"]}" opacity="0.82" letter-spacing="1.1">'
        f'{br_full2}</text>'
    )

    parts.append("</g></svg>")
    return parts


class CanvasComposer:
    def __init__(self, W: int, H: int, seed: int, palette: dict, style: str, title: str, subtitle: str):
        self.W = W
        self.H = H
        self.seed = seed
        self.pal = palette
        self.style = style
        self.title = title
        self.subtitle = subtitle
        self.sc = min(W / 2560.0, H / 1440.0)

        if style == "fullbleed":
            self.margin = 0
        elif style == "gallery":
            self.margin = int(96 * self.sc)
        else:
            self.margin = int(68 * self.sc)

        self.x0 = self.margin
        self.y0 = self.margin
        self.cw = W - 2 * self.margin
        self.ch = H - 2 * self.margin
        self.defs = []
        self.layers = []

    def add(self, xml: str):
        self.layers.append(xml)

    def render(self, out_svg: str):
        W, H, sc, p = self.W, self.H, self.sc, self.pal
        bg_inner = p.get("bg_inner", p["bg_mid"])
        ink = p.get("ink", p["text"])
        muted = p.get("muted", p["grid"])

        out = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
            "<defs>",
            '  <radialGradient id="bgGrad" cx="50%" cy="48%" r="74%">',
            f'    <stop offset="0%" stop-color="{p["bg_center"]}"/>',
            f'    <stop offset="100%" stop-color="{p["bg_edge"]}"/>',
            "  </radialGradient>",
            f'  <clipPath id="artClip"><rect x="{self.x0}" y="{self.y0}" width="{self.cw}" height="{self.ch}"/></clipPath>',
        ]
        out.extend(self.defs)
        out.append("</defs>")

        out.append(f'<rect width="{W}" height="{H}" fill="url(#bgGrad)"/>')
        if self.style != "fullbleed":
            out.append(f'<rect x="{self.x0}" y="{self.y0}" width="{self.cw}" height="{self.ch}" fill="{bg_inner}" opacity="0.55"/>')

        out.append('<g id="sim-stage" clip-path="url(#artClip)">')
        out.extend(self.layers)
        out.append("</g>")

        if self.style == "gallery":
            out.append('<g id="hud-chrome">')
            out.append(f'<rect x="{self.x0}" y="{self.y0}" width="{self.cw}" height="{self.ch}" fill="none" stroke="{muted}" stroke-width="{1.2*sc:.2f}" opacity="0.55"/>')
            sig_y = H - int(36 * sc)
            out.append(f'<text x="{self.x0}" y="{sig_y}" font-family="JetBrains Mono, monospace" font-size="{max(9,int(11*sc))}" font-weight="700" fill="{ink}" letter-spacing="2.2" opacity="0.82">{self.title}</text>')
            out.append(f'<text x="{W - self.x0}" y="{sig_y}" text-anchor="end" font-family="JetBrains Mono, monospace" font-size="{max(8,int(10*sc))}" fill="{muted}" letter-spacing="1.4" opacity="0.78">{self.subtitle}  //  SEED {self.seed}  //  {p["name"]}</text>')
            out.append('</g>')

        elif self.style == "lab":
            out.append('<g id="hud-chrome">')
            out.append(f'<rect x="{self.x0}" y="{self.y0}" width="{self.cw}" height="{self.ch}" fill="none" stroke="{muted}" stroke-width="{1.3*sc:.2f}" opacity="0.70"/>')
            off = int(7 * sc)
            out.append(f'<rect x="{self.x0-off}" y="{self.y0-off}" width="{self.cw+2*off}" height="{self.ch+2*off}" fill="none" stroke="{muted}" stroke-width="{0.65*sc:.2f}" opacity="0.40"/>')
            tick_s = max(16, int(28 * sc))
            ticks = []
            for x in range(self.x0, self.x0 + self.cw + 1, tick_s):
                ticks.append(f"M {x},{self.y0-off} L {x},{self.y0} M {x},{self.y0+self.ch} L {x},{self.y0+self.ch+off}")
            out.append(f'<path d="{" ".join(ticks)}" stroke="{muted}" stroke-width="{0.65*sc:.2f}" opacity="0.45"/>')

            bar_y = H - int(26 * sc)
            out.append(f'<text x="{self.x0}" y="{bar_y}" font-family="JetBrains Mono, monospace" font-size="{max(9,int(11*sc))}" font-weight="700" fill="{p["accent"]}" letter-spacing="1.6">◈ {self.title}</text>')
            out.append(f'<text x="{W*0.5:.1f}" y="{bar_y}" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="{max(8,int(10*sc))}" fill="{ink}" letter-spacing="1.2" opacity="0.78">{self.subtitle}</text>')
            out.append(f'<text x="{W - self.x0}" y="{bar_y}" text-anchor="end" font-family="JetBrains Mono, monospace" font-size="{max(8,int(10*sc))}" fill="{p["secondary"]}" letter-spacing="1.2">[{p["name"]}]  SEED #{self.seed}  {W}×{H}</text>')
            out.append('</g>')

        elif self.style == "fullbleed":
            out.append(f'<text x="{W - int(28*sc)}" y="{H - int(22*sc)}" text-anchor="end" font-family="JetBrains Mono, monospace" font-size="{max(8,int(9.5*sc))}" fill="{ink}" opacity="0.38" letter-spacing="1.5">{self.title} // #{self.seed}</text>')

        out.append("</svg>")
        write_svg(out_svg, "\n".join(out))


def build_involute_gear_svg(cx, cy, r_pitch, teeth, spoke_count, stroke_col, fill_col, sw, phase=0.0, spin_period=0):
    module = (2.0 * r_pitch) / teeth
    r_add = r_pitch + 1.0 * module
    r_ded = max(4.0, r_pitch - 1.25 * module)
    r_base = r_pitch * math.cos(math.radians(20.0))
    pts = []
    pitch_angle = (2.0 * math.pi) / teeth

    for t in range(teeth):
        a_center = phase + t * pitch_angle
        tooth_half = pitch_angle * 0.24
        for side in (-1.0, 1.0):
            steps_inv = 4
            seq = range(steps_inv) if side < 0 else range(steps_inv - 1, -1, -1)
            for s in seq:
                u = s / (steps_inv - 1)
                r_curr = max(r_base, r_ded) + u * (r_add - max(r_base, r_ded))
                alpha = math.acos(min(1.0, r_base / max(1e-6, r_curr)))
                inv_a = math.tan(alpha) - alpha
                ang = a_center + side * (tooth_half - inv_a * 0.45)
                pts.append(f"{cx + math.cos(ang)*r_curr:.1f},{cy + math.sin(ang)*r_curr:.1f}")
        a_root = a_center + pitch_angle * 0.5
        pts.append(f"{cx + math.cos(a_root)*r_ded:.1f},{cy + math.sin(a_root)*r_ded:.1f}")

    grp_attr = f' class="orbit-body" data-cx="{cx:.1f}" data-cy="{cy:.1f}" data-period="{spin_period}"' if spin_period else ""
    out = [f'<g{grp_attr}>']
    out.append(f'  <polygon points="{" ".join(pts)}" fill="{fill_col}" fill-opacity="0.11" stroke="{stroke_col}" stroke-width="{sw:.2f}"/>')
    out.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_ded*0.80:.1f}" fill="none" stroke="{stroke_col}" stroke-width="{sw*0.8:.2f}"/>')
    out.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_ded*0.20:.1f}" fill="{stroke_col}" opacity="0.78"/>')
    for s in range(spoke_count):
        sa = phase + (s / spoke_count) * math.pi * 2
        out.append(f'  <line x1="{cx + math.cos(sa)*r_ded*0.20:.1f}" y1="{cy + math.sin(sa)*r_ded*0.20:.1f}" x2="{cx + math.cos(sa)*r_ded*0.80:.1f}" y2="{cy + math.sin(sa)*r_ded*0.80:.1f}" stroke="{stroke_col}" stroke-width="{sw*1.35:.2f}"/>')
    out.append('</g>')
    return "\n".join(out)

