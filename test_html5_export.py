#!/usr/bin/env python3
"""
Quick self-test for the VectorWallGen v14 HTML5 live wallpaper export.

    python3 test_html5_export.py            # renders 3 small scenes into /tmp/vwg-html5-test
    python3 test_html5_export.py --open     # ...and opens the astro one in your browser

Does not touch your wallpaper or your ~/Pictures folder.
"""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from vwg.engines_3d_pro import get_all_renderers  # noqa: E402
from vwg.palettes import build_unified_palettes  # noqa: E402
from vwg.postprocess import postprocess_svg_file, export_animated_html, export_live_html5  # noqa: E402

OUT = os.path.join(tempfile.gettempdir(), "vwg-html5-test")
REQUIRED = ['id="liveContourWave"', 'id="turbWave"', 'id="ambient-clock"', 'id="hud-ctrl"',
            "requestAnimationFrame", ".flow-stream", ".pulse-node", "btn-pause"]


def check(path: str) -> list:
    text = open(path, encoding="utf-8").read()
    return [r for r in REQUIRED if r not in text]


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    renderers = get_all_renderers()
    pals = build_unified_palettes()
    failures = 0
    written = []

    jobs = [
        # engine, palette, call style
        ("astro", "eclipse", "gui"),
        ("map", "parchment", "positional-old"),
        ("ukiyoe", "arctic", "palette-name"),
    ]
    for engine, pal_name, style in jobs:
        svg = os.path.join(OUT, f"{engine}-{pal_name}.svg")
        html = os.path.join(OUT, f"{engine}-{pal_name}.html")
        try:
            renderers[engine](1600, 900, 4242, dict(pals[pal_name]), svg)
            postprocess_svg_file(svg, mood="neutral")
            if style == "gui":
                export_animated_html(svg, html, f"{engine.upper()} // {pal_name.upper()}", pals[pal_name],
                                     speed_mult=1.5, solar_cycle=True, show_clock=True)
            elif style == "positional-old":
                export_live_html5(svg, html, pals[pal_name], "MAP // PARCHMENT", "subtitle here", 2.0)
            else:
                export_live_html5(svg, html, pal_name, "UKIYOE // ARCTIC", 0.8, some_future_option=True)
            missing = check(html)
            if missing:
                failures += 1
                print(f"[FAIL] {html}: missing {missing}")
            else:
                speed = re.search(r'"speed": ([\d.]+)', open(html, encoding="utf-8").read()).group(1)
                print(f"[ OK ] {html}  ({os.path.getsize(html) // 1024} KB, speed {speed}x)")
                written.append(html)
        except Exception as exc:
            failures += 1
            print(f"[FAIL] {engine}/{pal_name}: {type(exc).__name__}: {exc}")

    print(f"\n{len(written)} OK, {failures} failed. Open a file in a browser and press ? for shortcuts.")
    if "--open" in sys.argv and written:
        subprocess.Popen(["xdg-open", written[0]])
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
