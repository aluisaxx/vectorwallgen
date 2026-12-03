from collections import deque
import math
import random
from .geometry import (
    HAS_NUMPY, marching_squares, chain_segments, catmull_rom_svg,
    fbm_2d, curl_noise_2d
)
from .composer import CanvasComposer

if HAS_NUMPY:
    import numpy as np

def gen_vortex(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "lab", "VORTEX-DYNAMICS // 2D BIOT-SAVART", "INCOMPRESSIBLE FLUID ADVECTION")
    sc = c.sc
    vortices = [(rng.uniform(0.12, 0.88) * W, rng.uniform(0.14, 0.86) * H, rng.uniform(14000, 38000) * sc * rng.choice([-1.0, 1.0]), rng.uniform(28, 65) * sc) for _ in range(14)]
    paths_a, paths_b, paths_c = [], [], []
    dt = 0.85
    for p_i in range(420):
        px = rng.uniform(c.x0 + 20 * sc, c.x0 + c.cw - 20 * sc)
        py = rng.uniform(c.y0 + 20 * sc, c.y0 + c.ch - 20 * sc)
        pts = [(px, py)]
        speed_acc = 0.0

        def vel(x, y):
            ux, uy = 0.0, 0.0
            for vx, vy, gamma, core in vortices:
                dx, dy = x - vx, y - vy
                r2 = dx * dx + dy * dy + core * core
                factor = gamma / (2.0 * math.pi * r2)
                ux += -dy * factor
                uy += dx * factor
            return ux, uy

        for _ in range(65):
            u1, v1 = vel(px, py)
            mx, my = px + 0.5 * dt * u1, py + 0.5 * dt * v1
            u2, v2 = vel(mx, my)
            px += dt * u2
            py += dt * v2
            speed_acc += math.hypot(u2, v2)
            if not (c.x0 < px < c.x0 + c.cw and c.y0 < py < c.y0 + c.ch):
                break
            pts.append((px, py))

        if len(pts) >= 8:
            d_str = catmull_rom_svg(pts[::2])
            avg_v = speed_acc / len(pts)
            if avg_v > 6.5 * sc:
                paths_a.append(d_str)
            elif p_i % 2 == 0:
                paths_b.append(d_str)
            else:
                paths_c.append(d_str)

    if paths_c:
        c.add(f'<path d="{" ".join(paths_c)}" fill="none" stroke="{pal["muted"]}" stroke-width="{0.85*sc:.2f}" opacity="0.45"/>')
    if paths_b:
        c.add(f'<path class="flow-stream" d="{" ".join(paths_b)}" fill="none" stroke="{pal["secondary"]}" stroke-width="{1.25*sc:.2f}" stroke-dasharray="18,12" opacity="0.68"/>')
    if paths_a:
        c.add(f'<path class="traffic-flow" d="{" ".join(paths_a)}" fill="none" stroke="{pal["accent"]}" stroke-width="{1.75*sc:.2f}" stroke-dasharray="22,16" opacity="0.86"/>')
    for vx, vy, gamma, core in vortices:
        col = pal["accent"] if gamma > 0 else pal["secondary"]
        c.add(f'<circle class="orbit-body" data-cx="{vx:.1f}" data-cy="{vy:.1f}" data-period="{22 if gamma>0 else -22}" cx="{vx:.1f}" cy="{vy:.1f}" r="{core*0.35:.1f}" fill="none" stroke="{col}" stroke-width="{1.1*sc:.2f}" stroke-dasharray="3,3" opacity="0.75"/>')
        c.add(f'<circle cx="{vx:.1f}" cy="{vy:.1f}" r="{3.2*sc:.1f}" fill="{col}"/>')
    c.render(out_svg)


def gen_attractor(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "STRANGE ATTRACTOR // PHASE-SPACE DENSITY", "NONLINEAR DYNAMICAL SYSTEM")
    sc = c.sc
    presets = [(-1.4, 1.6, 1.0, 0.7), (1.7, 1.7, 0.6, 1.2), (-1.7, 1.8, -0.9, -0.4), (-1.8, -2.0, -0.5, -0.9), (1.4, -2.3, 2.4, -2.1)]
    base_a, base_b, base_c, base_d = rng.choice(presets)
    a, b = base_a + rng.uniform(-0.14, 0.14), base_b + rng.uniform(-0.14, 0.14)
    cc, d = base_c + rng.uniform(-0.14, 0.14), base_d + rng.uniform(-0.14, 0.14)

    gw, gh = 220, 130
    hist = [[0] * gw for _ in range(gh)]
    x, y, max_hit = 0.1, 0.1, 1
    for step in range(180000):
        nx = math.sin(a * y) + cc * math.cos(a * x)
        ny = math.sin(b * x) + d * math.cos(b * y)
        x, y = nx, ny
        if step > 100:
            gx = int(((x + 2.8) / 5.6) * (gw - 1))
            gy = int(((y + 2.8) / 5.6) * (gh - 1))
            if 0 <= gx < gw and 0 <= gy < gh:
                v = hist[gy][gx] + 1
                hist[gy][gx] = v
                if v > max_hit:
                    max_hit = v

    cw_cell, ch_cell = c.cw / gw, c.ch / gh
    low_dots, mid_dots, high_dots = [], [], []
    log_max = math.log(max_hit + 1.0)
    for j in range(gh):
        cy_p = c.y0 + (j + 0.5) * ch_cell
        for i in range(gw):
            hits = hist[j][i]
            if hits == 0:
                continue
            cx_p = c.x0 + (i + 0.5) * cw_cell
            norm = math.log(hits + 1.0) / log_max
            r = (0.8 + norm * 3.8) * sc
            if norm > 0.68:
                high_dots.append(f'<circle cx="{cx_p:.1f}" cy="{cy_p:.1f}" r="{r:.2f}"/>')
            elif norm > 0.34:
                mid_dots.append(f'<circle cx="{cx_p:.1f}" cy="{cy_p:.1f}" r="{r:.2f}"/>')
            else:
                low_dots.append(f'<circle cx="{cx_p:.1f}" cy="{cy_p:.1f}" r="{r*0.75:.2f}"/>')
    if low_dots:
        c.add(f'<g fill="{pal["muted"]}" opacity="0.45">{"".join(low_dots)}</g>')
    if mid_dots:
        c.add(f'<g class="pulse-node" fill="{pal["secondary"]}" opacity="0.72">{"".join(mid_dots)}</g>')
    if high_dots:
        c.add(f'<g fill="{pal["accent"]}" opacity="0.90">{"".join(high_dots)}</g>')
    c.render(out_svg)


def gen_penrose(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "PENROSE P3 // APERIODIC QUASICRYSTAL", "5-FOLD ROTATIONAL SYMMETRY")
    sc = c.sc
    PHI = (1.0 + math.sqrt(5.0)) / 2.0
    cx, cy = W * 0.5, H * 0.5
    radius = math.hypot(W, H) * 0.56
    rot_offset = rng.uniform(0, math.pi * 2)

    triangles = []
    for i in range(10):
        a1 = rot_offset + (2 * i - 1) * math.pi / 10.0
        a2 = rot_offset + (2 * i + 1) * math.pi / 10.0
        B = (cx + radius * math.cos(a1), cy + radius * math.sin(a1))
        C = (cx + radius * math.cos(a2), cy + radius * math.sin(a2))
        if i % 2 == 0:
            B, C = C, B
        triangles.append((0, (cx, cy), B, C))

    for _ in range(6):
        nxt = []
        for shape, A, B, C in triangles:
            if shape == 0:
                P = (A[0] + (B[0] - A[0]) / PHI, A[1] + (B[1] - A[1]) / PHI)
                nxt.append((0, C, P, B))
                nxt.append((1, P, C, A))
            else:
                Q = (B[0] + (A[0] - B[0]) / PHI, B[1] + (A[1] - B[1]) / PHI)
                R = (B[0] + (C[0] - B[0]) / PHI, B[1] + (C[1] - B[1]) / PHI)
                nxt.append((1, R, C, A))
                nxt.append((1, Q, R, B))
                nxt.append((0, R, Q, A))
        triangles = nxt

    thin_polys, thick_polys, arcs_a, arcs_b = [], [], [], []
    for shape, A, B, C in triangles:
        if max(A[0], B[0], C[0]) < c.x0 or min(A[0], B[0], C[0]) > c.x0 + c.cw:
            continue
        if max(A[1], B[1], C[1]) < c.y0 or min(A[1], B[1], C[1]) > c.y0 + c.ch:
            continue
        pts_str = f"{A[0]:.1f},{A[1]:.1f} {B[0]:.1f},{B[1]:.1f} {C[0]:.1f},{C[1]:.1f}"
        if shape == 0:
            thin_polys.append(f'<polygon points="{pts_str}"/>')
            m1, m2 = ((A[0] + B[0]) * 0.5, (A[1] + B[1]) * 0.5), ((A[0] + C[0]) * 0.5, (A[1] + C[1]) * 0.5)
            arcs_a.append(f"M {m1[0]:.1f},{m1[1]:.1f} L {m2[0]:.1f},{m2[1]:.1f}")
        else:
            thick_polys.append(f'<polygon points="{pts_str}"/>')
            m1, m2 = ((B[0] + A[0]) * 0.5, (B[1] + A[1]) * 0.5), ((B[0] + C[0]) * 0.5, (B[1] + C[1]) * 0.5)
            arcs_b.append(f"M {m1[0]:.1f},{m1[1]:.1f} L {m2[0]:.1f},{m2[1]:.1f}")

    c.add(f'<g class="orbit-body" data-cx="{cx:.1f}" data-cy="{cy:.1f}" data-period="240">')
    c.add(f'<g fill="{pal["secondary"]}" fill-opacity="0.16" stroke="{pal["muted"]}" stroke-width="{0.8*sc:.2f}">{"".join(thin_polys)}</g>')
    c.add(f'<g fill="{pal["accent"]}" fill-opacity="0.12" stroke="{pal["muted"]}" stroke-width="{0.8*sc:.2f}">{"".join(thick_polys)}</g>')
    if arcs_a:
        c.add(f'<path d="{" ".join(arcs_a)}" fill="none" stroke="{pal["accent"]}" stroke-width="{1.35*sc:.2f}" opacity="0.72"/>')
    if arcs_b:
        c.add(f'<path d="{" ".join(arcs_b)}" fill="none" stroke="{pal["secondary"]}" stroke-width="{1.15*sc:.2f}" opacity="0.65"/>')
    c.add('</g>')
    c.render(out_svg)


def gen_reaction(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "lab", "TURING MORPHOGENESIS // GRAY-SCOTT PDE", "REACTION-DIFFUSION INSTABILITY")
    sc = c.sc
    nx, ny = 128, 72
    f_rate, k_rate = rng.choice([(0.055, 0.062), (0.037, 0.060), (0.029, 0.057), (0.042, 0.063)])
    Du, Dv = 0.16, 0.08

    if HAS_NUMPY:
        U = np.ones((ny, nx), dtype=np.float64)
        V = np.zeros((ny, nx), dtype=np.float64)
        for _ in range(18):
            sx, sy = rng.randint(10, nx - 11), rng.randint(10, ny - 11)
            U[sy - 3:sy + 4, sx - 3:sx + 4] = 0.50
            V[sy - 3:sy + 4, sx - 3:sx + 4] = 0.25 + rng.uniform(0, 0.1)
        for _ in range(420):
            lapU = np.roll(U, 1, axis=0) + np.roll(U, -1, axis=0) + np.roll(U, 1, axis=1) + np.roll(U, -1, axis=1) - 4.0 * U
            lapV = np.roll(V, 1, axis=0) + np.roll(V, -1, axis=0) + np.roll(V, 1, axis=1) + np.roll(V, -1, axis=1) - 4.0 * V
            uvv = U * V * V
            U = np.clip(U + (Du * lapU - uvv + f_rate * (1.0 - U)), 0.0, 1.0)
            V = np.clip(V + (Dv * lapV + uvv - (f_rate + k_rate) * V), 0.0, 1.0)
        V_field = V
    else:
        U = [[1.0] * nx for _ in range(ny)]
        V = [[0.0] * nx for _ in range(ny)]
        for _ in range(18):
            sx, sy = rng.randint(10, nx - 11), rng.randint(10, ny - 11)
            for dy in range(-3, 4):
                for dx in range(-3, 4):
                    U[sy + dy][sx + dx] = 0.50
                    V[sy + dy][sx + dx] = 0.25 + rng.uniform(0, 0.1)
        for _ in range(420):
            nU, nV = [row[:] for row in U], [row[:] for row in V]
            for y in range(ny):
                ym, yp = (y - 1) % ny, (y + 1) % ny
                rowU, rowV = U[y], V[y]
                for x in range(nx):
                    xm, xp = (x - 1) % nx, (x + 1) % nx
                    u, v = rowU[x], rowV[x]
                    lapU = U[ym][x] + U[yp][x] + rowU[xm] + rowU[xp] - 4.0 * u
                    lapV = V[ym][x] + V[yp][x] + rowV[xm] + rowV[xp] - 4.0 * v
                    uvv = u * v * v
                    nU[y][x] = max(0.0, min(1.0, u + (Du * lapU - uvv + f_rate * (1.0 - u))))
                    nV[y][x] = max(0.0, min(1.0, v + (Dv * lapV + uvv - (f_rate + k_rate) * v)))
            U, V = nU, nV
        V_field = V

    c.add('<g id="layer-contours">')
    for idx_l, lv in enumerate([0.12, 0.18, 0.24, 0.30, 0.36, 0.42]):
        chains = chain_segments(marching_squares(V_field, c.cw, c.ch, lv))
        if not chains:
            continue
        col = pal["accent"] if idx_l in (2, 4) else (pal["secondary"] if idx_l % 2 == 1 else pal["muted"])
        sw = (2.1 if idx_l == 3 else 1.2) * sc
        d_all = [catmull_rom_svg([(p[0] + c.x0, p[1] + c.y0) for p in ch]) for ch in chains]
        c.add(f'<path d="{" ".join(d_all)}" fill="none" stroke="{col}" stroke-width="{sw:.2f}" opacity="0.82"/>')
    c.add('</g>')
    c.render(out_svg)


def gen_voronoi(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "LLOYD RELAXATION // CENTROIDAL VORONOI", "CELLULAR TESSELLATION")
    sc = c.sc
    num_pts = 95
    pts = [(rng.uniform(c.x0 + 40 * sc, c.x0 + c.cw - 40 * sc), rng.uniform(c.y0 + 40 * sc, c.y0 + c.ch - 40 * sc)) for _ in range(num_pts)]
    gx_n, gy_n = 110, 64
    dx, dy = c.cw / gx_n, c.ch / gy_n
    owner = [[0] * gx_n for _ in range(gy_n)]

    for _ in range(3):
        acc_x, acc_y, cnt = [0.0] * num_pts, [0.0] * num_pts, [0] * num_pts
        for j in range(gy_n):
            py = c.y0 + (j + 0.5) * dy
            for i in range(gx_n):
                px = c.x0 + (i + 0.5) * dx
                best_k = min(range(num_pts), key=lambda k: (px - pts[k][0])**2 + (py - pts[k][1])**2)
                owner[j][i] = best_k
                acc_x[best_k] += px
                acc_y[best_k] += py
                cnt[best_k] += 1
        pts = [(acc_x[k] / cnt[k], acc_y[k] / cnt[k]) if cnt[k] > 0 else pts[k] for k in range(num_pts)]

    for j in range(gy_n):
        py = c.y0 + (j + 0.5) * dy
        for i in range(gx_n):
            px = c.x0 + (i + 0.5) * dx
            owner[j][i] = min(range(num_pts), key=lambda k: (px - pts[k][0])**2 + (py - pts[k][1])**2)

    cell_fills = []
    for k, (px, py) in enumerate(pts):
        if k % 5 == 0:
            cell_fills.append(f'<circle class="pulse-node" cx="{px:.1f}" cy="{py:.1f}" r="{26*sc:.1f}" fill="{pal["accent"]}" opacity="0.16"/>')
        elif k % 3 == 0:
            cell_fills.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{22*sc:.1f}" fill="{pal["secondary"]}" opacity="0.14"/>')
    c.add("".join(cell_fills))

    edges = []
    for j in range(gy_n - 1):
        for i in range(gx_n - 1):
            o = owner[j][i]
            if owner[j][i + 1] != o:
                bx = c.x0 + (i + 1) * dx
                edges.append(f"M {bx:.1f},{c.y0 + j*dy:.1f} L {bx:.1f},{c.y0 + (j+1)*dy:.1f}")
            if owner[j + 1][i] != o:
                by = c.y0 + (j + 1) * dy
                edges.append(f"M {c.x0 + i*dx:.1f},{by:.1f} L {c.x0 + (i+1)*dx:.1f},{by:.1f}")
    c.add(f'<path d="{" ".join(edges)}" fill="none" stroke="{pal["ink"]}" stroke-width="{1.5*sc:.2f}" opacity="0.72"/>')

    dual = []
    for i, (x1, y1) in enumerate(pts):
        nbrs = sorted(pts, key=lambda p: (p[0] - x1)**2 + (p[1] - y1)**2)[1:4]
        for x2, y2 in nbrs:
            dual.append(f"M {x1:.1f},{y1:.1f} L {x2:.1f},{y2:.1f}")
    c.add(f'<path class="flow-stream" d="{" ".join(dual)}" fill="none" stroke="{pal["secondary"]}" stroke-width="{0.75*sc:.2f}" stroke-dasharray="3,4" opacity="0.45"/>')

    for k, (px, py) in enumerate(pts):
        col = pal["accent"] if k % 4 == 0 else pal["ink"]
        c.add(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{3.2*sc:.1f}" fill="{col}"/>')
    c.render(out_svg)


def gen_flowfield(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "fullbleed", "SOLENOIDAL CURL-NOISE", "DIVERGENCE-FREE VECTOR FIELD")
    sc = c.sc
    scale = rng.uniform(0.0008, 0.0016) / sc
    step_len = 8.5 * sc
    ribbons_a, ribbons_b, ribbons_c = [], [], []
    for idx in range(780):
        px, py = rng.uniform(0, W), rng.uniform(0, H)
        pts = [(px, py)]
        for _ in range(52):
            vx, vy = curl_noise_2d(px * scale, py * scale, seed)
            px += vx * step_len
            py += vy * step_len
            if not (-50 < px < W + 50 and -50 < py < H + 50):
                break
            pts.append((px, py))
        if len(pts) >= 10:
            d = catmull_rom_svg(pts[::2])
            if idx % 7 == 0:
                ribbons_a.append(d)
            elif idx % 3 == 0:
                ribbons_b.append(d)
            else:
                ribbons_c.append(d)
    c.add(f'<path d="{" ".join(ribbons_c)}" fill="none" stroke="{pal["muted"]}" stroke-width="{0.95*sc:.2f}" opacity="0.42"/>')
    c.add(f'<path class="flow-stream" d="{" ".join(ribbons_b)}" fill="none" stroke="{pal["secondary"]}" stroke-width="{1.65*sc:.2f}" stroke-dasharray="28,14" opacity="0.68"/>')
    c.add(f'<path class="traffic-flow" d="{" ".join(ribbons_a)}" fill="none" stroke="{pal["accent"]}" stroke-width="{2.60*sc:.2f}" stroke-dasharray="36,18" opacity="0.88"/>')
    c.render(out_svg)


def gen_boids(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "lab", "SWARM INTELLIGENCE // REYNOLDS BOIDS", "SEPARATION · ALIGNMENT · COHESION")
    sc = c.sc
    boids = []
    for _ in range(160):
        ang = rng.uniform(0, math.pi * 2)
        spd = rng.uniform(4.5, 7.5) * sc
        boids.append({"x": rng.uniform(c.x0 + 80 * sc, c.x0 + c.cw - 80 * sc), "y": rng.uniform(c.y0 + 80 * sc, c.y0 + c.ch - 80 * sc), "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd, "trail": []})

    perc_r, sep_r, max_spd = 140.0 * sc, 38.0 * sc, 8.5 * sc
    for step in range(95):
        for i, b in enumerate(boids):
            if step % 2 == 0:
                b["trail"].append((b["x"], b["y"]))
            align_x = align_y = coh_x = coh_y = sep_x = sep_y = 0.0
            total = 0
            for j, other in enumerate(boids):
                if i == j:
                    continue
                dx, dy = other["x"] - b["x"], other["y"] - b["y"]
                d = math.hypot(dx, dy)
                if 0 < d < perc_r:
                    align_x += other["vx"]
                    align_y += other["vy"]
                    coh_x += other["x"]
                    coh_y += other["y"]
                    total += 1
                    if d < sep_r:
                        sep_x -= dx / (d + 1e-4)
                        sep_y -= dy / (d + 1e-4)
            if total > 0:
                align_x /= total
                align_y /= total
                coh_x = (coh_x / total - b["x"]) * 0.02
                coh_y = (coh_y / total - b["y"]) * 0.02
                b["vx"] += (align_x - b["vx"]) * 0.05 + coh_x + sep_x * 0.45
                b["vy"] += (align_y - b["vy"]) * 0.05 + coh_y + sep_y * 0.45
            pad = 90 * sc
            if b["x"] < c.x0 + pad:
                b["vx"] += 0.6 * sc
            elif b["x"] > c.x0 + c.cw - pad:
                b["vx"] -= 0.6 * sc
            if b["y"] < c.y0 + pad:
                b["vy"] += 0.6 * sc
            elif b["y"] > c.y0 + c.ch - pad:
                b["vy"] -= 0.6 * sc
            spd = math.hypot(b["vx"], b["vy"]) + 1e-6
            if spd > max_spd:
                b["vx"] = (b["vx"] / spd) * max_spd
                b["vy"] = (b["vy"] / spd) * max_spd
            b["x"] += b["vx"]
            b["y"] += b["vy"]

    trails_sec, trails_acc, heads = [], [], []
    for idx, b in enumerate(boids):
        if len(b["trail"]) >= 4:
            d = catmull_rom_svg(b["trail"])
            (trails_acc if idx % 5 == 0 else trails_sec).append(d)
        ang = math.atan2(b["vy"], b["vx"])
        sz = (8.5 if idx % 5 == 0 else 5.5) * sc
        p1 = (b["x"] + math.cos(ang) * sz * 1.6, b["y"] + math.sin(ang) * sz * 1.6)
        p2 = (b["x"] + math.cos(ang + 2.4) * sz, b["y"] + math.sin(ang + 2.4) * sz)
        p3 = (b["x"] + math.cos(ang - 2.4) * sz, b["y"] + math.sin(ang - 2.4) * sz)
        col = pal["accent"] if idx % 5 == 0 else pal["ink"]
        heads.append(f'<polygon points="{p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f} {p3[0]:.1f},{p3[1]:.1f}" fill="{col}" opacity="0.88"/>')

    c.add(f'<path class="flow-stream" d="{" ".join(trails_sec)}" fill="none" stroke="{pal["secondary"]}" stroke-width="{0.95*sc:.2f}" stroke-dasharray="14,10" opacity="0.46"/>')
    c.add(f'<path class="traffic-flow" d="{" ".join(trails_acc)}" fill="none" stroke="{pal["accent"]}" stroke-width="{1.45*sc:.2f}" stroke-dasharray="18,12" opacity="0.74"/>')
    c.add("".join(heads))
    c.render(out_svg)


def gen_lsystem(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "STOCHASTIC L-SYSTEM // BOTANICAL CANOPY", "LINDENMAYER GRAMMAR")
    sc = c.sc
    ground_y = c.y0 + c.ch * 0.86
    c.add(f'<line x1="{c.x0 + 60*sc:.1f}" y1="{ground_y:.1f}" x2="{c.x0 + c.cw - 60*sc:.1f}" y2="{ground_y:.1f}" stroke="{pal["muted"]}" stroke-width="{1.2*sc:.2f}" opacity="0.5"/>')
    trunks, twigs, blossoms = [], [], []

    def branch(x, y, ang, length, depth, width):
        if depth <= 0:
            if rng.random() < 0.75:
                r = rng.uniform(3.0, 7.5) * sc
                blossoms.append(f'<circle class="pulse-node" cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{pal["accent"]}" opacity="{rng.uniform(0.45, 0.85):.2f}"/>')
            return
        nx, ny = x + math.cos(ang) * length, y + math.sin(ang) * length
        seg = f"M {x:.1f},{y:.1f} L {nx:.1f},{ny:.1f}"
        (trunks if depth >= 5 else twigs).append((seg, width))
        spread = rng.uniform(0.26, 0.48)
        shrink = rng.uniform(0.72, 0.84)
        branch(nx, ny, ang - spread + rng.uniform(-0.08, 0.08), length * shrink, depth - 1, width * 0.70)
        branch(nx, ny, ang + spread + rng.uniform(-0.08, 0.08), length * shrink, depth - 1, width * 0.70)
        if depth >= 4 and rng.random() < 0.45:
            branch(nx, ny, ang + rng.uniform(-0.14, 0.14), length * 0.75, depth - 2, width * 0.58)

    for tx, tang, tlen, tdep, tw in [(c.x0 + c.cw * 0.28, -math.pi * 0.5 + 0.06, 155 * sc, 7, 11.0 * sc),
                                     (c.x0 + c.cw * 0.54, -math.pi * 0.5 - 0.04, 195 * sc, 8, 14.0 * sc),
                                     (c.x0 + c.cw * 0.76, -math.pi * 0.5 + 0.08, 140 * sc, 7, 10.0 * sc)]:
        branch(tx, ground_y, tang, tlen, tdep, tw)

    c.add('<g id="layer-contours">')
    for seg, w in trunks:
        c.add(f'<path d="{seg}" stroke="{pal["ink"]}" stroke-width="{w:.2f}" stroke-linecap="round"/>')
    for seg, w in twigs:
        c.add(f'<path d="{seg}" stroke="{pal["secondary"]}" stroke-width="{max(0.8*sc, w):.2f}" stroke-linecap="round" opacity="0.82"/>')
    c.add("".join(blossoms))
    c.add('</g>')
    c.render(out_svg)


def gen_bauhaus(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "BAUHAUS ARCHIVE // CONSTRUCTIVIST GRID", "FORM FOLLOWS FUNCTION")
    sc = c.sc
    cols, rows = 8, 4
    gw, gh = c.cw / cols, c.ch / rows
    colors = [pal["accent"], pal["secondary"], pal["ink"], pal["muted"]]
    grid_lines = [f"M {c.x0 + i*gw:.1f},{c.y0} L {c.x0 + i*gw:.1f},{c.y0 + c.ch}" for i in range(1, cols)] + \
                 [f"M {c.x0},{c.y0 + j*gh:.1f} L {c.x0 + c.cw},{c.y0 + j*gh:.1f}" for j in range(1, rows)]
    c.add(f'<path d="{" ".join(grid_lines)}" stroke="{pal["muted"]}" stroke-width="{0.75*sc:.2f}" opacity="0.32"/>')

    for j in range(rows):
        for i in range(cols):
            if rng.random() < 0.22:
                continue
            bx, by = c.x0 + i * gw, c.y0 + j * gh
            r = min(gw, gh) * 0.42
            cx, cy = bx + gw * 0.5, by + gh * 0.5
            col = rng.choice(colors)
            shape = rng.randint(0, 5)
            if shape == 0:
                c.add(f'<circle class="pulse-node" cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{col}" opacity="0.86"/>')
            elif shape == 1:
                c.add(f'<rect x="{bx + gw*0.12:.1f}" y="{by + gh*0.12:.1f}" width="{gw*0.76:.1f}" height="{gh*0.76:.1f}" fill="{col}" opacity="0.82"/>')
            elif shape == 2:
                c.add(f'<path class="orbit-body" data-cx="{cx:.1f}" data-cy="{cy:.1f}" data-period="60" d="M {cx-r:.1f},{cy:.1f} A {r:.1f},{r:.1f} 0 0,1 {cx+r:.1f},{cy:.1f} Z" fill="{col}" opacity="0.88"/>')
            elif shape == 3:
                c.add(f'<polygon points="{bx:.1f},{by+gh:.1f} {bx+gw:.1f},{by+gh:.1f} {bx+gw:.1f},{by:.1f}" fill="{col}" opacity="0.84"/>')
            elif shape == 4:
                c.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="none" stroke="{col}" stroke-width="{6*sc:.2f}"/>')
                c.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r*0.45:.1f}" fill="{pal["accent"]}"/>')
            else:
                for k in range(5):
                    ly = by + gh * (0.2 + k * 0.15)
                    c.add(f'<line x1="{bx + gw*0.15:.1f}" y1="{ly:.1f}" x2="{bx + gw*0.85:.1f}" y2="{ly:.1f}" stroke="{col}" stroke-width="{4*sc:.2f}"/>')
    c.add(f'<line x1="{c.x0 + c.cw*0.15:.1f}" y1="{c.y0 + c.ch:.1f}" x2="{c.x0 + c.cw*0.85:.1f}" y2="{c.y0:.1f}" stroke="{pal["ink"]}" stroke-width="{3.2*sc:.2f}" opacity="0.75"/>')
    c.render(out_svg)


def gen_ukiyoe(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "UKIYO-E // WAVE WOODBLOCK PRINT", "EDO PERIOD HYDRAULIC MOTIF")
    sc = c.sc
    sun_x, sun_y = c.x0 + c.cw * rng.uniform(0.62, 0.78), c.y0 + c.ch * rng.uniform(0.24, 0.36)
    sun_r = min(c.cw, c.ch) * 0.19
    c.add(f'<circle class="pulse-node" cx="{sun_x:.1f}" cy="{sun_y:.1f}" r="{sun_r:.1f}" fill="{pal["accent"]}" opacity="0.88"/>')

    for cl_i in range(4):
        cy_c = c.y0 + c.ch * (0.14 + cl_i * 0.08)
        cx_c = c.x0 + c.cw * rng.uniform(0.15, 0.45)
        cw_c, ch_c = rng.uniform(240, 420) * sc, 18 * sc
        c.add(f'<rect class="wave-layer" data-amp="14" data-speed="{16+cl_i*3}" x="{cx_c:.1f}" y="{cy_c:.1f}" width="{cw_c:.1f}" height="{ch_c:.1f}" rx="{ch_c*0.5:.1f}" fill="{pal["muted"]}" opacity="0.28"/>')

    layers = 14
    for l_i in range(layers):
        t = l_i / (layers - 1)
        base_y = c.y0 + c.ch * (0.34 + t * 0.62)
        amp = (26 + t * 78) * sc
        freq = (0.0022 - t * 0.0006) / sc
        phase = rng.uniform(0, math.pi * 2)
        pts, crests = [], []
        step_x = int(28 * sc)
        for x in range(c.x0 - int(60 * sc), c.x0 + c.cw + step_x + int(60 * sc), step_x):
            theta = x * freq + phase
            wy = base_y - amp * (math.sin(theta) + 0.32 * math.sin(2.0 * theta))
            pts.append((x, wy))
            if math.cos(theta) > 0.94 and l_i > 2:
                crests.append((x, wy, amp * 0.35))
        fill_col = pal["bg_inner"] if l_i % 2 == 0 else pal["secondary"]
        fill_op = 0.92 if l_i % 2 == 0 else (0.25 + t * 0.45)
        poly_pts = [f"{c.x0 - 60*sc:.1f},{c.y0 + c.ch}"] + [f"{px:.1f},{py:.1f}" for px, py in pts] + [f"{c.x0 + c.cw + 60*sc:.1f},{c.y0 + c.ch}"]
        sway_px = (8 + t * 18) * sc * (1 if l_i % 2 == 0 else -1)
        c.add(f'<g class="wave-layer" data-amp="{sway_px:.1f}" data-speed="{9 + (l_i % 4)*2}">')
        c.add(f'<polygon points="{" ".join(poly_pts)}" fill="{fill_col}" fill-opacity="{fill_op:.2f}" stroke="{pal["ink"]}" stroke-width="{(1.4 + t*1.6)*sc:.2f}"/>')
        c.add(f'<polyline points="{" ".join(f"{px:.1f},{py + 12*sc:.1f}" for px, py in pts)}" fill="none" stroke="{pal["ink"]}" stroke-width="{0.75*sc:.2f}" stroke-dasharray="14,8" opacity="0.45"/>')
        for cx_w, cy_w, r_w in crests:
            for k in range(4):
                ang = -0.4 - k * 0.35
                fx, fy = cx_w + math.cos(ang) * r_w * (0.7 + k * 0.15), cy_w + math.sin(ang) * r_w * (0.7 + k * 0.15)
                c.add(f'<circle cx="{fx:.1f}" cy="{fy:.1f}" r="{(3.5 - k*0.5)*sc:.1f}" fill="{pal["bg_center"]}" stroke="{pal["ink"]}" stroke-width="{1.0*sc:.2f}"/>')
        c.add('</g>')
    c.render(out_svg)


def gen_opart(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "fullbleed", "OP-ART KINETIC // VASARELY FIELD", "PHASE-MODULATED GEOMETRY")
    cols, rows = 44, 26
    dx, dy = W / cols, H / rows
    lenses = [(W * rng.uniform(0.25, 0.40), H * rng.uniform(0.35, 0.65), min(W, H) * 0.32, 1.0),
              (W * rng.uniform(0.60, 0.78), H * rng.uniform(0.30, 0.70), min(W, H) * 0.36, -1.0)]

    def warp(x, y):
        wx, wy = x, y
        for lx, ly, lr, sign in lenses:
            dx_l, dy_l = x - lx, y - ly
            dist = math.hypot(dx_l, dy_l)
            if dist < lr:
                factor = math.cos((dist / lr) * math.pi * 0.5) ** 1.6
                wx += dx_l * factor * 0.42 * sign
                wy += dy_l * factor * 0.42 * sign
        return wx, wy

    grid = [[warp(i * dx, j * dy) for i in range(cols + 1)] for j in range(rows + 1)]
    dark_quads, light_quads, accent_dots = [], [], []
    for j in range(rows):
        for i in range(cols):
            p00, p10, p11, p01 = grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]
            poly = f'<polygon points="{p00[0]:.1f},{p00[1]:.1f} {p10[0]:.1f},{p10[1]:.1f} {p11[0]:.1f},{p11[1]:.1f} {p01[0]:.1f},{p01[1]:.1f}"/>'
            if (i + j) % 2 == 0:
                dark_quads.append(poly)
            else:
                light_quads.append(poly)
                if (i * 3 + j * 5) % 11 == 0:
                    cx_q, cy_q = (p00[0] + p11[0]) * 0.5, (p00[1] + p11[1]) * 0.5
                    r_q = math.hypot(p10[0] - p00[0], p10[1] - p00[1]) * 0.24
                    accent_dots.append(f'<circle cx="{cx_q:.1f}" cy="{cy_q:.1f}" r="{r_q:.1f}"/>')
    c.add(f'<g fill="{pal["ink"]}">{"".join(dark_quads)}</g>')
    c.add(f'<g fill="{pal["bg_center"]}">{"".join(light_quads)}</g>')
    if accent_dots:
        c.add(f'<g class="pulse-node" fill="{pal["accent"]}">{"".join(accent_dots)}</g>')
    c.render(out_svg)


def gen_stained(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "GOTHIC ROSE // SACRED GEOMETRY", "TRACERY & LEADED GLASS")
    sc = c.sc
    cx, cy = W * 0.5, H * 0.5
    max_r = min(c.cw, c.ch) * 0.45
    c.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{max_r*1.04:.1f}" fill="{pal["ink"]}" opacity="0.15"/>')
    rings = 6
    petals = rng.choice([12, 16, 24])
    glass_cols = [pal["accent"], pal["secondary"], pal["muted"], pal["bg_center"]]

    for r_i in range(rings, 0, -1):
        r_out, r_in = max_r * (r_i / rings), max_r * ((r_i - 1) / rings)
        n_seg = petals if r_i >= 3 else petals // 2
        per = (120 + r_i * 30) * (1 if r_i % 2 == 0 else -1)
        c.add(f'<g class="orbit-body" data-cx="{cx:.1f}" data-cy="{cy:.1f}" data-period="{per}">')
        for s in range(n_seg):
            a1, a2 = (s / n_seg) * math.pi * 2, ((s + 1) / n_seg) * math.pi * 2
            amid = (a1 + a2) * 0.5
            p1, p2 = (cx + math.cos(a1) * r_in, cy + math.sin(a1) * r_in), (cx + math.cos(a1) * r_out, cy + math.sin(a1) * r_out)
            tip = (cx + math.cos(amid) * (r_out + (r_out - r_in) * 0.22), cy + math.sin(amid) * (r_out + (r_out - r_in) * 0.22))
            p3, p4 = (cx + math.cos(a2) * r_out, cy + math.sin(a2) * r_out), (cx + math.cos(a2) * r_in, cy + math.sin(a2) * r_in)
            col = glass_cols[(r_i + s) % len(glass_cols)]
            op = 0.78 if col in (pal["accent"], pal["secondary"]) else 0.42
            d = f"M {p1[0]:.1f},{p1[1]:.1f} L {p2[0]:.1f},{p2[1]:.1f} Q {tip[0]:.1f},{tip[1]:.1f} {p3[0]:.1f},{p3[1]:.1f} L {p4[0]:.1f},{p4[1]:.1f} Z"
            c.add(f'<path d="{d}" fill="{col}" fill-opacity="{op:.2f}" stroke="{pal["ink"]}" stroke-width="{2.6*sc:.2f}"/>')
            if r_i >= 4:
                ox, oy = cx + math.cos(amid) * (r_in + r_out) * 0.5, cy + math.sin(amid) * (r_in + r_out) * 0.5
                c.add(f'<circle cx="{ox:.1f}" cy="{oy:.1f}" r="{(r_out - r_in)*0.22:.1f}" fill="{pal["accent"] if s%2==0 else pal["bg_center"]}" stroke="{pal["ink"]}" stroke-width="{1.8*sc:.2f}"/>')
        c.add('</g>')
    c.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{max_r*0.14:.1f}" fill="{pal["accent"]}" stroke="{pal["ink"]}" stroke-width="{3.2*sc:.2f}"/>')
    c.render(out_svg)


def gen_maze(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "lab", "WILSON UNIFORM SPANNING TREE", "LOOP-ERASED RANDOM WALK + BFS SOLVER")
    sc = c.sc
    cols, rows = 46, 26
    visited = [[False] * cols for _ in range(rows)]
    walls = [[[True, True, True, True] for _ in range(cols)] for _ in range(rows)]
    adj = {}
    visited[0][0] = True
    unvisited = [(r, cc) for r in range(rows) for cc in range(cols) if (r, cc) != (0, 0)]
    rng.shuffle(unvisited)
    dirs = [(-1, 0, 0, 2), (0, 1, 1, 3), (1, 0, 2, 0), (0, -1, 3, 1)]

    for start in unvisited:
        if visited[start[0]][start[1]]:
            continue
        path, pos_map, curr = [start], {start: 0}, start
        while not visited[curr[0]][curr[1]]:
            dr, dc, _, _ = rng.choice(dirs)
            nr, nc = curr[0] + dr, curr[1] + dc
            if 0 <= nr < rows and 0 <= nc < cols:
                nxt = (nr, nc)
                if nxt in pos_map:
                    idx = pos_map[nxt]
                    for rem in path[idx + 1:]:
                        del pos_map[rem]
                    path = path[:idx + 1]
                else:
                    pos_map[nxt] = len(path)
                    path.append(nxt)
                curr = nxt
        for k in range(len(path) - 1):
            r1, c1 = path[k]
            r2, c2 = path[k + 1]
            visited[r1][c1] = True
            for dr, dc, w1, w2 in dirs:
                if r1 + dr == r2 and c1 + dc == c2:
                    walls[r1][c1][w1] = False
                    walls[r2][c2][w2] = False
                    adj.setdefault((r1, c1), []).append((r2, c2))
                    adj.setdefault((r2, c2), []).append((r1, c1))
                    break

    start_node, goal_node = (0, 0), (rows - 1, cols - 1)
    q = deque([start_node])
    parent = {start_node: None}
    while q:
        u = q.popleft()
        if u == goal_node:
            break
        for v in adj.get(u, []):
            if v not in parent:
                parent[v] = u
                q.append(v)
    sol, cur = [], goal_node
    while cur is not None:
        sol.append(cur)
        cur = parent.get(cur)
    sol.reverse()

    cw_m, ch_m = c.cw / cols, c.ch / rows
    wall_segs = []
    for r in range(rows):
        y0, y1 = c.y0 + r * ch_m, c.y0 + (r + 1) * ch_m
        for cc in range(cols):
            x0, x1 = c.x0 + cc * cw_m, c.x0 + (cc + 1) * cw_m
            w = walls[r][cc]
            if w[0]:
                wall_segs.append(f"M {x0:.1f},{y0:.1f} L {x1:.1f},{y0:.1f}")
            if w[3]:
                wall_segs.append(f"M {x0:.1f},{y0:.1f} L {x0:.1f},{y1:.1f}")
            if r == rows - 1 and w[2]:
                wall_segs.append(f"M {x0:.1f},{y1:.1f} L {x1:.1f},{y1:.1f}")
            if cc == cols - 1 and w[1]:
                wall_segs.append(f"M {x1:.1f},{y0:.1f} L {x1:.1f},{y1:.1f}")
    c.add(f'<path d="{" ".join(wall_segs)}" stroke="{pal["ink"]}" stroke-width="{2.2*sc:.2f}" stroke-linecap="square" opacity="0.78"/>')

    if len(sol) > 2:
        sol_pts = [(c.x0 + (cc + 0.5) * cw_m, c.y0 + (r + 0.5) * ch_m) for r, cc in sol]
        d_sol = catmull_rom_svg(sol_pts, tension=0.35)
        c.add(f'<path d="{d_sol}" fill="none" stroke="{pal["accent"]}" stroke-width="{3.2*sc:.2f}" stroke-linecap="round" opacity="0.88"/>')
        c.add(f'<path class="traffic-flow" d="{d_sol}" fill="none" stroke="{pal["bg_center"]}" stroke-width="{2.2*sc:.2f}" stroke-dasharray="6,24" opacity="0.95"/>')
        c.add(f'<circle class="pulse-node" cx="{sol_pts[0][0]:.1f}" cy="{sol_pts[0][1]:.1f}" r="{6*sc:.1f}" fill="{pal["secondary"]}"/>')
        c.add(f'<circle class="pulse-node" cx="{sol_pts[-1][0]:.1f}" cy="{sol_pts[-1][1]:.1f}" r="{6*sc:.1f}" fill="{pal["accent"]}"/>')
    c.render(out_svg)


def gen_spirograph(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "HARMONOGRAPH // DAMPED PENDULUM INTERFERENCE", "COUPLED OSCILLATORS")
    sc = c.sc
    cx, cy = W * 0.5, H * 0.5
    amp = min(c.cw, c.ch) * 0.23
    f1, f2 = rng.choice([(2.0, 3.0), (3.0, 4.0), (4.0, 5.0), (3.0, 5.0)])
    f3, f4 = f1 * 2.0 + rng.uniform(-0.015, 0.015), f2 * 2.0 + rng.uniform(-0.015, 0.015)
    f1 += rng.uniform(-0.012, 0.012)
    f2 += rng.uniform(-0.012, 0.012)
    p1, p2, p3, p4 = [rng.uniform(0, math.pi * 2) for _ in range(4)]
    d1, d2, d3, d4 = 0.0022, 0.0020, 0.0031, 0.0029
    pts = []
    steps = 3600
    for s in range(steps):
        t = s * 0.045
        x = amp * math.exp(-d1 * t) * math.sin(f1 * t + p1) + amp * 0.85 * math.exp(-d3 * t) * math.sin(f3 * t + p3)
        y = amp * math.exp(-d2 * t) * math.sin(f2 * t + p2) + amp * 0.85 * math.exp(-d4 * t) * math.sin(f4 * t + p4)
        pts.append((cx + x, cy + y))
    chunk = steps // 3
    c.add(f'<g class="orbit-body" data-cx="{cx:.1f}" data-cy="{cy:.1f}" data-period="220">')
    c.add(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in pts[:chunk+1])}" fill="none" stroke="{pal["accent"]}" stroke-width="{1.15*sc:.2f}" opacity="0.78"/>')
    c.add(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in pts[chunk:2*chunk+1])}" fill="none" stroke="{pal["secondary"]}" stroke-width="{1.0*sc:.2f}" opacity="0.72"/>')
    c.add(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in pts[2*chunk:])}" fill="none" stroke="{pal["ink"]}" stroke-width="{0.85*sc:.2f}" opacity="0.62"/>')
    c.add('</g>')
    c.render(out_svg)


def gen_plasma(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "lab", "MAGNETOHYDRODYNAMICS // CORONAL LOOPS", "DIPOLE FIELD & SOLAR FLARES")
    sc = c.sc
    cx, cy = W * 0.5, H * 0.5
    r_star = min(c.cw, c.ch) * 0.16
    tilt = rng.uniform(-0.35, 0.35)
    loops_sec, loops_acc = [], []
    for k in range(1, 24):
        r_max = r_star * (1.25 + k * 0.24)
        for side in (-1.0, 1.0):
            pts = []
            for s in range(60):
                theta = 0.12 + (s / 59.0) * (math.pi - 0.24)
                r = r_max * (math.sin(theta) ** 2)
                if r < r_star * 0.96:
                    continue
                lx, ly = side * r * math.sin(theta), -r * math.cos(theta)
                pts.append((cx + lx * math.cos(tilt) - ly * math.sin(tilt), cy + lx * math.sin(tilt) + ly * math.cos(tilt)))
            if len(pts) >= 6:
                (loops_acc if k % 3 == 0 else loops_sec).append(catmull_rom_svg(pts))
    c.add(f'<path class="flow-stream" d="{" ".join(loops_sec)}" fill="none" stroke="{pal["secondary"]}" stroke-width="{1.0*sc:.2f}" stroke-dasharray="16,10" opacity="0.54"/>')
    c.add(f'<path class="traffic-flow" d="{" ".join(loops_acc)}" fill="none" stroke="{pal["accent"]}" stroke-width="{1.55*sc:.2f}" stroke-dasharray="24,14" opacity="0.80"/>')
    c.add(f'<circle class="pulse-node" cx="{cx:.1f}" cy="{cy:.1f}" r="{r_star*1.45:.1f}" fill="{pal["accent"]}" opacity="0.14"/>')
    c.add(f'<circle class="pulse-node" cx="{cx:.1f}" cy="{cy:.1f}" r="{r_star*1.15:.1f}" fill="{pal["accent"]}" opacity="0.24"/>')
    c.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_star:.1f}" fill="{pal["bg_center"]}" stroke="{pal["accent"]}" stroke-width="{2.6*sc:.2f}"/>')
    c.render(out_svg)


def gen_ridge(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "fullbleed", "ATMOSPHERIC PERSPECTIVE // ALPINE RIDGES", "MULTI-OCTAVE FBM RELIEF")
    sc = c.sc
    orb_x, orb_y = W * rng.uniform(0.22, 0.78), H * rng.uniform(0.18, 0.34)
    orb_r = min(W, H) * 0.085
    c.add(f'<circle class="pulse-node" cx="{orb_x:.1f}" cy="{orb_y:.1f}" r="{orb_r*1.8:.1f}" fill="{pal["accent"]}" opacity="0.14"/>')
    c.add(f'<circle cx="{orb_x:.1f}" cy="{orb_y:.1f}" r="{orb_r:.1f}" fill="{pal["accent"]}" opacity="0.88"/>')

    n_planes = 12
    for p_i in range(n_planes):
        t = p_i / (n_planes - 1)
        base_y = H * (0.34 + t * 0.56)
        amp, freq = (190 - t * 65) * sc, (0.0014 + t * 0.0012) / sc
        pts = []
        step_x = int(18 * sc)
        for x in range(-int(40 * sc), W + step_x + int(40 * sc), step_x):
            n1 = 1.0 - abs(fbm_2d(x * freq, p_i * 3.7, seed, 5) * 2.0 - 1.0)
            n2 = fbm_2d(x * freq * 2.5, p_i * 9.1, seed + 55, 3)
            pts.append((x, base_y - ((n1 ** 1.6) * amp + n2 * (amp * 0.25))))
        poly = [f"{-40*sc:.1f},{H}"] + [f"{px:.1f},{py:.1f}" for px, py in pts] + [f"{W+40*sc:.1f},{H}"]
        col = pal["muted"] if t < 0.35 else (pal["secondary"] if t < 0.75 else pal["ink"])
        op = (0.35 + t * 0.8) if t < 0.35 else ((0.55 + t * 0.45) if t < 0.75 else (0.88 + (t - 0.75) * 0.45))
        sway = (4 + t * 14) * sc * (1 if p_i % 2 == 0 else -1)
        c.add(f'<g class="wave-layer" data-amp="{sway:.1f}" data-speed="{18 - int(t*6)}">')
        c.add(f'<polygon points="{" ".join(poly)}" fill="{pal["bg_center"]}"/>')
        c.add(f'<polygon points="{" ".join(poly)}" fill="{col}" fill-opacity="{min(0.98, op):.2f}" stroke="{pal["ink"]}" stroke-width="{(0.6 + t*1.1)*sc:.2f}" stroke-opacity="0.45"/>')
        c.add('</g>')
    c.render(out_svg)


def gen_phyllotaxis(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "VOGEL PHYLLOTAXIS // GOLDEN ANGLE 137.508°", "FIBONACCI SPIRAL PACKING")
    sc = c.sc
    cx, cy = W * 0.5, H * 0.5
    max_r = min(c.cw, c.ch) * 0.45
    golden_angle = math.pi * (3.0 - math.sqrt(5.0))
    n_seeds = 1450
    c_scale = max_r / math.sqrt(n_seeds)
    twist = rng.uniform(-0.0004, 0.0004)
    dots_a, dots_b, dots_c = [], [], []
    for n in range(1, n_seeds + 1):
        r = c_scale * math.sqrt(n)
        theta = n * golden_angle + n * twist
        x, y = cx + r * math.cos(theta), cy + r * math.sin(theta)
        rad = (1.6 + (n / n_seeds) * 5.8) * sc
        el = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad:.2f}"/>'
        if n % 13 == 0 or n % 21 == 0:
            dots_a.append(el)
        elif n % 5 == 0:
            dots_b.append(el)
        else:
            dots_c.append(el)
    c.add(f'<g class="orbit-body" data-cx="{cx:.1f}" data-cy="{cy:.1f}" data-period="200">')
    c.add(f'<g fill="{pal["muted"]}" opacity="0.62">{"".join(dots_c)}</g>')
    c.add(f'<g fill="{pal["secondary"]}" opacity="0.80">{"".join(dots_b)}</g>')
    c.add(f'<g fill="{pal["accent"]}" opacity="0.92">{"".join(dots_a)}</g>')
    c.add('</g>')
    c.render(out_svg)


def gen_origami(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "fullbleed", "MIURA-ORI // RIGID FOLD TESSELLATION", "DEPLOYABLE SPACE-STRUCTURE GEOMETRY")
    sc = c.sc
    cols, rows = 26, 16
    dx, dy = (W + 160 * sc) / cols, (H + 160 * sc) / rows
    slant, zig = rng.uniform(0.28, 0.48) * dx, rng.uniform(0.22, 0.38) * dy
    verts = []
    for j in range(rows + 1):
        y_base = -80 * sc + j * dy
        shift_x = slant if (j % 2 == 1) else 0.0
        verts.append([(-80 * sc + i * dx + shift_x, y_base + (zig if (i % 2 == 1) else -zig)) for i in range(cols + 1)])

    f1, f2, f3, f4, creases = [], [], [], [], []
    for j in range(rows):
        for i in range(cols):
            p00, p10, p11, p01 = verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]
            poly = f'<polygon points="{p00[0]:.1f},{p00[1]:.1f} {p10[0]:.1f},{p10[1]:.1f} {p11[0]:.1f},{p11[1]:.1f} {p01[0]:.1f},{p01[1]:.1f}"/>'
            parity = (i % 2) * 2 + (j % 2)
            (f1 if parity == 0 else (f2 if parity == 1 else (f3 if parity == 2 else f4))).append(poly)
            creases.append(f"M {p00[0]:.1f},{p00[1]:.1f} L {p10[0]:.1f},{p10[1]:.1f} M {p00[0]:.1f},{p00[1]:.1f} L {p01[0]:.1f},{p01[1]:.1f}")
    c.add(f'<g fill="{pal["bg_center"]}">{"".join(f1)}</g>')
    c.add(f'<g fill="{pal["muted"]}" opacity="0.22">{"".join(f2)}</g>')
    c.add(f'<g class="pulse-node" fill="{pal["secondary"]}" opacity="0.28">{"".join(f3)}</g>')
    c.add(f'<g fill="{pal["accent"]}" opacity="0.18">{"".join(f4)}</g>')
    c.add(f'<path d="{" ".join(creases)}" stroke="{pal["ink"]}" stroke-width="{1.15*sc:.2f}" opacity="0.58"/>')
    c.render(out_svg)


def gen_caustics(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "fullbleed", "OPTICAL CAUSTICS // SNELL REFRACTION", "WAVEFRONT FOCUSING ENVELOPE")
    sc = c.sc
    nx, ny = 140, 80
    accum = [[0] * nx for _ in range(ny)]
    p1, p2 = rng.uniform(0, 6.28), rng.uniform(0, 6.28)
    for j in range(ny * 2):
        sy = j / (ny * 2.0)
        for i in range(nx * 2):
            sx = i / (nx * 2.0)
            gx = math.cos(sx * 16.0 + p1) * 0.6 + math.cos((sx + sy) * 24.0 + p2) * 0.4
            gy = math.sin(sy * 14.0 + p2) * 0.6 + math.sin((sx - sy) * 22.0 + p1) * 0.4
            bx, by = int((sx + gx * 0.081) * (nx - 1)), int((sy + gy * 0.081) * (ny - 1))
            if 0 <= bx < nx and 0 <= by < ny:
                accum[by][bx] += 1
    c.add('<g id="layer-contours">')
    for idx_l, lv in enumerate([3.5, 5.5, 7.5, 10.0]):
        chains = chain_segments(marching_squares(accum, W, H, lv))
        if not chains:
            continue
        col = pal["accent"] if idx_l == 3 else (pal["secondary"] if idx_l == 2 else pal["muted"])
        sw = (2.2 if idx_l == 3 else (1.4 if idx_l == 2 else 0.9)) * sc
        op = 0.88 if idx_l >= 2 else 0.48
        c.add(f'<path d="{" ".join(catmull_rom_svg(ch) for ch in chains)}" fill="none" stroke="{col}" stroke-width="{sw:.2f}" opacity="{op:.2f}"/>')
    c.add('</g>')
    c.render(out_svg)


def gen_diffraction(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "lab", "WAVE INTERFERENCE // HUYGENS-FRESNEL", "MULTI-SOURCE PHASE SUPERPOSITION")
    sc = c.sc
    sources = [(c.x0 + c.cw * (0.22 + k * 0.14) + rng.uniform(-25, 25) * sc, c.y0 + c.ch * rng.uniform(0.32, 0.68), rng.uniform(0, math.pi * 2)) for k in range(5)]
    nx, ny = 150, 86
    k_wave = 0.068 / sc
    field = []
    for j in range(ny + 1):
        py = c.y0 + (j / ny) * c.ch
        row = []
        for i in range(nx + 1):
            px = c.x0 + (i / nx) * c.cw
            amp = sum(math.sin((math.hypot(px - sx, py - sy) + 1.0) * k_wave + ph) / math.sqrt((math.hypot(px - sx, py - sy) + 1.0) * 0.04 + 1.0) for sx, sy, ph in sources)
            row.append(amp)
        field.append(row)
    c.add('<g id="layer-contours">')
    for lv in [-1.4, -0.9, -0.45, 0.0, 0.45, 0.9, 1.4]:
        chains = chain_segments(marching_squares(field, c.cw, c.ch, lv))
        if not chains:
            continue
        is_node = abs(lv) < 0.05
        col = pal["accent"] if is_node else (pal["secondary"] if lv > 0 else pal["muted"])
        sw = (2.0 if is_node else 1.0) * sc
        op = 0.85 if is_node else 0.52
        c.add(f'<path d="{" ".join(catmull_rom_svg([(p[0] + c.x0, p[1] + c.y0) for p in ch]) for ch in chains)}" fill="none" stroke="{col}" stroke-width="{sw:.2f}" opacity="{op:.2f}"/>')
    c.add('</g>')
    for sx, sy, _ in sources:
        c.add(f'<circle class="pulse-node" cx="{sx:.1f}" cy="{sy:.1f}" r="{7*sc:.1f}" fill="{pal["bg_center"]}" stroke="{pal["accent"]}" stroke-width="{2.0*sc:.2f}"/>')
        c.add(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{2.5*sc:.1f}" fill="{pal["accent"]}"/>')
    c.render(out_svg)

