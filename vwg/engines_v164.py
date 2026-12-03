"""VectorWallGen v16.4 simulation engines.

  ants       ant-colony foraging: ants leave a nest, wander, find food and carry it home; two
             evaporating pheromone fields (to-home, to-food) self-organise into trail networks
  lightning  dielectric breakdown model (Niemeyer, Pietronero & Wiesmann 1984): a discharge
             grows from the cloud cell by cell with probability ~ potential^eta, using the
             fast point-charge potential (Kim & Lin 2007), until it strikes the ground
  growth     differential line growth: a closed curve whose nodes attract their neighbours,
             repel nearby nodes and split long edges folds into coral- and brain-like shapes
"""

import math
import random

from .composer import CanvasComposer
from .engines_next import HAS_NUMPY, np, iso_path, mix, ramp, is_dark, _box_blur, _sim_dims
from .geometry import catmull_rom_svg, fbm_2d


def _norm(a):
    a = a - a.min()
    return a / (float(a.max()) + 1e-12)


def _area_dims(c, cells):
    """Grid with about ``cells`` cells and the canvas's aspect (same cost in landscape and portrait)."""
    aspect = c.cw / max(1.0, c.ch)
    return max(24, int(round(math.sqrt(cells * aspect)))), max(24, int(round(math.sqrt(cells / aspect))))


def _placeholder(c, pal, text):
    """Shown when numpy is missing (these engines need it)."""
    c.add(f'<text x="{c.x0 + c.cw / 2:.0f}" y="{c.y0 + c.ch / 2:.0f}" text-anchor="middle" fill="{pal["muted"]}" '
          f'font-family="monospace" font-size="{24 * c.sc:.0f}">{text}: numpy is required</text>')


# ----------------------------------------------------------------------------- 1. ant colony

def _ants(gw, gh, rng, nrng, n_ants, steps):
    nest = np.array([gw * rng.uniform(0.3, 0.7), gh * rng.uniform(0.3, 0.7)])
    foods = []
    for _ in range(rng.randint(4, 7)):
        for _try in range(40):
            p = np.array([gw * rng.uniform(0.08, 0.92), gh * rng.uniform(0.1, 0.9)])
            if np.hypot(*(p - nest)) > min(gw, gh) * 0.3 and all(np.hypot(*(p - q[0])) > min(gw, gh) * 0.2
                                                                  for q in foods):
                foods.append([p, rng.uniform(0.6, 1.0) * n_ants * 0.5, rng.uniform(2.2, 3.6)])
                break
    home = np.zeros((gh, gw))
    food = np.zeros((gh, gw))
    pos = np.tile(nest, (n_ants, 1)) + nrng.normal(0, 1.0, (n_ants, 2))
    hd = nrng.random(n_ants) * 2 * np.pi
    carry = np.zeros(n_ants, bool)
    since = np.zeros(n_ants)          # steps since the last nest / food visit
    started = nrng.integers(0, steps // 3, n_ants)   # ants leave the nest over time
    sense_a, sense_d, turn = 0.55, 4.0, 0.3
    traffic = np.zeros((gh, gw))
    nest_r = 3.0

    for t in range(steps):
        active = started <= t
        target = np.where(carry[:, None], 0, 1)[:, 0]   # 0: follow home, 1: follow food

        def sense(off):
            sx = np.clip((pos[:, 0] + np.cos(hd + off) * sense_d).astype(np.int32), 0, gw - 1)
            sy = np.clip((pos[:, 1] + np.sin(hd + off) * sense_d).astype(np.int32), 0, gh - 1)
            return np.where(target == 1, food[sy, sx], home[sy, sx])
        f, fl, fr = sense(0.0), sense(sense_a), sense(-sense_a)
        steer = np.where((fl > f) & (fl > fr), turn, np.where((fr > f) & (fr > fl), -turn, 0.0))
        hd = hd + steer + nrng.normal(0, 0.22, n_ants)
        # carrying ants also feel the nest direction faintly (path integration)
        to_nest = np.arctan2(nest[1] - pos[:, 1], nest[0] - pos[:, 0])
        hd = np.where(carry, hd + 0.22 * np.sin(to_nest - hd), hd)
        step = np.where(active, 1.0, 0.0)
        nx = pos[:, 0] + np.cos(hd) * step
        ny = pos[:, 1] + np.sin(hd) * step
        bounce_x = (nx < 1) | (nx > gw - 2)
        bounce_y = (ny < 1) | (ny > gh - 2)
        hd = np.where(bounce_x, np.pi - hd, hd)
        hd = np.where(bounce_y, -hd, hd)
        pos[:, 0] = np.clip(nx, 1, gw - 2)
        pos[:, 1] = np.clip(ny, 1, gh - 2)
        since += 1
        ix, iy = pos[:, 0].astype(np.int32), pos[:, 1].astype(np.int32)
        strength = np.exp(-since / 260.0) * active
        np.add.at(home, (iy[~carry], ix[~carry]), strength[~carry])
        np.add.at(food, (iy[carry], ix[carry]), strength[carry] * 1.6)
        np.add.at(traffic, (iy, ix), active * 1.0)
        # pick up food
        for fd in foods:
            if fd[1] <= 0:
                continue
            near = (~carry) & active & (np.hypot(pos[:, 0] - fd[0][0], pos[:, 1] - fd[0][1]) < fd[2])
            k = int(min(near.sum(), fd[1]))
            if k:
                idx = np.nonzero(near)[0][:k]
                carry[idx] = True
                hd[idx] += np.pi
                since[idx] = 0
                fd[1] -= k
        # drop food at the nest
        home_now = carry & (np.hypot(pos[:, 0] - nest[0], pos[:, 1] - nest[1]) < nest_r)
        carry[home_now] = False
        hd[home_now] += np.pi
        since[home_now] = 0
        since[(~carry) & (np.hypot(pos[:, 0] - nest[0], pos[:, 1] - nest[1]) < nest_r)] = 0
        if t % 4 == 0:
            home = (0.85 * home + 0.15 * _box_blur(home)) * 0.96
            food = (0.85 * food + 0.15 * _box_blur(food)) * 0.975
    return home, food, traffic, pos, carry, nest, foods


def gen_ants(W, H, seed, pal, out_svg):
    """Ant-colony foraging: pheromone trails self-organise between the nest and food sources."""
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "lab", "ANT COLONY // PHEROMONE TRAIL NETWORK",
                       "STIGMERGY: DEPOSIT + EVAPORATION + DIFFUSION")
    sc = c.sc
    if not HAS_NUMPY:
        _placeholder(c, pal, "ANTS")
        c.render(out_svg)
        return
    nrng = np.random.default_rng(seed)
    gw, gh = _area_dims(c, 240 * 135)
    n_ants = int(gw * gh * 0.035)
    home, food, traffic, pos, carry, nest, foods = _ants(gw, gh, rng, nrng, n_ants, steps=2200)
    cx, cy = c.cw / (gw - 1), c.ch / (gh - 1)

    trail = np.log1p(_box_blur(traffic, 1))
    lo, hi = np.percentile(trail, 50), np.percentile(trail, 99.7)
    trail = np.clip((trail - lo) / (hi - lo + 1e-9), 0, 1)
    fh = np.log1p(food * 4)
    fh = np.clip(fh / (np.percentile(fh, 99.5) + 1e-9), 0, 1)
    hh = np.log1p(_box_blur(home, 1) * 4)
    hh = np.clip(hh / (np.percentile(hh, 99.5) + 1e-9), 0, 1)

    # soil texture
    soil = _box_blur(nrng.random((gh, gw)), 2)
    soil = _norm(soil).tolist()
    for i, lv in enumerate((0.35, 0.5, 0.65)):
        d = iso_path(soil, c.x0, c.y0, c.cw, c.ch, lv)
        if d:
            c.add(f'<path d="{d}" fill="{pal["muted"]}" fill-rule="evenodd" opacity="0.05"/>')
    # home pheromone (exploration haze) and food pheromone (trails)
    for i, lv in enumerate((0.12, 0.25, 0.42)):
        d = iso_path(hh.tolist(), c.x0, c.y0, c.cw, c.ch, lv)
        if d:
            c.add(f'<path d="{d}" fill="{pal["secondary"]}" fill-rule="evenodd" opacity="{0.07 + 0.05 * i:.2f}"/>')
    contours = []
    for i, lv in enumerate((0.10, 0.22, 0.38, 0.58, 0.78)):
        d = iso_path(trail.tolist(), c.x0, c.y0, c.cw, c.ch, lv)
        if d:
            contours.append(f'<path d="{d}" fill="none" stroke="{ramp([pal["muted"], pal["text"]], i / 4)}" '
                            f'stroke-width="{(0.5 + 0.25 * i) * sc:.2f}" opacity="{0.25 + 0.12 * i:.2f}"/>')
    c.add('<g id="layer-contours">' + "".join(contours) + "</g>")
    for i, lv in enumerate((0.3, 0.55, 0.8)):
        d = iso_path(fh.tolist(), c.x0, c.y0, c.cw, c.ch, lv)
        if d:
            c.add(f'<path d="{d}" fill="{pal["accent"]}" fill-rule="evenodd" opacity="{0.10 + 0.08 * i:.2f}"/>')
    d = iso_path(fh.tolist(), c.x0, c.y0, c.cw, c.ch, 0.5)
    if d:
        c.add(f'<path class="traffic-flow" d="{d}" fill="none" stroke="{pal["accent"]}" '
              f'stroke-width="{1.2 * sc:.2f}" stroke-dasharray="{3 * sc:.1f},{14 * sc:.1f}" opacity="0.8"/>')
    # ants: short strokes along their heading
    pts_c, pts_s = [], []
    for k in nrng.permutation(len(pos))[:2400]:
        x, y = c.x0 + pos[k, 0] * cx, c.y0 + pos[k, 1] * cy
        r = 1.6 * sc
        (pts_c if carry[k] else pts_s).append(f"M{x - r:.1f},{y:.1f}h{2 * r:.1f}")
    if pts_s:
        c.add(f'<path d="{" ".join(pts_s)}" stroke="{pal["text"]}" stroke-width="{1.6 * sc:.2f}" '
              f'stroke-linecap="round" opacity="0.55"/>')
    if pts_c:
        c.add(f'<path d="{" ".join(pts_c)}" stroke="{pal["accent"]}" stroke-width="{2.2 * sc:.2f}" '
              f'stroke-linecap="round" opacity="0.9"/>')
    # food sources (rings shrink with what is left) and the nest
    for (p, left, rad) in foods:
        x, y = c.x0 + p[0] * cx, c.y0 + p[1] * cy
        R = rad * cx * 1.4
        c.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{R:.1f}" fill="none" stroke="{pal["accent"]}" '
              f'stroke-width="{1.4 * sc:.2f}" opacity="0.8"/>')
        c.add(f'<circle class="pulse-node" cx="{x:.1f}" cy="{y:.1f}" r="{max(2.0, R * 0.55 * max(0.15, left / (n_ants * 0.5))):.1f}" '
              f'fill="{pal["accent"]}"/>')
    x, y = c.x0 + nest[0] * cx, c.y0 + nest[1] * cy
    for k in range(4):
        c.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{(6 + 7 * k) * sc:.1f}" fill="none" stroke="{pal["text"]}" '
              f'stroke-width="{(1.6 - 0.3 * k) * sc:.2f}" opacity="{0.8 - 0.17 * k:.2f}"/>')
    c.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{4 * sc:.1f}" fill="{pal["text"]}"/>')
    c.render(out_svg)


# ----------------------------------------------------------------------------- 2. lightning (DBM)

def _dbm(gw, gh, rng, nrng, eta, max_pts):
    """Grow a discharge from the top. Returns (parents dict, order list, strike index or None)."""
    yy, xx = np.mgrid[0:gh, 0:gw]
    start = (int(gw * rng.uniform(0.3, 0.7)), 0)
    inside = np.zeros((gh, gw), bool)
    # potential: point charges of the channel (1 - R/r) + a field pulling toward the ground
    phi = np.zeros((gh, gw))
    R = 0.5
    ground = yy / (gh - 1)
    parents = {start: None}
    order = [start]
    inside[start[1], start[0]] = True
    cand = np.zeros((gh, gw), bool)
    nb = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1))

    def add_point(p):
        x, y = p
        r = np.hypot(xx - x, yy - y)
        r[y, x] = R
        phi[:] += 1.0 - R / r
        for dx, dy in nb:
            q = (x + dx, y + dy)
            if 0 <= q[0] < gw and 0 <= q[1] < gh and not inside[q[1], q[0]]:
                cand[q[1], q[0]] = True
        cand[y, x] = False

    add_point(start)
    strike = None
    while len(order) < max_pts:
        cy_, cx_ = np.nonzero(cand)
        if len(cx_) == 0:
            break
        n = len(order)
        v = phi[cy_, cx_] / n
        v = (v - v.min()) / (v.max() - v.min() + 1e-12)
        v = v * (0.2 + ground[cy_, cx_]) ** 1.2
        w = np.maximum(v, 1e-9) ** eta
        k = int(nrng.choice(len(cx_), p=w / w.sum()))
        q = (int(cx_[k]), int(cy_[k]))
        # parent: the neighbouring channel cell nearest the cloud, so branches form a tree
        best = None
        for dx, dy in nb:
            p = (q[0] + dx, q[1] + dy)
            if p in parents and (best is None or p[1] < best[1]):
                best = p
        parents[q] = best
        order.append(q)
        inside[q[1], q[0]] = True
        add_point(q)
        if q[1] >= gh - 1:
            strike = q
            break
    return parents, order, strike


def gen_lightning(W, H, seed, pal, out_svg):
    """Lightning: dielectric breakdown grows a branching discharge from the cloud to the ground."""
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "LIGHTNING // DIELECTRIC BREAKDOWN MODEL",
                       "P ~ PHI^ETA ON THE LAPLACIAN FIELD")
    sc = c.sc
    if not HAS_NUMPY:
        _placeholder(c, pal, "LIGHTNING")
        c.render(out_svg)
        return
    nrng = np.random.default_rng(seed)
    gw, gh = _area_dims(c, 150 * 84)
    eta = rng.uniform(2.0, 2.8)
    parents, order, strike = _dbm(gw, gh, rng, nrng, eta, max_pts=int(gw * gh * 0.2))
    cx, cy = c.cw / (gw - 1), c.ch / (gh - 1)

    # subtree sizes -> stroke widths; the path to the strike point is the return stroke
    size = {p: 1 for p in order}
    for p in reversed(order):
        par = parents[p]
        if par is not None:
            size[par] += size[p]
    main = set()
    p = strike if strike is not None else max(order, key=lambda q: q[1])
    while p is not None:
        main.add(p)
        p = parents[p]
    total = len(order)

    def pt(p, jitter=0.35):
        h = (p[0] * 73856093 ^ p[1] * 19349663 ^ seed) & 0xFFFF
        jx = ((h & 0xFF) / 255.0 - 0.5) * jitter
        jy = ((h >> 8) / 255.0 - 0.5) * jitter
        return c.x0 + (p[0] + jx) * cx, c.y0 + (p[1] + jy) * cy

    # glow: a soft field around the main channel
    glow = np.zeros((gh, gw))
    for q in main:
        glow[q[1], q[0]] = 1.0
    for q in order:
        glow[q[1], q[0]] = max(glow[q[1], q[0]], 0.35)
    glow = _norm(_box_blur(_box_blur(glow, 3), 3))
    glow_col = mix(pal["secondary"], pal["accent"], 0.35)
    for i, lv in enumerate((0.05, 0.12, 0.22, 0.38)):
        d = iso_path(glow.tolist(), c.x0, c.y0, c.cw, c.ch, lv)
        if d:
            c.add(f'<path d="{d}" fill="{glow_col}" fill-rule="evenodd" opacity="{0.04 + 0.035 * i:.2f}"/>')
    # cloud base and ground line
    cloud = []
    for k in range(5):
        y = c.y0 + (0.012 + 0.012 * k) * c.ch
        pts = [(c.x0 + c.cw * i / 60, y + math.sin(i * 0.7 + k + seed) * 6 * sc) for i in range(61)]
        cloud.append(f'<path d="{catmull_rom_svg(pts)}" fill="none" stroke="{pal["muted"]}" '
                     f'stroke-width="{(2.4 - 0.4 * k) * sc:.2f}" opacity="{0.5 - 0.08 * k:.2f}"/>')
    c.add("".join(cloud))
    gy = c.y0 + c.ch
    c.add(f'<line x1="{c.x0:.0f}" y1="{gy:.1f}" x2="{c.x0 + c.cw:.0f}" y2="{gy:.1f}" stroke="{pal["text"]}" '
          f'stroke-width="{1.4 * sc:.2f}" opacity="0.5"/>')

    # branches grouped by width class
    groups = {}
    for q in order:
        par = parents[q]
        if par is None or q in main:
            continue
        s = size[q]
        k = min(4, int(math.log2(1 + s) / 1.6))
        groups.setdefault(k, []).append((pt(par), pt(q)))
    branch_col = mix(pal["secondary"], pal["text"], 0.45)
    for k in sorted(groups):
        segs = groups[k]
        d = " ".join(f"M{a[0]:.1f},{a[1]:.1f}L{b[0]:.1f},{b[1]:.1f}" for a, b in segs)
        c.add(f'<path d="{d}" fill="none" stroke="{branch_col}" stroke-width="{(0.5 + 0.55 * k) * sc:.2f}" '
              f'stroke-linecap="round" opacity="{0.25 + 0.15 * k:.2f}"/>')
    # main channel: glow, core, flickering highlight
    chain = []
    p = strike if strike is not None else max(order, key=lambda q: q[1])
    while p is not None:
        chain.append(pt(p, 0.6))
        p = parents[p]
    if len(chain) > 2:
        d = catmull_rom_svg(chain[::-1])
        c.add(f'<path d="{d}" fill="none" stroke="{pal["accent"]}" stroke-width="{9 * sc:.2f}" '
              f'stroke-linecap="round" stroke-linejoin="round" opacity="0.18"/>')
        c.add(f'<path d="{d}" fill="none" stroke="{mix(pal["accent"], pal["text"], 0.5)}" '
              f'stroke-width="{3.6 * sc:.2f}" stroke-linecap="round" stroke-linejoin="round" opacity="0.75"/>')
        c.add(f'<path class="pulse-node" d="{d}" fill="none" stroke="{pal["text"]}" stroke-width="{1.4 * sc:.2f}" '
              f'stroke-linecap="round" stroke-linejoin="round"/>')
        sx, sy = chain[0]
        for k in range(3):
            c.add(f'<circle cx="{sx:.1f}" cy="{gy:.1f}" r="{(10 + 14 * k) * sc:.1f}" fill="none" '
                  f'stroke="{pal["accent"]}" stroke-width="{(1.6 - 0.4 * k) * sc:.2f}" opacity="{0.6 - 0.18 * k:.2f}"/>')
    c.add(f'<text x="{c.x0 + c.cw - 8 * sc:.0f}" y="{c.y0 + c.ch - 10 * sc:.0f}" text-anchor="end" '
          f'fill="{pal["muted"]}" font-family="monospace" font-size="{11 * sc:.1f}">'
          f'ETA {eta:.2f} // {total} CELLS{" // STRIKE" if strike else ""}</text>')
    c.render(out_svg)


# ----------------------------------------------------------------------------- 3. differential growth

def _grow_curve(nrng, cx, cy, r0, steps, max_nodes, bounds, snaps, rmax):
    n0 = 60
    a = np.linspace(0, 2 * np.pi, n0, endpoint=False)
    pts = np.stack([cx + r0 * np.cos(a), cy + r0 * np.sin(a)], 1) + nrng.normal(0, r0 * 0.02, (n0, 2))
    seg = 1.0            # target edge length (grid units)
    rep_r = 2.4          # repulsion radius
    x0, y0, x1, y1 = bounds
    gw, gh = int(x1) + 2, int(y1) + 2
    out = []
    for t in range(steps):
        n = len(pts)
        prev, nxt = np.roll(pts, 1, 0), np.roll(pts, -1, 0)
        attract = (prev + nxt) / 2 - pts
        # particle-mesh repulsion: splat node density, blur, push down its gradient
        ix = np.clip(pts[:, 0].astype(np.int32), 0, gw - 1)
        iy = np.clip(pts[:, 1].astype(np.int32), 0, gh - 1)
        dens = np.zeros((gh, gw))
        np.add.at(dens, (iy, ix), 1.0)
        dens = _box_blur(_box_blur(dens, int(rep_r)), int(rep_r))
        gx = (np.roll(dens, -1, 1) - np.roll(dens, 1, 1))[iy, ix]
        gy = (np.roll(dens, -1, 0) - np.roll(dens, 1, 0))[iy, ix]
        repel = -np.stack([gx, gy], 1)
        # self-repulsion from the node's own splat is symmetric and cancels; scale to edge length
        pts = pts + 0.45 * attract + 3.2 * repel + nrng.normal(0, 0.02, (n, 2))
        # a soft dish: nodes beyond rmax are pulled back toward the centre
        rx, ry = pts[:, 0] - cx, pts[:, 1] - cy
        rr = np.hypot(rx, ry) + 1e-9
        over = np.maximum(0.0, rr - rmax)
        pts[:, 0] -= rx / rr * over * 0.5
        pts[:, 1] -= ry / rr * over * 0.5
        pts[:, 0] = np.clip(pts[:, 0], x0, x1)
        pts[:, 1] = np.clip(pts[:, 1], y0, y1)
        if n < max_nodes:
            d = np.hypot(*(np.roll(pts, -1, 0) - pts).T)
            long_ = np.nonzero(d > seg * 1.4)[0]
            if len(long_):
                mids = (pts[long_] + np.roll(pts, -1, 0)[long_]) / 2
                pts = np.insert(pts, long_ + 1, mids, axis=0)
                # random insertions keep the growth irregular (curvature-driven in nature)
            if t % 2 == 0 and len(pts) < max_nodes:
                k = nrng.integers(0, len(pts), max(1, len(pts) // 90))
                k = np.unique(k)
                mids = (pts[k] + np.roll(pts, -1, 0)[k]) / 2
                pts = np.insert(pts, k + 1, mids, axis=0)
        if t in snaps:
            out.append(pts.copy())
    out.append(pts.copy())
    return out


def gen_growth(W, H, seed, pal, out_svg):
    """Differential line growth: a folding closed curve, like coral, brain coral or lettuce."""
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "DIFFERENTIAL GROWTH // FOLDING CLOSED CURVE",
                       "ATTRACTION + REPULSION + EDGE SPLITTING")
    sc = c.sc
    if not HAS_NUMPY:
        _placeholder(c, pal, "GROWTH")
        c.render(out_svg)
        return
    nrng = np.random.default_rng(seed)
    gw, gh = _area_dims(c, 210 * 118)
    k = rng.choice((1, 1, 2, 3))
    centers = []
    for _ in range(k):
        for _try in range(60):
            p = (gw * rng.uniform(0.3, 0.7), gh * rng.uniform(0.42, 0.58))
            if all(math.hypot(p[0] - q[0], p[1] - q[1]) > min(gw, gh) * 0.45 for q in centers):
                centers.append(p)
                break
    cx_, cy_ = c.cw / (gw - 1), c.ch / (gh - 1)
    steps = 460
    max_nodes = int(rng.uniform(1800, 3000) / len(centers))
    snaps = {int(steps * f) for f in (0.25, 0.45, 0.65, 0.82)}
    pad = 3
    stops = [pal["muted"], pal["secondary"], pal["accent"]]
    rings, fills = [], []
    for ci, (px, py) in enumerate(centers):
        span = min(gw, gh) * (0.46 if len(centers) == 1 else 0.3)
        bounds = (max(pad, px - span * 1.5), max(pad, py - span), min(gw - pad, px + span * 1.5),
                  min(gh - pad, py + span))
        curves = _grow_curve(nrng, px, py, min(gw, gh) * 0.05, steps, max_nodes, bounds, snaps,
                             rmax=min(span * 1.35, px - pad * 3, gw - px - pad * 3, py - pad * 3,
                                      gh - py - pad * 3))
        for i, pts in enumerate(curves):
            last = i == len(curves) - 1
            xy = [(c.x0 + x * cx_, c.y0 + y * cy_) for x, y in pts[::1 if last else 2]]
            d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in xy) + " Z"
            tcol = ramp(stops, i / max(1, len(curves) - 1))
            if last:
                fills.append(f'<path d="{d}" fill="{mix(pal["secondary"], pal["bg_mid"], 0.55)}" fill-rule="evenodd" '
                             f'opacity="0.55" stroke="{pal["accent"]}" stroke-width="{1.5 * sc:.2f}" '
                             f'stroke-linejoin="round"/>')
                fills.append(f'<path class="flow-stream" d="{d}" fill="none" stroke="{pal["text"]}" '
                             f'stroke-width="{0.7 * sc:.2f}" stroke-dasharray="{2 * sc:.1f},{9 * sc:.1f}" opacity="0.7"/>')
            else:
                rings.append(f'<path d="{d}" fill="none" stroke="{tcol}" stroke-width="{(0.6 + 0.2 * i) * sc:.2f}" '
                             f'stroke-linejoin="round" opacity="{0.25 + 0.12 * i:.2f}"/>')
    c.add('<g id="layer-contours">' + "".join(rings) + "</g>")
    c.add("".join(fills))
    c.render(out_svg)
