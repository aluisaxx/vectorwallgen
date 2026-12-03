#!/usr/bin/env python3
"""
VectorWallGen // STUDIO v15.0 — Modular Entry Point
GUI:  python3 ultimatum_studio.py [--lang pl|en]
CLI:  python3 ultimatum_studio.py --cli [--lang pl|en]
Auto: python3 ultimatum_studio.py --auto-wallpaper --type astro --mode auto
HTML: python3 ultimatum_studio.py --html-only path/to/file.svg --palette-name eclipse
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
    parser.add_argument("--type", default="map", help="Engine key (83 available, see --list)")
    parser.add_argument("--list", action="store_true", help="List all engines and exit")
    parser.add_argument("--mode", default="auto", help="Palette name or 'auto'")
    parser.add_argument("--scene", action="store_true",
                        help="With --auto-wallpaper: pick engine, palette and mood from the time, season and weather")
    parser.add_argument("--weather", default="", metavar="LAT,LON",
                        help="Location for --scene weather (Open-Meteo, only these coordinates are sent)")
    parser.add_argument("--palette-from", dest="palette_from", default="", metavar="IMAGE",
                        help="Build the palette from a photo (overrides --mode)")
    parser.add_argument("--symmetry", default="none",
                        help="Symmetry: none, mirror-x, mirror-y, quad, kaleido-6, kaleido-8, kaleido-12, "
                             "spiral-4, radial-echo, tile-2x2")
    parser.add_argument("--mood", default="neutral",
                        help="Mood: neutral, golden, nocturne, aurora, blueprint, cyber-bloom, solar-flare, "
                             "crt-amber, teal-orange, rose-dusk, deep-sea, ember")
    fx = parser.add_argument_group("post-processing (v15)")
    fx.add_argument("--bloom", type=float, default=0.0, help="HDR bloom strength 0-1.5")
    fx.add_argument("--exposure", type=float, default=0.0, help="Exposure in EV, -1..1")
    fx.add_argument("--contrast", type=float, default=0.0, help="Contrast -0.6..0.8")
    fx.add_argument("--saturation", type=float, default=0.0, help="Saturation -1..1")
    fx.add_argument("--hue", type=float, default=0.0, help="Hue shift in degrees")
    fx.add_argument("--sim-drive", dest="sim_drive", type=float, default=None,
                    help="Simulation drive 0-1.5: how far fluid/wave/gravity sims carry pattern engines (default 0.6)")
    fx.add_argument("--sim-look", dest="sim_look", default="auto",
                    choices=("auto", "pattern", "hybrid", "simulation"),
                    help="How the simulation moves the picture: pattern (as drawn), hybrid (shapes float, lines "
                         "stay straight), simulation (shapes bend), auto (hybrid for geometric engines)")
    fx.add_argument("--temperature", type=float, default=0.0, help="White balance -1 (cool) .. 1 (warm)")
    fx.add_argument("--duotone", action="store_true", help="Palette tritone grade")
    fx.add_argument("--paper", action="store_true", help="Embossed paper texture overlay")
    fx.add_argument("--glow", action="store_true", help="Neon glow")
    fx.add_argument("--grain", action="store_true", help="Film grain")
    fx.add_argument("--vignette", action="store_true", help="Cinematic vignette")
    fx.add_argument("--chromatic", action="store_true", help="Chromatic aberration")
    fx.add_argument("--scanlines", action="store_true", help="CRT scanlines")
    fx.add_argument("--clean", action="store_true", help="Clean canvas (no HUD)")
    parser.add_argument("--split", type=int, default=1, choices=(1, 2, 3),
                        help="Split panoramic PNG into 1, 2, or 3 monitor wallpapers")
    parser.add_argument("--monitors", action="store_true",
                        help="Detect the monitor layout, render one continuous panorama at its size "
                             "and give every monitor its own slice (overrides --width/--height/--split)")
    pair = parser.add_argument_group("light/dark pair")
    pair.add_argument("--pair", action="store_true",
                      help="With --auto-wallpaper: render a light and a dark version and let the desktop "
                           "switch between them with the system colour scheme")
    pair.add_argument("--pair-watch", nargs=2, metavar=("LIGHT", "DARK"),
                      help="Follow the colour scheme with two existing PNGs (runs until stopped)")
    pair.add_argument("--pair-stop", action="store_true", help="Stop following the colour scheme and exit")
    parser.add_argument("--signature", default="", help="Custom HUD footer signature text")
    parser.add_argument("--width", type=int, default=5120, help="Image width in pixels")
    parser.add_argument("--height", type=int, default=2880, help="Image height in pixels")
    parser.add_argument("--seed", type=int, default=0, help="Seed (0 = random)")
    parser.add_argument("--out", default=os.path.expanduser("~/Pictures/Wallpapers"),
                        help="Output root directory")
    parser.add_argument("--gpx", default="", help="Optional .gpx track for map engine")
    parser.add_argument("--no-svg", action="store_true", help="Delete source SVG file")
    parser.add_argument("--no-html", action="store_true", help="Skip HTML generation")
    parser.add_argument("--html-speed", type=float, default=1.0,
                        help="Animation speed of the HTML5 live wallpaper (0.1-4.0)")
    parser.add_argument("--no-solar", action="store_true", help="HTML5: disable day/night colour cycle")
    parser.add_argument("--no-clock", action="store_true", help="HTML5: hide the clock HUD")
    parser.add_argument("--html-only", metavar="SVG",
                        help="Convert an existing SVG into an HTML5 live wallpaper and exit")
    live = parser.add_argument_group("live animated wallpaper")
    live.add_argument("--live", action="store_true",
                      help="With --auto-wallpaper: render a seamless video loop and play it as the wallpaper")
    live.add_argument("--live-seconds", type=float, default=18.0, help="Loop length in seconds (4-60)")
    live.add_argument("--live-fps", type=int, default=15, help="Loop frame rate (6-30)")
    live.add_argument("--timelapse", choices=("mp4", "gif"),
                      help="With --auto-wallpaper: also export the simulation drive flowing from 0 to its value")
    live.add_argument("--live-play", metavar="VIDEO", help="Play an existing loop video as the wallpaper and exit")
    live.add_argument("--live-stop", action="store_true", help="Stop the live wallpaper and exit")
    live.add_argument("--live-audio", action="store_true",
                      help="With --live / --live-play: the loop reacts to the music playing (mpvpaper, xwinwrap)")
    live.add_argument("--live-audio-run", metavar="SOCKET", help=argparse.SUPPRESS)
    parser.add_argument("--palette-name", default="luna",
                        help="Palette used with --html-only (e.g. eclipse, parchment, arctic)")
    parser.add_argument("--lang", choices=i18n.LANG_CHOICES, default=None, help="UI / CLI language")
    args, _ = parser.parse_known_args()
    from vwg.sandbox import setup_host_tools
    setup_host_tools()   # inside a Flatpak: run desktop tools (gsettings, swww, ...) on the host

    if args.version:
        print(f"VectorWallGen v{APP_VERSION}")
        return

    if args.list:
        from vwg.catalog import ENGINES_CATALOG
        for key, cat, title, _desc in ENGINES_CATALOG:
            print(f"  {cat.strip():4s} {key:16s} {i18n.loc(title)}")
        return

    if args.check:
        print(run_environment_diagnostics())
        return

    if args.lang in i18n.LANG_CHOICES:
        i18n.set_lang(args.lang)

    if args.pair_stop or args.pair_watch:
        from vwg import themepair
        if args.pair_stop:
            print("[PAIR] stopped" if themepair.stop_theme_pair() else "[PAIR] no watcher was running")
            return
        light, dark = (os.path.abspath(os.path.expanduser(p)) for p in args.pair_watch)
        try:
            themepair.watch(light, dark)
        except KeyboardInterrupt:
            pass
        return

    if args.live_audio_run:
        from vwg.audioreact import run as audio_run
        sys.exit(audio_run(args.live_audio_run))

    if args.live_stop or args.live_play:
        from vwg.livewall import stop_live_wallpaper, start_live_wallpaper
        if args.live_stop:
            print("[LIVE] stopped" if stop_live_wallpaper() else "[LIVE] nothing was playing")
            return
        r = start_live_wallpaper(os.path.expanduser(args.live_play), audio=args.live_audio)
        print(("[LIVE] " if r["ok"] else "[WARN] ") + r["message"], file=sys.stdout if r["ok"] else sys.stderr)
        sys.exit(0 if r["ok"] else 1)

    if args.html_only:
        from vwg.live_html import export_live_html5
        src = os.path.expanduser(args.html_only)
        dst = os.path.splitext(src)[0] + ".html"
        try:
            export_live_html5(src, dst, args.palette_name,
                              os.path.splitext(os.path.basename(src))[0].upper(),
                              speed=args.html_speed, solar_cycle=not args.no_solar,
                              show_clock=not args.no_clock)
        except Exception as exc:
            print(f"[ERR] HTML5 export failed: {type(exc).__name__}: {exc}", file=sys.stderr)
            sys.exit(1)
        print(f"[HTML] {dst}")
        return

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
