"""Simulation driver: every engine's geometry is carried by a physical simulation.

Engines that are simulations in their own right (Physarum, stable fluids, Lenia, ...) are left
alone. Every other engine produces its design as the *initial condition*; the driver then runs a
physical simulation over the canvas and transports the artwork's geometry through it:

* ``fluid``  - Stam stable fluids with vorticity confinement. Every point of every path is
               advected along the flow for a fixed time (Lagrangian transport), which marbles
               lines the way ink is carried on water (suminagashi / ebru).
* ``wave``   - 2D wave equation excited by droplets; geometry is displaced along the refracted
               ray direction of the rippled surface, like a pattern seen through moving water.
* ``nbody``  - softened N-body gravity integrated with leapfrog; a lattice of test particles
               falls through the moving potential and the artwork is carried with the tidal flow.

The simulation produces a flow map ``D(x, y)`` sampled on a grid; geometry inside
``<g id="sim-stage">`` is moved by ``D``. Curves are rebuilt from cubic pieces whose tangents are
carried by the Jacobian of the deformation, so everything bends smoothly (no kinks); in the
``wave`` mode straight segments stay straight and only their vertices move. HUD and frame stay
untouched; text labels ride along without being distorted.
"""

import math
import os
import random
import re

try:
    import numpy as np
    HAS_NUMPY = True
except Exception:  # pragma: no cover
    np = None
    HAS_NUMPY = False

from .composer import write_svg

SIM_DRIVE_DEFAULT = 0.6

# How the simulation is allowed to move the artwork (GUI "Look", CLI --sim-look):
#   pattern     no drive: the engine's clean geometric design, exactly as drawn
#   hybrid      only the broad swell of the simulation moves the corners: lines stay straight,
#               shapes stay joined and nearly square, the whole design gently breathes
#   simulation  the flow bends the shapes (marbling, gravity); wave scenes keep straight edges
#   auto        hybrid for the geometric (wave) engines, simulation for the others
SIM_LOOKS = ("auto", "pattern", "hybrid", "simulation")
SIM_LOOK_DEFAULT = "auto"

# engines that already are simulations: the driver never touches them
NATIVE_SIM = {
    "physarum", "fluid", "galaxy", "lenia", "caustics", "phyllotaxis", "cymatics", "lsystem",
    "attractor", "field_lines", "reaction", "boids", "dla", "lorenz3d", "mycelium", "gravity", "map", "dunes",
    "erosion", "crystal", "magnetic", "ants", "lightning", "growth", "canopy",
}

# which simulation carries which engine, and its relative amplitude
_MODE = {
    # marbled by fluid transport
    "opart": ("fluid", 1.0), "moire": ("fluid", 1.0), "spirograph": ("fluid", 0.9),
    "spiro_guilloche": ("fluid", 0.9), "lissajous": ("fluid", 0.9), "engraving": ("fluid", 0.8),
    "hilbert": ("fluid", 0.8), "maze": ("fluid", 0.7), "truchet": ("fluid", 0.8),
    "celtic_knot": ("fluid", 0.7), "plasma": ("fluid", 1.0), "ridge": ("fluid", 0.6),
    "flowfield": ("fluid", 0.8), "vortex": ("fluid", 0.9), "ukiyoe": ("fluid", 0.6),
    "circle_pack": ("fluid", 0.7), "voronoi": ("fluid", 0.7), "stained": ("fluid", 0.6),
    "julia": ("fluid", 0.7), "escher": ("fluid", 0.6), "hyperbolic": ("fluid", 0.7),
    "pulsar": ("fluid", 0.5), "aurora": ("fluid", 0.5), "abyss": ("fluid", 0.6),
    "biolume": ("fluid", 0.7), "world": ("fluid", 0.4), "metatron": ("fluid", 0.6),
    "smith_chart": ("fluid", 0.6),
    # seen through a rippling water surface
    "bauhaus": ("wave", 1.0), "brutalism": ("wave", 0.9), "iso3d": ("wave", 0.8),
    "icosahedron": ("wave", 0.8), "penrose": ("wave", 0.9), "girih": ("wave", 0.9),
    "origami": ("wave", 0.9), "cyber_circuit": ("wave", 0.8), "circuit": ("wave", 0.6),
    "city": ("wave", 0.5), "chrono": ("wave", 0.6), "turbine": ("wave", 0.6),
    "astrolabe_pro": ("wave", 0.6), "torus_knot": ("wave", 0.9), "mobius": ("wave", 0.9),
    "klein3d": ("wave", 0.9), "seismo": ("wave", 0.7), "cybernet": ("wave", 0.5),
    "topo_classic": ("wave", 0.8), "diffraction": ("wave", 0.8), "ripple": ("wave", 1.0),
    "retrowave": ("wave", 0.6),
    # carried by gravity
    "astro": ("nbody", 0.7), "orbital": ("nbody", 0.6), "kepler_orrery": ("nbody", 0.6),
    "lensing": ("nbody", 1.0), "quantum": ("nbody", 0.8), "feynman": ("nbody", 0.8),
    "magnetosphere": ("nbody", 0.7), "sonar": ("nbody", 0.6),
}

# maximum displacement (fraction of the short canvas side) at strength 1.0
_AMP = {"fluid": 0.060, "wave": 0.024, "nbody": 0.045}

_SKIP_BLOCKS = {"defs", "clipPath", "mask", "pattern", "linearGradient", "radialGradient",
                "filter", "marker", "symbol", "style", "script", "title", "desc", "metadata"}


def sim_mode_for(engine: str):
    """Return (mode, gain) for an engine, or (None, 0) if it is a native simulation."""
    if engine in NATIVE_SIM:
        return None, 0.0
    return _MODE.get(engine, ("fluid", 0.6))


# ----------------------------------------------------------------------------- simulations

def _bilinear(field, xs, ys):
    gh, gw = field.shape
    xs = np.clip(xs, 0, gw - 1.001)
    ys = np.clip(ys, 0, gh - 1.001)
    x0 = xs.astype(np.int32)
    y0 = ys.astype(np.int32)
    fx, fy = xs - x0, ys - y0
    return ((field[y0, x0] * (1 - fx) + field[y0, x0 + 1] * fx) * (1 - fy)
            + (field[y0 + 1, x0] * (1 - fx) + field[y0 + 1, x0 + 1] * fx) * fy)


def _flowmap_fluid(gw, gh, rng, travel):
    """Advect a lattice through a stable-fluids velocity field; return displacement in cells."""
    from .engines_next import _fluid_field
    u, v = _fluid_field(gw, gh, rng.randint(0, 1 << 30), rng)
    spd = np.sqrt(u * u + v * v)
    vref = float(np.percentile(spd, 95)) + 1e-9
    steps = 48
    dt = travel / (vref * steps)
    yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float64)
    px, py = xx.copy(), yy.copy()
    for _ in range(steps):  # midpoint (RK2) Lagrangian transport
        k1u, k1v = _bilinear(u, px, py), _bilinear(v, px, py)
        mx, my = px + 0.5 * dt * k1u, py + 0.5 * dt * k1v
        px = px + dt * _bilinear(u, mx, my)
        py = py + dt * _bilinear(v, mx, my)
    return px - xx, py - yy


def _flowmap_wave(gw, gh, rng, travel):
    """Wave equation from droplets -> refraction offsets of the rippled surface."""
    h = np.zeros((gh, gw))
    hp = np.zeros((gh, gw))
    yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float64)
    drops = [(rng.uniform(0, gw), rng.uniform(0, gh), rng.uniform(0.6, 1.0) * rng.choice((-1, 1)),
              rng.uniform(2.0, 4.5), rng.randint(0, 60)) for _ in range(rng.randint(3, 7))]
    c2 = 0.24
    for step in range(110):
        for dx, dy, amp, rad, t0 in drops:
            if step == t0:
                h += amp * np.exp(-((xx - dx) ** 2 + (yy - dy) ** 2) / (2 * rad * rad))
        lap = np.roll(h, 1, 0) + np.roll(h, -1, 0) + np.roll(h, 1, 1) + np.roll(h, -1, 1) - 4 * h
        hn = (2 * h - hp + c2 * lap) * 0.997
        hp, h = h, hn
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
    m = float(np.percentile(np.hypot(gx, gy), 98)) + 1e-9
    return -gx / m * travel, -gy / m * travel


def _flowmap_nbody(gw, gh, rng, travel):
    """Leapfrog N-body: test particles fall through the potential of orbiting masses."""
    n = rng.randint(2, 4)
    cx, cy = gw * 0.5, gh * 0.5
    bodies = []
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.12, 0.32) * gw
        bodies.append([cx + r * math.cos(a), cy + r * math.sin(a) * 0.6,
                       -math.sin(a) * 0.35, math.cos(a) * 0.35, rng.uniform(0.5, 1.5)])
    yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float64)
    px, py = xx.copy(), yy.copy()
    vx, vy = np.zeros_like(px), np.zeros_like(py)
    soft2 = (0.06 * gw) ** 2
    G = 6.0
    dt = 0.5
    for _ in range(60):
        ax, ay = np.zeros_like(px), np.zeros_like(py)
        for bx, by, _, _, m in bodies:
            dx, dy = bx - px, by - py
            inv = m / (dx * dx + dy * dy + soft2) ** 1.5
            ax += G * dx * inv
            ay += G * dy * inv
        vx += ax * dt
        vy += ay * dt
        px += vx * dt
        py += vy * dt
        # the masses orbit their common centre (simple leapfrog with mutual attraction)
        for b in bodies:
            fx = fy = 0.0
            for o in bodies:
                if o is b:
                    continue
                dx, dy = o[0] - b[0], o[1] - b[1]
                inv = o[4] / (dx * dx + dy * dy + soft2) ** 1.5
                fx += G * dx * inv
                fy += G * dy * inv
            fx += (cx - b[0]) * 0.002
            fy += (cy - b[1]) * 0.002
            b[2] += fx * dt
            b[3] += fy * dt
        for b in bodies:
            b[0] += b[2] * dt
            b[1] += b[3] * dt
    dx, dy = px - xx, py - yy
    mag = np.hypot(dx, dy)
    # saturate gently: near the masses the flow wraps, far away it only bends
    ref = float(np.percentile(mag, 90)) + 1e-9
    scale = travel / ref
    sat = np.tanh(mag * scale / (travel * 1.6)) * travel * 1.6 / (mag * scale + 1e-9)
    return dx * scale * sat, dy * scale * sat


def _flowmap_fallback(gw, gh, rng, travel):
    """Pure-Python curl-of-noise transport when numpy is unavailable."""
    from .geometry import fbm_2d
    seed = rng.randint(0, 99999)
    e = 0.05
    out_x = [[0.0] * gw for _ in range(gh)]
    out_y = [[0.0] * gw for _ in range(gh)]
    for j in range(gh):
        for i in range(gw):
            x, y = i / gw * 3.0, j / gw * 3.0
            ax = (fbm_2d(x, y + e, seed, 3) - fbm_2d(x, y - e, seed, 3)) / (2 * e)
            ay = -(fbm_2d(x + e, y, seed, 3) - fbm_2d(x - e, y, seed, 3)) / (2 * e)
            out_x[j][i], out_y[j][i] = ax * travel * 0.5, ay * travel * 0.5
    return out_x, out_y


def simulate_flowmap(W, H, seed, mode, strength):
    """Run the simulation; return (gw, gh, cell, Dx, Dy) with D in pixels as nested lists."""
    rng = random.Random(seed * 7919 + 17)
    gw = 160 if HAS_NUMPY else 48
    gh = max(8, int(round(gw * H / W)))
    cell = W / (gw - 1)
    travel_px = _AMP.get(mode, 0.05) * min(W, H) * strength
    travel = travel_px / cell
    if HAS_NUMPY:
        fn = {"fluid": _flowmap_fluid, "wave": _flowmap_wave, "nbody": _flowmap_nbody}[mode]
        dx, dy = fn(gw, gh, rng, travel)
        # pin the canvas edge: the flow fades out over a margin so full-bleed art never tears open
        yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float64)
        edge = np.minimum(np.minimum(xx, gw - 1 - xx), np.minimum(yy, gh - 1 - yy)) / (0.07 * gw)
        wgt = np.clip(edge, 0, 1)
        wgt = wgt * wgt * (3 - 2 * wgt)
        return gw, gh, cell, (dx * wgt * cell).tolist(), (dy * wgt * cell).tolist()
    dx, dy = _flowmap_fallback(gw, gh, rng, travel)
    marg = 0.07 * gw

    def wf(i, j):
        e = max(0.0, min(1.0, min(i, gw - 1 - i, j, gh - 1 - j) / marg))
        return e * e * (3 - 2 * e)
    return (gw, gh, cell, [[v * cell * wf(i, j) for i, v in enumerate(r)] for j, r in enumerate(dx)],
            [[v * cell * wf(i, j) for i, v in enumerate(r)] for j, r in enumerate(dy)])


# ----------------------------------------------------------------------------- geometry

_NUM = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
_CMD = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
_ATTR = re.compile(r'([\w:.-]+)\s*=\s*"([^"]*)"')
_TAG = re.compile(r"<(/?)([A-Za-z][\w:.-]*)((?:[^>\"']|\"[^\"]*\"|'[^']*')*?)(/?)>")


def _arc_to_cubics(x1, y1, rx, ry, phi, fa, fs, x2, y2):
    """SVG elliptical arc (endpoint form) -> list of cubic segments (c1, c2, end)."""
    if (x1 == x2 and y1 == y2):
        return []
    if rx == 0 or ry == 0:
        return [((x1, y1), (x2, y2), (x2, y2))]
    rx, ry = abs(rx), abs(ry)
    cp, sp = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    dx2, dy2 = (x1 - x2) / 2, (y1 - y2) / 2
    x1p, y1p = cp * dx2 + sp * dy2, -sp * dx2 + cp * dy2
    lam = (x1p / rx) ** 2 + (y1p / ry) ** 2
    if lam > 1:
        s = math.sqrt(lam)
        rx, ry = rx * s, ry * s
    num = rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p
    den = rx * rx * y1p * y1p + ry * ry * x1p * x1p
    co = math.sqrt(max(0.0, num / den)) if den else 0.0
    if fa == fs:
        co = -co
    cxp, cyp = co * rx * y1p / ry, -co * ry * x1p / rx
    cx = cp * cxp - sp * cyp + (x1 + x2) / 2
    cy = sp * cxp + cp * cyp + (y1 + y2) / 2

    def ang(ux, uy, vx, vy):
        a = math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
        return a

    t1 = ang(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dt = ang((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not fs and dt > 0:
        dt -= 2 * math.pi
    elif fs and dt < 0:
        dt += 2 * math.pi
    nseg = max(1, int(math.ceil(abs(dt) / (math.pi / 2) - 1e-9)))
    d = dt / nseg
    k = 4.0 / 3.0 * math.tan(d / 4)
    out = []

    def pt(t):
        ct, st = math.cos(t), math.sin(t)
        return (cx + rx * ct * cp - ry * st * sp, cy + rx * ct * sp + ry * st * cp)

    def der(t):
        ct, st = math.cos(t), math.sin(t)
        return (-rx * st * cp - ry * ct * sp, -rx * st * sp + ry * ct * cp)

    t = t1
    for _ in range(nseg):
        p0, p3 = pt(t), pt(t + d)
        d0, d3 = der(t), der(t + d)
        out.append(((p0[0] + k * d0[0], p0[1] + k * d0[1]), (p3[0] - k * d3[0], p3[1] - k * d3[1]), p3))
        t += d
    out[-1] = (out[-1][0], out[-1][1], (x2, y2))
    return out


def parse_path(d):
    """Parse SVG path data into absolute subpaths: list of (start, [segments], closed).

    A segment is ('L', (x, y)) or ('C', c1, c2, (x, y)).
    """
    toks = _CMD.findall(d)
    subs = []
    cur = None
    x = y = 0.0
    sx = sy = 0.0
    lastc = None   # last cubic control point (for S)
    lastq = None   # last quadratic control point (for T)
    i, n = 0, len(toks)
    cmd = None

    def num():
        nonlocal i
        v = float(toks[i])
        i += 1
        return v

    while i < n:
        t = toks[i]
        if t[0].isalpha():
            cmd = t
            i += 1
            if cmd in "Zz":
                if cur is not None:
                    cur[2] = True
                    x, y = sx, sy
                    cur = None
                lastc = lastq = None
                continue
        elif cmd is None:
            i += 1
            continue
        try:
            rel = cmd.islower()
            c = cmd.upper()
            ox, oy = (x, y) if rel else (0.0, 0.0)
            if c == "M":
                x, y = num() + ox, num() + oy
                sx, sy = x, y
                cur = [(x, y), [], False]
                subs.append(cur)
                cmd = "l" if rel else "L"
                lastc = lastq = None
                continue
            if cur is None:
                cur = [(x, y), [], False]
                subs.append(cur)
                sx, sy = x, y
            if c == "L":
                x, y = num() + ox, num() + oy
                cur[1].append(("L", (x, y)))
                lastc = lastq = None
            elif c == "H":
                x = num() + ox
                cur[1].append(("L", (x, y)))
                lastc = lastq = None
            elif c == "V":
                y = num() + oy
                cur[1].append(("L", (x, y)))
                lastc = lastq = None
            elif c == "C":
                c1 = (num() + ox, num() + oy)
                c2 = (num() + ox, num() + oy)
                x, y = num() + ox, num() + oy
                cur[1].append(("C", c1, c2, (x, y)))
                lastc, lastq = c2, None
            elif c == "S":
                c1 = (2 * x - lastc[0], 2 * y - lastc[1]) if lastc else (x, y)
                c2 = (num() + ox, num() + oy)
                x, y = num() + ox, num() + oy
                cur[1].append(("C", c1, c2, (x, y)))
                lastc, lastq = c2, None
            elif c in "QT":
                if c == "Q":
                    q = (num() + ox, num() + oy)
                else:
                    q = (2 * x - lastq[0], 2 * y - lastq[1]) if lastq else (x, y)
                ex, ey = num() + ox, num() + oy
                c1 = (x + 2 / 3 * (q[0] - x), y + 2 / 3 * (q[1] - y))
                c2 = (ex + 2 / 3 * (q[0] - ex), ey + 2 / 3 * (q[1] - ey))
                cur[1].append(("C", c1, c2, (ex, ey)))
                x, y = ex, ey
                lastq, lastc = q, None
            elif c == "A":
                rx, ry, phi = num(), num(), num()
                fa, fs = int(num()), int(num())
                ex, ey = num() + ox, num() + oy
                for c1, c2, e in _arc_to_cubics(x, y, rx, ry, phi, fa, fs, ex, ey):
                    cur[1].append(("C", c1, c2, e))
                x, y = ex, ey
                lastc = lastq = None
            else:
                i += 1
        except (IndexError, ValueError):
            break
    return subs


def _ellipse_subpath(cx, cy, rx, ry):
    k = 0.5522847498
    return [(cx + rx, cy), [
        ("C", (cx + rx, cy + k * ry), (cx + k * rx, cy + ry), (cx, cy + ry)),
        ("C", (cx - k * rx, cy + ry), (cx - rx, cy + k * ry), (cx - rx, cy)),
        ("C", (cx - rx, cy - k * ry), (cx - k * rx, cy - ry), (cx, cy - ry)),
        ("C", (cx + k * rx, cy - ry), (cx + rx, cy - k * ry), (cx + rx, cy)),
    ], True]


def _parse_transform(s):
    """SVG transform list -> affine (a, b, c, d, e, f)."""
    m = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", s or ""):
        v = [float(t) for t in _NUM.findall(args)]
        if name == "translate":
            t = (1, 0, 0, 1, v[0] if v else 0, v[1] if len(v) > 1 else 0)
        elif name == "scale":
            sx = v[0] if v else 1
            t = (sx, 0, 0, v[1] if len(v) > 1 else sx, 0, 0)
        elif name == "rotate":
            a = math.radians(v[0] if v else 0)
            ca, sa = math.cos(a), math.sin(a)
            if len(v) >= 3:
                cx, cy = v[1], v[2]
                t = (ca, sa, -sa, ca, cx - ca * cx + sa * cy, cy - sa * cx - ca * cy)
            else:
                t = (ca, sa, -sa, ca, 0, 0)
        elif name == "matrix" and len(v) == 6:
            t = tuple(v)
        elif name == "skewX" and v:
            t = (1, 0, math.tan(math.radians(v[0])), 1, 0, 0)
        elif name == "skewY" and v:
            t = (1, math.tan(math.radians(v[0])), 0, 1, 0, 0)
        else:
            continue
        m = _mul(m, t)
    return m


def _mul(m, t):
    a, b, c, d, e, f = m
    A, B, C, D, E, F = t
    return (a * A + c * B, b * A + d * B, a * C + c * D, b * C + d * D, a * E + c * F + e, b * E + d * F + f)


class _Driver:
    """Moves geometry by a displacement field D(x, y) and keeps it smooth.

    Every moved curve is rebuilt from cubic pieces whose control points are carried by the local
    Jacobian of the deformation (I + grad D), so tangents stay continuous across pieces: bent
    lines and ellipses come out as smooth curves, with no kinks or "broken" joins. With ``rigid``
    (geometric scenes seen through rippling water), straight segments keep their straightness:
    only their end points ride the simulation.
    """

    def __init__(self, gw, gh, cell, dx, dy, seg_px, rigid=False):
        self.gw, self.gh, self.cell = gw, gh, cell
        self.dx, self.dy = dx, dy
        self.seg = seg_px
        self.rigid = rigid
        self.points = 0
        self.jac = None
        if HAS_NUMPY:
            ax, ay = np.asarray(dx, dtype=np.float64), np.asarray(dy, dtype=np.float64)
            # derivative fields of D (per pixel), sampled on the same grid
            self.jac = [g.tolist() for g in (np.gradient(ax, cell, axis=1), np.gradient(ax, cell, axis=0),
                                             np.gradient(ay, cell, axis=1), np.gradient(ay, cell, axis=0))]

    def _locate(self, x, y):
        fx = x / self.cell
        fy = y / self.cell
        if fx < 0:
            fx = 0.0
        elif fx > self.gw - 1.001:
            fx = self.gw - 1.001
        if fy < 0:
            fy = 0.0
        elif fy > self.gh - 1.001:
            fy = self.gh - 1.001
        i, j = int(fx), int(fy)
        return i, j, fx - i, fy - j

    @staticmethod
    def _bil(f, i, j, tx, ty):
        r0, r1 = f[j], f[j + 1]
        return (r0[i] * (1 - tx) + r0[i + 1] * tx) * (1 - ty) + (r1[i] * (1 - tx) + r1[i + 1] * tx) * ty

    def disp(self, x, y):
        i, j, tx, ty = self._locate(x, y)
        return self._bil(self.dx, i, j, tx, ty), self._bil(self.dy, i, j, tx, ty)

    def frame(self, p, m, inv):
        """New position of local point p, plus the local linear map (2x2) of the deformation."""
        a, b, c, d, e, f = m
        wx, wy = a * p[0] + c * p[1] + e, b * p[0] + d * p[1] + f
        i, j, tx, ty = self._locate(wx, wy)
        ux, uy = self._bil(self.dx, i, j, tx, ty), self._bil(self.dy, i, j, tx, ty)
        self.points += 1
        q = (p[0] + inv[0] * ux + inv[2] * uy, p[1] + inv[1] * ux + inv[3] * uy)
        if self.jac is None:
            return q, None
        jxx, jxy, jyx, jyy = (self._bil(g, i, j, tx, ty) for g in self.jac)
        # world Jacobian I + J, pulled back to local coordinates: inv * (I + J) * M
        w00, w01, w10, w11 = 1 + jxx, jxy, jyx, 1 + jyy
        m00, m01, m10, m11 = a, c, b, d
        t00, t01 = w00 * m00 + w01 * m10, w00 * m01 + w01 * m11
        t10, t11 = w10 * m00 + w11 * m10, w10 * m01 + w11 * m11
        i00, i01, i10, i11 = inv[0], inv[2], inv[1], inv[3]
        L = (i00 * t00 + i01 * t10, i00 * t01 + i01 * t11, i10 * t00 + i11 * t10, i10 * t01 + i11 * t11)
        return q, L

    def move(self, p, m, inv):
        return self.frame(p, m, inv)[0]

    @staticmethod
    def _apply(L, v):
        return (L[0] * v[0] + L[1] * v[1], L[2] * v[0] + L[3] * v[1])

    def _hermite(self, parts, a, ta, b, tb, m, inv):
        """Cubic from a to b with (local) end tangents ta, tb, carried through the deformation."""
        qa, La = self.frame(a, m, inv)
        qb, Lb = self.frame(b, m, inv)
        if La is None:
            ca = (qa[0] + ta[0], qa[1] + ta[1])
            cb = (qb[0] - tb[0], qb[1] - tb[1])
        else:
            va, vb = self._apply(La, ta), self._apply(Lb, tb)
            ca = (qa[0] + va[0], qa[1] + va[1])
            cb = (qb[0] - vb[0], qb[1] - vb[1])
        parts.append("C %.1f,%.1f %.1f,%.1f %.1f,%.1f" % (ca + cb + qb))

    def drive_subpaths(self, subs, m):
        a, b, c, d = m[:4]
        det = a * d - b * c
        if abs(det) < 1e-12:
            return None
        inv = (d / det, -b / det, -c / det, a / det)
        scale = math.sqrt(abs(det)) or 1.0
        seg = self.seg / scale
        out = []
        for start, segs, closed in subs:
            if self.rigid:
                segs = _merge_collinear(start, segs)
            segs = _smooth_runs(start, segs, closed)
            p = start
            parts = ["M %.1f,%.1f" % self.move(p, m, inv)]
            for s in segs:
                if s[0] == "L":
                    q = s[1]
                    ln = math.hypot(q[0] - p[0], q[1] - p[1])
                    if self.rigid or ln < seg * 0.75:
                        # straight walls stay straight: only the end point rides the flow
                        parts.append("L %.1f,%.1f" % self.move(q, m, inv))
                        p = q
                        continue
                    k = min(48, max(1, int(ln / (seg * 1.6))))
                    tan = ((q[0] - p[0]) / (3 * k), (q[1] - p[1]) / (3 * k))
                    for t in range(k):
                        u0, u1 = t / k, (t + 1) / k
                        pa = (p[0] + (q[0] - p[0]) * u0, p[1] + (q[1] - p[1]) * u0)
                        pb = (p[0] + (q[0] - p[0]) * u1, p[1] + (q[1] - p[1]) * u1)
                        self._hermite(parts, pa, tan, pb, tan, m, inv)
                    p = q
                else:
                    _, c1, c2, q = s
                    ln = (math.hypot(c1[0] - p[0], c1[1] - p[1]) + math.hypot(c2[0] - c1[0], c2[1] - c1[1])
                          + math.hypot(q[0] - c2[0], q[1] - c2[1]))
                    k = min(24, max(1, int(ln / (seg * 3.0))))
                    p0 = p
                    for t in range(k):
                        u0, u1 = t / k, (t + 1) / k
                        sa, sb, sc_, sd = _sub_cubic(p0, c1, c2, q, u0, u1)
                        self._hermite(parts, sa, (sb[0] - sa[0], sb[1] - sa[1]),
                                      sd, (sd[0] - sc_[0], sd[1] - sc_[1]), m, inv)
                    p = q
            if closed:
                parts.append("Z")
            out.append(" ".join(parts))
        return " ".join(out)


_SMOOTH_MIN, _SMOOTH_MAX = math.radians(0.6), math.radians(38.0)


def _smooth_runs(start, segs, closed):
    """Turn sampled curves (runs of short L steps that turn gently) into Catmull-Rom cubics.

    Engines draw orbits, contours and flow lines as polylines; under a flow map the facets would
    show as a "broken line". Gentle vertices (0.6 deg to 38 deg of turn, similar step lengths) get
    smooth tangents; sharp corners and straight walls (no turn) are left exactly as they are.
    """
    n = len(segs)
    if n < 3 or any(sg[0] != "L" for sg in segs):
        return segs
    pts = [start] + [sg[1] for sg in segs]
    ring = closed or math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 1e-6
    if ring and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 1e-6:
        core = pts[:-1]
    else:
        core = pts
    m = len(core)

    def nb(i, d):
        j = i + d
        if ring:
            return core[j % m]
        return core[j] if 0 <= j < m else None

    smooth = [False] * len(pts)
    for i in range(len(pts)):
        ci = i % m if ring else i
        if not ring and (ci == 0 or ci == m - 1):
            continue
        a, b, c = nb(ci, -1), core[ci], nb(ci, 1)
        if a is None or c is None:
            continue
        l1, l2 = math.hypot(b[0] - a[0], b[1] - a[1]), math.hypot(c[0] - b[0], c[1] - b[1])
        if l1 < 1e-9 or l2 < 1e-9 or max(l1, l2) > 3.0 * min(l1, l2):
            continue
        t = abs(math.atan2((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]),
                           (b[0] - a[0]) * (c[0] - b[0]) + (b[1] - a[1]) * (c[1] - b[1])))
        smooth[i] = _SMOOTH_MIN < t < _SMOOTH_MAX
    if sum(smooth) < 2:
        return segs

    def tangent(i, sign):
        ci = i % m if ring else i
        a, c = nb(ci, -1), nb(ci, 1)
        b = core[ci]
        v = ((c[0] - a[0]) / 6.0, (c[1] - a[1]) / 6.0)
        # keep the handle no longer than half of the neighbouring step (no overshoot)
        ref = math.hypot((c if sign > 0 else a)[0] - b[0], (c if sign > 0 else a)[1] - b[1]) * 0.5
        ln = math.hypot(*v)
        if ln > ref > 0:
            v = (v[0] * ref / ln, v[1] * ref / ln)
        return v

    out = []
    for k in range(n):
        p, q = pts[k], pts[k + 1]
        s0, s1 = smooth[k], smooth[k + 1]
        if not (s0 or s1):
            out.append(segs[k])
            continue
        lin = ((q[0] - p[0]) / 3.0, (q[1] - p[1]) / 3.0)
        t0 = tangent(k, 1) if s0 else lin
        t1 = tangent(k + 1, -1) if s1 else lin
        out.append(("C", (p[0] + t0[0], p[1] + t0[1]), (q[0] - t1[0], q[1] - t1[1]), q))
    return out


def _merge_collinear(start, segs):
    """Join straight runs drawn as several L steps into one segment, so a rigid drive keeps the
    whole run straight (instead of a straight chain whose joints each move their own way)."""
    out, p = [], start
    for sg in segs:
        if sg[0] == "L" and out and out[-1][0] == "L":
            a = out[-2][-1] if len(out) > 1 else start
            b, c = out[-1][1], sg[1]
            ux, uy, vx, vy = b[0] - a[0], b[1] - a[1], c[0] - b[0], c[1] - b[1]
            lu, lv = math.hypot(ux, uy), math.hypot(vx, vy)
            if lu > 1e-9 and lv > 1e-9 and abs(ux * vy - uy * vx) / (lu * lv) < 0.01 and ux * vx + uy * vy > 0:
                out[-1] = ("L", c)
                p = c
                continue
        out.append(sg)
        p = sg[-1]
    return out


_POLY_RE = re.compile(r'<(polyline|polygon)\b([^>]*?)\bpoints="([^"]*)"([^>]*?)(/?)>')


def smooth_polylines(svg):
    """Redraw sampled curves (polylines that turn gently) as smooth cubic paths.

    Corners and straight runs stay exactly as drawn, so only the faceting goes away.
    Used for every picture, with or without the simulation drive.
    """
    def fix(mt):
        name, pre, pts_s, post, selfc = mt.groups()
        v = [float(t) for t in _NUM.findall(pts_s)]
        if len(v) < 12 or len(v) % 2:
            return mt.group(0)
        pts = list(zip(v[0::2], v[1::2]))
        segs = [("L", q) for q in pts[1:]]
        closed = name == "polygon"
        new = _smooth_runs(pts[0], segs, closed)
        if new is segs:
            return mt.group(0)
        d = ["M %.1f,%.1f" % pts[0]]
        for sg in new:
            if sg[0] == "L":
                d.append("L %.1f,%.1f" % sg[1])
            else:
                d.append("C %.1f,%.1f %.1f,%.1f %.1f,%.1f" % (sg[1] + sg[2] + sg[3]))
        if closed:
            d.append("Z")
        return '<path%s d="%s"%s%s>' % (pre, " ".join(d), post, selfc)
    return _POLY_RE.sub(fix, svg)


def _bez(p0, p1, p2, p3, t):
    mt = 1 - t
    return (mt * mt * mt * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t * t * t * p3[0],
            mt * mt * mt * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t * t * t * p3[1])


def _bezd(p0, p1, p2, p3, t):
    mt = 1 - t
    return (3 * mt * mt * (p1[0] - p0[0]) + 6 * mt * t * (p2[0] - p1[0]) + 3 * t * t * (p3[0] - p2[0]),
            3 * mt * mt * (p1[1] - p0[1]) + 6 * mt * t * (p2[1] - p1[1]) + 3 * t * t * (p3[1] - p2[1]))


def _sub_cubic(p0, p1, p2, p3, u0, u1):
    a, b = _bez(p0, p1, p2, p3, u0), _bez(p0, p1, p2, p3, u1)
    da, db = _bezd(p0, p1, p2, p3, u0), _bezd(p0, p1, p2, p3, u1)
    h = (u1 - u0) / 3.0
    return (a, (a[0] + da[0] * h, a[1] + da[1] * h), (b[0] - db[0] * h, b[1] - db[1] * h), b)


def _fnum(v, default=0.0):
    try:
        return float(_NUM.match(v.strip()).group(0))
    except Exception:
        return default


def _drive_stage(inner, drv, stage_w, stage_h):
    out = []
    pos = 0
    mstack = [(1.0, 0.0, 0.0, 1.0, 0.0, 0.0)]
    tagstack = []          # (name, renamed_to or None, pushed_matrix, skip)
    skip_depth = 0
    for mt in _TAG.finditer(inner):
        out.append(inner[pos:mt.start()])
        pos = mt.end()
        closing, name, attrs, selfc = mt.group(1), mt.group(2), mt.group(3), mt.group(4)
        whole = mt.group(0)
        if closing:
            if tagstack:
                nm, renamed, pushed, sk = tagstack.pop()
                if pushed:
                    mstack.pop()
                if sk:
                    skip_depth -= 1
                if renamed:
                    whole = f"</{renamed}>"
            out.append(whole)
            continue
        if name.startswith("!") or name.startswith("?"):
            out.append(whole)
            continue
        a = dict(_ATTR.findall(attrs))
        local = _parse_transform(a["transform"]) if "transform" in a else None
        m = _mul(mstack[-1], local) if local else mstack[-1]
        skip_here = name in _SKIP_BLOCKS or a.get("data-sim") == "static"
        renamed = None
        if skip_depth == 0 and not skip_here:
            new = _drive_element(name, attrs, a, m, drv, stage_w, stage_h, bool(selfc))
            if new is not None:
                whole, renamed = new
                if selfc:
                    renamed = None
        out.append(whole)
        if not selfc:
            tagstack.append((name, renamed, True, skip_here))
            mstack.append(m)
            if skip_here:
                skip_depth += 1
    out.append(inner[pos:])
    return "".join(out)


def _drive_element(name, attrs, a, m, drv, stage_w, stage_h, selfc):
    """Return (new_tag_text, renamed_closing_tag) or None to keep the element unchanged."""
    if name == "path" and "d" in a:
        subs = parse_path(a["d"])
        if not subs:
            return None
        d = drv.drive_subpaths(subs, m)
        if d is None:
            return None
        return _rebuild("path", attrs, {"d": d}, (), selfc), None
    if name == "line":
        p0 = (_fnum(a.get("x1", "0")), _fnum(a.get("y1", "0")))
        p1 = (_fnum(a.get("x2", "0")), _fnum(a.get("y2", "0")))
        d = drv.drive_subpaths([[p0, [("L", p1)], False]], m)
        if d is None:
            return None
        # a <line> is never filled, but a <path> would inherit fill: pin it to none
        return _rebuild("path", attrs, {"d": d, "fill": "none"}, ("x1", "y1", "x2", "y2"), selfc), "path"
    if name in ("polyline", "polygon") and "points" in a:
        v = [float(t) for t in _NUM.findall(a["points"])]
        if len(v) < 4:
            return None
        pts = list(zip(v[0::2], v[1::2]))
        d = drv.drive_subpaths([[pts[0], [("L", q) for q in pts[1:]], name == "polygon"]], m)
        if d is None:
            return None
        return _rebuild("path", attrs, {"d": d}, ("points",), selfc), "path"
    if name in ("circle", "ellipse"):
        cx, cy = _fnum(a.get("cx", "0")), _fnum(a.get("cy", "0"))
        if name == "circle":
            rx = ry = _fnum(a.get("r", "0"))
        else:
            rx, ry = _fnum(a.get("rx", "0")), _fnum(a.get("ry", "0"))
        if rx <= 0 or ry <= 0:
            return None
        scale = math.sqrt(abs(m[0] * m[3] - m[1] * m[2])) or 1.0
        if max(rx, ry) * scale < drv.seg * 1.2:
            # small dot: carried as a particle, shape preserved
            a_, b_, c_, d_ = m[:4]
            det = a_ * d_ - b_ * c_
            if abs(det) < 1e-12:
                return None
            inv = (d_ / det, -b_ / det, -c_ / det, a_ / det)
            nx, ny = drv.move((cx, cy), m, inv)
            return _rebuild(name, attrs, {"cx": f"{nx:.1f}", "cy": f"{ny:.1f}"}, (), selfc), None
        d = drv.drive_subpaths([_ellipse_subpath(cx, cy, rx, ry)], m)
        if d is None:
            return None
        return _rebuild("path", attrs, {"d": d}, ("cx", "cy", "r", "rx", "ry"), selfc), "path"
    if name == "rect":
        x, y = _fnum(a.get("x", "0")), _fnum(a.get("y", "0"))
        w, h = _fnum(a.get("width", "0")), _fnum(a.get("height", "0"))
        if "%" in a.get("width", "") or w <= 0 or h <= 0:
            return None
        if w >= stage_w * 0.9 and h >= stage_h * 0.9:
            return None  # backgrounds stay put
        rx = _fnum(a.get("rx", a.get("ry", "0")))
        ry = _fnum(a.get("ry", a.get("rx", "0")))
        rx, ry = min(rx, w / 2), min(ry, h / 2)
        if rx > 0 and ry > 0:
            dd = (f"M {x + rx},{y} L {x + w - rx},{y} A {rx},{ry} 0 0 1 {x + w},{y + ry} L {x + w},{y + h - ry} "
                  f"A {rx},{ry} 0 0 1 {x + w - rx},{y + h} L {x + rx},{y + h} A {rx},{ry} 0 0 1 {x},{y + h - ry} "
                  f"L {x},{y + ry} A {rx},{ry} 0 0 1 {x + rx},{y} Z")
            subs = parse_path(dd)
        else:
            subs = [[(x, y), [("L", (x + w, y)), ("L", (x + w, y + h)), ("L", (x, y + h))], True]]
        d = drv.drive_subpaths(subs, m)
        if d is None:
            return None
        return _rebuild("path", attrs, {"d": d}, ("x", "y", "width", "height", "rx", "ry"), selfc), "path"
    if name == "text" and "x" in a and "y" in a and " " not in a["x"].strip():
        a_, b_, c_, d_ = m[:4]
        det = a_ * d_ - b_ * c_
        if abs(det) < 1e-12:
            return None
        inv = (d_ / det, -b_ / det, -c_ / det, a_ / det)
        nx, ny = drv.move((_fnum(a["x"]), _fnum(a["y"])), m, inv)
        return _rebuild("text", attrs, {"x": f"{nx:.1f}", "y": f"{ny:.1f}"}, (), selfc), None
    return None


def _rebuild(name, attrs, new, drop, selfc):
    kept = [(k, v) for k, v in _ATTR.findall(attrs) if k not in new and k not in drop]
    s = f"<{name}" + "".join(f' {k}="{v}"' for k, v in kept) + "".join(f' {k}="{v}"' for k, v in new.items())
    return s + ("/>" if selfc else ">")


# ----------------------------------------------------------------------------- entry point

def drive_svg(svg_path: str, engine: str, seed: int, strength: float = 0.6, look: str = SIM_LOOK_DEFAULT) -> dict:
    """Transport the artwork in ``svg_path`` through the engine's simulation (in place).

    Returns a small report dict: {"mode", "points", "skipped"}.
    """
    mode, gain = sim_mode_for(engine)
    strength = max(0.0, min(1.5, float(strength or 0.0)))
    style = drive_style(mode, look)
    if style is None or strength <= 0.0 or not os.path.exists(svg_path):
        return {"mode": mode, "points": 0, "skipped": True}
    from .postprocess import _find_group
    with open(svg_path, "r", encoding="utf-8") as fh:
        svg = fh.read()
    span = _find_group(svg, "sim-stage")
    if not span:
        return {"mode": mode, "points": 0, "skipped": True}
    W, H = svg_size(svg)
    flow = simulate_flowmap(W, H, seed, mode, strength * gain)
    svg, points = drive_svg_text(svg, flow, span=span, size=(W, H), style=style)
    write_svg(svg_path, svg)
    return {"mode": mode, "points": points, "skipped": False, "style": style}


def svg_size(svg):
    mw = re.search(r'<svg\b[^>]*\bwidth="([\d.]+)"[^>]*\bheight="([\d.]+)"', svg)
    return (float(mw.group(1)), float(mw.group(2))) if mw else (1920.0, 1080.0)


def _low_pass(field, passes=3):
    """Keep only the broad swell of a displacement field (a wide blur, edges stay pinned)."""
    if not HAS_NUMPY:
        return field
    a = np.asarray(field, dtype=np.float64)
    gh, gw = a.shape
    r = max(2, min(gw, gh) // 6)
    for _ in range(passes):
        for axis in (0, 1):
            pad = [(0, 0), (0, 0)]
            pad[axis] = (r, r)
            b = np.pad(a, pad, mode="edge")
            cs = np.cumsum(b, axis=axis, dtype=np.float64)
            cs = np.concatenate([np.zeros_like(cs.take([0], axis=axis)), cs], axis=axis)
            n = a.shape[axis]
            hi = cs.take(np.arange(2 * r + 1, 2 * r + 1 + n), axis=axis)
            lo = cs.take(np.arange(0, n), axis=axis)
            a = (hi - lo) / (2 * r + 1)
    # keep the frame still, as the raw simulation does
    ramp_x = np.minimum(1.0, np.minimum(np.arange(gw), np.arange(gw)[::-1]) / max(1.0, gw * 0.08))
    ramp_y = np.minimum(1.0, np.minimum(np.arange(gh), np.arange(gh)[::-1]) / max(1.0, gh * 0.08))
    return (a * ramp_y[:, None] * ramp_x[None, :]).tolist()


def _low_pass_pair(dx, dy, keep=0.6):
    """Low-pass both components, then restore part of the original reach (a broad, visible swell)."""
    if not HAS_NUMPY:
        return dx, dy
    lx, ly = np.asarray(_low_pass(dx)), np.asarray(_low_pass(dy))
    peak = float(np.hypot(np.asarray(dx, dtype=np.float64), np.asarray(dy, dtype=np.float64)).max())
    low = float(np.hypot(lx, ly).max())
    if low > 1e-9 and peak > 0:
        k = min(12.0, keep * peak / low)
        lx, ly = lx * k, ly * k
    return lx.tolist(), ly.tolist()


def rigid_for(mode):
    """Geometric scenes seen through water keep straight lines straight; marbling bends them."""
    return mode == "wave"


def drive_style(mode, look=SIM_LOOK_DEFAULT):
    """How to drive for a simulation ``mode`` and a ``look``: None (leave as drawn), "smooth",
    "rigid" or "deform"."""
    look = look if look in SIM_LOOKS else SIM_LOOK_DEFAULT
    if mode is None or look == "pattern":
        return None
    if look == "hybrid":
        return "smooth"
    if look == "simulation":
        return "rigid" if mode == "wave" else "deform"
    return "smooth" if mode == "wave" else "deform"


def drive_svg_text(svg, flow, span=None, size=None, rigid=False, style=None):
    """Move the geometry of ``<g id="sim-stage">`` in ``svg`` by a flow map.

    ``flow`` is ``(gw, gh, cell, dx, dy)`` as returned by :func:`simulate_flowmap` (dx/dy may be
    nested lists or 2D numpy arrays). ``style`` is "deform" (bend everything smoothly), "rigid"
    (straight segments stay straight) or "smooth" (rigid, driven by only the broad, low-frequency
    part of the flow); without it, ``rigid`` picks between the first two.
    Returns ``(new_svg, points_moved)``.
    """
    if span is None:
        from .postprocess import _find_group
        span = _find_group(svg, "sim-stage")
        if not span:
            return svg, 0
    W, H = size or svg_size(svg)
    gw, gh, cell, dx, dy = flow
    if hasattr(dx, "tolist"):
        dx, dy = dx.tolist(), dy.tolist()
    inner = svg[span[1]:span[2]]
    sc = min(W, H) / 1080.0
    # densify finer on light scenes, coarser on very heavy ones (keeps files and rsvg fast)
    seg = 9.0 * sc * max(1.0, (len(inner) / 2.5e6) ** 0.5)
    style = style or ("rigid" if rigid else "deform")
    if style == "smooth":
        dx, dy = _low_pass_pair(dx, dy)
    drv = _Driver(gw, gh, cell, dx, dy, seg, rigid=style in ("rigid", "smooth"))
    new_inner = _drive_stage(inner, drv, W, H)
    return svg[:span[1]] + new_inner + svg[span[2]:], drv.points
