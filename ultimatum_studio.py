#!/usr/bin/env python3
"""
VectorWallGen // STUDIO v14.0 — Modular Entry Point
GUI:  python3 ultimatum_studio.py [--lang pl|en]
CLI:  python3 ultimatum_studio.py --cli [--lang pl|en]
Auto: python3 ultimatum_studio.py --auto-wallpaper --type astro --mode auto
"""

import argparse
import os
import sys

from vwg import APP_VERSION, i18n
from vwg.cli import run_cli_mode
from vwg.system_io import HAS_TK, run_environment_diagnostics


def main():
    parser = argparse.ArgumentParser(description=f"VectorWallGen // STUDIO v{APP_VERSION}")
    parser.add_argument("--version", action="store_true", help="Print version and exit")
    parser.add_argument("--check", action="store_true", help="Check system dependencies and exit")
    parser.add_argument("--cli", action="store_true", help="Run interactive text-mode CLI")
    parser.add_argument("--auto-wallpaper", action="store_true", help="Generate and set wallpaper without GUI")
    parser.add_argument("--type", default="map", help="Engine (51 available)")
    parser.add_argument("--mode", default="auto", help="Palette name or 'auto'")
    parser.add_argument("--symmetry", default="none",
                        help="Symmetry: none, mirror-x, mirror-y, quad, kaleido-6, kaleido-8, tile-2x2")
    parser.add_argument("--mood", default="neutral",
                        help="Atmosphere mood: neutral, golden, nocturne, aurora, blueprint")
    parser.add_argument("--split", type=int, default=1, choices=(1, 2, 3),
                        help="Split panoramic PNG into 1, 2, or 3 monitor wallpapers")
    parser.add_argument("--signature", default="", help="Custom HUD footer signature text")
    parser.add_argument("--width", type=int, default=5120, help="Image width in pixels")
    parser.add_argument("--height", type=int, default=2880, help="Image height in pixels")
    parser.add_argument("--seed", type=int, default=0, help="Seed (0 = random)")
    parser.add_argument("--out", default=os.path.expanduser("~/Pictures/Wallpapers"),
                        help="Output root directory")
    parser.add_argument("--gpx", default="", help="Optional .gpx track for map engine")
    parser.add_argument("--no-svg", action="store_true", help="Delete source SVG file")
    parser.add_argument("--no-html", action="store_true", help="Skip HTML generation")
    parser.add_argument("--lang", choices=i18n.LANG_CHOICES, default=None, help="UI / CLI language")
    args, _ = parser.parse_known_args()

    if args.version:
        print(f"VectorWallGen v{APP_VERSION}")
        return

    if args.check:
        print(run_environment_diagnostics())
        return

    if args.lang in i18n.LANG_CHOICES:
        i18n.set_lang(args.lang)

    if args.cli or args.auto_wallpaper or not HAS_TK:
        if not HAS_TK and not (args.cli or args.auto_wallpaper):
            print("[INFO] tkinter module missing - running in CLI mode.", file=sys.stderr)
        run_cli_mode(args)
    else:
        from vwg.gui import Studio2026GUI
        app = Studio2026GUI()
        app.mainloop()


if __name__ == "__main__":
    main()
