import math
import random
from .geometry import marching_squares, chain_segments, catmull_rom_svg, fbm_2d
from .composer import CanvasComposer
from .engines_sci import (
    render_mode_map, render_mode_city, render_mode_world, render_mode_astro,
    render_mode_circuit, render_mode_abyss, render_mode_orbital, render_mode_quantum,
    render_mode_mycelium, render_mode_gravity, render_mode_chrono, render_mode_seismo,
    render_mode_cybernet, render_mode_biolume, render_mode_cymatics, render_mode_topo_classic
)
from .engines_extra import (
    render_mode_magnetosphere, render_mode_sonar, render_mode_feynman, render_mode_kepler_orrery,
    gen_lissajous, gen_spiro_guilloche, gen_moire, gen_hyperbolic,
    gen_torus_knot, gen_mobius, gen_icosahedron,
    gen_celtic_knot, gen_astrolabe_pro, gen_cyber_circuit, gen_smith_chart
)
from .engines_next import (
    gen_attractor, gen_physarum, gen_fluid, gen_galaxy, gen_aurora, gen_truchet,
    gen_circle_pack, gen_dunes, gen_field_lines, gen_ripple, gen_retrowave
)
from .engines_art import (
    gen_vortex, gen_penrose, gen_reaction, gen_voronoi,
    gen_flowfield, gen_boids, gen_lsystem, gen_bauhaus, gen_ukiyoe,
    gen_opart, gen_stained, gen_maze, gen_spirograph, gen_plasma,
    gen_ridge, gen_phyllotaxis, gen_origami, gen_caustics, gen_diffraction
)

def gen_lorenz3d(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "lab", "LORENZ 3D ATTRACTOR // RK4 PHASE SPACE", "DETERMINISTIC CHAOS IN R³")
    sc = c.sc
    cx, cy = W * 0.5, H * 0.52
    sigma, rho, beta = 10.0 + rng.uniform(-0.8, 0.8), 28.0 + rng.uniform(-2.0, 2.0), (8.0 / 3.0) + rng.uniform(-0.2, 0.2)
    yaw, pitch = rng.uniform(0, math.pi * 2), rng.uniform(0.25, 0.65)
    cos_y, sin_y, cos_p, sin_p = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)

    def proj(x, y, z):
        zc = z - (rho - 1.0)
        rx, ry = x * cos_y - y * sin_y, x * sin_y + y * cos_y
        ry2, rz2 = ry * cos_p - zc * sin_p, ry * sin_p + zc * cos_p
        fov = 68.0 / max(18.0, 68.0 + rz2 * 0.55)
        scale_3d = min(c.cw, c.ch) * 0.0145 * fov
        return cx + rx * scale_3d, cy + ry2 * scale_3d

    p0 = proj(0, 0, rho - 1.0)
    axes_segs = [f"M {p0[0]:.1f},{p0[1]:.1f} L {proj(vx, vy, (rho - 1.0) + vz)[0]:.1f},{proj(vx, vy, (rho - 1.0) + vz)[1]:.1f}"
                 for vx, vy, vz in [(24.0, 0, 0), (0, 24.0, 0), (0, 0, 24.0)]]
    c.add(f'<path d="{" ".join(axes_segs)}" stroke="{pal["muted"]}" stroke-width="{1.0*sc:.2f}" stroke-dasharray="4,4" opacity="0.45"/>')

    def deriv(s):
        x, y, z = s
        return (sigma * (y - x), x * (rho - z) - y, x * y - beta * z)

    trails = []
    for t_i in range(3):
        st, dt, pts = (0.1 + t_i * 0.03, 0.0, 0.0), 0.0065, []
        for step in range(3200):
            k1 = deriv(st)
            k2 = deriv((st[0] + 0.5 * dt * k1[0], st[1] + 0.5 * dt * k1[1], st[2] + 0.5 * dt * k1[2]))
            k3 = deriv((st[0] + 0.5 * dt * k2[0], st[1] + 0.5 * dt * k2[1], st[2] + 0.5 * dt * k2[2]))
            k4 = deriv((st[0] + dt * k3[0], st[1] + dt * k3[1], st[2] + dt * k3[2]))
            st = (st[0] + (dt / 6.0) * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]),
                  st[1] + (dt / 6.0) * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]),
                  st[2] + (dt / 6.0) * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2]))
            if step > 120 and step % 2 == 0:
                pts.append(proj(*st))
        trails.append(pts)

    cols = [pal["accent"], pal["secondary"], pal["ink"]]
    for idx_t, pts in enumerate(trails):
        d_str = catmull_rom_svg(pts)
        sw = (1.65 if idx_t == 0 else 1.05) * sc
        c.add(f'<path d="{d_str}" fill="none" stroke="{cols[idx_t]}" stroke-width="{sw:.2f}" opacity="{0.86 if idx_t == 0 else 0.58:.2f}"/>')
        if idx_t == 0:
            c.add(f'<path class="traffic-flow" d="{d_str}" fill="none" stroke="{pal["text"]}" stroke-width="{sw*1.3:.2f}" stroke-dasharray="8,64" opacity="0.90"/>')
    c.render(out_svg)


def gen_klein3d(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "KLEIN BOTTLE // NON-ORIENTABLE 3D MANIFOLD", "PARAMETRIC TOPOLOGY")
    sc = c.sc
    cx, cy = W * 0.5, H * 0.5
    rot_x, rot_y = rng.uniform(0.3, 1.1), rng.uniform(0.2, 1.4)
    cx_r, sx_r, cy_r, sy_r = math.cos(rot_x), math.sin(rot_x), math.cos(rot_y), math.sin(rot_y)
    scale = min(c.cw, c.ch) * 0.088

    def eval_klein(u, v):
        r = 2.6 + math.cos(u * 0.5) * math.sin(v) - math.sin(u * 0.5) * math.sin(2.0 * v)
        x, y = r * math.cos(u), r * math.sin(u)
        z = math.sin(u * 0.5) * math.sin(v) + math.cos(u * 0.5) * math.sin(2.0 * v)
        y1, z1 = y * cx_r - z * sx_r, y * sx_r + z * cx_r
        x2, z2 = x * cy_r + z1 * sy_r, -x * sy_r + z1 * cy_r
        persp = 12.0 / max(4.0, 12.0 + z2 * 0.55)
        return cx + x2 * scale * persp, cy + y1 * scale * persp

    nu, nv = 72, 36
    u_lines_acc, u_lines_sec, v_lines = [], [], []
    for i in range(nu):
        u = (i / nu) * math.pi * 2
        pts = [eval_klein(u, (j / nv) * math.pi * 2) for j in range(nv + 1)]
        (u_lines_acc if i % 6 == 0 else u_lines_sec).append(catmull_rom_svg(pts, closed=True))
    for j in range(nv):
        v = (j / nv) * math.pi * 2
        v_lines.append(catmull_rom_svg([eval_klein((i / nu) * math.pi * 2, v) for i in range(nu + 1)]))

    c.add(f'<g class="orbit-body" data-cx="{cx:.1f}" data-cy="{cy:.1f}" data-period="220">')
    c.add(f'<path d="{" ".join(v_lines)}" fill="none" stroke="{pal["muted"]}" stroke-width="{0.75*sc:.2f}" opacity="0.42"/>')
    c.add(f'<path d="{" ".join(u_lines_sec)}" fill="none" stroke="{pal["secondary"]}" stroke-width="{1.05*sc:.2f}" opacity="0.62"/>')
    c.add(f'<path class="flow-stream" d="{" ".join(u_lines_acc)}" fill="none" stroke="{pal["accent"]}" stroke-width="{1.75*sc:.2f}" stroke-dasharray="18,10" opacity="0.88"/>')
    c.add('</g>')
    c.render(out_svg)


def gen_iso3d(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "lab", "ISOMETRIC GEOLOGY 3D // STRATIGRAPHIC BLOCK", "AXONOMETRIC TERRAIN & LITHOSPHERE")
    sc = c.sc
    cx, cy = W * 0.50, H * 0.44
    nx, ny = 64, 64
    p1, p2 = rng.uniform(0, 6.28), rng.uniform(0, 6.28)
    span_x = min(c.cw, c.ch) * 0.56
    span_y, h_scale = span_x * 0.52, 115.0 * sc

    def h_func(u, v):
        z = fbm_2d(u * 4.2 + p1, v * 4.2 + p2, seed, 5)
        ridge = 1.0 - abs(fbm_2d(u * 3.0 - p2, v * 3.0 + p1, seed + 77, 4) * 2.0 - 1.0)
        return z * 0.65 + (ridge ** 1.5) * 0.65

    def iso_proj(u, v, z):
        return cx + (u - v) * span_x, cy + (u + v) * span_y - z * h_scale

    strata_offsets = [0.0, -0.16, -0.32, -0.45, -0.55]
    strata_cols = [pal["secondary"], pal["muted"], pal["accent"], pal["ink"]]
    for s_idx in range(len(strata_offsets) - 1):
        top_off, bot_off = strata_offsets[s_idx], strata_offsets[s_idx + 1]
        col = strata_cols[s_idx % len(strata_cols)]
        op = 0.22 + s_idx * 0.14
        top_l = [iso_proj((i / nx) - 0.5, 0.5, h_func(i / nx, 1.0) * (1.0 - s_idx * 0.18) + top_off) for i in range(nx + 1)]
        bot_l = [iso_proj((i / nx) - 0.5, 0.5, h_func(i / nx, 1.0) * (1.0 - (s_idx + 1) * 0.18) + bot_off) for i in range(nx + 1)]
        c.add(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in top_l + list(reversed(bot_l)))}" fill="{col}" fill-opacity="{op:.2f}" stroke="{pal["ink"]}" stroke-width="{1.0*sc:.2f}"/>')

        top_r = [iso_proj(0.5, (j / ny) - 0.5, h_func(1.0, j / ny) * (1.0 - s_idx * 0.18) + top_off) for j in range(ny + 1)]
        bot_r = [iso_proj(0.5, (j / ny) - 0.5, h_func(1.0, j / ny) * (1.0 - (s_idx + 1) * 0.18) + bot_off) for j in range(ny + 1)]
        c.add(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in top_r + list(reversed(bot_r)))}" fill="{col}" fill-opacity="{op*0.75:.2f}" stroke="{pal["ink"]}" stroke-width="{1.0*sc:.2f}"/>')

    c.add('<g id="layer-contours">')
    for j in range(0, ny + 1, 2):
        v = j / ny
        pts = [iso_proj((i / nx) - 0.5, v - 0.5, h_func(i / nx, v)) for i in range(nx + 1)]
        col = pal["accent"] if j % 8 == 0 else pal["ink"]
        c.add(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in pts)}" fill="none" stroke="{col}" stroke-width="{(1.35 if j % 8 == 0 else 0.75)*sc:.2f}" opacity="0.80"/>')
    c.add('</g>')
    c.render(out_svg)


def gen_dla(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "DLA CRYSTALLIZATION // BROWNIAN AGGREGATION", "FRACTAL DENDRITE GROWTH")
    sc = c.sc
    cx, cy = W * 0.5, H * 0.5
    gw, gh = 180, 104
    grid = [[0] * gw for _ in range(gh)]
    scx, scy = gw // 2, gh // 2
    grid[scy][scx] = 1
    stuck = [(scx, scy, 0)]
    max_r = 6
    dirs = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]
    total_particles = 1900

    for p_idx in range(1, total_particles + 1):
        ang = rng.uniform(0, math.pi * 2)
        spawn_r = min(min(scx, scy) - 3, max_r + 6)
        px, py = int(scx + math.cos(ang) * spawn_r), int(scy + math.sin(ang) * spawn_r)
        for _ in range(450):
            dx, dy = rng.choice(dirs)
            px += dx
            py += dy
            if not (2 <= px < gw - 2 and 2 <= py < gh - 2) or math.hypot(px - scx, py - scy) > spawn_r + 12:
                break
            if any(grid[py + ny_d][px + nx_d] > 0 for nx_d, ny_d in dirs):
                grid[py][px] = p_idx
                stuck.append((px, py, p_idx))
                max_r = max(max_r, int(math.hypot(px - scx, py - scy)))
                break

    cell_w, cell_h = c.cw / gw, c.ch / gh
    d_early, d_mid, d_late = [], [], []
    for gx, gy, order in stuck:
        wx, wy = c.x0 + (gx + 0.5) * cell_w, c.y0 + (gy + 0.5) * cell_h
        ratio = order / total_particles
        el = f'<circle cx="{wx:.1f}" cy="{wy:.1f}" r="{(3.4 - ratio * 1.4)*sc:.2f}"/>'
        (d_early if ratio < 0.30 else (d_mid if ratio < 0.70 else d_late)).append(el)
    c.add(f'<g class="orbit-body" data-cx="{cx:.1f}" data-cy="{cy:.1f}" data-period="260">')
    if d_late:
        c.add(f'<g fill="{pal["muted"]}" opacity="0.72">{"".join(d_late)}</g>')
    if d_mid:
        c.add(f'<g fill="{pal["secondary"]}" opacity="0.86">{"".join(d_mid)}</g>')
    if d_early:
        c.add(f'<g class="pulse-node" fill="{pal["accent"]}" opacity="0.95">{"".join(d_early)}</g>')
    c.add('</g>')
    c.render(out_svg)


def gen_lenia(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "lab", "LENIA ARTIFICIAL LIFE // CONTINUOUS CELLULAR FIELD", "MULTI-RING MORPHOGENETIC ORGANISMS")
    sc = c.sc
    organisms = [(rng.uniform(c.x0 + 180 * sc, c.x0 + c.cw - 180 * sc), rng.uniform(c.y0 + 180 * sc, c.y0 + c.ch - 180 * sc),
                  rng.uniform(85, 195) * sc, rng.randint(3, 8), rng.uniform(0, math.pi * 2)) for _ in range(9)]
    nx, ny = 150, 86
    field = []
    for j in range(ny + 1):
        py = c.y0 + (j / ny) * c.ch
        row = []
        for i in range(nx + 1):
            px = c.x0 + (i / nx) * c.cw
            val = 0.0
            for ox, oy, rad, lobes, ph in organisms:
                dx, dy = px - ox, py - oy
                d, ang = math.hypot(dx, dy), math.atan2(dy, dx)
                mod_r = rad * (1.0 + 0.18 * math.sin(ang * lobes + ph) + 0.08 * math.cos(ang * (lobes * 2) - ph))
                norm_d = d / max(1.0, mod_r)
                val += math.exp(-((norm_d - 0.78) / 0.16) ** 2) + 0.65 * math.exp(-((norm_d - 0.22) / 0.18) ** 2)
            row.append(val)
        field.append(row)
    c.add('<g id="layer-contours">')
    for idx_l, lv in enumerate([0.22, 0.38, 0.55, 0.72, 0.88]):
        chains = chain_segments(marching_squares(field, c.cw, c.ch, lv))
        if not chains:
            continue
        col = pal["accent"] if idx_l in (2, 4) else (pal["secondary"] if idx_l % 2 == 1 else pal["muted"])
        c.add(f'<path d="{" ".join(catmull_rom_svg([(p[0] + c.x0, p[1] + c.y0) for p in ch], closed=True) for ch in chains)}" fill="none" stroke="{col}" stroke-width="{(2.1 if idx_l == 3 else 1.15)*sc:.2f}" opacity="0.84"/>')
    c.add('</g>')
    for ox, oy, _, _, _ in organisms:
        c.add(f'<circle class="pulse-node" cx="{ox:.1f}" cy="{oy:.1f}" r="{6*sc:.1f}" fill="{pal["accent"]}"/>')
    c.render(out_svg)


def gen_escher(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "IMPOSSIBLE ARCHITECTURE // ESCHER AXONOMETRY", "ISOMETRIC MONUMENT & SHADOWS")
    sc = c.sc
    cx, cy = W * 0.5, H * 0.54
    unit = min(c.cw, c.ch) * 0.055
    cos30, sin30 = math.cos(math.radians(30)), 0.5

    def iso(gx, gy, gz):
        return cx + (gx - gy) * unit * cos30, cy + (gx + gy) * unit * sin30 - gz * unit

    blocks = []
    for _ in range(42):
        gx = rng.randint(-7, 7)
        gy = rng.randint(-7, 7)
        gz = rng.randint(-3, 5)
        h = rng.randint(1, 4)
        blocks.append((gx + gy - gz * 0.1, gx, gy, gz, h))
    blocks.sort()

    for _, gx, gy, gz, h in blocks:
        p_top = [iso(gx, gy, gz + h), iso(gx + 1, gy, gz + h), iso(gx + 1, gy + 1, gz + h), iso(gx, gy + 1, gz + h)]
        p_left = [iso(gx, gy + 1, gz), iso(gx + 1, gy + 1, gz), iso(gx + 1, gy + 1, gz + h), iso(gx, gy + 1, gz + h)]
        p_right = [iso(gx + 1, gy, gz), iso(gx + 1, gy + 1, gz), iso(gx + 1, gy + 1, gz + h), iso(gx + 1, gy, gz + h)]

        c.add(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in p_left)}" fill="{pal["secondary"]}" fill-opacity="0.55" stroke="{pal["ink"]}" stroke-width="{1.1*sc:.2f}"/>')
        c.add(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in p_right)}" fill="{pal["ink"]}" fill-opacity="0.65" stroke="{pal["ink"]}" stroke-width="{1.1*sc:.2f}"/>')
        c.add(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in p_top)}" fill="{pal["bg_center"]}" stroke="{pal["ink"]}" stroke-width="{1.1*sc:.2f}"/>')

        if (gx + gy) % 4 == 0:
            mx, my = iso(gx + 0.5, gy + 0.5, gz + h)
            c.add(f'<circle class="pulse-node" cx="{mx:.1f}" cy="{my:.1f}" r="{4.5*sc:.1f}" fill="{pal["accent"]}"/>')

    c.render(out_svg)


def gen_pulsar(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "PSR B1919+21 // STACKED RADIO PULSAR SPECTRA", "CAMBRIDGE 1967 · HIDDEN-LINE REMOVAL")
    sc = c.sc

    n_lines = 78
    n_pts = 140
    box_w = c.cw * 0.52
    box_h = c.ch * 0.78
    x_start = c.x0 + (c.cw - box_w) * 0.5
    y_start = c.y0 + (c.ch - box_h) * 0.5

    for l_i in range(n_lines):
        t_y = l_i / (n_lines - 1)
        base_y = y_start + t_y * box_h
        pts = []
        p_phase = rng.uniform(0, 6.28)
        for p_i in range(n_pts):
            u = p_i / (n_pts - 1)
            px = x_start + u * box_w
            env = math.exp(-((u - 0.5) / 0.16) ** 2)
            pulse = (abs(math.sin(u * 28.0 + p_phase)) ** 2.2) * 0.75 + fbm_2d(u * 12.0, l_i * 0.45, seed, 3) * 0.65
            disp = env * pulse * (115.0 * sc)
            pts.append((px, base_y - disp))

        poly = [f"{x_start:.1f},{base_y + 30*sc:.1f}"] + [f"{x:.1f},{y:.1f}" for x, y in pts] + [f"{x_start + box_w:.1f},{base_y + 30*sc:.1f}"]
        c.add(f'<polygon points="{" ".join(poly)}" fill="{pal["bg_inner"]}"/>')
        col = pal["accent"] if l_i % 13 == 0 else pal["ink"]
        sw = (1.7 if l_i % 13 == 0 else 1.25) * sc
        c.add(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in pts)}" fill="none" stroke="{col}" stroke-width="{sw:.2f}"/>')

    c.render(out_svg)


def gen_girih(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "GIRIH ZELLIGE // 10-FOLD STAR TESSELLATION", "ISLAMIC GEOMETRIC STRAPWORK")
    sc = c.sc

    r_hex = 135.0 * sc
    dx = r_hex * 1.732
    dy = r_hex * 1.5
    cols = int(c.cw / dx) + 3
    rows = int(c.ch / dy) + 3
    n_rays = rng.choice([8, 10, 12])

    stars_outer, stars_inner, webs = [], [], []
    for j in range(rows):
        for i in range(cols):
            cx_g = c.x0 + i * dx + (dx * 0.5 if j % 2 == 1 else 0)
            cy_g = c.y0 + j * dy
            pts_out, pts_in = [], []
            for k in range(n_rays * 2):
                ang = (k / (n_rays * 2)) * math.pi * 2
                rad = r_hex * (0.56 if k % 2 == 0 else 0.26)
                pts_out.append(f"{cx_g + math.cos(ang)*rad:.1f},{cy_g + math.sin(ang)*rad:.1f}")
                rad2 = r_hex * (0.34 if k % 2 == 0 else 0.14)
                pts_in.append(f"{cx_g + math.cos(ang)*rad2:.1f},{cy_g + math.sin(ang)*rad2:.1f}")
            stars_outer.append(f'<polygon points="{" ".join(pts_out)}"/>')
            stars_inner.append(f'<polygon points="{" ".join(pts_in)}"/>')
            for k in range(n_rays):
                ang = (k / n_rays) * math.pi * 2
                webs.append(f"M {cx_g + math.cos(ang)*r_hex*0.56:.1f},{cy_g + math.sin(ang)*r_hex*0.56:.1f} L {cx_g + math.cos(ang)*r_hex*0.95:.1f},{cy_g + math.sin(ang)*r_hex*0.95:.1f}")

    c.add(f'<path d="{" ".join(webs)}" stroke="{pal["muted"]}" stroke-width="{1.2*sc:.2f}" opacity="0.5"/>')
    c.add(f'<g fill="{pal["secondary"]}" fill-opacity="0.22" stroke="{pal["ink"]}" stroke-width="{1.6*sc:.2f}">{"".join(stars_outer)}</g>')
    c.add(f'<g class="pulse-node" fill="{pal["accent"]}" fill-opacity="0.72" stroke="{pal["ink"]}" stroke-width="{1.2*sc:.2f}">{"".join(stars_inner)}</g>')
    c.render(out_svg)


def gen_hilbert(W, H, seed, pal, out_svg):
    c = CanvasComposer(W, H, seed, pal, "gallery", "HILBERT SPACE-FILLING CURVE // ORDER 6", "CONTINUOUS FRACTAL ENGRAVING")
    sc = c.sc

    order = 6
    n = 1 << order

    def d2xy(n_dim, d):
        x = y = 0
        t = d
        s = 1
        while s < n_dim:
            rx = 1 & (t // 2)
            ry = 1 & (t ^ rx)
            if ry == 0:
                if rx == 1:
                    x, y = s - 1 - x, s - 1 - y
                x, y = y, x
            x += s * rx
            y += s * ry
            t //= 4
            s *= 2
        return x, y

    pad = 40 * sc
    gw = (c.cw - 2 * pad) / (n - 1)
    gh = (c.ch - 2 * pad) / (n - 1)

    thin_segs, mid_segs, thick_segs = [], [], []
    prev = None
    for d in range(n * n):
        gx, gy = d2xy(n, d)
        px, py = c.x0 + pad + gx * gw, c.y0 + pad + gy * gh
        if prev is not None:
            seg = f"M {prev[0]:.1f},{prev[1]:.1f} L {px:.1f},{py:.1f}"
            val = fbm_2d(gx * 0.08, gy * 0.08, seed, 4)
            if val > 0.62:
                thick_segs.append(seg)
            elif val > 0.44:
                mid_segs.append(seg)
            else:
                thin_segs.append(seg)
        prev = (px, py)

    if thin_segs:
        c.add(f'<path d="{" ".join(thin_segs)}" fill="none" stroke="{pal["muted"]}" stroke-width="{1.0*sc:.2f}" stroke-linecap="round" opacity="0.55"/>')
    if mid_segs:
        c.add(f'<path d="{" ".join(mid_segs)}" fill="none" stroke="{pal["secondary"]}" stroke-width="{2.6*sc:.2f}" stroke-linecap="round" opacity="0.80"/>')
    if thick_segs:
        c.add(f'<path class="pulse-node" d="{" ".join(thick_segs)}" fill="none" stroke="{pal["accent"]}" stroke-width="{4.8*sc:.2f}" stroke-linecap="round" opacity="0.92"/>')
    c.render(out_svg)


def gen_lensing(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "lab", "GRAVITATIONAL LENSING // EINSTEIN RING", "SCHWARZSCHILD SPACETIME CURVATURE")
    sc = c.sc
    cx, cy = W * 0.5, H * 0.5
    r_einstein = min(c.cw, c.ch) * 0.16

    def lens_map(x, y):
        dx, dy = x - cx, y - cy
        r2 = dx * dx + dy * dy + 1e-4
        factor = 1.0 - (r_einstein * r_einstein) / r2
        return cx + dx * factor, cy + dy * factor

    grid_paths = []
    step = int(42 * sc)
    for gx in range(c.x0, c.x0 + c.cw + step, step):
        pts = []
        for gy in range(c.y0, c.y0 + c.ch + 20, 20):
            if math.hypot(gx - cx, gy - cy) > r_einstein * 0.65:
                pts.append(lens_map(gx, gy))
        if len(pts) >= 4:
            grid_paths.append(catmull_rom_svg(pts))
    for gy in range(c.y0, c.y0 + c.ch + step, step):
        pts = []
        for gx in range(c.x0, c.x0 + c.cw + 20, 20):
            if math.hypot(gx - cx, gy - cy) > r_einstein * 0.65:
                pts.append(lens_map(gx, gy))
        if len(pts) >= 4:
            grid_paths.append(catmull_rom_svg(pts))

    c.add(f'<path d="{" ".join(grid_paths)}" fill="none" stroke="{pal["secondary"]}" stroke-width="{0.95*sc:.2f}" opacity="0.52"/>')

    for a_i in range(18):
        ang = rng.uniform(0, math.pi * 2)
        dist = r_einstein * rng.uniform(1.04, 1.45)
        span = rng.uniform(0.35, 0.95)
        pts = [(cx + math.cos(ang + (k / 16.0 - 0.5) * span) * dist, cy + math.sin(ang + (k / 16.0 - 0.5) * span) * dist) for k in range(17)]
        c.add(f'<path class="flow-stream" d="{catmull_rom_svg(pts)}" fill="none" stroke="{pal["accent"]}" stroke-width="{(1.4 + (a_i%3)*0.6)*sc:.2f}" stroke-dasharray="18,8" opacity="0.82"/>')

    c.add(f'<circle class="pulse-node" cx="{cx:.1f}" cy="{cy:.1f}" r="{r_einstein:.1f}" fill="none" stroke="{pal["accent"]}" stroke-width="{2.6*sc:.2f}" opacity="0.9"/>')
    c.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_einstein*0.58:.1f}" fill="{pal["bg_edge"]}" stroke="{pal["ink"]}" stroke-width="{2.0*sc:.2f}"/>')
    c.render(out_svg)


def gen_engraving(W, H, seed, pal, out_svg):
    c = CanvasComposer(W, H, seed, pal, "gallery", "OPTICAL GUILLOCHE // FREQUENCY MODULATION", "BANKNOTE LINE ENGRAVING")
    sc = c.sc
    rows = 68
    dy = c.ch / rows
    for r_i in range(rows):
        base_y = c.y0 + (r_i + 0.5) * dy
        pts = []
        step_x = int(14 * sc)
        for x in range(c.x0, c.x0 + c.cw + step_x, step_x):
            n = fbm_2d(x * 0.0022 / sc, r_i * 0.09, seed, 4)
            offset = math.sin(x * 0.035 / sc + n * 14.0) * (dy * 0.44 * n)
            pts.append((x, base_y + offset))
        col = pal["accent"] if r_i % 12 == 0 else (pal["secondary"] if r_i % 4 == 0 else pal["ink"])
        sw = (1.6 if r_i % 12 == 0 else 0.95) * sc
        c.add(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in pts)}" fill="none" stroke="{col}" stroke-width="{sw:.2f}" opacity="0.78"/>')
    c.render(out_svg)


def gen_julia(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "JULIA SET LEMNISCATES // COMPLEX DYNAMICS", "EQUIPOTENTIAL ESCAPE CONTOURS")
    sc = c.sc
    presets = [(-0.7269, 0.1889), (-0.8, 0.156), (0.285, 0.01), (-0.4, 0.6), (-0.70176, -0.3842)]
    cr, ci = rng.choice(presets)
    cr += rng.uniform(-0.02, 0.02)
    ci += rng.uniform(-0.02, 0.02)

    nx, ny = 180, 104
    aspect = c.cw / max(1, c.ch)
    field = []
    for j in range(ny + 1):
        zy0 = ((j / ny) - 0.5) * 2.5
        row = []
        for i in range(nx + 1):
            zx0 = ((i / nx) - 0.5) * 2.5 * aspect
            zx, zy = zx0, zy0
            it = 0
            while zx * zx + zy * zy < 16.0 and it < 42:
                zx, zy = zx * zx - zy * zy + cr, 2.0 * zx * zy + ci
                it += 1
            smooth = it - math.log2(max(1.0, math.log2(max(1.0001, zx * zx + zy * zy))))
            row.append(smooth)
        field.append(row)

    c.add('<g id="layer-contours">')
    for idx_l, lv in enumerate([3.0, 5.5, 8.5, 12.0, 17.0, 24.0, 32.0]):
        chains = chain_segments(marching_squares(field, c.cw, c.ch, lv))
        if not chains:
            continue
        col = pal["accent"] if idx_l >= 4 else (pal["secondary"] if idx_l >= 2 else pal["muted"])
        sw = (1.6 if idx_l >= 4 else 0.95) * sc
        c.add(f'<path d="{" ".join(catmull_rom_svg([(p[0] + c.x0, p[1] + c.y0) for p in ch]) for ch in chains)}" fill="none" stroke="{col}" stroke-width="{sw:.2f}" opacity="0.82"/>')
    c.add('</g>')
    c.render(out_svg)


def gen_metatron(W, H, seed, pal, out_svg):
    c = CanvasComposer(W, H, seed, pal, "gallery", "METATRON CUBE // PLATONIC PROJECTION", "SACRED GEOMETRY MATRIX")
    sc = c.sc
    cx, cy = W * 0.5, H * 0.5
    r_base = min(c.cw, c.ch) * 0.145

    centers = [(cx, cy)]
    for ring in (1, 2):
        for k in range(6):
            ang = (k / 6.0) * math.pi * 2 - math.pi * 0.5
            centers.append((cx + math.cos(ang) * r_base * ring, cy + math.sin(ang) * r_base * ring))

    c.add(f'<g class="orbit-body" data-cx="{cx:.1f}" data-cy="{cy:.1f}" data-period="240">')
    for ox, oy in centers:
        c.add(f'<circle cx="{ox:.1f}" cy="{oy:.1f}" r="{r_base*0.5:.1f}" fill="{pal["secondary"]}" fill-opacity="0.08" stroke="{pal["secondary"]}" stroke-width="{1.35*sc:.2f}"/>')

    lines_all = []
    for i in range(len(centers)):
        for j in range(i + 1, len(centers)):
            lines_all.append(f"M {centers[i][0]:.1f},{centers[i][1]:.1f} L {centers[j][0]:.1f},{centers[j][1]:.1f}")
    c.add(f'<path d="{" ".join(lines_all)}" stroke="{pal["accent"]}" stroke-width="{1.05*sc:.2f}" opacity="0.65"/>')

    for ox, oy in centers:
        c.add(f'<circle class="pulse-node" cx="{ox:.1f}" cy="{oy:.1f}" r="{4.2*sc:.1f}" fill="{pal["accent"]}"/>')
    c.add('</g>')
    c.render(out_svg)


def gen_turbine(W, H, seed, pal, out_svg):
    c = CanvasComposer(W, H, seed, pal, "lab", "TURBOFAN ENGINE // AXIAL COMPRESSOR SECTION", "AEROSPACE PROPULSION SCHEMATIC")
    sc = c.sc
    cx, cy = W * 0.5, H * 0.5
    max_r = min(c.cw, c.ch) * 0.44

    stages = [
        (1.00, 48, 1.4, pal["ink"], 60),
        (0.84, 38, -1.8, pal["accent"], -45),
        (0.68, 32, 2.2, pal["secondary"], 35),
        (0.52, 24, -2.5, pal["ink"], -28),
        (0.36, 18, 2.8, pal["accent"], 22),
    ]
    for r_mult, n_blades, twist, col, per in stages:
        r_out = max_r * r_mult
        r_in = r_out * 0.78
        c.add(f'<g class="orbit-body" data-cx="{cx:.1f}" data-cy="{cy:.1f}" data-period="{per}">')
        c.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_out:.1f}" fill="none" stroke="{col}" stroke-width="{1.8*sc:.2f}"/>')
        c.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_in:.1f}" fill="none" stroke="{col}" stroke-width="{1.2*sc:.2f}"/>')
        for b in range(n_blades):
            a1 = (b / n_blades) * math.pi * 2
            a2 = a1 + (twist / n_blades)
            x1, y1 = cx + math.cos(a1) * r_in, cy + math.sin(a1) * r_in
            x2, y2 = cx + math.cos(a2) * r_out, cy + math.sin(a2) * r_out
            c.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="{1.4*sc:.2f}" opacity="0.82"/>')
        c.add('</g>')

    c.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{max_r*0.22:.1f}" fill="{pal["accent"]}" fill-opacity="0.22" stroke="{pal["accent"]}" stroke-width="{2.4*sc:.2f}"/>')
    c.add(f'<path d="M {cx - max_r*0.16:.1f},{cy:.1f} A {max_r*0.16:.1f},{max_r*0.16:.1f} 0 0,1 {cx + max_r*0.16:.1f},{cy:.1f}" fill="none" stroke="{pal["ink"]}" stroke-width="{2.2*sc:.2f}"/>')
    c.render(out_svg)


def gen_brutalism(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "SWISS BRUTALISM // INTERNATIONAL TYPOGRAPHIC GRID", "ZÜRICH 1968 · ASYMMETRIC MODULARITY")
    sc = c.sc

    rects = [(c.x0, c.y0, c.cw, c.ch, 0)]
    for _ in range(14):
        idx = rng.randrange(len(rects))
        rx, ry, rw, rh, dep = rects.pop(idx)
        if rw > rh and rw > 220 * sc:
            split = rw * rng.uniform(0.32, 0.68)
            rects.append((rx, ry, split, rh, dep + 1))
            rects.append((rx + split, ry, rw - split, rh, dep + 1))
        elif rh > 180 * sc:
            split = rh * rng.uniform(0.32, 0.68)
            rects.append((rx, ry, rw, split, dep + 1))
            rects.append((rx, ry + split, rw, rh - split, dep + 1))
        else:
            rects.append((rx, ry, rw, rh, dep))

    words = ["GRID", "SYSTEM", "MODUL", "FORM", "RASTER", "01", "1968", "ZÜRICH", "HELVETICA", "SPACE", "RATIO", "AXIS"]
    for idx_r, (rx, ry, rw, rh, _) in enumerate(rects):
        fill_c = pal["accent"] if idx_r % 5 == 0 else (pal["ink"] if idx_r % 4 == 1 else pal["bg_center"])
        txt_c = pal["bg_center"] if fill_c in (pal["accent"], pal["ink"]) else pal["ink"]
        c.add(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{rw:.1f}" height="{rh:.1f}" fill="{fill_c}" stroke="{pal["ink"]}" stroke-width="{2.4*sc:.2f}"/>')
        if rw > 160 * sc and rh > 90 * sc:
            f_sz = min(int(rh * 0.42), int(rw * 0.22))
            w_lbl = rng.choice(words)
            c.add(f'<text x="{rx + 18*sc:.1f}" y="{ry + rh - 18*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(14, f_sz)}" font-weight="700" fill="{txt_c}" letter-spacing="-1.5">{w_lbl}</text>')
    c.render(out_svg)


def get_all_renderers(gpx_path: str = "") -> dict:
    return {
        "map": lambda w, h, s, p, o: render_mode_map(w, h, s, p, o, gpx_path=gpx_path),
        "city": render_mode_city, "world": render_mode_world, "astro": render_mode_astro,
        "circuit": render_mode_circuit, "abyss": render_mode_abyss, "orbital": render_mode_orbital,
        "quantum": render_mode_quantum, "mycelium": render_mode_mycelium, "gravity": render_mode_gravity,
        "chrono": render_mode_chrono, "seismo": render_mode_seismo, "cybernet": render_mode_cybernet, "biolume": render_mode_biolume, "cymatics": render_mode_cymatics, "topo_classic": render_mode_topo_classic,
        "vortex": gen_vortex, "attractor": gen_attractor, "penrose": gen_penrose,
        "reaction": gen_reaction, "voronoi": gen_voronoi, "flowfield": gen_flowfield,
        "boids": gen_boids, "lsystem": gen_lsystem, "bauhaus": gen_bauhaus,
        "ukiyoe": gen_ukiyoe, "opart": gen_opart, "stained": gen_stained,
        "maze": gen_maze, "spirograph": gen_spirograph, "plasma": gen_plasma,
        "ridge": gen_ridge, "phyllotaxis": gen_phyllotaxis, "origami": gen_origami,
        "caustics": gen_caustics, "diffraction": gen_diffraction, "lorenz3d": gen_lorenz3d,
        "klein3d": gen_klein3d, "iso3d": gen_iso3d, "dla": gen_dla, "lenia": gen_lenia,
        "escher": gen_escher, "pulsar": gen_pulsar, "girih": gen_girih, "hilbert": gen_hilbert,
        "lensing": gen_lensing, "engraving": gen_engraving, "julia": gen_julia,
        "metatron": gen_metatron, "turbine": gen_turbine, "brutalism": gen_brutalism,
        "magnetosphere": render_mode_magnetosphere, "sonar": render_mode_sonar,
        "feynman": render_mode_feynman, "kepler_orrery": render_mode_kepler_orrery,
        "lissajous": gen_lissajous, "spiro_guilloche": gen_spiro_guilloche,
        "moire": gen_moire, "hyperbolic": gen_hyperbolic,
        "torus_knot": gen_torus_knot, "mobius": gen_mobius, "icosahedron": gen_icosahedron,
        "celtic_knot": gen_celtic_knot, "astrolabe_pro": gen_astrolabe_pro,
        "cyber_circuit": gen_cyber_circuit, "smith_chart": gen_smith_chart,
        # v15 engines
        "physarum": gen_physarum, "fluid": gen_fluid, "galaxy": gen_galaxy, "aurora": gen_aurora,
        "truchet": gen_truchet, "circle_pack": gen_circle_pack, "dunes": gen_dunes,
        "field_lines": gen_field_lines, "ripple": gen_ripple, "retrowave": gen_retrowave,
    }

