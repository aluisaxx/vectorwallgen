"""VectorWallGen v16 simulation rewrites of formerly pattern-only engines.

Each engine here produces its picture as the *outcome of a time-stepped simulation*:
  lenia        Lenia continuous cellular automaton (Chan 2019), FFT ring-kernel convolution
  caustics     damped 2D wave equation water surface + Snell refraction photon mapping
  phyllotaxis  Douady-Couder meristem growth: primordia placed at minimum inhibition energy
  cymatics     vibrating Chladni plate with bouncing sand particles collecting on nodal lines
  lsystem      Runions space-colonisation tree growth with pipe-model branch thickness
"""

import math
import random

from .composer import CanvasComposer
from .engines_next import HAS_NUMPY, np, iso_path, mix, ramp, is_dark, _box_blur, _sim_dims
from .geometry import catmull_rom_svg, fbm_2d


# ----------------------------------------------------------------------------- Lenia

def _lenia_numpy(gw, gh, rng, nrng):
    R = rng.uniform(9, 14) * gw / 256.0
    mu, sigma = rng.uniform(0.135, 0.16), rng.uniform(0.014, 0.019)
    dt = 0.1
    yy, xx = np.mgrid[0:gh, 0:gw]
    dx = np.minimum(xx, gw - xx)
    dy = np.minimum(yy, gh - yy)
    r = np.sqrt(dx * dx + dy * dy) / R
    kernel = np.where(r < 1, np.exp(4 - 1 / np.maximum(1e-9, r * (1 - r))), 0.0)  # smooth ring
    kernel /= kernel.sum()
    kf = np.fft.rfft2(kernel)
    world = np.zeros((gh, gw))
    for _ in range(rng.randint(6, 14)):  # random soup patches
        cx, cy = rng.randrange(gw), rng.randrange(gh)
        s = int(R * rng.uniform(1.5, 2.6))
        patch = nrng.random((2 * s, 2 * s))
        ys = (np.arange(cy - s, cy + s) % gh)[:, None]
        xs = (np.arange(cx - s, cx + s) % gw)[None, :]
        world[ys, xs] = np.maximum(world[ys, xs], patch)
    trail = np.zeros_like(world)
    for step in range(260):
        u = np.fft.irfft2(np.fft.rfft2(world) * kf, s=world.shape)
        growth = 2.0 * np.exp(-((u - mu) ** 2) / (2 * sigma * sigma)) - 1.0
        world = np.clip(world + dt * growth, 0.0, 1.0)
        if step > 160:
            trail = trail * 0.92 + world * 0.08
    return world, trail


def gen_lenia(W, H, seed, pal, out_svg):
    """Lenia continuous cellular automaton: self-organising 'organisms' from a random soup."""
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "LENIA // CONTINUOUS CELLULAR AUTOMATON",
                       "FFT RING KERNEL + GAUSSIAN GROWTH (CHAN 2019)")
    sc = c.sc
    if HAS_NUMPY:
        nrng = np.random.default_rng(seed)
        gw, gh = _sim_dims(c, 256)
        world, trail = None, None
        for attempt in range(4):  # retry a few parameter draws until life persists
            world, trail = _lenia_numpy(gw, gh, rng, nrng)
            mass = float(world.mean())
            if 0.02 < mass < 0.45:
                break
        world = _box_blur(world, 1).tolist()
        trail = _box_blur(trail, 2)
        trail = (trail / max(1e-9, float(trail.max()))).tolist()
    else:
        gw, gh = _sim_dims(c, 120)
        world = [[max(0.0, math.sin(fbm_2d(i / 14, j / 14, seed, 3) * 14)) for i in range(gw)] for j in range(gh)]
        trail = world
    for lv, op in ((0.12, 0.18), (0.3, 0.22)):
        d = iso_path(trail, c.x0, c.y0, c.cw, c.ch, lv)
        if d:
            c.add(f'<path d="{d}" fill="{pal["muted"]}" fill-rule="evenodd" opacity="{op}"/>')
    stops = [pal["secondary"], pal["accent"], pal["text"]]
    for idx, lv in enumerate((0.15, 0.35, 0.55, 0.75, 0.9)):
        d = iso_path(world, c.x0, c.y0, c.cw, c.ch, lv)
        if d:
            c.add(f'<path d="{d}" fill="{ramp(stops, idx / 4)}" fill-rule="evenodd" opacity="{0.35 + 0.13 * idx:.2f}" '
                  f'stroke="{ramp(stops, min(1, idx / 4 + 0.2))}" stroke-width="{0.6 * sc:.2f}" stroke-opacity="0.6"/>')
    d = iso_path(world, c.x0, c.y0, c.cw, c.ch, 0.5)
    if d:
        c.add(f'<path class="traffic-flow" d="{d}" fill="none" stroke="{pal["text"]}" stroke-width="{1.0 * sc:.2f}" '
              f'stroke-dasharray="{4 * sc:.1f},{22 * sc:.1f}" opacity="0.7"/>')
    c.render(out_svg)


# ----------------------------------------------------------------------------- Caustics

def gen_caustics(W, H, seed, pal, out_svg):
    """Pool-floor caustics: simulate a rippling water surface, refract light rays, map photon density."""
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "fullbleed", "CAUSTICS // WAVE-EQUATION SURFACE + SNELL PHOTON MAP", "")
    sc = c.sc
    if HAS_NUMPY:
        nrng = np.random.default_rng(seed)
        gw, gh = _sim_dims(c, 240)
        yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float64)
        # initial sea state: superposed wind waves (random directions / wavelengths) ...
        h = np.zeros((gh, gw))
        for _ in range(14):
            ang = rng.uniform(0, 2 * math.pi)
            lam = rng.uniform(18, 55)
            kx, ky = math.cos(ang) * 2 * math.pi / lam, math.sin(ang) * 2 * math.pi / lam
            h += rng.uniform(0.3, 1.0) * np.sin(kx * xx + ky * yy + rng.uniform(0, 6.3))
        # a short wave-equation step blends the components into a coherent, travelling sea state
        hp = h.copy()
        for step in range(6):
            lap = np.roll(h, 1, 0) + np.roll(h, -1, 0) + np.roll(h, 1, 1) + np.roll(h, -1, 1) - 4 * h
            hn = 2 * h - hp + 0.25 * lap
            hp, h = h, hn
        # surface normals -> refraction (small-angle Snell, n = 1.33) -> floor hit points
        gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
        gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
        # choose the floor depth so rays focus: typical lateral shift of a few cells
        k = rng.uniform(3.6, 5.0) / (float(np.std(np.hypot(gx, gy))) + 1e-9)
        oversample = 4
        sy_, sx_ = np.mgrid[0:gh * oversample, 0:gw * oversample] / oversample
        jit = nrng.random(sx_.shape) / oversample
        sx_, sy_ = sx_ + jit, sy_ + jit[::-1, ::-1]
        ix = sx_.astype(np.int32) % gw
        iy = sy_.astype(np.int32) % gh
        fx = (sx_ - k * gx[iy, ix]) % gw
        fy = (sy_ - k * gy[iy, ix]) % gh
        photons = np.zeros((gh, gw))
        np.add.at(photons, (fy.astype(np.int32), fx.astype(np.int32)), 1.0)
        photons = (photons + np.roll(photons, 1, 0) + np.roll(photons, -1, 0)
                   + np.roll(photons, 1, 1) + np.roll(photons, -1, 1)) / 5.0
        photons /= 4.0 * float(photons.mean()) + 1e-9   # 1.0 == four times the mean irradiance
        grid = np.clip(photons, 0, 1.5).tolist()
        hgrid = ((h - h.min()) / (np.ptp(h) + 1e-9)).tolist()
    else:
        gw, gh = _sim_dims(c, 120)
        grid = [[abs(math.sin(fbm_2d(i / 10, j / 10, seed, 3) * 18)) ** 6 for i in range(gw)] for j in range(gh)]
        hgrid = grid
    deep = mix(pal["water"], pal["bg_edge"], 0.55)
    c.defs.append(f'<radialGradient id="poolGrad" cx="50%" cy="40%" r="80%"><stop offset="0%" stop-color="{mix(pal["water"], pal["bg_center"], 0.3)}"/>'
                  f'<stop offset="100%" stop-color="{deep}"/></radialGradient>')
    c.add(f'<rect width="{W}" height="{H}" fill="url(#poolGrad)"/>')
    # faint tile grid on the pool floor
    step = 120 * sc
    lines = [f"M {x:.1f},0 L {x:.1f},{H}" for x in [i * step for i in range(int(W / step) + 2)]]
    lines += [f"M 0,{y:.1f} L {W},{y:.1f}" for y in [j * step for j in range(int(H / step) + 2)]]
    c.add(f'<path d="{" ".join(lines)}" stroke="{pal["bg_edge"]}" stroke-width="{1.5 * sc:.2f}" opacity="0.25"/>')
    light = mix(pal["text"], "#FFFFFF", 0.4) if is_dark(pal) else "#FFFFFF"
    for lv, op, col in ((0.26, 0.16, pal["secondary"]), (0.4, 0.42, mix(pal["secondary"], light, 0.4)),
                        (0.62, 0.55, mix(pal["secondary"], light, 0.75)), (1.1, 0.85, light)):
        d = iso_path(grid, 0, 0, W, H, lv)
        if d:
            c.add(f'<path class="wave-layer" data-amp="{6 * sc:.1f}" data-speed="{rng.uniform(9, 14):.1f}" d="{d}" '
                  f'fill="{col}" fill-rule="evenodd" opacity="{op}"/>')
    d = iso_path(hgrid, 0, 0, W, H, 0.6, closed_fill=False)
    if d:
        c.add(f'<path class="flow-stream" d="{d}" fill="none" stroke="{light}" stroke-width="{0.8 * sc:.2f}" '
              f'stroke-dasharray="{12 * sc:.1f},{18 * sc:.1f}" opacity="0.18"/>')
    c.render(out_svg)


# ----------------------------------------------------------------------------- Phyllotaxis

def gen_phyllotaxis(W, H, seed, pal, out_svg):
    """Douady-Couder phyllotaxis: primordia emerge where inhibition is lowest; spirals self-organise."""
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "PHYLLOTAXIS // DOUADY-COUDER MERISTEM SIMULATION",
                       "INHIBITION-FIELD PRIMORDIUM PLACEMENT")
    sc = c.sc
    cx, cy = W * 0.5, H * 0.5
    R0 = 1.0                        # meristem radius
    G = rng.uniform(0.045, 0.07)    # growth rate per step (controls the Fibonacci regime)
    s = rng.uniform(2.5, 3.5)       # inhibition exponent
    prim = []                       # [angle, radius, birth_step]
    n_steps = 700
    cand = [i * 2 * math.pi / 240 for i in range(240)]
    for step in range(n_steps):
        for p in prim:
            p[1] *= (1 + G)         # exponential radial drift away from the apex
        best, best_e = 0.0, float("inf")
        cosr = [(R0 * math.cos(a), R0 * math.sin(a)) for a in cand]
        recent = prim[-40:]
        for ai, (px, py) in enumerate(cosr):
            e = 0.0
            for a, r, _ in recent:
                dx, dy = px - r * math.cos(a), py - r * math.sin(a)
                e += 1.0 / (dx * dx + dy * dy) ** (s / 2)
            if e < best_e:
                best_e, best = e, cand[ai]
        prim.append([best + rng.gauss(0, 0.002), R0, step])
    # map simulation radius (log growth) to canvas
    max_r = min(c.cw, c.ch) * 0.48
    prim = prim[-520:]
    rmax = max(p[1] for p in prim)
    R0 = min(p[1] for p in prim)
    stops = [pal["accent"], pal["secondary"], pal["muted"]]
    seeds, arcs = [], []
    for a, r, born in prim:
        rr = math.sqrt(math.log(r / R0) / math.log(rmax / R0 + 1e-9) + 1e-9) * max_r
        x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
        size = (2.0 + rr / max_r * 9) * sc
        age = (n_steps - born) / n_steps
        col = ramp(stops, age)
        ang = math.degrees(a)
        seeds.append(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{size * 1.35:.1f}" ry="{size * 0.8:.1f}" '
                     f'transform="rotate({ang:.1f} {x:.1f} {y:.1f})" fill="{col}" stroke="{pal["bg_edge"]}" '
                     f'stroke-width="{0.6 * sc:.2f}"/>')
    # the emergent parastichies: connect each primordium to its nearest older neighbour
    pts = []
    for a, r, born in prim:
        rr = math.sqrt(math.log(r / R0) / math.log(rmax / R0 + 1e-9) + 1e-9) * max_r
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    for i in range(len(pts) - 1, 20, -1):
        x, y = pts[i]
        best = min(range(max(0, i - 40), i), key=lambda j: (pts[j][0] - x) ** 2 + (pts[j][1] - y) ** 2)
        arcs.append(f"M {x:.1f},{y:.1f} L {pts[best][0]:.1f},{pts[best][1]:.1f}")
    c.add(f'<path class="flow-stream" d="{" ".join(arcs)}" stroke="{pal["muted"]}" stroke-width="{0.7 * sc:.2f}" '
          f'stroke-dasharray="{6 * sc:.1f},{6 * sc:.1f}" opacity="0.45"/>')
    c.add(f'<g class="orbit-body" data-cx="{cx:.1f}" data-cy="{cy:.1f}" data-period="480">{"".join(seeds)}</g>')
    c.add(f'<circle class="pulse-node" cx="{cx:.1f}" cy="{cy:.1f}" r="{6 * sc:.1f}" fill="{pal["text"]}"/>')
    c.render(out_svg)


# ----------------------------------------------------------------------------- Cymatics

def render_mode_cymatics(W, H, seed, pal, out_svg):
    """Chladni plate: bowed plate modes kick sand grains until they settle on the nodal lines."""
    rng = random.Random(seed)
    n, m = rng.randint(2, 9), rng.randint(2, 9)
    while m == n:
        m = rng.randint(2, 9)
    sign = rng.choice((-1, 1))
    c = CanvasComposer(W, H, seed, pal, "lab", f"CYMATICS // CHLADNI PLATE MODE ({n},{m})",
                       "SAND-GRAIN DRIFT SIMULATION ON A VIBRATING PLATE")
    sc = c.sc
    side = min(c.cw, c.ch) * 0.86
    ox, oy = c.x0 + (c.cw - side) / 2, c.y0 + (c.ch - side) / 2

    def amp(x, y):
        return (math.cos(n * math.pi * x) * math.cos(m * math.pi * y)
                + sign * math.cos(m * math.pi * x) * math.cos(n * math.pi * y))

    n_grains = 14000 if HAS_NUMPY else 5000
    if HAS_NUMPY:
        nrng = np.random.default_rng(seed)
        X, Y = nrng.random(n_grains), nrng.random(n_grains)
        for _ in range(420):
            A = np.abs(np.cos(n * np.pi * X) * np.cos(m * np.pi * Y)
                       + sign * np.cos(m * np.pi * X) * np.cos(n * np.pi * Y))
            kick = 0.018 * A ** 1.5                     # grains bounce harder where the plate moves more
            ang = nrng.random(n_grains) * 2 * np.pi
            X = np.clip(X + np.cos(ang) * kick, 0.001, 0.999)
            Y = np.clip(Y + np.sin(ang) * kick, 0.001, 0.999)
        pts = list(zip(X.tolist(), Y.tolist()))
        gw = 160
        jj, ii = np.mgrid[0:gw, 0:gw] / (gw - 1)
        field = (np.cos(n * np.pi * ii) * np.cos(m * np.pi * jj)
                 + sign * np.cos(m * np.pi * ii) * np.cos(n * np.pi * jj)).tolist()
    else:
        pts = [(rng.random(), rng.random()) for _ in range(n_grains)]
        for _ in range(60):
            nxt = []
            for x, y in pts:
                k = 0.012 * abs(amp(x, y))
                a = rng.random() * 2 * math.pi
                nxt.append((min(0.999, max(0.001, x + math.cos(a) * k)), min(0.999, max(0.001, y + math.sin(a) * k))))
            pts = nxt
        gw = 90
        field = [[amp(i / (gw - 1), j / (gw - 1)) for i in range(gw)] for j in range(gw)]
    c.add(f'<rect x="{ox:.1f}" y="{oy:.1f}" width="{side:.1f}" height="{side:.1f}" rx="{8 * sc:.1f}" '
          f'fill="{mix(pal["bg_center"], pal["bg_edge"], 0.5)}" stroke="{pal["muted"]}" stroke-width="{1.4 * sc:.2f}"/>')
    for lv, op in ((0.5, 0.10), (1.0, 0.08)):
        for sgn in (1, -1):
            d = iso_path(field if sgn > 0 else [[-v for v in r] for r in field], ox, oy, side, side, lv)
            if d:
                c.add(f'<path d="{d}" fill="{pal["secondary"] if sgn > 0 else pal["accent"]}" fill-rule="evenodd" opacity="{op}"/>')
    nodal = iso_path(field, ox, oy, side, side, 0.0, closed_fill=False)
    if nodal:
        c.add(f'<path class="flow-stream" d="{nodal}" fill="none" stroke="{pal["accent"]}" stroke-width="{0.8 * sc:.2f}" '
              f'stroke-dasharray="{3 * sc:.1f},{9 * sc:.1f}" opacity="0.45"/>')
    r = 0.9 * max(0.6, sc)
    grains = "".join(f'<circle cx="{ox + x * side:.1f}" cy="{oy + y * side:.1f}" r="{r * rng.uniform(0.6, 1.3):.2f}"/>'
                     for x, y in pts)
    c.add(f'<g fill="{pal["text"]}" opacity="0.82">{grains}</g>')
    c.add(f'<circle class="pulse-node" cx="{ox + side / 2:.1f}" cy="{oy + side / 2:.1f}" r="{5 * sc:.1f}" fill="{pal["accent"]}"/>')
    c.render(out_svg)


# ----------------------------------------------------------------------------- Space colonisation

def gen_lsystem(W, H, seed, pal, out_svg):
    """Runions space-colonisation growth: buds compete for attractor points; pipe-model thickness."""
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "BOTANICAL GROWTH // SPACE COLONISATION (RUNIONS 2007)",
                       "AUXIN ATTRACTORS + PIPE-MODEL BRANCH CALIBRE")
    sc = c.sc
    n_trees = rng.choice((1, 1, 2, 3))
    ground = c.y0 + c.ch * 0.94
    seg = 5.0 * sc
    infl, kill = seg * 9, seg * 2.2
    attractors = []
    roots = []
    for t in range(n_trees):
        bx = c.x0 + c.cw * ((t + 0.5) / n_trees + rng.uniform(-0.06, 0.06))
        crown_cx = bx + rng.uniform(-0.05, 0.05) * c.cw
        crown_cy = c.y0 + c.ch * rng.uniform(0.32, 0.42)
        rx = c.cw / n_trees * rng.uniform(0.38, 0.48)
        ry = c.ch * rng.uniform(0.26, 0.34)
        for _ in range(int(1700 / n_trees ** 0.5)):
            while True:
                u, v = rng.uniform(-1, 1), rng.uniform(-1, 1)
                if u * u + v * v < 1:
                    break
            attractors.append((crown_cx + u * rx, crown_cy + v * ry * (0.85 + 0.15 * u)))
        roots.append((bx, ground))
    nodes = []          # [x, y, parent]
    for (bx, by) in roots:
        nodes.append([bx, by, -1])
        for k in range(1, int(c.ch * 0.34 / seg)):   # trunk grows straight up until it reaches the crown
            nodes.append([bx + rng.gauss(0, 0.4 * sc), by - k * seg, len(nodes) - 1])
    cell = infl
    for it in range(260):
        if not attractors:
            break
        grid = {}
        for idx, (x, y, _p) in enumerate(nodes):
            grid.setdefault((int(x / cell), int(y / cell)), []).append(idx)
        pull = {}
        alive = []
        for (ax, ay) in attractors:
            gi, gj = int(ax / cell), int(ay / cell)
            best, bd = -1, infl * infl
            killed = False
            for dj in (-1, 0, 1):
                for di in (-1, 0, 1):
                    for idx in grid.get((gi + di, gj + dj), ()):
                        dx, dy = ax - nodes[idx][0], ay - nodes[idx][1]
                        d2 = dx * dx + dy * dy
                        if d2 < kill * kill:
                            killed = True
                        if d2 < bd:
                            bd, best = d2, idx
            if killed:
                continue
            alive.append((ax, ay))
            if best >= 0:
                d = math.sqrt(bd) + 1e-9
                px, py = pull.get(best, (0.0, 0.0))
                pull[best] = (px + (ax - nodes[best][0]) / d, py + (ay - nodes[best][1]) / d)
        attractors = alive
        if not pull:
            break
        for idx, (px, py) in pull.items():
            m = math.hypot(px, py) + 1e-9
            gx, gy = px / m, py / m - 0.08          # slight phototropism / gravitropism
            mm = math.hypot(gx, gy) + 1e-9
            nodes.append([nodes[idx][0] + gx / mm * seg, nodes[idx][1] + gy / mm * seg, idx])
    # pipe model: branch area = sum of child areas (da Vinci) -> thickness ~ sqrt(leaf count)
    leaves = [1] * len(nodes)
    for i in range(len(nodes) - 1, 0, -1):
        p = nodes[i][2]
        if p >= 0:
            leaves[p] += leaves[i]
    is_leaf = [True] * len(nodes)
    for x, y, p in nodes:
        if p >= 0:
            is_leaf[p] = False
    buckets = {}
    for i, (x, y, p) in enumerate(nodes):
        if p < 0:
            continue
        w = 0.6 + 0.55 * math.sqrt(leaves[i])
        b = min(12, int(w))
        buckets.setdefault(b, []).append(f"M {nodes[p][0]:.1f},{nodes[p][1]:.1f} L {x:.1f},{y:.1f}")
    bark = pal["ink"]
    for b in sorted(buckets):
        c.add(f'<path d="{" ".join(buckets[b])}" stroke="{mix(bark, pal["muted"], 0.3 if b < 2 else 0.0)}" '
              f'stroke-width="{(b + 0.6) * sc:.2f}" stroke-linecap="round" fill="none" opacity="0.92"/>')
    leaf_cols = [pal["accent"], pal["secondary"], mix(pal["accent"], pal["secondary"], 0.5)]
    leaves_svg = []
    for i, (x, y, p) in enumerate(nodes):
        if is_leaf[i] and rng.random() < 0.85:
            r = rng.uniform(2.0, 4.6) * sc
            leaves_svg.append(f'<circle cx="{x + rng.gauss(0, 2 * sc):.1f}" cy="{y + rng.gauss(0, 2 * sc):.1f}" r="{r:.1f}" '
                              f'fill="{rng.choice(leaf_cols)}"/>')
    c.add(f'<g class="wave-layer" data-amp="{3 * sc:.1f}" data-speed="11" opacity="0.8">{"".join(leaves_svg)}</g>')
    c.add(f'<path d="M {c.x0:.1f},{ground:.1f} L {c.x0 + c.cw:.1f},{ground:.1f}" stroke="{pal["muted"]}" '
          f'stroke-width="{1.2 * sc:.2f}" opacity="0.6"/>')
    c.render(out_svg)
