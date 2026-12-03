import datetime
import os
import random
import subprocess
import sys
from .i18n import tr
from .palettes import build_unified_palettes
from .engines_3d_pro import get_all_renderers
from .catalog import series_prefix
from .composer import xml_text
from .postprocess import postprocess_svg_file, export_animated_html
from .simdrive import drive_svg, SIM_DRIVE_DEFAULT
from .system_io import (
    ensure_output_subdirs, resolve_output_suffix, split_panorama_png,
    set_linux_wallpaper
)

def run_cli_mode(args):
    all_themes = build_unified_palettes()

    if args.auto_wallpaper:
        hour = datetime.datetime.now().hour
        auto_theme = "sol" if 9 <= hour < 16 else (
            "midsol" if 16 <= hour < 20 else (
                "midluna" if 20 <= hour < 23 or 5 <= hour < 9 else "luna"))
        if args.mode == "auto":
            color_mode = auto_theme
        elif args.mode == "custom":
            print(tr("cli_custom_unsupported"))
            color_mode = "sol"
        else:
            color_mode = args.mode
        width, height = args.width, args.height
        seed = args.seed if args.seed > 0 else random.randint(100000, 999999)
        mode_type = args.type
        if getattr(args, "scene", False):
            from .scenes import fetch_weather, parse_location, pick_scene
            loc = parse_location(getattr(args, "weather", ""))
            weather = fetch_weather(loc) if loc else None
            scene = pick_scene(weather=weather, location=loc, available=set(get_all_renderers(gpx_path=args.gpx)))
            mode_type, color_mode = scene["engine"], scene["palette"]
            if args.mood == "neutral":
                args.mood = scene["mood"]
            wtxt = "" if not loc else (" (weather unavailable)" if weather is None else
                                       f" ({weather['temp']:.0f} °C, code {weather['code']})")
            print(f"  [SCENE] {scene['reason']}{wtxt}: {mode_type} / {color_mode} / {args.mood}")
        out_dir = os.path.expanduser(args.out)
        keep_svg = not args.no_svg
        export_html = not args.no_html
    else:
        print("===================================================")
        print(f"  {tr('cli_header')}")
        print("===================================================")
        mode_type = input(tr("cli_prompt_engine")).strip().lower() or "map"
        color_mode = input(tr("cli_prompt_palette")).strip().lower() or "all"
        try:
            width = int(input(tr("cli_prompt_width")).strip() or "5120")
        except ValueError:
            width = 5120
        try:
            height = int(input(tr("cli_prompt_height")).strip() or "2880")
        except ValueError:
            height = 2880
        try:
            seed = int(input(tr("cli_prompt_seed")).strip() or str(random.randint(100000, 999999)))
        except ValueError:
            seed = random.randint(100000, 999999)
        out_dir = os.path.expanduser(input(tr("cli_prompt_out")).strip() or "~/Pictures/Wallpapers")
        keep_svg, export_html = True, True
        if color_mode == "custom":
            print(tr("cli_custom_unsupported"))
            color_mode = "sol"

    monitors = []
    if getattr(args, "monitors", False):
        from .monitors import detect_monitors, span_size, describe
        monitors = detect_monitors()
        if monitors:
            width, height, _scale = span_size(monitors)
            print(f"  [SPAN] {describe(monitors)} -> {width}x{height}")
        else:
            print("  [WARN] No monitor layout detected; rendering a single image.", file=sys.stderr)

    dirs = ensure_output_subdirs(out_dir)
    pair_keys = None
    if getattr(args, "pair", False):
        from .themepair import pair_for
        base_key = color_mode if color_mode in all_themes else "sol"
        pair_keys = pair_for(base_key, all_themes)
        color_mode = "pair"
        print(f"  [PAIR] light: {pair_keys[0]}  dark: {pair_keys[1]}")
    photo = getattr(args, "palette_from", "") or ""
    if photo:
        from .photopalette import palette_from_image
        try:
            photo_pal = palette_from_image(os.path.expanduser(photo))
        except Exception as exc:
            print(f"  [ERR] --palette-from {photo}: {type(exc).__name__}: {exc}", file=sys.stderr)
            sys.exit(1)
        print(f"  [PHOTO] {photo_pal['name']}: bg {photo_pal['bg_mid']}  accent {photo_pal['accent']}  "
              f"secondary {photo_pal['secondary']}  ink {photo_pal['ink']}")
        if pair_keys:
            print("  [WARN] --pair is ignored with --palette-from.", file=sys.stderr)
            pair_keys = None
        selected = {"photo": photo_pal}
    elif pair_keys:
        selected = {k: all_themes[k] for k in pair_keys}
    elif color_mode == "all":
        selected = {k: all_themes[k] for k in ("sol", "midsol", "midluna", "luna")}
    elif color_mode == "curated":
        selected = {k: all_themes[k] for k in ("parchment", "noir", "nordic", "terracotta")}
    elif color_mode == "all-24":
        selected = dict(all_themes)
    else:
        selected = {color_mode: all_themes.get(color_mode, all_themes["sol"])}

    renderers = get_all_renderers(gpx_path=args.gpx)
    if mode_type not in renderers:
        print(tr("cli_unknown_engine", engine=mode_type), file=sys.stderr)
        sys.exit(1)

    prefix = f"{series_prefix(mode_type)}-{mode_type}"
    fx = {
        "symmetry": args.symmetry, "mood": args.mood,
        "neon_glow": getattr(args, "glow", False), "film_grain": getattr(args, "grain", False),
        "vignette": getattr(args, "vignette", False), "chromatic": getattr(args, "chromatic", False),
        "scanlines": getattr(args, "scanlines", False), "clean_no_hud": getattr(args, "clean", False),
        "duotone": getattr(args, "duotone", False), "paper": getattr(args, "paper", False),
        "bloom": getattr(args, "bloom", 0.0), "exposure": getattr(args, "exposure", 0.0),
        "contrast": getattr(args, "contrast", 0.0), "saturation": getattr(args, "saturation", 0.0),
        "hue_shift": getattr(args, "hue", 0.0), "temperature": getattr(args, "temperature", 0.0),
    }
    suffix = resolve_output_suffix(dirs, prefix, list(selected.keys()))

    last_png = None
    pngs = {}
    last_job = None
    last_parts = []
    for name, palette in selected.items():
        pal_copy = dict(palette)
        if getattr(args, "signature", ""):
            pal_copy["label"] = f"{xml_text(args.signature)} // {pal_copy['name']}"
        base_name = f"{prefix}-{name}{suffix}"
        svg_path = os.path.join(dirs["svg"], f"{base_name}.svg")
        png_path = os.path.join(dirs["png"], f"{base_name}.png")
        html_path = os.path.join(dirs["html"], f"{base_name}.html")

        renderers[mode_type](width, height, seed, pal_copy, svg_path)
        sd = getattr(args, "sim_drive", None)
        last_job = {"mode_type": mode_type, "seed": seed, "palette": pal_copy, "gpx": args.gpx,
                    "fx": dict(fx, sim_drive=SIM_DRIVE_DEFAULT if sd is None else sd,
                               sim_look=getattr(args, "sim_look", "auto")), "base_name": base_name}
        drive_svg(svg_path, mode_type, seed, SIM_DRIVE_DEFAULT if sd is None else sd,
                  look=getattr(args, "sim_look", "auto"))
        postprocess_svg_file(svg_path, palette=pal_copy, **fx)

        if export_html:
            try:
                export_animated_html(svg_path, html_path,
                                     f"{mode_type.upper()} // {name.upper()}", pal_copy,
                                     subtitle=f"seed {seed} // {width}x{height}",
                                     speed_mult=getattr(args, "html_speed", 1.0),
                                     solar_cycle=not getattr(args, "no_solar", False),
                                     show_clock=not getattr(args, "no_clock", False))
                print(f"  [HTML] {html_path}")
            except Exception as exc:
                print(f"  [ERR]  HTML export failed for {base_name}: {type(exc).__name__}: {exc}",
                      file=sys.stderr)

        try:
            from .raster import rasterize
            rasterize(svg_path, png_path, width, height, timeout=180)
            print(f"  [PNG]  {png_path}")
            last_png = png_path
            pngs[name] = png_path
            if monitors:
                from .monitors import split_by_monitors
                last_parts = split_by_monitors(png_path, monitors)
                for mon, part in last_parts:
                    print(f"  [SPAN] {mon['name']}: {part}")
            elif getattr(args, "split", 1) > 1:
                for sp in split_panorama_png(png_path, args.split):
                    print(f"  [SPAN] {sp}")
            if not keep_svg and os.path.exists(svg_path):
                os.remove(svg_path)
        except FileNotFoundError:
            print(f"  [WARN] Saved SVG ({svg_path}), but 'rsvg-convert' is missing.", file=sys.stderr)
        except subprocess.CalledProcessError as err:
            print(f"  [ERR] rsvg-convert: {(err.stderr or '').strip()}", file=sys.stderr)

    if getattr(args, "timelapse", None) and last_job:
        from .livewall import render_timelapse, live_size
        fmt = args.timelapse
        tw, th = live_size(width, height, cap=1920 if fmt == "mp4" else 960)
        lapse = os.path.join(dirs["base"], "timelapse", f"{last_job['base_name']}.{fmt}")
        res = render_timelapse(dict(last_job, width=tw, height=th), lapse, fps=24 if fmt == "mp4" else 15,
                               log=lambda m: print(f"  {m}"))
        if res["ok"]:
            print(f"  [LAPSE] {lapse}  ({res['frames']} frames, {res['secs']:.0f} s)")
        else:
            print(f"  [ERR] Time-lapse: {res['error']}", file=sys.stderr)

    if args.auto_wallpaper and pair_keys and all(k in pngs for k in pair_keys):
        from .themepair import apply_theme_pair
        try:
            how = apply_theme_pair(pngs[pair_keys[0]], pngs[pair_keys[1]])
            print(f"  [DESK] Light/dark pair set ({how})")
        except Exception as exc:
            print(f"  [WARN] Light/dark pair failed: {exc}", file=sys.stderr)
        return

    if args.auto_wallpaper and getattr(args, "live", False) and last_job:
        from .livewall import render_live_loop, start_live_wallpaper, live_size
        lw, lh = live_size(width, height)
        last_job.update(width=lw, height=lh)
        video = os.path.join(dirs["base"], "live", f"{last_job['base_name']}.mp4")
        res = render_live_loop(last_job, video, seconds=args.live_seconds, fps=args.live_fps,
                               log=lambda m: print(f"  {m}"))
        if res["ok"]:
            print(f"  [LIVE] {video}  ({res['frames']} frames, {res['secs']:.0f} s)")
            play = start_live_wallpaper(video, poster=res["poster"], audio=getattr(args, "live_audio", False))
            print(("  [DESK] " if play["ok"] else "  [WARN] ") + play["message"])
            if play["ok"]:
                return
            last_png = res["poster"] or last_png
        else:
            print(f"  [ERR] Live wallpaper: {res['error']}", file=sys.stderr)

    if args.auto_wallpaper and last_png:
        try:
            from .themepair import stop_theme_pair
            from .livewall import stop_live_wallpaper
            stop_theme_pair()
            stop_live_wallpaper()
            if monitors:
                from .monitors import set_span_wallpaper
                how = set_span_wallpaper(last_png, last_parts)
                print(f"  [DESK] Span wallpaper set ({how}): {last_png}")
            else:
                set_linux_wallpaper(last_png)
                print(f"  [DESK] Wallpaper set: {last_png}")
        except Exception as exc:
            print(f"  [WARN] Set wallpaper failed: {exc}", file=sys.stderr)

