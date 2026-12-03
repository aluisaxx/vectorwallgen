"""VectorWallGen v15 engines: agent / PDE simulations and cinematic generative scenes.

Every simulation is vectorised with numpy when it is available (the installer pulls it in)
and falls back to a smaller pure-Python run otherwise, so nothing ever hard-fails.
All engines draw into CanvasComposer and tag layers with the live-HTML animation classes
(flow-stream, traffic-flow, pulse-node, orbit-body, wave-layer).
"""

import math
import random

from .composer import CanvasComposer
from .geometry import marching_squares, chain_segments, catmull_rom_svg, fbm_2d, value_noise_2d

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:  # pragma: no cover - exercised only on minimal installs
    np = None
    HAS_NUMPY = False


# ----------------------------------------------------------------------------- helpers

def _hex(c):
    h = c.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def mix(c1, c2, t):
    """Blend two #RRGGBB colours."""
    a, b = _hex(c1), _hex(c2)
    t = max(0.0, min(1.0, t))
    return "#%02X%02X%02X" % tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def ramp(stops, t):
    """Sample a multi-stop colour ramp at t in [0, 1]."""
    t = max(0.0, min(1.0, t))
    seg = t * (len(stops) - 1)
    i = min(len(stops) - 2, int(seg))
    return mix(stops[i], stops[i + 1], seg - i)


def is_dark(pal):
    r, g, b = _hex(pal["bg_center"])
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255.0 < 0.5


def _grid_to_list(grid):
    return grid.tolist() if HAS_NUMPY and hasattr(grid, "tolist") else grid


def iso_path(grid, x0, y0, w, h, level, closed_fill=True, smooth=True):
    """Marching-squares contour of `grid` (rows x cols) at `level`, mapped to the box (x0, y0, w, h).

    The grid is padded with a low border so every contour closes, which makes the
    returned path safe to fill with fill-rule="evenodd" to get clean nested bands.
    """
    rows = len(grid)
    cols = len(grid[0])
    if closed_fill:
        low = level - 1.0
        if HAS_NUMPY:
            g = np.pad(np.asarray(grid, dtype=np.float64), 1, mode="constant", constant_values=low)
        else:
            g = [[low] * (cols + 2)] + [[low] + list(r) + [low] for r in grid] + [[low] * (cols + 2)]
        cw, ch = w / (cols - 1), h / (rows - 1)
        segs = marching_squares(g, w + 2 * cw, h + 2 * ch, level)
        ox, oy = x0 - cw, y0 - ch
    else:
        segs = marching_squares(grid, w, h, level)
        ox, oy = x0, y0
    out = []
    for poly in chain_segments(segs):
        pts = [(px + ox, py + oy) for px, py in poly]
        closed = len(pts) > 3 and abs(pts[0][0] - pts[-1][0]) < 0.6 and abs(pts[0][1] - pts[-1][1]) < 0.6
        if closed:
            pts = pts[:-1]
        if len(pts) < 3:
            continue
        if smooth:
            out.append(catmull_rom_svg(pts, closed=closed))
        else:
            out.append("M " + " L ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in pts) + (" Z" if closed else ""))
    return " ".join(out)


def _box_blur(a, passes=1):
    for _ in range(passes):
        a = (a + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)
             + np.roll(np.roll(a, 1, 0), 1, 1) + np.roll(np.roll(a, -1, 0), -1, 1)
             + np.roll(np.roll(a, 1, 0), -1, 1) + np.roll(np.roll(a, -1, 0), 1, 1)) / 9.0
    return a


def _noise_grid(gw, gh, seed, scale=3.0, octaves=4):
    """FBM noise field (rows=gh, cols=gw) used by fallbacks and as a seed field."""
    return [[fbm_2d(i / gw * scale * (gw / gh), j / gh * scale, seed, octaves) for i in range(gw)] for j in range(gh)]


def _sim_dims(c, target_cols):
    aspect = c.cw / max(1.0, c.ch)
    cols = int(target_cols)
    rows = max(24, int(round(cols / max(0.3, aspect))))
    return cols, rows


# ----------------------------------------------------------------------------- 1. Physarum

def gen_physarum(W, H, seed, pal, out_svg):
    """Jones (2010) Physarum polycephalum transport network: agents sense, steer and deposit."""
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "PHYSARUM POLYCEPHALUM // TRANSPORT NETWORK",
                       "AGENT-BASED CHEMOTAXIS")
    sc = c.sc
    gw, gh = _sim_dims(c, 360 if HAS_NUMPY else 150)
    # parameters tuned for a dense, cellular transport network (Jones 2010 / Jenson 2019 regime)
    sensor_angle = rng.uniform(0.9, 1.1)
    sensor_dist = rng.uniform(5.0, 7.0) * gw / 360.0
    turn = rng.uniform(0.45, 0.6)
    layout = rng.choice(("uniform", "uniform", "clusters", "band"))

    if HAS_NUMPY:
        nrng = np.random.default_rng(seed)
        n = int(gw * gh * 0.4)
        if layout == "clusters":
            k = rng.randint(4, 8)
            cxs, cys = nrng.random(k) * gw, nrng.random(k) * gh
            pick = nrng.integers(0, k, n)
            x = (cxs[pick] + nrng.normal(0, gh * 0.12, n)) % gw
            y = (cys[pick] + nrng.normal(0, gh * 0.12, n)) % gh
        elif layout == "band":
            x = nrng.random(n) * gw
            y = (gh / 2 + nrng.normal(0, gh * 0.22, n)) % gh
        else:
            x, y = nrng.random(n) * gw, nrng.random(n) * gh
        hd = nrng.random(n) * 2 * np.pi
        trail = np.zeros((gh, gw))
        for _ in range(360):
            def sense(off):
                sx = ((x + np.cos(hd + off) * sensor_dist) % gw).astype(np.int32)
                sy = ((y + np.sin(hd + off) * sensor_dist) % gh).astype(np.int32)
                return trail[sy, sx]
            f, fl, fr = sense(0.0), sense(sensor_angle), sense(-sensor_angle)
            rnd = nrng.random(n)
            left = (fl > f) & (fl >= fr)
            right = (fr > f) & (fr > fl)
            both = (f < fl) & (f < fr)
            hd = np.where(both, hd + np.where(rnd < 0.5, turn, -turn),
                          np.where(left, hd + turn, np.where(right, hd - turn, hd)))
            x = (x + np.cos(hd)) % gw
            y = (y + np.sin(hd)) % gh
            trail += np.bincount(y.astype(np.int32) * gw + x.astype(np.int32), minlength=gw * gh).reshape(gh, gw)
            trail = (0.5 * trail + 0.5 * _box_blur(trail)) * 0.9
        field = _box_blur(trail, 1)
        field = np.log1p(field)
        field /= max(1e-9, float(field.max()))
        grid = field.tolist()
    else:
        grid = _noise_grid(gw, gh, seed, 6.0)
        grid = [[max(0.0, 1.0 - abs(v - 0.5) * 9.0) for v in row] for row in grid]

    stops = [pal["muted"], pal["secondary"], pal["accent"], pal["text"]]
    levels = [0.10, 0.20, 0.32, 0.46, 0.62, 0.80]
    for idx, lv in enumerate(levels):
        d = iso_path(grid, c.x0, c.y0, c.cw, c.ch, lv)
        if not d:
            continue
        t = idx / (len(levels) - 1)
        c.add(f'<path d="{d}" fill="{ramp(stops, t)}" fill-rule="evenodd" '
              f'opacity="{0.20 + 0.14 * idx:.2f}" stroke="{ramp(stops, min(1.0, t + 0.15))}" '
              f'stroke-width="{0.5 * sc:.2f}" stroke-opacity="0.5"/>')
    d_top = iso_path(grid, c.x0, c.y0, c.cw, c.ch, 0.40)
    if d_top:
        c.add(f'<path class="traffic-flow" d="{d_top}" fill="none" stroke="{pal["text"]}" '
              f'stroke-width="{1.1 * sc:.2f}" stroke-dasharray="{6 * sc:.1f},{40 * sc:.1f}" opacity="0.65"/>')
    # food sources / nodes at local maxima
    nodes = []
    cell_w, cell_h = c.cw / (len(grid[0]) - 1), c.ch / (len(grid) - 1)
    for _ in range(400):
        j, i = rng.randrange(1, len(grid) - 1), rng.randrange(1, len(grid[0]) - 1)
        v = grid[j][i]
        if v > 0.75 and all(v >= grid[j + dj][i + di] for dj in (-1, 0, 1) for di in (-1, 0, 1)):
            nodes.append((c.x0 + i * cell_w, c.y0 + j * cell_h))
    for (nx, ny) in nodes[:40]:
        c.add(f'<circle class="pulse-node" cx="{nx:.1f}" cy="{ny:.1f}" r="{3.2 * sc:.2f}" fill="{pal["accent"]}"/>')
    c.render(out_svg)


# ----------------------------------------------------------------------------- 2. Stable fluids

def _bilinear(field, xs, ys):
    gh, gw = field.shape
    xs = np.clip(xs, 0, gw - 1.001)
    ys = np.clip(ys, 0, gh - 1.001)
    x0 = xs.astype(np.int32)
    y0 = ys.astype(np.int32)
    fx, fy = xs - x0, ys - y0
    a = field[y0, x0]
    b = field[y0, x0 + 1]
    cc = field[y0 + 1, x0]
    d = field[y0 + 1, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (cc * (1 - fx) + d * fx) * fy


def _fluid_field(gw, gh, seed, rng):
    """Stam stable-fluids solver with vorticity confinement; returns (u, v) numpy arrays."""
    u = np.zeros((gh, gw))
    v = np.zeros((gh, gw))
    yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float64)
    forces = []
    for _ in range(rng.randint(4, 8)):
        ang = rng.uniform(0, 2 * math.pi)
        forces.append((rng.choice(("vortex", "vortex", "jet")),
                       rng.uniform(0.1, 0.9) * gw, rng.uniform(0.1, 0.9) * gh,
                       math.cos(ang), math.sin(ang), rng.uniform(0.15, 0.35) * rng.choice((-1, 1)),
                       rng.uniform(0.12, 0.22) * gh))
    eps = rng.uniform(0.6, 1.4)
    for step in range(70):
        if step < 50:
            for kind, jx, jy, dx, dy, s, rad in forces:
                w = np.exp(-((xx - jx) ** 2 + (yy - jy) ** 2) / (2 * rad * rad)) * s
                if kind == "vortex":  # tangential stirring force, zero net momentum
                    u += w * (-(yy - jy) / rad)
                    v += w * ((xx - jx) / rad)
                else:
                    u += w * dx
                    v += w * dy
        u -= u.mean()  # periodic domain: remove net drift so the flow stays turbulent, not a river
        v -= v.mean()
        # vorticity confinement keeps the swirls crisp
        curl = (np.roll(v, -1, 1) - np.roll(v, 1, 1) - np.roll(u, -1, 0) + np.roll(u, 1, 0)) * 0.5
        ac = np.abs(curl)
        gx = (np.roll(ac, -1, 1) - np.roll(ac, 1, 1)) * 0.5
        gy = (np.roll(ac, -1, 0) - np.roll(ac, 1, 0)) * 0.5
        mag = np.sqrt(gx * gx + gy * gy) + 1e-6
        u += eps * 0.1 * (gy / mag) * curl
        v -= eps * 0.1 * (gx / mag) * curl
        # semi-Lagrangian advection
        u, v = _bilinear(u, xx - u, yy - v), _bilinear(v, xx - u, yy - v)
        # pressure projection (Jacobi)
        div = (np.roll(u, -1, 1) - np.roll(u, 1, 1) + np.roll(v, -1, 0) - np.roll(v, 1, 0)) * 0.5
        p = np.zeros_like(u)
        for _ in range(24):
            p = (np.roll(p, 1, 0) + np.roll(p, -1, 0) + np.roll(p, 1, 1) + np.roll(p, -1, 1) - div) * 0.25
        u -= (np.roll(p, -1, 1) - np.roll(p, 1, 1)) * 0.5
        v -= (np.roll(p, -1, 0) - np.roll(p, 1, 0)) * 0.5
        # light viscosity: damps the checkerboard mode of the collocated grid
        u = 0.75 * u + 0.25 * _box_blur(u)
        v = 0.75 * v + 0.25 * _box_blur(v)
    return _box_blur(u, 1), _box_blur(v, 1)


def gen_fluid(W, H, seed, pal, out_svg):
    """Navier-Stokes stable fluids, visualised with evenly spaced tapered streamlines."""
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "STABLE FLUIDS // NAVIER-STOKES STREAMLINES",
                       "SEMI-LAGRANGIAN SOLVER + VORTICITY CONFINEMENT")
    sc = c.sc
    gw, gh = _sim_dims(c, 192)
    if HAS_NUMPY:
        u, v = _fluid_field(gw, gh, seed, rng)
        curl = (np.roll(v, -1, 1) - np.roll(v, 1, 1) - np.roll(u, -1, 0) + np.roll(u, 1, 0)) * 0.5
        speed = np.sqrt(u * u + v * v)
        smax = float(np.percentile(speed, 98)) + 1e-9
        cmax = float(np.percentile(np.abs(curl), 98)) + 1e-9

        def sample(px, py):
            gx, gy = np.array([px]), np.array([py])
            return (float(_bilinear(u, gx, gy)[0]), float(_bilinear(v, gx, gy)[0]),
                    float(_bilinear(speed, gx, gy)[0]) / smax, float(_bilinear(curl, gx, gy)[0]) / cmax)
    else:
        def sample(px, py):
            e = 0.02
            nx, ny = px / gw * 3.0, py / gh * 3.0 * gh / gw
            a = (fbm_2d(nx, ny + e, seed) - fbm_2d(nx, ny - e, seed)) / (2 * e)
            b = -(fbm_2d(nx + e, ny, seed) - fbm_2d(nx - e, ny, seed)) / (2 * e)
            return a, b, min(1.0, math.hypot(a, b) / 2.0), a - b

    sx, sy = c.cw / (gw - 1), c.ch / (gh - 1)
    dsep = 3.0 * gw / 192.0
    occ_cell = dsep * 0.5
    occ = {}

    def occupied(px, py, rad):
        ci, cj = int(px / occ_cell), int(py / occ_cell)
        r = int(math.ceil(rad / occ_cell))
        for dj in range(-r, r + 1):
            for di in range(-r, r + 1):
                for (ox, oy) in occ.get((ci + di, cj + dj), ()):
                    if (ox - px) ** 2 + (oy - py) ** 2 < rad * rad:
                        return True
        return False

    def trace(px, py, sign):
        pts = []
        for _ in range(260):
            a, b, spd, _ = sample(px, py)
            m = math.hypot(a, b)
            if m < 1e-5:
                break
            h = 0.6 * sign / m
            a2, b2, _, _ = sample(px + a * h * 0.5, py + b * h * 0.5)
            m2 = math.hypot(a2, b2) + 1e-9
            px, py = px + a2 / m2 * 0.6 * sign, py + b2 / m2 * 0.6 * sign
            if not (0 <= px < gw - 1 and 0 <= py < gh - 1) or occupied(px, py, dsep * 0.48):
                break
            pts.append((px, py, spd))
        return pts

    lines = []
    seeds = [(rng.uniform(1, gw - 2), rng.uniform(1, gh - 2)) for _ in range(int(gw * gh / (dsep * dsep) * 2.2))]
    for (px, py) in seeds:
        if occupied(px, py, dsep):
            continue
        back = trace(px, py, -1.0)
        fwd = trace(px, py, 1.0)
        line = list(reversed(back)) + [(px, py, sample(px, py)[2])] + fwd
        if len(line) < 12:
            continue
        for (qx, qy, _) in line:
            occ.setdefault((int(qx / occ_cell), int(qy / occ_cell)), []).append((qx, qy))
        lines.append(line)

    stops_a = [pal["muted"], pal["secondary"], pal["text"]]
    stops_b = [pal["muted"], pal["accent"], pal["text"]]
    flow = []
    for idx, line in enumerate(lines):
        pts = [(c.x0 + qx * sx, c.y0 + qy * sy) for (qx, qy, _) in line[::2]]
        if len(pts) < 3:
            continue
        spd = sum(s for (_, _, s) in line) / len(line)
        vort = sample(line[len(line) // 2][0], line[len(line) // 2][1])[3]
        col = ramp(stops_b if vort > 0 else stops_a, min(1.0, 0.25 + spd * 0.9))
        sw = (0.6 + 2.2 * min(1.0, spd)) * sc
        d = catmull_rom_svg(pts)
        c.add(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{sw:.2f}" stroke-linecap="round" '
              f'opacity="{0.45 + 0.5 * min(1.0, spd):.2f}"/>')
        if idx % 3 == 0 and spd > 0.35:
            flow.append(d)
    if flow:
        c.add(f'<path class="flow-stream" d="{" ".join(flow)}" fill="none" stroke="{pal["text"]}" '
              f'stroke-width="{1.4 * sc:.2f}" stroke-dasharray="{3 * sc:.1f},{60 * sc:.1f}" stroke-linecap="round" opacity="0.8"/>')
    c.render(out_svg)


# ----------------------------------------------------------------------------- 3. Spiral galaxy

def gen_galaxy(W, H, seed, pal, out_svg):
    """Grand-design spiral galaxy: logarithmic arms (density wave), dust lanes, HII regions, bulge."""
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "fullbleed", "SPIRAL GALAXY // LOGARITHMIC DENSITY WAVE", "")
    sc = c.sc
    cx, cy = W * 0.5, H * 0.5
    R = min(W, H) * 0.47
    arms = rng.choice((2, 2, 3, 4))
    pitch = rng.uniform(0.22, 0.38)            # tan of pitch angle
    wind = rng.choice((-1, 1))
    incl = rng.uniform(0.42, 0.78)              # cos(inclination)
    pa = rng.uniform(-0.7, 0.7)                 # position angle on the sky
    cos_pa, sin_pa = math.cos(pa), math.sin(pa)
    star_scale = max(0.6, sc)

    c.defs.append(
        f'<radialGradient id="galCore"><stop offset="0%" stop-color="{mix(pal["text"], "#FFFFFF", 0.4)}" stop-opacity="1"/>'
        f'<stop offset="12%" stop-color="{mix(pal["accent"], pal["text"], 0.65)}" stop-opacity="0.75"/>'
        f'<stop offset="45%" stop-color="{pal["accent"]}" stop-opacity="0.18"/>'
        f'<stop offset="100%" stop-color="{pal["accent"]}" stop-opacity="0"/></radialGradient>')
    c.defs.append(
        f'<radialGradient id="galDisc"><stop offset="0%" stop-color="{pal["secondary"]}" stop-opacity="0.28"/>'
        f'<stop offset="60%" stop-color="{pal["secondary"]}" stop-opacity="0.08"/>'
        f'<stop offset="100%" stop-color="{pal["secondary"]}" stop-opacity="0"/></radialGradient>')
    c.defs.append(f'<filter id="galNeb" x="-30%" y="-30%" width="160%" height="160%">'
                  f'<feGaussianBlur stdDeviation="{9 * sc:.2f}"/></filter>')
    c.defs.append(f'<filter id="galSoft" x="-30%" y="-30%" width="160%" height="160%">'
                  f'<feGaussianBlur stdDeviation="{2.2 * sc:.2f}"/></filter>')

    bg = []
    for _ in range(int(1100 * (W * H) / (2560 * 1440))):
        bg.append(f'<circle cx="{rng.uniform(0, W):.1f}" cy="{rng.uniform(0, H):.1f}" '
                  f'r="{rng.uniform(0.35, 1.3) * star_scale:.2f}"/>')
    c.add(f'<g fill="{pal["text"]}" opacity="0.55">{"".join(bg)}</g>')

    def sky(x, y):
        y *= incl
        return cx + x * cos_pa - y * sin_pa, cy + x * sin_pa + y * cos_pa

    def arm_point(r, arm_idx, spread):
        theta = arm_idx * 2 * math.pi / arms + wind * math.log(max(r, R * 0.02) / (R * 0.05)) / pitch
        theta += rng.gauss(0, spread)
        rr = r * (1 + rng.gauss(0, 0.03))
        return sky(rr * math.cos(theta), rr * math.sin(theta)), theta

    lay = {"neb": [], "blue": [], "arm": [], "disc": [], "dust": [], "hii": [], "bulge": []}
    # arm stars + nebulosity
    for _ in range(7000):
        r = R * (0.1 + 0.9 * rng.random() ** 0.85)
        k = rng.randrange(arms)
        spread = 0.18 + 0.25 * (r / R)
        (x, y), _ = arm_point(r, k, spread * 0.6)
        s = rng.uniform(0.4, 1.4) * star_scale
        (lay["blue"] if rng.random() < 0.55 else lay["arm"]).append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{s:.2f}"/>')
        if rng.random() < 0.12:
            lay["neb"].append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{s * 9:.1f}"/>')
        if r > R * 0.2 and rng.random() < 0.018:
            lay["hii"].append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{s * 2.4:.2f}"/>')
    # dust lanes trail the arms on the inner (concave) side
    for _ in range(1800):
        r = R * (0.14 + 0.7 * rng.random())
        k = rng.randrange(arms)
        (x, y), _ = arm_point(r * 0.93, k, 0.05)
        lay["dust"].append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rng.uniform(2, 5) * sc:.1f}"/>')
    # smooth old-disc population and bulge
    for _ in range(3500):
        r = rng.expovariate(1.0 / (R * 0.3))
        if r > R * 1.05:
            continue
        th = rng.uniform(0, 2 * math.pi)
        x, y = sky(r * math.cos(th), r * math.sin(th))
        lay["disc"].append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rng.uniform(0.3, 0.9) * star_scale:.2f}"/>')
    for _ in range(2200):
        r = abs(rng.gauss(0, R * 0.08))
        th = rng.uniform(0, 2 * math.pi)
        x, y = sky(r * math.cos(th), r * math.sin(th) / max(0.6, incl))
        lay["bulge"].append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rng.uniform(0.4, 1.1) * star_scale:.2f}"/>')

    g = [f'<g class="orbit-body" data-cx="{cx:.1f}" data-cy="{cy:.1f}" data-period="900">']
    g.append(f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{R * 1.1:.1f}" ry="{R * 1.1 * incl:.1f}" '
             f'transform="rotate({math.degrees(pa):.2f} {cx:.1f} {cy:.1f})" fill="url(#galDisc)"/>')
    g.append(f'<g fill="{pal["secondary"]}" opacity="0.10" filter="url(#galNeb)">{"".join(lay["neb"])}</g>')
    g.append(f'<g fill="{mix(pal["text"], pal["accent"], 0.3)}" opacity="0.45">{"".join(lay["disc"])}</g>')
    g.append(f'<g fill="{mix(pal["secondary"], pal["text"], 0.35)}" opacity="0.85">{"".join(lay["blue"])}</g>')
    g.append(f'<g fill="{mix(pal["accent"], pal["text"], 0.55)}" opacity="0.8">{"".join(lay["arm"])}</g>')
    g.append(f'<g fill="{mix(pal["bg_edge"], "#000000", 0.3)}" opacity="0.38" filter="url(#galSoft)">{"".join(lay["dust"])}</g>')
    g.append(f'<g class="pulse-node" fill="{mix(pal["accent"], "#FF4F8B", 0.35)}" opacity="0.9" filter="url(#galSoft)">{"".join(lay["hii"])}</g>')
    g.append(f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{R * 0.36:.1f}" ry="{R * 0.36 * (0.6 + incl * 0.4):.1f}" '
             f'transform="rotate({math.degrees(pa):.2f} {cx:.1f} {cy:.1f})" fill="url(#galCore)"/>')
    g.append(f'<g fill="{mix(pal["text"], "#FFF1C1", 0.4)}" opacity="0.9">{"".join(lay["bulge"])}</g>')
    g.append("</g>")
    c.add("".join(g))
    c.render(out_svg)


# ----------------------------------------------------------------------------- 4. Aurora

def gen_aurora(W, H, seed, pal, out_svg):
    """Aurora borealis: folded curtains of rays (557 nm green base, 630 nm red tops) over mountains and a lake."""
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "fullbleed", "AURORA BOREALIS // KP-INDEX 7", "")
    sc = c.sc
    dark = is_dark(pal)
    horizon = H * rng.uniform(0.70, 0.76)
    night = mix(pal["bg_edge"], "#000000", 0.45) if dark else mix(pal["bg_edge"], pal["ink"], 0.75)
    low = mix(pal["bg_center"], pal["secondary"], 0.18) if dark else mix(pal["bg_center"], pal["ink"], 0.45)
    green = mix(pal["secondary"], "#5CFFB0", 0.35)
    red = mix(pal["accent"], "#C03DFF", 0.25)
    c.defs.append(
        f'<linearGradient id="auSky" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{night}"/><stop offset="100%" stop-color="{low}"/></linearGradient>')
    c.defs.append(f'<filter id="auGlow" x="-10%" y="-30%" width="120%" height="160%">'
                  f'<feGaussianBlur stdDeviation="{14 * sc:.2f} {26 * sc:.2f}"/></filter>')
    c.defs.append(f'<filter id="auRays" x="-5%" y="-10%" width="110%" height="120%">'
                  f'<feGaussianBlur stdDeviation="{1.2 * sc:.2f} {5 * sc:.2f}"/></filter>')
    c.defs.append(f'<filter id="auMirror"><feGaussianBlur stdDeviation="{3 * sc:.2f} {9 * sc:.2f}"/></filter>')
    c.defs.append(f'<clipPath id="auSkyClip"><rect x="0" y="0" width="{W}" height="{horizon:.1f}"/></clipPath>')
    c.add(f'<rect width="{W}" height="{H}" fill="url(#auSky)"/>')

    stars = []
    for _ in range(int(900 * W * H / (2560 * 1440))):
        x, y = rng.uniform(0, W), rng.uniform(0, horizon) ** 1.0
        stars.append(f'<circle cx="{x:.1f}" cy="{y * 0.9:.1f}" r="{rng.uniform(0.3, 1.4) * max(0.6, sc):.2f}"/>')
    half = len(stars) // 2
    c.add(f'<g fill="{pal["text"]}" opacity="0.7">{"".join(stars[:half])}</g>')
    c.add(f'<g class="pulse-node" fill="{pal["text"]}" opacity="0.9">{"".join(stars[half:])}</g>')

    curtains = []
    n_curt = rng.randint(2, 3)
    for k in range(n_curt):
        base = H * rng.uniform(0.30, 0.52)
        fold_amp = H * rng.uniform(0.04, 0.10)
        fold_f = rng.uniform(1.0, 2.2)
        hmax = H * rng.uniform(0.22, 0.36)
        ns = seed + 97 * k
        g_id = f"auG{k}"
        c.defs.append(
            f'<linearGradient id="{g_id}" gradientUnits="userSpaceOnUse" x1="0" y1="{base + fold_amp:.1f}" '
            f'x2="0" y2="{base - fold_amp - hmax:.1f}">'
            f'<stop offset="0%" stop-color="{green}" stop-opacity="0"/>'
            f'<stop offset="7%" stop-color="{mix(green, "#FFFFFF", 0.35)}" stop-opacity="0.95"/>'
            f'<stop offset="40%" stop-color="{green}" stop-opacity="0.55"/>'
            f'<stop offset="75%" stop-color="{red}" stop-opacity="0.25"/>'
            f'<stop offset="100%" stop-color="{red}" stop-opacity="0"/></linearGradient>')
        rays, glow_pts = [], []
        step = max(1.6, 2.6 * sc)
        x = -20.0
        while x < W + 20:
            u = x / W
            yb = (base + math.sin(u * math.pi * fold_f * 2 + k * 1.7) * fold_amp
                  + (fbm_2d(u * 3.0, k * 2.3, ns, 3) - 0.5) * fold_amp * 2.0)
            inten = fbm_2d(u * 5.0, k * 1.1 + 4, ns + 5, 3)
            inten = max(0.0, min(1.0, (inten - 0.28) * 2.2))
            inten = inten * inten * (3 - 2 * inten)  # smoothstep: soft curtain edges
            if inten > 0.03:
                h = hmax * (0.45 + 0.55 * inten) * (0.85 + 0.3 * value_noise_2d(u * 18, k, ns + 9))
                flick = 0.35 + 0.65 * rng.random() ** 2
                rays.append(f'<line x1="{x:.1f}" y1="{yb:.1f}" x2="{x:.1f}" y2="{yb - h:.1f}" '
                            f'stroke-opacity="{inten * flick:.2f}"/>')
            glow_pts.append((x, yb, inten))
            x += step
        top = " ".join(f"{gx:.1f},{gy - hmax * (0.15 + 0.45 * gi):.1f}" for gx, gy, gi in glow_pts[::6])
        bot = " ".join(f"{gx:.1f},{gy + fold_amp * 0.2:.1f}" for gx, gy, gi in reversed(glow_pts[::6]))
        curtains.append(
            f'<g class="wave-layer" data-amp="{10 * sc:.1f}" data-speed="{rng.uniform(18, 30):.1f}">'
            f'<polygon points="{top} {bot}" fill="url(#{g_id})" opacity="0.55" filter="url(#auGlow)"/>'
            f'<g stroke="url(#{g_id})" stroke-width="{step * 0.55:.2f}" filter="url(#auRays)">{"".join(rays)}</g></g>')
    c.add(f'<g clip-path="url(#auSkyClip)">{"".join(curtains)}</g>')

    # lake with blurred reflection
    lake = mix(night, low, 0.35)
    c.add(f'<rect x="0" y="{horizon:.1f}" width="{W}" height="{H - horizon:.1f}" fill="{lake}"/>')
    c.add(f'<g opacity="0.33" filter="url(#auMirror)" transform="translate(0,{2 * horizon:.1f}) scale(1,-1)">{"".join(curtains)}</g>')
    ripples = []
    for i in range(60):
        y = horizon + (H - horizon) * ((i + 1) / 61) ** 1.5
        x0 = rng.uniform(-W * 0.1, W * 0.8)
        ripples.append(f"M {x0:.1f},{y:.1f} L {x0 + rng.uniform(W * 0.05, W * 0.35):.1f},{y:.1f}")
    c.add(f'<path class="flow-stream" d="{" ".join(ripples)}" stroke="{pal["text"]}" stroke-width="{0.8 * sc:.2f}" '
          f'stroke-dasharray="{50 * sc:.1f},{30 * sc:.1f}" opacity="0.14"/>')

    # mountain silhouettes with atmospheric perspective (back = lighter, front = darkest)
    for layer in range(3):
        depth = layer / 2.0
        peak = H * (0.13 - 0.035 * layer)
        pts = [(-5.0, horizon + 2)]
        n = 640
        for i in range(n + 1):
            u = i / n
            ridge = 0.0
            amp, freq = 1.0, 2.0 + layer
            for o in range(4):
                nv = value_noise_2d(u * freq, layer * 13.7 + o * 3.1, seed + 41 * layer)
                ridge += amp * (1 - abs(nv * 2 - 1)) ** 2
                amp *= 0.5
                freq *= 2.1
            env = 0.35 + 0.65 * fbm_2d(u * 1.3, layer * 5.0, seed + 7 * layer, 2)
            pts.append((u * W, horizon - peak * ridge / 1.6 * env))
        pts.append((W + 5.0, horizon + 2))
        col = mix(mix(low, night, 0.55), mix(night, "#000000", 0.35) if dark else pal["ink"], 0.15 + depth * 0.75)
        c.add(f'<polygon points="{" ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in pts)}" fill="{col}"/>')
        # mirrored silhouette in the lake
        mirror = " ".join(f"{p[0]:.1f},{2 * horizon - p[1]:.1f}" for p in pts)
        c.add(f'<polygon points="{mirror}" fill="{col}" opacity="{0.55 + 0.2 * depth:.2f}"/>')
    c.add(f'<line x1="0" y1="{horizon:.1f}" x2="{W}" y2="{horizon:.1f}" stroke="{green}" '
          f'stroke-width="{1.0 * sc:.2f}" opacity="0.25"/>')
    c.render(out_svg)


# ----------------------------------------------------------------------------- 5. Multiscale Truchet

def gen_truchet(W, H, seed, pal, out_svg):
    """Multi-scale Truchet tiling (quadtree subdivision) with banded quarter-circle arcs."""
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "MULTISCALE TRUCHET // QUADTREE ARC TILING",
                       "SMITH TILES 1704 / CARLSON 2018")
    sc = c.sc
    base = c.ch / rng.choice((3, 4, 5))
    tiles = []

    def split(x, y, s, depth):
        if depth < 3 and s > 40 * sc and rng.random() < (0.55 if depth == 0 else 0.4):
            h = s / 2
            for dx, dy in ((0, 0), (h, 0), (0, h), (h, h)):
                split(x + dx, y + dy, h, depth + 1)
        else:
            tiles.append((x, y, s, depth))

    y = c.y0
    while y < c.y0 + c.ch:
        x = c.x0
        while x < c.x0 + c.cw:
            split(x, y, base, 0)
            x += base
        y += base

    cols = [pal["accent"], pal["secondary"], pal["text"], pal["muted"]]
    bands = {d: [] for d in range(4)}
    flows = []
    for (x, y, s, depth) in tiles:
        r = s / 2
        if rng.random() < 0.5:
            d = (f"M {x + r:.1f},{y:.1f} A {r:.1f},{r:.1f} 0 0 1 {x:.1f},{y + r:.1f} "
                 f"M {x + s:.1f},{y + r:.1f} A {r:.1f},{r:.1f} 0 0 0 {x + r:.1f},{y + s:.1f}")
        else:
            d = (f"M {x + r:.1f},{y:.1f} A {r:.1f},{r:.1f} 0 0 0 {x + s:.1f},{y + r:.1f} "
                 f"M {x:.1f},{y + r:.1f} A {r:.1f},{r:.1f} 0 0 1 {x + r:.1f},{y + s:.1f}")
        bands[depth].append((d, s))
        if rng.random() < 0.25:
            flows.append(d)

    for depth in range(4):
        if not bands[depth]:
            continue
        s = bands[depth][0][1]
        d_all = " ".join(d for d, _ in bands[depth])
        col = cols[depth % len(cols)]
        c.add(f'<path d="{d_all}" fill="none" stroke="{pal["bg_edge"]}" stroke-width="{s * 0.36:.1f}" stroke-linecap="butt"/>')
        c.add(f'<path d="{d_all}" fill="none" stroke="{col}" stroke-width="{s * 0.30:.1f}" stroke-linecap="butt" opacity="0.92"/>')
        c.add(f'<path d="{d_all}" fill="none" stroke="{pal["bg_center"]}" stroke-width="{s * 0.10:.1f}" stroke-linecap="butt" opacity="0.85"/>')
    if flows:
        c.add(f'<path class="traffic-flow" d="{" ".join(flows)}" fill="none" stroke="{pal["text"]}" '
              f'stroke-width="{1.4 * sc:.2f}" stroke-dasharray="{4 * sc:.1f},{28 * sc:.1f}" opacity="0.7"/>')
    c.render(out_svg)


# ----------------------------------------------------------------------------- 6. Circle packing

def gen_circle_pack(W, H, seed, pal, out_svg):
    """Noise-driven random circle packing with concentric ring ornaments."""
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "CIRCLE PACKING // NOISE-WEIGHTED APOLLONIAN FILL",
                       "SPATIAL-HASH NEAREST NEIGHBOUR")
    sc = c.sc
    rmin, rmax = 3.0 * sc, min(c.cw, c.ch) * rng.uniform(0.10, 0.16)
    cell = rmax * 2
    grid = {}
    circles = []
    pad = 2.2 * sc
    cell_arrays = {}   # numpy copies of crowded cells, rebuilt when a circle is added

    def max_radius(x, y):
        best = min(x - c.x0, c.x0 + c.cw - x, y - c.y0, c.y0 + c.ch - y, rmax)
        ci, cj = int(x / cell), int(y / cell)
        for dj in (-1, 0, 1):
            for di in (-1, 0, 1):
                cell_items = grid.get((ci + di, cj + dj))
                if not cell_items:
                    continue
                if HAS_NUMPY and len(cell_items) > 24:
                    arr = cell_arrays.get((ci + di, cj + dj))
                    if arr is None or len(arr) != len(cell_items):
                        arr = cell_arrays[(ci + di, cj + dj)] = np.array(cell_items)
                    best = min(best, float((np.hypot(arr[:, 0] - x, arr[:, 1] - y) - arr[:, 2]).min()) - pad)
                else:
                    for (ox, oy, orr) in cell_items:
                        best = min(best, math.hypot(ox - x, oy - y) - orr - pad)
                if best < rmin:
                    return best
        return best

    attempts = 26000
    for k in range(attempts):
        x = rng.uniform(c.x0, c.x0 + c.cw)
        y = rng.uniform(c.y0, c.y0 + c.ch)
        r = max_radius(x, y)
        if r < rmin:   # rejected before the (costly) noise lookup; same result, same RNG stream
            continue
        n = fbm_2d(x / c.cw * 2.2, y / c.ch * 2.2, seed, 3)
        cap = rmin + (rmax - rmin) * max(0.05, n - 0.25) ** 1.4 * (1.0 - k / attempts * 0.7)
        r = min(r, cap)
        if r < rmin:
            continue
        circles.append((x, y, r, n))
        grid.setdefault((int(x / cell), int(y / cell)), []).append((x, y, r))

    stops = [pal["muted"], pal["secondary"], pal["accent"], pal["text"]]
    fills, rings, pulses = [], [], []
    for (x, y, r, n) in circles:
        col = ramp(stops, (n - 0.2) * 1.6)
        style = rng.random()
        if style < 0.35:
            fills.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{col}"/>')
        else:
            k = max(1, int(r / (6 * sc)))
            for i in range(k):
                rr = r * (1 - i / k)
                rings.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rr:.1f}" stroke="{col}"/>')
        if r > rmax * 0.55 and rng.random() < 0.5:
            pulses.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * 0.18:.1f}" fill="{pal["accent"]}"/>')
    c.add(f'<g opacity="0.88">{"".join(fills)}</g>')
    c.add(f'<g fill="none" stroke-width="{1.1 * sc:.2f}" opacity="0.85">{"".join(rings)}</g>')
    if pulses:
        c.add(f'<g class="pulse-node">{"".join(pulses)}</g>')
    c.render(out_svg)


# ----------------------------------------------------------------------------- 7. Dunes

def _werner_dunes(n, seed, steps=700, hop=3, p_sand=0.6, p_bare=0.4, sand=3.0):
    """Werner (1995) sand-slab model on a periodic n x n bed, wind along +x.

    Slabs are eroded, saltate `hop` cells downwind and settle with a probability that is higher
    on sand than on bare ground; lee-side shadow zones trap every slab, and avalanching keeps
    slopes below the angle of repose. Transverse dunes self-organise and coarsen over time.
    """
    r = np.random.default_rng(seed)
    h = (np.full((n, n), sand) + (r.random((n, n)) < 0.5)).astype(np.int32)
    t = 0.6
    for _ in range(steps):
        sh = np.roll(h, 1, 1) - t
        for _k in range(12):
            sh = np.maximum(sh, np.roll(sh, 1, 1) - t)
        shadow = sh > h
        ys, xs = np.nonzero((r.random((n, n)) < 0.12) & (h > 0) & ~shadow)
        h[ys, xs] -= 1
        for _hop in range(30):
            if not len(xs):
                break
            xs = (xs + hop) % n
            dep = shadow[ys, xs] | (r.random(len(xs)) < np.where(h[ys, xs] > 0, p_sand, p_bare))
            np.add.at(h, (ys[dep], xs[dep]), 1)
            xs, ys = xs[~dep], ys[~dep]
        if len(xs):
            np.add.at(h, (ys, xs), 1)
        for _a in range(3):
            for ax, sgn in ((1, 1), (1, -1), (0, 1), (0, -1)):
                d = (h - np.roll(h, sgn, ax)) > 2
                h -= d
                h += np.roll(d, -sgn, ax)
    return h.astype(np.float64)


def gen_dunes(W, H, seed, pal, out_svg):
    """Aeolian dune field grown by the Werner sand-slab simulation (saltation, shadow zones, avalanches)."""
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "lab", "AEOLIAN DUNE FIELD // WERNER SAND-SLAB SIMULATION",
                       "SALTATION + LEE SHADOW + AVALANCHE @ 34°")
    sc = c.sc
    gw, gh = _sim_dims(c, 300 if HAS_NUMPY else 150)
    wind = rng.uniform(-0.5, 0.5)
    wx, wy = math.cos(wind), math.sin(wind)

    if HAS_NUMPY:
        n = 200
        bed = _werner_dunes(n, seed, steps=rng.randint(480, 640), sand=rng.uniform(2.5, 4.0))
        bed = _box_blur(bed, 1)
        # sample the periodic bed rotated into the wind direction
        zoom = n / (gw * rng.uniform(0.75, 1.0))
        jj, ii = np.mgrid[0:gh, 0:gw].astype(np.float64)
        u = (ii * wx + jj * wy) * zoom
        v = (-ii * wy + jj * wx) * zoom
        x0, y0 = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64)
        fx, fy = u - x0, v - y0
        x0, y0 = x0 % n, y0 % n
        x1, y1 = (x0 + 1) % n, (y0 + 1) % n
        grid = ((bed[y0, x0] * (1 - fx) + bed[y0, x1] * fx) * (1 - fy)
                + (bed[y1, x0] * (1 - fx) + bed[y1, x1] * fx) * fy)
        grid = (grid - grid.min()) / (grid.max() - grid.min() + 1e-9)
        grid = grid.tolist()
    else:
        wl = rng.uniform(5.0, 9.0)

        def height(i, j):
            u, v = i / gw * (gw / gh), j / gh
            nz = fbm_2d(u * 2.5, v * 2.5, seed, 4)
            phase = (((u * wx + v * wy) * wl * math.pi * 2 + nz * 6.0) / (2 * math.pi)) % 1.0
            saw = phase / 0.72 if phase < 0.72 else (1.0 - phase) / 0.28
            return saw * 0.8 + nz * 0.35
        grid = [[height(i, j) for i in range(gw)] for j in range(gh)]
        lo = min(min(r) for r in grid)
        hi = max(max(r) for r in grid)
        grid = [[(v - lo) / (hi - lo + 1e-9) for v in r] for r in grid]

    dark = is_dark(pal)
    stops = ([pal["bg_edge"], pal["muted"], pal["secondary"], pal["accent"], pal["text"]] if dark
             else [pal["bg_edge"], pal["contour_minor"], pal["secondary"], pal["accent"]])
    n_lv = 14
    for k in range(1, n_lv):
        lv = k / n_lv
        d = iso_path(grid, c.x0, c.y0, c.cw, c.ch, lv)
        if d:
            c.add(f'<path d="{d}" fill="{ramp(stops, lv)}" fill-rule="evenodd" opacity="0.30" '
                  f'stroke="{ramp(stops, min(1, lv + 0.1))}" stroke-width="{0.7 * sc:.2f}" stroke-opacity="0.65"/>')
    crest = iso_path(grid, c.x0, c.y0, c.cw, c.ch, 0.80, closed_fill=False)
    if crest:
        c.add(f'<path class="traffic-flow" d="{crest}" fill="none" stroke="{pal["text"]}" stroke-width="{1.3 * sc:.2f}" '
              f'stroke-dasharray="{14 * sc:.1f},{30 * sc:.1f}" opacity="0.75"/>')
    # wind rose arrow
    ax, ay = c.x0 + c.cw - 90 * sc, c.y0 + 90 * sc
    c.add(f'<g stroke="{pal["accent"]}" stroke-width="{1.6 * sc:.2f}" fill="none">'
          f'<circle cx="{ax:.1f}" cy="{ay:.1f}" r="{38 * sc:.1f}" opacity="0.5"/>'
          f'<path d="M {ax - wx * 30 * sc:.1f},{ay - wy * 30 * sc:.1f} L {ax + wx * 30 * sc:.1f},{ay + wy * 30 * sc:.1f}"/>'
          f'<circle cx="{ax + wx * 30 * sc:.1f}" cy="{ay + wy * 30 * sc:.1f}" r="{4 * sc:.1f}" fill="{pal["accent"]}"/></g>')
    c.render(out_svg)


# ----------------------------------------------------------------------------- 8. Electric field lines

def gen_field_lines(W, H, seed, pal, out_svg):
    """Electrostatic field of point charges: RK4 field lines plus equipotential contours."""
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "lab", "ELECTROSTATIC FIELD // COULOMB LINES OF FORCE",
                       "RK4 FIELD TRACING + EQUIPOTENTIALS")
    sc = c.sc
    k = rng.randint(4, 8)
    charges = []
    for i in range(k):
        q = rng.choice((1, 1, 2, 3)) * (1 if i % 2 == 0 else -1)
        charges.append((rng.uniform(c.x0 + c.cw * 0.12, c.x0 + c.cw * 0.88),
                        rng.uniform(c.y0 + c.ch * 0.12, c.y0 + c.ch * 0.88), q))
    soft = 4.0 * sc

    def field(x, y):
        ex = ey = 0.0
        for (qx, qy, q) in charges:
            dx, dy = x - qx, y - qy
            r2 = dx * dx + dy * dy + soft
            inv = q / (r2 * math.sqrt(r2))
            ex += dx * inv
            ey += dy * inv
        return ex, ey

    step = 3.0 * sc
    pos_lines, neg_lines = [], []
    for (qx, qy, q) in charges:
        n_lines = 10 * abs(q)
        sign = 1.0 if q > 0 else -1.0
        for li in range(n_lines):
            a = (li + 0.5) / n_lines * 2 * math.pi
            x, y = qx + math.cos(a) * 8 * sc, qy + math.sin(a) * 8 * sc
            pts = [(x, y)]
            for it in range(1400):
                def dirn(px, py):
                    ex, ey = field(px, py)
                    m = math.hypot(ex, ey) + 1e-12
                    return sign * ex / m, sign * ey / m
                k1 = dirn(x, y)
                k2 = dirn(x + k1[0] * step * 0.5, y + k1[1] * step * 0.5)
                k3 = dirn(x + k2[0] * step * 0.5, y + k2[1] * step * 0.5)
                k4 = dirn(x + k3[0] * step, y + k3[1] * step)
                x += (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]) / 6 * step
                y += (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]) / 6 * step
                if it % 3 == 2:
                    pts.append((x, y))
                if not (c.x0 - 40 * sc < x < c.x0 + c.cw + 40 * sc and c.y0 - 40 * sc < y < c.y0 + c.ch + 40 * sc):
                    break
                if any((x - ox) ** 2 + (y - oy) ** 2 < (7 * sc) ** 2 and oq * q < 0 for (ox, oy, oq) in charges):
                    pts.append((x, y))
                    break
            if len(pts) > 3:
                (pos_lines if q > 0 else neg_lines).append(catmull_rom_svg(pts))

    # equipotentials
    gw, gh = _sim_dims(c, 220 if HAS_NUMPY else 120)
    if HAS_NUMPY:
        jj, ii = np.mgrid[0:gh, 0:gw].astype(np.float64)
        X = c.x0 + ii / (gw - 1) * c.cw
        Y = c.y0 + jj / (gh - 1) * c.ch
        V = np.zeros_like(X)
        for (qx, qy, q) in charges:
            V += q / np.sqrt((X - qx) ** 2 + (Y - qy) ** 2 + (12 * sc) ** 2)
        V = np.tanh(V * 60 * sc).tolist()
    else:
        V = []
        for j in range(gh):
            row = []
            for i in range(gw):
                X = c.x0 + i / (gw - 1) * c.cw
                Y = c.y0 + j / (gh - 1) * c.ch
                v = sum(q / math.sqrt((X - qx) ** 2 + (Y - qy) ** 2 + (12 * sc) ** 2) for (qx, qy, q) in charges)
                row.append(math.tanh(v * 60 * sc))
            V.append(row)
    eq = []
    for lv in (-0.85, -0.6, -0.35, -0.12, 0.12, 0.35, 0.6, 0.85):
        d = iso_path(V, c.x0, c.y0, c.cw, c.ch, lv, closed_fill=False)
        if d:
            eq.append(d)
    if eq:
        c.add(f'<path d="{" ".join(eq)}" fill="none" stroke="{pal["muted"]}" stroke-width="{0.9 * sc:.2f}" '
              f'stroke-dasharray="{5 * sc:.1f},{5 * sc:.1f}" opacity="0.55"/>')
    if pos_lines:
        c.add(f'<path d="{" ".join(pos_lines)}" fill="none" stroke="{pal["accent"]}" stroke-width="{1.2 * sc:.2f}" opacity="0.8"/>')
        c.add(f'<path class="flow-stream" d="{" ".join(pos_lines)}" fill="none" stroke="{pal["text"]}" '
              f'stroke-width="{1.6 * sc:.2f}" stroke-dasharray="{2 * sc:.1f},{46 * sc:.1f}" stroke-linecap="round" opacity="0.8"/>')
    if neg_lines:
        c.add(f'<path d="{" ".join(neg_lines)}" fill="none" stroke="{pal["secondary"]}" stroke-width="{1.0 * sc:.2f}" opacity="0.7"/>')
    for (qx, qy, q) in charges:
        col = pal["accent"] if q > 0 else pal["secondary"]
        r = (9 + 3 * abs(q)) * sc
        glyph = (f"M {qx - r * 0.5:.1f},{qy:.1f} L {qx + r * 0.5:.1f},{qy:.1f}"
                 + (f" M {qx:.1f},{qy - r * 0.5:.1f} L {qx:.1f},{qy + r * 0.5:.1f}" if q > 0 else ""))
        c.add(f'<circle class="pulse-node" cx="{qx:.1f}" cy="{qy:.1f}" r="{r * 1.8:.1f}" fill="{col}" opacity="0.18"/>'
              f'<circle cx="{qx:.1f}" cy="{qy:.1f}" r="{r:.1f}" fill="{pal["bg_edge"]}" stroke="{col}" stroke-width="{1.8 * sc:.2f}"/>'
              f'<path d="{glyph}" stroke="{col}" stroke-width="{2.2 * sc:.2f}"/>')
    c.render(out_svg)


# ----------------------------------------------------------------------------- 9. Wave interference

def gen_ripple(W, H, seed, pal, out_svg):
    """Superposed circular waves from coherent point sources (Young / Huygens interference)."""
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "WAVE INTERFERENCE // COHERENT POINT SOURCES",
                       "HUYGENS SUPERPOSITION")
    sc = c.sc
    n = rng.randint(2, 5)
    srcs = [(rng.uniform(0.1, 0.9), rng.uniform(0.1, 0.9), rng.uniform(0, 2 * math.pi)) for _ in range(n)]
    wl = rng.uniform(0.035, 0.06)
    gw, gh = _sim_dims(c, 420 if HAS_NUMPY else 170)
    aspect = c.cw / c.ch
    if HAS_NUMPY:
        jj, ii = np.mgrid[0:gh, 0:gw].astype(np.float64)
        U, V = ii / (gw - 1) * aspect, jj / (gh - 1)
        A = np.zeros_like(U)
        for (sx, sy, ph) in srcs:
            r = np.sqrt((U - sx * aspect) ** 2 + (V - sy) ** 2)
            A += np.cos(r / wl * 2 * np.pi + ph) / np.sqrt(r + 0.08)
        A /= np.abs(A).max()
        grid = A.tolist()
    else:
        grid = []
        for j in range(gh):
            row = []
            for i in range(gw):
                u, v = i / (gw - 1) * aspect, j / (gh - 1)
                row.append(sum(math.cos(math.hypot(u - sx * aspect, v - sy) / wl * 2 * math.pi + ph)
                               / math.sqrt(math.hypot(u - sx * aspect, v - sy) + 0.08) for (sx, sy, ph) in srcs))
            grid.append(row)
        m = max(max(abs(x) for x in r) for r in grid)
        grid = [[x / m for x in r] for r in grid]
    for lv, col, op in ((0.18, pal["secondary"], 0.35), (0.42, pal["accent"], 0.55), (0.7, pal["text"], 0.75)):
        d = iso_path(grid, c.x0, c.y0, c.cw, c.ch, lv)
        if d:
            c.add(f'<path d="{d}" fill="{col}" fill-rule="evenodd" opacity="{op}"/>')
    neg = [[-v for v in r] for r in grid]
    d = iso_path(neg, c.x0, c.y0, c.cw, c.ch, 0.35)
    if d:
        c.add(f'<path d="{d}" fill="{pal["bg_edge"]}" fill-rule="evenodd" opacity="0.45"/>')
    d0 = iso_path(grid, c.x0, c.y0, c.cw, c.ch, 0.0, closed_fill=False)
    if d0:
        c.add(f'<path class="flow-stream" d="{d0}" fill="none" stroke="{pal["muted"]}" stroke-width="{0.8 * sc:.2f}" '
              f'stroke-dasharray="{10 * sc:.1f},{6 * sc:.1f}" opacity="0.6"/>')
    for (sx, sy, _) in srcs:
        px, py = c.x0 + sx * c.cw, c.y0 + sy * c.ch
        c.add(f'<circle class="pulse-node" cx="{px:.1f}" cy="{py:.1f}" r="{7 * sc:.1f}" fill="{pal["accent"]}" '
              f'stroke="{pal["text"]}" stroke-width="{1.5 * sc:.2f}"/>')
    c.render(out_svg)


# ----------------------------------------------------------------------------- 10. Retrowave

def gen_retrowave(W, H, seed, pal, out_svg):
    """Synthwave horizon: striped sun, wireframe mountains and a perspective grid floor."""
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "fullbleed", "RETROWAVE // OUTRUN HORIZON", "")
    sc = c.sc
    hz = H * rng.uniform(0.56, 0.62)
    sun_r = H * rng.uniform(0.2, 0.26)
    sun_x = W * rng.uniform(0.38, 0.62)
    sun_y = hz - sun_r * 0.35
    c.defs.append(
        f'<linearGradient id="rwSky" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{mix(pal["bg_edge"], "#000000", 0.3)}"/>'
        f'<stop offset="65%" stop-color="{mix(pal["bg_center"], pal["secondary"], 0.25)}"/>'
        f'<stop offset="100%" stop-color="{mix(pal["accent"], pal["bg_center"], 0.35)}"/></linearGradient>')
    c.defs.append(
        f'<linearGradient id="rwSun" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{mix(pal["text"], "#FFD166", 0.6)}"/>'
        f'<stop offset="55%" stop-color="{pal["accent"]}"/>'
        f'<stop offset="100%" stop-color="{mix(pal["accent"], pal["secondary"], 0.6)}"/></linearGradient>')
    c.defs.append(
        f'<radialGradient id="rwGlow"><stop offset="35%" stop-color="{pal["accent"]}" stop-opacity="0.45"/>'
        f'<stop offset="100%" stop-color="{pal["accent"]}" stop-opacity="0"/></radialGradient>')
    stripes = []
    y = sun_y - sun_r * 0.05
    gap = 2.0 * sc
    while y < sun_y + sun_r:
        band = (y - (sun_y - sun_r * 0.05)) / (sun_r * 1.05)
        h = sun_r * 0.11 * (1 - band * 0.6)
        stripes.append(f'<rect x="{sun_x - sun_r:.1f}" y="{y:.1f}" width="{2 * sun_r:.1f}" height="{h:.1f}"/>')
        gap = sun_r * 0.025 + band * sun_r * 0.06
        y += h + gap
    c.defs.append(f'<clipPath id="rwStripes"><rect x="{sun_x - sun_r:.1f}" y="{sun_y - sun_r:.1f}" '
                  f'width="{2 * sun_r:.1f}" height="{sun_r * 0.95:.1f}"/>{"".join(stripes)}</clipPath>')
    c.defs.append(f'<clipPath id="rwSkyClip"><rect width="{W}" height="{hz:.1f}"/></clipPath>')

    c.add(f'<rect width="{W}" height="{H}" fill="url(#rwSky)"/>')
    stars = "".join(f'<circle cx="{rng.uniform(0, W):.1f}" cy="{rng.uniform(0, hz * 0.7):.1f}" '
                    f'r="{rng.uniform(0.4, 1.4) * sc:.2f}"/>' for _ in range(260))
    c.add(f'<g class="pulse-node" fill="{pal["text"]}" opacity="0.7">{stars}</g>')
    c.add(f'<g clip-path="url(#rwSkyClip)"><circle cx="{sun_x:.1f}" cy="{sun_y:.1f}" r="{sun_r * 2.0:.1f}" fill="url(#rwGlow)"/>'
          f'<circle cx="{sun_x:.1f}" cy="{sun_y:.1f}" r="{sun_r:.1f}" fill="url(#rwSun)" clip-path="url(#rwStripes)"/></g>')

    # wireframe mountains
    for layer in range(2):
        pts = []
        n = 90
        for i in range(n + 1):
            u = i / n
            centre = 1 - math.exp(-((u - sun_x / W) ** 2) / 0.02)
            hgt = fbm_2d(u * 6 + layer * 4, layer * 2.0, seed + layer * 13, 4) * H * (0.16 - layer * 0.05) * (0.35 + centre)
            pts.append((u * W, hz - hgt))
        poly = " ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in pts) + f" {W},{hz:.1f} 0,{hz:.1f}"
        col = mix(pal["bg_edge"], "#000000", 0.2 + layer * 0.2)
        c.add(f'<polygon points="{poly}" fill="{col}" stroke="{pal["secondary"]}" '
              f'stroke-width="{(1.2 + layer * 0.4) * sc:.2f}" stroke-linejoin="round" opacity="0.95"/>')
        vlines = []
        for (px, py) in pts[::3]:
            vlines.append(f"M {px:.1f},{py:.1f} L {px:.1f},{hz:.1f}")
        c.add(f'<path d="{" ".join(vlines)}" stroke="{pal["secondary"]}" stroke-width="{0.6 * sc:.2f}" opacity="0.35"/>')

    # floor
    c.add(f'<rect x="0" y="{hz:.1f}" width="{W}" height="{H - hz:.1f}" fill="{mix(pal["bg_edge"], "#000000", 0.4)}"/>')
    vx = sun_x
    rays = []
    for i in range(-40, 41):
        x_bottom = vx + i * W * 0.045
        rays.append(f"M {vx + i * W * 0.004:.1f},{hz:.1f} L {x_bottom:.1f},{H:.1f}")
    hlines = []
    for i in range(1, 26):
        t = (i / 25) ** 2.2
        y = hz + (H - hz) * t
        hlines.append(f"M 0,{y:.1f} L {W},{y:.1f}")
    grid_col = pal["accent"]
    c.add(f'<path d="{" ".join(rays)}" stroke="{grid_col}" stroke-width="{1.2 * sc:.2f}" opacity="0.75"/>')
    c.add(f'<path class="flow-stream" d="{" ".join(rays)}" stroke="{pal["text"]}" stroke-width="{1.6 * sc:.2f}" '
          f'stroke-dasharray="{6 * sc:.1f},{90 * sc:.1f}" opacity="0.5"/>')
    c.add(f'<path d="{" ".join(hlines)}" stroke="{grid_col}" stroke-width="{1.2 * sc:.2f}" opacity="0.7"/>')
    c.add(f'<rect x="0" y="{hz - 2 * sc:.1f}" width="{W}" height="{4 * sc:.1f}" fill="{mix(pal["accent"], pal["text"], 0.5)}" opacity="0.85"/>')
    c.render(out_svg)


# ----------------------------------------------------------------------------- strange attractor (rewrite)

def _attractor_params(rng):
    """Search Clifford / De Jong parameters until the orbit is genuinely chaotic and space-filling."""
    for _ in range(200):
        kind = rng.choice(("clifford", "dejong"))
        a, b, cc, d = (rng.uniform(-2.2, 2.2) for _ in range(4))
        x, y = 0.1, 0.1
        xs, ys = [], []
        ok = True
        for i in range(3000):
            if kind == "clifford":
                x, y = math.sin(a * y) + cc * math.cos(a * x), math.sin(b * x) + d * math.cos(b * y)
            else:
                x, y = math.sin(a * y) - math.cos(b * x), math.sin(cc * x) - math.cos(d * y)
            if abs(x) > 1e6:
                ok = False
                break
            if i > 100:
                xs.append(x)
                ys.append(y)
        if not ok:
            continue
        cells = {(int((px + 3) * 20), int((py + 3) * 20)) for px, py in zip(xs, ys)}
        if len(cells) > 1100:
            return kind, a, b, cc, d
    return "clifford", -1.4, 1.6, 1.0, 0.7


def gen_attractor(W, H, seed, pal, out_svg):
    """Clifford / De Jong strange attractor rendered as smooth log-density iso-bands."""
    rng = random.Random(seed)
    kind, a, b, cc, d = _attractor_params(rng)
    c = CanvasComposer(W, H, seed, pal, "gallery", f"STRANGE ATTRACTOR // {kind.upper()} PHASE-SPACE DENSITY",
                       f"a={a:+.3f} b={b:+.3f} c={cc:+.3f} d={d:+.3f}")
    sc = c.sc
    gw, gh = _sim_dims(c, 480 if HAS_NUMPY else 200)
    n_iter = 1_200_000 if HAS_NUMPY else 220_000
    if HAS_NUMPY:
        nrng = np.random.default_rng(seed)
        x = nrng.uniform(-1, 1, 4000)
        y = nrng.uniform(-1, 1, 4000)
        pts_x, pts_y = [], []
        for i in range(n_iter // 4000):
            if kind == "clifford":
                x, y = np.sin(a * y) + cc * np.cos(a * x), np.sin(b * x) + d * np.cos(b * y)
            else:
                x, y = np.sin(a * y) - np.cos(b * x), np.sin(cc * x) - np.cos(d * y)
            if i > 10:
                pts_x.append(x.copy())
                pts_y.append(y.copy())
        X = np.concatenate(pts_x)
        Y = np.concatenate(pts_y)
    else:
        X, Y = [], []
        x, y = 0.1, 0.1
        for i in range(n_iter):
            if kind == "clifford":
                x, y = math.sin(a * y) + cc * math.cos(a * x), math.sin(b * x) + d * math.cos(b * y)
            else:
                x, y = math.sin(a * y) - math.cos(b * x), math.sin(cc * x) - math.cos(d * y)
            if i > 100:
                X.append(x)
                Y.append(y)
    if HAS_NUMPY:
        # trim the 0.1% outliers so a stray transient does not shrink the figure
        xmin, xmax = (float(v) for v in np.percentile(X, (0.05, 99.95)))
        ymin, ymax = (float(v) for v in np.percentile(Y, (0.05, 99.95)))
    else:
        xmin, xmax, ymin, ymax = min(X), max(X), min(Y), max(Y)
    # keep the attractor's true aspect ratio and centre it in the canvas
    span = max((xmax - xmin) / (c.cw / c.ch), ymax - ymin) * 1.12
    mx, my = (xmin + xmax) / 2, (ymin + ymax) / 2
    x_lo, y_lo = mx - span * (c.cw / c.ch) / 2, my - span / 2
    if HAS_NUMPY:
        gi = ((X - x_lo) / (span * c.cw / c.ch) * (gw - 1)).astype(np.int32)
        gj = ((Y - y_lo) / span * (gh - 1)).astype(np.int32)
        ok = (gi >= 0) & (gi < gw) & (gj >= 0) & (gj < gh)
        hist = np.zeros((gh, gw))
        np.add.at(hist, (gj[ok], gi[ok]), 1.0)
        hist = np.log1p(hist)
        hist = _box_blur(hist, 1)
        hist /= max(1e-9, float(hist.max()))
        grid = hist.tolist()
    else:
        grid = [[0.0] * gw for _ in range(gh)]
        for px, py in zip(X, Y):
            i = int((px - x_lo) / (span * c.cw / c.ch) * (gw - 1))
            j = int((py - y_lo) / span * (gh - 1))
            if 0 <= i < gw and 0 <= j < gh:
                grid[j][i] += 1.0
        m = math.log1p(max(max(r) for r in grid))
        grid = [[math.log1p(v) / m for v in r] for r in grid]
    stops = [pal["muted"], pal["secondary"], pal["accent"], pal["text"]]
    levels = [0.08, 0.18, 0.30, 0.42, 0.55, 0.68, 0.80, 0.90]
    for idx, lv in enumerate(levels):
        dd = iso_path(grid, c.x0, c.y0, c.cw, c.ch, lv)
        if dd:
            t = idx / (len(levels) - 1)
            c.add(f'<path d="{dd}" fill="{ramp(stops, t)}" fill-rule="evenodd" opacity="{0.16 + 0.1 * idx:.2f}"/>')
    top = iso_path(grid, c.x0, c.y0, c.cw, c.ch, 0.55)
    if top:
        c.add(f'<path class="traffic-flow" d="{top}" fill="none" stroke="{pal["text"]}" stroke-width="{0.9 * sc:.2f}" '
              f'stroke-dasharray="{5 * sc:.1f},{34 * sc:.1f}" opacity="0.7"/>')
    c.render(out_svg)
