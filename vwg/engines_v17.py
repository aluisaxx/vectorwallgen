"""VectorWallGen v17 engines.

  canopy   the classic stochastic L-system trees (Lindenmayer branching grammar: every branch
           forks in two, sometimes three, with random spread and shrink; blossoms at the
           tips), as they were drawn before v16.0. A light physical touch keeps it alive: the
           wind loads each tree, and every branch bends with the wind in proportion to how
           slender it is (thin twigs give way, thick trunks hardly move), so the crowns lean
           together the way a real canopy does on a breezy day. Branches stay straight strokes.
"""

import math
import random

from .composer import CanvasComposer


def gen_canopy(W, H, seed, pal, out_svg):
    rng = random.Random(seed)
    c = CanvasComposer(W, H, seed, pal, "gallery", "STOCHASTIC L-SYSTEM // BOTANICAL CANOPY", "LINDENMAYER GRAMMAR")
    sc = c.sc
    ground_y = c.y0 + c.ch * 0.86
    c.add(f'<line x1="{c.x0 + 60*sc:.1f}" y1="{ground_y:.1f}" x2="{c.x0 + c.cw - 60*sc:.1f}" y2="{ground_y:.1f}" '
          f'stroke="{pal["muted"]}" stroke-width="{1.2*sc:.2f}" opacity="0.5"/>')
    trunks, twigs, blossoms = [], [], []
    # wind: a gentle, seed-chosen breeze; slender branches bend more than stiff ones
    wind = rng.uniform(-1.0, 1.0) * 0.05
    w_ref = 14.0 * sc

    def branch(x, y, ang, length, depth, width):
        if depth <= 0:
            if rng.random() < 0.75:
                r = rng.uniform(3.0, 7.5) * sc
                blossoms.append(f'<circle class="pulse-node" cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" '
                                f'fill="{pal["accent"]}" opacity="{rng.uniform(0.45, 0.85):.2f}"/>')
            return
        # cantilever bending: deflection grows as the branch gets thinner (stiffness ~ width^2)
        ang += wind * min(3.0, (w_ref / max(width, 0.3 * sc)) ** 0.5) * (1.0 if math.cos(ang) * wind >= 0 else 0.6)
        nx, ny = x + math.cos(ang) * length, y + math.sin(ang) * length
        seg = f"M {x:.1f},{y:.1f} L {nx:.1f},{ny:.1f}"
        (trunks if depth >= 5 else twigs).append((seg, width))
        spread = rng.uniform(0.26, 0.48)
        shrink = rng.uniform(0.72, 0.84)
        branch(nx, ny, ang - spread + rng.uniform(-0.08, 0.08), length * shrink, depth - 1, width * 0.70)
        branch(nx, ny, ang + spread + rng.uniform(-0.08, 0.08), length * shrink, depth - 1, width * 0.70)
        if depth >= 4 and rng.random() < 0.45:
            branch(nx, ny, ang + rng.uniform(-0.14, 0.14), length * 0.75, depth - 2, width * 0.58)

    # three trees; their spacing and size vary a little with the seed
    jit = lambda a: rng.uniform(-a, a)
    for tx, tang, tlen, tdep, tw in [(c.x0 + c.cw * (0.28 + jit(0.03)), -math.pi * 0.5 + 0.06 + jit(0.03),
                                      155 * sc * rng.uniform(0.92, 1.08), 7, 11.0 * sc),
                                     (c.x0 + c.cw * (0.54 + jit(0.02)), -math.pi * 0.5 - 0.04 + jit(0.03),
                                      195 * sc * rng.uniform(0.94, 1.06), 8, 14.0 * sc),
                                     (c.x0 + c.cw * (0.76 + jit(0.03)), -math.pi * 0.5 + 0.08 + jit(0.03),
                                      140 * sc * rng.uniform(0.92, 1.08), 7, 10.0 * sc)]:
        branch(tx, ground_y, tang, tlen, tdep, tw)

    c.add('<g id="layer-contours">')
    for seg, w in trunks:
        c.add(f'<path d="{seg}" stroke="{pal["ink"]}" stroke-width="{w:.2f}" stroke-linecap="round"/>')
    for seg, w in twigs:
        c.add(f'<path d="{seg}" stroke="{pal["secondary"]}" stroke-width="{max(0.8*sc, w):.2f}" '
              f'stroke-linecap="round" opacity="0.82"/>')
    c.add("".join(blossoms))
    c.add('</g>')
    c.render(out_svg)
