import math
import random
from .geometry import catmull_rom_svg, generate_name, build_hud_bars, build_hud_curve
from .composer import svg_header_and_frame, svg_footer_hud, CanvasComposer


# --- SCI (+4) ---
def render_mode_magnetosphere(W, H, seed, palette, out_svg):
    rng = random.Random(seed)
    sc = min(W / 2560.0, H / 1440.0)
    margin = int(64 * sc)
    px_c, py_c = W * 0.42, H * 0.50
    r_planet = min(W, H) * 0.065
    tilt = rng.uniform(-0.28, 0.28)

    parts = svg_header_and_frame(W, H, sc, margin, palette)
    parts.append('<g id="sim-stage" clip-path="url(#mapBounds)">')

    # Wiatr słoneczny z lewej strony
    for wy_i in range(18):
        wy = margin + (H - 2 * margin) * ((wy_i + 0.5) / 18.0)
        parts.append(f'  <line x1="{margin}" y1="{wy:.1f}" x2="{px_c - r_planet*3.2:.1f}" y2="{wy:.1f}" stroke="{palette["water"]}" stroke-width="{0.75*sc:.2f}" stroke-dasharray="12,8" opacity="0.32"/>')

    # Fala uderzeniowa (Bow Shock) i magnetopauza
    for mult, col, sw, dash in [(2.6, palette["accent"], 1.8, ""), (2.1, palette["water"], 1.25, "6,4")]:
        b_pts = []
        for k in range(61):
            t = -1.25 + (k / 60.0) * 2.50
            bx = px_c - r_planet * mult * math.cos(t * 0.85) + (t * t) * r_planet * 1.45
            by = py_c + r_planet * mult * 1.65 * math.sin(t)
            b_pts.append((bx, by))
        d_attr = f'stroke-dasharray="{dash}"' if dash else ""
        parts.append(f'  <path d="{catmull_rom_svg(b_pts)}" fill="none" stroke="{col}" stroke-width="{sw*sc:.2f}" {d_attr} opacity="0.78"/>')

    # Linie pola dipolowego ściskane po stronie dziennej i rozciągnięte w ogon magnetyczny
    flux_vals = []
    for shell in range(1, 13):
        l_val = 1.45 + shell * 0.48
        flux_vals.append(math.exp(-((shell - 5.5) / 2.8) ** 2) * 100.0)
        for side in (-1.0, 1.0):
            pts = []
            for s in range(70):
                theta = 0.14 + (s / 69.0) * (math.pi - 0.28)
                r = r_planet * l_val * (math.sin(theta) ** 2)
                lx = side * r * math.sin(theta)
                ly = -r * math.cos(theta)
                # Asymetria wiatru słonecznego (kompresja z lewej, ogon z prawej)
                if lx < 0:
                    lx *= 0.62
                else:
                    lx *= (1.0 + 0.22 * shell)
                rx = px_c + lx * math.cos(tilt) - ly * math.sin(tilt)
                ry = py_c + lx * math.sin(tilt) + ly * math.cos(tilt)
                pts.append((rx, ry))
            col = palette["accent"] if shell in (4, 8) else palette["water"]
            sw = (1.45 if shell in (4, 8) else 0.90) * sc
            parts.append(f'  <path d="{catmull_rom_svg(pts)}" fill="none" stroke="{col}" stroke-width="{sw:.2f}" opacity="0.68"/>')

    # Planeta i pasy Van Allena
    parts.append(f'  <circle cx="{px_c:.1f}" cy="{py_c:.1f}" r="{r_planet*1.85:.1f}" fill="none" stroke="{palette["accent"]}" stroke-width="{4.5*sc:.2f}" opacity="0.18"/>')
    parts.append(f'  <circle cx="{px_c:.1f}" cy="{py_c:.1f}" r="{r_planet:.1f}" fill="{palette["bg_center"]}" stroke="{palette["accent"]}" stroke-width="{2.2*sc:.2f}"/>')
    parts.append(f'  <path d="M {px_c:.1f},{py_c - r_planet:.1f} A {r_planet:.1f},{r_planet:.1f} 0 0,0 {px_c:.1f},{py_c + r_planet:.1f} Z" fill="{palette["accent"]}" opacity="0.28"/>')
    parts.append('</g>')

    pw, ph = int(345 * sc), int(106 * sc)
    px0, py0 = margin + int(22 * sc), margin + int(22 * sc)
    widget = build_hud_bars(px0, py0, pw, ph, sc, palette, flux_vals, "VAN ALLEN RADIATION BELTS", "SOLAR WIND 480 KM/S // IMF Bz -6.4 nT")
    parts.extend(svg_footer_hud(W, H, sc, margin, palette, seed, "MAGNETOSPHERE", f"DIPOLE TILT {math.degrees(tilt):+.1f}° // L-SHELLS 1.4..7.2", "BOW SHOCK + MAGNETOTAIL", "SCALE 1:64,000,000", widget))
    with open(out_svg, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))


def render_mode_sonar(W, H, seed, palette, out_svg):
    rng = random.Random(seed)
    sc = min(W / 2560.0, H / 1440.0)
    margin = int(64 * sc)
    cx, cy = W * 0.50, H * 0.50
    max_r = min(W, H) * 0.43

    parts = svg_header_and_frame(W, H, sc, margin, palette)
    parts.append('<g id="sim-stage" clip-path="url(#mapBounds)">')

    for ring_i in range(1, 7):
        r = max_r * (ring_i / 6.0)
        parts.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="none" stroke="{palette["accent"] if ring_i == 6 else palette["grid"]}" stroke-width="{(1.4 if ring_i == 6 else 0.85)*sc:.2f}" stroke-dasharray="{"" if ring_i in (3,6) else "4,4"}" opacity="0.55"/>')

    for deg in range(0, 360, 15):
        rad = math.radians(deg)
        parts.append(f'  <line x1="{cx:.1f}" y1="{cy:.1f}" x2="{cx+math.cos(rad)*max_r:.1f}" y2="{cy+math.sin(rad)*max_r:.1f}" stroke="{palette["grid"]}" stroke-width="{0.65*sc:.2f}" opacity="0.35"/>')

    # Wiązka skanująca PPI
    sweep_ang = rng.uniform(0, math.pi * 2)
    a1, a2 = sweep_ang - 0.32, sweep_ang
    x1, y1 = cx + math.cos(a1) * max_r, cy + math.sin(a1) * max_r
    x2, y2 = cx + math.cos(a2) * max_r, cy + math.sin(a2) * max_r
    parts.append(f'  <path d="M {cx:.1f},{cy:.1f} L {x1:.1f},{y1:.1f} A {max_r:.1f},{max_r:.1f} 0 0,1 {x2:.1f},{y2:.1f} Z" fill="{palette["water"]}" opacity="0.16"/>')
    parts.append(f'  <line x1="{cx:.1f}" y1="{cy:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{palette["accent"]}" stroke-width="{2.0*sc:.2f}"/>')

    # Echa sonarowe i kontury dna
    lofar = [rng.uniform(0.15, 0.45) for _ in range(48)]
    for t_i in range(9):
        tang = rng.uniform(0, math.pi * 2)
        tdist = rng.uniform(0.18, 0.90) * max_r
        tx, ty = cx + math.cos(tang) * tdist, cy + math.sin(tang) * tdist
        lofar[int((tang / (math.pi * 2)) * 47)] = 0.95
        parts.append(f'  <circle cx="{tx:.1f}" cy="{ty:.1f}" r="{12*sc:.1f}" fill="none" stroke="{palette["accent"]}" stroke-width="{0.8*sc:.2f}" stroke-dasharray="2,2" opacity="0.65"/>')
        parts.append(f'  <circle cx="{tx:.1f}" cy="{ty:.1f}" r="{3.8*sc:.1f}" fill="{palette["accent"]}"/>')
        parts.append(f'  <text x="{tx+10*sc:.1f}" y="{ty+4*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.5*sc))}" font-weight="700" fill="{palette["text"]}">TGT-{t_i+1:02d} [{int(tdist/sc*12)}m]</text>')

    parts.append('</g>')
    pw, ph = int(345 * sc), int(106 * sc)
    px0, py0 = margin + int(22 * sc), margin + int(22 * sc)
    widget = build_hud_curve(px0, py0, pw, ph, sc, palette, [(lofar, palette["water"], 1.35)], "LOFAR HYDROPHONE SPECTRUM", "PING 3.5 kHz // 9 CONTACTS TRACKED")
    parts.extend(svg_footer_hud(W, H, sc, margin, palette, seed, "SONAR-PPI", "ACTIVE HYDROACOUSTIC SWEEP", "SOUND VELOCITY 1,482 M/S", "RANGE 12 KM", widget))
    with open(out_svg, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))


def render_mode_feynman(W, H, seed, palette, out_svg):
    rng = random.Random(seed)
    sc = min(W / 2560.0, H / 1440.0)
    margin = int(64 * sc)

    parts = svg_header_and_frame(W, H, sc, margin, palette)
    parts.append('<g id="sim-stage" clip-path="url(#mapBounds)">')

    cols, rows = 3, 2
    cw = (W - 2 * margin - int(120 * sc)) / cols
    ch = (H - 2 * margin - int(220 * sc)) / rows
    particles = ["e⁻", "e⁺", "γ", "q", "q̄", "g", "Z⁰", "W⁺", "H⁰", "νₑ"]

    for r in range(rows):
        for c_i in range(cols):
            bx = margin + int(60 * sc) + c_i * cw
            by = margin + int(130 * sc) + r * ch
            pad = 26 * sc
            rx, ry, rw, rh = bx + pad, by + pad, cw - 2 * pad, ch - 2 * pad
            parts.append(f'  <rect x="{rx:.1f}" y="{ry:.1f}" width="{rw:.1f}" height="{rh:.1f}" fill="{palette["contour_major"]}" fill-opacity="0.06" stroke="{palette["grid"]}" stroke-width="{0.9*sc:.2f}"/>')

            v1 = (rx + rw * 0.34, ry + rh * 0.50)
            v2 = (rx + rw * 0.66, ry + rh * 0.50)
            p_in1, p_in2 = (rx + rw * 0.12, ry + rh * 0.24), (rx + rw * 0.12, ry + rh * 0.76)
            p_out1, p_out2 = (rx + rw * 0.88, ry + rh * 0.24), (rx + rw * 0.88, ry + rh * 0.76)

            for p_start, p_end in [(p_in1, v1), (p_in2, v1), (v2, p_out1), (v2, p_out2)]:
                parts.append(f'  <line x1="{p_start[0]:.1f}" y1="{p_start[1]:.1f}" x2="{p_end[0]:.1f}" y2="{p_end[1]:.1f}" stroke="{palette["text"]}" stroke-width="{1.5*sc:.2f}"/>')

            # Foton / Bozon falisty (Propagator)
            w_pts = []
            for k in range(37):
                t = k / 36.0
                wx = v1[0] + (v2[0] - v1[0]) * t
                wy = v1[1] + math.sin(t * math.pi * 8.0) * (11.0 * sc)
                w_pts.append(f"{wx:.1f},{wy:.1f}")
            parts.append(f'  <polyline points="{" ".join(w_pts)}" fill="none" stroke="{palette["accent"]}" stroke-width="{1.8*sc:.2f}"/>')

            for vx, vy in (v1, v2):
                parts.append(f'  <circle cx="{vx:.1f}" cy="{vy:.1f}" r="{4.5*sc:.1f}" fill="{palette["accent"]}"/>')

            lbls = [rng.choice(particles) for _ in range(5)]
            parts.append(f'  <text x="{rx+10*sc:.1f}" y="{ry+18*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(8,int(9.5*sc))}" font-weight="700" fill="{palette["accent"]}">CHANNEL-0{r*cols+c_i+1}: {lbls[0]}+{lbls[1]} → {lbls[2]} → {lbls[3]}+{lbls[4]}</text>')

    parts.append('</g>')
    cross_sec = [math.exp(-((k - 18) / 4.2) ** 2) + 0.12 * math.sin(k * 0.5) for k in range(36)]
    pw, ph = int(345 * sc), int(106 * sc)
    px0, py0 = margin + int(22 * sc), margin + int(22 * sc)
    widget = build_hud_curve(px0, py0, pw, ph, sc, palette, [(cross_sec, palette["accent"], 1.4)], "BREIT-WIGNER RESONANCE σ(E)", "Z⁰ PEAK 91.187 GeV // α = 1/137.036")
    parts.extend(svg_footer_hud(W, H, sc, margin, palette, seed, "QED-FEYNMAN", "6 SCATTERING AMPLITUDES", "PERTURBATIVE LOOP ORDER O(α²)", "UNITARITY MATRIX", widget))
    with open(out_svg, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))


def render_mode_kepler_orrery(W, H, seed, palette, out_svg):
    rng = random.Random(seed)
    sc = min(W / 2560.0, H / 1440.0)
    margin = int(64 * sc)
    cx, cy = W * 0.50, H * 0.50
    max_r = min(W, H) * 0.43

    parts = svg_header_and_frame(W, H, sc, margin, palette)
    parts.append('<g id="sim-stage" clip-path="url(#mapBounds)">')

    # Siatka astrolabium
    for deg in range(0, 360, 10):
        rad = math.radians(deg)
        parts.append(f'  <line x1="{cx+math.cos(rad)*max_r*0.92:.1f}" y1="{cy+math.sin(rad)*max_r*0.92:.1f}" x2="{cx+math.cos(rad)*max_r:.1f}" y2="{cy+math.sin(rad)*max_r:.1f}" stroke="{palette["text"]}" stroke-width="{(1.2 if deg%30==0 else 0.6)*sc:.2f}" opacity="0.65"/>')

    planets = []
    periods = []
    for p_i in range(8):
        r_orb = max_r * (0.16 + p_i * 0.095)
        periods.append((p_i + 1) ** 1.5)
        ang = rng.uniform(0, math.pi * 2)
        px, py = cx + math.cos(ang) * r_orb, cy + math.sin(ang) * r_orb
        planets.append((px, py, r_orb, ang))
        parts.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_orb:.1f}" fill="none" stroke="{palette["accent"] if p_i in (2, 5) else palette["grid"]}" stroke-width="{(1.3 if p_i in (2,5) else 0.85)*sc:.2f}" opacity="0.62"/>')
        parts.append(f'  <circle cx="{px:.1f}" cy="{py:.1f}" r="{(4.0 + (p_i%3)*1.6)*sc:.1f}" fill="{palette["accent"] if p_i%2==0 else palette["water"]}"/>')
        parts.append(f'  <text x="{px+9*sc:.1f}" y="{py+3*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.2*sc))}" fill="{palette["text"]}">ORB-0{p_i+1}</text>')

    # Linie rezonansu między planetami
    for i in range(len(planets) - 1):
        parts.append(f'  <line x1="{planets[i][0]:.1f}" y1="{planets[i][1]:.1f}" x2="{planets[i+1][0]:.1f}" y2="{planets[i+1][1]:.1f}" stroke="{palette["water"]}" stroke-width="{0.85*sc:.2f}" stroke-dasharray="3,4" opacity="0.52"/>')

    parts.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{14*sc:.1f}" fill="{palette["accent"]}" opacity="0.28"/>')
    parts.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{6.5*sc:.1f}" fill="{palette["accent"]}"/>')
    parts.append('</g>')

    pw, ph = int(345 * sc), int(106 * sc)
    px0, py0 = margin + int(22 * sc), margin + int(22 * sc)
    widget = build_hud_bars(px0, py0, pw, ph, sc, palette, periods, "KEPLER HARMONIC LAW T² ∝ a³", "8 ORBITAL BODIES // LAPLACE 4:2:1 RESONANCE")
    parts.extend(svg_footer_hud(W, H, sc, margin, palette, seed, "ORRERY-ASTRO", "CELESTIAL MECHANICS // 8 PLANETS", "SYZYGY ALIGNMENT TELEMETRY", "EPHEMERIS J2000", widget))
    with open(out_svg, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))


# --- ART (+4) ---
def gen_lissajous(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "LISSAJOUS MATRIX // HARMONIC PHASE TABLE", "COUPLED SINUSOIDAL OSCILLATORS")
    sc = c.sc
    cols, rows = 6, 4
    cw, ch = c.cw / cols, c.ch / rows
    rad = min(cw, ch) * 0.38
    phase_off = rng.uniform(0, math.pi)

    for r in range(rows):
        for col in range(cols):
            cx = c.x0 + (col + 0.5) * cw
            cy = c.y0 + (r + 0.5) * ch
            fx, fy = col + 1, r + 2
            delta = phase_off + (col + r) * 0.38
            pts = []
            for k in range(241):
                t = (k / 240.0) * math.pi * 2.0
                x = cx + rad * math.sin(fx * t + delta)
                y = cy + rad * math.sin(fy * t)
                pts.append(f"{x:.1f},{y:.1f}")
            is_hi = (col + r) % 3 == 0
            c.add(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{pal["accent"] if is_hi else pal["secondary"]}" stroke-width="{(1.55 if is_hi else 1.05)*sc:.2f}" opacity="0.82"/>')
    c.render(out_svg)


def gen_spiro_guilloche(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "HYPOTROCHOID ROSETTE // EPICYCLIC LATHE", "MULTI-LAYER GUILLOCHE INTERFERENCE")
    sc = c.sc
    cx, cy = W * 0.50, H * 0.50
    max_r = min(c.cw, c.ch) * 0.44

    for layer, (R, r, d, col, sw) in enumerate([
        (max_r * 0.72, max_r * (0.21 + rng.uniform(-0.04, 0.04)), max_r * 0.26, pal["secondary"], 0.95),
        (max_r * 0.66, max_r * (0.15 + rng.uniform(-0.03, 0.03)), max_r * 0.31, pal["accent"], 1.15),
        (max_r * 0.58, max_r * (0.11 + rng.uniform(-0.02, 0.02)), max_r * 0.22, pal["ink"], 0.80),
    ]):
        pts = []
        steps = 2200
        for k in range(steps + 1):
            t = (k / steps) * math.pi * 24.0
            x = cx + (R - r) * math.cos(t) + d * math.cos(((R - r) / r) * t)
            y = cy + (R - r) * math.sin(t) - d * math.sin(((R - r) / r) * t)
            pts.append(f"{x:.1f},{y:.1f}")
        c.add(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{col}" stroke-width="{sw*sc:.2f}" opacity="0.74"/>')
    c.render(out_svg)


def gen_moire(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "fullbleed", "OPTICAL MOIRE // BEAT FREQUENCY", "SUPERPOSED RADIAL GRATINGS")
    sc = c.sc
    c1 = (W * rng.uniform(0.32, 0.45), H * rng.uniform(0.38, 0.62))
    c2 = (W * rng.uniform(0.55, 0.68), H * rng.uniform(0.38, 0.62))
    max_r = math.hypot(W, H) * 0.65
    step = 11.5 * sc

    for idx_c, (ox, oy) in enumerate((c1, c2)):
        col = pal["accent"] if idx_c == 0 else pal["secondary"]
        r = step
        rings = []
        while r < max_r:
            rings.append(f'<circle cx="{ox:.1f}" cy="{oy:.1f}" r="{r:.1f}"/>')
            r += step * (1.0 if idx_c == 0 else 1.035)
        c.add(f'<g fill="none" stroke="{col}" stroke-width="{1.05*sc:.2f}" opacity="0.62">{"".join(rings)}</g>')
    c.render(out_svg)


def gen_hyperbolic(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "POINCARE DISK // HYPERBOLIC TESSELLATION", "NON-EUCLIDEAN GEODESIC ARCS")
    sc = c.sc
    cx, cy = W * 0.50, H * 0.50
    R = min(c.cw, c.ch) * 0.45
    rot0 = rng.uniform(0, math.pi)

    c.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{R:.1f}" fill="{pal["bg_inner"]}" stroke="{pal["accent"]}" stroke-width="{2.2*sc:.2f}"/>')

    for tier, n_arcs in enumerate([6, 12, 24, 48]):
        ang_span = (math.pi * 2.0) / n_arcs
        col = pal["accent"] if tier in (0, 2) else pal["secondary"]
        sw = (1.65 - tier * 0.25) * sc
        for i in range(n_arcs):
            a1 = rot0 + i * ang_span
            a2 = a1 + ang_span * (1.85 if tier < 2 else 1.35)
            p1 = (cx + math.cos(a1) * R, cy + math.sin(a1) * R)
            p2 = (cx + math.cos(a2) * R, cy + math.sin(a2) * R)
            mid_a = (a1 + a2) * 0.5
            pull = R * (0.25 + tier * 0.16)
            ctrl = (cx + math.cos(mid_a) * pull, cy + math.sin(mid_a) * pull)
            c.add(f'<path d="M {p1[0]:.1f},{p1[1]:.1f} Q {ctrl[0]:.1f},{ctrl[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}" fill="none" stroke="{col}" stroke-width="{sw:.2f}" opacity="0.78"/>')
    c.render(out_svg)


# --- 3D (+3) ---
def gen_torus_knot(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "TORUS KNOT (p,q) // 3D TOPOLOGY", "PARAMETRIC KNOT PROJECTION")
    sc = c.sc
    cx, cy = W * 0.50, H * 0.50
    scale = min(c.cw, c.ch) * 0.14
    p_k, q_k = rng.choice([(3, 5), (3, 7), (4, 7), (5, 8), (2, 7)])
    ay = rng.uniform(0, math.pi * 2)
    ax = rng.uniform(0.35, 0.85)

    steps = 720
    pts3 = []
    for k in range(steps + 1):
        t = (k / steps) * math.pi * 2.0
        r = math.cos(q_k * t) + 2.2
        x = r * math.cos(p_k * t)
        y = r * math.sin(p_k * t)
        z = -math.sin(q_k * t) * 1.4
        # Obrót 3D
        x1 = x * math.cos(ay) + z * math.sin(ay)
        z1 = -x * math.sin(ay) + z * math.cos(ay)
        y2 = y * math.cos(ax) - z1 * math.sin(ax)
        z2 = y * math.sin(ax) + z1 * math.cos(ax)
        fov = 6.0 / max(1.5, 6.0 - z2)
        pts3.append((cx + x1 * scale * fov, cy + y2 * scale * fov, z2))

    for strand_off, col, sw in [(0.0, pal["accent"], 2.4), (10.0 * sc, pal["secondary"], 1.15), (-10.0 * sc, pal["water"], 1.15)]:
        poly = [f"{px + strand_off:.1f},{py + strand_off*0.5:.1f}" for px, py, _ in pts3]
        c.add(f'<polyline points="{" ".join(poly)}" fill="none" stroke="{col}" stroke-width="{sw*sc:.2f}" opacity="0.82"/>')
    c.render(out_svg)


def gen_mobius(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "MOBIUS STRIP // NON-ORIENTABLE MANIFOLD", "SINGLE-SIDED TOPOLOGICAL SURFACE")
    sc = c.sc
    cx, cy = W * 0.50, H * 0.50
    scale = min(c.cw, c.ch) * 0.25
    ax = rng.uniform(0.45, 0.95)
    ay = rng.uniform(-0.5, 0.5)

    u_steps, v_steps = 120, 14
    grid_2d = []
    for ui in range(u_steps + 1):
        u = (ui / u_steps) * math.pi * 2.0
        row = []
        for vi in range(v_steps + 1):
            v = -0.45 + (vi / v_steps) * 0.90
            x = (1.0 + v * 0.5 * math.cos(u * 0.5)) * math.cos(u)
            y = (1.0 + v * 0.5 * math.cos(u * 0.5)) * math.sin(u)
            z = v * 0.5 * math.sin(u * 0.5)
            x1 = x * math.cos(ay) + z * math.sin(ay)
            z1 = -x * math.sin(ay) + z * math.cos(ay)
            y2 = y * math.cos(ax) - z1 * math.sin(ax)
            z2 = y * math.sin(ax) + z1 * math.cos(ax)
            fov = 4.5 / max(1.2, 4.5 - z2)
            row.append((cx + x1 * scale * fov, cy + y2 * scale * fov))
        grid_2d.append(row)

    for vi in range(v_steps + 1):
        pts = [f"{grid_2d[ui][vi][0]:.1f},{grid_2d[ui][vi][1]:.1f}" for ui in range(u_steps + 1)]
        is_edge = vi in (0, v_steps)
        c.add(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{pal["accent"] if is_edge else pal["secondary"]}" stroke-width="{(2.2 if is_edge else 0.95)*sc:.2f}" opacity="{0.90 if is_edge else 0.58}"/>')

    for ui in range(0, u_steps, 2):
        pts = [f"{grid_2d[ui][vi][0]:.1f},{grid_2d[ui][vi][1]:.1f}" for vi in range(v_steps + 1)]
        c.add(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{pal["water"]}" stroke-width="{0.8*sc:.2f}" opacity="0.45"/>')
    c.render(out_svg)


def gen_icosahedron(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "lab", "GEODESIC POLYHEDRON // SUBDIVIDED ICOSAHEDRON", "3D SPHERICAL TRIANGULATION")
    sc = c.sc
    cx, cy = W * 0.50, H * 0.50
    R = min(c.cw, c.ch) * 0.40
    ax, ay = rng.uniform(0.2, 1.2), rng.uniform(0.2, 2.2)

    phi = (1.0 + math.sqrt(5.0)) / 2.0
    raw_v = [
        (-1, phi, 0), (1, phi, 0), (-1, -phi, 0), (1, -phi, 0),
        (0, -1, phi), (0, 1, phi), (0, -1, -phi), (0, 1, -phi),
        (phi, 0, -1), (phi, 0, 1), (-phi, 0, -1), (-phi, 0, 1),
    ]
    verts = []
    for x, y, z in raw_v:
        ln = math.sqrt(x*x + y*y + z*z)
        verts.append((x/ln, y/ln, z/ln))

    faces = [
        (0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),
        (1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),
        (3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),
        (4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1),
    ]

    for _ in range(2):
        new_faces = []
        mid_cache = {}
        def midpoint(i1, i2):
            key = (min(i1, i2), max(i1, i2))
            if key not in mid_cache:
                mx = (verts[i1][0] + verts[i2][0]) * 0.5
                my = (verts[i1][1] + verts[i2][1]) * 0.5
                mz = (verts[i1][2] + verts[i2][2]) * 0.5
                ln = math.sqrt(mx*mx + my*my + mz*mz)
                mid_cache[key] = len(verts)
                verts.append((mx/ln, my/ln, mz/ln))
            return mid_cache[key]
        for a, b, d in faces:
            ab, bc, ca = midpoint(a, b), midpoint(b, d), midpoint(d, a)
            new_faces.extend([(a, ab, ca), (b, bc, ab), (d, ca, bc), (ab, bc, ca)])
        faces = new_faces

    proj = []
    for x, y, z in verts:
        x1 = x * math.cos(ay) + z * math.sin(ay)
        z1 = -x * math.sin(ay) + z * math.cos(ay)
        y2 = y * math.cos(ax) - z1 * math.sin(ax)
        z2 = y * math.sin(ax) + z1 * math.cos(ax)
        proj.append((cx + x1 * R, cy + y2 * R, z2))

    back_edges, front_edges = [], []
    seen = set()
    for a, b, d in faces:
        for u, v in ((a, b), (b, d), (d, a)):
            e = (min(u, v), max(u, v))
            if e in seen:
                continue
            seen.add(e)
            p1, p2 = proj[u], proj[v]
            seg = f"M {p1[0]:.1f},{p1[1]:.1f} L {p2[0]:.1f},{p2[1]:.1f}"
            if (p1[2] + p2[2]) * 0.5 < 0:
                back_edges.append(seg)
            else:
                front_edges.append(seg)

    c.add(f'<path d="{" ".join(back_edges)}" stroke="{pal["muted"]}" stroke-width="{0.65*sc:.2f}" stroke-dasharray="3,4" opacity="0.34"/>')
    c.add(f'<path d="{" ".join(front_edges)}" stroke="{pal["secondary"]}" stroke-width="{1.15*sc:.2f}" opacity="0.82"/>')
    for px, py, pz in proj:
        if pz > 0.15:
            c.add(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{2.4*sc:.2f}" fill="{pal["accent"]}"/>')
    c.render(out_svg)


# --- PRO (+4) ---
def gen_celtic_knot(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "CELTIC INTERLACE // ENDLESS KNOT", "SYMMETRIC BRAIDED TOPOLOGY")
    sc = c.sc
    cx, cy = W * 0.50, H * 0.50
    max_r = min(c.cw, c.ch) * 0.42
    lobes = rng.choice([4, 6, 8])

    for ring_i, (r_base, amp, sw, col) in enumerate([
        (max_r * 0.72, max_r * 0.18, 12.0, pal["ink"]),
        (max_r * 0.72, max_r * 0.18, 7.0, pal["accent"]),
        (max_r * 0.44, max_r * 0.12, 8.0, pal["secondary"]),
    ]):
        pts = []
        steps = 480
        for k in range(steps + 1):
            t = (k / steps) * math.pi * 2.0
            r = r_base + amp * math.cos(lobes * t)
            pts.append(f"{cx + math.cos(t)*r:.1f},{cy + math.sin(t)*r:.1f}")
        c.add(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{col}" stroke-width="{sw*sc:.2f}" stroke-linejoin="round" opacity="0.86"/>')
    c.render(out_svg)


def gen_astrolabe_pro(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "PLANISPHERIC ASTROLABE // MATER &amp; RETE", "MEDIEVAL CELESTIAL COMPUTER")
    sc = c.sc
    cx, cy = W * 0.50, H * 0.50
    R = min(c.cw, c.ch) * 0.44
    rot_rete = rng.uniform(0, 360)

    c.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{R:.1f}" fill="none" stroke="{pal["ink"]}" stroke-width="{3.2*sc:.2f}"/>')
    c.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{R*0.92:.1f}" fill="none" stroke="{pal["accent"]}" stroke-width="{1.4*sc:.2f}"/>')

    # Almukantaraty (przesunięte okręgi wysokości nad horyzontem)
    for k in range(1, 9):
        off_y = -R * 0.18 * (k / 8.0)
        rad_a = R * (0.22 + k * 0.082)
        c.add(f'<circle cx="{cx:.1f}" cy="{cy + off_y:.1f}" r="{rad_a:.1f}" fill="none" stroke="{pal["secondary"]}" stroke-width="{0.9*sc:.2f}" opacity="0.62"/>')

    # Ekliptyka (pierścień Zodiaku na Rete)
    c.add(f'<circle cx="{cx + R*0.14:.1f}" cy="{cy - R*0.10:.1f}" r="{R*0.64:.1f}" fill="none" stroke="{pal["accent"]}" stroke-width="{2.2*sc:.2f}"/>')
    # Wskazówka Alidade
    rad_al = math.radians(rot_rete)
    c.add(f'<line x1="{cx - math.cos(rad_al)*R*0.92:.1f}" y1="{cy - math.sin(rad_al)*R*0.92:.1f}" x2="{cx + math.cos(rad_al)*R*0.92:.1f}" y2="{cy + math.sin(rad_al)*R*0.92:.1f}" stroke="{pal["accent"]}" stroke-width="{2.4*sc:.2f}"/>')
    c.render(out_svg)


def gen_cyber_circuit(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "lab", "HIGH-DENSITY PCB // BGA &amp; DIFFERENTIAL PAIRS", "IMPEDANCE-CONTROLLED ROUTING")
    sc = c.sc

    # Układ BGA w centrum
    bx, by = W * 0.50 - 110 * sc, H * 0.50 - 110 * sc
    bsz = 220 * sc
    c.add(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bsz:.1f}" height="{bsz:.1f}" fill="{pal["bg_inner"]}" stroke="{pal["accent"]}" stroke-width="{2.2*sc:.2f}"/>')

    for i in range(12):
        for j in range(12):
            px = bx + (i + 1) * (bsz / 14.0)
            py = by + (j + 1) * (bsz / 14.0)
            c.add(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{2.2*sc:.2f}" fill="{pal["secondary"]}" opacity="0.72"/>')

    # Ścieżki 45 stopni wychodzące z układu
    for t_i in range(64):
        side = t_i % 4
        off = ((t_i // 4) - 7.5) * (14.0 * sc)
        l1 = rng.uniform(70, 180) * sc
        l2 = rng.uniform(60, 160) * sc
        if side == 0:
            pts = [(W*0.5 + off, by), (W*0.5 + off, by - l1), (W*0.5 + off + l2*0.6, by - l1 - l2*0.6)]
        elif side == 1:
            pts = [(bx + bsz, H*0.5 + off), (bx + bsz + l1, H*0.5 + off), (bx + bsz + l1 + l2*0.6, H*0.5 + off + l2*0.6)]
        elif side == 2:
            pts = [(W*0.5 + off, by + bsz), (W*0.5 + off, by + bsz + l1), (W*0.5 + off - l2*0.6, by + bsz + l1 + l2*0.6)]
        else:
            pts = [(bx, H*0.5 + off), (bx - l1, H*0.5 + off), (bx - l1 - l2*0.6, H*0.5 + off - l2*0.6)]
        col = pal["accent"] if t_i % 5 == 0 else pal["water"]
        c.add(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in pts)}" fill="none" stroke="{col}" stroke-width="{1.25*sc:.2f}" opacity="0.76"/>')
        c.add(f'<circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="{3.2*sc:.2f}" fill="{pal["bg_center"]}" stroke="{col}" stroke-width="{1.2*sc:.2f}"/>')
    c.render(out_svg)


def gen_smith_chart(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "lab", "SMITH CHART // RF IMPEDANCE &amp; VSWR", "COMPLEX REFLECTION COEFFICIENT Γ")
    sc = c.sc
    cx, cy = W * 0.50, H * 0.50
    R = min(c.cw, c.ch) * 0.44

    c.add(f'<line x1="{cx - R:.1f}" y1="{cy:.1f}" x2="{cx + R:.1f}" y2="{cy:.1f}" stroke="{pal["ink"]}" stroke-width="{1.2*sc:.2f}"/>')
    # Okręgi stałej rezystancji r / (r + 1)
    for r_val in (0.0, 0.2, 0.5, 1.0, 2.0, 5.0):
        rad = R / (1.0 + r_val)
        ox = cx + R - rad
        c.add(f'<circle cx="{ox:.1f}" cy="{cy:.1f}" r="{rad:.1f}" fill="none" stroke="{pal["secondary"]}" stroke-width="{(1.6 if r_val==0 else 0.9)*sc:.2f}" opacity="0.65"/>')

    # Łuki stałej reaktancji x
    for x_val in (0.2, 0.5, 1.0, 2.0, 4.0):
        rad = R / x_val
        for sign in (-1.0, 1.0):
            oy = cy + sign * rad
            c.add(f'<circle cx="{cx + R:.1f}" cy="{oy:.1f}" r="{rad:.1f}" fill="none" stroke="{pal["muted"]}" stroke-width="{0.75*sc:.2f}" stroke-dasharray="3,3" opacity="0.45"/>')

    # Spirala dopasowania impedancji (S11 trace)
    s_pts = []
    phase0 = rng.uniform(0, math.pi * 2)
    for k in range(90):
        t = k / 89.0
        rr = R * (0.82 * (1.0 - t * 0.78))
        ang = phase0 + t * math.pi * 3.4
        s_pts.append(f"{cx + math.cos(ang)*rr:.1f},{cy + math.sin(ang)*rr:.1f}")
    c.add(f'<polyline points="{" ".join(s_pts)}" fill="none" stroke="{pal["accent"]}" stroke-width="{2.2*sc:.2f}"/>')
    c.render(out_svg)
