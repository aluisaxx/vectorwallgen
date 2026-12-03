import heapq
import math
import random
from .geometry import (
    HAS_NUMPY, load_gpx_points, marching_squares, chain_segments, catmull_rom_svg,
    generate_name, build_hud_bars, build_hud_curve, build_hud_scatter,
    build_hud_radar, solve_kepler
)
from .composer import svg_header_and_frame, svg_footer_hud, build_involute_gear_svg

if HAS_NUMPY:
    import numpy as np

def render_mode_map(W, H, seed, palette, out_svg, gpx_path: str = ""):
    rng = random.Random(seed)
    sc = min(W / 2560.0, H / 1440.0)
    margin = int(64 * sc)
    nx = max(260, min(500, W // 8))
    ny = max(170, min(340, H // 8))
    gpx_pts = load_gpx_points(gpx_path)

    peaks = []
    for idx in range(22):
        is_major = idx < 10
        peaks.append((
            rng.uniform(0.09, 0.91), rng.uniform(0.11, 0.89),
            rng.uniform(0.92, 1.54) if is_major else rng.uniform(0.42, 0.84),
            rng.uniform(0.10, 0.19) if is_major else rng.uniform(0.05, 0.10),
            rng.uniform(0.10, 0.18) if is_major else rng.uniform(0.05, 0.10),
            rng.uniform(-1.2, 1.2),
        ))
    basins = [(rng.uniform(0.14, 0.86), rng.uniform(0.14, 0.86), rng.uniform(-0.70, -0.35),
               rng.uniform(0.09, 0.17), rng.uniform(0.09, 0.16), rng.uniform(-1.2, 1.2)) for _ in range(8)]
    features = peaks + basins
    p1, p2, p3 = rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)

    if HAS_NUMPY:
        xs = np.linspace(0.0, 1.0, nx + 1)[None, :]
        ys = np.linspace(0.0, 1.0, ny + 1)[:, None]
        z_arr = np.zeros((ny + 1, nx + 1), dtype=np.float64)
        for cx, cy, amp, sx, sy, rot in features:
            dx = xs - cx
            dy = ys - cy
            cr, sr = math.cos(rot), math.sin(rot)
            rx = dx * cr - dy * sr
            ry = dx * sr + dy * cr
            z_arr += amp * np.exp(-0.5 * ((rx / sx) ** 2 + (ry / sy) ** 2))
        z_arr += 0.068 * np.sin(xs * 14.0 + np.cos(ys * 9.2 + p1) * 1.5)
        z_arr += 0.048 * np.cos(ys * 12.0 - np.sin(xs * 10.4 + p2) * 1.3)
        z_arr += 0.025 * np.sin((xs * 1.35 - ys) * 26.0 + p3)
        z_arr += 0.013 * np.cos((xs + ys * 1.45) * 44.0 + p1)
        grid = z_arr.tolist()
    else:
        def base_elev(x, y):
            z = 0.0
            for cx, cy, amp, sx, sy, rot in features:
                dx, dy = x - cx, y - cy
                cr, sr = math.cos(rot), math.sin(rot)
                rx, ry = dx * cr - dy * sr, dx * sr + dy * cr
                z += amp * math.exp(-0.5 * ((rx / sx) ** 2 + (ry / sy) ** 2))
            z += 0.068 * math.sin(x * 14.0 + math.cos(y * 9.2 + p1) * 1.5)
            z += 0.048 * math.cos(y * 12.0 - math.sin(x * 10.4 + p2) * 1.3)
            z += 0.025 * math.sin((x * 1.35 - y) * 26.0 + p3)
            z += 0.013 * math.cos((x + y * 1.45) * 44.0 + p1)
            return z

        grid = [[base_elev(i / nx, j / ny) for i in range(nx + 1)] for j in range(ny + 1)]

    flow_acc = [[0.0] * (nx + 1) for _ in range(ny + 1)]
    eroded_streams = []
    for d_idx in range(850):
        px = rng.uniform(0.05, 0.95) * nx
        py = rng.uniform(0.05, 0.95) * ny
        vx, vy = 0.0, 0.0
        water = 1.0
        sediment = 0.0
        trail = [(px * (W / nx), py * (H / ny))]
        for step in range(95):
            ix, iy = int(px), int(py)
            if not (1 <= ix < nx - 1 and 1 <= iy < ny - 1):
                break
            fx, fy = px - ix, py - iy
            h00, h10 = grid[iy][ix], grid[iy][ix + 1]
            h01, h11 = grid[iy + 1][ix], grid[iy + 1][ix + 1]
            gx = (h10 - h00) * (1.0 - fy) + (h11 - h01) * fy
            gy = (h01 - h00) * (1.0 - fx) + (h11 - h10) * fx
            vx = vx * 0.65 - gx * 0.35
            vy = vy * 0.65 - gy * 0.35
            vlen = math.hypot(vx, vy)
            if vlen < 1e-5:
                break
            vx /= vlen
            vy /= vlen
            npx, npy = px + vx, py + vy
            nix, niy = int(npx), int(npy)
            if not (1 <= nix < nx - 1 and 1 <= niy < ny - 1):
                break
            nh, oh = grid[niy][nix], grid[iy][ix]
            dh = nh - oh
            capacity = max(0.002, -dh * water * 2.2)
            if sediment > capacity or dh > 0:
                dep = (sediment - capacity) * 0.25 if dh <= 0 else min(sediment, dh * 0.5)
                sediment -= dep
                grid[iy][ix] += dep * 0.35
            else:
                ero = min((capacity - sediment) * 0.18, -dh * 0.45)
                sediment += ero
                grid[iy][ix] -= ero * 0.45
            flow_acc[niy][nix] += water
            water *= 0.985
            px, py = npx, npy
            if step % 2 == 0:
                trail.append((px * (W / nx), py * (H / ny)))
        if len(trail) >= 12 and d_idx % 8 == 0:
            eroded_streams.append(trail)

    all_h = [grid[j][i] for j in range(ny + 1) for i in range(nx + 1)]
    h_min, h_max = min(all_h), max(all_h)
    h_span = max(1e-6, h_max - h_min)
    hypso_bins = [0] * 16
    for h_val in all_h:
        b_i = min(15, int(((h_val - h_min) / h_span) * 16))
        hypso_bins[b_i] += 1
    hypso_integral = sum((h_val - h_min) / h_span for h_val in all_h) / len(all_h)

    lat_d, lat_m, lat_s = rng.randint(45, 55), rng.randint(10, 59), rng.randint(10, 59)
    lon_d, lon_m, lon_s = rng.randint(14, 24), rng.randint(10, 59), rng.randint(10, 59)
    mag_decl = round(rng.uniform(3.1, 6.9), 2)

    parts = svg_header_and_frame(W, H, sc, margin, palette)
    parts.append('<g id="sim-stage" clip-path="url(#mapBounds)">')

    sun_x, sun_y, sun_z = -0.5, -0.5, 0.7071
    dx_w, dy_w = W / nx, H / ny
    dark_rects, light_rects = [], []
    step_sh = max(1, nx // 190)
    for j in range(1, ny - 1, step_sh):
        for i in range(1, nx - 1, step_sh):
            dzdx = (grid[j][i + 1] - grid[j][i - 1]) * 18.0
            dzdy = (grid[j + 1][i] - grid[j - 1][i]) * 18.0
            inv_n = 1.0 / math.sqrt(dzdx * dzdx + dzdy * dzdy + 1.0)
            illum = (-dzdx * sun_x - dzdy * sun_y + sun_z) * inv_n
            rx, ry = i * dx_w, j * dy_w
            rw, rh = dx_w * step_sh + 0.6, dy_w * step_sh + 0.6
            if illum < 0.56:
                dark_rects.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{rw:.1f}" height="{rh:.1f}"/>')
            elif illum > 0.77:
                light_rects.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{rw:.1f}" height="{rh:.1f}"/>')
    parts.append('<g id="layer-relief">')
    if dark_rects:
        parts.append(f'  <g fill="{palette["contour_major"]}" opacity="0.14">{"".join(dark_rects)}</g>')
    if light_rects:
        parts.append(f'  <g fill="{palette["bg_center"]}" opacity="0.14">{"".join(light_rects)}</g>')

    hatch_segs = []
    step_hc = max(2, nx // 110)
    for j in range(2, ny - 2, step_hc):
        for i in range(2, nx - 2, step_hc):
            if grid[j][i] > 0.46:
                gx = grid[j][i + 1] - grid[j][i - 1]
                gy = grid[j + 1][i] - grid[j - 1][i]
                mag = math.hypot(gx, gy)
                if mag > 0.022:
                    hlen = min(14.0 * sc, mag * 105.0 * sc)
                    px, py = i * dx_w, j * dy_w
                    hatch_segs.append(f"M {px:.1f},{py:.1f} L {px + (gx/mag)*hlen:.1f},{py + (gy/mag)*hlen:.1f}")
    if hatch_segs:
        parts.append(f'  <path d="{" ".join(hatch_segs)}" fill="none" stroke="{palette["contour_minor"]}" stroke-width="{0.72*sc:.2f}" opacity="0.36"/>')
    parts.append('</g>')

    glacier_chains = chain_segments(marching_squares(grid, W, H, 1.15))
    if glacier_chains:
        parts.append('<g id="layer-glaciers">')
        for gch in glacier_chains:
            if len(gch) >= 5:
                pts_s = " ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in gch)
                parts.append(f'  <polygon points="{pts_s}" fill="{palette["bg_center"]}" fill-opacity="0.45" stroke="{palette["water"]}" stroke-width="{0.9*sc:.2f}" stroke-dasharray="3,2"/>')
        parts.append('</g>')

    parts.append('<g id="layer-water">')
    lake_chains = chain_segments(marching_squares(grid, W, H, -0.22))
    for lch in lake_chains:
        if len(lch) >= 5:
            pts_s = " ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in lch)
            parts.append(f'  <polygon points="{pts_s}" fill="{palette["water"]}" fill-opacity="0.24" stroke="{palette["water"]}" stroke-width="{1.25*sc:.2f}"/>')

    for st_pts in eroded_streams:
        mid_pt = st_pts[len(st_pts) // 2]
        gi = max(0, min(nx, int(mid_pt[0] / dx_w)))
        gj = max(0, min(ny, int(mid_pt[1] / dy_w)))
        acc = flow_acc[gj][gi]
        sw_r = (0.85 + min(2.6, acc * 0.24)) * sc
        parts.append(f'  <path d="{catmull_rom_svg(st_pts)}" fill="none" stroke="{palette["water"]}" stroke-width="{sw_r:.2f}" stroke-linecap="round" opacity="0.76"/>')
    parts.append('</g>')

    parts.append('<g id="layer-contours">')
    levels = [-0.40 + 0.026 * k for k in range(74)]
    font_c = max(7, int(8.2 * sc))
    for li, level in enumerate(levels):
        segs = marching_squares(grid, W, H, level)
        if not segs:
            continue
        chains = chain_segments(segs)
        is_water = li in (4, 6)
        is_accent = li in (22, 36, 50, 64)
        is_major = li % 5 == 0
        if is_water:
            stroke, sw, op, dash = palette["water"], 1.15 * sc, "0.60", f'stroke-dasharray="{5*sc:.1f},{3*sc:.1f}"'
        elif is_accent:
            stroke, sw, op, dash = palette["accent"], 1.55 * sc, "0.66", ""
        elif is_major:
            stroke, sw, op, dash = palette["contour_major"], 1.25 * sc, "0.58", ""
        else:
            stroke, sw, op, dash = palette["contour_minor"], 0.72 * sc, "0.30", ""

        d_chunks = [f"M {' L '.join(f'{p[0]:.1f},{p[1]:.1f}' for p in c)}" for c in chains]
        if d_chunks:
            parts.append(f'  <path d="{" ".join(d_chunks)}" fill="none" stroke="{stroke}" stroke-width="{sw:.2f}" {dash} stroke-linecap="round" opacity="{op}"/>')

        if li in (10, 20, 30, 40, 50, 60) and chains:
            for ch in sorted(chains, key=len, reverse=True)[:2]:
                if len(ch) > 28:
                    mp = ch[len(ch) // 2]
                    if margin + 90 < mp[0] < W - margin - 90 and margin + 90 < mp[1] < H - margin - 90:
                        parts.append(f'  <text x="{mp[0]:.1f}" y="{mp[1]:.1f}" font-family="JetBrains Mono, monospace" font-size="{font_c}" fill="{palette["contour_major"]}" opacity="0.78">{int(580 + level*660)}m</text>')
    parts.append('</g>')

    if len(gpx_pts) >= 2:
        scaled_gpx = [(p[0] * W, p[1] * H) for p in gpx_pts]
        d_gpx = catmull_rom_svg(scaled_gpx[::max(1, len(scaled_gpx) // 180)])
        parts.append(f'  <path d="{d_gpx}" fill="none" stroke="{palette["accent"]}" stroke-width="{3.2*sc:.2f}" stroke-linecap="round" opacity="0.92"/>')
        parts.append(f'  <path class="traffic-flow" d="{d_gpx}" fill="none" stroke="{palette["bg_center"]}" stroke-width="{2.0*sc:.2f}" stroke-dasharray="6,24" opacity="0.95"/>')
        parts.append(f'  <circle cx="{scaled_gpx[0][0]:.1f}" cy="{scaled_gpx[0][1]:.1f}" r="{6*sc:.1f}" fill="{palette["water"]}"/>')
        parts.append(f'  <circle cx="{scaled_gpx[-1][0]:.1f}" cy="{scaled_gpx[-1][1]:.1f}" r="{6*sc:.1f}" fill="{palette["accent"]}"/>')

    sorted_peaks = sorted(peaks[:14], key=lambda p: p[2], reverse=True)
    ridge = sorted([(cx * W, cy * H) for cx, cy, *_ in sorted_peaks[:8] if margin + 40 < cx * W < W - margin - 40], key=lambda pt: pt[0])
    if len(ridge) >= 2:
        parts.append(f'  <path d="M {" L ".join(f"{x:.1f},{y:.1f}" for x,y in ridge)}" fill="none" stroke="{palette["accent"]}" stroke-width="{1.05*sc:.2f}" stroke-dasharray="{3*sc:.1f},{4*sc:.1f}" opacity="0.54"/>')
        for c_idx in range(min(6, len(ridge) - 1)):
            sx_c = (ridge[c_idx][0] + ridge[c_idx + 1][0]) * 0.5
            sy_c = (ridge[c_idx][1] + ridge[c_idx + 1][1]) * 0.5
            if margin + 80 * sc < sx_c < W - margin - 180 * sc and margin + 130 * sc < sy_c < H - margin - 110 * sc:
                arm = 5.0 * sc
                parts.append(f'  <line x1="{sx_c-arm:.1f}" y1="{sy_c-arm:.1f}" x2="{sx_c+arm:.1f}" y2="{sy_c+arm:.1f}" stroke="{palette["water"]}" stroke-width="{1.3*sc:.2f}"/>')
                parts.append(f'  <line x1="{sx_c-arm:.1f}" y1="{sy_c+arm:.1f}" x2="{sx_c+arm:.1f}" y2="{sy_c-arm:.1f}" stroke="{palette["water"]}" stroke-width="{1.3*sc:.2f}"/>')
                parts.append(f'  <text x="{sx_c+9*sc:.1f}" y="{sy_c+3*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.2*sc))}" fill="{palette["water"]}" opacity="0.88">COL-0{c_idx+1}</text>')

    for bm_idx in range(1, 9):
        bx_m = rng.uniform(margin + 120 * sc, W - margin - 220 * sc)
        by_m = rng.uniform(margin + 140 * sc, H - margin - 130 * sc)
        gi, gj = min(nx, int((bx_m / W) * nx)), min(ny, int((by_m / H) * ny))
        bm_elev = int(680 + grid[gj][gi] * 660)
        rs_b = 4.2 * sc
        parts.append(f'  <rect x="{bx_m-rs_b:.1f}" y="{by_m-rs_b:.1f}" width="{rs_b*2:.1f}" height="{rs_b*2:.1f}" fill="{palette["bg_center"]}" stroke="{palette["secondary"]}" stroke-width="{1.2*sc:.2f}"/>')
        parts.append(f'  <text x="{bx_m+8*sc:.1f}" y="{by_m+3*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.0*sc))}" fill="{palette["secondary"]}" opacity="0.85">BM-0{bm_idx} [{bm_elev}m]</text>')

    parts.append("</g>")

    font_pk = max(9, int(10.5 * sc))
    font_sub = max(7, int(8.5 * sc))
    for idx_p, (cx, cy, amp, *_) in enumerate(sorted_peaks[:10], start=1):
        mx, my = int(cx * W), int(cy * H)
        if not (margin + int(60 * sc) < mx < W - margin - int(220 * sc) and margin + int(130 * sc) < my < H - margin - int(110 * sc)):
            continue
        tri_r = 6.2 * sc
        gi, gj = min(nx, int(cx * nx)), min(ny, int(cy * ny))
        elev_m = int(720 + grid[gj][gi] * 660)
        parts.append(f'<polygon points="{mx},{my-tri_r:.1f} {mx-tri_r*0.86:.1f},{my+tri_r*0.6:.1f} {mx+tri_r*0.86:.1f},{my+tri_r*0.6:.1f}" fill="none" stroke="{palette["accent"]}" stroke-width="{1.4*sc:.2f}"/>')
        parts.append(f'<text x="{mx+int(11*sc)}" y="{my-int(2*sc)}" font-family="JetBrains Mono, monospace" font-size="{font_pk}" font-weight="700" fill="{palette["text"]}" opacity="0.86">▲ PK-{idx_p:02d} // {elev_m}m</text>')
        parts.append(f'<text x="{mx+int(11*sc)}" y="{my+int(10*sc)}" font-family="JetBrains Mono, monospace" font-size="{font_sub}" fill="{palette["secondary"]}" opacity="0.76">PROM +{int(amp*340)}m // ERODED</text>')

    pw, ph = int(345 * sc), int(106 * sc)
    px0, py0 = margin + int(22 * sc), margin + int(22 * sc)
    sub_hud = f"GPX TRACK ({len(gpx_pts)} PTS)" if gpx_pts else f"850 EROSION DROPLETS // {len(eroded_streams)} STREAMS"
    widget = build_hud_bars(
        px0, py0, pw, ph, sc, palette, hypso_bins,
        f"HYPSOMETRIC HISTOGRAM // HI = {hypso_integral:.3f}", sub_hud
    )

    parts.extend(svg_footer_hud(
        W, H, sc, margin, palette, seed, "HYDRO-TOPO",
        f"N {lat_d}°{lat_m}′{lat_s}″  //  E {lon_d}°{lon_m}′{lon_s}″",
        f"MAG DECL +{mag_decl}°E  //  74 ISOHYPSES",
        "SCALE 1:25,000", widget
    ))
    with open(out_svg, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))


def render_mode_city(W, H, seed, palette, out_svg):
    rng = random.Random(seed)
    sc = min(W / 2560.0, H / 1440.0)
    margin = int(64 * sc)
    city_name = generate_name(rng, 2) + "-METRO"
    river_amp = rng.uniform(0.08, 0.15) * H
    river_freq = rng.uniform(0.0014, 0.0023)
    river_phase = rng.uniform(0, 6.28)
    river_base_y = rng.uniform(0.46, 0.60) * H
    river_half_w = int(rng.uniform(48, 72) * sc)

    def river_center_y(x):
        return river_base_y + math.sin(x * river_freq + river_phase) * river_amp + math.cos(x * river_freq * 2.3) * (river_amp * 0.25)

    parts = svg_header_and_frame(W, H, sc, margin, palette)
    parts.append('<g id="sim-stage" clip-path="url(#mapBounds)">')

    top_bank, bot_bank = [], []
    for x in range(margin, W - margin + 20, 20):
        ry = river_center_y(x)
        top_bank.append((x, ry - river_half_w))
        bot_bank.append((x, ry + river_half_w))

    water_poly = [f"{x},{y:.1f}" for x, y in top_bank] + [f"{x},{y:.1f}" for x, y in reversed(bot_bank)]
    parts.append(f'  <polygon points="{" ".join(water_poly)}" fill="{palette["water"]}" opacity="0.22"/>')
    parts.append(f'  <polyline points="{" ".join(f"{x},{y:.1f}" for x,y in top_bank)}" fill="none" stroke="{palette["water"]}" stroke-width="{2.2*sc:.2f}" opacity="0.78"/>')
    parts.append(f'  <polyline points="{" ".join(f"{x},{y:.1f}" for x,y in bot_bank)}" fill="none" stroke="{palette["water"]}" stroke-width="{2.2*sc:.2f}" opacity="0.78"/>')
    for off_r in (-0.38, 0.0, 0.38):
        stream_pts = [f"{x},{river_center_y(x) + off_r * river_half_w:.1f}" for x in range(margin, W - margin + 20, 20)]
        parts.append(f'  <polyline class="flow-stream" points="{" ".join(stream_pts)}" fill="none" stroke="{palette["water"]}" stroke-width="{0.75*sc:.2f}" stroke-dasharray="10,8" opacity="0.50"/>')

    pier_count = 0
    for px_p in range(margin + int(160 * sc), W - margin - int(180 * sc), int(210 * sc)):
        ry_p = river_center_y(px_p)
        side_s = 1 if (pier_count % 2 == 0) else -1
        pier_count += 1
        bank_y = ry_p + side_s * river_half_w
        pier_len = 24 * sc * (-side_s)
        pw_p = 7 * sc
        parts.append(f'  <rect x="{px_p - pw_p*0.5:.1f}" y="{min(bank_y, bank_y+pier_len):.1f}" width="{pw_p:.1f}" height="{abs(pier_len):.1f}" fill="{palette["contour_major"]}" opacity="0.75"/>')
        crane_y = bank_y + side_s * (10 * sc)
        parts.append(f'  <line x1="{px_p - 8*sc:.1f}" y1="{crane_y:.1f}" x2="{px_p + 12*sc:.1f}" y2="{crane_y + pier_len*0.85:.1f}" stroke="{palette["accent"]}" stroke-width="{1.2*sc:.2f}"/>')

    old_town = (W * rng.uniform(0.32, 0.44), H * rng.uniform(0.30, 0.40))
    cbd_core = (W * rng.uniform(0.58, 0.72), H * rng.uniform(0.56, 0.68))

    parks = []
    for _ in range(9):
        px = rng.uniform(margin + 120 * sc, W - margin - 260 * sc)
        py = rng.uniform(margin + 120 * sc, H - margin - 220 * sc)
        if abs(py - river_center_y(px)) > river_half_w + 65 * sc and math.hypot(px - old_town[0], py - old_town[1]) > 150 * sc:
            pw, ph = rng.uniform(90, 180) * sc, rng.uniform(70, 140) * sc
            parks.append((px, py, pw, ph))
            parts.append(f'  <rect x="{px:.1f}" y="{py:.1f}" width="{pw:.1f}" height="{ph:.1f}" fill="url(#diagHatch)" stroke="{palette["secondary"]}" stroke-width="{1.0*sc:.2f}"/>')

    block_w = int(104 * sc)
    block_h = int(84 * sc)
    bldg_count = 0
    radial_bins = [0] * 8
    max_rad = math.hypot(W * 0.5, H * 0.5)

    for bx in range(margin + int(25 * sc), W - margin - block_w, block_w):
        for by in range(margin + int(25 * sc), H - margin - block_h, block_h):
            cx_b = bx + block_w * 0.5
            cy_b = by + block_h * 0.5
            if abs(cy_b - river_center_y(cx_b)) < river_half_w + 28 * sc:
                continue
            if any(px - 10 < cx_b < px + pw + 10 and py - 10 < cy_b < py + ph + 10 for px, py, pw, ph in parks):
                continue
            dist_old = math.hypot(cx_b - old_town[0], cy_b - old_town[1])
            dist_cbd = math.hypot(cx_b - cbd_core[0], cy_b - cbd_core[1])
            min_nuc_dist = min(dist_old, dist_cbd)
            density_prob = max(0.28, 1.0 - (min_nuc_dist / (max_rad * 0.95)))
            rad_bin = min(7, int((min_nuc_dist / max_rad) * 8))

            if dist_old < 145 * sc:
                ang_old = math.atan2(cy_b - old_town[1], cx_b - old_town[0])
                deg_old = math.degrees(ang_old)
                parts.append(
                    f'  <rect x="{bx+8*sc:.1f}" y="{by+8*sc:.1f}" width="{block_w-16*sc:.1f}" height="{block_h-16*sc:.1f}" '
                    f'transform="rotate({deg_old*0.35:.1f} {cx_b:.1f} {cy_b:.1f})" '
                    f'fill="{palette["secondary"]}" fill-opacity="0.20" stroke="{palette["secondary"]}" stroke-width="{0.9*sc:.2f}"/>'
                )
                bldg_count += 4
                radial_bins[rad_bin] += 4
                continue

            pad = int(8 * sc)
            ix, iy = bx + pad, by + pad
            iw, ih = block_w - pad * 2, block_h - pad * 2
            sub_cols = rng.randint(2, 3)
            sub_rows = rng.randint(2, 3)
            cw, ch = iw / sub_cols, ih / sub_rows
            for sr in range(sub_rows):
                for sc_i in range(sub_cols):
                    if rng.random() > density_prob + 0.18:
                        continue
                    b_pad = 2.8 * sc
                    rx = ix + sc_i * cw + b_pad
                    ry = iy + sr * ch + b_pad
                    rw = cw - b_pad * 2
                    rh = ch - b_pad * 2
                    is_tower = (dist_cbd < 270 * sc and rng.random() < 0.28) or rng.random() < 0.05
                    if is_tower:
                        sh_off = rng.uniform(6.0, 14.0) * sc
                        parts.append(f'  <polygon points="{rx+rw:.1f},{ry:.1f} {rx+rw+sh_off:.1f},{ry+sh_off:.1f} {rx+rw+sh_off:.1f},{ry+rh+sh_off:.1f} {rx+sh_off:.1f},{ry+rh+sh_off:.1f} {rx:.1f},{ry+rh:.1f} {rx+rw:.1f},{ry+rh:.1f}" fill="{palette["text"]}" opacity="0.20"/>')
                    fill_col = palette["accent"] if is_tower else palette["contour_major"]
                    fill_op = "0.48" if is_tower else f"{rng.uniform(0.12, 0.28):.2f}"
                    stroke_col = palette["accent"] if is_tower else palette["contour_minor"]
                    parts.append(
                        f'  <rect x="{rx:.1f}" y="{ry:.1f}" width="{rw:.1f}" height="{rh:.1f}" '
                        f'fill="{fill_col}" fill-opacity="{fill_op}" stroke="{stroke_col}" stroke-width="{0.75*sc:.2f}"/>'
                    )
                    if is_tower and rw > 12 * sc and rh > 12 * sc:
                        parts.append(f'  <rect x="{rx+3*sc:.1f}" y="{ry+3*sc:.1f}" width="{rw-6*sc:.1f}" height="{rh-6*sc:.1f}" fill="none" stroke="{palette["bg_center"]}" stroke-width="{0.6*sc:.2f}"/>')
                    bldg_count += 1
                    radial_bins[rad_bin] += 1

    ring_rx, ring_ry = 220 * sc, 165 * sc
    parts.append(f'  <ellipse cx="{old_town[0]:.1f}" cy="{old_town[1]:.1f}" rx="{ring_rx:.1f}" ry="{ring_ry:.1f}" fill="none" stroke="{palette["accent"]}" stroke-width="{2.2*sc:.2f}" opacity="0.65"/>')

    rail_y = H - margin - int(115 * sc)
    for track_i in range(4):
        ty_r = rail_y + track_i * (6 * sc)
        parts.append(f'  <line class="traffic-flow" x1="{margin + 180*sc:.1f}" y1="{ty_r:.1f}" x2="{W - margin - 260*sc:.1f}" y2="{ty_r:.1f}" stroke="{palette["contour_major"]}" stroke-width="{0.9*sc:.2f}" stroke-dasharray="6,3" opacity="0.62"/>')

    artery_xs = list(range(margin + int(25 * sc) + block_w * 2, W - margin - block_w, block_w * 3))
    artery_ys = list(range(margin + int(25 * sc) + block_h * 2, H - margin - block_h, block_h * 3))

    for ax in artery_xs:
        parts.append(f'  <line x1="{ax}" y1="{margin}" x2="{ax}" y2="{H - margin}" stroke="{palette["contour_major"]}" stroke-width="{2.5*sc:.2f}" opacity="0.66"/>')
        parts.append(f'  <line class="traffic-flow" x1="{ax}" y1="{margin}" x2="{ax}" y2="{H - margin}" stroke="{palette["accent"]}" stroke-width="{1.0*sc:.2f}" stroke-dasharray="4,28" opacity="0.72"/>')
        ry = river_center_y(ax)
        bw_br = 15 * sc
        bh_br = (river_half_w + 8 * sc) * 2
        parts.append(f'  <rect x="{ax - bw_br*0.5:.1f}" y="{ry - bh_br*0.5:.1f}" width="{bw_br:.1f}" height="{bh_br:.1f}" fill="{palette["bg_center"]}" stroke="{palette["accent"]}" stroke-width="{1.6*sc:.2f}"/>')
        parts.append(f'  <line x1="{ax - bw_br*0.5:.1f}" y1="{ry - bh_br*0.5:.1f}" x2="{ax + bw_br*0.5:.1f}" y2="{ry + bh_br*0.5:.1f}" stroke="{palette["accent"]}" stroke-width="{0.8*sc:.2f}"/>')
        parts.append(f'  <line x1="{ax + bw_br*0.5:.1f}" y1="{ry - bh_br*0.5:.1f}" x2="{ax - bw_br*0.5:.1f}" y2="{ry + bh_br*0.5:.1f}" stroke="{palette["accent"]}" stroke-width="{0.8*sc:.2f}"/>')

    for ay in artery_ys:
        parts.append(f'  <line x1="{margin}" y1="{ay}" x2="{W - margin}" y2="{ay}" stroke="{palette["contour_major"]}" stroke-width="{2.3*sc:.2f}" opacity="0.58"/>')
        parts.append(f'  <line class="traffic-flow-rev" x1="{margin}" y1="{ay}" x2="{W - margin}" y2="{ay}" stroke="{palette["water"]}" stroke-width="{1.0*sc:.2f}" stroke-dasharray="4,32" opacity="0.68"/>')

    clover_count = 0
    for ax in artery_xs[::2]:
        for ay in artery_ys[::2]:
            if abs(ay - river_center_y(ax)) > river_half_w + 48 * sc:
                clover_count += 1
                lr = 15 * sc
                for dx_l, dy_l in [(-lr, -lr), (lr, -lr), (-lr, lr), (lr, lr)]:
                    parts.append(f'  <circle cx="{ax + dx_l:.1f}" cy="{ay + dy_l:.1f}" r="{lr*0.86:.1f}" fill="none" stroke="{palette["accent"]}" stroke-width="{1.05*sc:.2f}" opacity="0.74"/>')
                parts.append(f'  <circle cx="{ax:.1f}" cy="{ay:.1f}" r="{lr*1.75:.1f}" fill="none" stroke="{palette["secondary"]}" stroke-width="{0.75*sc:.2f}" stroke-dasharray="3,2" opacity="0.65"/>')

    g_cols, g_rows = 48, 28
    cell_w = (W - 2 * margin) / g_cols
    cell_h = (H - 2 * margin) / g_rows

    def astar_metro(start_rc, goal_rc):
        pq = [(0.0, start_rc)]
        came = {start_rc: None}
        cost_so_far = {start_rc: 0.0}
        while pq:
            _, curr = heapq.heappop(pq)
            if curr == goal_rc:
                break
            cr, cc = curr
            for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]:
                nr, nc = cr + dr, cc + dc
                if not (1 <= nr < g_rows - 1 and 1 <= nc < g_cols - 1):
                    continue
                wx = margin + (nc + 0.5) * cell_w
                wy = margin + (nr + 0.5) * cell_h
                in_water = abs(wy - river_center_y(wx)) < river_half_w
                step_cost = math.hypot(dr, dc) * (4.2 if in_water else 1.0)
                new_cost = cost_so_far[curr] + step_cost
                nxt = (nr, nc)
                if nxt not in cost_so_far or new_cost < cost_so_far[nxt]:
                    cost_so_far[nxt] = new_cost
                    came[nxt] = curr
                    prio = new_cost + math.hypot(goal_rc[0] - nr, goal_rc[1] - nc)
                    heapq.heappush(pq, (prio, nxt))
        path = []
        curr = goal_rc if goal_rc in came else start_rc
        while curr is not None:
            path.append((margin + (curr[1] + 0.5) * cell_w, margin + (curr[0] + 0.5) * cell_h))
            curr = came.get(curr)
        path.reverse()
        return path

    corridors = [
        ((5, 3), (g_rows - 6, g_cols - 4)),
        ((g_rows - 6, 4), (5, g_cols - 5)),
        ((g_rows // 2, 2), (g_rows // 2, g_cols - 3)),
    ]
    stations = []
    for m_idx, (st_rc, gl_rc) in enumerate(corridors):
        m_pts = astar_metro(st_rc, gl_rc)
        if len(m_pts) >= 4:
            parts.append(f'  <path class="metro-pulse" d="{catmull_rom_svg(m_pts[::2])}" fill="none" stroke="{palette["accent"]}" stroke-width="{2.0*sc:.2f}" stroke-dasharray="{8*sc:.1f},{4*sc:.1f}" opacity="0.86"/>')
            for idx_st in range(3, len(m_pts) - 3, max(4, len(m_pts) // 4)):
                stations.append((m_pts[idx_st][0], m_pts[idx_st][1], f"M{m_idx+1}-{len(stations)+1:02d}"))

    for sx, sy, scode in stations[:12]:
        if margin + 120 * sc < sx < W - margin - 240 * sc and margin + 130 * sc < sy < H - margin - 110 * sc:
            parts.append(f'  <circle class="pulse-node" cx="{sx:.1f}" cy="{sy:.1f}" r="{5.8*sc:.1f}" fill="{palette["bg_center"]}" stroke="{palette["accent"]}" stroke-width="{1.8*sc:.2f}"/>')
            parts.append(f'  <text x="{sx + 9*sc:.1f}" y="{sy + 4*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(8,int(9.5*sc))}" font-weight="700" fill="{palette["text"]}" opacity="0.88">◈ {scode}</text>')

    parts.append("</g>")

    pw, ph = int(345 * sc), int(106 * sc)
    px0, py0 = margin + int(22 * sc), margin + int(22 * sc)
    pop_k = int(bldg_count * 1.62)
    widget = build_hud_radar(
        px0, py0, pw, ph, sc, palette, radial_bins,
        f"TRANSIT &amp; DENSITY RADAR // {city_name}",
        f"BLDGS: {bldg_count} ({pop_k}K POP) // PIERS: {pier_count} // INTERCHANGES: {clover_count}"
    )

    parts.extend(svg_footer_hud(
        W, H, sc, margin, palette, seed, "URBAN-MASTERPLAN",
        f"MUNICIPALITY // {city_name}",
        f"BRIDGES: {len(artery_xs)}  //  TRANSFER HUBS: {len(stations)}",
        "SCALE 1:10,000", widget
    ))
    with open(out_svg, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))


def render_mode_world(W, H, seed, palette, out_svg):
    rng = random.Random(seed)
    sc = min(W / 2560.0, H / 1440.0)
    margin = int(64 * sc)
    nx = max(220, min(420, W // 9))
    ny = max(140, min(280, H // 9))

    continents = []
    for _ in range(11):
        continents.append((
            rng.uniform(0.14, 0.86), rng.uniform(0.16, 0.84),
            rng.uniform(0.55, 1.22),
            rng.uniform(0.11, 0.22), rng.uniform(0.11, 0.21),
            rng.uniform(-1.0, 1.0)
        ))
    p1, p2 = rng.uniform(0, 6.28), rng.uniform(0, 6.28)

    def world_height(x, y):
        edge_x = math.sin(x * math.pi) ** 0.42
        edge_y = math.sin(y * math.pi) ** 0.42
        z = -0.35
        for cx, cy, amp, sx, sy, rot in continents:
            dx, dy = x - cx, y - cy
            cr, sr = math.cos(rot), math.sin(rot)
            rx, ry = dx * cr - dy * sr, dx * sr + dy * cr
            z += amp * math.exp(-0.5 * ((rx / sx) ** 2 + (ry / sy) ** 2))
        z += 0.14 * math.sin(x * 11.0 + math.cos(y * 8.0 + p1) * 1.5)
        z += 0.10 * math.cos(y * 10.0 - math.sin(x * 9.0 + p2) * 1.3)
        z += 0.05 * math.sin((x + y) * 24.0 + p1)
        return z * (edge_x * edge_y) - 0.11

    if HAS_NUMPY:
        xs = np.linspace(0.0, 1.0, nx + 1)[None, :]
        ys = np.linspace(0.0, 1.0, ny + 1)[:, None]
        edge = (np.sin(xs * math.pi) ** 0.42) * (np.sin(ys * math.pi) ** 0.42)
        z_arr = np.full((ny + 1, nx + 1), -0.35, dtype=np.float64)
        for cx, cy, amp, sx, sy, rot in continents:
            dx = xs - cx
            dy = ys - cy
            cr, sr = math.cos(rot), math.sin(rot)
            rx = dx * cr - dy * sr
            ry = dx * sr + dy * cr
            z_arr += amp * np.exp(-0.5 * ((rx / sx) ** 2 + (ry / sy) ** 2))
        z_arr += 0.14 * np.sin(xs * 11.0 + np.cos(ys * 8.0 + p1) * 1.5)
        z_arr += 0.10 * np.cos(ys * 10.0 - np.sin(xs * 9.0 + p2) * 1.3)
        z_arr += 0.05 * np.sin((xs + ys) * 24.0 + p1)
        grid = (z_arr * edge - 0.11).tolist()
    else:
        grid = [[world_height(i / nx, j / ny) for i in range(nx + 1)] for j in range(ny + 1)]

    nations = []
    attempts = 0
    while len(nations) < 9 and attempts < 600:
        attempts += 1
        ux, uy = rng.uniform(0.14, 0.86), rng.uniform(0.16, 0.84)
        if world_height(ux, uy) > 0.09:
            if all(math.hypot(ux - nx_c, uy - ny_c) > 0.14 for nx_c, ny_c, _ in nations):
                nations.append((ux, uy, generate_name(rng, 3)))

    owner_grid = []
    land_cells = 0
    hypso_bins = [0] * 10
    for j in range(ny + 1):
        row = []
        y = j / ny
        for i in range(nx + 1):
            x = i / nx
            h_val = grid[j][i]
            bin_i = max(0, min(9, int((h_val + 0.45) * 10)))
            hypso_bins[bin_i] += 1
            if h_val <= 0.0 or not nations:
                row.append(-1)
            else:
                land_cells += 1
                best_idx = min(range(len(nations)), key=lambda k: (x - nations[k][0])**2 + (y - nations[k][1])**2)
                row.append(best_idx)
        owner_grid.append(row)

    parts = svg_header_and_frame(W, H, sc, margin, palette)
    parts.append('<g id="sim-stage" clip-path="url(#mapBounds)">')

    parallels = [
        (0.13, "66°33′N ARCTIC CIRCLE", False),
        (0.32, "23°26′N TROPIC OF CANCER", False),
        (0.50, "00°00′ EQUATOR // ITCZ", True),
        (0.68, "23°26′S TROPIC OF CAPRICORN", False),
        (0.87, "66°33′S ANTARCTIC CIRCLE", False),
    ]
    for p_frac, p_lbl, is_eq in parallels:
        py_l = H * p_frac
        parts.append(
            f'  <line x1="{margin}" y1="{py_l:.1f}" x2="{W - margin}" y2="{py_l:.1f}" '
            f'stroke="{palette["accent"] if is_eq else palette["grid"]}" '
            f'stroke-width="{(1.1 if is_eq else 0.8)*sc:.2f}" '
            f'stroke-dasharray="{"8,4" if is_eq else "4,4"}" opacity="{0.56 if is_eq else 0.46}"/>'
        )
        parts.append(
            f'  <text x="{W - margin - int(18*sc)}" y="{py_l - int(5*sc):.1f}" text-anchor="end" '
            f'font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.0*sc))}" '
            f'fill="{palette["accent"] if is_eq else palette["secondary"]}" opacity="0.78">{p_lbl}</text>'
        )

    current_count = 0
    for _ in range(52):
        sx = rng.uniform(0.05, 0.95)
        sy = rng.uniform(0.08, 0.92)
        if world_height(sx, sy) > -0.02:
            continue
        s_pts = [(sx * W, sy * H)]
        for _ in range(30):
            lat = (sy - 0.5) * 2.0
            coriolis = -lat * 1.4
            u_wind = -math.cos(lat * math.pi * 2.5) * 0.011
            v_wind = math.sin(sx * 8.0 + p1) * 0.006 + coriolis * u_wind * 0.35
            nx_s = sx + u_wind
            ny_s = sy + v_wind
            if not (0.04 < nx_s < 0.96 and 0.06 < ny_s < 0.94):
                break
            if world_height(nx_s, ny_s) > -0.015:
                u_wind, v_wind = -v_wind * 0.85, u_wind * 0.85
                nx_s, ny_s = sx + u_wind, sy + v_wind
                if world_height(nx_s, ny_s) > -0.01:
                    break
            sx, sy = nx_s, ny_s
            s_pts.append((sx * W, sy * H))
        if len(s_pts) >= 7:
            current_count += 1
            parts.append(f'  <path class="flow-stream" d="{catmull_rom_svg(s_pts)}" fill="none" stroke="{palette["water"]}" stroke-width="{0.95*sc:.2f}" stroke-dasharray="6,4" opacity="0.46"/>')
            for ch_idx in (len(s_pts) // 2, len(s_pts) - 1):
                ex, ey = s_pts[ch_idx]
                px_p, py_p = s_pts[ch_idx - 1]
                ang_a = math.atan2(ey - py_p, ex - px_p)
                al = 5.5 * sc
                parts.append(f'  <polygon points="{ex:.1f},{ey:.1f} {ex-math.cos(ang_a-0.45)*al:.1f},{ey-math.sin(ang_a-0.45)*al:.1f} {ex-math.cos(ang_a+0.45)*al:.1f},{ey-math.sin(ang_a+0.45)*al:.1f}" fill="{palette["water"]}" opacity="0.65"/>')

    for pt_i in range(4):
        t_pts = []
        is_ridge = (pt_i % 2 == 1)
        for k in range(20):
            u = k / 19.0
            tx = margin + u * (W - 2 * margin)
            ty = H * (0.20 + pt_i * 0.20) + math.sin(u * 7.0 + p1 + pt_i) * (85 * sc)
            t_pts.append((tx, ty))
        parts.append(f'  <path d="{catmull_rom_svg(t_pts)}" fill="none" stroke="{palette["secondary"]}" stroke-width="{1.15*sc:.2f}" opacity="0.56"/>')
        for idx_t in range(1, len(t_pts) - 1, 2):
            px_t, py_t = t_pts[idx_t]
            sz_t = 4.5 * sc
            if is_ridge:
                parts.append(f'  <line x1="{px_t:.1f}" y1="{py_t-sz_t*1.4:.1f}" x2="{px_t:.1f}" y2="{py_t+sz_t*1.4:.1f}" stroke="{palette["accent"]}" stroke-width="{1.1*sc:.2f}" opacity="0.64"/>')
            else:
                parts.append(f'  <polygon points="{px_t:.1f},{py_t-sz_t:.1f} {px_t-sz_t:.1f},{py_t+sz_t:.1f} {px_t+sz_t:.1f},{py_t+sz_t:.1f}" fill="{palette["secondary"]}" opacity="0.60"/>')

    parts.append('<g id="layer-contours">')
    for oi, olv in enumerate([-0.30, -0.22, -0.14, -0.06]):
        chains = chain_segments(marching_squares(grid, W, H, olv))
        d_chunks = [f"M {' L '.join(f'{p[0]:.1f},{p[1]:.1f}' for p in c)}" for c in chains]
        if d_chunks:
            parts.append(f'  <path d="{" ".join(d_chunks)}" fill="none" stroke="{palette["water"]}" stroke-width="{(0.7 + oi*0.18)*sc:.2f}" opacity="{0.22 + oi*0.10:.2f}"/>')

    coast_chains = chain_segments(marching_squares(grid, W, H, 0.0))
    for ch in coast_chains:
        pts_s = " ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in ch)
        parts.append(f'  <polygon points="{pts_s}" fill="{palette["contour_major"]}" fill-opacity="0.14" stroke="{palette["text"]}" stroke-width="{1.6*sc:.2f}" stroke-opacity="0.76"/>')

    for li, llv in enumerate([0.08, 0.18, 0.28, 0.38, 0.48]):
        chains = chain_segments(marching_squares(grid, W, H, llv))
        d_chunks = [f"M {' L '.join(f'{p[0]:.1f},{p[1]:.1f}' for p in c)}" for c in chains]
        if d_chunks:
            col = palette["accent"] if li >= 3 else palette["contour_minor"]
            parts.append(f'  <path d="{" ".join(d_chunks)}" fill="none" stroke="{col}" stroke-width="{0.85*sc:.2f}" opacity="0.46"/>')
    parts.append('</g>')

    dx, dy = W / nx, H / ny
    border_segs = []
    for j in range(ny):
        for i in range(nx):
            o0 = owner_grid[j][i]
            if o0 < 0:
                continue
            o_right = owner_grid[j][i + 1]
            o_down = owner_grid[j + 1][i]
            if o_right >= 0 and o_right != o0:
                bx = (i + 1) * dx
                border_segs.append(f"M {bx:.1f},{j*dy:.1f} L {bx:.1f},{(j+1)*dy:.1f}")
            if o_down >= 0 and o_down != o0:
                by = (j + 1) * dy
                border_segs.append(f"M {i*dx:.1f},{by:.1f} L {(i+1)*dx:.1f},{by:.1f}")
    if border_segs:
        parts.append(f'  <path d="{" ".join(border_segs)}" fill="none" stroke="{palette["accent"]}" stroke-width="{1.65*sc:.2f}" stroke-dasharray="{4*sc:.1f},{3*sc:.1f}" opacity="0.82"/>')

    for i in range(len(nations)):
        x1, y1, _ = nations[i]
        x2, y2, _ = nations[(i + 1) % len(nations)]
        mx, my = (x1 + x2) * 0.5 * W, (y1 + y2) * 0.5 * H + 48 * sc
        parts.append(f'  <path class="flow-stream" d="M {x1*W:.1f},{y1*H:.1f} Q {mx:.1f},{my:.1f} {x2*W:.1f},{y2*H:.1f}" fill="none" stroke="{palette["water"]}" stroke-width="{1.05*sc:.2f}" stroke-dasharray="2,5" opacity="0.60"/>')

    parts.append("</g>")

    for idx_n, (ux, uy, n_name) in enumerate(nations, start=1):
        cx_p, cy_p = ux * W, uy * H
        if not (margin + 60 * sc < cx_p < W - margin - 180 * sc and margin + 130 * sc < cy_p < H - margin - 100 * sc):
            continue
        r_cap = 5.2 * sc
        parts.append(f'<circle class="pulse-node" cx="{cx_p:.1f}" cy="{cy_p:.1f}" r="{r_cap:.1f}" fill="{palette["accent"]}" stroke="{palette["bg_center"]}" stroke-width="{1.4*sc:.2f}"/>')
        parts.append(f'<circle cx="{cx_p:.1f}" cy="{cy_p:.1f}" r="{r_cap*1.8:.1f}" fill="none" stroke="{palette["accent"]}" stroke-width="{0.9*sc:.2f}"/>')
        parts.append(f'<text x="{cx_p + 11*sc:.1f}" y="{cy_p - 2*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(9,int(11*sc))}" font-weight="700" fill="{palette["text"]}" letter-spacing="1.4">{n_name}</text>')
        parts.append(f'<text x="{cx_p + 11*sc:.1f}" y="{cy_p + 10*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.5*sc))}" fill="{palette["secondary"]}">DOMINION-0{idx_n} // CAP</text>')

    land_pct = int((land_cells / ((nx + 1) * (ny + 1))) * 100)
    pw, ph = int(345 * sc), int(106 * sc)
    px0, py0 = margin + int(22 * sc), margin + int(22 * sc)
    planet_name = generate_name(rng, 2) + "-IV"
    widget = build_hud_bars(
        px0, py0, pw, ph, sc, palette, hypso_bins,
        f"HYPSOMETRY &amp; BIOMES // {planet_name}",
        f"LAND {land_pct}% : OCEAN {100-land_pct}% // {current_count} GYRES"
    )

    parts.extend(svg_footer_hud(
        W, H, sc, margin, palette, seed, "WORLD-TECTONIC",
        f"WORLD // {planet_name}  ({len(nations)} NATIONS)",
        "SUBDUCTION + RIDGES  //  CORIOLIS ADVECTION",
        "SCALE 1:15,000,000", widget
    ))
    with open(out_svg, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))


def render_mode_astro(W, H, seed, palette, out_svg):
    rng = random.Random(seed)
    sc = min(W / 2560.0, H / 1440.0)
    margin = int(64 * sc)
    cx, cy = W * 0.50, H * 0.50
    max_r = min(W, H) * 0.43

    sys_name = f"SYS-{generate_name(rng, 2)}"
    parts = svg_header_and_frame(W, H, sc, margin, palette)
    parts.append('<g id="sim-stage" clip-path="url(#mapBounds)">')

    parts.append(f'<g id="astro-sky" data-cx="{cx:.1f}" data-cy="{cy:.1f}">')
    parts.append(f'  <ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{max_r*1.42:.1f}" ry="{max_r*0.26:.1f}" transform="rotate(-24 {cx:.1f} {cy:.1f})" fill="{palette["secondary"]}" opacity="0.09"/>')
    parts.append(f'  <ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{max_r*1.38:.1f}" ry="{max_r*0.12:.1f}" transform="rotate(-24 {cx:.1f} {cy:.1f})" fill="{palette["water"]}" opacity="0.08"/>')

    spectral_classes = ["O", "B", "A", "F", "G", "K", "M"]
    hr_points = []
    star_circles = []
    spikes = []
    for _ in range(1400):
        ang = rng.uniform(0, math.pi * 2)
        dist = math.sqrt(rng.random()) * max_r * 1.18
        sx, sy = cx + math.cos(ang) * dist, cy + math.sin(ang) * dist
        s_idx = min(6, int((rng.random() ** 1.55) * 7))
        col = palette["water"] if s_idx <= 1 else (palette["accent"] if s_idx >= 5 else palette["text"])
        mag = (0.65 + (6 - s_idx) * 0.28) * sc
        star_circles.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{mag:.2f}" fill="{col}" opacity="{rng.uniform(0.32, 0.86):.2f}"/>')
        if s_idx == 0 and rng.random() < 0.28:
            sp_l = 9.5 * sc
            spikes.append(f"M {sx-sp_l:.1f},{sy:.1f} L {sx+sp_l:.1f},{sy:.1f} M {sx:.1f},{sy-sp_l:.1f} L {sx:.1f},{sy+sp_l:.1f}")
        if len(hr_points) < 120:
            temp_norm = 1.0 - (s_idx / 6.0) + rng.uniform(-0.06, 0.06)
            lum_norm = max(0.08, min(0.95, temp_norm * 0.85 + rng.uniform(-0.12, 0.14)))
            hr_points.append((temp_norm, lum_norm, col, 1.8))
    parts.extend(star_circles)
    if spikes:
        parts.append(f'  <path d="{" ".join(spikes)}" fill="none" stroke="{palette["water"]}" stroke-width="{0.75*sc:.2f}" opacity="0.72"/>')

    for m_i in range(14):
        mang = rng.uniform(0, math.pi * 2)
        mdist = rng.uniform(0.22, 0.92) * max_r
        mx, my = cx + math.cos(mang) * mdist, cy + math.sin(mang) * mdist
        obj_type = m_i % 3
        m_num = rng.randint(1, 110)
        if obj_type == 0:
            parts.append(f'  <ellipse cx="{mx:.1f}" cy="{my:.1f}" rx="{12*sc:.1f}" ry="{5.5*sc:.1f}" transform="rotate({rng.randint(0,180)} {mx:.1f} {my:.1f})" fill="none" stroke="{palette["accent"]}" stroke-width="{1.1*sc:.2f}"/>')
            lbl = f"M{m_num} GAL"
        elif obj_type == 1:
            parts.append(f'  <circle cx="{mx:.1f}" cy="{my:.1f}" r="{8.0*sc:.1f}" fill="none" stroke="{palette["water"]}" stroke-width="{1.1*sc:.2f}" stroke-dasharray="2,2"/>')
            parts.append(f'  <circle cx="{mx:.1f}" cy="{my:.1f}" r="{3.2*sc:.1f}" fill="{palette["water"]}" opacity="0.45"/>')
            lbl = f"NGC-{rng.randint(1000,7999)}"
        else:
            parts.append(f'  <rect x="{mx-6*sc:.1f}" y="{my-6*sc:.1f}" width="{12*sc:.1f}" height="{12*sc:.1f}" fill="{palette["secondary"]}" fill-opacity="0.18" stroke="{palette["secondary"]}" stroke-width="{1.0*sc:.2f}"/>')
            lbl = f"M{m_num} NEB"
        parts.append(f'  <text x="{mx+12*sc:.1f}" y="{my+3*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.2*sc))}" fill="{palette["secondary"]}" opacity="0.82">{lbl}</text>')

    for c_idx in range(14):
        base_ang = (c_idx / 14.0) * math.pi * 2 + rng.uniform(-0.15, 0.15)
        base_r = rng.uniform(0.25, 0.88) * max_r
        c_stars = []
        for _ in range(rng.randint(4, 6)):
            sa = base_ang + rng.uniform(-0.20, 0.20)
            sr = base_r + rng.uniform(-0.12, 0.12) * max_r
            c_stars.append((cx + math.cos(sa) * sr, cy + math.sin(sa) * sr))
        parts.append(f'  <polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in c_stars)}" fill="none" stroke="{palette["contour_major"]}" stroke-width="{1.0*sc:.2f}" opacity="0.62"/>')
        for sx, sy in c_stars:
            parts.append(f'  <circle cx="{sx:.1f}" cy="{sy:.1f}" r="{2.8*sc:.2f}" fill="{palette["accent"]}"/>')
        cname = generate_name(rng, 2)
        parts.append(f'  <text x="{c_stars[0][0]+9*sc:.1f}" y="{c_stars[0][1]-5*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(8,int(9.2*sc))}" font-weight="700" fill="{palette["text"]}" opacity="0.78">✦ {cname}</text>')
    parts.append('</g>')

    for ring_i in range(1, 7):
        r = max_r * (ring_i / 6.0)
        is_eq = (ring_i == 4)
        parts.append(
            f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="none" '
            f'stroke="{palette["accent"] if is_eq else palette["grid"]}" '
            f'stroke-width="{(1.4 if is_eq else 0.8)*sc:.2f}" '
            f'stroke-dasharray="{"" if is_eq else "4,4"}" opacity="{0.58 if is_eq else 0.42}"/>'
        )
    for h_ang in range(0, 360, 15):
        rad = math.radians(h_ang)
        x2, y2 = cx + math.cos(rad) * max_r * 1.06, cy + math.sin(rad) * max_r * 1.06
        parts.append(f'  <line x1="{cx:.1f}" y1="{cy:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{palette["grid"]}" stroke-width="{0.65*sc:.2f}" opacity="0.32"/>')

    parts.append(f'  <circle class="pulse-node" cx="{cx:.1f}" cy="{cy:.1f}" r="{15*sc:.1f}" fill="{palette["accent"]}" opacity="0.28"/>')
    parts.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{7*sc:.1f}" fill="{palette["accent"]}"/>')

    for p_i in range(5):
        a = max_r * (0.20 + p_i * 0.14)
        e = rng.uniform(0.04, 0.26)
        b = a * math.sqrt(1.0 - e * e)
        omega = rng.uniform(0, math.pi * 2)
        cos_w, sin_w = math.cos(omega), math.sin(omega)
        orb_pts = []
        for k in range(65):
            E_ang = (k / 64.0) * math.pi * 2
            ox = a * (math.cos(E_ang) - e)
            oy = b * math.sin(E_ang)
            rx = cx + ox * cos_w - oy * sin_w
            ry = cy + ox * sin_w + oy * cos_w
            orb_pts.append(f"{rx:.1f},{ry:.1f}")

        parts.append(f'<g class="orbit-body" data-cx="{cx:.1f}" data-cy="{cy:.1f}" data-period="{38 + p_i * 18}">')
        parts.append(f'  <polyline points="{" ".join(orb_pts)}" fill="none" stroke="{palette["water"]}" stroke-width="{1.05*sc:.2f}" opacity="0.64"/>')
        M_now = rng.uniform(0, math.pi * 2)
        E_now = solve_kepler(M_now, e)
        px_o = a * (math.cos(E_now) - e)
        py_o = b * math.sin(E_now)
        px_p = cx + px_o * cos_w - py_o * sin_w
        py_p = cy + px_o * sin_w + py_o * cos_w
        sp_cls = spectral_classes[min(6, p_i + 1)]
        parts.append(f'  <circle cx="{px_p:.1f}" cy="{py_p:.1f}" r="{4.5*sc:.1f}" fill="{palette["bg_center"]}" stroke="{palette["accent"]}" stroke-width="{1.6*sc:.2f}"/>')
        parts.append(f'  <text x="{px_p+9*sc:.1f}" y="{py_p+3*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.5*sc))}" font-weight="700" fill="{palette["text"]}">PL-0{p_i+1} [e={e:.2f}/{sp_cls}]</text>')
        parts.append('</g>')

    a_c = max_r * 0.85
    e_c = 0.78
    b_c = a_c * math.sqrt(1.0 - e_c * e_c)
    om_c = rng.uniform(-0.8, 0.8)
    c_pts = []
    for k in range(-45, 46):
        E_c = (k / 45.0) * 1.8
        ox = a_c * (math.cos(E_c) - e_c)
        oy = b_c * math.sin(E_c)
        c_pts.append((cx + ox * math.cos(om_c) - oy * math.sin(om_c), cy + ox * math.sin(om_c) + oy * math.cos(om_c)))
    parts.append(f'  <polyline class="flow-stream" points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in c_pts)}" fill="none" stroke="{palette["accent"]}" stroke-width="{1.15*sc:.2f}" stroke-dasharray="5,3" opacity="0.78"/>')
    comet_pos = c_pts[len(c_pts) // 2 + 6]
    ang_sun = math.atan2(comet_pos[1] - cy, comet_pos[0] - cx)
    parts.append(f'  <line x1="{comet_pos[0]:.1f}" y1="{comet_pos[1]:.1f}" x2="{comet_pos[0]+math.cos(ang_sun)*48*sc:.1f}" y2="{comet_pos[1]+math.sin(ang_sun)*48*sc:.1f}" stroke="{palette["water"]}" stroke-width="{2.2*sc:.2f}" opacity="0.72"/>')
    parts.append(f'  <circle class="pulse-node" cx="{comet_pos[0]:.1f}" cy="{comet_pos[1]:.1f}" r="{4.0*sc:.1f}" fill="{palette["accent"]}"/>')

    parts.append("</g>")

    pw, ph = int(345 * sc), int(106 * sc)
    px0, py0 = margin + int(22 * sc), margin + int(22 * sc)
    widget = build_hud_scatter(
        px0, py0, pw, ph, sc, palette, hr_points,
        f"HERTZSPRUNG-RUSSELL // {sys_name}",
        "1,400 STARS (OBAFGKM) // KEPLER EPHEMERIS"
    )

    parts.extend(svg_footer_hud(
        W, H, sc, margin, palette, seed, "KEPLER-ASTRO",
        f"EPHEMERIS // {sys_name}  (5 PLANETS + COMET)",
        "KEPLER EQ: M = E - e·sin(E)  //  14 MESSIER/NGC",
        "MAG LIMIT +14.8", widget
    ))
    with open(out_svg, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))


def render_mode_circuit(W, H, seed, palette, out_svg):
    rng = random.Random(seed)
    sc = min(W / 2560.0, H / 1440.0)
    margin = int(64 * sc)
    chip_name = f"DIE-{rng.randint(7000, 9999)}X"
    parts = svg_header_and_frame(W, H, sc, margin, palette)
    parts.append('<g id="sim-stage" clip-path="url(#mapBounds)">')

    cols_b, rows_b = 4, 3
    area_x, area_y = margin + int(125 * sc), margin + int(145 * sc)
    area_w, area_h = W - 2 * area_x, H - 2 * area_y
    bw, bh = area_w / cols_b, area_h / rows_b

    pad_step = int(24 * sc)
    pad_rects = []
    for px_io in range(int(area_x), int(area_x + area_w), pad_step):
        pad_rects.append(f'<rect x="{px_io}" y="{area_y - 18*sc:.1f}" width="{10*sc:.1f}" height="{10*sc:.1f}"/>')
        pad_rects.append(f'<rect x="{px_io}" y="{area_y + area_h + 8*sc:.1f}" width="{10*sc:.1f}" height="{10*sc:.1f}"/>')
    for py_io in range(int(area_y), int(area_y + area_h), pad_step):
        pad_rects.append(f'<rect x="{area_x - 18*sc:.1f}" y="{py_io}" width="{10*sc:.1f}" height="{10*sc:.1f}"/>')
        pad_rects.append(f'<rect x="{area_x + area_w + 8*sc:.1f}" y="{py_io}" width="{10*sc:.1f}" height="{10*sc:.1f}"/>')
    parts.append(f'  <g fill="{palette["secondary"]}" opacity="0.58">{"".join(pad_rects)}</g>')

    unit_labels = ["CORE-01", "CORE-02", "L3-CACHE-A", "TENSOR-NPU",
                   "CORE-03", "CORE-04", "L3-CACHE-B", "HBM-PHY-0",
                   "CORE-05", "CORE-06", "SERDES-IO", "HBM-PHY-1"]
    blocks, hotspots = [], []

    for r in range(rows_b):
        for c in range(cols_b):
            idx = r * cols_b + c
            pad = int(24 * sc)
            rx, ry = area_x + c * bw + pad, area_y + r * bh + pad
            rw, rh = bw - pad * 2, bh - pad * 2
            is_core = "CORE" in unit_labels[idx] or "NPU" in unit_labels[idx]
            temp_c = rng.uniform(76.0, 96.0) if is_core else rng.uniform(48.0, 68.0)
            blocks.append((rx, ry, rw, rh, unit_labels[idx], temp_c, is_core))
            hotspots.append((rx + rw * 0.5, ry + rh * 0.5, temp_c))

    tnx, tny = 90, 54
    t_grid = []
    for j in range(tny + 1):
        row = []
        py = area_y + (j / tny) * area_h
        for i in range(tnx + 1):
            px = area_x + (i / tnx) * area_w
            t_val = 40.0
            for hx_t, hy_t, tc in hotspots:
                d2 = ((px - hx_t) / (155 * sc)) ** 2 + ((py - hy_t) / (135 * sc)) ** 2
                t_val += (tc - 40.0) * math.exp(-0.5 * d2)
            row.append(t_val)
        t_grid.append(row)

    parts.append('<g id="layer-contours">')
    for t_lv in (56.0, 65.0, 74.0, 82.0, 89.0):
        t_chains = chain_segments(marching_squares(t_grid, area_w, area_h, t_lv))
        for ch in t_chains:
            shifted = [(p[0] + area_x, p[1] + area_y) for p in ch]
            parts.append(f'  <path d="M {" L ".join(f"{x:.1f},{y:.1f}" for x,y in shifted)}" fill="none" stroke="{palette["accent"]}" stroke-width="{0.95*sc:.2f}" stroke-dasharray="3,3" opacity="0.48"/>')
    parts.append('</g>')

    via_dots = []
    for rx, ry, rw, rh, lbl, temp_c, is_core in blocks:
        col_b = palette["accent"] if is_core else palette["contour_major"]
        parts.append(f'  <rect x="{rx:.1f}" y="{ry:.1f}" width="{rw:.1f}" height="{rh:.1f}" fill="{col_b}" fill-opacity="0.11" stroke="{col_b}" stroke-width="{1.5*sc:.2f}"/>')
        sub_step = int(14 * sc)
        for sx in range(int(rx + sub_step), int(rx + rw - sub_step), sub_step):
            parts.append(f'  <line x1="{sx}" y1="{ry+8*sc:.1f}" x2="{sx}" y2="{ry+rh-8*sc:.1f}" stroke="{col_b}" stroke-width="{0.45*sc:.2f}" opacity="0.28"/>')
            for sy in range(int(ry + int(24 * sc)), int(ry + rh - int(12 * sc)), int(22 * sc)):
                via_dots.append(f'<circle cx="{sx}" cy="{sy}" r="{1.0*sc:.2f}"/>')
        parts.append(f'  <text x="{rx+10*sc:.1f}" y="{ry+18*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(8,int(10*sc))}" font-weight="700" fill="{palette["text"]}" opacity="0.86">▣ {lbl} [{temp_c:.1f}°C]</text>')
    if via_dots:
        parts.append(f'  <g fill="{palette["water"]}" opacity="0.32">{"".join(via_dots)}</g>')

    def draw_htree(cx_h, cy_h, span_x, span_y, depth):
        if depth <= 0:
            return
        x_l, x_r = cx_h - span_x * 0.5, cx_h + span_x * 0.5
        y_t, y_b = cy_h - span_y * 0.5, cy_h + span_y * 0.5
        sw_h = (0.5 + depth * 0.42) * sc
        parts.append(f'  <line x1="{x_l:.1f}" y1="{cy_h:.1f}" x2="{x_r:.1f}" y2="{cy_h:.1f}" stroke="{palette["water"]}" stroke-width="{sw_h:.2f}" opacity="0.58"/>')
        parts.append(f'  <line x1="{x_l:.1f}" y1="{y_t:.1f}" x2="{x_l:.1f}" y2="{y_b:.1f}" stroke="{palette["water"]}" stroke-width="{sw_h:.2f}" opacity="0.58"/>')
        parts.append(f'  <line x1="{x_r:.1f}" y1="{y_t:.1f}" x2="{x_r:.1f}" y2="{y_b:.1f}" stroke="{palette["water"]}" stroke-width="{sw_h:.2f}" opacity="0.58"/>')
        for nx_h, ny_h in [(x_l, y_t), (x_l, y_b), (x_r, y_t), (x_r, y_b)]:
            draw_htree(nx_h, ny_h, span_x * 0.48, span_y * 0.48, depth - 1)

    draw_htree(W * 0.5, H * 0.5, area_w * 0.55, area_h * 0.55, 4)

    r_cols, r_rows = 80, 48
    rcw, rch = area_w / r_cols, area_h / r_rows
    blocked = [[False] * r_cols for _ in range(r_rows)]
    for rr in range(r_rows):
        wy = area_y + (rr + 0.5) * rch
        for cc in range(r_cols):
            wx = area_x + (cc + 0.5) * rcw
            for rx, ry, rw, rh, *_ in blocks:
                if rx + 4 * sc < wx < rx + rw - 4 * sc and ry + 4 * sc < wy < ry + rh - 4 * sc:
                    blocked[rr][cc] = True
                    break

    def route_pcb_trace(s_rc, g_rc):
        pq = [(0.0, s_rc)]
        came = {s_rc: None}
        g_score = {s_rc: 0.0}
        while pq:
            _, curr = heapq.heappop(pq)
            if curr == g_rc:
                break
            cr, cc = curr
            for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]:
                nr, nc = cr + dr, cc + dc
                if not (0 <= nr < r_rows and 0 <= nc < r_cols):
                    continue
                if blocked[nr][nc] and (nr, nc) != g_rc:
                    continue
                ncost = g_score[curr] + math.hypot(dr, dc)
                nxt = (nr, nc)
                if nxt not in g_score or ncost < g_score[nxt]:
                    g_score[nxt] = ncost
                    came[nxt] = curr
                    heapq.heappush(pq, (ncost + math.hypot(g_rc[0] - nr, g_rc[1] - nc), nxt))
        pts = []
        curr = g_rc if g_rc in came else None
        while curr is not None:
            pts.append((area_x + (curr[1] + 0.5) * rcw, area_y + (curr[0] + 0.5) * rch))
            curr = came.get(curr)
        pts.reverse()
        return pts

    free_cells = [(r, c) for r in range(1, r_rows - 1) for c in range(1, r_cols - 1) if not blocked[r][c]]
    routed_count = 0
    for _ in range(56):
        if len(free_cells) < 2:
            break
        s_rc = rng.choice(free_cells)
        g_rc = rng.choice(free_cells)
        if math.hypot(s_rc[0] - g_rc[0], s_rc[1] - g_rc[1]) < 12:
            continue
        tr_pts = route_pcb_trace(s_rc, g_rc)
        if len(tr_pts) >= 5:
            routed_count += 1
            is_bus = (routed_count % 3 == 0)
            scol = palette["accent"] if is_bus else palette["secondary"]
            sw_t = (1.5 if is_bus else 0.9) * sc
            pts_str = " ".join(f"{x:.1f},{y:.1f}" for x, y in tr_pts)
            parts.append(f'  <polyline points="{pts_str}" fill="none" stroke="{scol}" stroke-width="{sw_t:.2f}" opacity="0.68"/>')
            if is_bus:
                parts.append(f'  <polyline class="traffic-flow" points="{pts_str}" fill="none" stroke="{palette["water"]}" stroke-width="{sw_t*1.2:.2f}" stroke-dasharray="4,36" opacity="0.85"/>')
            parts.append(f'  <circle cx="{tr_pts[0][0]:.1f}" cy="{tr_pts[0][1]:.1f}" r="{2.4*sc:.2f}" fill="{palette["bg_center"]}" stroke="{scol}" stroke-width="{1.0*sc:.2f}"/>')
            parts.append(f'  <circle class="pulse-node" cx="{tr_pts[-1][0]:.1f}" cy="{tr_pts[-1][1]:.1f}" r="{2.4*sc:.2f}" fill="{scol}"/>')

    parts.append("</g>")

    eye_1 = [math.sin(k / 39.0 * math.pi) for k in range(40)]
    eye_2 = [-math.sin(k / 39.0 * math.pi) for k in range(40)]
    eye_3 = [math.sin(k / 39.0 * math.pi) * 0.72 for k in range(40)]
    eye_4 = [-math.sin(k / 39.0 * math.pi) * 0.72 for k in range(40)]
    pw, ph = int(345 * sc), int(106 * sc)
    px0, py0 = margin + int(22 * sc), margin + int(22 * sc)
    widget = build_hud_curve(
        px0, py0, pw, ph, sc, palette,
        [(eye_1, palette["accent"], 1.35), (eye_2, palette["water"], 1.35),
         (eye_3, palette["secondary"], 0.85), (eye_4, palette["secondary"], 0.85)],
        f"SERDES 112G EYE-DIAGRAM // {chip_name}",
        f"A* TRACES: {routed_count} // JITTER: 0.38 ps RMS", fill_first=False
    )

    parts.extend(svg_footer_hud(
        W, H, sc, margin, palette, seed, "VLSI-2NM",
        f"SILICON DIE // {chip_name}  (2NM GAAFET)",
        f"LEE/A* AUTOROUTED: {routed_count}  //  H-TREE + THERMAL",
        "SCALE 10,000:1", widget
    ))
    with open(out_svg, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))


def render_mode_abyss(W, H, seed, palette, out_svg):
    rng = random.Random(seed)
    sc = min(W / 2560.0, H / 1440.0)
    margin = int(64 * sc)
    nx = max(220, min(440, W // 8))
    ny = max(160, min(320, H // 8))

    trench_angle = rng.uniform(-0.55, 0.55)
    trench_offset = rng.uniform(0.35, 0.65)
    seamounts = [(rng.uniform(0.14, 0.86), rng.uniform(0.16, 0.84), rng.uniform(0.38, 0.82), rng.uniform(0.055, 0.115)) for _ in range(11)]
    p1, p2 = rng.uniform(0, 6.28), rng.uniform(0, 6.28)

    def ocean_depth(x, y):
        dist_trench = abs((y - trench_offset) - math.sin(x * 4.5 + p1) * 0.14 - (x - 0.5) * trench_angle)
        d = -0.35 - 0.80 * math.exp(-((dist_trench / 0.082) ** 2))
        for sx, sy, amp, rad in seamounts:
            d += amp * math.exp(-(((x - sx)**2 + (y - sy)**2) / (2 * rad * rad)))
        d += 0.06 * math.sin(x * 16.0 + p2) * math.cos(y * 14.0)
        return d

    grid = [[ocean_depth(i / nx, j / ny) for i in range(nx + 1)] for j in range(ny + 1)]
    basin_name = generate_name(rng, 2) + "-TRENCH"

    parts = svg_header_and_frame(W, H, sc, margin, palette)
    parts.append('<g id="sim-stage" clip-path="url(#mapBounds)">')

    for fz_i in range(5):
        fy_base = H * (0.16 + fz_i * 0.17)
        parts.append(f'  <line x1="{margin}" y1="{fy_base:.1f}" x2="{W - margin}" y2="{fy_base + trench_angle * 160 * sc:.1f}" stroke="{palette["grid"]}" stroke-width="{1.0*sc:.2f}" stroke-dasharray="12,6" opacity="0.45"/>')
    for mag_i in range(14):
        mx_stripe = margin + (W - 2 * margin) * ((mag_i + 0.5) / 14.0)
        if mag_i % 2 == 0:
            parts.append(f'  <rect x="{mx_stripe - 16*sc:.1f}" y="{margin}" width="{32*sc:.1f}" height="{H - 2*margin}" fill="{palette["water"]}" opacity="0.045"/>')

    stream_count = 0
    for row_s in range(28):
        sy = 0.06 + (row_s / 27.0) * 0.88
        sx = 0.04
        s_pts = [(sx * W, sy * H)]
        for _ in range(95):
            vx, vy = 0.011, math.sin(sx * 5.0 + p1) * 0.0022
            for mx_s, my_s, amp_s, rad_s in seamounts:
                dx = sx - mx_s
                dy = sy - my_s
                r2 = dx * dx + dy * dy + 1e-4
                influence = (rad_s * rad_s * 1.4) / r2
                if influence > 0.02:
                    vx += (-dy * 0.014 + dx * 0.006) * min(1.5, influence)
                    vy += (dx * 0.014 + dy * 0.006) * min(1.5, influence)
            sx += vx
            sy += vy
            if not (0.03 < sx < 0.97 and 0.04 < sy < 0.96):
                break
            s_pts.append((sx * W, sy * H))
        if len(s_pts) >= 10:
            stream_count += 1
            parts.append(f'  <path class="flow-stream" d="{catmull_rom_svg(s_pts[::2])}" fill="none" stroke="{palette["water"]}" stroke-width="{0.95*sc:.2f}" stroke-dasharray="7,4" opacity="0.46"/>')

    for v_i in range(6):
        vx_p = W * (0.18 + v_i * 0.13)
        vy_p = H * (trench_offset + math.sin((vx_p / W) * 4.5 + p1) * 0.14 + ((vx_p / W) - 0.5) * trench_angle)
        if margin + 80 * sc < vx_p < W - margin - 180 * sc and margin + 120 * sc < vy_p < H - margin - 120 * sc:
            for ring_v in (6, 13, 21, 30):
                parts.append(f'  <ellipse class="pulse-node" cx="{vx_p + ring_v*0.4*sc:.1f}" cy="{vy_p - ring_v*0.25*sc:.1f}" rx="{ring_v*1.15*sc:.1f}" ry="{ring_v*0.85*sc:.1f}" fill="none" stroke="{palette["accent"]}" stroke-width="{0.85*sc:.2f}" stroke-dasharray="2,2" opacity="{max(0.25, 0.78 - ring_v*0.016):.2f}"/>')
            parts.append(f'  <circle cx="{vx_p:.1f}" cy="{vy_p:.1f}" r="{3.2*sc:.1f}" fill="{palette["accent"]}"/>')
            parts.append(f'  <text x="{vx_p+24*sc:.1f}" y="{vy_p+3*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.2*sc))}" fill="{palette["accent"]}">VENT-0{v_i+1} (384°C)</text>')

    parts.append('<g id="layer-contours">')
    levels = [-1.14 + 0.026 * k for k in range(51)]
    for li, lv in enumerate(levels):
        chains = chain_segments(marching_squares(grid, W, H, lv))
        is_deep = lv < -0.75
        is_major = li % 5 == 0
        col = palette["accent"] if is_deep and is_major else (palette["water"] if is_major else palette["contour_minor"])
        sw = (1.35 if is_major else 0.75) * sc
        op = "0.64" if is_major else "0.34"
        d_chunks = [f"M {' L '.join(f'{p[0]:.1f},{p[1]:.1f}' for p in c)}" for c in chains]
        if d_chunks:
            parts.append(f'  <path d="{" ".join(d_chunks)}" fill="none" stroke="{col}" stroke-width="{sw:.2f}" opacity="{op}"/>')
    parts.append('</g>')

    parts.append("</g>")

    for idx_s, (sx, sy, amp, _) in enumerate(seamounts[:7], start=1):
        mx, my = int(sx * W), int(sy * H)
        if not (margin + 70 * sc < mx < W - margin - 220 * sc and margin + 130 * sc < my < H - margin - 110 * sc):
            continue
        depth_m = int(abs(ocean_depth(sx, sy)) * 6800)
        r_s = 5.5 * sc
        parts.append(f'<rect x="{mx - r_s:.1f}" y="{my - r_s:.1f}" width="{r_s*2:.1f}" height="{r_s*2:.1f}" fill="none" stroke="{palette["accent"]}" stroke-width="{1.3*sc:.2f}"/>')
        parts.append(f'<text x="{mx + 12*sc:.1f}" y="{my - 2*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(8,int(10*sc))}" font-weight="700" fill="{palette["text"]}" opacity="0.86">▼ SONAR-0{idx_s} // -{depth_m}m</text>')
        parts.append(f'<text x="{mx + 12*sc:.1f}" y="{my + 10*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.2*sc))}" fill="{palette["water"]}">PRESSURE {(depth_m/10):.0f} BAR</text>')

    pw, ph = int(345 * sc), int(106 * sc)
    px0, py0 = margin + int(22 * sc), margin + int(22 * sc)
    trench_profile = [ocean_depth(0.5, k / 36.0) for k in range(37)]
    widget = build_hud_curve(
        px0, py0, pw, ph, sc, palette,
        [(trench_profile, palette["water"], 1.45)],
        f"MULTIBEAM BATHYMETRY // {basin_name}",
        f"MAX DEPTH: -8,420M // {stream_count} BENTHIC FLOWS"
    )

    parts.extend(svg_footer_hud(
        W, H, sc, margin, palette, seed, "HADAL-SURVEY",
        f"HADAL SECTOR // {basin_name}",
        "48 ISOBATHS  //  BLACK SMOKERS + FRACTURES",
        "SCALE 1:50,000", widget
    ))
    with open(out_svg, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))


def render_mode_orbital(W, H, seed, palette, out_svg):
    rng = random.Random(seed)
    sc = min(W / 2560.0, H / 1440.0)
    margin = int(64 * sc)
    cx, cy = W * 0.50, H * 0.50
    base_r = min(W, H) * 0.36
    station_name = f"RING-{generate_name(rng, 2)}"
    parts = svg_header_and_frame(W, H, sc, margin, palette)
    parts.append('<g id="sim-stage" clip-path="url(#mapBounds)">')

    for z_i, mult in enumerate([0.12, 0.24, 0.45, 0.72, 1.0, 1.18]):
        r = base_r * mult
        is_struct = (z_i in (3, 4))
        parts.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="none" '
            f'stroke="{palette["accent"] if is_struct else palette["grid"]}" '
            f'stroke-width="{(1.8 if is_struct else 0.8)*sc:.2f}" '
            f'stroke-dasharray="{"" if is_struct else "5,5"}" opacity="{0.65 if is_struct else 0.38}"/>'
        )
    parts.append(f'<circle class="pulse-node" cx="{cx:.1f}" cy="{cy:.1f}" r="{base_r*0.13:.1f}" fill="{palette["accent"]}" opacity="0.18"/>')
    parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{base_r*0.075:.1f}" fill="{palette["accent"]}" opacity="0.88"/>')

    for sub_m, dash_s in [(0.56, "12,4"), (0.62, "4,8")]:
        parts.append(f'<circle class="flow-stream" cx="{cx:.1f}" cy="{cy:.1f}" r="{base_r*sub_m:.1f}" fill="none" stroke="{palette["secondary"]}" stroke-width="{1.25*sc:.2f}" stroke-dasharray="{dash_s}" opacity="0.62"/>')

    parts.append(f'<g class="orbit-body" data-cx="{cx:.1f}" data-cy="{cy:.1f}" data-period="180">')
    segments_n = 24
    r_inner, r_outer = base_r * 0.72, base_r * 1.0
    sector_outputs = []
    for s in range(segments_n):
        a1 = (s / segments_n) * math.pi * 2
        a2 = ((s + 0.84) / segments_n) * math.pi * 2
        amid = (a1 + a2) * 0.5
        sector_outputs.append(rng.uniform(0.68, 1.0) if s % 3 == 0 else rng.uniform(0.38, 0.75))

        x1_i, y1_i = cx + math.cos(a1) * r_inner, cy + math.sin(a1) * r_inner
        x2_i, y2_i = cx + math.cos(a2) * r_inner, cy + math.sin(a2) * r_inner
        x2_o, y2_o = cx + math.cos(a2) * r_outer, cy + math.sin(a2) * r_outer
        x1_o, y1_o = cx + math.cos(a1) * r_outer, cy + math.sin(a1) * r_outer

        is_hab = (s % 3 == 0)
        fill_c = palette["accent"] if is_hab else palette["contour_major"]
        parts.append(
            f'<polygon points="{x1_i:.1f},{y1_i:.1f} {x2_i:.1f},{y2_i:.1f} {x2_o:.1f},{y2_o:.1f} {x1_o:.1f},{y1_o:.1f}" '
            f'fill="{fill_c}" fill-opacity="{0.22 if is_hab else 0.10}" stroke="{fill_c}" stroke-width="{1.1*sc:.2f}"/>'
        )
        parts.append(f'<line x1="{x1_i:.1f}" y1="{y1_i:.1f}" x2="{x2_o:.1f}" y2="{y2_o:.1f}" stroke="{fill_c}" stroke-width="{0.55*sc:.2f}" opacity="0.48"/>')
        parts.append(f'<line x1="{x2_i:.1f}" y1="{y2_i:.1f}" x2="{x1_o:.1f}" y2="{y1_o:.1f}" stroke="{fill_c}" stroke-width="{0.55*sc:.2f}" opacity="0.48"/>')

        if s % 4 == 0:
            parts.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{cx + math.cos(amid)*r_inner:.1f}" y2="{cy + math.sin(amid)*r_inner:.1f}" stroke="{palette["accent"]}" stroke-width="{0.8*sc:.2f}" stroke-dasharray="3,6" opacity="0.48"/>')

        rx1, ry1 = cx + math.cos(amid) * r_outer, cy + math.sin(amid) * r_outer
        rx2, ry2 = cx + math.cos(amid) * (r_outer + 38 * sc), cy + math.sin(amid) * (r_outer + 38 * sc)
        parts.append(f'<line x1="{rx1:.1f}" y1="{ry1:.1f}" x2="{rx2:.1f}" y2="{ry2:.1f}" stroke="{palette["secondary"]}" stroke-width="{1.3*sc:.2f}"/>')

        if is_hab:
            lx, ly = cx + math.cos(amid) * (r_outer + 54 * sc), cy + math.sin(amid) * (r_outer + 54 * sc)
            parts.append(f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="{max(8,int(9.2*sc))}" font-weight="700" fill="{palette["text"]}" opacity="0.84">MOD-{s+1:02d}</text>')
    parts.append('</g>')

    lagrange_pts = [
        ("L1", 0.0, 0.56), ("L2", 0.0, 1.14), ("L3", math.pi, 0.86),
        ("L4", math.pi / 3.0, 0.86), ("L5", -math.pi / 3.0, 0.86)
    ]
    for l_name, l_ang, l_mult in lagrange_pts:
        lx, ly = cx + math.cos(l_ang) * base_r * l_mult, cy + math.sin(l_ang) * base_r * l_mult
        sz = 6 * sc
        parts.append(f'<circle class="pulse-node" cx="{lx:.1f}" cy="{ly:.1f}" r="{16*sc:.1f}" fill="none" stroke="{palette["water"]}" stroke-width="{0.65*sc:.2f}" stroke-dasharray="2,2" opacity="0.52"/>')
        parts.append(f'<polygon points="{lx:.1f},{ly-sz:.1f} {lx+sz:.1f},{ly:.1f} {lx:.1f},{ly+sz:.1f} {lx-sz:.1f},{ly:.1f}" fill="{palette["bg_center"]}" stroke="{palette["water"]}" stroke-width="{1.4*sc:.2f}"/>')
        parts.append(f'<text x="{lx+10*sc:.1f}" y="{ly+4*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(8,int(9.5*sc))}" font-weight="700" fill="{palette["water"]}">◈ {l_name}</text>')

    l4_xy = (cx + math.cos(math.pi / 3.0) * base_r * 0.86, cy + math.sin(math.pi / 3.0) * base_r * 0.86)
    l1_xy = (cx + base_r * 0.56, cy)
    l5_xy = (cx + math.cos(-math.pi / 3.0) * base_r * 0.86, cy + math.sin(-math.pi / 3.0) * base_r * 0.86)
    parts.append(f'<polyline class="flow-stream" points="{l4_xy[0]:.1f},{l4_xy[1]:.1f} {l1_xy[0]:.1f},{l1_xy[1]:.1f} {l5_xy[0]:.1f},{l5_xy[1]:.1f}" fill="none" stroke="{palette["accent"]}" stroke-width="{1.0*sc:.2f}" stroke-dasharray="2,4" opacity="0.68"/>')

    transfers = [(0.24, 0.72, 0.35), (0.45, 1.0, 2.45), (0.24, 1.18, 4.10)]
    for t_idx, (m1, m2, rot_t) in enumerate(transfers, start=1):
        r1_t, r2_t = base_r * m1, base_r * m2
        a_t = (r1_t + r2_t) * 0.5
        e_t = (r2_t - r1_t) / (r2_t + r1_t)
        b_t = a_t * math.sqrt(1.0 - e_t * e_t)
        dv_kms = round(math.sqrt(1.0 / m1) * (math.sqrt(2 * m2 / (m1 + m2)) - 1.0) * 29.78, 2)
        h_pts = []
        for k in range(41):
            E_h = (k / 40.0) * math.pi
            ox = a_t * (math.cos(E_h) - e_t)
            oy = b_t * math.sin(E_h)
            h_pts.append((cx + ox * math.cos(rot_t) - oy * math.sin(rot_t), cy + ox * math.sin(rot_t) + oy * math.cos(rot_t)))
        parts.append(f'  <polyline class="flow-stream" points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in h_pts)}" fill="none" stroke="{palette["water"]}" stroke-width="{1.25*sc:.2f}" stroke-dasharray="5,3" opacity="0.78"/>')
        mid_h = h_pts[20]
        parts.append(f'  <text x="{mid_h[0]+8*sc:.1f}" y="{mid_h[1]:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.5*sc))}" font-weight="700" fill="{palette["water"]}">HOHMANN-0{t_idx} Δv={dv_kms} km/s</text>')

    parts.append("</g>")

    pw, ph = int(345 * sc), int(106 * sc)
    px0, py0 = margin + int(22 * sc), margin + int(22 * sc)
    widget = build_hud_bars(
        px0, py0, pw, ph, sc, palette, sector_outputs,
        f"SOLAR FLUX &amp; Δv TELEMETRY // {station_name}",
        "OUTPUT: 3.84e26 W // O'NEILL SUB-RINGS"
    )

    parts.extend(svg_footer_hud(
        W, H, sc, margin, palette, seed, "MEGASTRUCTURE",
        f"STATION // {station_name}  (TYPE-II)",
        "24 HABITAT SECTORS  //  L1-L5 ROCHE RELAYS",
        "SCALE 1:1,000,000,000", widget
    ))
    with open(out_svg, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))


def render_mode_quantum(W, H, seed, palette, out_svg):
    rng = random.Random(seed)
    sc = min(W / 2560.0, H / 1440.0)
    margin = int(64 * sc)
    cx, cy = W * 0.50, H * 0.50
    max_r = min(W, H) * 0.43
    run_id = f"COLLIDER-{rng.randint(100, 999)}"
    parts = svg_header_and_frame(W, H, sc, margin, palette)
    parts.append('<g id="sim-stage" clip-path="url(#mapBounds)">')

    det_layers = [
        (0.14, "VTX", False), (0.28, "TRK", False), (0.46, "ECAL", True),
        (0.68, "HCAL", True), (0.86, "SOLENOID 4T", False), (1.0, "MUON", True)
    ]
    for mult, d_lbl, is_cal in det_layers:
        r = max_r * mult
        parts.append(
            f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="none" '
            f'stroke="{palette["accent"] if is_cal else palette["grid"]}" '
            f'stroke-width="{(1.55 if is_cal else 0.85)*sc:.2f}" '
            f'stroke-dasharray="{"" if is_cal else "4,4"}" opacity="{0.60 if is_cal else 0.42}"/>'
        )
        parts.append(f'  <text x="{cx + r*0.707 + 6*sc:.1f}" y="{cy - r*0.707:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.0*sc))}" fill="{palette["secondary"]}" opacity="0.72">{d_lbl}</text>')

    step_b = int(95 * sc)
    b_crosses = []
    for bx in range(int(cx - max_r), int(cx + max_r), step_b):
        for by in range(int(cy - max_r), int(cy + max_r), step_b):
            if math.hypot(bx - cx, by - cy) < max_r * 0.92:
                b_crosses.append(f"M {bx-3*sc:.1f},{by-3*sc:.1f} L {bx+3*sc:.1f},{by+3*sc:.1f} M {bx-3*sc:.1f},{by+3*sc:.1f} L {bx+3*sc:.1f},{by-3*sc:.1f}")
    if b_crosses:
        parts.append(f'  <path d="{" ".join(b_crosses)}" fill="none" stroke="{palette["grid"]}" stroke-width="{0.7*sc:.2f}" opacity="0.45"/>')

    parts.append(f'  <line x1="{margin}" y1="{cy:.1f}" x2="{W - margin}" y2="{cy:.1f}" stroke="{palette["accent"]}" stroke-width="{1.8*sc:.2f}" opacity="0.78"/>')
    parts.append(f'  <line class="traffic-flow" x1="{margin}" y1="{cy:.1f}" x2="{W - margin}" y2="{cy:.1f}" stroke="{palette["water"]}" stroke-width="{2.6*sc:.2f}" stroke-dasharray="10,60" opacity="0.9"/>')

    inv_mass_bins = [0] * 16
    track_count = 0
    pair_vertices = 0

    for _ in range(56):
        ang = rng.uniform(0, math.pi * 2)
        charge = rng.choice([-1.0, 1.0])
        momentum = rng.uniform(3.5, 135.0)
        inv_mass_bins[min(15, int(momentum / 8.8))] += 1

        px_t, py_t = cx, cy
        t_pts = [(px_t, py_t)]
        step_len = 5.2 * sc
        p_curr = momentum

        for s in range(145):
            p_curr = max(0.8, p_curr - 0.14)
            omega_step = charge * (0.34 / p_curr)
            ang += omega_step
            px_t += math.cos(ang) * step_len
            py_t += math.sin(ang) * step_len
            if math.hypot(px_t - cx, py_t - cy) > max_r * 1.03:
                break
            t_pts.append((px_t, py_t))

            if s == 28 and rng.random() < 0.25:
                pair_vertices += 1
                parts.append(f'  <circle class="pulse-node" cx="{px_t:.1f}" cy="{py_t:.1f}" r="{3.6*sc:.1f}" fill="{palette["accent"]}"/>')
                for sub_q in (-1.0, 1.0):
                    s_ang = ang + sub_q * 0.22
                    sx_p, sy_p = px_t, py_t
                    sp_mom = p_curr * 0.45
                    s_pts = [(sx_p, sy_p)]
                    for _ in range(45):
                        sp_mom = max(0.6, sp_mom - 0.16)
                        s_ang += sub_q * (0.38 / sp_mom)
                        sx_p += math.cos(s_ang) * step_len * 0.85
                        sy_p += math.sin(s_ang) * step_len * 0.85
                        if math.hypot(sx_p - cx, sy_p - cy) > max_r * 1.02:
                            break
                        s_pts.append((sx_p, sy_p))
                    if len(s_pts) >= 5:
                        parts.append(f'  <path d="{catmull_rom_svg(s_pts[::2])}" fill="none" stroke="{palette["water"]}" stroke-width="{0.95*sc:.2f}" opacity="0.72"/>')

        if len(t_pts) >= 6:
            track_count += 1
            is_jet = momentum > 95.0
            col = palette["accent"] if is_jet else (palette["water"] if charge > 0 else palette["secondary"])
            sw = (1.65 if is_jet else 0.95) * sc
            d_tr = catmull_rom_svg(t_pts[::2])
            parts.append(f'  <path d="{d_tr}" fill="none" stroke="{col}" stroke-width="{sw:.2f}" opacity="0.78"/>')
            if is_jet:
                parts.append(f'  <path class="traffic-flow" d="{d_tr}" fill="none" stroke="{palette["text"]}" stroke-width="{sw*1.2:.2f}" stroke-dasharray="6,48" opacity="0.85"/>')

            if is_jet and len(t_pts) > 16:
                ep = t_pts[-1]
                c_ang = math.atan2(ep[1] - t_pts[-4][1], ep[0] - t_pts[-4][0])
                cone_l = 32 * sc
                parts.append(f'  <line x1="{ep[0]:.1f}" y1="{ep[1]:.1f}" x2="{ep[0]+math.cos(c_ang-0.38)*cone_l:.1f}" y2="{ep[1]+math.sin(c_ang-0.38)*cone_l:.1f}" stroke="{palette["accent"]}" stroke-width="{1.0*sc:.2f}"/>')
                parts.append(f'  <line x1="{ep[0]:.1f}" y1="{ep[1]:.1f}" x2="{ep[0]+math.cos(c_ang+0.38)*cone_l:.1f}" y2="{ep[1]+math.sin(c_ang+0.38)*cone_l:.1f}" stroke="{palette["accent"]}" stroke-width="{1.0*sc:.2f}"/>')
                parts.append(f'  <text x="{ep[0]+10*sc:.1f}" y="{ep[1]+4*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(8,int(9.2*sc))}" font-weight="700" fill="{palette["text"]}">pT={momentum:.1f} GeV</text>')

    parts.append(f'  <circle class="pulse-node" cx="{cx:.1f}" cy="{cy:.1f}" r="{12*sc:.1f}" fill="{palette["accent"]}" opacity="0.35"/>')
    parts.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{5*sc:.1f}" fill="{palette["accent"]}"/>')
    parts.append("</g>")

    pw, ph = int(345 * sc), int(106 * sc)
    px0, py0 = margin + int(22 * sc), margin + int(22 * sc)
    widget = build_hud_bars(
        px0, py0, pw, ph, sc, palette, inv_mass_bins,
        f"INVARIANT MASS SPECTRUM // {run_id}",
        f"TRACKS: {track_count} // PAIR VERTICES: {pair_vertices} // B=4.0T"
    )

    parts.extend(svg_footer_hud(
        W, H, sc, margin, palette, seed, "BUBBLE-CHAMBER",
        f"COLLISION // {run_id}  (√s = 13.6 TeV)",
        "BETHE-BLOCH SPIRALS  //  CHERENKOV CONES",
        "DETECTOR SCALE 1:25", widget
    ))
    with open(out_svg, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))


def render_mode_mycelium(W, H, seed, palette, out_svg):
    rng = random.Random(seed)
    sc = min(W / 2560.0, H / 1440.0)
    margin = int(64 * sc)
    specimen = f"MYC-{generate_name(rng, 2)}"
    parts = svg_header_and_frame(W, H, sc, margin, palette)
    parts.append('<g id="sim-stage" clip-path="url(#mapBounds)">')

    attractors = [[rng.uniform(margin + 75 * sc, W - margin - 75 * sc), rng.uniform(margin + 125 * sc, H - margin - 105 * sc), True] for _ in range(950)]
    nodes, root_indices = [], []
    for r_i in range(4):
        rx = W * (0.24 + r_i * 0.17) + rng.uniform(-30, 30) * sc
        ry = H * rng.uniform(0.38, 0.62)
        idx = len(nodes)
        nodes.append([rx, ry, -1, [], 1.0])
        root_indices.append(idx)

    influence_r, kill_r, step_d = 165.0 * sc, 22.0 * sc, 15.0 * sc
    for _ in range(85):
        pulls = {}
        active_any = False
        for att in attractors:
            if not att[2]:
                continue
            active_any = True
            best_i = -1
            best_d2 = influence_r * influence_r
            for ni, nd in enumerate(nodes):
                dx, dy = att[0] - nd[0], att[1] - nd[1]
                d2 = dx * dx + dy * dy
                if d2 < kill_r * kill_r:
                    att[2] = False
                    best_i = -1
                    break
                if d2 < best_d2:
                    best_d2 = d2
                    best_i = ni
            if best_i >= 0:
                dx, dy = att[0] - nodes[best_i][0], att[1] - nodes[best_i][1]
                dist = math.sqrt(best_d2) + 1e-6
                acc = pulls.setdefault(best_i, [0.0, 0.0, 0])
                acc[0] += dx / dist
                acc[1] += dy / dist
                acc[2] += 1
        if not active_any or not pulls:
            break
        for ni, (pdx, pdy, _) in pulls.items():
            plen = math.hypot(pdx, pdy)
            if plen < 1e-6:
                continue
            nx_n = nodes[ni][0] + (pdx / plen) * step_d
            ny_n = nodes[ni][1] + (pdy / plen) * step_d
            if margin + 40 * sc < nx_n < W - margin - 40 * sc and margin + 40 * sc < ny_n < H - margin - 40 * sc:
                new_idx = len(nodes)
                nodes.append([nx_n, ny_n, ni, [], 1.0])
                nodes[ni][3].append(new_idx)

    radius_bins = [0] * 10
    for ni in range(len(nodes) - 1, -1, -1):
        ch_list = nodes[ni][3]
        if ch_list:
            sum_r3 = sum(nodes[c][4] ** 3 for c in ch_list)
            nodes[ni][4] = (sum_r3 ** (1.0 / 3.0))
        b_idx = min(9, int(nodes[ni][4] * 1.4))
        radius_bins[b_idx] += 1

    sample_cells = [(nodes[i][0], nodes[i][1]) for i in range(0, len(nodes), max(1, len(nodes) // 45))]
    voronoi_segs = []
    for x1, y1 in sample_cells:
        nbrs = sorted(sample_cells, key=lambda p: (p[0] - x1)**2 + (p[1] - y1)**2)[1:5]
        for x2, y2 in nbrs:
            mx, my = (x1 + x2) * 0.5, (y1 + y2) * 0.5
            dx, dy = -(y2 - y1) * 0.32, (x2 - x1) * 0.32
            voronoi_segs.append(f"M {mx-dx:.1f},{my-dy:.1f} L {mx+dx:.1f},{my+dy:.1f}")
    if voronoi_segs:
        parts.append(f'  <path d="{" ".join(voronoi_segs)}" fill="none" stroke="{palette["contour_minor"]}" stroke-width="{0.7*sc:.2f}" opacity="0.28"/>')

    synapse_count = 0
    for ni, (x, y, p_idx, ch_list, rad) in enumerate(nodes):
        if p_idx >= 0:
            px, py = nodes[p_idx][0], nodes[p_idx][1]
            sw = min(5.5 * sc, (0.65 + rad * 0.42) * sc)
            col = palette["accent"] if rad > 3.2 else (palette["water"] if rad > 1.8 else palette["secondary"])
            op = min(0.88, 0.40 + rad * 0.09)
            parts.append(f'  <line x1="{px:.1f}" y1="{py:.1f}" x2="{x:.1f}" y2="{y:.1f}" stroke="{col}" stroke-width="{sw:.2f}" stroke-linecap="round" opacity="{op:.2f}"/>')
        if not ch_list:
            synapse_count += 1
            if synapse_count % 3 == 0:
                parts.append(f'  <circle class="pulse-node" cx="{x:.1f}" cy="{y:.1f}" r="{2.4*sc:.1f}" fill="{palette["water"]}" opacity="0.80"/>')

    for idx_r, r_idx in enumerate(root_indices, start=1):
        rx, ry, _, _, r_rad = nodes[r_idx]
        parts.append(f'  <circle class="pulse-node" cx="{rx:.1f}" cy="{ry:.1f}" r="{11*sc:.1f}" fill="{palette["bg_center"]}" stroke="{palette["accent"]}" stroke-width="{1.8*sc:.2f}"/>')
        parts.append(f'  <text x="{rx+15*sc:.1f}" y="{ry+4*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(8,int(9.5*sc))}" font-weight="700" fill="{palette["text"]}">◉ SOMA-0{idx_r} (r={r_rad:.2f})</text>')

    parts.append("</g>")

    pw, ph = int(345 * sc), int(106 * sc)
    px0, py0 = margin + int(22 * sc), margin + int(22 * sc)
    widget = build_hud_bars(
        px0, py0, pw, ph, sc, palette, radius_bins,
        f"MURRAY'S LAW r³ // {specimen}",
        f"NODES: {len(nodes)} // SYNAPSES: {synapse_count} // RUNIONS"
    )

    parts.extend(svg_footer_hud(
        W, H, sc, margin, palette, seed, "MORPHOGENESIS",
        f"SPECIMEN // {specimen}  (4 SOMATA)",
        f"SPACE COLONIZATION  //  {len(nodes)} SEGMENTS",
        "MURRAY LAW r_p³ = Σ r_c³", widget
    ))
    with open(out_svg, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))


def render_mode_gravity(W, H, seed, palette, out_svg):
    rng = random.Random(seed)
    sc = min(W / 2560.0, H / 1440.0)
    margin = int(64 * sc)
    cx, cy = W * 0.50, H * 0.50
    choreo_id = f"NBODY-{generate_name(rng, 2)}"
    parts = svg_header_and_frame(W, H, sc, margin, palette)
    parts.append('<g id="sim-stage" clip-path="url(#mapBounds)">')

    bodies = [
        {"x": -0.34, "y": -0.08, "vx": 0.14,  "vy": -0.46, "m": 1.35},
        {"x":  0.34, "y":  0.08, "vx": -0.14, "vy":  0.46, "m": 1.35},
        {"x":  0.00, "y":  0.00, "vx": 0.00,  "vy":  0.00, "m": 1.15},
        {"x": -0.18, "y":  0.32, "vx": 0.52,  "vy":  0.18, "m": 0.25},
        {"x":  0.22, "y": -0.30, "vx": -0.48, "vy": -0.22, "m": 0.25},
    ]
    ang_p = rng.uniform(0, math.pi * 2)
    bodies[0]["vx"] += math.cos(ang_p) * 0.08
    bodies[1]["vx"] -= math.cos(ang_p) * 0.08
    bodies[2]["vy"] += math.sin(ang_p) * 0.12

    tot_m = sum(b["m"] for b in bodies)
    com_vx = sum(b["m"] * b["vx"] for b in bodies) / tot_m
    com_vy = sum(b["m"] * b["vy"] for b in bodies) / tot_m
    for b in bodies:
        b["vx"] -= com_vx
        b["vy"] -= com_vy

    rnx, rny = 120, 72
    pot_grid = []
    for j in range(rny + 1):
        row = []
        gy = ((j / rny) - 0.5) * 2.2
        for i in range(rnx + 1):
            gx = ((i / rnx) - 0.5) * 3.6
            phi = 0.0
            for b in bodies[:3]:
                dist = math.hypot(gx - b["x"], gy - b["y"]) + 0.08
                phi -= b["m"] / dist
            phi -= 0.18 * (gx * gx + gy * gy)
            row.append(phi)
        pot_grid.append(row)

    parts.append('<g id="layer-contours">')
    for p_lv in (-5.2, -4.3, -3.6, -3.1, -2.7, -2.35):
        p_chains = chain_segments(marching_squares(pot_grid, W, H, p_lv))
        d_chunks = [f"M {' L '.join(f'{p[0]:.1f},{p[1]:.1f}' for p in c)}" for c in p_chains]
        if d_chunks:
            parts.append(f'  <path d="{" ".join(d_chunks)}" fill="none" stroke="{palette["grid"]}" stroke-width="{0.85*sc:.2f}" stroke-dasharray="4,4" opacity="0.48"/>')
    parts.append('</g>')

    G_const, soft2, dt = 0.24, 0.018, 0.016
    trajectories = [[] for _ in bodies]
    kinetic_history = []
    scale_x, scale_y = W * 0.36, H * 0.38

    def accelerations(state):
        accs = []
        for i, (xi, yi, _, _) in enumerate(state):
            ax, ay = 0.0, 0.0
            for j, (xj, yj, _, _) in enumerate(state):
                if i == j:
                    continue
                dx, dy = xj - xi, yj - yi
                r2 = dx * dx + dy * dy + soft2
                inv_r3 = G_const * bodies[j]["m"] / (r2 * math.sqrt(r2))
                ax += dx * inv_r3
                ay += dy * inv_r3
            accs.append((ax, ay))
        return accs

    state = [(b["x"], b["y"], b["vx"], b["vy"]) for b in bodies]
    for step in range(520):
        a1 = accelerations(state)
        s2 = [(x + 0.5 * dt * vx, y + 0.5 * dt * vy, vx + 0.5 * dt * ax, vy + 0.5 * dt * ay) for (x, y, vx, vy), (ax, ay) in zip(state, a1)]
        a2 = accelerations(s2)
        s3 = [(x + 0.5 * dt * vx, y + 0.5 * dt * vy, vx + 0.5 * dt * ax, vy + 0.5 * dt * ay) for (x, y, vx, vy), (ax, ay) in zip(state, a2)]
        a3 = accelerations(s3)
        s4 = [(x + dt * vx, y + dt * vy, vx + dt * ax, vy + dt * ay) for (x, y, vx, vy), (ax, ay) in zip(state, a3)]
        a4 = accelerations(s4)

        new_state = []
        ke = 0.0
        for idx_b, (x, y, vx, vy) in enumerate(state):
            nvx = vx + (dt / 6.0) * (a1[idx_b][0] + 2 * a2[idx_b][0] + 2 * a3[idx_b][0] + a4[idx_b][0])
            nvy = vy + (dt / 6.0) * (a1[idx_b][1] + 2 * a2[idx_b][1] + 2 * a3[idx_b][1] + a4[idx_b][1])
            nx_b = x + (dt / 6.0) * (vx + 2 * s2[idx_b][2] + 2 * s3[idx_b][2] + s4[idx_b][2])
            ny_b = y + (dt / 6.0) * (vy + 2 * s2[idx_b][3] + 2 * s3[idx_b][3] + s4[idx_b][3])
            new_state.append((nx_b, ny_b, nvx, nvy))
            ke += 0.5 * bodies[idx_b]["m"] * (nvx * nvx + nvy * nvy)
            if step % 2 == 0:
                trajectories[idx_b].append((cx + nx_b * scale_x, cy + ny_b * scale_y))
        state = new_state
        if step % 12 == 0:
            kinetic_history.append(ke)

    t_colors = [palette["accent"], palette["water"], palette["secondary"], palette["contour_major"], palette["text"]]
    for idx_b, tr_pts in enumerate(trajectories):
        col = t_colors[idx_b % len(t_colors)]
        sw = (1.75 if idx_b < 3 else 0.95) * sc
        d_tr = catmull_rom_svg(tr_pts)
        parts.append(f'  <path d="{d_tr}" fill="none" stroke="{col}" stroke-width="{sw:.2f}" opacity="0.80"/>')
        parts.append(f'  <path class="traffic-flow" d="{d_tr}" fill="none" stroke="{palette["text"]}" stroke-width="{sw*1.1:.2f}" stroke-dasharray="5,55" opacity="0.72"/>')
        ex, ey = tr_pts[-1]
        r_body = (8.5 if idx_b < 3 else 4.5) * sc
        parts.append(f'  <circle class="pulse-node" cx="{ex:.1f}" cy="{ey:.1f}" r="{r_body*1.9:.1f}" fill="{col}" opacity="0.22"/>')
        parts.append(f'  <circle cx="{ex:.1f}" cy="{ey:.1f}" r="{r_body:.1f}" fill="{col}"/>')
        if margin + 80 * sc < ex < W - margin - 180 * sc and margin + 120 * sc < ey < H - margin - 110 * sc:
            parts.append(f'  <text x="{ex+13*sc:.1f}" y="{ey+4*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(8,int(9.5*sc))}" font-weight="700" fill="{palette["text"]}">MASS-0{idx_b+1} ({bodies[idx_b]["m"]:.2f} M☉)</text>')

    parts.append("</g>")

    pw, ph = int(345 * sc), int(106 * sc)
    px0, py0 = margin + int(22 * sc), margin + int(22 * sc)
    widget = build_hud_curve(
        px0, py0, pw, ph, sc, palette,
        [(kinetic_history, palette["accent"], 1.45)],
        f"KINETIC ENERGY FLUX // {choreo_id}",
        "RK4 INTEGRATOR (520 STEPS) // ROCHE LOBE"
    )

    parts.extend(svg_footer_hud(
        W, H, sc, margin, palette, seed, "N-BODY-RK4",
        f"CHOREOGRAPHY // {choreo_id}  (5 BODIES)",
        "4TH-ORDER RUNGE-KUTTA  //  EQUIPOTENTIAL",
        "GRAVITATIONAL BRAID", widget
    ))
    with open(out_svg, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))


def render_mode_chrono(W, H, seed, palette, out_svg):
    rng = random.Random(seed)
    sc = min(W / 2560.0, H / 1440.0)
    margin = int(64 * sc)
    cx, cy = W * 0.50, H * 0.50
    max_r = min(W, H) * 0.43
    caliber_name = f"CAL-{rng.randint(1800, 9999)}-TOURBILLON"
    parts = svg_header_and_frame(W, H, sc, margin, palette)
    parts.append('<g id="sim-stage" clip-path="url(#mapBounds)">')

    for mult, is_acc in [(1.0, True), (0.93, False), (0.76, False), (0.58, True)]:
        r = max_r * mult
        parts.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="none" stroke="{palette["accent"] if is_acc else palette["grid"]}" stroke-width="{(1.4 if is_acc else 0.85)*sc:.2f}"/>')

    for deg in range(0, 360, 3):
        rad = math.radians(deg)
        r1 = max_r * 0.93
        r2 = max_r * (1.0 if deg % 15 == 0 else 0.965)
        parts.append(f'  <line x1="{cx+math.cos(rad)*r1:.1f}" y1="{cy+math.sin(rad)*r1:.1f}" x2="{cx+math.cos(rad)*r2:.1f}" y2="{cy+math.sin(rad)*r2:.1f}" stroke="{palette["text"]}" stroke-width="{(1.1 if deg%15==0 else 0.6)*sc:.2f}" opacity="0.60"/>')

    m_mod = (max_r * 0.82) / 52.0
    gears = [
        (cx, cy, 52 * m_mod * 0.5, 52, 6, palette["accent"], 0.05, 90),
        (cx - 40 * m_mod, cy - 16 * m_mod, 28 * m_mod * 0.5, 28, 5, palette["contour_major"], 0.22, -48),
        (cx + 41 * m_mod, cy + 16 * m_mod, 30 * m_mod * 0.5, 30, 5, palette["contour_major"], 0.14, -52),
        (cx - 35 * m_mod, cy + 26 * m_mod, 24 * m_mod * 0.5, 24, 4, palette["water"], 0.30, 40),
        (cx + 34 * m_mod, cy - 26 * m_mod, 22 * m_mod * 0.5, 22, 4, palette["water"], 0.18, 36),
        (cx, cy - 42 * m_mod, 18 * m_mod * 0.5, 18, 3, palette["accent"], 0.25, -24),
        (cx, cy + 42 * m_mod, 18 * m_mod * 0.5, 18, 3, palette["accent"], 0.08, -24),
    ]
    for gx, gy, gr, gt, gs, gcol, gph, per in gears:
        parts.append(build_involute_gear_svg(gx, gy, gr, gt, gs, gcol, gcol, 1.15 * sc, gph, per))

    eot_x, eot_y = cx, cy + 42 * m_mod
    cam_pts = []
    for k in range(51):
        a = (k / 48.0) * math.pi * 2
        rc = (14.0 + 4.5 * math.sin(2 * a) + 2.2 * math.cos(a)) * sc
        cam_pts.append(f"{eot_x + math.cos(a)*rc:.1f},{eot_y + math.sin(a)*rc:.1f}")
    parts.append(f'  <polygon points="{" ".join(cam_pts)}" fill="{palette["accent"]}" fill-opacity="0.22" stroke="{palette["accent"]}" stroke-width="{1.1*sc:.2f}"/>')

    bx_h, by_h = cx, cy - 42 * m_mod
    hs_pts = []
    for k in range(95):
        u = k / 94.0
        ang_h = u * math.pi * 8.0
        r_h = (3.0 + u * 26.0) * sc
        hs_pts.append(f"{bx_h + math.cos(ang_h)*r_h:.1f},{by_h + math.sin(ang_h)*r_h:.1f}")
    parts.append(f'  <polyline points="{" ".join(hs_pts)}" fill="none" stroke="{palette["water"]}" stroke-width="{0.95*sc:.2f}" opacity="0.86"/>')

    parts.append(f'  <line x1="{bx_h - 14*sc:.1f}" y1="{by_h + 24*sc:.1f}" x2="{bx_h + 14*sc:.1f}" y2="{by_h + 24*sc:.1f}" stroke="{palette["accent"]}" stroke-width="{1.6*sc:.2f}"/>')
    parts.append(f'  <line x1="{bx_h:.1f}" y1="{by_h + 24*sc:.1f}" x2="{bx_h:.1f}" y2="{by_h + 38*sc:.1f}" stroke="{palette["accent"]}" stroke-width="{1.6*sc:.2f}"/>')

    parts.append(f'  <line x1="{cx - max_r*0.72:.1f}" y1="{cy:.1f}" x2="{cx + max_r*0.72:.1f}" y2="{cy:.1f}" stroke="{palette["secondary"]}" stroke-width="{2.2*sc:.2f}" opacity="0.68"/>')
    for gx, gy, *_ in gears:
        parts.append(f'  <circle cx="{gx:.1f}" cy="{gy:.1f}" r="{4.2*sc:.1f}" fill="{palette["accent"]}"/>')

    parts.append("</g>")

    torque_curve = [100.0 - 18.0 * ((k / 35.0) ** 1.8) - 2.5 * math.sin(k * 0.6) for k in range(36)]
    pw, ph = int(345 * sc), int(106 * sc)
    px0, py0 = margin + int(22 * sc), margin + int(22 * sc)
    widget = build_hud_curve(
        px0, py0, pw, ph, sc, palette,
        [(torque_curve, palette["accent"], 1.45)],
        f"MAINSPRING TORQUE // {caliber_name}",
        "28,800 VPH (4 HZ) // INVOLUTE 20° PA"
    )

    parts.extend(svg_footer_hud(
        W, H, sc, margin, palette, seed, "HOROLOGY-INVOLUTE",
        f"MOVEMENT // {caliber_name}",
        "7 INVOLUTE GEARS  //  SWISS LEVER + EOT CAM",
        "SCALE 10:1", widget
    ))
    with open(out_svg, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))


def render_mode_seismo(W, H, seed, palette, out_svg):
    rng = random.Random(seed)
    sc = min(W / 2560.0, H / 1440.0)
    margin = int(64 * sc)
    fault_name = f"FAULT-{generate_name(rng, 2)}"
    mag_mw = round(rng.uniform(6.6, 8.9), 1)
    parts = svg_header_and_frame(W, H, sc, margin, palette)
    parts.append('<g id="sim-stage" clip-path="url(#mapBounds)">')

    fault_x_top = W * rng.uniform(0.42, 0.58)
    fault_slip = rng.uniform(-75, 75) * sc
    fault_pts = []
    for k in range(15):
        t = k / 14.0
        fy = margin + t * (H - 2 * margin)
        fx = fault_x_top + (t - 0.5) * (220 * sc) + math.sin(t * 9.0) * (14 * sc)
        fault_pts.append((fx, fy))

    for sp_i in (-1, 1):
        splay_pts = [(fault_pts[7][0], fault_pts[7][1]),
                     (fault_pts[7][0] + sp_i * 140 * sc, fault_pts[7][1] - 110 * sc),
                     (fault_pts[7][0] + sp_i * 290 * sc, fault_pts[7][1] - 210 * sc)]
        parts.append(f'  <path d="{catmull_rom_svg(splay_pts)}" fill="none" stroke="{palette["secondary"]}" stroke-width="{1.35*sc:.2f}" stroke-dasharray="6,3" opacity="0.68"/>')

    parts.append('<g id="layer-contours">')
    strata_count = 9
    for st_i in range(strata_count):
        base_y = margin + ((st_i + 1) / (strata_count + 1)) * (H - 2 * margin)
        left_pts, right_pts = [], []
        for k in range(30):
            u = k / 29.0
            sx = margin + u * (W - 2 * margin)
            f_idx = min(14, max(0, int(((base_y - margin) / (H - 2 * margin)) * 14)))
            fx_here = fault_pts[f_idx][0]
            fold = math.sin(u * 10.0 + st_i * 0.7) * (24 * sc) + math.cos(u * 22.0) * (8 * sc)
            if sx < fx_here:
                left_pts.append((sx, base_y + fold - fault_slip * 0.5))
            else:
                right_pts.append((sx, base_y + fold + fault_slip * 0.5))

        col = palette["accent"] if st_i in (3, 6) else palette["contour_major"]
        sw = (1.6 if st_i in (3, 6) else 1.1) * sc
        if len(left_pts) >= 2:
            parts.append(f'  <path d="{catmull_rom_svg(left_pts)}" fill="none" stroke="{col}" stroke-width="{sw:.2f}" opacity="0.68"/>')
        if len(right_pts) >= 2:
            parts.append(f'  <path d="{catmull_rom_svg(right_pts)}" fill="none" stroke="{col}" stroke-width="{sw:.2f}" opacity="0.68"/>')
    parts.append('</g>')

    parts.append(f'  <path d="{catmull_rom_svg(fault_pts)}" fill="none" stroke="{palette["accent"]}" stroke-width="{2.8*sc:.2f}" opacity="0.88"/>')

    hypo_idx = rng.randint(5, 10)
    hx, hy = fault_pts[hypo_idx]
    for w_i in range(1, 13):
        r_wave = w_i * 56 * sc
        is_p_wave = (w_i % 2 == 0)
        parts.append(
            f'  <circle class="pulse-node" cx="{hx:.1f}" cy="{hy:.1f}" r="{r_wave:.1f}" fill="none" '
            f'stroke="{palette["water"] if is_p_wave else palette["accent"]}" '
            f'stroke-width="{(1.25 if is_p_wave else 0.9)*sc:.2f}" '
            f'stroke-dasharray="{"" if is_p_wave else "6,5"}" opacity="{max(0.15, 0.72 - w_i*0.045):.2f}"/>'
        )

    for st_k in range(6):
        sx_st = margin + (W - 2 * margin) * (0.12 + st_k * 0.152)
        sy_st = margin + 45 * sc
        mid_x = (hx + sx_st) * 0.5 + (sx_st - hx) * 0.14
        mid_y = (hy + sy_st) * 0.5
        parts.append(f'  <polyline class="flow-stream" points="{hx:.1f},{hy:.1f} {mid_x:.1f},{mid_y:.1f} {sx_st:.1f},{sy_st:.1f}" fill="none" stroke="{palette["water"]}" stroke-width="{0.85*sc:.2f}" stroke-dasharray="3,4" opacity="0.55"/>')
        parts.append(f'  <polygon points="{sx_st:.1f},{sy_st-7*sc:.1f} {sx_st-6*sc:.1f},{sy_st+5*sc:.1f} {sx_st+6*sc:.1f},{sy_st+5*sc:.1f}" fill="{palette["water"]}"/>')
        parts.append(f'  <text x="{sx_st:.1f}" y="{sy_st-11*sc:.1f}" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.5*sc))}" fill="{palette["text"]}">STN-0{st_k+1}</text>')

    parts.append(f'  <circle class="pulse-node" cx="{hx:.1f}" cy="{hy:.1f}" r="{14*sc:.1f}" fill="{palette["accent"]}" opacity="0.30"/>')
    parts.append(f'  <circle cx="{hx:.1f}" cy="{hy:.1f}" r="{5.5*sc:.1f}" fill="{palette["accent"]}"/>')
    parts.append(f'  <text x="{hx + 16*sc:.1f}" y="{hy - 4*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(9,int(11*sc))}" font-weight="700" fill="{palette["text"]}">◎ HYPOCENTER // Mw {mag_mw}</text>')
    parts.append(f'  <text x="{hx + 16*sc:.1f}" y="{hy + 10*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.5*sc))}" fill="{palette["accent"]}">DEPTH {rng.randint(14, 48)} KM // SLIP {abs(int(fault_slip/sc))}M</text>')

    parts.append("</g>")

    s_z, s_n, s_e = [], [], []
    for s in range(95):
        u = s / 94.0
        env_p = math.exp(-((u - 0.30) / 0.06)**2) * 0.55
        env_s = math.exp(-((u - 0.60) / 0.12)**2) * 1.00
        s_z.append(math.sin(u * 105.0) * (env_p + env_s) + rng.uniform(-0.04, 0.04))
        s_n.append(math.cos(u * 92.0) * (env_p * 0.6 + env_s * 0.85) * 0.55 + 0.35)
        s_e.append(math.sin(u * 84.0) * (env_p * 0.5 + env_s * 0.80) * 0.55 - 0.35)

    pw, ph = int(345 * sc), int(106 * sc)
    px0, py0 = margin + int(22 * sc), margin + int(22 * sc)
    widget = build_hud_curve(
        px0, py0, pw, ph, sc, palette,
        [(s_z, palette["accent"], 1.25), (s_n, palette["water"], 0.85), (s_e, palette["secondary"], 0.85)],
        f"3-AXIS SEISMOGRAPH // {fault_name}",
        "P-WAVE 6.4 KM/S // S-WAVE 3.6 KM/S", fill_first=False
    )

    parts.extend(svg_footer_hud(
        W, H, sc, margin, palette, seed, "SEISMO-TOMO",
        f"TECTONIC ZONE // {fault_name} (Mw {mag_mw})",
        "6 STATIONS  //  REFRACTED P/S WAVEFRONTS",
        "CROSS-SECTION 1:50,000", widget
    ))
    with open(out_svg, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))


def render_mode_cybernet(W, H, seed, palette, out_svg):
    rng = random.Random(seed)
    sc = min(W / 2560.0, H / 1440.0)
    margin = int(64 * sc)
    net_id = f"BACKBONE-{rng.randint(10, 99)}"
    parts = svg_header_and_frame(W, H, sc, margin, palette)
    parts.append('<g id="sim-stage" clip-path="url(#mapBounds)">')

    land_masses = [
        (0.22, 0.35, 0.14, 0.18), (0.29, 0.68, 0.08, 0.18),
        (0.52, 0.32, 0.13, 0.15), (0.54, 0.62, 0.10, 0.18),
        (0.74, 0.36, 0.18, 0.17), (0.82, 0.72, 0.08, 0.10),
    ]
    for lx, ly, rx, ry in land_masses:
        pts_c = []
        for k in range(36):
            ang = (k / 36.0) * math.pi * 2
            wobble = 1.0 + 0.18 * math.sin(ang * 5.0 + seed) + 0.12 * math.cos(ang * 3.0)
            px = margin + (lx + math.cos(ang) * rx * wobble) * (W - 2 * margin)
            py = margin + (ly + math.sin(ang) * ry * wobble) * (H - 2 * margin)
            pts_c.append((px, py))
        parts.append(f'  <path d="{catmull_rom_svg(pts_c, closed=True)}" fill="{palette["contour_major"]}" fill-opacity="0.12" stroke="{palette["contour_minor"]}" stroke-width="{1.0*sc:.2f}"/>')

    for orb_i in range(6):
        phase = (orb_i / 6.0) * math.pi * 2
        g_pts = []
        for s in range(96):
            u = s / 95.0
            gx = margin + u * (W - 2 * margin)
            gy = H * 0.50 + math.sin(u * math.pi * 2.0 + phase) * (H * 0.35)
            g_pts.append((gx, gy))
        parts.append(f'  <path class="flow-stream" d="{catmull_rom_svg(g_pts)}" fill="none" stroke="{palette["water"]}" stroke-width="{0.9*sc:.2f}" stroke-dasharray="5,5" opacity="0.48"/>')
        sat_pt = g_pts[rng.randint(15, 80)]
        parts.append(f'  <rect x="{sat_pt[0]-6*sc:.1f}" y="{sat_pt[1]-3*sc:.1f}" width="{12*sc:.1f}" height="{6*sc:.1f}" fill="{palette["accent"]}"/>')
        parts.append(f'  <text x="{sat_pt[0]+10*sc:.1f}" y="{sat_pt[1]+3*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.2*sc))}" fill="{palette["water"]}">LEO-P{orb_i+1}</text>')

    hubs = []
    for _ in range(18):
        hx = rng.uniform(margin + 120 * sc, W - margin - 160 * sc)
        hy = rng.uniform(margin + 140 * sc, H - margin - 130 * sc)
        if all(math.hypot(hx - ox, hy - oy) > 145 * sc for ox, oy, _, _ in hubs):
            hubs.append((hx, hy, generate_name(rng, 2)[:6] + "-CLS", rng.uniform(4.5, 64.0)))

    link_count = 0
    for i, (x1, y1, _, _) in enumerate(hubs):
        nearest = sorted(hubs, key=lambda h: math.hypot(h[0] - x1, h[1] - y1))[1:4]
        for x2, y2, _, _ in nearest:
            link_count += 1
            mid_y_pole = -abs(x2 - x1) * 0.18 if (y1 + y2) * 0.5 < H * 0.5 else abs(x2 - x1) * 0.18
            mx = (x1 + x2) * 0.5
            my = (y1 + y2) * 0.5 + mid_y_pole
            is_trunk = (link_count % 3 == 0)
            col = palette["accent"] if is_trunk else palette["secondary"]
            sw = (1.6 if is_trunk else 0.95) * sc
            parts.append(f'  <path d="M {x1:.1f},{y1:.1f} Q {mx:.1f},{my:.1f} {x2:.1f},{y2:.1f}" fill="none" stroke="{col}" stroke-width="{sw:.2f}" opacity="0.68"/>')
            parts.append(f'  <path class="traffic-flow" d="M {x1:.1f},{y1:.1f} Q {mx:.1f},{my:.1f} {x2:.1f},{y2:.1f}" fill="none" stroke="{palette["water"]}" stroke-width="{sw*1.25:.2f}" stroke-dasharray="4,42" opacity="0.88"/>')

    for hx, hy, hname, hlat in hubs:
        parts.append(f'  <circle class="pulse-node" cx="{hx:.1f}" cy="{hy:.1f}" r="{12*sc:.1f}" fill="none" stroke="{palette["water"]}" stroke-width="{0.7*sc:.2f}" stroke-dasharray="2,2" opacity="0.55"/>')
        parts.append(f'  <circle cx="{hx:.1f}" cy="{hy:.1f}" r="{4.0*sc:.1f}" fill="{palette["accent"]}"/>')
        parts.append(f'  <text x="{hx+12*sc:.1f}" y="{hy-2*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(8,int(9.5*sc))}" font-weight="700" fill="{palette["text"]}">⬡ {hname}</text>')
        parts.append(f'  <text x="{hx+12*sc:.1f}" y="{hy+9*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.0*sc))}" fill="{palette["secondary"]}">RTT {hlat:.1f}ms // 400Tbps</text>')

    parts.append("</g>")

    spec_vals = [abs(math.sin((k + 1) * 0.45 + seed)) * 0.7 + 0.3 * math.cos(k * 0.9) for k in range(20)]
    pw, ph = int(345 * sc), int(106 * sc)
    px0, py0 = margin + int(22 * sc), margin + int(22 * sc)
    widget = build_hud_bars(
        px0, py0, pw, ph, sc, palette, spec_vals,
        f"SPECTRAL THROUGHPUT // {net_id}",
        f"CLS HUBS: {len(hubs)} // CABLES: {link_count} // 6 LEO PLANES"
    )

    parts.extend(svg_footer_hud(
        W, H, sc, margin, palette, seed, "GLOBAL-CYBERNET",
        f"TOPOLOGY // {net_id}  (TERABIT MESH)",
        f"SUBSEA TRUNKS: {link_count}  //  WALKER-DELTA LEO",
        "BGP / MPLS TELEMETRY", widget
    ))
    with open(out_svg, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))


def render_mode_biolume(W, H, seed, palette, out_svg):
    rng = random.Random(seed)
    sc = min(W / 2560.0, H / 1440.0)
    margin = int(64 * sc)

    specimen_id = f"MYC-{generate_name(rng, 2)}"
    parts = svg_header_and_frame(W, H, sc, margin, palette)
    parts.append('<g id="sim-stage" clip-path="url(#mapBounds)">')

    cells = [(rng.uniform(margin + 60 * sc, W - margin - 60 * sc),
              rng.uniform(margin + 60 * sc, H - margin - 60 * sc)) for _ in range(42)]
    for x1, y1 in cells:
        neighbors = sorted(cells, key=lambda p: (p[0] - x1)**2 + (p[1] - y1)**2)[1:5]
        for x2, y2 in neighbors:
            mx, my = (x1 + x2) * 0.5, (y1 + y2) * 0.5
            dx, dy = -(y2 - y1) * 0.35, (x2 - x1) * 0.35
            parts.append(f'  <line x1="{mx-dx:.1f}" y1="{my-dy:.1f}" x2="{mx+dx:.1f}" y2="{my+dy:.1f}" stroke="{palette["contour_minor"]}" stroke-width="{0.7*sc:.2f}" opacity="0.28"/>')

    synapses = []
    pulses = []
    depth_counts = [0] * 7

    def grow_branch(x, y, angle, length, depth, thickness):
        if depth <= 0 or not (margin + 30 * sc < x < W - margin - 30 * sc and margin + 30 * sc < y < H - margin - 30 * sc):
            return
        depth_counts[min(6, depth)] += 1
        pts = [(x, y)]
        cx_b, cy_b, cur_ang = x, y, angle
        steps = 4
        for _ in range(steps):
            cur_ang += rng.uniform(-0.28, 0.28)
            cx_b += math.cos(cur_ang) * (length / steps)
            cy_b += math.sin(cur_ang) * (length / steps)
            pts.append((cx_b, cy_b))

        col = palette["accent"] if depth >= 5 else (palette["water"] if depth >= 3 else palette["secondary"])
        op = min(0.88, 0.35 + depth * 0.08)
        parts.append(f'  <path class="flow-stream" d="{catmull_rom_svg(pts)}" fill="none" stroke="{col}" stroke-width="{thickness:.2f}" stroke-linecap="round" opacity="{op:.2f}"/>')

        if rng.random() < 0.35:
            pulses.append(pts[len(pts) // 2])
        if depth <= 2 or rng.random() < 0.22:
            synapses.append((cx_b, cy_b, depth))

        spread = rng.uniform(0.32, 0.58)
        grow_branch(cx_b, cy_b, cur_ang - spread, length * rng.uniform(0.74, 0.86), depth - 1, thickness * 0.72)
        grow_branch(cx_b, cy_b, cur_ang + spread, length * rng.uniform(0.74, 0.86), depth - 1, thickness * 0.72)
        if depth >= 4 and rng.random() < 0.35:
            grow_branch(cx_b, cy_b, cur_ang + rng.uniform(-0.15, 0.15), length * 0.68, depth - 2, thickness * 0.55)

    for trunk_i in range(5):
        tx = W * (0.22 + trunk_i * 0.14) + rng.uniform(-40, 40) * sc
        ty = H * rng.uniform(0.35, 0.65)
        parts.append(f'  <circle class="pulse-node" cx="{tx:.1f}" cy="{ty:.1f}" r="{14*sc:.1f}" fill="{palette["accent"]}" fill-opacity="0.22" stroke="{palette["accent"]}" stroke-width="{1.6*sc:.2f}"/>')
        for b_dir in range(3):
            ang0 = (b_dir / 3.0) * math.pi * 2 + rng.uniform(-0.3, 0.3)
            grow_branch(tx, ty, ang0, 155 * sc, 6, 3.4 * sc)

    for sx, sy, d_lvl in synapses[:160]:
        r_syn = (2.2 + d_lvl * 0.6) * sc
        parts.append(f'  <circle cx="{sx:.1f}" cy="{sy:.1f}" r="{r_syn:.1f}" fill="{palette["bg_center"]}" stroke="{palette["accent"]}" stroke-width="{1.1*sc:.2f}"/>')
    for px_p, py_p in pulses[:90]:
        parts.append(f'  <circle class="pulse-node" cx="{px_p:.1f}" cy="{py_p:.1f}" r="{3.2*sc:.1f}" fill="{palette["water"]}" opacity="0.85"/>')

    for idx_s, (sx, sy, _) in enumerate([s for s in synapses if s[2] >= 3][:7], start=1):
        if margin + 80 * sc < sx < W - margin - 220 * sc and margin + 130 * sc < sy < H - margin - 110 * sc:
            parts.append(f'  <text x="{sx+10*sc:.1f}" y="{sy-3*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(8,int(9.5*sc))}" font-weight="700" fill="{palette["text"]}" opacity="0.84">◉ GANGLION-0{idx_s}</text>')
            parts.append(f'  <text x="{sx+10*sc:.1f}" y="{sy+9*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.0*sc))}" fill="{palette["water"]}">FLUX {rng.randint(42,98)} Hz</text>')

    parts.append("</g>")

    pw, ph = int(345 * sc), int(106 * sc)
    px0, py0 = margin + int(22 * sc), margin + int(22 * sc)
    widget = build_hud_bars(
        px0, py0, pw, ph, sc, palette, depth_counts[1:],
        f"BRANCHING TOPOLOGY // {specimen_id}",
        f"SYNAPSES: {len(synapses)} // ACTION PULSES: {len(pulses)}"
    )

    parts.extend(svg_footer_hud(
        W, H, sc, margin, palette, seed, "BIOLUME-NET",
        f"SPECIMEN // {specimen_id}  (5 GANGLIA)",
        f"VORONOI MEMBRANES: 42  //  NODES: {len(synapses)}",
        "MAGNIFICATION 400X", widget
    ))
    with open(out_svg, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))


def render_mode_cymatics(W, H, seed, palette, out_svg):
    rng = random.Random(seed)
    sc = min(W / 2560.0, H / 1440.0)
    margin = int(64 * sc)

    nx = max(200, min(420, W // 9))
    ny = max(140, min(300, H // 9))

    n_mode = rng.randint(3, 8)
    m_mode = rng.randint(4, 11)
    k_mode = rng.randint(2, 6)
    freq_hz = int(110 * (n_mode + m_mode) * 1.414)

    def chladni(x, y):
        u = (x - 0.5) * 2.0
        v = (y - 0.5) * 2.0
        w1 = math.cos(n_mode * math.pi * u) * math.cos(m_mode * math.pi * v)
        w2 = math.cos(m_mode * math.pi * u) * math.cos(n_mode * math.pi * v)
        w3 = 0.35 * math.sin(k_mode * math.pi * math.hypot(u, v))
        return w1 - w2 + w3

    grid = [[chladni(i / nx, j / ny) for i in range(nx + 1)] for j in range(ny + 1)]

    parts = svg_header_and_frame(W, H, sc, margin, palette)
    parts.append('<g id="sim-stage" clip-path="url(#mapBounds)">')

    cx, cy = W * 0.50, H * 0.50
    max_r = min(W, H) * 0.43
    for r_i in range(1, 8):
        parts.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{max_r*(r_i/7.0):.1f}" fill="none" stroke="{palette["grid"]}" stroke-width="{0.75*sc:.2f}" stroke-dasharray="3,5" opacity="0.36"/>')

    parts.append('<g id="layer-contours">')
    levels = [-0.95 + 0.12 * k for k in range(17)]
    for lv in levels:
        is_nodal = abs(lv) < 0.05
        chains = chain_segments(marching_squares(grid, W, H, lv))
        d_chunks = [f"M {' L '.join(f'{p[0]:.1f},{p[1]:.1f}' for p in c)}" for c in chains]
        if d_chunks:
            col = palette["accent"] if is_nodal else (palette["water"] if lv > 0 else palette["contour_minor"])
            sw = (2.1 if is_nodal else 0.85) * sc
            op = "0.86" if is_nodal else "0.42"
            parts.append(f'  <path d="{" ".join(d_chunks)}" fill="none" stroke="{col}" stroke-width="{sw:.2f}" opacity="{op}"/>')
    parts.append('</g>')

    for tr_i in range(4):
        ang = (tr_i / 4.0) * math.pi * 2 + math.pi * 0.25
        tx, ty = cx + math.cos(ang) * max_r * 0.55, cy + math.sin(ang) * max_r * 0.55
        parts.append(f'  <circle class="pulse-node" cx="{tx:.1f}" cy="{ty:.1f}" r="{8*sc:.1f}" fill="{palette["bg_center"]}" stroke="{palette["accent"]}" stroke-width="{1.6*sc:.2f}"/>')
        parts.append(f'  <text x="{tx+12*sc:.1f}" y="{ty+4*sc:.1f}" font-family="JetBrains Mono, monospace" font-size="{max(8,int(9.5*sc))}" font-weight="700" fill="{palette["text"]}">◈ PIEZO-0{tr_i+1}</text>')

    parts.append("</g>")

    harmonics = [abs(math.sin((h + 1) * n_mode * 0.7)) / (1 + h * 0.15) for h in range(16)]
    pw, ph = int(345 * sc), int(106 * sc)
    px0, py0 = margin + int(22 * sc), margin + int(22 * sc)
    widget = build_hud_bars(
        px0, py0, pw, ph, sc, palette, harmonics,
        f"FFT HARMONICS // MODE ({n_mode},{m_mode})",
        f"FUNDAMENTAL: {freq_hz} HZ // STANDING WAVE"
    )

    parts.extend(svg_footer_hud(
        W, H, sc, margin, palette, seed, "CYMATICS-FFT",
        f"CHLADNI RESONANCE // {freq_hz} HZ",
        f"EIGENMODES N={n_mode}, M={m_mode}, K={k_mode}",
        "ACOUSTIC PLATE 1:1", widget
    ))
    with open(out_svg, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))


def render_mode_topo_classic(W, H, seed, palette, out_svg):
    rng = random.Random(seed)
    sc = min(W / 2560.0, H / 1440.0)
    margin = int(64 * sc)

    nx = max(220, min(500, W // 8))
    ny = max(160, min(360, H // 8))

    peaks = []
    for idx in range(18):
        is_major = idx < 8
        peaks.append((
            rng.uniform(0.09, 0.91), rng.uniform(0.11, 0.89),
            rng.uniform(0.85, 1.42) if is_major else rng.uniform(0.42, 0.82),
            rng.uniform(0.10, 0.19) if is_major else rng.uniform(0.05, 0.10),
            rng.uniform(0.10, 0.18) if is_major else rng.uniform(0.05, 0.10),
            rng.uniform(-1.2, 1.2),
        ))
    basins = [(rng.uniform(0.12, 0.88), rng.uniform(0.12, 0.88), rng.uniform(-0.62, -0.28),
               rng.uniform(0.09, 0.17), rng.uniform(0.09, 0.16), rng.uniform(-1.2, 1.2)) for _ in range(7)]
    features = peaks + basins
    p1, p2, p3 = rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)

    def elev(x, y):
        z = 0.0
        for cx, cy, amp, sx, sy, rot in features:
            dx, dy = x - cx, y - cy
            cr, sr = math.cos(rot), math.sin(rot)
            rx, ry = dx * cr - dy * sr, dx * sr + dy * cr
            z += amp * math.exp(-0.5 * ((rx / sx) ** 2 + (ry / sy) ** 2))
        z += 0.065 * math.sin(x * 14.0 + math.cos(y * 9.2 + p1) * 1.5)
        z += 0.048 * math.cos(y * 12.0 - math.sin(x * 10.4 + p2) * 1.3)
        z += 0.024 * math.sin((x * 1.35 - y) * 26.0 + p3)
        z += 0.013 * math.cos((x + y * 1.45) * 44.0 + p1)
        return z

    grid = [[elev(i / nx, j / ny) for i in range(nx + 1)] for j in range(ny + 1)]
    lat_d, lat_m, lat_s = rng.randint(45, 55), rng.randint(10, 59), rng.randint(10, 59)
    lon_d, lon_m, lon_s = rng.randint(14, 24), rng.randint(10, 59), rng.randint(10, 59)
    mag_decl = round(rng.uniform(3.1, 6.9), 2)

    parts = svg_header_and_frame(W, H, sc, margin, palette)
    parts.append('<g id="sim-stage" clip-path="url(#mapBounds)">')

    sun_x, sun_y = -0.7071, -0.7071
    shade_step = max(14, int(22 * sc))
    for px in range(margin, W - margin, shade_step):
        for py in range(margin, H - margin, shade_step):
            u, v = px / W, py / H
            gx = (elev(u + 0.003, v) - elev(u - 0.003, v)) / 0.006
            gy = (elev(u, v + 0.003) - elev(u, v - 0.003)) / 0.006
            dot = gx * sun_x + gy * sun_y
            if dot < -0.35:
                op = min(0.24, abs(dot + 0.35) * 0.055)
                parts.append(f'<rect x="{px}" y="{py}" width="{shade_step}" height="{shade_step}" fill="{palette["contour_major"]}" opacity="{op:.2f}"/>')
            elif dot > 0.45:
                op = min(0.16, (dot - 0.45) * 0.04)
                parts.append(f'<rect x="{px}" y="{py}" width="{shade_step}" height="{shade_step}" fill="{palette["bg_center"]}" opacity="{op:.2f}"/>')

    river_paths = []
    for r_i in range(14):
        rx, ry = rng.uniform(0.15, 0.85), rng.uniform(0.15, 0.85)
        if elev(rx, ry) < 0.38:
            continue
        r_pts = [(rx * W, ry * H)]
        for _ in range(95):
            gx = (elev(rx + 0.002, ry) - elev(rx - 0.002, ry)) / 0.004
            gy = (elev(rx, ry + 0.002) - elev(rx, ry - 0.002)) / 0.004
            mag = math.hypot(gx, gy)
            if mag < 0.08 or elev(rx, ry) < -0.18:
                break
            meander = math.sin(len(r_pts) * 0.45 + r_i) * 0.25
            dx = -(gx / mag) * math.cos(meander) + (gy / mag) * math.sin(meander)
            dy = -(gy / mag) * math.cos(meander) - (gx / mag) * math.sin(meander)
            rx += dx * 0.0055
            ry += dy * 0.0055
            if not (0.03 < rx < 0.97 and 0.03 < ry < 0.97):
                break
            r_pts.append((rx * W, ry * H))
        if len(r_pts) > 14:
            river_paths.append(r_pts)
            sw_r = (1.1 + min(1.8, len(r_pts) / 45.0)) * sc
            parts.append(f'  <path d="{catmull_rom_svg(r_pts[::2])}" fill="none" stroke="{palette["water"]}" stroke-width="{sw_r:.2f}" stroke-linecap="round" opacity="0.72"/>')

    parts.append('<g id="layer-contours">')
    levels = [-0.38 + 0.031 * k for k in range(60)]
    for li, level in enumerate(levels):
        segs = marching_squares(grid, W, H, level)
        if not segs:
            continue
        chains = chain_segments(segs)
        is_water = li in (3, 5, 7)
        is_accent = li in (20, 31, 42, 52)
        is_major = li % 5 == 0
        if is_water:
            stroke, sw, op, dash = palette["water"], 1.2 * sc, "0.62", f'stroke-dasharray="{5*sc:.1f},{3*sc:.1f}"'
        elif is_accent:
            stroke, sw, op, dash = palette["accent"], 1.55 * sc, "0.65", ""
        elif is_major:
            stroke, sw, op, dash = palette["contour_major"], 1.25 * sc, "0.58", ""
        else:
            stroke, sw, op, dash = palette["contour_minor"], 0.72 * sc, "0.30", ""
        d_chunks = [f"M {' L '.join(f'{p[0]:.1f},{p[1]:.1f}' for p in c)}" for c in chains]
        if d_chunks:
            parts.append(f'  <path d="{" ".join(d_chunks)}" fill="none" stroke="{stroke}" stroke-width="{sw:.2f}" {dash} stroke-linecap="round" opacity="{op}"/>')
    parts.append('</g></g>')

    sorted_peaks = sorted(peaks[:12], key=lambda p: p[2], reverse=True)
    for idx_p, (cx, cy, amp, *_) in enumerate(sorted_peaks[:10], start=1):
        mx, my = int(cx * W), int(cy * H)
        if not (margin + int(60 * sc) < mx < W - margin - int(220 * sc) and margin + int(130 * sc) < my < H - margin - int(110 * sc)):
            continue
        tri_r = 6.2 * sc
        parts.append(f'<polygon points="{mx},{my-tri_r:.1f} {mx-tri_r*0.86:.1f},{my+tri_r*0.6:.1f} {mx+tri_r*0.86:.1f},{my+tri_r*0.6:.1f}" fill="none" stroke="{palette["accent"]}" stroke-width="{1.4*sc:.2f}"/>')
        parts.append(f'<text x="{mx+int(11*sc)}" y="{my-int(2*sc)}" font-family="JetBrains Mono, monospace" font-size="{max(9,int(10.5*sc))}" font-weight="700" fill="{palette["text"]}" opacity="0.84">▲ PK-{idx_p:02d} // {int(720+elev(cx,cy)*660)}m</text>')

    transect_vals = [max(0.05, elev(s / 40.0, 0.50) + 0.35) for s in range(41)]
    pw, ph = int(345 * sc), int(106 * sc)
    px0, py0 = margin + int(22 * sc), margin + int(22 * sc)
    widget = build_hud_curve(
        px0, py0, pw, ph, sc, palette,
        [(transect_vals, palette["accent"], 1.45)],
        "ELEVATION PROFILE // LAT 50.0% TRANSECT",
        f"HILLSHADE NW315° // {len(river_paths)} STREAMS"
    )

    parts.extend(svg_footer_hud(
        W, H, sc, margin, palette, seed, "TOPOGRAPHY-V2",
        f"N {lat_d}°{lat_m}′{lat_s}″  //  E {lon_d}°{lon_m}′{lon_s}″",
        f"MAG DECL +{mag_decl}°E  //  60 CONTOUR LAYERS",
        "SCALE 1:25,000", widget
    ))
    with open(out_svg, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))

