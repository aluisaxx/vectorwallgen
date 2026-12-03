import math
import os
import random
import xml.etree.ElementTree as ET

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False

_MS_TABLE = {
    1: [(3, 2)], 2: [(2, 1)], 3: [(3, 1)], 4: [(0, 1)],
    5: [(3, 0), (2, 1)], 6: [(0, 2)], 7: [(3, 0)], 8: [(0, 3)],
    9: [(0, 2)], 10: [(0, 1), (3, 2)], 11: [(0, 1)], 12: [(1, 3)],
    13: [(1, 2)], 14: [(2, 3)],
}

def load_gpx_points(gpx_path: str) -> list:
    if not gpx_path or not os.path.exists(gpx_path):
        return []
    try:
        tree = ET.parse(gpx_path)
        root = tree.getroot()
        pts = []
        for elem in root.iter():
            if elem.tag.endswith("trkpt") or elem.tag.endswith("rtept") or elem.tag.endswith("wpt"):
                lat = float(elem.attrib.get("lat", 0))
                lon = float(elem.attrib.get("lon", 0))
                ele = 1000.0
                for child in elem:
                    if child.tag.endswith("ele") and child.text:
                        ele = float(child.text)
                pts.append((lon, lat, ele))
        if len(pts) < 2:
            return []
        lons = [p[0] for p in pts]
        lats = [p[1] for p in pts]
        min_x, max_x = min(lons), max(lons)
        min_y, max_y = min(lats), max(lats)
        span_x = max(1e-6, max_x - min_x)
        span_y = max(1e-6, max_y - min_y)
        return [(0.12 + ((lon - min_x) / span_x) * 0.76, 0.88 - ((lat - min_y) / span_y) * 0.76, ele) for lon, lat, ele in pts]
    except Exception:
        return []


def interp(p1, p2, v1, v2, level):
    dv = v2 - v1
    t = 0.5 if abs(dv) < 1e-9 else max(0.0, min(1.0, (level - v1) / dv))
    return (p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1]))


def marching_squares(grid, width, height, level):
    if HAS_NUMPY:
        arr = np.asarray(grid, dtype=np.float64)
        ny = arr.shape[0] - 1
        nx = arr.shape[1] - 1
        dx = width / nx
        dy = height / ny
        v0 = arr[:-1, :-1]
        v1 = arr[:-1, 1:]
        v2 = arr[1:, 1:]
        v3 = arr[1:, :-1]
        idx = ((v0 >= level).astype(np.uint8) << 3) | \
              ((v1 >= level).astype(np.uint8) << 2) | \
              ((v2 >= level).astype(np.uint8) << 1) | \
              (v3 >= level).astype(np.uint8)
        active = np.argwhere((idx != 0) & (idx != 15))
        segments = []
        for j, i in active:
            c_idx = int(idx[j, i])
            x0, x1 = float(i * dx), float((i + 1) * dx)
            y0, y1 = float(j * dy), float((j + 1) * dy)
            a, b, c, d = float(v0[j, i]), float(v1[j, i]), float(v2[j, i]), float(v3[j, i])
            pts = {
                0: interp((x0, y0), (x1, y0), a, b, level),
                1: interp((x1, y0), (x1, y1), b, c, level),
                2: interp((x0, y1), (x1, y1), d, c, level),
                3: interp((x0, y0), (x0, y1), a, d, level),
            }
            for e1, e2 in _MS_TABLE[c_idx]:
                segments.append((pts[e1], pts[e2]))
        return segments

    ny = len(grid) - 1
    nx = len(grid[0]) - 1
    dx = width / nx
    dy = height / ny
    segments = []
    for j in range(ny):
        y0, y1 = j * dy, (j + 1) * dy
        row0, row1 = grid[j], grid[j + 1]
        for i in range(nx):
            v0, v1, v2, v3 = row0[i], row0[i + 1], row1[i + 1], row1[i]
            idx = (8 if v0 >= level else 0) | (4 if v1 >= level else 0) | (2 if v2 >= level else 0) | (1 if v3 >= level else 0)
            if idx == 0 or idx == 15:
                continue
            x0, x1 = i * dx, (i + 1) * dx
            pts = {
                0: interp((x0, y0), (x1, y0), v0, v1, level),
                1: interp((x1, y0), (x1, y1), v1, v2, level),
                2: interp((x0, y1), (x1, y1), v3, v2, level),
                3: interp((x0, y0), (x0, y1), v0, v3, level),
            }
            for e1, e2 in _MS_TABLE[idx]:
                segments.append((pts[e1], pts[e2]))
    return segments


def chain_segments(segments):
    def q(pt):
        return (round(pt[0], 1), round(pt[1], 1))

    adj = {}
    for idx, (a, b) in enumerate(segments):
        qa, qb = q(a), q(b)
        if qa != qb:
            adj.setdefault(qa, []).append((idx, qb))
            adj.setdefault(qb, []).append((idx, qa))

    used = set()
    polylines = []
    for start_idx, (a, b) in enumerate(segments):
        if start_idx in used:
            continue
        qa, qb = q(a), q(b)
        if qa == qb:
            continue
        used.add(start_idx)
        chain = [qa, qb]
        for direction, start_node in ((True, qb), (False, qa)):
            curr = start_node
            while True:
                nxt = None
                for seg_i, other in adj.get(curr, ()):
                    if seg_i not in used:
                        used.add(seg_i)
                        nxt = other
                        break
                if nxt is None:
                    break
                if direction:
                    chain.append(nxt)
                else:
                    chain.insert(0, nxt)
                curr = nxt
        if len(chain) >= 3:
            polylines.append(chain)
    return polylines


def catmull_rom_svg(pts, closed=False, tension=0.5):
    n = len(pts)
    if n < 2:
        return ""
    if n == 2:
        return f"M {pts[0][0]:.1f},{pts[0][1]:.1f} L {pts[1][0]:.1f},{pts[1][1]:.1f}"

    d = [f"M {pts[0][0]:.1f},{pts[0][1]:.1f}"]
    limit = n if closed else n - 1
    for i in range(limit):
        p0 = pts[(i - 1) % n] if closed else pts[max(0, i - 1)]
        p1 = pts[i % n]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if closed else pts[min(n - 1, i + 2)]

        c1x = p1[0] + (p2[0] - p0[0]) * (tension / 3.0)
        c1y = p1[1] + (p2[1] - p0[1]) * (tension / 3.0)
        c2x = p2[0] - (p3[0] - p1[0]) * (tension / 3.0)
        c2y = p2[1] - (p3[1] - p1[1]) * (tension / 3.0)
        d.append(f"C {c1x:.1f},{c1y:.1f} {c2x:.1f},{c2y:.1f} {p2[0]:.1f},{p2[1]:.1f}")
    if closed:
        d.append("Z")
    return " ".join(d)


def hash2d(ix: int, iy: int, seed: int) -> float:
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0x7FFFFFFF) / 2147483647.0


def value_noise_2d(x: float, y: float, seed: int) -> float:
    ix = math.floor(x)
    iy = math.floor(y)
    fx = x - ix
    fy = y - iy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)

    a = hash2d(ix, iy, seed)
    b = hash2d(ix + 1, iy, seed)
    c = hash2d(ix, iy + 1, seed)
    d = hash2d(ix + 1, iy + 1, seed)
    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy


def fbm_2d(x: float, y: float, seed: int, octaves: int = 4) -> float:
    val = 0.0
    amp = 0.5
    freq = 1.0
    for o in range(octaves):
        val += amp * value_noise_2d(x * freq, y * freq, seed + o * 101)
        freq *= 2.03
        amp *= 0.5
    return val


def curl_noise_2d(x: float, y: float, seed: int) -> tuple:
    eps = 0.015
    n_y1 = fbm_2d(x, y + eps, seed, 3)
    n_y0 = fbm_2d(x, y - eps, seed, 3)
    n_x1 = fbm_2d(x + eps, y, seed, 3)
    n_x0 = fbm_2d(x - eps, y, seed, 3)
    dx = (n_y1 - n_y0) / (2.0 * eps)
    dy = -(n_x1 - n_x0) / (2.0 * eps)
    mag = math.hypot(dx, dy) + 1e-8
    return dx / mag, dy / mag


def generate_name(rng: random.Random, syllables=3) -> str:
    starts = ["AL", "VAL", "KOR", "THAL", "NOR", "SOL", "VEL", "DRA", "MYR", "AET", "ZEN", "KAI", "OR", "SIL", "TAR", "LOM", "KRY", "VOS", "HYP", "XEN"]
    mids = ["EN", "AR", "IA", "OR", "UL", "AN", "IS", "ET", "OS", "AE", "IN", "UR", "EL", "OM", "YX", "AL"]
    ends = ["IA", "ON", "OR", "IS", "GARD", "HEIM", "DOR", "VIK", "POL", "THIA", "MAR", "LAND", "VA", "NA", "PRIME", "IX", "OS", "TH"]
    if syllables == 2:
        return rng.choice(starts) + rng.choice(ends)
    return rng.choice(starts) + rng.choice(mids) + rng.choice(ends)


def _fit_hud_width(base_pw: int, sc: float, title: str, subtitle_lines: list,
                   title_px: float = 9.5, sub_px: float = 8.0, extra_right_px: float = 0.0) -> int:
    t_font = max(8, int(title_px * sc))
    s_font = max(7, int(sub_px * sc))
    pad_x = int(28 * sc) + int(extra_right_px * sc)
    title_w = len(title) * (t_font * 0.63 + 0.85)
    sub_w = max((len(line) * (s_font * 0.63) for line in subtitle_lines), default=0.0)
    return max(base_pw, int(math.ceil(max(title_w, sub_w) + pad_x)))


def build_hud_bars(px0, py0, pw, ph, sc, palette, values, title, subtitle):
    pw = _fit_hud_width(pw, sc, title, [subtitle])
    bar_area_x = px0 + int(14 * sc)
    bar_area_w = pw - int(28 * sc)
    base_y = py0 + ph - int(24 * sc)
    max_bar_h = int(42 * sc)
    n = max(1, len(values))
    step = bar_area_w / n
    bw = max(2.0 * sc, step * 0.68)

    out = [
        f'<rect x="{px0}" y="{py0}" width="{pw}" height="{ph}" fill="{palette["bg_edge"]}" fill-opacity="0.84" stroke="{palette["frame"]}" stroke-width="{1.0*sc:.2f}"/>',
        f'<line x1="{bar_area_x}" y1="{base_y}" x2="{bar_area_x + bar_area_w}" y2="{base_y}" stroke="{palette["grid"]}" stroke-width="{0.8*sc:.2f}"/>',
    ]
    max_v = max(values) if values and max(values) > 0 else 1.0
    for idx, val in enumerate(values):
        norm = max(0.05, min(1.0, val / max_v))
        bh = norm * max_bar_h
        bx = bar_area_x + idx * step + (step - bw) * 0.5
        by = base_y - bh
        col = palette["accent"] if norm > 0.78 else palette["secondary"]
        op = "0.88" if norm > 0.78 else "0.56"
        out.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{col}" opacity="{op}"/>')

    out.append(f'<text x="{px0+int(12*sc)}" y="{py0+int(17*sc)}" font-family="JetBrains Mono, monospace" font-size="{max(8,int(9.5*sc))}" font-weight="700" fill="{palette["accent"]}" letter-spacing="0.8">{title}</text>')
    out.append(f'<text x="{px0+int(12*sc)}" y="{py0+ph-int(8*sc)}" font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.0*sc))}" fill="{palette["text"]}" opacity="0.78">{subtitle}</text>')
    return "".join(out)


def build_hud_curve(px0, py0, pw, ph, sc, palette, series_list, title, subtitle, fill_first=True):
    pw = _fit_hud_width(pw, sc, title, [subtitle])
    ax0 = px0 + int(14 * sc)
    aw = pw - int(28 * sc)
    ay_top = py0 + int(24 * sc)
    ay_bot = py0 + ph - int(22 * sc)
    ah = max(10.0, ay_bot - ay_top)

    out = [
        f'<rect x="{px0}" y="{py0}" width="{pw}" height="{ph}" fill="{palette["bg_edge"]}" fill-opacity="0.84" stroke="{palette["frame"]}" stroke-width="{1.0*sc:.2f}"/>',
        f'<line x1="{ax0}" y1="{ay_bot}" x2="{ax0 + aw}" y2="{ay_bot}" stroke="{palette["grid"]}" stroke-width="{0.8*sc:.2f}"/>',
        f'<line x1="{ax0}" y1="{(ay_top+ay_bot)*0.5:.1f}" x2="{ax0 + aw}" y2="{(ay_top+ay_bot)*0.5:.1f}" stroke="{palette["grid"]}" stroke-width="{0.5*sc:.2f}" stroke-dasharray="2,3"/>',
    ]
    for s_idx, (vals, col, sw_m) in enumerate(series_list):
        if len(vals) < 2:
            continue
        vmin, vmax = min(vals), max(vals)
        span = (vmax - vmin) if abs(vmax - vmin) > 1e-9 else 1.0
        pts = []
        for i, v in enumerate(vals):
            px = ax0 + (i / (len(vals) - 1)) * aw
            py = ay_bot - ((v - vmin) / span) * ah
            pts.append((px, py))
        if s_idx == 0 and fill_first:
            poly = [f"{ax0:.1f},{ay_bot:.1f}"] + [f"{x:.1f},{y:.1f}" for x, y in pts] + [f"{ax0+aw:.1f},{ay_bot:.1f}"]
            out.append(f'<polygon points="{" ".join(poly)}" fill="{col}" opacity="0.18"/>')
        out.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in pts)}" fill="none" stroke="{col}" stroke-width="{sw_m*sc:.2f}"/>')

    out.append(f'<text x="{px0+int(12*sc)}" y="{py0+int(17*sc)}" font-family="JetBrains Mono, monospace" font-size="{max(8,int(9.5*sc))}" font-weight="700" fill="{palette["accent"]}" letter-spacing="0.8">{title}</text>')
    out.append(f'<text x="{px0+int(12*sc)}" y="{py0+ph-int(8*sc)}" font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.0*sc))}" fill="{palette["text"]}" opacity="0.78">{subtitle}</text>')
    return "".join(out)


def build_hud_scatter(px0, py0, pw, ph, sc, palette, points, title, subtitle):
    pw = _fit_hud_width(pw, sc, title, [subtitle])
    ax0 = px0 + int(14 * sc)
    aw = pw - int(28 * sc)
    ay_top = py0 + int(24 * sc)
    ay_bot = py0 + ph - int(22 * sc)
    ah = max(10.0, ay_bot - ay_top)

    out = [
        f'<rect x="{px0}" y="{py0}" width="{pw}" height="{ph}" fill="{palette["bg_edge"]}" fill-opacity="0.84" stroke="{palette["frame"]}" stroke-width="{1.0*sc:.2f}"/>',
        f'<line x1="{ax0}" y1="{ay_bot}" x2="{ax0 + aw}" y2="{ay_bot}" stroke="{palette["grid"]}" stroke-width="{0.8*sc:.2f}"/>',
        f'<line x1="{ax0}" y1="{ay_top}" x2="{ax0}" y2="{ay_bot}" stroke="{palette["grid"]}" stroke-width="{0.8*sc:.2f}"/>',
    ]
    for nx_p, ny_p, col, rad in points:
        sx = ax0 + max(0.0, min(1.0, nx_p)) * aw
        sy = ay_bot - max(0.0, min(1.0, ny_p)) * ah
        out.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{rad*sc:.2f}" fill="{col}" opacity="0.82"/>')

    out.append(f'<text x="{px0+int(12*sc)}" y="{py0+int(17*sc)}" font-family="JetBrains Mono, monospace" font-size="{max(8,int(9.5*sc))}" font-weight="700" fill="{palette["accent"]}" letter-spacing="0.8">{title}</text>')
    out.append(f'<text x="{px0+int(12*sc)}" y="{py0+ph-int(8*sc)}" font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.0*sc))}" fill="{palette["text"]}" opacity="0.78">{subtitle}</text>')
    return "".join(out)


def build_hud_radar(px0, py0, pw, ph, sc, palette, values, title, subtitle):
    lines = subtitle.split(" // ")
    pw = _fit_hud_width(pw, sc, title, lines[:3], extra_right_px=96.0)
    rcx = px0 + pw - int(58 * sc)
    rcy = py0 + ph * 0.52
    rr = int(34 * sc)
    out = [
        f'<rect x="{px0}" y="{py0}" width="{pw}" height="{ph}" fill="{palette["bg_edge"]}" fill-opacity="0.84" stroke="{palette["frame"]}" stroke-width="{1.0*sc:.2f}"/>',
    ]
    for mult in (0.35, 0.70, 1.0):
        out.append(f'<circle cx="{rcx:.1f}" cy="{rcy:.1f}" r="{rr*mult:.1f}" fill="none" stroke="{palette["grid"]}" stroke-width="{0.65*sc:.2f}" stroke-dasharray="2,2"/>')
    n = max(3, len(values))
    max_v = max(values) if values and max(values) > 0 else 1.0
    poly_pts = []
    for i, v in enumerate(values):
        ang = (i / n) * math.pi * 2 - math.pi * 0.5
        norm = max(0.15, min(1.0, v / max_v))
        px = rcx + math.cos(ang) * rr * norm
        py = rcy + math.sin(ang) * rr * norm
        poly_pts.append(f"{px:.1f},{py:.1f}")
        out.append(f'<line x1="{rcx:.1f}" y1="{rcy:.1f}" x2="{rcx + math.cos(ang)*rr:.1f}" y2="{rcy + math.sin(ang)*rr:.1f}" stroke="{palette["grid"]}" stroke-width="{0.5*sc:.2f}" opacity="0.6"/>')
    out.append(f'<polygon points="{" ".join(poly_pts)}" fill="{palette["accent"]}" fill-opacity="0.28" stroke="{palette["accent"]}" stroke-width="{1.2*sc:.2f}"/>')
    out.append(f'<text x="{px0+int(12*sc)}" y="{py0+int(18*sc)}" font-family="JetBrains Mono, monospace" font-size="{max(8,int(9.5*sc))}" font-weight="700" fill="{palette["accent"]}" letter-spacing="0.8">{title}</text>')
    for idx_l, ln in enumerate(lines[:3]):
        out.append(f'<text x="{px0+int(12*sc)}" y="{py0+int((36 + idx_l*15)*sc)}" font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.0*sc))}" fill="{palette["text"]}" opacity="0.80">{ln}</text>')
    return "".join(out)


def solve_kepler(M, e, iters=8):
    E = M if e < 0.8 else math.pi
    for _ in range(iters):
        f = E - e * math.sin(E) - M
        fp = 1.0 - e * math.cos(E)
        E -= f / max(1e-8, fp)
    return E

