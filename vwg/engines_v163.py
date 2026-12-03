"""VectorWallGen v16.3 simulation engines.

  erosion   hydraulic droplet erosion (Beyer 2015 style) carving valleys and a river network
            into a fractal terrain; tens of thousands of droplets run in parallel
  crystal   Kobayashi (1993) anisotropic phase-field solidification: dendritic ice crystals
            grow into an undercooled melt, latent heat diffusing away from their tips
  magnetic  iron filings settling in the field of bar magnets: magnetophoresis pulls the
            filings along grad |B|^2 into chains, then they align with B like compass needles
"""

import math
import random

from .composer import CanvasComposer
from .engines_next import HAS_NUMPY, np, iso_path, mix, ramp, is_dark, _box_blur, _sim_dims
from .geometry import catmull_rom_svg, fbm_2d


def _fallback_field(gw, gh, seed, scale=3.0):
    return [[fbm_2d(i / gw * scale * gw / gh, j / gh * scale, seed, 4) for i in range(gw)] for j in range(gh)]


def _norm(a):
    a = a - a.min()
    return a / (float(a.max()) + 1e-12)


# ----------------------------------------------------------------------------- 1. hydraulic erosion

def _fbm_np(gw, gh, nrng, octaves=6):
    """Spectral fractal terrain (1/f^beta noise) built in Fourier space."""
    fy = np.fft.fftfreq(gh)[:, None]
    fx = np.fft.rfftfreq(gw)[None, :]
    f = np.sqrt(fx * fx + fy * fy)
    f[0, 0] = 1.0
    amp = 1.0 / f ** 2.1
    amp[0, 0] = 0.0
    phase = nrng.random(amp.shape) * 2 * np.pi
    spec = amp * (np.cos(phase) + 1j * np.sin(phase))
    return _norm(np.fft.irfft2(spec, s=(gh, gw)))


def _erode(h, nrng, drops, steps=48, inertia=0.08, capacity=6.0, erode=0.35, deposit=0.25, evap=0.02,
           gravity=4.0):
    """Vectorised droplet erosion. Returns (height, flow) where flow counts droplet visits."""
    gh, gw = h.shape
    flow = np.zeros_like(h)
    batch = 8192
    for b0 in range(0, drops, batch):
        n = min(batch, drops - b0)
        x = nrng.uniform(1, gw - 2, n)
        y = nrng.uniform(1, gh - 2, n)
        dx = np.zeros(n)
        dy = np.zeros(n)
        vel = np.ones(n)
        water = np.ones(n)
        sed = np.zeros(n)
        alive = np.ones(n, bool)
        for _ in range(steps):
            ix = np.clip(x.astype(np.int32), 0, gw - 2)
            iy = np.clip(y.astype(np.int32), 0, gh - 2)
            u, v = x - ix, y - iy
            h00, h10 = h[iy, ix], h[iy, ix + 1]
            h01, h11 = h[iy + 1, ix], h[iy + 1, ix + 1]
            gx = (h10 - h00) * (1 - v) + (h11 - h01) * v
            gy = (h01 - h00) * (1 - u) + (h11 - h10) * u
            hc = h00 * (1 - u) * (1 - v) + h10 * u * (1 - v) + h01 * (1 - u) * v + h11 * u * v
            dx = dx * inertia - gx * (1 - inertia)
            dy = dy * inertia - gy * (1 - inertia)
            ln = np.hypot(dx, dy) + 1e-12
            dx, dy = dx / ln, dy / ln
            nx, ny = x + dx, y + dy
            out = (nx < 1) | (nx >= gw - 2) | (ny < 1) | (ny >= gh - 2)
            alive &= ~out
            nx, ny = np.clip(nx, 1, gw - 2.001), np.clip(ny, 1, gh - 2.001)
            jx, jy = nx.astype(np.int32), ny.astype(np.int32)
            uu, vv = nx - jx, ny - jy
            hn = (h[jy, jx] * (1 - uu) * (1 - vv) + h[jy, jx + 1] * uu * (1 - vv)
                  + h[jy + 1, jx] * (1 - uu) * vv + h[jy + 1, jx + 1] * uu * vv)
            dh = hn - hc
            cap = np.maximum(-dh, 0.002) * vel * water * capacity
            up = dh > 0
            # deposit: going uphill fill the pit, or drop the excess over capacity
            dep = np.where(up, np.minimum(dh, sed), np.maximum(sed - cap, 0) * deposit)
            # never dig deeper than the drop to the next cell (no pits, no runaway)
            ero = np.where(up | (sed > cap), 0.0, np.minimum((cap - sed) * erode, 0.5 * np.maximum(-dh, 0)))
            change = (dep - ero) * alive
            delta = np.zeros_like(h)
            np.add.at(delta, (iy, ix), change * (1 - u) * (1 - v))
            np.add.at(delta, (iy, ix + 1), change * u * (1 - v))
            np.add.at(delta, (iy + 1, ix), change * (1 - u) * v)
            np.add.at(delta, (iy + 1, ix + 1), change * u * v)
            # many droplets share a cell: cap the joint change per step so they cannot dig a shaft
            h += np.clip(delta, -0.08, 0.08)
            np.add.at(flow, (iy, ix), water * alive)
            sed = sed - dep + ero
            vel = np.minimum(np.sqrt(np.maximum(vel * vel + (-dh) * gravity, 0.0)), 6.0)
            water *= (1 - evap)
            x, y = nx, ny
            if not alive.any():
                break
    return h, flow


def gen_erosion(W, H, seed, pal, out_svg):
    """Hydraulic erosion: rain droplets carve valleys, ridges and a dendritic river network."""
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "lab", "HYDRAULIC EROSION // DROPLET TRANSPORT ON FRACTAL TERRAIN",
                       "SEDIMENT CAPACITY + INERTIA + EVAPORATION")
    sc = c.sc
    if HAS_NUMPY:
        nrng = np.random.default_rng(seed)
        gw, gh = _sim_dims(c, 320)
        h = _fbm_np(gw, gh, nrng)
        # raise a massif in the middle so water drains outwards
        yy, xx = np.mgrid[0:gh, 0:gw]
        cx, cy = gw * rng.uniform(0.35, 0.65), gh * rng.uniform(0.35, 0.65)
        dome = np.exp(-(((xx - cx) / (gw * 0.45)) ** 2 + ((yy - cy) / (gh * 0.45)) ** 2))
        h = _norm(h * 0.65 + dome * 0.55) * gw * 0.08
        h0 = h.copy()
        h, flow = _erode(h, nrng, drops=int(gw * gh * 1.6))
        carved = _box_blur(h0 - h, 1)
        h = _norm(_box_blur(h, 1))
        flow = np.log1p(_box_blur(flow, 1))
        lo, hi_ = np.percentile(flow, 55), np.percentile(flow, 99.6)
        flow = np.clip((flow - lo) / (hi_ - lo + 1e-9), 0, 1)
        # hillshade from the NW, 315 deg / 45 deg
        gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * gw * 0.06
        gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * gh * 0.06
        shade = _norm(np.clip((-gx - gy) / np.sqrt(1 + gx * gx + gy * gy), -1, 1))
        hg, fg, sg, cg = h.tolist(), flow.tolist(), shade.tolist(), _norm(carved).tolist()
    else:
        gw, gh = _sim_dims(c, 120)
        hg = _fallback_field(gw, gh, seed)
        fg = [[max(0.0, 1 - abs(v - 0.5) * 8) for v in r] for r in hg]
        sg, cg = hg, fg
    dark = is_dark(pal)
    low, high = mix(pal["water"], pal["bg_center"], 0.35), mix(pal["secondary"], pal["text"], 0.25)
    stops = [low, mix(pal["secondary"], pal["bg_center"], 0.35), pal["secondary"], high]
    box = (c.x0, c.y0, c.cw, c.ch)
    n_bands = 9
    for i in range(n_bands):
        lv = 0.08 + i / n_bands * 0.85
        d = iso_path(hg, *box, lv)
        if d:
            c.add(f'<path d="{d}" fill="{ramp(stops, i / (n_bands - 1))}" fill-rule="evenodd" opacity="0.30"/>')
    shade_col = "#000000" if not dark else pal["bg_edge"]
    for lv, op in ((0.25, 0.18), (0.4, 0.12)):
        d = iso_path([[1 - v for v in r] for r in sg], *box, 1 - lv)
        if d:
            c.add(f'<path d="{d}" fill="{shade_col}" fill-rule="evenodd" opacity="{op}"/>')
    hi = "#FFFFFF" if not dark else pal["text"]
    d = iso_path(sg, *box, 0.72)
    if d:
        c.add(f'<path d="{d}" fill="{hi}" fill-rule="evenodd" opacity="0.10"/>')
    contours = []
    for i in range(1, 28):
        d = iso_path(hg, *box, i / 28, closed_fill=False)
        if d:
            major = i % 5 == 0
            contours.append(f'<path d="{d}" fill="none" stroke="{pal["contour_major"] if major else pal["contour_minor"]}" '
                            f'stroke-width="{(1.1 if major else 0.55) * sc:.2f}" opacity="{0.75 if major else 0.45}"/>')
    c.add('<g id="layer-contours">' + "".join(contours) + "</g>")
    # erosion scars (where most material left) and the river network (droplet flow)
    d = iso_path(cg, *box, 0.45)
    if d:
        c.add(f'<path d="{d}" fill="{pal["accent"]}" fill-rule="evenodd" opacity="0.12"/>')
    for lv, w, op in ((0.55, 1.2, 0.55), (0.68, 2.0, 0.75), (0.8, 3.0, 0.9)):
        d = iso_path(fg, *box, lv)
        if d:
            c.add(f'<path d="{d}" fill="{pal["water"]}" fill-rule="evenodd" opacity="{op * 0.6:.2f}" '
                  f'stroke="{mix(pal["water"], hi, 0.3)}" stroke-width="{w * 0.4 * sc:.2f}" stroke-opacity="{op:.2f}"/>')
    d = iso_path(fg, *box, 0.62, closed_fill=False)
    if d:
        c.add(f'<path class="flow-stream" d="{d}" fill="none" stroke="{mix(pal["water"], hi, 0.6)}" '
              f'stroke-width="{0.9 * sc:.2f}" stroke-dasharray="{6 * sc:.1f},{14 * sc:.1f}" opacity="0.7"/>')
    c.render(out_svg)


# ----------------------------------------------------------------------------- 2. crystal growth

def _lap(a):
    return np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1) - 4 * a


def _kobayashi(gw, gh, rng, nrng, seeds, steps, snaps):
    dx, dt = 0.03, 1e-4
    tau, epsbar, delta, j = 3e-4, 0.01, rng.uniform(0.035, 0.05), 6
    alpha, gamma, K, Teq = 0.9, 10.0, rng.uniform(1.75, 2.0), 1.0
    phi = np.zeros((gh, gw))
    T = np.zeros((gh, gw))
    yy, xx = np.mgrid[0:gh, 0:gw]
    owner = np.zeros((gh, gw), dtype=np.int32)
    best = np.full((gh, gw), np.inf)
    for k, (sx, sy, _th) in enumerate(seeds):
        d2 = (xx - sx) ** 2 + (yy - sy) ** 2
        phi[d2 < 9] = 1.0
        closer = d2 < best
        owner[closer] = k
        best = np.minimum(best, d2)
    theta0 = np.array([s[2] for s in seeds])[owner]
    shots = []
    for step in range(1, steps + 1):
        lap_phi = _lap(phi) / (dx * dx)
        lap_T = _lap(T) / (dx * dx)
        phix = (np.roll(phi, -1, 1) - np.roll(phi, 1, 1)) / (2 * dx)
        phiy = (np.roll(phi, -1, 0) - np.roll(phi, 1, 0)) / (2 * dx)
        theta = np.arctan2(phiy, phix)
        eps = epsbar * (1 + delta * np.cos(j * (theta - theta0)))
        epsd = -epsbar * j * delta * np.sin(j * (theta - theta0))
        a1 = eps * epsd * phix
        a2 = eps * epsd * phiy
        term1 = (np.roll(a1, -1, 0) - np.roll(a1, 1, 0)) / (2 * dx)
        term2 = -(np.roll(a2, -1, 1) - np.roll(a2, 1, 1)) / (2 * dx)
        m = alpha / np.pi * np.arctan(gamma * (Teq - T))
        noise = 0.012 * phi * (1 - phi) * (nrng.random(phi.shape) - 0.5)
        dphi = dt / tau * (term1 + term2 + eps * eps * lap_phi + phi * (1 - phi) * (phi - 0.5 + m) + noise)
        phi = phi + dphi
        T = T + dt * lap_T + K * dphi
        if step in snaps:
            shots.append(phi.copy())
    return phi, T, shots


def gen_crystal(W, H, seed, pal, out_svg):
    """Dendritic solidification: Kobayashi phase-field ice crystals growing into undercooled water."""
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "CRYSTAL GROWTH // KOBAYASHI PHASE-FIELD DENDRITES",
                       "SIX-FOLD ANISOTROPY + LATENT HEAT DIFFUSION")
    sc = c.sc
    if HAS_NUMPY:
        nrng = np.random.default_rng(seed)
        # ~300 x 170 cells whatever the orientation, so crystals keep their size on portrait canvases
        aspect = c.cw / max(1.0, c.ch)
        gw = int(round(math.sqrt(300 * 170 * aspect)))
        gh = int(round(gw / aspect))
        mx, my = (0.14, 0.3) if gw >= gh else (0.3, 0.14)
        n = rng.randint(3, 5)
        seeds = []
        while len(seeds) < n:
            sx, sy = rng.uniform(gw * mx, gw * (1 - mx)), rng.uniform(gh * my, gh * (1 - my))
            if all((sx - a) ** 2 + (sy - b) ** 2 > (max(gw, gh) * 0.24) ** 2 for a, b, _t in seeds):
                seeds.append((sx, sy, rng.uniform(0, math.pi / 3)))
            elif rng.random() < 0.02:
                break
        steps = 1150
        snaps = {int(steps * f) for f in (0.3, 0.45, 0.6, 0.75, 0.88)}
        phi, T, shots = _kobayashi(gw, gh, rng, nrng, seeds, steps, snaps)
        pg = np.clip(phi, 0, 1).tolist()
        tg = _norm(_box_blur(T, 2)).tolist()
        shots = [np.clip(s, 0, 1).tolist() for s in shots]
    else:
        gw, gh = _sim_dims(c, 120)
        pg = [[max(0.0, math.cos(6 * math.atan2(j - gh / 2, i - gw / 2)) * 0.3 + 1
                   - math.hypot(i - gw / 2, j - gh / 2) / (gh * 0.4)) for i in range(gw)] for j in range(gh)]
        tg, shots = pg, []
    box = (c.x0, c.y0, c.cw, c.ch)
    ice = mix(pal["secondary"], pal["text"], 0.35)
    # the melt: latent-heat halo around the growing crystals
    for i, lv in enumerate((0.15, 0.3, 0.45, 0.6)):
        d = iso_path(tg, *box, lv)
        if d:
            c.add(f'<path d="{d}" fill="{ramp([pal["water"], pal["secondary"]], i / 3)}" fill-rule="evenodd" '
                  f'opacity="{0.05 + 0.03 * i:.2f}"/>')
    d = iso_path(tg, *box, 0.22, closed_fill=False)
    if d:
        c.add(f'<path class="flow-stream" d="{d}" fill="none" stroke="{pal["accent"]}" stroke-width="{0.7 * sc:.2f}" '
              f'stroke-dasharray="{3 * sc:.1f},{9 * sc:.1f}" opacity="0.45"/>')
    # growth history: the crystal outline at earlier times, like tree rings
    rings = []
    for k, sgrid in enumerate(shots):
        d = iso_path(sgrid, *box, 0.5, closed_fill=False)
        if d:
            rings.append(f'<path d="{d}" fill="none" stroke="{mix(pal["bg_center"], pal["secondary"], 0.3 + 0.12 * k)}" '
                         f'stroke-width="{0.8 * sc:.2f}" opacity="{0.55 + 0.08 * k:.2f}"/>')
    for lv, op, col in ((0.5, 0.55, mix(pal["secondary"], pal["bg_center"], 0.2)), (0.8, 0.5, ice),
                        (0.97, 0.6, mix(ice, "#FFFFFF", 0.4))):
        d = iso_path(pg, *box, lv)
        if d:
            c.add(f'<path d="{d}" fill="{col}" fill-rule="evenodd" opacity="{op}" stroke="{ice}" '
                  f'stroke-width="{0.5 * sc:.2f}" stroke-opacity="0.6"/>')
    # growth history on top of the ice: earlier outlines read like growth rings
    c.add('<g id="layer-contours">' + "".join(rings) + "</g>")
    c.render(out_svg)


# ----------------------------------------------------------------------------- 3. magnetic field

def gen_magnetic(W, H, seed, pal, out_svg):
    """Iron filings around bar magnets: magnetophoresis chains the filings, then they align with B."""
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "lab", "MAGNETOSTATICS // IRON FILINGS AROUND BAR MAGNETS",
                       "DIPOLE SUPERPOSITION + MAGNETOPHORESIS ALONG GRAD |B|²")
    sc = c.sc
    nm = rng.randint(2, 4)
    mags = []   # (cx, cy, angle, half_length, half_width, strength)
    tries = 0
    while len(mags) < nm and tries < 400:
        tries += 1
        L = rng.uniform(0.13, 0.21) * min(c.cw, c.ch)
        cx, cy = rng.uniform(c.x0 + c.cw * 0.2, c.x0 + c.cw * 0.8), rng.uniform(c.y0 + c.ch * 0.25, c.y0 + c.ch * 0.75)
        if all(math.hypot(cx - m[0], cy - m[1]) > (L + m[3]) * 1.5 for m in mags):
            mags.append((cx, cy, rng.uniform(0, 2 * math.pi), L, L * rng.uniform(0.18, 0.26),
                         rng.choice((1.0, 1.0, -1.0)) * rng.uniform(0.8, 1.2)))
    # each bar magnet = a north and a south "charge" at its pole faces (Gilbert model)
    poles = []
    for cx, cy, a, L, _w, s in mags:
        ux, uy = math.cos(a), math.sin(a)
        poles.append((cx + ux * L * 0.9, cy + uy * L * 0.9, s))
        poles.append((cx - ux * L * 0.9, cy - uy * L * 0.9, -s))
    soft = (6 * sc) ** 2

    def inside(x, y, pad=1.0):
        for cx, cy, a, L, w, _s in mags:
            ux, uy = math.cos(a), math.sin(a)
            px, py = x - cx, y - cy
            if abs(px * ux + py * uy) < L * pad and abs(-px * uy + py * ux) < w * pad:
                return True
        return False

    filings = []
    if HAS_NUMPY:
        nrng = np.random.default_rng(seed)
        n = int(26000 * max(0.6, min(1.6, c.cw * c.ch / (2400 * 1300))))
        x = nrng.uniform(c.x0, c.x0 + c.cw, n)
        y = nrng.uniform(c.y0, c.y0 + c.ch, n)
        P = np.array(poles)

        def bfield(px, py):
            dx = px[:, None] - P[None, :, 0]
            dy = py[:, None] - P[None, :, 1]
            r2 = dx * dx + dy * dy + soft
            inv = P[None, :, 2] / (r2 * np.sqrt(r2))
            return (dx * inv).sum(1), (dy * inv).sum(1)
        e = 2.0 * sc
        for _ in range(16):   # magnetophoresis: drift up the gradient of |B|^2, limited per step
            bx1, by1 = bfield(x + e, y)
            bx0, by0 = bfield(x - e, y)
            gx = (bx1 * bx1 + by1 * by1 - bx0 * bx0 - by0 * by0) / (2 * e)
            bx1, by1 = bfield(x, y + e)
            bx0, by0 = bfield(x, y - e)
            gy = (bx1 * bx1 + by1 * by1 - bx0 * bx0 - by0 * by0) / (2 * e)
            g = np.hypot(gx, gy) + 1e-30
            ref = np.percentile(g, 70)
            stepl = np.minimum(g / ref, 1.0) * 1.3 * sc
            x = x + gx / g * stepl
            y = y + gy / g * stepl
        bx, by = bfield(x, y)
        bm = np.hypot(bx, by) + 1e-30
        lb = np.log(bm)
        lb = (lb - np.percentile(lb, 5)) / (np.percentile(lb, 99) - np.percentile(lb, 5) + 1e-9)
        ux, uy = bx / bm, by / bm
        jit = nrng.normal(0, 0.1, n)
        for i in range(n):
            if not (c.x0 < x[i] < c.x0 + c.cw and c.y0 < y[i] < c.y0 + c.ch) or inside(x[i], y[i], 1.15):
                continue
            ln = (5.0 + 9.0 * min(1.0, max(0.0, float(lb[i])))) * sc
            ca, sa = math.cos(jit[i]), math.sin(jit[i])
            dxu, dyu = ux[i] * ca - uy[i] * sa, ux[i] * sa + uy[i] * ca
            filings.append((float(x[i]), float(y[i]), dxu * ln, dyu * ln, float(lb[i])))
    else:
        for _ in range(4000):
            px, py = rng.uniform(c.x0, c.x0 + c.cw), rng.uniform(c.y0, c.y0 + c.ch)
            if inside(px, py, 1.15):
                continue
            ex = ey = 0.0
            for qx, qy, q in poles:
                dx, dy = px - qx, py - qy
                r2 = dx * dx + dy * dy + soft
                ex += q * dx / r2 ** 1.5
                ey += q * dy / r2 ** 1.5
            m = math.hypot(ex, ey) + 1e-30
            filings.append((px, py, ex / m * 6 * sc, ey / m * 6 * sc, 0.5))

    ink = pal["text"]
    groups = {0: [], 1: [], 2: []}
    for px, py, vx, vy, s in filings:
        k = 0 if s < 0.35 else (1 if s < 0.7 else 2)
        groups[k].append(f"M {px - vx / 2:.1f},{py - vy / 2:.1f} l {vx:.1f},{vy:.1f}")
    for k, (op, w) in enumerate(((0.45, 1.0), (0.65, 1.25), (0.85, 1.5))):
        if groups[k]:
            c.add(f'<path d="{" ".join(groups[k])}" stroke="{mix(pal["muted"], ink, 0.5 + 0.25 * k)}" '
                  f'stroke-width="{max(0.9, w * sc):.2f}" stroke-linecap="round" opacity="{op}"/>')

    # a few traced field lines from the north faces (RK4), animated in the live views
    lines = []
    step = 4.0 * sc
    for cx, cy, a, L, w, s in mags:
        sign = 1.0 if s > 0 else -1.0
        nx, ny = cx + math.cos(a) * L * 0.9 * sign, cy + math.sin(a) * L * 0.9 * sign
        for li in range(9):
            ang = a + (0 if sign > 0 else math.pi) + (li - 4) * 0.28
            x0, y0 = nx + math.cos(ang) * w * 1.2, ny + math.sin(ang) * w * 1.2
            pts = [(x0, y0)]
            xx, yy = x0, y0

            def dirn(px, py):
                ex = ey = 0.0
                for qx, qy, q in poles:
                    dx, dy = px - qx, py - qy
                    r2 = dx * dx + dy * dy + soft
                    ex += q * dx / r2 ** 1.5
                    ey += q * dy / r2 ** 1.5
                m = math.hypot(ex, ey) + 1e-30
                return ex / m, ey / m
            for it in range(900):
                k1 = dirn(xx, yy)
                k2 = dirn(xx + k1[0] * step / 2, yy + k1[1] * step / 2)
                k3 = dirn(xx + k2[0] * step / 2, yy + k2[1] * step / 2)
                k4 = dirn(xx + k3[0] * step, yy + k3[1] * step)
                xx += (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]) / 6 * step
                yy += (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]) / 6 * step
                if it % 3 == 2:
                    pts.append((xx, yy))
                if inside(xx, yy, 1.0) or not (c.x0 - 30 * sc < xx < c.x0 + c.cw + 30 * sc
                                               and c.y0 - 30 * sc < yy < c.y0 + c.ch + 30 * sc):
                    break
            if len(pts) > 4:
                lines.append(catmull_rom_svg(pts))
    if lines:
        c.add(f'<path class="flow-stream" d="{" ".join(lines)}" fill="none" stroke="{pal["accent"]}" '
              f'stroke-width="{0.9 * sc:.2f}" stroke-dasharray="{10 * sc:.1f},{8 * sc:.1f}" opacity="0.55"/>')

    # the magnets themselves: red north half, blue-grey south half
    north, south = pal["accent"], pal["secondary"]
    for cx, cy, a, L, w, s in mags:
        deg = math.degrees(a)
        nfill, sfill = (north, south) if s > 0 else (south, north)
        g = (f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({deg:.2f})">'
             f'<rect x="{-L:.1f}" y="{-w:.1f}" width="{2 * L:.1f}" height="{2 * w:.1f}" rx="{w * 0.25:.1f}" '
             f'fill="{sfill}"/>'
             f'<rect x="0" y="{-w:.1f}" width="{L:.1f}" height="{2 * w:.1f}" rx="{w * 0.25:.1f}" fill="{nfill}"/>'
             f'<rect x="{-L:.1f}" y="{-w:.1f}" width="{2 * L:.1f}" height="{2 * w:.1f}" rx="{w * 0.25:.1f}" '
             f'fill="none" stroke="{ink}" stroke-width="{1.2 * sc:.2f}" opacity="0.6"/>'
             f'<text x="{L * 0.55:.1f}" y="{w * 0.38:.1f}" text-anchor="middle" font-family="JetBrains Mono, monospace" '
             f'font-weight="700" font-size="{w * 1.05:.1f}" fill="{pal["bg_center"]}">N</text>'
             f'<text x="{-L * 0.55:.1f}" y="{w * 0.38:.1f}" text-anchor="middle" font-family="JetBrains Mono, monospace" '
             f'font-weight="700" font-size="{w * 1.05:.1f}" fill="{pal["bg_center"]}">S</text></g>')
        if s < 0:   # flipped magnet: north is on the other end
            g = g.replace(">N</text>", ">§</text>").replace(">S</text>", ">N</text>").replace(">§</text>", ">S</text>")
        c.add(g)
    c.render(out_svg)
