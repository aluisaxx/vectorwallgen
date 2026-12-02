#!/usr/bin/env python3
"""
SOL & LUNA × AETHERIA // VectorWallGen STUDIO v12.0 (5K + LIVE HTML5 + 51 ENGINES)
GUI:  python3 ultimatum_studio.py [--lang pl|en]
CLI:  python3 ultimatum_studio.py --cli [--lang pl|en]
Auto: python3 ultimatum_studio.py --auto-wallpaper --type astro --mode auto
"""

import argparse
from collections import deque
import colorsys
from concurrent.futures import ThreadPoolExecutor
import datetime
import heapq
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import threading
import xml.etree.ElementTree as ET

# Optional numerical and imaging acceleration (installed via install.sh)
try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import tkinter as tk
    from tkinter import colorchooser, filedialog, messagebox, ttk
    HAS_TK = True
except ImportError:
    HAS_TK = False


APP_VERSION = "12.0"
APP_ID = "vectorwallgen"

# ==============================================================================
#  INTERNATIONALISATION (PL / EN) - GLOBAL STATE + HELPERS
# ==============================================================================
LANG_CHOICES = ("pl", "en")
LANG = "pl"

STRINGS = {
    "pl": {
        "app_title": f"VectorWallGen // STUDIO v{APP_VERSION}",
        "tagline": f"STUDIO v{APP_VERSION}",
        "tab_studio": "\u2726 Studio",
        "tab_comp": "\u2699 Kompozycja & FX",
        "tab_auto": "\u23f0 Automatyzacja & Presety",
        "btn_folder": "\U0001F4C1 Folder",
        "btn_setwall": "\U0001F5A5 Ustaw tapet\u0119",
        "btn_copy_clip": "\U0001F4CB Kopiuj PNG",
        "btn_open_html": "\U0001F310 HTML5",
        "btn_open_png": "\U0001F5BC PNG",
        "btn_save_preset": "\U0001F4BE Zapisz",
        "btn_load_preset": "\U0001F4C2 Wczytaj",
        "btn_smart_pair": "\u2726 Dobierz par\u0119",
        "btn_randomize": "\U0001F3B2 Losuj",
        "sec_engine": "SILNIK SYMULACJI / SZTUKI (51)",
        "sec_palette": "PALETA KOLORYSTYCZNA (24 + W\u0141ASNA)",
        "sec_res_seed": "ROZDZIELCZO\u015a\u0106, MONITORY I ZIARNO",
        "sec_kaleido": "SYMETRIA, ATMOSFERA I SYGNATURA",
        "sec_html_fx": "SILNIK HTML5 LIVE I POST-PROCESSING",
        "sec_output": "KATALOG G\u0141\u00d3WNY (AUTO: html/ png/ svg/)",
        "sec_curated": "GALERIA GOTOWYCH PRESET\u00d3W (12)",
        "sec_daemon": "DAEMON CYKLU DOBOWEGO (SYSTEMD --USER)",
        "cat_all": "Wszystkie",
        "cat_fav": "\u2605 Ulubione",
        "cat_sci": "SCI",
        "cat_art": "ART",
        "cat_3d": "3D/Life",
        "cat_pro": "PRO",
        "gpx_none": "\u015alad GPX (opcjonalny dla MAP): brak",
        "gpx_loaded": "GPX: {name}",
        "btn_gpx": "Wczytaj .gpx",
        "custom_label": "Kreator w\u0142asnej palety (kliknij kolor):",
        "btn_random_harmony": "\U0001F3A8 Losuj harmoni\u0119",
        "lbl_bg": "T\u0142o",
        "lbl_accent": "Akcent",
        "lbl_secondary": "Drugi",
        "lbl_ink": "Tusz",
        "custom_4hex": "4-HEX",
        "split_label": "Uk\u0142ad wielomonitorowy:",
        "split_1": "1\u00d7 Ekran",
        "split_2": "2\u00d7 Span",
        "split_3": "3\u00d7 Span",
        "sig_label": "W\u0142asna sygnatura w stopce HUD (opcjonalnie):",
        "sym_label": "Symetria / Teselacja:",
        "sym_none": "Brak",
        "sym_mx": "Lustro X",
        "sym_my": "Lustro Y",
        "sym_quad": "Quad 4\u00d7",
        "sym_rosette": "Rozeta 6\u00d7",
        "sym_octa": "Oktagon 8\u00d7",
        "sym_tile": "Kafel 2\u00d72",
        "mood_label": "Atmosfera / \u015awiat\u0142o:",
        "mood_neutral": "Czysta",
        "mood_golden": "Z\u0142ota godzina",
        "mood_nocturne": "Nokturn",
        "mood_aurora": "Zorza",
        "mood_blueprint": "Cyjanotyp",
        "stroke_label": "Grubo\u015b\u0107 linii wektorowych:",
        "speed_label": "Tempo animacji w HTML5:",
        "chk_html": "\U0001F310 Zapisz \u017cyw\u0105 tapet\u0119 HTML5 (folder html/)",
        "chk_solar": "\u2600 Automatyczny cykl dobowy w HTML",
        "chk_clock": "\U0001F552 Ambientowy zegar astronomiczny HUD",
        "chk_glow": "\u2728 Po\u015bwiata neonowa / CRT Glow",
        "chk_grain": "\U0001F39E Ziarno analogowe / tekstura papieru",
        "chk_clean": "\U0001F5BC Tryb czystego p\u0142\u00f3tna (bez HUD)",
        "chk_svg": "\U0001F4D0 Zachowaj pliki wektorowe SVG",
        "daemon_desc": "Automatycznie zmienia tapet\u0119 co godzin\u0119 zgodnie z por\u0105 dnia (SOL \u2192 MIDSOL \u2192 MIDLUNA \u2192 LUNA) na Waylandzie i X11.",
        "btn_daemon_on": "\u25b6 W\u0142\u0105cz timer systemd",
        "btn_daemon_off": "\u23f9 Wy\u0142\u0105cz timer",
        "daemon_active": "STATUS: AKTYWNY (co 60 min)",
        "daemon_inactive": "STATUS: NIEAKTYWNY",
        "btn_draft": "\u26a1 Szybki Podgl\u0105d HD  [Ctrl+D]",
        "btn_pack": "\U0001F4F1 Pakiet 5K + Mobile",
        "btn_generate": "\u2726 GENERUJ DO html/ png/ svg/  [Ctrl+G]",
        "btn_compare": "\u25eb Por\u00f3wnaj A/B",
        "zoom_fit": "Fit",
        "zoom_150": "150%",
        "zoom_200": "200%",
        "status_ready": "GOTOWY",
        "status_rendering": "RENDEROWANIE...",
        "status_saved": "ZAPISANO (#{n})",
        "status_preview": "PODGL\u0104D HD (#{n})",
        "hist_label": "HISTORIA\nSESJI",
        "canvas_ph_1": "VECTORWALLGEN // STUDIO v12.0",
        "canvas_ph_2": "Ctrl+D = Podgl\u0105d HD  \u00b7  Ctrl+G = Eksport 5K  \u00b7  Ctrl+R = Losuj wszystko",
        "res_fhd": "FHD", "res_2k": "2K", "res_4k": "4K", "res_5k": "5K",
        "res_21x9": "21:9", "res_mobile": "Mobile",
        "dlg_save_preset": "Zapisz Preset",
        "dlg_load_preset": "Wczytaj Preset",
        "dlg_gpx": "Wybierz plik GPX",
        "dlg_gpx_filter": "Pliki GPX",
        "dlg_all_files": "Wszystkie",
        "dlg_preset_filter": "Preset JSON",
        "err_bad_dims_title": "B\u0142\u0119dne dane",
        "err_bad_dims_msg": "Szeroko\u015b\u0107, wysoko\u015b\u0107 i seed musz\u0105 by\u0107 dodatnimi liczbami ca\u0142kowitymi.",
        "err_preset_title": "B\u0142\u0105d presetu",
        "err_preset_msg": "Nie uda\u0142o si\u0119 wczyta\u0107 pliku: {exc}",
        "preset_saved_log": "[PRESET] Zapisano konfiguracj\u0119: {path}",
        "preset_loaded_log": "[PRESET] Wczytano: {name}",
        "pair_applied_log": "[PAIR] Dobrano: {engine} + {palette} | SEED #{seed}",
        "clip_copied_log": "[CLIP] Skopiowano obraz PNG do schowka systemowego.",
        "clip_err_log": "[WARN] Brak xclip/wl-copy lub b\u0142\u0105d kopiowania: {exc}",
        "daemon_on_log": "[SYSTEMD] Uruchomiono timer dobowy: vectorwallgen-auto.timer",
        "daemon_off_log": "[SYSTEMD] Zatrzymano timer dobowy.",
        "daemon_err_log": "[WARN] B\u0142\u0105d systemd --user: {exc}",
        "log_start": "[{tag}] Start: {engine} | {palette} | {w}\u00d7{h} | SEED #{seed}",
        "log_html": "[HTML] -> html/{name}.html",
        "log_png": "[PNG]  -> png/{name}.png",
        "log_svg": "[SVG]  -> svg/{name}.svg",
        "log_draft_ok": "[OK]   Gotowy podgl\u0105d HD ({w}\u00d7{h})",
        "log_no_rsvg": "[WARN] Brak 'rsvg-convert'. Zapisano SVG: {path}",
        "log_rsvg_err": "[ERR]  B\u0142\u0105d rsvg-convert: {err}",
        "log_set_wall": "[DESK] Ustawiono tapet\u0119 pulpitu: {path}",
        "log_set_wall_err": "[WARN] B\u0142\u0105d ustawiania tapety: {exc}",
        "log_out_dir": "[INFO] Katalog wyj\u015bciowy: {path}",
        "tag_draft": "DRAFT HD",
        "tag_pack": "PACK 5K+MOBILE",
        "tag_final": "FINAL",
        "tip_smart_pair": "Automatycznie dobiera harmonijn\u0105 palet\u0119 i seed dla wybranego silnika.",
        "tip_compare": "Prze\u0142\u0105cza podgl\u0105d podzielony A/B mi\u0119dzy poprzednim a aktualnym renderem.",
        "tip_copy_clip": "Kopiuje wyeksportowany plik PNG bezpo\u015brednio do schowka (wl-copy / xclip).",
        "tip_split": "Dzieli szerok\u0105 panoram\u0119 na 2 lub 3 osobne pliki PNG dla wielu monitor\u00f3w.",
        "cli_header": f"VectorWallGen // CLI GENERATOR v{APP_VERSION} (51 ENGINES)",
        "cli_prompt_engine": "Podaj nazw\u0119 silnika (np. map, astro, escher, pulsar) [Enter = map]: ",
        "cli_prompt_palette": "Podaj palet\u0119 (np. all, sol, luna, cyberpunk, all-24) [Enter = all]: ",
        "cli_prompt_width": "Szeroko\u015b\u0107 [Enter = 5120]: ",
        "cli_prompt_height": "Wysoko\u015b\u0107 [Enter = 2880]: ",
        "cli_prompt_seed": "Seed [Enter = losowy]: ",
        "cli_prompt_out": "Katalog wyj\u015bciowy [Enter = ~/.Pictures/Wallpapers]: ",
        "cli_unknown_engine": "[B\u0141\u0104D] Nieznany silnik: {engine}",
        "cli_custom_unsupported": "[WARN] Paleta 'custom' wymaga GUI; u\u017cyto 'sol'.",
    },
    "en": {
        "app_title": f"VectorWallGen // STUDIO v{APP_VERSION}",
        "tagline": f"STUDIO v{APP_VERSION}",
        "tab_studio": "\u2726 Studio",
        "tab_comp": "\u2699 Composition & FX",
        "tab_auto": "\u23f0 Automation & Presets",
        "btn_folder": "\U0001F4C1 Folder",
        "btn_setwall": "\U0001F5A5 Set wallpaper",
        "btn_copy_clip": "\U0001F4CB Copy PNG",
        "btn_open_html": "\U0001F310 HTML5",
        "btn_open_png": "\U0001F5BC PNG",
        "btn_save_preset": "\U0001F4BE Save",
        "btn_load_preset": "\U0001F4C2 Load",
        "btn_smart_pair": "\u2726 Smart Pair",
        "btn_randomize": "\U0001F3B2 Randomize",
        "sec_engine": "SIMULATION / ART ENGINE (51)",
        "sec_palette": "COLOR PALETTE (24 + CUSTOM)",
        "sec_res_seed": "RESOLUTION, MONITORS & SEED",
        "sec_kaleido": "SYMMETRY, ATMOSPHERE & SIGNATURE",
        "sec_html_fx": "HTML5 LIVE ENGINE & POST-PROCESSING",
        "sec_output": "MAIN OUTPUT DIRECTORY (AUTO: html/ png/ svg/)",
        "sec_curated": "CURATED STARTER PRESETS (12)",
        "sec_daemon": "DIURNAL DAEMON (SYSTEMD --USER)",
        "cat_all": "All",
        "cat_fav": "\u2605 Favorites",
        "cat_sci": "SCI",
        "cat_art": "ART",
        "cat_3d": "3D/Life",
        "cat_pro": "PRO",
        "gpx_none": "GPX track (optional for MAP): none",
        "gpx_loaded": "GPX: {name}",
        "btn_gpx": "Load .gpx",
        "custom_label": "Custom palette builder (click a color):",
        "btn_random_harmony": "\U0001F3A8 Random harmony",
        "lbl_bg": "Bg",
        "lbl_accent": "Accent",
        "lbl_secondary": "Secondary",
        "lbl_ink": "Ink",
        "custom_4hex": "4-HEX",
        "split_label": "Multi-monitor layout:",
        "split_1": "1\u00d7 Single",
        "split_2": "2\u00d7 Span",
        "split_3": "3\u00d7 Span",
        "sig_label": "Custom HUD footer signature (optional):",
        "sym_label": "Symmetry / Tessellation:",
        "sym_none": "None",
        "sym_mx": "Mirror X",
        "sym_my": "Mirror Y",
        "sym_quad": "Quad 4\u00d7",
        "sym_rosette": "Rosette 6\u00d7",
        "sym_octa": "Octagon 8\u00d7",
        "sym_tile": "Tile 2\u00d72",
        "mood_label": "Atmosphere / Lighting:",
        "mood_neutral": "Clean",
        "mood_golden": "Golden Hour",
        "mood_nocturne": "Nocturne",
        "mood_aurora": "Aurora",
        "mood_blueprint": "Blueprint",
        "stroke_label": "Vector line thickness:",
        "speed_label": "HTML5 animation speed:",
        "chk_html": "\U0001F310 Save live HTML5 wallpaper (html/ folder)",
        "chk_solar": "\u2600 Automatic day/night cycle in HTML",
        "chk_clock": "\U0001F552 Ambient astronomical HUD clock",
        "chk_glow": "\u2728 Neon / CRT glow",
        "chk_grain": "\U0001F39E Analog film grain / paper texture",
        "chk_clean": "\U0001F5BC Clean canvas mode (no HUD)",
        "chk_svg": "\U0001F4D0 Keep source SVG files",
        "daemon_desc": "Automatically rotates desktop wallpaper hourly following the solar cycle (SOL \u2192 MIDSOL \u2192 MIDLUNA \u2192 LUNA) on Wayland and X11.",
        "btn_daemon_on": "\u25b6 Enable systemd timer",
        "btn_daemon_off": "\u23f9 Disable timer",
        "daemon_active": "STATUS: ACTIVE (every 60 min)",
        "daemon_inactive": "STATUS: INACTIVE",
        "btn_draft": "\u26a1 Quick Preview HD  [Ctrl+D]",
        "btn_pack": "\U0001F4F1 5K + Mobile Pack",
        "btn_generate": "\u2726 GENERATE TO html/ png/ svg/  [Ctrl+G]",
        "btn_compare": "\u25eb Compare A/B",
        "zoom_fit": "Fit",
        "zoom_150": "150%",
        "zoom_200": "200%",
        "status_ready": "READY",
        "status_rendering": "RENDERING\u2026",
        "status_saved": "SAVED (#{n})",
        "status_preview": "PREVIEW HD (#{n})",
        "hist_label": "SESSION\nHISTORY",
        "canvas_ph_1": "VECTORWALLGEN // STUDIO v12.0",
        "canvas_ph_2": "Ctrl+D = Quick Preview  \u00b7  Ctrl+G = 5K Export  \u00b7  Ctrl+R = Randomize",
        "res_fhd": "FHD", "res_2k": "2K", "res_4k": "4K", "res_5k": "5K",
        "res_21x9": "21:9", "res_mobile": "Mobile",
        "dlg_save_preset": "Save Preset",
        "dlg_load_preset": "Load Preset",
        "dlg_gpx": "Choose GPX file",
        "dlg_gpx_filter": "GPX files",
        "dlg_all_files": "All",
        "dlg_preset_filter": "JSON preset",
        "err_bad_dims_title": "Invalid input",
        "err_bad_dims_msg": "Width, height and seed must be positive integers.",
        "err_preset_title": "Preset error",
        "err_preset_msg": "Could not load file: {exc}",
        "preset_saved_log": "[PRESET] Saved configuration: {path}",
        "preset_loaded_log": "[PRESET] Loaded: {name}",
        "pair_applied_log": "[PAIR] Matched: {engine} + {palette} | SEED #{seed}",
        "clip_copied_log": "[CLIP] Copied PNG image to system clipboard.",
        "clip_err_log": "[WARN] Missing wl-copy/xclip or clipboard error: {exc}",
        "daemon_on_log": "[SYSTEMD] Enabled diurnal timer: vectorwallgen-auto.timer",
        "daemon_off_log": "[SYSTEMD] Disabled diurnal timer.",
        "daemon_err_log": "[WARN] systemd --user error: {exc}",
        "log_start": "[{tag}] Start: {engine} | {palette} | {w}\u00d7{h} | SEED #{seed}",
        "log_html": "[HTML] -> html/{name}.html",
        "log_png": "[PNG]  -> png/{name}.png",
        "log_svg": "[SVG]  -> svg/{name}.svg",
        "log_draft_ok": "[OK]   HD preview ready ({w}\u00d7{h})",
        "log_no_rsvg": "[WARN] 'rsvg-convert' not found. Saved SVG only: {path}",
        "log_rsvg_err": "[ERR]  rsvg-convert failed: {err}",
        "log_set_wall": "[DESK] Set desktop wallpaper: {path}",
        "log_set_wall_err": "[WARN] Failed to set wallpaper: {exc}",
        "log_out_dir": "[INFO] Output directory: {path}",
        "tag_draft": "DRAFT HD",
        "tag_pack": "PACK 5K+MOBILE",
        "tag_final": "FINAL",
        "tip_smart_pair": "Automatically picks a harmonious palette and seed for the selected engine.",
        "tip_compare": "Toggles A/B split-screen comparison between the previous and current render.",
        "tip_copy_clip": "Copies the exported PNG directly to your clipboard (wl-copy / xclip).",
        "tip_split": "Slices a wide panorama into 2 or 3 seamless monitor PNGs.",
        "cli_header": f"VectorWallGen // CLI GENERATOR v{APP_VERSION} (51 ENGINES)",
        "cli_prompt_engine": "Engine name (e.g. map, astro, escher, pulsar) [Enter = map]: ",
        "cli_prompt_palette": "Palette (e.g. all, sol, luna, cyberpunk, all-24) [Enter = all]: ",
        "cli_prompt_width": "Width [Enter = 5120]: ",
        "cli_prompt_height": "Height [Enter = 2880]: ",
        "cli_prompt_seed": "Seed [Enter = random]: ",
        "cli_prompt_out": "Output directory [Enter = ~/.Pictures/Wallpapers]: ",
        "cli_unknown_engine": "[ERROR] Unknown engine: {engine}",
        "cli_custom_unsupported": "[WARN] 'custom' palette requires the GUI; falling back to 'sol'.",
    },
}

_SAFE_AMP_RE = re.compile(r"&(?!amp;|lt;|gt;|quot;|apos;|#\d+;|#x[0-9a-fA-F]+;)")
_STROKE_RE = re.compile(r'stroke-width="([0-9.]+)"')


def tr(key: str, **kw) -> str:
    bundle = STRINGS.get(LANG) or STRINGS["en"]
    raw = bundle.get(key) or STRINGS["en"].get(key) or key
    if kw:
        try:
            return raw.format(**kw)
        except (KeyError, IndexError):
            return raw
    return raw


def _loc(field):
    if isinstance(field, dict):
        return field.get(LANG) or field.get("en") or next(iter(field.values()), "")
    return field


CONFIG_DIR = os.path.expanduser("~/.config/vectorwallgen")
STATE_FILE = os.path.join(CONFIG_DIR, "state.json")


# ==============================================================================
#  STRUKTURA KATALOGÓW, WIELOMONITOROWY PODZIAŁ I SYSTEMD DAEMON
# ==============================================================================
def ensure_output_subdirs(base_dir: str) -> dict:
    base = os.path.expanduser(base_dir)
    dirs = {
        "base": base,
        "html": os.path.join(base, "html"),
        "png": os.path.join(base, "png"),
        "svg": os.path.join(base, "svg"),
    }
    for d in dirs.values():
        os.makedirs(d, exist_ok=True)
    return dirs


def resolve_output_suffix(dirs: dict, prefix: str, target_themes: list) -> str:
    def series_exists(suffix: str) -> bool:
        for t in target_themes:
            if os.path.exists(os.path.join(dirs["png"], f"{prefix}-{t}{suffix}.png")):
                return True
            if os.path.exists(os.path.join(dirs["svg"], f"{prefix}-{t}{suffix}.svg")):
                return True
            if os.path.exists(os.path.join(dirs["html"], f"{prefix}-{t}{suffix}.html")):
                return True
        return False

    if not series_exists(""):
        return ""
    counter = 1
    while series_exists(str(counter)):
        counter += 1
    return str(counter)


def split_panorama_png(png_path: str, cols: int) -> list:
    """Slice a panoramic PNG horizontally into `cols` monitor wallpapers."""
    if cols <= 1 or not HAS_PIL or not os.path.exists(png_path):
        return []
    out_paths = []
    base, ext = os.path.splitext(png_path)
    with Image.open(png_path) as im:
        w, h = im.size
        tile_w = w // cols
        for i in range(cols):
            x0 = i * tile_w
            x1 = w if i == cols - 1 else (i + 1) * tile_w
            crop = im.crop((x0, 0, x1, h))
            part_path = f"{base}-mon{i+1}{ext}"
            crop.save(part_path, "PNG")
            out_paths.append(part_path)
    return out_paths


def install_systemd_diurnal_timer(engine: str, width: int, height: int, out_dir: str,
                                  symmetry: str = "none", mood: str = "neutral"):
    sys_dir = os.path.expanduser("~/.config/systemd/user")
    os.makedirs(sys_dir, exist_ok=True)
    script_path = os.path.abspath(__file__)
    service_path = os.path.join(sys_dir, "vectorwallgen-auto.service")
    timer_path = os.path.join(sys_dir, "vectorwallgen-auto.timer")

    service_unit = (
        "[Unit]\n"
        "Description=VectorWallGen Diurnal Procedural Wallpaper Update\n\n"
        "[Service]\n"
        "Type=oneshot\n"
        f"ExecStart=/usr/bin/env python3 \"{script_path}\" --auto-wallpaper "
        f"--type {engine} --mode auto --symmetry {symmetry} --mood {mood} "
        f"--width {width} --height {height} --out \"{out_dir}\" --no-html\n"
    )
    timer_unit = (
        "[Unit]\n"
        "Description=Run VectorWallGen Diurnal Wallpaper Update Hourly\n\n"
        "[Timer]\n"
        "OnCalendar=hourly\n"
        "OnBootSec=2min\n"
        "Persistent=true\n\n"
        "[Install]\n"
        "WantedBy=timers.target\n"
    )
    with open(service_path, "w", encoding="utf-8") as fh:
        fh.write(service_unit)
    with open(timer_path, "w", encoding="utf-8") as fh:
        fh.write(timer_unit)

    subprocess.run(["systemctl", "--user", "daemon-reload"], check=True)
    subprocess.run(["systemctl", "--user", "enable", "--now", "vectorwallgen-auto.timer"], check=True)


def remove_systemd_diurnal_timer():
    subprocess.run(["systemctl", "--user", "disable", "--now", "vectorwallgen-auto.timer"], check=False)


def is_systemd_timer_active() -> bool:
    try:
        res = subprocess.run(
            ["systemctl", "--user", "is-active", "vectorwallgen-auto.timer"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=3)
        return res.stdout.strip() == "active"
    except Exception:
        return False


def run_environment_diagnostics() -> str:
    rsvg = shutil.which("rsvg-convert") or "MISSING"
    wl_copy = shutil.which("wl-copy") or shutil.which("xclip") or "MISSING"
    de = os.environ.get("XDG_CURRENT_DESKTOP", "unknown")
    session = os.environ.get("XDG_SESSION_TYPE", "unknown")
    lines = [
        f"VectorWallGen v{APP_VERSION} — Environment Check",
        f"  Python:        {sys.version.split()[0]}",
        f"  Desktop / Env: {de} ({session})",
        f"  tkinter (GUI): {'OK' if HAS_TK else 'MISSING'}",
        f"  rsvg-convert:  {rsvg}",
        f"  numpy accel:   {'OK' if HAS_NUMPY else 'stdlib fallback'}",
        f"  Pillow (PIL):  {'OK' if HAS_PIL else 'stdlib fallback'}",
        f"  Clipboard CLI: {wl_copy}",
    ]
    return "\n".join(lines)


# ==============================================================================
#  NARZĘDZIA GEOMETRYCZNE, GPX, NUMERYCZNE I WYKRESY HUD (Z AUTO-DOPASOWANIEM)
# ==============================================================================
def load_gpx_points(gpx_path: str) -> list:
    if not gpx_path or not os.path.exists(gpx_path):
        return []
    try:
        tree = ET.parse(gpx_path)
        root = tree.getroot()
        pts = []
        for elem in root.iter():
            if elem.tag.endswith("trkpt") or elem.tag.endswith("rtept") or elem.tag.endswith("wpt"):
                lat = float(elem.attrib.get("lat", 0))
                lon = float(elem.attrib.get("lon", 0))
                ele = 1000.0
                for child in elem:
                    if child.tag.endswith("ele") and child.text:
                        ele = float(child.text)
                pts.append((lon, lat, ele))
        if len(pts) < 2:
            return []
        lons = [p[0] for p in pts]
        lats = [p[1] for p in pts]
        min_x, max_x = min(lons), max(lons)
        min_y, max_y = min(lats), max(lats)
        span_x = max(1e-6, max_x - min_x)
        span_y = max(1e-6, max_y - min_y)
        return [(0.12 + ((lon - min_x) / span_x) * 0.76, 0.88 - ((lat - min_y) / span_y) * 0.76, ele) for lon, lat, ele in pts]
    except Exception:
        return []


def interp(p1, p2, v1, v2, level):
    dv = v2 - v1
    t = 0.5 if abs(dv) < 1e-9 else max(0.0, min(1.0, (level - v1) / dv))
    return (p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1]))


_MS_TABLE = {
    1: [(3, 2)], 2: [(2, 1)], 3: [(3, 1)], 4: [(0, 1)],
    5: [(3, 0), (2, 1)], 6: [(0, 2)], 7: [(3, 0)], 8: [(0, 3)],
    9: [(0, 2)], 10: [(0, 1), (3, 2)], 11: [(0, 1)], 12: [(1, 3)],
    13: [(1, 2)], 14: [(2, 3)],
}


def marching_squares(grid, width, height, level):
    if HAS_NUMPY:
        arr = np.asarray(grid, dtype=np.float64)
        ny = arr.shape[0] - 1
        nx = arr.shape[1] - 1
        dx = width / nx
        dy = height / ny
        v0 = arr[:-1, :-1]
        v1 = arr[:-1, 1:]
        v2 = arr[1:, 1:]
        v3 = arr[1:, :-1]
        idx = ((v0 >= level).astype(np.uint8) << 3) | \
              ((v1 >= level).astype(np.uint8) << 2) | \
              ((v2 >= level).astype(np.uint8) << 1) | \
              (v3 >= level).astype(np.uint8)
        active = np.argwhere((idx != 0) & (idx != 15))
        segments = []
        for j, i in active:
            c_idx = int(idx[j, i])
            x0, x1 = float(i * dx), float((i + 1) * dx)
            y0, y1 = float(j * dy), float((j + 1) * dy)
            a, b, c, d = float(v0[j, i]), float(v1[j, i]), float(v2[j, i]), float(v3[j, i])
            pts = {
                0: interp((x0, y0), (x1, y0), a, b, level),
                1: interp((x1, y0), (x1, y1), b, c, level),
                2: interp((x0, y1), (x1, y1), d, c, level),
                3: interp((x0, y0), (x0, y1), a, d, level),
            }
            for e1, e2 in _MS_TABLE[c_idx]:
                segments.append((pts[e1], pts[e2]))
        return segments

    ny = len(grid) - 1
    nx = len(grid[0]) - 1
    dx = width / nx
    dy = height / ny
    segments = []
    for j in range(ny):
        y0, y1 = j * dy, (j + 1) * dy
        row0, row1 = grid[j], grid[j + 1]
        for i in range(nx):
            v0, v1, v2, v3 = row0[i], row0[i + 1], row1[i + 1], row1[i]
            idx = (8 if v0 >= level else 0) | (4 if v1 >= level else 0) | (2 if v2 >= level else 0) | (1 if v3 >= level else 0)
            if idx == 0 or idx == 15:
                continue
            x0, x1 = i * dx, (i + 1) * dx
            pts = {
                0: interp((x0, y0), (x1, y0), v0, v1, level),
                1: interp((x1, y0), (x1, y1), v1, v2, level),
                2: interp((x0, y1), (x1, y1), v3, v2, level),
                3: interp((x0, y0), (x0, y1), v0, v3, level),
            }
            for e1, e2 in _MS_TABLE[idx]:
                segments.append((pts[e1], pts[e2]))
    return segments


def chain_segments(segments):
    def q(pt):
        return (round(pt[0], 1), round(pt[1], 1))

    adj = {}
    for idx, (a, b) in enumerate(segments):
        qa, qb = q(a), q(b)
        if qa != qb:
            adj.setdefault(qa, []).append((idx, qb))
            adj.setdefault(qb, []).append((idx, qa))

    used = set()
    polylines = []
    for start_idx, (a, b) in enumerate(segments):
        if start_idx in used:
            continue
        qa, qb = q(a), q(b)
        if qa == qb:
            continue
        used.add(start_idx)
        chain = [qa, qb]
        for direction, start_node in ((True, qb), (False, qa)):
            curr = start_node
            while True:
                nxt = None
                for seg_i, other in adj.get(curr, ()):
                    if seg_i not in used:
                        used.add(seg_i)
                        nxt = other
                        break
                if nxt is None:
                    break
                if direction:
                    chain.append(nxt)
                else:
                    chain.insert(0, nxt)
                curr = nxt
        if len(chain) >= 3:
            polylines.append(chain)
    return polylines


def catmull_rom_svg(pts, closed=False, tension=0.5):
    n = len(pts)
    if n < 2:
        return ""
    if n == 2:
        return f"M {pts[0][0]:.1f},{pts[0][1]:.1f} L {pts[1][0]:.1f},{pts[1][1]:.1f}"

    d = [f"M {pts[0][0]:.1f},{pts[0][1]:.1f}"]
    limit = n if closed else n - 1
    for i in range(limit):
        p0 = pts[(i - 1) % n] if closed else pts[max(0, i - 1)]
        p1 = pts[i % n]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if closed else pts[min(n - 1, i + 2)]

        c1x = p1[0] + (p2[0] - p0[0]) * (tension / 3.0)
        c1y = p1[1] + (p2[1] - p0[1]) * (tension / 3.0)
        c2x = p2[0] - (p3[0] - p1[0]) * (tension / 3.0)
        c2y = p2[1] - (p3[1] - p1[1]) * (tension / 3.0)
        d.append(f"C {c1x:.1f},{c1y:.1f} {c2x:.1f},{c2y:.1f} {p2[0]:.1f},{p2[1]:.1f}")
    if closed:
        d.append("Z")
    return " ".join(d)


def hash2d(ix: int, iy: int, seed: int) -> float:
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0x7FFFFFFF) / 2147483647.0


def value_noise_2d(x: float, y: float, seed: int) -> float:
    ix = math.floor(x)
    iy = math.floor(y)
    fx = x - ix
    fy = y - iy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)

    a = hash2d(ix, iy, seed)
    b = hash2d(ix + 1, iy, seed)
    c = hash2d(ix, iy + 1, seed)
    d = hash2d(ix + 1, iy + 1, seed)
    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy


def fbm_2d(x: float, y: float, seed: int, octaves: int = 4) -> float:
    val = 0.0
    amp = 0.5
    freq = 1.0
    for o in range(octaves):
        val += amp * value_noise_2d(x * freq, y * freq, seed + o * 101)
        freq *= 2.03
        amp *= 0.5
    return val


def curl_noise_2d(x: float, y: float, seed: int) -> tuple:
    eps = 0.015
    n_y1 = fbm_2d(x, y + eps, seed, 3)
    n_y0 = fbm_2d(x, y - eps, seed, 3)
    n_x1 = fbm_2d(x + eps, y, seed, 3)
    n_x0 = fbm_2d(x - eps, y, seed, 3)
    dx = (n_y1 - n_y0) / (2.0 * eps)
    dy = -(n_x1 - n_x0) / (2.0 * eps)
    mag = math.hypot(dx, dy) + 1e-8
    return dx / mag, dy / mag


def generate_name(rng: random.Random, syllables=3) -> str:
    starts = ["AL", "VAL", "KOR", "THAL", "NOR", "SOL", "VEL", "DRA", "MYR", "AET", "ZEN", "KAI", "OR", "SIL", "TAR", "LOM", "KRY", "VOS", "HYP", "XEN"]
    mids = ["EN", "AR", "IA", "OR", "UL", "AN", "IS", "ET", "OS", "AE", "IN", "UR", "EL", "OM", "YX", "AL"]
    ends = ["IA", "ON", "OR", "IS", "GARD", "HEIM", "DOR", "VIK", "POL", "THIA", "MAR", "LAND", "VA", "NA", "PRIME", "IX", "OS", "TH"]
    if syllables == 2:
        return rng.choice(starts) + rng.choice(ends)
    return rng.choice(starts) + rng.choice(mids) + rng.choice(ends)


def _fit_hud_width(base_pw: int, sc: float, title: str, subtitle_lines: list,
                   title_px: float = 9.5, sub_px: float = 8.0, extra_right_px: float = 0.0) -> int:
    t_font = max(8, int(title_px * sc))
    s_font = max(7, int(sub_px * sc))
    pad_x = int(28 * sc) + int(extra_right_px * sc)
    title_w = len(title) * (t_font * 0.63 + 0.85)
    sub_w = max((len(line) * (s_font * 0.63) for line in subtitle_lines), default=0.0)
    return max(base_pw, int(math.ceil(max(title_w, sub_w) + pad_x)))


def build_hud_bars(px0, py0, pw, ph, sc, palette, values, title, subtitle):
    pw = _fit_hud_width(pw, sc, title, [subtitle])
    bar_area_x = px0 + int(14 * sc)
    bar_area_w = pw - int(28 * sc)
    base_y = py0 + ph - int(24 * sc)
    max_bar_h = int(42 * sc)
    n = max(1, len(values))
    step = bar_area_w / n
    bw = max(2.0 * sc, step * 0.68)

    out = [
        f'<rect x="{px0}" y="{py0}" width="{pw}" height="{ph}" fill="{palette["bg_edge"]}" fill-opacity="0.84" stroke="{palette["frame"]}" stroke-width="{1.0*sc:.2f}"/>',
        f'<line x1="{bar_area_x}" y1="{base_y}" x2="{bar_area_x + bar_area_w}" y2="{base_y}" stroke="{palette["grid"]}" stroke-width="{0.8*sc:.2f}"/>',
    ]
    max_v = max(values) if values and max(values) > 0 else 1.0
    for idx, val in enumerate(values):
        norm = max(0.05, min(1.0, val / max_v))
        bh = norm * max_bar_h
        bx = bar_area_x + idx * step + (step - bw) * 0.5
        by = base_y - bh
        col = palette["accent"] if norm > 0.78 else palette["secondary"]
        op = "0.88" if norm > 0.78 else "0.56"
        out.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{col}" opacity="{op}"/>')

    out.append(f'<text x="{px0+int(12*sc)}" y="{py0+int(17*sc)}" font-family="JetBrains Mono, monospace" font-size="{max(8,int(9.5*sc))}" font-weight="700" fill="{palette["accent"]}" letter-spacing="0.8">{title}</text>')
    out.append(f'<text x="{px0+int(12*sc)}" y="{py0+ph-int(8*sc)}" font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.0*sc))}" fill="{palette["text"]}" opacity="0.78">{subtitle}</text>')
    return "".join(out)


def build_hud_curve(px0, py0, pw, ph, sc, palette, series_list, title, subtitle, fill_first=True):
    pw = _fit_hud_width(pw, sc, title, [subtitle])
    ax0 = px0 + int(14 * sc)
    aw = pw - int(28 * sc)
    ay_top = py0 + int(24 * sc)
    ay_bot = py0 + ph - int(22 * sc)
    ah = max(10.0, ay_bot - ay_top)

    out = [
        f'<rect x="{px0}" y="{py0}" width="{pw}" height="{ph}" fill="{palette["bg_edge"]}" fill-opacity="0.84" stroke="{palette["frame"]}" stroke-width="{1.0*sc:.2f}"/>',
        f'<line x1="{ax0}" y1="{ay_bot}" x2="{ax0 + aw}" y2="{ay_bot}" stroke="{palette["grid"]}" stroke-width="{0.8*sc:.2f}"/>',
        f'<line x1="{ax0}" y1="{(ay_top+ay_bot)*0.5:.1f}" x2="{ax0 + aw}" y2="{(ay_top+ay_bot)*0.5:.1f}" stroke="{palette["grid"]}" stroke-width="{0.5*sc:.2f}" stroke-dasharray="2,3"/>',
    ]
    for s_idx, (vals, col, sw_m) in enumerate(series_list):
        if len(vals) < 2:
            continue
        vmin, vmax = min(vals), max(vals)
        span = (vmax - vmin) if abs(vmax - vmin) > 1e-9 else 1.0
        pts = []
        for i, v in enumerate(vals):
            px = ax0 + (i / (len(vals) - 1)) * aw
            py = ay_bot - ((v - vmin) / span) * ah
            pts.append((px, py))
        if s_idx == 0 and fill_first:
            poly = [f"{ax0:.1f},{ay_bot:.1f}"] + [f"{x:.1f},{y:.1f}" for x, y in pts] + [f"{ax0+aw:.1f},{ay_bot:.1f}"]
            out.append(f'<polygon points="{" ".join(poly)}" fill="{col}" opacity="0.18"/>')
        out.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in pts)}" fill="none" stroke="{col}" stroke-width="{sw_m*sc:.2f}"/>')

    out.append(f'<text x="{px0+int(12*sc)}" y="{py0+int(17*sc)}" font-family="JetBrains Mono, monospace" font-size="{max(8,int(9.5*sc))}" font-weight="700" fill="{palette["accent"]}" letter-spacing="0.8">{title}</text>')
    out.append(f'<text x="{px0+int(12*sc)}" y="{py0+ph-int(8*sc)}" font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.0*sc))}" fill="{palette["text"]}" opacity="0.78">{subtitle}</text>')
    return "".join(out)


def build_hud_scatter(px0, py0, pw, ph, sc, palette, points, title, subtitle):
    pw = _fit_hud_width(pw, sc, title, [subtitle])
    ax0 = px0 + int(14 * sc)
    aw = pw - int(28 * sc)
    ay_top = py0 + int(24 * sc)
    ay_bot = py0 + ph - int(22 * sc)
    ah = max(10.0, ay_bot - ay_top)

    out = [
        f'<rect x="{px0}" y="{py0}" width="{pw}" height="{ph}" fill="{palette["bg_edge"]}" fill-opacity="0.84" stroke="{palette["frame"]}" stroke-width="{1.0*sc:.2f}"/>',
        f'<line x1="{ax0}" y1="{ay_bot}" x2="{ax0 + aw}" y2="{ay_bot}" stroke="{palette["grid"]}" stroke-width="{0.8*sc:.2f}"/>',
        f'<line x1="{ax0}" y1="{ay_top}" x2="{ax0}" y2="{ay_bot}" stroke="{palette["grid"]}" stroke-width="{0.8*sc:.2f}"/>',
    ]
    for nx_p, ny_p, col, rad in points:
        sx = ax0 + max(0.0, min(1.0, nx_p)) * aw
        sy = ay_bot - max(0.0, min(1.0, ny_p)) * ah
        out.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{rad*sc:.2f}" fill="{col}" opacity="0.82"/>')

    out.append(f'<text x="{px0+int(12*sc)}" y="{py0+int(17*sc)}" font-family="JetBrains Mono, monospace" font-size="{max(8,int(9.5*sc))}" font-weight="700" fill="{palette["accent"]}" letter-spacing="0.8">{title}</text>')
    out.append(f'<text x="{px0+int(12*sc)}" y="{py0+ph-int(8*sc)}" font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.0*sc))}" fill="{palette["text"]}" opacity="0.78">{subtitle}</text>')
    return "".join(out)


def build_hud_radar(px0, py0, pw, ph, sc, palette, values, title, subtitle):
    lines = subtitle.split(" // ")
    pw = _fit_hud_width(pw, sc, title, lines[:3], extra_right_px=96.0)
    rcx = px0 + pw - int(58 * sc)
    rcy = py0 + ph * 0.52
    rr = int(34 * sc)
    out = [
        f'<rect x="{px0}" y="{py0}" width="{pw}" height="{ph}" fill="{palette["bg_edge"]}" fill-opacity="0.84" stroke="{palette["frame"]}" stroke-width="{1.0*sc:.2f}"/>',
    ]
    for mult in (0.35, 0.70, 1.0):
        out.append(f'<circle cx="{rcx:.1f}" cy="{rcy:.1f}" r="{rr*mult:.1f}" fill="none" stroke="{palette["grid"]}" stroke-width="{0.65*sc:.2f}" stroke-dasharray="2,2"/>')
    n = max(3, len(values))
    max_v = max(values) if values and max(values) > 0 else 1.0
    poly_pts = []
    for i, v in enumerate(values):
        ang = (i / n) * math.pi * 2 - math.pi * 0.5
        norm = max(0.15, min(1.0, v / max_v))
        px = rcx + math.cos(ang) * rr * norm
        py = rcy + math.sin(ang) * rr * norm
        poly_pts.append(f"{px:.1f},{py:.1f}")
        out.append(f'<line x1="{rcx:.1f}" y1="{rcy:.1f}" x2="{rcx + math.cos(ang)*rr:.1f}" y2="{rcy + math.sin(ang)*rr:.1f}" stroke="{palette["grid"]}" stroke-width="{0.5*sc:.2f}" opacity="0.6"/>')
    out.append(f'<polygon points="{" ".join(poly_pts)}" fill="{palette["accent"]}" fill-opacity="0.28" stroke="{palette["accent"]}" stroke-width="{1.2*sc:.2f}"/>')
    out.append(f'<text x="{px0+int(12*sc)}" y="{py0+int(18*sc)}" font-family="JetBrains Mono, monospace" font-size="{max(8,int(9.5*sc))}" font-weight="700" fill="{palette["accent"]}" letter-spacing="0.8">{title}</text>')
    for idx_l, ln in enumerate(lines[:3]):
        out.append(f'<text x="{px0+int(12*sc)}" y="{py0+int((36 + idx_l*15)*sc)}" font-family="JetBrains Mono, monospace" font-size="{max(7,int(8.0*sc))}" fill="{palette["text"]}" opacity="0.80">{ln}</text>')
    return "".join(out)


# ==============================================================================
#  SZABLONY BAZOWE SVG
# ==============================================================================
def svg_header_and_frame(W, H, sc, margin, palette):
    grid_step = max(90, int(180 * sc))
    cols = list(range(margin + grid_step, W - margin, grid_step))
    rows = list(range(margin + grid_step, H - margin, grid_step))

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        "<defs>",
        '  <radialGradient id="paperVignette" cx="50%" cy="46%" r="76%">',
        f'    <stop offset="0%" stop-color="{palette["bg_center"]}"/>',
        f'    <stop offset="62%" stop-color="{palette["bg_mid"]}"/>',
        f'    <stop offset="100%" stop-color="{palette["bg_edge"]}"/>',
        "  </radialGradient>",
        '  <pattern id="microDot" width="24" height="24" patternUnits="userSpaceOnUse">',
        f'    <circle cx="12" cy="12" r="{0.70 * sc:.2f}" fill="{palette["grid"]}" opacity="0.24"/>',
        "  </pattern>",
        '  <pattern id="diagHatch" width="12" height="12" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">',
        f'    <line x1="0" y1="0" x2="0" y2="12" stroke="{palette["grid"]}" stroke-width="{0.7*sc:.2f}" opacity="0.28"/>',
        "  </pattern>",
        '  <clipPath id="mapBounds">',
        f'    <rect x="{margin}" y="{margin}" width="{W - 2*margin}" height="{H - 2*margin}"/>',
        "  </clipPath>",
        "</defs>",
        f'<rect width="{W}" height="{H}" fill="url(#paperVignette)"/>',
        f'<rect width="{W}" height="{H}" fill="url(#microDot)"/>',
    ]

    parts.append(f'<g stroke="{palette["grid"]}" stroke-width="{0.4 * sc:.2f}" opacity="0.20" stroke-dasharray="2,4">')
    half = grid_step // 2
    for x in range(margin + half, W - margin, grid_step):
        parts.append(f'  <line x1="{x}" y1="{margin}" x2="{x}" y2="{H - margin}"/>')
    for y in range(margin + half, H - margin, grid_step):
        parts.append(f'  <line x1="{margin}" y1="{y}" x2="{W - margin}" y2="{y}"/>')
    parts.append("</g>")

    parts.append(f'<g stroke="{palette["grid"]}" stroke-width="{0.8 * sc:.2f}" opacity="0.40">')
    for x in cols:
        parts.append(f'  <line x1="{x}" y1="{margin}" x2="{x}" y2="{H - margin}"/>')
    for y in rows:
        parts.append(f'  <line x1="{margin}" y1="{y}" x2="{W - margin}" y2="{y}"/>')
    parts.append("</g>")

    font_xs = max(8, int(10 * sc))
    parts.append(f'<g font-family="JetBrains Mono, monospace" font-size="{font_xs}" fill="{palette["text"]}" opacity="0.54">')
    x_edges = [margin] + cols + [W - margin]
    y_edges = [margin] + rows + [H - margin]
    for idx_c in range(len(x_edges) - 1):
        cx_lbl = (x_edges[idx_c] + x_edges[idx_c + 1]) * 0.5
        col_letter = chr(65 + (idx_c % 26))
        parts.append(f'  <text x="{cx_lbl:.1f}" y="{margin - int(13 * sc)}" text-anchor="middle">{col_letter}-{idx_c+1:02d}</text>')
        parts.append(f'  <text x="{cx_lbl:.1f}" y="{H - margin + int(21 * sc)}" text-anchor="middle">{100 + idx_c * 15}E</text>')
    for idx_r in range(len(y_edges) - 1):
        cy_lbl = (y_edges[idx_r] + y_edges[idx_r + 1]) * 0.5 + 3
        parts.append(f'  <text x="{margin - int(13 * sc)}" y="{cy_lbl:.1f}" text-anchor="end">{idx_r+1:02d}</text>')
        parts.append(f'  <text x="{W - margin + int(13 * sc)}" y="{cy_lbl:.1f}" text-anchor="start">{900 - idx_r * 15}N</text>')
    parts.append("</g>")

    cross_arm = 6 * sc
    parts.append(f'<g stroke="{palette["cross"]}" stroke-width="{1.0 * sc:.2f}" opacity="0.52">')
    for x in cols:
        for y in rows:
            parts.append(f'  <line x1="{x - cross_arm:.1f}" y1="{y}" x2="{x + cross_arm:.1f}" y2="{y}"/>')
            parts.append(f'  <line x1="{x}" y1="{y - cross_arm:.1f}" x2="{x}" y2="{y + cross_arm:.1f}"/>')
    parts.append("</g>")

    return parts


def svg_footer_hud(W, H, sc, margin, palette, seed, mode_tag, bl_line1, bl_line2, br_line2, left_widget_svg=""):
    parts = ['<g id="hud-chrome">']
    parts.append(
        f'<rect x="{margin}" y="{margin}" width="{W - 2*margin}" height="{H - 2*margin}" '
        f'fill="none" stroke="{palette["frame"]}" stroke-width="{1.3 * sc:.2f}" opacity="0.72"/>'
    )
    outer_off = int(8 * sc)
    parts.append(
        f'<rect x="{margin - outer_off}" y="{margin - outer_off}" '
        f'width="{W - 2*(margin - outer_off)}" height="{H - 2*(margin - outer_off)}" '
        f'fill="none" stroke="{palette["frame"]}" stroke-width="{0.75 * sc:.2f}" opacity="0.46"/>'
    )
    reg_r = 11 * sc
    for rx, ry in [(margin - outer_off, margin - outer_off), (W - margin + outer_off, margin - outer_off),
                   (margin - outer_off, H - margin + outer_off), (W - margin + outer_off, H - margin + outer_off)]:
        parts.append(f'<circle cx="{rx}" cy="{ry}" r="{reg_r:.1f}" fill="none" stroke="{palette["accent"]}" stroke-width="{0.8*sc:.2f}" opacity="0.65"/>')

    tick_step = max(12, int(20 * sc))
    parts.append(f'<g stroke="{palette["frame"]}" stroke-width="{0.7 * sc:.2f}" opacity="0.52">')
    for idx_x, x in enumerate(range(margin, W - margin + 1, tick_step)):
        t_len = outer_off if idx_x % 5 == 0 else outer_off * 0.55
        parts.append(f'  <line x1="{x}" y1="{margin - t_len:.1f}" x2="{x}" y2="{margin}"/>')
        parts.append(f'  <line x1="{x}" y1="{H - margin}" x2="{x}" y2="{H - margin + t_len:.1f}"/>')
    for idx_y, y in enumerate(range(margin, H - margin + 1, tick_step)):
        t_len = outer_off if idx_y % 5 == 0 else outer_off * 0.55
        parts.append(f'  <line x1="{margin - t_len:.1f}" y1="{y}" x2="{margin}" y2="{y}"/>')
        parts.append(f'  <line x1="{W - margin}" y1="{y}" x2="{W - margin + t_len:.1f}" y2="{y}"/>')
    parts.append("</g>")

    if left_widget_svg:
        parts.append(left_widget_svg)

    hud_w = _fit_hud_width(
        int(345 * sc), sc, palette["celestial_title"], [palette["celestial_meta"]], extra_right_px=64.0
    )
    hud_h = int(106 * sc)
    hx = W - margin - hud_w - int(22 * sc)
    hy = margin + int(22 * sc)
    parts.append(
        f'<rect x="{hx}" y="{hy}" width="{hud_w}" height="{hud_h}" '
        f'fill="{palette["bg_edge"]}" fill-opacity="0.84" stroke="{palette["frame"]}" stroke-width="{1.0 * sc:.2f}"/>'
    )
    hor_y = hy + int(60 * sc)
    arc_w = hud_w - int(84 * sc)
    parts.append(
        f'<line x1="{hx + int(12*sc)}" y1="{hor_y}" x2="{hx + int(12*sc) + arc_w}" y2="{hor_y}" '
        f'stroke="{palette["grid"]}" stroke-width="{0.9 * sc:.2f}" stroke-dasharray="3,2"/>'
    )
    orb_pts = []
    for k in range(36):
        t = k / 35.0
        ox = hx + int(14 * sc) + t * (arc_w - int(4 * sc))
        oy = hor_y - math.sin(t * math.pi * 2 - 0.6) * int(22 * sc)
        orb_pts.append(f"{ox:.1f},{oy:.1f}")
    parts.append(f'<polyline points="{" ".join(orb_pts)}" fill="none" stroke="{palette["secondary"]}" stroke-width="{1.05 * sc:.2f}" opacity="0.68"/>')
    sun_t = palette["orb_pos"]
    sx_pos = hx + int(14 * sc) + sun_t * (arc_w - int(4 * sc))
    sy_pos = hor_y - math.sin(sun_t * math.pi * 2 - 0.6) * int(22 * sc)
    parts.append(f'<circle cx="{sx_pos:.1f}" cy="{sy_pos:.1f}" r="{7.5 * sc:.2f}" fill="{palette["accent"]}" opacity="0.32"/>')
    parts.append(f'<circle cx="{sx_pos:.1f}" cy="{sy_pos:.1f}" r="{3.5 * sc:.2f}" fill="{palette["accent"]}"/>')

    disc_x = hx + hud_w - int(36 * sc)
    disc_y = hy + int(52 * sc)
    disc_r = 17 * sc
    parts.append(f'<circle cx="{disc_x:.1f}" cy="{disc_y:.1f}" r="{disc_r:.1f}" fill="none" stroke="{palette["accent"]}" stroke-width="{1.2*sc:.2f}"/>')
    parts.append(f'<circle cx="{disc_x:.1f}" cy="{disc_y:.1f}" r="{disc_r*0.72:.1f}" fill="{palette["accent"]}" opacity="{palette["disc_fill_op"]}"/>')
    parts.append(f'<line x1="{disc_x - disc_r - 4*sc:.1f}" y1="{disc_y:.1f}" x2="{disc_x + disc_r + 4*sc:.1f}" y2="{disc_y:.1f}" stroke="{palette["grid"]}" stroke-width="{0.6*sc:.2f}"/>')
    parts.append(f'<line x1="{disc_x:.1f}" y1="{disc_y - disc_r - 4*sc:.1f}" x2="{disc_x:.1f}" y2="{disc_y + disc_r + 4*sc:.1f}" stroke="{palette["grid"]}" stroke-width="{0.6*sc:.2f}"/>')

    parts.append(
        f'<text x="{hx + int(12*sc)}" y="{hy + int(17*sc)}" font-family="JetBrains Mono, monospace" '
        f'font-size="{max(8, int(9.5*sc))}" font-weight="700" fill="{palette["accent"]}" letter-spacing="1.1">'
        f'{palette["celestial_title"]}</text>'
    )
    parts.append(
        f'<text x="{hx + int(12*sc)}" y="{hy + hud_h - int(9*sc)}" font-family="JetBrains Mono, monospace" '
        f'font-size="{max(7, int(8.2*sc))}" fill="{palette["text"]}" opacity="0.78" letter-spacing="0.8">'
        f'{palette["celestial_meta"]}</text>'
    )

    nx, ny = margin + int(38 * sc), H - margin - int(44 * sc)
    r_comp = 19 * sc
    parts.append(f'<circle cx="{nx}" cy="{ny}" r="{r_comp:.1f}" fill="none" stroke="{palette["frame"]}" stroke-width="{0.95*sc:.2f}" opacity="0.65"/>')
    parts.append(f'<line x1="{nx}" y1="{ny + r_comp + 4*sc}" x2="{nx}" y2="{ny - r_comp - 6*sc}" stroke="{palette["accent"]}" stroke-width="{1.4*sc:.2f}"/>')
    parts.append(f'<line x1="{nx - r_comp}" y1="{ny}" x2="{nx + r_comp}" y2="{ny}" stroke="{palette["frame"]}" stroke-width="{0.8*sc:.2f}" opacity="0.65"/>')
    parts.append(
        f'<polygon points="{nx},{ny - r_comp - 9*sc:.1f} {nx - 4*sc:.1f},{ny - r_comp + 1*sc:.1f} '
        f'{nx + 4*sc:.1f},{ny - r_comp + 1*sc:.1f}" fill="{palette["accent"]}"/>'
    )

    tx_bl = nx + int(32 * sc)
    parts.append(
        f'<text x="{tx_bl}" y="{ny - int(8*sc)}" font-family="JetBrains Mono, monospace" '
        f'font-size="{max(9, int(11*sc))}" font-weight="700" fill="{palette["text"]}" opacity="0.88" letter-spacing="1.3">'
        f'{bl_line1}</text>'
    )
    parts.append(
        f'<text x="{tx_bl}" y="{ny + int(9*sc)}" font-family="JetBrains Mono, monospace" '
        f'font-size="{max(8, int(9.5*sc))}" fill="{palette["secondary"]}" opacity="0.82" letter-spacing="1.0">'
        f'{bl_line2}</text>'
    )

    br_line1 = f'{palette["label"]} // [{mode_tag}]'
    br_full2 = f"SEED #{seed}  //  {W}×{H}  //  {br_line2}"
    bar_w = _fit_hud_width(int(345 * sc), sc, br_line1, [br_full2], title_px=12.5, sub_px=10.5, extra_right_px=12.0)
    lx = W - margin - bar_w - int(22 * sc)
    ly = H - margin - int(38 * sc)
    parts.append(f'<line x1="{lx}" y1="{ly}" x2="{lx + bar_w}" y2="{ly}" stroke="{palette["text"]}" stroke-width="{1.25*sc:.2f}" opacity="0.65"/>')
    for idx_t in range(5):
        tx_pos = lx + (bar_w * idx_t) / 4.0
        parts.append(f'<line x1="{tx_pos:.1f}" y1="{ly - 5*sc:.1f}" x2="{tx_pos:.1f}" y2="{ly + 5*sc:.1f}" stroke="{palette["text"]}" stroke-width="{1.25*sc:.2f}" opacity="0.65"/>')

    parts.append(
        f'<text x="{lx}" y="{ly - int(12*sc)}" font-family="JetBrains Mono, monospace" '
        f'font-size="{max(9, int(11.5*sc))}" font-weight="700" fill="{palette["accent"]}" letter-spacing="1.5">'
        f'{br_line1}</text>'
    )
    parts.append(
        f'<text x="{lx}" y="{ly + int(20*sc)}" font-family="JetBrains Mono, monospace" '
        f'font-size="{max(8, int(9.5*sc))}" fill="{palette["secondary"]}" opacity="0.82" letter-spacing="1.1">'
        f'{br_full2}</text>'
    )

    parts.append("</g></svg>")
    return parts


class CanvasComposer:
    def __init__(self, W: int, H: int, seed: int, palette: dict, style: str, title: str, subtitle: str):
        self.W = W
        self.H = H
        self.seed = seed
        self.pal = palette
        self.style = style
        self.title = title
        self.subtitle = subtitle
        self.sc = min(W / 2560.0, H / 1440.0)

        if style == "fullbleed":
            self.margin = 0
        elif style == "gallery":
            self.margin = int(96 * self.sc)
        else:
            self.margin = int(68 * self.sc)

        self.x0 = self.margin
        self.y0 = self.margin
        self.cw = W - 2 * self.margin
        self.ch = H - 2 * self.margin
        self.defs = []
        self.layers = []

    def add(self, xml: str):
        self.layers.append(xml)

    def render(self, out_svg: str):
        W, H, sc, p = self.W, self.H, self.sc, self.pal
        bg_inner = p.get("bg_inner", p["bg_mid"])
        ink = p.get("ink", p["text"])
        muted = p.get("muted", p["grid"])

        out = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
            "<defs>",
            '  <radialGradient id="bgGrad" cx="50%" cy="48%" r="74%">',
            f'    <stop offset="0%" stop-color="{p["bg_center"]}"/>',
            f'    <stop offset="100%" stop-color="{p["bg_edge"]}"/>',
            "  </radialGradient>",
            f'  <clipPath id="artClip"><rect x="{self.x0}" y="{self.y0}" width="{self.cw}" height="{self.ch}"/></clipPath>',
        ]
        out.extend(self.defs)
        out.append("</defs>")

        out.append(f'<rect width="{W}" height="{H}" fill="url(#bgGrad)"/>')
        if self.style != "fullbleed":
            out.append(f'<rect x="{self.x0}" y="{self.y0}" width="{self.cw}" height="{self.ch}" fill="{bg_inner}" opacity="0.55"/>')

        out.append('<g id="sim-stage" clip-path="url(#artClip)">')
        out.extend(self.layers)
        out.append("</g>")

        if self.style == "gallery":
            out.append('<g id="hud-chrome">')
            out.append(f'<rect x="{self.x0}" y="{self.y0}" width="{self.cw}" height="{self.ch}" fill="none" stroke="{muted}" stroke-width="{1.2*sc:.2f}" opacity="0.55"/>')
            sig_y = H - int(36 * sc)
            out.append(f'<text x="{self.x0}" y="{sig_y}" font-family="JetBrains Mono, monospace" font-size="{max(9,int(11*sc))}" font-weight="700" fill="{ink}" letter-spacing="2.2" opacity="0.82">{self.title}</text>')
            out.append(f'<text x="{W - self.x0}" y="{sig_y}" text-anchor="end" font-family="JetBrains Mono, monospace" font-size="{max(8,int(10*sc))}" fill="{muted}" letter-spacing="1.4" opacity="0.78">{self.subtitle}  //  SEED {self.seed}  //  {p["name"]}</text>')
            out.append('</g>')

        elif self.style == "lab":
            out.append('<g id="hud-chrome">')
            out.append(f'<rect x="{self.x0}" y="{self.y0}" width="{self.cw}" height="{self.ch}" fill="none" stroke="{muted}" stroke-width="{1.3*sc:.2f}" opacity="0.70"/>')
            off = int(7 * sc)
            out.append(f'<rect x="{self.x0-off}" y="{self.y0-off}" width="{self.cw+2*off}" height="{self.ch+2*off}" fill="none" stroke="{muted}" stroke-width="{0.65*sc:.2f}" opacity="0.40"/>')
            tick_s = max(16, int(28 * sc))
            ticks = []
            for x in range(self.x0, self.x0 + self.cw + 1, tick_s):
                ticks.append(f"M {x},{self.y0-off} L {x},{self.y0} M {x},{self.y0+self.ch} L {x},{self.y0+self.ch+off}")
            out.append(f'<path d="{" ".join(ticks)}" stroke="{muted}" stroke-width="{0.65*sc:.2f}" opacity="0.45"/>')

            bar_y = H - int(26 * sc)
            out.append(f'<text x="{self.x0}" y="{bar_y}" font-family="JetBrains Mono, monospace" font-size="{max(9,int(11*sc))}" font-weight="700" fill="{p["accent"]}" letter-spacing="1.6">◈ {self.title}</text>')
            out.append(f'<text x="{W*0.5:.1f}" y="{bar_y}" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="{max(8,int(10*sc))}" fill="{ink}" letter-spacing="1.2" opacity="0.78">{self.subtitle}</text>')
            out.append(f'<text x="{W - self.x0}" y="{bar_y}" text-anchor="end" font-family="JetBrains Mono, monospace" font-size="{max(8,int(10*sc))}" fill="{p["secondary"]}" letter-spacing="1.2">[{p["name"]}]  SEED #{self.seed}  {W}×{H}</text>')
            out.append('</g>')

        elif self.style == "fullbleed":
            out.append(f'<text x="{W - int(28*sc)}" y="{H - int(22*sc)}" text-anchor="end" font-family="JetBrains Mono, monospace" font-size="{max(8,int(9.5*sc))}" fill="{ink}" opacity="0.38" letter-spacing="1.5">{self.title} // #{self.seed}</text>')

        out.append("</svg>")
        with open(out_svg, "w", encoding="utf-8") as fh:
            fh.write("\n".join(out))


# ==============================================================================
#  SERIA I (SILNIKI 1-13): KARTOGRAFIA I INŻYNIERIA NAUKOWA
# ==============================================================================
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
                    hlen = min(13.0 * sc, mag * 105.0 * sc)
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


def solve_kepler(M, e, iters=8):
    E = M if e < 0.8 else math.pi
    for _ in range(iters):
        f = E - e * math.sin(E) - M
        fp = 1.0 - e * math.cos(E)
        E -= f / max(1e-8, fp)
    return E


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


def build_involute_gear_svg(cx, cy, r_pitch, teeth, spoke_count, stroke_col, fill_col, sw, phase=0.0, spin_period=0):
    module = (2.0 * r_pitch) / teeth
    r_add = r_pitch + 1.0 * module
    r_ded = max(4.0, r_pitch - 1.25 * module)
    r_base = r_pitch * math.cos(math.radians(20.0))
    pts = []
    pitch_angle = (2.0 * math.pi) / teeth

    for t in range(teeth):
        a_center = phase + t * pitch_angle
        tooth_half = pitch_angle * 0.24
        for side in (-1.0, 1.0):
            steps_inv = 4
            seq = range(steps_inv) if side < 0 else range(steps_inv - 1, -1, -1)
            for s in seq:
                u = s / (steps_inv - 1)
                r_curr = max(r_base, r_ded) + u * (r_add - max(r_base, r_ded))
                alpha = math.acos(min(1.0, r_base / max(1e-6, r_curr)))
                inv_a = math.tan(alpha) - alpha
                ang = a_center + side * (tooth_half - inv_a * 0.45)
                pts.append(f"{cx + math.cos(ang)*r_curr:.1f},{cy + math.sin(ang)*r_curr:.1f}")
        a_root = a_center + pitch_angle * 0.5
        pts.append(f"{cx + math.cos(a_root)*r_ded:.1f},{cy + math.sin(a_root)*r_ded:.1f}")

    grp_attr = f' class="orbit-body" data-cx="{cx:.1f}" data-cy="{cy:.1f}" data-period="{spin_period}"' if spin_period else ""
    out = [f'<g{grp_attr}>']
    out.append(f'  <polygon points="{" ".join(pts)}" fill="{fill_col}" fill-opacity="0.11" stroke="{stroke_col}" stroke-width="{sw:.2f}"/>')
    out.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_ded*0.80:.1f}" fill="none" stroke="{stroke_col}" stroke-width="{sw*0.8:.2f}"/>')
    out.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_ded*0.20:.1f}" fill="{stroke_col}" opacity="0.78"/>')
    for s in range(spoke_count):
        sa = phase + (s / spoke_count) * math.pi * 2
        out.append(f'  <line x1="{cx + math.cos(sa)*r_ded*0.20:.1f}" y1="{cy + math.sin(sa)*r_ded*0.20:.1f}" x2="{cx + math.cos(sa)*r_ded*0.80:.1f}" y2="{cy + math.sin(sa)*r_ded*0.80:.1f}" stroke="{stroke_col}" stroke-width="{sw*1.35:.2f}"/>')
    out.append('</g>')
    return "\n".join(out)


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


# ==============================================================================
#  SERIA II (SILNIKI 14-33): FIZYKA OBLICZENIOWA I SZTUKA GENERATYWNA
# ==============================================================================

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


# ==============================================================================
#  SERIA III (SILNIKI 34-38): 3D TOPOLOGY, BLOCK GEOLOGY & ARTIFICIAL LIFE
# ==============================================================================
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


# ==============================================================================
#  SERIA IV (SILNIKI 39-48): 10 NOWYCH SILNIKÓW PRO
# ==============================================================================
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


# ==============================================================================
#  POST-PROCESSING SVG (SYMETRIA, ATMOSFERA, SKALA LINII, FILTRY), HTML5 I TAPETA
# ==============================================================================
MOOD_DEFS = {
    "golden": (
        '<radialGradient id="moodWash" cx="72%" cy="22%" r="75%">'
        '<stop offset="0%" stop-color="#FFB347" stop-opacity="0.22"/>'
        '<stop offset="60%" stop-color="#D9531E" stop-opacity="0.09"/>'
        '<stop offset="100%" stop-color="#1E130C" stop-opacity="0.18"/>'
        '</radialGradient>'
    ),
    "nocturne": (
        '<radialGradient id="moodWash" cx="50%" cy="18%" r="82%">'
        '<stop offset="0%" stop-color="#38BDF8" stop-opacity="0.14"/>'
        '<stop offset="55%" stop-color="#1E1B4B" stop-opacity="0.18"/>'
        '<stop offset="100%" stop-color="#05070E" stop-opacity="0.34"/>'
        '</radialGradient>'
    ),
    "aurora": (
        '<linearGradient id="moodWash" x1="0%" y1="0%" x2="100%" y2="100%">'
        '<stop offset="0%" stop-color="#34D399" stop-opacity="0.18"/>'
        '<stop offset="50%" stop-color="#38BDF8" stop-opacity="0.12"/>'
        '<stop offset="100%" stop-color="#A855F7" stop-opacity="0.18"/>'
        '</linearGradient>'
    ),
    "blueprint": (
        '<linearGradient id="moodWash" x1="0%" y1="0%" x2="0%" y2="100%">'
        '<stop offset="0%" stop-color="#0284C7" stop-opacity="0.18"/>'
        '<stop offset="100%" stop-color="#0C4A6E" stop-opacity="0.24"/>'
        '</linearGradient>'
    ),
}


def postprocess_svg_file(svg_path: str, film_grain: bool = False, neon_glow: bool = False,
                         clean_no_hud: bool = False, stroke_scale: float = 1.0,
                         symmetry: str = "none", mood: str = "neutral"):
    with open(svg_path, "r", encoding="utf-8") as fh:
        svg = fh.read()

    svg = _SAFE_AMP_RE.sub("&amp;", svg)

    if abs(stroke_scale - 1.0) > 0.02:
        def scale_sw(match):
            val = float(match.group(1)) * stroke_scale
            return f'stroke-width="{val:.2f}"'
        svg = _STROKE_RE.sub(scale_sw, svg)

    if clean_no_hud:
        svg = re.sub(r"<text\b[^>]*>.*?</text>", "", svg, flags=re.DOTALL)
        svg = re.sub(r'<g id="hud-chrome">.*?</g>', "", svg, flags=re.DOTALL)

    m_dim = re.search(r'viewBox="0 0 (\d+) (\d+)"', svg)
    W = int(m_dim.group(1)) if m_dim else 5120
    H = int(m_dim.group(2)) if m_dim else 2880

    if symmetry != "none" and '<g id="sim-stage"' in svg:
        sym_blocks = []
        if symmetry == "mirror-x":
            sym_blocks.append(f'<use href="#sim-stage" transform="translate({W}, 0) scale(-1, 1)" opacity="0.65"/>')
        elif symmetry == "mirror-y":
            sym_blocks.append(f'<use href="#sim-stage" transform="translate(0, {H}) scale(1, -1)" opacity="0.65"/>')
        elif symmetry == "quad":
            sym_blocks.append(f'<use href="#sim-stage" transform="translate({W}, 0) scale(-1, 1)" opacity="0.55"/>')
            sym_blocks.append(f'<use href="#sim-stage" transform="translate(0, {H}) scale(1, -1)" opacity="0.55"/>')
            sym_blocks.append(f'<use href="#sim-stage" transform="translate({W}, {H}) scale(-1, -1)" opacity="0.45"/>')
        elif symmetry == "kaleido-6":
            cx, cy = W * 0.5, H * 0.5
            for deg in (60, 120, 180, 240, 300):
                sym_blocks.append(f'<use href="#sim-stage" transform="rotate({deg} {cx:.1f} {cy:.1f})" opacity="0.38"/>')
        elif symmetry == "kaleido-8":
            cx, cy = W * 0.5, H * 0.5
            for deg in (45, 90, 135, 180, 225, 270, 315):
                sym_blocks.append(f'<use href="#sim-stage" transform="rotate({deg} {cx:.1f} {cy:.1f})" opacity="0.32"/>')
        elif symmetry == "tile-2x2":
            hw, hh = W * 0.5, H * 0.5
            for tx, ty in ((0.0, 0.0), (hw, 0.0), (0.0, hh), (hw, hh)):
                sym_blocks.append(f'<use href="#sim-stage" transform="translate({tx:.1f}, {ty:.1f}) scale(0.5, 0.5)" opacity="0.72"/>')

        if sym_blocks:
            target_marker = '<g id="hud-chrome">' if '<g id="hud-chrome">' in svg else '</svg>'
            svg = svg.replace(target_marker, "\n".join(sym_blocks) + "\n" + target_marker, 1)

    extra_defs = []
    if mood in MOOD_DEFS:
        extra_defs.append(MOOD_DEFS[mood])
    if film_grain:
        extra_defs.append(
            '<filter id="fxGrain" x="0%" y="0%" width="100%" height="100%">'
            '<feTurbulence type="fractalNoise" baseFrequency="0.75" numOctaves="2" stitchTiles="stitch" result="noise"/>'
            '<feColorMatrix type="matrix" values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 0.045 0" in="noise" result="softNoise"/>'
            '<feComposite operator="over" in="softNoise" in2="SourceGraphic"/>'
            '</filter>'
        )
    if neon_glow:
        extra_defs.append(
            '<filter id="fxGlow" x="-15%" y="-15%" width="130%" height="130%">'
            '<feGaussianBlur stdDeviation="3.5" result="blur"/>'
            '<feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>'
            '</filter>'
        )

    if extra_defs and "</defs>" in svg:
        svg = svg.replace("</defs>", "\n  " + "\n  ".join(extra_defs) + "\n</defs>", 1)

    if mood in MOOD_DEFS:
        wash_rect = f'<rect width="{W}" height="{H}" fill="url(#moodWash)" pointer-events="none"/>\n'
        target_marker = '<g id="hud-chrome">' if '<g id="hud-chrome">' in svg else '</svg>'
        svg = svg.replace(target_marker, wash_rect + target_marker, 1)

    if film_grain:
        svg = svg.replace("<svg ", '<svg filter="url(#fxGrain)" ', 1)
    if neon_glow:
        svg = svg.replace('<g id="sim-stage"', '<g id="sim-stage" filter="url(#fxGlow)"', 1)

    with open(svg_path, "w", encoding="utf-8") as fh:
        fh.write(svg)


def export_animated_html(svg_path: str, html_path: str, title: str, palette: dict,
                         speed_mult: float = 1.0, solar_cycle: bool = True, show_clock: bool = True):
    with open(svg_path, "r", encoding="utf-8") as fh:
        svg_content = fh.read()

    svg_content = _SAFE_AMP_RE.sub("&amp;", svg_content)

    contour_filter = (
        '<filter id="liveContourWave" x="-5%" y="-5%" width="110%" height="110%">'
        '<feTurbulence id="turbWave" type="fractalNoise" baseFrequency="0.004 0.007" numOctaves="2" '
        'seed="3" stitchTiles="stitch" result="noise"/>'
        '<feDisplacementMap in="SourceGraphic" in2="noise" scale="11" xChannelSelector="R" yChannelSelector="G"/>'
        '</filter>'
    )
    if "</defs>" in svg_content:
        svg_content = svg_content.replace("</defs>", f"  {contour_filter}\n</defs>", 1)

    svg_content = svg_content.replace('<g id="layer-contours">', '<g id="layer-contours" filter="url(#liveContourWave)">')
    svg_content = svg_content.replace("<svg ", '<svg id="scene" preserveAspectRatio="xMidYMid slice" ', 1)

    bg_col = palette.get("bg_edge", "#0B0D13")
    accent = palette.get("accent", "#E5A93B")
    text_col = palette.get("text", "#E2E6ED")
    clock_display = "flex" if show_clock else "none"
    lbl_speed = "Tempo" if LANG == "pl" else "Speed"
    lbl_hide = "[H] Ukryj" if LANG == "pl" else "[H] Hide"
    lbl_hud = "HUD"
    lbl_fs = "[F] Ekran" if LANG == "pl" else "[F] Full"
    lbl_snap = "[S] SVG"

    html_doc = f"""<!DOCTYPE html>
<html lang="{LANG}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title} // Live Generative Wallpaper</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 100%; height: 100%; overflow: hidden;
    background: {bg_col};
    font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
  }}
  #solar-wrap {{ width: 100vw; height: 100vh; transition: filter 2s ease; }}
  svg#scene {{ width: 100%; height: 100%; display: block; }}
  .flow-stream {{ animation: dashFlow 18s linear infinite; }}
  .traffic-flow {{ animation: dashTraffic 9s linear infinite; }}
  .traffic-flow-rev {{ animation: dashTrafficRev 11s linear infinite; }}
  .metro-pulse {{ animation: dashFlow 12s linear infinite, softPulse 4s ease-in-out infinite alternate; }}
  .pulse-node {{ animation: softPulse 3.8s ease-in-out infinite alternate; }}
  @keyframes dashFlow {{ to {{ stroke-dashoffset: -180; }} }}
  @keyframes dashTraffic {{ to {{ stroke-dashoffset: -320; }} }}
  @keyframes dashTrafficRev {{ to {{ stroke-dashoffset: 320; }} }}
  @keyframes softPulse {{ 0% {{ opacity: 0.45; }} 100% {{ opacity: 1.0; }} }}

  #ambient-clock {{
    position: fixed; top: 22px; left: 50%; transform: translateX(-50%); z-index: 90;
    background: rgba(14, 17, 23, 0.58); backdrop-filter: blur(8px);
    border: 1px solid rgba(255, 255, 255, 0.14); border-radius: 6px;
    padding: 6px 16px; color: {text_col}; font-size: 11px; letter-spacing: 1.4px;
    display: {clock_display}; gap: 14px; align-items: center; pointer-events: none;
  }}
  #hud-ctrl {{
    position: fixed; bottom: 16px; right: 16px; z-index: 99;
    background: rgba(14, 17, 23, 0.78); backdrop-filter: blur(10px);
    border: 1px solid rgba(255, 255, 255, 0.16); border-radius: 8px;
    padding: 8px 14px; color: {text_col}; font-size: 11px;
    display: flex; gap: 10px; align-items: center; flex-wrap: wrap;
    opacity: 0.24; transition: opacity 0.3s ease;
  }}
  #hud-ctrl:hover {{ opacity: 0.96; }}
  #hud-ctrl button {{
    background: transparent; border: 1px solid {accent}; color: {accent};
    border-radius: 4px; padding: 3px 8px; cursor: pointer; font-family: inherit; font-size: 10px;
  }}
  #hud-ctrl button:hover {{ background: {accent}; color: #0E1117; }}
  #hud-ctrl input[type=range] {{ width: 75px; accent-color: {accent}; cursor: pointer; }}
  .hidden {{ display: none !important; }}
</style>
</head>
<body>
  <div id="ambient-clock">
    <span style="color:{accent};font-weight:700" id="clk-time">00:00:00</span>
    <span id="clk-date">UTC</span>
    <span id="clk-solar">SOLAR PHASE</span>
  </div>
  <div id="solar-wrap">{svg_content}</div>
  <div id="hud-ctrl">
    <span>&#9672; {title}</span>
    <label>{lbl_speed}: <input id="spd-slider" type="range" min="0.2" max="3.0" step="0.1" value="{speed_mult:.1f}"></label>
    <button id="btn-solar">CYCLE: {"ON" if solar_cycle else "OFF"}</button>
    <button id="btn-hud">{lbl_hud}: ON</button>
    <button id="btn-snap">{lbl_snap}</button>
    <button id="btn-fs">{lbl_fs}</button>
    <button id="btn-pause">PAUSE</button>
    <span style="opacity:0.6">{lbl_hide}</span>
  </div>
<script>
  let speedMult = {speed_mult:.2f};
  let solarEnabled = {"true" if solar_cycle else "false"};
  let paused = false;
  let hudVisible = true;
  let lastTime = performance.now();
  let simTime = 0;

  const solarWrap = document.getElementById('solar-wrap');
  const orbiters = Array.from(document.querySelectorAll('.orbit-body')).map(el => ({{
    el, cx: parseFloat(el.dataset.cx || '0'), cy: parseFloat(el.dataset.cy || '0'), period: parseFloat(el.dataset.period || '120')
  }}));
  const skyEl = document.getElementById('astro-sky');
  const skyCx = skyEl ? parseFloat(skyEl.dataset.cx || '0') : 0;
  const skyCy = skyEl ? parseFloat(skyEl.dataset.cy || '0') : 0;
  const waveLayers = Array.from(document.querySelectorAll('.wave-layer')).map((el, idx) => ({{
    el, amp: parseFloat(el.dataset.amp || '10'), speed: parseFloat(el.dataset.speed || '14'), phase: idx * 1.1
  }}));
  const turbEl = document.getElementById('turbWave');

  function updateClockAndSolar() {{
    const now = new Date();
    const h = now.getHours() + now.getMinutes() / 60.0;
    document.getElementById('clk-time').textContent = now.toTimeString().slice(0, 8);
    document.getElementById('clk-date').textContent = now.toISOString().slice(0, 10);
    let phaseName = 'ZENITH DAY';
    let filterCss = 'none';
    if (h >= 17 && h < 20) {{
      phaseName = 'GOLDEN DUSK';
      filterCss = 'sepia(0.18) saturate(1.15) brightness(0.94)';
    }} else if (h >= 20 || h < 5) {{
      phaseName = 'NOCTURNE';
      filterCss = 'brightness(0.82) contrast(1.08) hue-rotate(-8deg)';
    }} else if (h >= 5 && h < 8) {{
      phaseName = 'DAWN TWILIGHT';
      filterCss = 'hue-rotate(10deg) brightness(0.92)';
    }}
    document.getElementById('clk-solar').textContent = phaseName;
    solarWrap.style.filter = solarEnabled ? filterCss : 'none';
  }}
  updateClockAndSolar();
  setInterval(updateClockAndSolar, 1000);

  function tick(now) {{
    const dt = (now - lastTime) / 1000.0;
    lastTime = now;
    if (!paused) {{
      simTime += dt * speedMult;
      for (const o of orbiters) {{
        const deg = (simTime / o.period) * 360.0;
        o.el.setAttribute('transform', `rotate(${{deg.toFixed(3)}} ${{o.cx}} ${{o.cy}})`);
      }}
      if (skyEl) {{
        const skyDeg = (simTime / 320.0) * 360.0;
        skyEl.setAttribute('transform', `rotate(${{skyDeg.toFixed(3)}} ${{skyCx}} ${{skyCy}})`);
      }}
      for (const w of waveLayers) {{
        const dx = Math.sin((simTime / w.speed) * Math.PI * 2 + w.phase) * w.amp;
        const dy = Math.cos((simTime / (w.speed * 1.3)) * Math.PI * 2 + w.phase) * (w.amp * 0.25);
        w.el.setAttribute('transform', `translate(${{dx.toFixed(2)}}, ${{dy.toFixed(2)}})`);
      }}
      if (turbEl) {{
        const bfX = 0.004 + Math.sin(simTime * 0.25) * 0.0008;
        const bfY = 0.007 + Math.cos(simTime * 0.20) * 0.0008;
        turbEl.setAttribute('baseFrequency', `${{bfX.toFixed(5)}} ${{bfY.toFixed(5)}}`);
      }}
    }}
    requestAnimationFrame(tick);
  }}
  requestAnimationFrame(tick);

  function togglePause() {{
    paused = !paused;
    document.querySelectorAll('.flow-stream, .traffic-flow, .traffic-flow-rev, .metro-pulse, .pulse-node').forEach(el => {{
      el.style.animationPlayState = paused ? 'paused' : 'running';
    }});
    document.getElementById('btn-pause').textContent = paused ? 'RESUME' : 'PAUSE';
  }}

  function toggleHudChrome() {{
    hudVisible = !hudVisible;
    const chrome = document.getElementById('hud-chrome');
    if (chrome) chrome.style.display = hudVisible ? '' : 'none';
    document.getElementById('btn-hud').textContent = '{lbl_hud}: ' + (hudVisible ? 'ON' : 'OFF');
  }}

  function downloadSvgSnapshot() {{
    const svgEl = document.getElementById('scene');
    if (!svgEl) return;
    const xml = new XMLSerializer().serializeToString(svgEl);
    const blob = new Blob([xml], {{ type: 'image/svg+xml;charset=utf-8' }});
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'vectorwallgen-snapshot.svg';
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }}

  function toggleFullscreen() {{
    if (!document.fullscreenElement) {{
      document.documentElement.requestFullscreen().catch(() => {{}});
    }} else {{
      document.exitFullscreen().catch(() => {{}});
    }}
  }}

  document.getElementById('btn-pause').addEventListener('click', togglePause);
  document.getElementById('btn-hud').addEventListener('click', toggleHudChrome);
  document.getElementById('btn-snap').addEventListener('click', downloadSvgSnapshot);
  document.getElementById('btn-fs').addEventListener('click', toggleFullscreen);
  document.getElementById('btn-solar').addEventListener('click', (e) => {{
    solarEnabled = !solarEnabled;
    updateClockAndSolar();
    e.target.textContent = 'CYCLE: ' + (solarEnabled ? 'ON' : 'OFF');
  }});
  document.getElementById('spd-slider').addEventListener('input', (e) => {{ speedMult = parseFloat(e.target.value); }});
  window.addEventListener('keydown', (e) => {{
    const k = e.key.toLowerCase();
    if (k === 'h') document.getElementById('hud-ctrl').classList.toggle('hidden');
    else if (k === ' ') {{ e.preventDefault(); togglePause(); }}
    else if (k === 'f') toggleFullscreen();
    else if (k === 's') downloadSvgSnapshot();
    else if (k === 'c') document.getElementById('btn-solar').click();
  }});
</script>
</body>
</html>
"""
    with open(html_path, "w", encoding="utf-8") as fh:
        fh.write(html_doc)


def set_linux_wallpaper(png_path: str):
    """Apply desktop wallpaper across Wayland (Hyprland, Sway, KDE, GNOME) and X11."""
    abs_path = os.path.abspath(png_path)
    uri = f"file://{abs_path}"
    de = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()

    if "hyprland" in de or os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        if shutil.which("swww"):
            subprocess.run(["swww", "img", abs_path, "--transition-type", "fade"], check=False)
            return
        if shutil.which("hyprctl"):
            subprocess.run(["hyprctl", "hyprpaper", "preload", abs_path], check=False)
            subprocess.run(["hyprctl", "hyprpaper", "wallpaper", f",{abs_path}"], check=False)
            return

    if "sway" in de or os.environ.get("SWAYSOCK"):
        if shutil.which("swww"):
            subprocess.run(["swww", "img", abs_path, "--transition-type", "fade"], check=False)
            return
        if shutil.which("swaybg"):
            subprocess.Popen(["swaybg", "-i", abs_path, "-m", "fill"])
            return

    if "gnome" in de or "ubuntu" in de or "cinnamon" in de:
        subprocess.run(["gsettings", "set", "org.gnome.desktop.background", "picture-uri", uri], check=False)
        subprocess.run(["gsettings", "set", "org.gnome.desktop.background", "picture-uri-dark", uri], check=False)
    elif "kde" in de or "plasma" in de:
        script = (
            'var allDesktops = desktops(); for (i=0;i<allDesktops.length;i++) { '
            'd = allDesktops[i]; d.wallpaperPlugin = "org.kde.image"; '
            'd.currentConfigGroup = Array("Wallpaper", "org.kde.image", "General"); '
            f'd.writeConfig("Image", "{uri}"); }}'
        )
        qdbus_cmd = shutil.which("qdbus6") or shutil.which("qdbus") or "qdbus"
        subprocess.run([qdbus_cmd, "org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell.evaluateScript", script], check=False)
    else:
        if shutil.which("swww"):
            subprocess.run(["swww", "img", abs_path], check=False)
        elif shutil.which("feh"):
            subprocess.run(["feh", "--bg-fill", abs_path], check=False)


def copy_png_to_clipboard(png_path: str):
    abs_path = os.path.abspath(png_path)
    if os.environ.get("WAYLAND_DISPLAY") and shutil.which("wl-copy"):
        with open(abs_path, "rb") as fh:
            subprocess.run(["wl-copy", "--type", "image/png"], stdin=fh, check=True)
        return
    if shutil.which("xclip"):
        subprocess.run(["xclip", "-selection", "clipboard", "-t", "image/png", "-i", abs_path], check=True)
        return
    raise RuntimeError("Neither wl-copy nor xclip is installed.")


# ==============================================================================
#  PALETY KOLORYSTYCZNE (24 + CUSTOM), PRESETY I KATALOG SILNIKÓW (51)
# ==============================================================================
def build_unified_palettes() -> dict:
    return {
        "sol": {"name": "SOL", "bg_center": "#F5F2EB", "bg_mid": "#EDE7DA", "bg_edge": "#E2D9C6", "bg_inner": "#F8F6F0", "grid": "#A89F8D", "muted": "#8D8474", "cross": "#5C7650", "contour_minor": "#8D8474", "contour_major": "#4A5844", "water": "#3B7A8C", "secondary": "#5C7650", "accent": "#C84B31", "frame": "#7E7667", "text": "#1E2022", "ink": "#1E2022", "orb_pos": 0.34, "disc_fill_op": "0.85", "celestial_title": "☀ SOL // ZENITH PHASE", "celestial_meta": "ALT +64.2° // AZ 182° // 5600K", "label": "DATUM // SOL-01 (DIURNAL)"},
        "midsol": {"name": "MIDSOL", "bg_center": "#F2E4D0", "bg_mid": "#E6D1B5", "bg_edge": "#D6BA96", "bg_inner": "#F6EBDC", "grid": "#9E8264", "muted": "#8A6D50", "cross": "#8C4A27", "contour_minor": "#8A6D50", "contour_major": "#6E472B", "water": "#466E73", "secondary": "#8C4A27", "accent": "#D9531E", "frame": "#7A5C40", "text": "#261B14", "ink": "#261B14", "orb_pos": 0.56, "disc_fill_op": "0.55", "celestial_title": "◐ MIDSOL // GOLDEN DUSK", "celestial_meta": "ALT +14.8° // AZ 258° // 3400K", "label": "DATUM // MIDSOL-02 (VESPER)"},
        "midluna": {"name": "MIDLUNA", "bg_center": "#1B2136", "bg_mid": "#141929", "bg_edge": "#0E121F", "bg_inner": "#202740", "grid": "#333E5C", "muted": "#4B5982", "cross": "#7C6AE6", "contour_minor": "#3B476B", "contour_major": "#5B6FA3", "water": "#3A7CA5", "secondary": "#8A99C7", "accent": "#E07A5F", "frame": "#46547A", "text": "#E4E8F5", "ink": "#E4E8F5", "orb_pos": 0.72, "disc_fill_op": "0.32", "celestial_title": "◑ MIDLUNA // TWILIGHT ARC", "celestial_meta": "ALT -11.4° // AZ 294° // NAUTICAL", "label": "DATUM // MIDLUNA-03 (CREPUSCULE)"},
        "luna": {"name": "LUNA", "bg_center": "#151922", "bg_mid": "#10131B", "bg_edge": "#0B0D13", "bg_inner": "#191E29", "grid": "#2A3342", "muted": "#3D4B61", "cross": "#4A8B9C", "contour_minor": "#354256", "contour_major": "#4A8B9C", "water": "#2B6678", "secondary": "#7A9BB0", "accent": "#D99B26", "frame": "#3A4659", "text": "#E2E6ED", "ink": "#E2E6ED", "orb_pos": 0.88, "disc_fill_op": "0.14", "celestial_title": "☾ LUNA // NADIR NOCTURNE", "celestial_meta": "ALT -52.6° // AZ 014° // 8200K", "label": "DATUM // LUNA-04 (NOCTURNAL)"},
        "eclipse": {"name": "ECLIPSE", "bg_center": "#06070B", "bg_mid": "#040508", "bg_edge": "#020305", "bg_inner": "#0A0C12", "grid": "#222530", "muted": "#464C5E", "cross": "#FF334B", "contour_minor": "#2D3140", "contour_major": "#8D99AE", "water": "#FFB703", "secondary": "#B8C4D4", "accent": "#FF334B", "frame": "#464C5E", "text": "#E8EEF5", "ink": "#E8EEF5", "orb_pos": 0.50, "disc_fill_op": "0.95", "celestial_title": "◉ ECLIPSE // TOTALITY CORONA", "celestial_meta": "MAG 1.042 // DIAMOND RING // CORONA", "label": "DATUM // ECLIPSE-05 (UMBRA)"},
        "blueprint": {"name": "BLUEPRINT", "bg_center": "#0A2342", "bg_mid": "#081C36", "bg_edge": "#051326", "bg_inner": "#0D2B4F", "grid": "#1D4E89", "muted": "#3A7CA5", "cross": "#4EA8DE", "contour_minor": "#1E568E", "contour_major": "#4EA8DE", "water": "#80FFDB", "secondary": "#90E0EF", "accent": "#FF595E", "frame": "#3A7CA5", "text": "#F0F6FC", "ink": "#F0F6FC", "orb_pos": 0.25, "disc_fill_op": "0.40", "celestial_title": "❖ BLUEPRINT // CYANOTYPE", "celestial_meta": "PRUSSIAN BLUE // ISO-A0 // VERMILION", "label": "DATUM // BLUEPRINT-06 (TECHNICAL)"},
        "phosphor": {"name": "PHOSPHOR", "bg_center": "#050C07", "bg_mid": "#040905", "bg_edge": "#020503", "bg_inner": "#08140C", "grid": "#12331C", "muted": "#1E5930", "cross": "#39FF14", "contour_minor": "#174224", "contour_major": "#288043", "water": "#39FF14", "secondary": "#4ADE80", "accent": "#FFB000", "frame": "#1E5930", "text": "#B7F7C8", "ink": "#B7F7C8", "orb_pos": 0.80, "disc_fill_op": "0.28", "celestial_title": "⌖ PHOSPHOR // CRT P31 RADAR", "celestial_meta": "SWEEP 60HZ // PERSISTENCE P31", "label": "DATUM // PHOSPHOR-07 (OSCILLOSCOPE)"},
        "mars": {"name": "MARS", "bg_center": "#160D0B", "bg_mid": "#110A08", "bg_edge": "#0B0605", "bg_inner": "#1F1310", "grid": "#38221D", "muted": "#5E372E", "cross": "#E9A87C", "contour_minor": "#4A2C25", "contour_major": "#8C4A38", "water": "#7BDFF2", "secondary": "#E9A87C", "accent": "#D46A4E", "frame": "#5E372E", "text": "#F4E3DC", "ink": "#F4E3DC", "orb_pos": 0.62, "disc_fill_op": "0.45", "celestial_title": "♂ MARS // AREOLOGICAL SURVEY", "celestial_meta": "OLYMPUS DATUM // LS 142° // CO2 ICE", "label": "DATUM // MARS-08 (AREOLOGY)"},
        "cyberpunk": {"name": "CYBERPUNK", "bg_center": "#120924", "bg_mid": "#0D061A", "bg_edge": "#07030F", "bg_inner": "#180C2E", "grid": "#2D1854", "muted": "#4C2A85", "cross": "#00F5D4", "contour_minor": "#3B1F6E", "contour_major": "#7B2CBF", "water": "#00F5D4", "secondary": "#00BBF9", "accent": "#FF007F", "frame": "#5A189A", "text": "#F8F0FF", "ink": "#F8F0FF", "orb_pos": 0.77, "disc_fill_op": "0.42", "celestial_title": "⚡ CYBERPUNK // NEO-TOKYO", "celestial_meta": "2077 GRID // MAGENTA & CYAN", "label": "DATUM // CYBERPUNK-09"},
        "amber": {"name": "AMBER", "bg_center": "#120E08", "bg_mid": "#0D0A05", "bg_edge": "#070502", "bg_inner": "#1A140B", "grid": "#382A14", "muted": "#59431E", "cross": "#FFB000", "contour_minor": "#4A3718", "contour_major": "#8C682B", "water": "#FFD166", "secondary": "#E09F3E", "accent": "#FF7B00", "frame": "#664C22", "text": "#FFE8B3", "ink": "#FFE8B3", "orb_pos": 0.68, "disc_fill_op": "0.50", "celestial_title": "▣ AMBER // PHOSPHOR P3 CRT", "celestial_meta": "602NM MONOCHROME // MAINFRAME", "label": "DATUM // AMBER-10"},
        "arctic": {"name": "ARCTIC", "bg_center": "#F0F7FA", "bg_mid": "#E2EFF5", "bg_edge": "#D0E4EE", "bg_inner": "#F7FBFD", "grid": "#9BB8C7", "muted": "#7A99A8", "cross": "#0077B6", "contour_minor": "#8CAAB8", "contour_major": "#3B6978", "water": "#0096C7", "secondary": "#0077B6", "accent": "#E63946", "frame": "#7A99A8", "text": "#0F2936", "ink": "#0F2936", "orb_pos": 0.28, "disc_fill_op": "0.75", "celestial_title": "❄ ARCTIC // GLACIAL SURVEY", "celestial_meta": "78°N SVALBARD // PERMAFROST", "label": "DATUM // ARCTIC-11"},
        "volcanic": {"name": "VOLCANIC", "bg_center": "#171312", "bg_mid": "#110E0D", "bg_edge": "#0A0807", "bg_inner": "#1F1A18", "grid": "#38302E", "muted": "#574B47", "cross": "#FF5400", "contour_minor": "#473D3A", "contour_major": "#7D6B66", "water": "#FFBD00", "secondary": "#FF8500", "accent": "#FF2A00", "frame": "#574B47", "text": "#F5EBE6", "ink": "#F5EBE6", "orb_pos": 0.52, "disc_fill_op": "0.85", "celestial_title": "▲ VOLCANIC // MAGMA CALDERA", "celestial_meta": "1180°C BASALT // PYROCLASTIC", "label": "DATUM // VOLCANIC-12"},
        "sakura": {"name": "SAKURA", "bg_center": "#FAF2F4", "bg_mid": "#F3E4E8", "bg_edge": "#EAD4DA", "bg_inner": "#FDF8F9", "grid": "#C4A7B0", "muted": "#9E7E88", "cross": "#B5174B", "contour_minor": "#B3949E", "contour_major": "#594149", "water": "#6D597A", "secondary": "#B56576", "accent": "#D90429", "frame": "#9E7E88", "text": "#2B1D22", "ink": "#2B1D22", "orb_pos": 0.40, "disc_fill_op": "0.78", "celestial_title": "❀ SAKURA // KYOTO VERNAL", "celestial_meta": "EQUINOX BLOOM // SILK & CARMINE", "label": "GALLERY // SAKURA-13"},
        "monochrome": {"name": "MONOCHROME", "bg_center": "#FAFAFA", "bg_mid": "#F0F0F0", "bg_edge": "#E4E4E4", "bg_inner": "#FFFFFF", "grid": "#A8A8A8", "muted": "#7A7A7A", "cross": "#111111", "contour_minor": "#949494", "contour_major": "#383838", "water": "#525252", "secondary": "#404040", "accent": "#000000", "frame": "#7A7A7A", "text": "#0A0A0A", "ink": "#0A0A0A", "orb_pos": 0.50, "disc_fill_op": "0.90", "celestial_title": "◐ MONOCHROME // SWISS GRID", "celestial_meta": "PURE ACHROMATIC // HIGH CONTRAST", "label": "GALLERY // MONOCHROME-14"},
        "parchment": {"name": "PARCHMENT", "bg_center": "#F7F4EC", "bg_mid": "#F0EBE0", "bg_edge": "#EAE3D2", "bg_inner": "#FBF9F4", "grid": "#B5AEA0", "muted": "#8C8577", "cross": "#3D6B7D", "contour_minor": "#9E9789", "contour_major": "#4A4740", "water": "#3D6B7D", "secondary": "#3D6B7D", "accent": "#C94A38", "frame": "#8C8577", "text": "#1D1F21", "ink": "#1D1F21", "orb_pos": 0.38, "disc_fill_op": "0.80", "celestial_title": "☀ PARCHMENT // ARCHIVAL COTTON", "celestial_meta": "300GSM RAG // SEPIA & VERMILION", "label": "GALLERY // PARCHMENT-15"},
        "noir": {"name": "NOIR", "bg_center": "#13161C", "bg_mid": "#0E1015", "bg_edge": "#090B0E", "bg_inner": "#171B22", "grid": "#2E3440", "muted": "#4C566A", "cross": "#81A1C1", "contour_minor": "#3B4252", "contour_major": "#81A1C1", "water": "#88C0D0", "secondary": "#81A1C1", "accent": "#EBCB8B", "frame": "#4C566A", "text": "#ECEFF4", "ink": "#ECEFF4", "orb_pos": 0.85, "disc_fill_op": "0.22", "celestial_title": "☾ NOIR // OBSIDIAN & GOLD", "celestial_meta": "PLATINUM INK // AMBER LEAF", "label": "GALLERY // NOIR-16"},
        "nordic": {"name": "NORDIC", "bg_center": "#E8EEF2", "bg_mid": "#DFE7ED", "bg_edge": "#D5E0E8", "bg_inner": "#F0F4F7", "grid": "#9FB1C0", "muted": "#7A8FA1", "cross": "#4A7C7E", "contour_minor": "#8DA1B2", "contour_major": "#3B596A", "water": "#4A7C7E", "secondary": "#4A7C7E", "accent": "#D1603D", "frame": "#7A8FA1", "text": "#1E2D3B", "ink": "#1E2D3B", "orb_pos": 0.44, "disc_fill_op": "0.68", "celestial_title": "◐ NORDIC // FJORD MIST", "celestial_meta": "64°N LATITUDE // SAGE & SLATE", "label": "GALLERY // NORDIC-17"},
        "terracotta": {"name": "TERRACOTTA", "bg_center": "#F3E5D8", "bg_mid": "#EBD9C8", "bg_edge": "#E3CCB8", "bg_inner": "#F8EFE7", "grid": "#B39986", "muted": "#967B68", "cross": "#2E5A6B", "contour_minor": "#A68B77", "contour_major": "#5C4033", "water": "#2E5A6B", "secondary": "#2E5A6B", "accent": "#C8522B", "frame": "#967B68", "text": "#2B1E19", "ink": "#2B1E19", "orb_pos": 0.60, "disc_fill_op": "0.60", "celestial_title": "☀ TERRACOTTA // SIENNA CLAY", "celestial_meta": "OCHRE & INDIGO // MEDITERRANEAN", "label": "GALLERY // TERRACOTTA-18"},
        "bauhaus": {"name": "BAUHAUS", "bg_center": "#F4EFE6", "bg_mid": "#EDE6D6", "bg_edge": "#E6DEC8", "bg_inner": "#FAF7F0", "grid": "#ABA496", "muted": "#8A8478", "cross": "#1D4E89", "contour_minor": "#999285", "contour_major": "#2B2B2B", "water": "#1D4E89", "secondary": "#1D4E89", "accent": "#D62828", "frame": "#8A8478", "text": "#141414", "ink": "#141414", "orb_pos": 0.30, "disc_fill_op": "0.90", "celestial_title": "❖ BAUHAUS // DESSAU 1925", "celestial_meta": "PRIMARY PIGMENTS // CONSTRUCTIVISM", "label": "GALLERY // BAUHAUS-19"},
        "sumie": {"name": "SUMI-E", "bg_center": "#F2EFE9", "bg_mid": "#EAE6DD", "bg_edge": "#E3DDD1", "bg_inner": "#F7F5F0", "grid": "#A39F96", "muted": "#7D7A72", "cross": "#B82927", "contour_minor": "#8F8C84", "contour_major": "#383B3D", "water": "#4A5559", "secondary": "#4A5559", "accent": "#B82927", "frame": "#7D7A72", "text": "#181818", "ink": "#181818", "orb_pos": 0.50, "disc_fill_op": "0.88", "celestial_title": "◉ SUMI-E // WASHI & HANKO", "celestial_meta": "CARBON INK // VERMILION SEAL", "label": "GALLERY // SUMI-E-20"},
        "biolume": {"name": "BIOLUME", "bg_center": "#08141E", "bg_mid": "#060F17", "bg_edge": "#040A10", "bg_inner": "#0B1B28", "grid": "#1B364A", "muted": "#2B4C65", "cross": "#00B4D8", "contour_minor": "#214057", "contour_major": "#0096C7", "water": "#00B4D8", "secondary": "#00B4D8", "accent": "#FF6B6B", "frame": "#2B4C65", "text": "#E0F4FF", "ink": "#E0F4FF", "orb_pos": 0.78, "disc_fill_op": "0.35", "celestial_title": "⌖ BIOLUME // ABYSSAL PELAGIC", "celestial_meta": "480NM LUCIFERIN // CORAL PULSE", "label": "GALLERY // BIOLUME-21"},
        "solarized": {"name": "SOLARIZED", "bg_center": "#073642", "bg_mid": "#04303B", "bg_edge": "#002B36", "bg_inner": "#093E4B", "grid": "#2A545E", "muted": "#586E75", "cross": "#2AA198", "contour_minor": "#3B6570", "contour_major": "#839496", "water": "#268BD2", "secondary": "#2AA198", "accent": "#CB4B16", "frame": "#586E75", "text": "#EEE8D5", "ink": "#EEE8D5", "orb_pos": 0.65, "disc_fill_op": "0.50", "celestial_title": "◑ SOLARIZED // PRECISION L*A*B*", "celestial_meta": "BASE03 SLATE // CYAN & ORANGE", "label": "GALLERY // SOLARIZED-22"},
        "lavender": {"name": "LAVENDER", "bg_center": "#1D192B", "bg_mid": "#171423", "bg_edge": "#120F1C", "bg_inner": "#231E33", "grid": "#3C3554", "muted": "#5A5275", "cross": "#9D8DF1", "contour_minor": "#484063", "contour_major": "#7E70BA", "water": "#809BCE", "secondary": "#9D8DF1", "accent": "#F28482", "frame": "#5A5275", "text": "#F0ECF9", "ink": "#F0ECF9", "orb_pos": 0.75, "disc_fill_op": "0.38", "celestial_title": "☾ LAVENDER // ASTRAL TWILIGHT", "celestial_meta": "VIOLET DUSK // ROSE QUARTZ", "label": "GALLERY // LAVENDER-23"},
        "emerald": {"name": "EMERALD", "bg_center": "#0E1F18", "bg_mid": "#0A1813", "bg_edge": "#07120E", "bg_inner": "#12271F", "grid": "#234236", "muted": "#3E6152", "cross": "#52B788", "contour_minor": "#2B4F41", "contour_major": "#40916C", "water": "#74C69D", "secondary": "#52B788", "accent": "#D4A373", "frame": "#3E6152", "text": "#F2EFE9", "ink": "#F2EFE9", "orb_pos": 0.42, "disc_fill_op": "0.48", "celestial_title": "❖ EMERALD // BOTANICAL ARCHIVE", "celestial_meta": "DEEP CANOPY // BRASS & IVORY", "label": "GALLERY // EMERALD-24"},
    }


def build_custom_palette(bg_hex: str, accent_hex: str, secondary_hex: str, ink_hex: str, label_name: str = "CUSTOM") -> dict:
    def shift_hex(hex_col: str, delta: int) -> str:
        h = hex_col.lstrip("#")
        return f"#{max(0,min(255,int(h[0:2],16)+delta)):02X}{max(0,min(255,int(h[2:4],16)+delta)):02X}{max(0,min(255,int(h[4:6],16)+delta)):02X}"

    def blend_hex(c1: str, c2: str, t: float) -> str:
        h1, h2 = c1.lstrip("#"), c2.lstrip("#")
        return f"#{int(int(h1[0:2],16)*(1-t)+int(h2[0:2],16)*t):02X}{int(int(h1[2:4],16)*(1-t)+int(h2[2:4],16)*t):02X}{int(int(h1[4:6],16)*(1-t)+int(h2[4:6],16)*t):02X}"

    h_bg = bg_hex.lstrip("#")
    is_light = (0.299 * int(h_bg[0:2], 16) + 0.587 * int(h_bg[2:4], 16) + 0.114 * int(h_bg[4:6], 16)) / 255.0 > 0.5
    grid_col = blend_hex(bg_hex, ink_hex, 0.28)
    muted_col = blend_hex(bg_hex, ink_hex, 0.44)
    major_col = blend_hex(bg_hex, ink_hex, 0.68)
    return {
        "name": label_name, "bg_center": shift_hex(bg_hex, 8 if is_light else 10), "bg_mid": bg_hex,
        "bg_edge": shift_hex(bg_hex, -14 if is_light else -8), "bg_inner": shift_hex(bg_hex, 12 if is_light else 6),
        "grid": grid_col, "muted": muted_col, "cross": secondary_hex, "contour_minor": muted_col,
        "contour_major": major_col, "water": secondary_hex, "secondary": secondary_hex, "accent": accent_hex,
        "frame": muted_col, "text": ink_hex, "ink": ink_hex, "orb_pos": 0.45,
        "disc_fill_op": "0.75" if is_light else "0.35", "celestial_title": f"◈ {label_name} // USER SPECTRUM",
        "celestial_meta": f"BG {bg_hex.upper()} // ACC {accent_hex.upper()}", "label": f"DATUM // {label_name}-CUSTOM",
    }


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
    }


SMART_PAIRINGS = {
    "map": ("sol", "nordic", "parchment"),
    "city": ("blueprint", "noir", "sol"),
    "world": ("nordic", "sol", "midluna"),
    "astro": ("luna", "eclipse", "lavender"),
    "circuit": ("phosphor", "blueprint", "cyberpunk"),
    "abyss": ("biolume", "luna", "arctic"),
    "orbital": ("eclipse", "noir", "blueprint"),
    "quantum": ("cyberpunk", "phosphor", "eclipse"),
    "mycelium": ("emerald", "biolume", "parchment"),
    "gravity": ("luna", "lavender", "solarized"),
    "chrono": ("noir", "amber", "parchment"),
    "seismo": ("volcanic", "mars", "blueprint"),
    "cybernet": ("cyberpunk", "biolume", "phosphor"),
    "biolume": ("biolume", "emerald", "lavender"),
    "cymatics": ("phosphor", "blueprint", "noir"),
    "topo_classic": ("sol", "parchment", "nordic"),
    "ukiyoe": ("sumie", "sakura", "sol"),
    "bauhaus": ("bauhaus", "monochrome", "sol"),
    "brutalism": ("monochrome", "bauhaus", "noir"),
    "girih": ("terracotta", "emerald", "noir"),
    "stained": ("lavender", "emerald", "eclipse"),
    "pulsar": ("monochrome", "noir", "phosphor"),
    "lensing": ("eclipse", "luna", "cyberpunk"),
    "engraving": ("parchment", "sumie", "noir"),
    "julia": ("cyberpunk", "biolume", "lavender"),
    "metatron": ("noir", "lavender", "sol"),
    "turbine": ("blueprint", "amber", "noir"),
}

CURATED_PRESETS = [
    ("Alpine Cartography 1:25k", "map", "sol", 248110, "none", "neutral", False),
    ("Kepler Deep-Sky Observatory", "astro", "luna", 774209, "none", "nocturne", False),
    ("Neo-Tokyo 2nm Silicon Die", "circuit", "cyberpunk", 512088, "none", "aurora", True),
    ("Cambridge Radio Pulsar 1967", "pulsar", "monochrome", 191921, "none", "neutral", False),
    ("Isometric Escher Citadel", "escher", "noir", 604912, "mirror-x", "golden", False),
    ("Einstein Ring Singularity", "lensing", "eclipse", 880144, "none", "nocturne", True),
    ("Alhambra Girih 10-Fold Star", "girih", "terracotta", 330419, "kaleido-6", "golden", False),
    ("Metatron Sacred Projection", "metatron", "lavender", 991204, "kaleido-8", "aurora", True),
    ("Hadal Trench Bathymetry", "abyss", "biolume", 442810, "none", "nocturne", False),
    ("Edo Woodblock Great Wave", "ukiyoe", "sumie", 183109, "none", "neutral", False),
    ("Turing Gray-Scott Morphogenesis", "reaction", "emerald", 619044, "quad", "neutral", False),
    ("Zürich 1968 Swiss Grid", "brutalism", "bauhaus", 196805, "none", "neutral", False),
]


ENGINES_CATALOG = [
    ("map", "SCI",
     {"pl": "Hydrologia alpejska i erozja", "en": "Alpine hydrology & erosion"},
     {"pl": "850 kropli erozji, lodowce, tary, COL/BM i opcjonalny \u015blad GPX",
      "en": "850 erosion droplets, glaciers, tarns, COL/BM markers, optional GPX track"}),
    ("city", "SCI",
     {"pl": "Metropolis Masterplan A*", "en": "Metropolis masterplan A*"},
     {"pl": "W\u0119z\u0142y koniczynki, pirsy portowe, stare miasto i metro",
      "en": "Cloverleaf interchanges, port piers, old town and A*-routed metro"}),
    ("world", "SCI",
     {"pl": "Atlas geodynamiczny \u015bwiata", "en": "Geodynamic world atlas"},
     {"pl": "Pr\u0105dy oceaniczne Coriolisa, ryfty subdukcji, r\u00f3wnole\u017cniki i pa\u0144stwa Voronoi",
      "en": "Coriolis ocean currents, subduction rifts, parallels and Voronoi nations"}),
    ("astro", "SCI",
     {"pl": "Astrometria i efemerydy Keplera", "en": "Keplerian astrometry & ephemeris"},
     {"pl": "1400+ gwiazd widmowych OBAFGKM, obiekty Messier/NGC i diagram H-R",
      "en": "1400+ OBAFGKM spectral stars, Messier/NGC objects, H-R diagram"}),
    ("circuit", "SCI",
     {"pl": "Architektura krzemu 2nm VLSI", "en": "2nm VLSI silicon architecture"},
     {"pl": "Fraktal zegara H-tree, autorouter Lee/A*, izotermy cieplne i eye-diagram",
      "en": "H-tree clock fractal, Lee/A* autorouter, thermal isotherms, eye diagram"}),
    ("abyss", "SCI",
     {"pl": "Geomorfologia hadalna", "en": "Hadal geomorphology"},
     {"pl": "Rowy oceaniczne, kominy hydrotermalne i profil sonaru",
      "en": "Oceanic trenches, black-smoker chimneys and sonar bathymetry profile"}),
    ("orbital", "SCI",
     {"pl": "Megastruktura orbitalna Typu II", "en": "Type-II orbital megastructure"},
     {"pl": "Pier\u015bcienie O'Neilla, punkty Lagrange'a L1-L5 i transfery Hohmanna",
      "en": "O'Neill rings, L1-L5 Lagrange points and Hohmann delta-v transfers"}),
    ("quantum", "SCI",
     {"pl": "Komora p\u0119cherzykowa zderzacza", "en": "Collider bubble-chamber"},
     {"pl": "Spirale Bethe-Blocha, kreacja par i sto\u017cki Czerenkowa",
      "en": "Bethe-Bloch spirals, pair production and Cherenkov cones"}),
    ("mycelium", "SCI",
     {"pl": "Morfogeneza Runionsa", "en": "Runions morphogenesis"},
     {"pl": "Kolonizacja przestrzeni, prawo Murraya i b\u0142ony Voronoi",
      "en": "Space colonization, Murray's law and Voronoi membranes"}),
    ("gravity", "SCI",
     {"pl": "Choreografia N-cia\u0142 RK4", "en": "RK4 N-body choreography"},
     {"pl": "Ca\u0142kowanie Rungego-Kutty 4. rz\u0119du i powierzchnie ekwipotencjalne",
      "en": "4th-order Runge-Kutta integration and equipotential surfaces"}),
    ("chrono", "SCI",
     {"pl": "Tourbillon horologiczny", "en": "Horological tourbillon"},
     {"pl": "Ko\u0142a ewolwentowe, wychwyt szwajcarski i w\u0142os balansu",
      "en": "Involute gear wheels, Swiss lever escapement and balance spring"}),
    ("seismo", "SCI",
     {"pl": "Sejsmologia i tomografia P/S", "en": "P/S-wave seismology & tomography"},
     {"pl": "Za\u0142amanie fal na nieci\u0105g\u0142o\u015bci Moho i 3-osiowy sejsmogram",
      "en": "Seismic refraction at Moho discontinuities and 3-axis seismogram"}),
    ("cybernet", "SCI",
     {"pl": "Globalna sie\u0107 podmorska i LEO", "en": "Global subsea & LEO network"},
     {"pl": "Wielkie ko\u0142a \u015bwiat\u0142owod\u00f3w, konstelacje Walker-Delta i telemetria BGP",
      "en": "Great-circle fibre trunks, Walker-Delta constellations and BGP telemetry"}),
    ("biolume", "SCI",
     {"pl": "Sieć neuronowa i grzybnia bioluminescencyjna", "en": "Bioluminescent neural & mycelium net"},
     {"pl": "5 zwojów zwojowych, rekurencyjne aksony, synapsy i błony komórkowe Voronoi",
      "en": "5 neural ganglia, recursive axons, synapses and Voronoi cellular membranes"}),
    ("cymatics", "SCI",
     {"pl": "Rezonans akustyczny Chladniego (FFT)", "en": "Chladni acoustic resonance (FFT)"},
     {"pl": "Linie węzłowe fal stojących, przetworniki piezoelektryczne i widmo harmoniczne",
      "en": "Standing-wave nodal lines, piezo transducers and harmonic FFT spectrum"}),
    ("topo_classic", "SCI",
     {"pl": "Kartografia klasyczna NW315° (v2.0)", "en": "Classic NW315° relief cartography (v2.0)"},
     {"pl": "Hillshading NW 315°, meandrujące rzeki spływu gradientowego i profil LAT 50%",
      "en": "NW 315° hillshading, gradient-descent meandering rivers and LAT 50% transect"}),
    ("vortex", "ART",
     {"pl": "2D Wirowo\u015b\u0107 Naviera-Stokesa", "en": "2D Navier-Stokes vorticity"},
     {"pl": "Pole wirowe Biota-Savarta i adwekcja cz\u0105stek metod\u0105 RK2",
      "en": "Biot-Savart vortex field and RK2 particle advection"}),
    ("attractor", "ART",
     {"pl": "Dziwne atraktory chaotyczne", "en": "Strange chaotic attractors"},
     {"pl": "Uk\u0142ady Clifforda / De Jonga (180 tys. iteracji) i mapa g\u0119sto\u015bci",
      "en": "Clifford / De Jong systems (180k iterations) and phase density map"}),
    ("penrose", "ART",
     {"pl": "Nieokresowy parkieta\u017c Penrose'a P3", "en": "Penrose P3 aperiodic tiling"},
     {"pl": "6 poziom\u00f3w inflacji z\u0142otych tr\u00f3jk\u0105t\u00f3w Robinsona z \u0142ukami Ammanna",
      "en": "6 levels of Robinson golden-triangle inflation with Ammann bars"}),
    ("reaction", "ART",
     {"pl": "Morfogeneza Graya-Scotta", "en": "Gray-Scott morphogenesis"},
     {"pl": "R\u00f3wnania reakcji-dyfuzji Turinga tworz\u0105ce labirynty i plamy",
      "en": "Turing reaction-diffusion equations forming organic spots and mazes"}),
    ("voronoi", "ART",
     {"pl": "Krystalografia relaksacji Lloyda", "en": "Lloyd relaxation crystallography"},
     {"pl": "Wyg\u0142adzanie kom\u00f3rek Voronoi z dualn\u0105 triangulacj\u0105",
      "en": "Repeated Voronoi cell smoothing with dual Delaunay triangulation"}),
    ("flowfield", "ART",
     {"pl": "Pole wektorowe Curl-Noise", "en": "Curl-noise vector field"},
     {"pl": "Bezdywergencyjne, jedwabiste wst\u0119gi przep\u0142ywu z FBM",
      "en": "Divergence-free, silky flow ribbons from multi-octave FBM"}),
    ("boids", "ART",
     {"pl": "Symulacja roju Reynoldsa (Boids)", "en": "Reynolds boids swarm"},
     {"pl": "Emergentne zachowanie stada: separacja, wyr\u00f3wnanie i sp\u00f3jno\u015b\u0107",
      "en": "Emergent flocking: separation, alignment, cohesion and flight trails"}),
    ("lsystem", "ART",
     {"pl": "Botanika stochastyczna L-System", "en": "Stochastic L-system botany"},
     {"pl": "Fraktalne drzewa i korony kwiatowe z gramatyk Lindenmayera",
      "en": "Fractal trees and flower canopies from Lindenmayer grammars"}),
    ("bauhaus", "ART",
     {"pl": "Kompozycja konstruktywistyczna Bauhaus", "en": "Bauhaus constructivist composition"},
     {"pl": "Modularna siatka geometryczna z Dessau (1925)",
      "en": "Modular geometric grid inspired by the Dessau school (1925)"}),
    ("ukiyoe", "ART",
     {"pl": "Drzeworyt falisty Ukiyo-e", "en": "Ukiyo-e woodblock waves"},
     {"pl": "Warstwowe fale trochoidalne ze spienionymi grzywami",
      "en": "Layered trochoidal waves with foaming crests in Edo-period style"}),
    ("opart", "ART",
     {"pl": "Iluzja optyczna Op-Art", "en": "Op-Art optical illusion"},
     {"pl": "Deformacja siatki fazowej w stylu Victora Vasarely'ego",
      "en": "Phase-modulated grid deformation in the style of Victor Vasarely"}),
    ("stained", "ART",
     {"pl": "Witra\u017c gotycki i rozeta", "en": "Gothic stained-glass rose"},
     {"pl": "Geometria sakralna z ostro\u0142ukami i o\u0142owianymi podzia\u0142ami",
      "en": "Sacred geometry with lancets, oculi and leaded dividers"}),
    ("maze", "ART",
     {"pl": "Labirynt Wilsona + solver BFS", "en": "Wilson maze + BFS solver"},
     {"pl": "Jednorodne drzewo rozpinaj\u0105ce z wymazywaniem p\u0119tli",
      "en": "Uniform spanning tree with loop erasure and shortest path"}),
    ("spirograph", "ART",
     {"pl": "Harmonograf wielowahad\u0142owy", "en": "Multi-pendulum harmonograph"},
     {"pl": "Krzywe interferencyjne 4 sprz\u0119\u017conych wahade\u0142 t\u0142umionych",
      "en": "Interference curves of 4 coupled damped pendula over time"}),
    ("plasma", "ART",
     {"pl": "Magnetohydrodynamika plazmy", "en": "Plasma MHD coronal loops"},
     {"pl": "P\u0119tle koronalne i linie pola w uk\u0142adzie dipolowym",
      "en": "Coronal loops and field lines in a dipole configuration"}),
    ("ridge", "ART",
     {"pl": "Wielop\u0142aszczyznowe pasma g\u00f3rskie", "en": "Layered atmospheric ridges"},
     {"pl": "12 plan\u00f3w grzbiet\u00f3w multifraktalnych z perspektyw\u0105 atmosferyczn\u0105",
      "en": "12 multifractal ridge planes with atmospheric perspective"}),
    ("phyllotaxis", "ART",
     {"pl": "Filotaksja Vogla (137.508\u00b0)", "en": "Vogel phyllotaxis (137.508\u00b0)"},
     {"pl": "Spiralne upakowanie nasion Fibonacciego pod z\u0142otym k\u0105tem",
      "en": "Fibonacci spiral packing of seeds at the golden angle"}),
    ("origami", "ART",
     {"pl": "Teselacja origami Miura-ori", "en": "Miura-ori rigid origami"},
     {"pl": "Sztywne sk\u0142adanie przestrzenne z 4-stopniowym cieniowaniem",
      "en": "Rigid deployable tessellation with 4-step faceted shading"}),
    ("caustics", "ART",
     {"pl": "Kaustyka optyczna Snella", "en": "Snell optical caustics"},
     {"pl": "Za\u0142amanie 1600 promieni na faluj\u0105cej wodzie",
      "en": "1600 refracted rays over a wavy water surface forming bright networks"}),
    ("diffraction", "ART",
     {"pl": "Interferencja wieloszczelinowa", "en": "Multi-slit wave interference"},
     {"pl": "Superpozycja fazowa 5 koherentnych \u017ar\u00f3de\u0142 Huygensa-Fresnela",
      "en": "Phase superposition of 5 coherent Huygens-Fresnel sources"}),
    ("lorenz3d", "3D ",
     {"pl": "Dziwny atraktor Lorenza 3D", "en": "Lorenz 3D strange attractor"},
     {"pl": "Ca\u0142kowanie RK4 w R\u00b3 z rzutem perspektywicznym",
      "en": "RK4 integration in R\u00b3 with perspective projection and butterfly effect"}),
    ("klein3d", "3D ",
     {"pl": "Topologia 3D: Butelka Kleina", "en": "3D Klein bottle topology"},
     {"pl": "Nieorientowalna powierzchnia parametryczna z siatk\u0105 UV",
      "en": "Non-orientable parametric 3D surface with UV meridian mesh"}),
    ("iso3d", "3D ",
     {"pl": "Izometryczny przekr\u00f3j 3D", "en": "Isometric 3D geological section"},
     {"pl": "Aksonometryczny blok z rze\u017ab\u0105 terenu i warstwami litosfery",
      "en": "Axonometric block with terrain relief and lithosphere strata"}),
    ("dla", "3D ",
     {"pl": "Krystalizacja dendrytyczna DLA", "en": "DLA dendritic crystallization"},
     {"pl": "Agregacja ograniczona dyfuzj\u0105 - wzrost z b\u0142\u0105dzenia Browna",
      "en": "Diffusion-limited aggregation - crystal growth via Brownian paths"}),
    ("lenia", "3D ",
     {"pl": "Ci\u0105g\u0142y automat kom\u00f3rkowy Lenia", "en": "Lenia continuous cellular life"},
     {"pl": "Wielopier\u015bcieniowe mikroorganizmy morfogenetyczne",
      "en": "Multi-ring morphogenetic microorganisms in a continuous field"}),
    ("escher", "PRO",
     {"pl": "Niemo\u017cliwa architektura Eschera", "en": "Escher impossible architecture"},
     {"pl": "Kaskada izometrycznych wie\u017c, \u0142uk\u00f3w i schod\u00f3w z cieniami 45\u00b0",
      "en": "Cascade of isometric towers, arches and stairs with 45-degree shadows"}),
    ("pulsar", "PRO",
     {"pl": "Widmo radiowe pulsara PSR B1919+21", "en": "PSR B1919+21 radio spectrum"},
     {"pl": "Stosowane wykresy Unknown Pleasures z ukrywaniem linii",
      "en": "Unknown Pleasures-style stacked profiles with hidden-line removal"}),
    ("girih", "PRO",
     {"pl": "Islamska teselacja gwia\u017adzista Girih", "en": "Islamic Girih star tessellation"},
     {"pl": "Wielok\u0105ty gwia\u017adziste Zellige z przeplataj\u0105cymi si\u0119 wst\u0119gami",
      "en": "Zellige star polygons with interlaced geometric strapwork"}),
    ("hilbert", "PRO",
     {"pl": "Krzywa Hilberta (Space-Filling)", "en": "Hilbert space-filling curve"},
     {"pl": "Ci\u0105g\u0142a krzywa fraktalna rz\u0119du 6 o grubo\u015bci modulowanej FBM",
      "en": "Continuous order-6 fractal curve with FBM-modulated stroke weight"}),
    ("lensing", "PRO",
     {"pl": "Soczewkowanie grawitacyjne Einsteina", "en": "Einstein gravitational lensing"},
     {"pl": "Ugi\u0119cie siatki i galaktyk wok\u00f3\u0142 horyzontu czarnej dziury",
      "en": "Spacetime grid and background galaxies bent around a black-hole horizon"}),
    ("engraving", "PRO",
     {"pl": "Staloryt optyczny Guilloche", "en": "Guilloche optical engraving"},
     {"pl": "Modulacja cz\u0119stotliwo\u015bciowa linii w stylu banknot\u00f3w",
      "en": "Frequency-modulated wave lines in banknote-engraving style"}),
    ("julia", "PRO",
     {"pl": "Zbi\u00f3r Julii (Lemniskaty ucieczki)", "en": "Julia set escape lemniscates"},
     {"pl": "Wektorowe izolinie ekwipotencjalne na p\u0142aszczy\u017anie zespolonej",
      "en": "Vector equipotential contours on the complex plane"}),
    ("metatron", "PRO",
     {"pl": "Siatka Metatrona i Kwiat \u017bycia", "en": "Metatron's Cube & Flower of Life"},
     {"pl": "\u015awi\u0119ta geometria 13 okr\u0119g\u00f3w i rzutowanie bry\u0142 plato\u0144skich",
      "en": "Sacred geometry of 13 circles and Platonic-solid projection"}),
    ("turbine", "PRO",
     {"pl": "Przekr\u00f3j silnika turbowentylatorowego", "en": "Turbofan axial compressor section"},
     {"pl": "Wielostopniowy wirnik spr\u0119\u017carki osiowej z przeciwbie\u017cnymi \u0142opatkami",
      "en": "Multi-stage axial compressor rotor with counter-rotating blades"}),
    ("brutalism", "PRO",
     {"pl": "Szwajcarski brutalizm typograficzny", "en": "Swiss typographic brutalism"},
     {"pl": "Asymetryczny podzia\u0142 BSP i wielkoformatowa typografia Z\u00fcrich 1968",
      "en": "Asymmetric BSP modular grid and large Z\u00fcrich-1968 typography"}),
]

PALETTE_CATALOG = [
    ("custom", "USR",
     {"pl": "CUSTOM \u2014 W\u0142asna Paleta Kolor\u00f3w", "en": "CUSTOM \u2014 Custom palette"},
     {"pl": "Kliknij 4 kafelki poni\u017cej, aby wybra\u0107 dowolne barwy lub wylosuj harmoni\u0119",
      "en": "Click the 4 swatches below to pick any colors or roll a random harmony"}),
    ("sol", "SCI",
     {"pl": "SOL \u2014 Zenith Pergamin", "en": "SOL \u2014 Zenith Parchment"},
     {"pl": "Ciep\u0142y szwajcarski papier, sza\u0142wia i cynober",
      "en": "Warm Swiss paper, sage and cinnabar"}),
    ("midsol", "SCI",
     {"pl": "MIDSOL \u2014 Z\u0142ota Godzina", "en": "MIDSOL \u2014 Golden Hour"},
     {"pl": "Piaskowy pergamin, ochra i palona terakota",
      "en": "Sandy parchment, ochre and burnt terracotta"}),
    ("midluna", "SCI",
     {"pl": "MIDLUNA \u2014 Zmierzch Nautyczny", "en": "MIDLUNA \u2014 Nautical Twilight"},
     {"pl": "G\u0142\u0119bokie indygo, kobalt i koralowy akcent",
      "en": "Deep indigo, cobalt and coral accent"}),
    ("luna", "SCI",
     {"pl": "LUNA \u2014 Astronomiczny Nokturn", "en": "LUNA \u2014 Astronomical Nocturne"},
     {"pl": "Nocny \u0142upek, cyjan i z\u0142oto nawigacyjne",
      "en": "Night slate, cyan and navigation gold"}),
    ("eclipse", "SCI",
     {"pl": "ECLIPSE \u2014 Za\u0107mienie S\u0142o\u0144ca", "en": "ECLIPSE \u2014 Solar Eclipse"},
     {"pl": "Obsydianowa czer\u0144, srebro korony i karmazyn",
      "en": "Obsidian black, corona silver and crimson"}),
    ("blueprint", "SCI",
     {"pl": "BLUEPRINT \u2014 Cyjanotyp ISO", "en": "BLUEPRINT \u2014 ISO Cyanotype"},
     {"pl": "B\u0142\u0119kit pruski, techniczna biel i cynober",
      "en": "Prussian blue, technical white and vermilion"}),
    ("phosphor", "SCI",
     {"pl": "PHOSPHOR \u2014 Radar CRT P31", "en": "PHOSPHOR \u2014 CRT P31 Radar"},
     {"pl": "Ciemny ekran oscyloskopu, fosfor P31 i bursztyn",
      "en": "Dark oscilloscope screen, P31 phosphor and amber"}),
    ("mars", "SCI",
     {"pl": "MARS \u2014 Rekonesans Areologiczny", "en": "MARS \u2014 Areological Recon"},
     {"pl": "Cie\u0144 bazaltu, tlenek \u017celaza i l\u00f3d polarny",
      "en": "Basalt shadow, iron oxide and polar ice"}),
    ("cyberpunk", "SCI",
     {"pl": "CYBERPUNK \u2014 Neo-Tokyo 2077", "en": "CYBERPUNK \u2014 Neo-Tokyo 2077"},
     {"pl": "G\u0142\u0119boki fiolet, neonowa magenta i elektryczny cyjan",
      "en": "Deep violet, neon magenta and electric cyan"}),
    ("amber", "SCI",
     {"pl": "AMBER \u2014 Bursztynowy Terminal", "en": "AMBER \u2014 Amber Terminal"},
     {"pl": "Czer\u0144 w\u0119glowa i ciep\u0142y bursztyn P3",
      "en": "Carbon black and warm P3 amber"}),
    ("arctic", "SCI",
     {"pl": "ARCTIC \u2014 Arktyczny L\u00f3d", "en": "ARCTIC \u2014 Arctic Ice"},
     {"pl": "Mro\u017any b\u0142\u0119kit lodowca, kobalt i karmin",
      "en": "Frosty glacier blue, cobalt and carmine"}),
    ("volcanic", "SCI",
     {"pl": "VOLCANIC \u2014 Magma Bazaltowa", "en": "VOLCANIC \u2014 Basalt Magma"},
     {"pl": "Popi\u00f3\u0142 wulkaniczny, roz\u017carzona lawa i z\u0142oto",
      "en": "Volcanic ash, glowing lava and gold"}),
    ("sakura", "ART",
     {"pl": "SAKURA \u2014 Kwitn\u0105ca Wi\u015bnia", "en": "SAKURA \u2014 Cherry Blossom"},
     {"pl": "Jedwabisty r\u00f3\u017c, grafitowy tusz i karmin",
      "en": "Silky pink, graphite ink and carmine"}),
    ("monochrome", "ART",
     {"pl": "MONOCHROME \u2014 Szwajcarska Siatka", "en": "MONOCHROME \u2014 Swiss Grid"},
     {"pl": "Czysta achromatyczna biel i g\u0142\u0119bia tuszu",
      "en": "Pure achromatic white and ink depth"}),
    ("parchment", "ART",
     {"pl": "PARCHMENT \u2014 Papier Bawe\u0142niany", "en": "PARCHMENT \u2014 Cotton Paper"},
     {"pl": "Archiwalny papier 300g, sepia i cynober",
      "en": "Archival 300g paper, sepia and cinnabar"}),
    ("noir", "ART",
     {"pl": "NOIR \u2014 Obsydian i Z\u0142oto", "en": "NOIR \u2014 Obsidian & Gold"},
     {"pl": "G\u0142\u0119boka czer\u0144, platynowy tusz i bursztyn",
      "en": "Deep black, platinum ink and amber"}),
    ("nordic", "ART",
     {"pl": "NORDIC \u2014 Skandynawski Fiord", "en": "NORDIC \u2014 Scandinavian Fjord"},
     {"pl": "Mglisty b\u0142\u0119kit p\u00f3\u0142nocy, sza\u0142wia i rdzawy akcent",
      "en": "Misty north blue, sage and rust accent"}),
    ("terracotta", "ART",
     {"pl": "TERRACOTTA \u2014 Pustynna Glina", "en": "TERRACOTTA \u2014 Desert Clay"},
     {"pl": "Ciep\u0142a sienna, indygo i gliniany pomara\u0144cz",
      "en": "Warm sienna, indigo and clay orange"}),
    ("bauhaus", "ART",
     {"pl": "BAUHAUS \u2014 Pigmenty Podstawowe", "en": "BAUHAUS \u2014 Primary Pigments"},
     {"pl": "Kremowe p\u0142\u00f3tno, czerwie\u0144 kadmowa i kobalt",
      "en": "Cream canvas, cadmium red and cobalt"}),
    ("sumie", "ART",
     {"pl": "SUMI-E \u2014 Washi i Piecz\u0119\u0107 Hanko", "en": "SUMI-E \u2014 Washi & Hanko"},
     {"pl": "Japo\u0144ski papier czerpany, grafit i cynober",
      "en": "Japanese handmade paper, graphite and cinnabar"}),
    ("biolume", "ART",
     {"pl": "BIOLUME \u2014 G\u0142\u0119bia Pelagiczna", "en": "BIOLUME \u2014 Pelagic Depth"},
     {"pl": "Abisalny granat, turkus lucyferyny i koral",
      "en": "Abyssal navy, luciferin turquoise and coral"}),
    ("solarized", "ART",
     {"pl": "SOLARIZED \u2014 Precyzja L*a*b*", "en": "SOLARIZED \u2014 L*a*b* Precision"},
     {"pl": "\u0141upkowy base03, cyjan i ciep\u0142y pomara\u0144cz",
      "en": "Base03 slate, cyan and warm orange"}),
    ("lavender", "ART",
     {"pl": "LAVENDER \u2014 Astralny Zmierzch", "en": "LAVENDER \u2014 Astral Twilight"},
     {"pl": "Fiolet zmierzchu, srebro i r\u00f3\u017c kwarcowy",
      "en": "Twilight violet, silver and rose quartz"}),
    ("emerald", "ART",
     {"pl": "EMERALD \u2014 Szmaragdowy Las", "en": "EMERALD \u2014 Emerald Forest"},
     {"pl": "G\u0142\u0119boka ziele\u0144 koron drzew, mosi\u0105dz i ko\u015b\u0107 s\u0142oniowa",
      "en": "Deep canopy green, brass and ivory"}),
    ("all", "SET",
     {"pl": "ZESTAW: 4 Pory Dnia", "en": "SET: 4 Times of Day"},
     {"pl": "Generuje naraz: SOL, MIDSOL, MIDLUNA, LUNA",
      "en": "Bundled: SOL, MIDSOL, MIDLUNA, LUNA"}),
    ("curated", "SET",
     {"pl": "ZESTAW: 4 Palety Galeryjne", "en": "SET: 4 Gallery Palettes"},
     {"pl": "Generuje naraz: PARCHMENT, NOIR, NORDIC, TERRACOTTA",
      "en": "Bundled: PARCHMENT, NOIR, NORDIC, TERRACOTTA"}),
    ("all-24", "SET",
     {"pl": "ZESTAW: Wszystkie 24 Palety", "en": "SET: All 24 Palettes"},
     {"pl": "Pe\u0142na kolekcja 24 wariant\u00f3w kolorystycznych",
      "en": "Complete 24-variant color collection"}),
]


# ==============================================================================
#  NOWOCZESNE KOMPONENTY UI 2026 (TOOLTIPS + WEKTOROWE PRZYCISKI PILL)
# ==============================================================================
class HoverTooltip:
    def __init__(self, widget, text_getter):
        self.widget = widget
        self.text_getter = text_getter
        self.tip_win = None
        self._after_id = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _schedule(self, _event=None):
        self._cancel()
        self._after_id = self.widget.after(420, self._show)

    def _cancel(self):
        if self._after_id is not None:
            try:
                self.widget.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None

    def _show(self):
        msg = self.text_getter() if callable(self.text_getter) else str(self.text_getter)
        if not msg:
            return
        x = self.widget.winfo_rootx() + 12
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        self.tip_win = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        frame = tk.Frame(tw, bg="#1E2738", highlightbackground="#3B4963", highlightthickness=1, padx=10, pady=6)
        frame.pack()
        tk.Label(frame, text=msg, bg="#1E2738", fg="#F3F6FA", font=("Sans", 8),
                 justify="left", wraplength=280).pack()

    def _hide(self, _event=None):
        self._cancel()
        if self.tip_win is not None:
            try:
                self.tip_win.destroy()
            except Exception:
                pass
            self.tip_win = None


class PillButton(tk.Canvas):
    """Modern 2026 rounded vector button drawn on Canvas."""
    def __init__(self, parent, text="", command=None, bg_color="#1A2232", hover_color="#253046",
                 fg_color="#F3F6FA", border_color="#2D384E", radius=10, height=32,
                 font=("Sans", 9, "bold"), padx=14, state="normal"):
        self._bg_base = bg_color
        self._bg_hover = hover_color
        self._fg_base = fg_color
        self._border = border_color
        self._radius = radius
        self._height = height
        self._font = font
        self._padx = padx
        self._text = text
        self._command = command
        self._state = state
        self._hovered = False

        parent_bg = parent.cget("bg")
        super().__init__(parent, height=height, bg=parent_bg, highlightthickness=0, bd=0,
                         cursor="hand2" if state == "normal" else "arrow")
        self._recalc_width()
        self.bind("<Configure>", lambda _e: self._draw())
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonRelease-1>", self._on_click)
        self._draw()

    def _recalc_width(self):
        w = max(44, int(len(self._text) * 7.4 + self._padx * 2))
        self.configure(width=w)

    def set_text(self, text):
        self._text = text
        self._recalc_width()
        self._draw()

    def set_colors(self, bg_color=None, fg_color=None, hover_color=None, border_color=None):
        if bg_color is not None:
            self._bg_base = bg_color
        if fg_color is not None:
            self._fg_base = fg_color
        if hover_color is not None:
            self._bg_hover = hover_color
        if border_color is not None:
            self._border = border_color
        self._draw()

    def set_state(self, state):
        self._state = state
        self.configure(cursor="hand2" if state == "normal" else "arrow")
        self._draw()

    def _on_enter(self, _e):
        if self._state == "normal":
            self._hovered = True
            self._draw()

    def _on_leave(self, _e):
        self._hovered = False
        self._draw()

    def _on_click(self, _e):
        if self._state == "normal" and self._command:
            self._command()

    def _round_rect(self, x1, y1, x2, y2, r, **kw):
        pts = [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y1 + r, x1, y1
        ]
        return self.create_polygon(pts, smooth=True, **kw)

    def _draw(self):
        self.delete("all")
        w = max(20, self.winfo_reqwidth(), self.winfo_width())
        h = self._height
        fill = self._bg_hover if (self._hovered and self._state == "normal") else self._bg_base
        fg = self._fg_base if self._state == "normal" else "#5D6B82"
        self._round_rect(1, 1, w - 1, h - 1, self._radius, fill=fill, outline=self._border, width=1)
        self.create_text(w * 0.5, h * 0.5, text=self._text, fill=fg, font=self._font)


# ==============================================================================
#  INTERFEJS GRAFICZNY VectorWallGen STUDIO v12.0 (2026 DESIGN SYSTEM)
# ==============================================================================
class Studio2026GUI(tk.Tk):
    def __init__(self):
        super().__init__(className="vectorwallgen")
        try:
            _ico = os.path.expanduser("~/.local/share/vectorwallgen/icon.png")
            if os.path.exists(_ico):
                self._app_icon_img = tk.PhotoImage(file=_ico)
                self.iconphoto(True, self._app_icon_img)
        except Exception:
            pass

        try:
            if os.path.exists(STATE_FILE):
                with open(STATE_FILE, "r", encoding="utf-8") as _fh:
                    _st = json.load(_fh)
                _saved_lang = _st.get("lang")
                if _saved_lang in LANG_CHOICES:
                    global LANG
                    LANG = _saved_lang
        except Exception:
            pass

        self.title(tr("app_title"))
        self.geometry("1620x990")
        self.minsize(1260, 820)

        # 2026 Obsidian Glass / Studio Color Tokens
        self.c_bg = "#090C12"
        self.c_panel = "#101520"
        self.c_card = "#171E2E"
        self.c_card_hover = "#202A40"
        self.c_card_active = "#26334D"
        self.c_border = "#28334A"
        self.c_fg = "#F4F7FB"
        self.c_muted = "#8E9EB8"
        self.c_accent = "#F0B43C"
        self.c_accent_fg = "#090C12"
        self.c_sci = "#38BDF8"
        self.c_art = "#F472B6"
        self.c_3d = "#34D399"
        self.c_pro = "#FB923C"
        self.c_set = "#A78BFA"
        self.c_ok = "#34D399"

        self.configure(bg=self.c_bg)

        self.all_themes = build_unified_palettes()
        self.custom_colors = {"bg": "#111622", "accent": "#F59E0B", "secondary": "#38BDF8", "ink": "#F8FAFC"}
        self.gpx_file_path = ""
        self.favorites = {"map", "astro", "pulsar", "escher"}

        self.selected_engine = "map"
        self.selected_palette = "sol"
        self.active_tab = "studio"
        self.current_preview_source = None
        self.previous_preview_source = None
        self.compare_ab_mode = False
        self.last_final_png = None
        self.last_html_path = None
        self.tk_preview_img = None
        self.tk_prev_compare_img = None
        self.is_busy = False
        self.render_counter = 0

        self.zoom_level = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self._drag_start = None
        self._zoom_job = None
        self._search_job = None
        self._preview_cache = {}

        self.history_items = []
        self.history_thumbs = []

        # Tk state variables
        self.width_var = tk.StringVar(value="5120")
        self.height_var = tk.StringVar(value="2880")
        self.seed_var = tk.StringVar(value=str(random.randint(100000, 999999)))
        self.out_var = tk.StringVar(value=os.path.expanduser("~/.Pictures/Wallpapers"))
        self.split_var = tk.IntVar(value=1)
        self.sig_var = tk.StringVar(value="")
        self.sym_var = tk.StringVar(value="none")
        self.mood_var = tk.StringVar(value="neutral")
        self.stroke_scale_var = tk.DoubleVar(value=1.0)
        self.html_speed_var = tk.DoubleVar(value=1.0)
        self.export_html_var = tk.BooleanVar(value=True)
        self.solar_cycle_var = tk.BooleanVar(value=True)
        self.show_clock_var = tk.BooleanVar(value=True)
        self.neon_glow_var = tk.BooleanVar(value=False)
        self.film_grain_var = tk.BooleanVar(value=False)
        self.clean_no_hud_var = tk.BooleanVar(value=False)
        self.keep_svg_var = tk.BooleanVar(value=True)
        self.cat_filter_var = tk.StringVar(value="ALL")
        self.search_var = tk.StringVar()
        self.lang_var = tk.StringVar(value=LANG)
        self.search_var.trace_add("write", self._on_search_change)

        # Widget registries for non-destructive i18n
        self.engine_cards = {}
        self.palette_cards = {}
        self.custom_btns = {}
        self.lang_btns = {}
        self.tab_btns = {}
        self.tab_frames = {}
        self.cat_rbs = {}
        self.res_btns = {}
        self.split_rbs = {}
        self.sym_rbs = {}
        self.mood_rbs = {}
        self.fx_chks = []
        self.sec_lbls = {}

        self._setup_ttk_styles()
        self._build_layout()
        self._bind_inspector_wheel_once()
        self._load_app_state()
        self._bind_shortcuts()

    def _setup_ttk_styles(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TScrollbar", background=self.c_card, troughcolor=self.c_panel,
                        bordercolor=self.c_panel, arrowcolor=self.c_muted)
        style.configure("Horizontal.TProgressbar", background=self.c_accent,
                        troughcolor=self.c_card, bordercolor=self.c_card, thickness=4)

    def _bind_shortcuts(self):
        self.bind("<Control-g>", lambda _e: self._start_generation(draft_mode=False))
        self.bind("<Control-d>", lambda _e: self._start_generation(draft_mode=True))
        self.bind("<Control-r>", lambda _e: self._randomize_all())
        self.bind("<Control-s>", lambda _e: self._save_preset())

    def _bind_inspector_wheel_once(self):
        def _is_descendant(widget, ancestor):
            while widget is not None:
                if widget == ancestor:
                    return True
                try:
                    widget = widget.master
                except Exception:
                    return False
            return False

        def _on_wheel(event):
            insp = getattr(self, "insp_canvas", None)
            if insp is None:
                return
            try:
                w = self.winfo_containing(event.x_root, event.y_root)
            except Exception:
                w = None

            step = -2 if (event.num == 4 or getattr(event, "delta", 0) > 0) else 2
            eng_c = getattr(self, "eng_list_canvas", None)
            pal_c = getattr(self, "pal_list_canvas", None)

            if eng_c is not None and _is_descendant(w, eng_c):
                if eng_c.yview() != (0.0, 1.0):
                    eng_c.yview_scroll(step, "units")
                return "break"

            if pal_c is not None and _is_descendant(w, pal_c):
                if pal_c.yview() != (0.0, 1.0):
                    pal_c.yview_scroll(step, "units")
                return "break"

            if _is_descendant(w, insp):
                if insp.yview() != (0.0, 1.0):
                    insp.yview_scroll(step, "units")
                return "break"

        self.bind_all("<Button-4>", _on_wheel)
        self.bind_all("<Button-5>", _on_wheel)
        self.bind_all("<MouseWheel>", _on_wheel)

    def _save_app_state(self):
        try:
            os.makedirs(CONFIG_DIR, exist_ok=True)
            state = {
                "lang": LANG,
                "engine": self.selected_engine,
                "palette": self.selected_palette,
                "favorites": sorted(self.favorites),
                "custom_colors": self.custom_colors,
                "width": self.width_var.get(),
                "height": self.height_var.get(),
                "split_cols": self.split_var.get(),
                "signature": self.sig_var.get(),
                "out_dir": self.out_var.get(),
                "stroke_scale": self.stroke_scale_var.get(),
                "html_speed": self.html_speed_var.get(),
                "symmetry": self.sym_var.get(),
                "mood": self.mood_var.get(),
                "export_html": self.export_html_var.get(),
                "solar_cycle": self.solar_cycle_var.get(),
                "show_clock": self.show_clock_var.get(),
                "neon_glow": self.neon_glow_var.get(),
                "film_grain": self.film_grain_var.get(),
                "clean_no_hud": self.clean_no_hud_var.get(),
                "keep_svg": self.keep_svg_var.get(),
            }
            with open(STATE_FILE, "w", encoding="utf-8") as fh:
                json.dump(state, fh, indent=2)
        except Exception:
            pass

    def _load_app_state(self):
        if not os.path.exists(STATE_FILE):
            self._select_engine("map")
            self._select_palette("sol")
            return
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as fh:
                st = json.load(fh)
            if "favorites" in st and isinstance(st["favorites"], list):
                self.favorites = set(st["favorites"])
            if "custom_colors" in st:
                self.custom_colors.update(st["custom_colors"])
                for k, hex_val in self.custom_colors.items():
                    if k in self.custom_btns:
                        btn, lbl_key = self.custom_btns[k]
                        btn.configure(text=f"{tr(lbl_key)}\n{hex_val}", bg=hex_val, fg=self._contrast_fg(hex_val))
            self.width_var.set(str(st.get("width", "5120")))
            self.height_var.set(str(st.get("height", "2880")))
            self.split_var.set(int(st.get("split_cols", 1)))
            self.sig_var.set(str(st.get("signature", "")))
            self.out_var.set(st.get("out_dir", os.path.expanduser("~/.Pictures/Wallpapers")))
            self.stroke_scale_var.set(float(st.get("stroke_scale", 1.0)))
            self.html_speed_var.set(float(st.get("html_speed", 1.0)))
            self.sw_val_lbl.configure(text=f"{self.stroke_scale_var.get():.1f}x")
            self.spd_val_lbl.configure(text=f"{self.html_speed_var.get():.1f}x")
            self.sym_var.set(st.get("symmetry", "none"))
            self.mood_var.set(st.get("mood", "neutral"))
            self.export_html_var.set(bool(st.get("export_html", True)))
            self.solar_cycle_var.set(bool(st.get("solar_cycle", True)))
            self.show_clock_var.set(bool(st.get("show_clock", True)))
            self.neon_glow_var.set(bool(st.get("neon_glow", False)))
            self.film_grain_var.set(bool(st.get("film_grain", False)))
            self.clean_no_hud_var.set(bool(st.get("clean_no_hud", False)))
            self.keep_svg_var.set(bool(st.get("keep_svg", True)))
            self._select_engine(st.get("engine", "map"))
            self._select_palette(st.get("palette", "sol"))
        except Exception:
            self._select_engine("map")
            self._select_palette("sol")

    def _set_language(self, lang: str):
        global LANG
        if lang not in LANG_CHOICES or lang == LANG:
            return
        LANG = lang
        self.lang_var.set(lang)
        self._save_app_state()
        self._apply_language()

    def _apply_language(self):
        self.title(tr("app_title"))
        self.tagline_lbl.configure(text=tr("tagline"))

        for l_key, btn in self.lang_btns.items():
            is_active = (l_key == LANG)
            btn.set_colors(
                bg_color=(self.c_accent if is_active else self.c_card),
                fg_color=(self.c_accent_fg if is_active else self.c_muted),
            )

        for t_key, (btn, str_key) in self.tab_btns.items():
            btn.set_text(tr(str_key))

        self.btn_folder.set_text(tr("btn_folder"))
        self.btn_set_wall.set_text(tr("btn_setwall"))
        self.btn_copy_clip.set_text(tr("btn_copy_clip"))
        self.btn_open_html.set_text(tr("btn_open_html"))
        self.btn_open_file.set_text(tr("btn_open_png"))
        self.btn_save_preset.set_text(tr("btn_save_preset"))
        self.btn_load_preset.set_text(tr("btn_load_preset"))
        self.btn_smart_pair.set_text(tr("btn_smart_pair"))
        self.btn_randomize.set_text(tr("btn_randomize"))
        self.btn_compare.set_text(tr("btn_compare"))

        for sec_key, lbl in self.sec_lbls.items():
            lbl.configure(text=f"  {tr(sec_key)}")

        for cat_key, rb in self.cat_rbs.items():
            rb.configure(text=tr(cat_key))

        if self.gpx_file_path:
            self.gpx_lbl.configure(text=tr("gpx_loaded", name=os.path.basename(self.gpx_file_path)))
        else:
            self.gpx_lbl.configure(text=tr("gpx_none"))
        self.btn_gpx.configure(text=tr("btn_gpx"))

        self.custom_lbl.configure(text=tr("custom_label"))
        self.btn_random_harmony.configure(text=tr("btn_random_harmony"))
        for c_key, (btn, lbl_key) in self.custom_btns.items():
            hex_val = self.custom_colors[c_key]
            btn.configure(text=f"{tr(lbl_key)}\n{hex_val}")

        for res_key, btn in self.res_btns.items():
            btn.configure(text=tr(res_key))

        self.split_lbl.configure(text=tr("split_label"))
        for sp_key, rb in self.split_rbs.items():
            rb.configure(text=tr(sp_key))

        self.sig_lbl.configure(text=tr("sig_label"))

        self.sym_lbl.configure(text=tr("sym_label"))
        for s_key, rb in self.sym_rbs.items():
            rb.configure(text=tr(s_key))

        self.mood_lbl.configure(text=tr("mood_label"))
        for m_key, rb in self.mood_rbs.items():
            rb.configure(text=tr(m_key))

        self.stroke_lbl.configure(text=tr("stroke_label"))
        self.speed_lbl.configure(text=tr("speed_label"))
        for chk, chk_key in self.fx_chks:
            chk.configure(text=tr(chk_key))

        self.daemon_desc_lbl.configure(text=tr("daemon_desc"))
        self.btn_daemon_on.set_text(tr("btn_daemon_on"))
        self.btn_daemon_off.set_text(tr("btn_daemon_off"))
        self._refresh_daemon_status()

        self.btn_draft.set_text(tr("btn_draft"))
        self.btn_pack.set_text(tr("btn_pack"))
        self.btn_render.set_text(tr("btn_generate"))

        for z_key, btn in self.zoom_btns.items():
            btn.configure(text=tr(z_key))

        if self.is_busy:
            self.status_badge.configure(text=tr("status_rendering"))
        elif self.render_counter == 0:
            self.status_badge.configure(text=tr("status_ready"))
        elif self.last_final_png:
            self.status_badge.configure(text=tr("status_saved", n=self.render_counter))
        else:
            self.status_badge.configure(text=tr("status_preview", n=self.render_counter))

        self.hist_lbl.configure(text=tr("hist_label"))

        for key, cat, title_field, _ in PALETTE_CATALOG:
            if key in self.palette_cards:
                _, _, t_lbl = self.palette_cards[key]
                t_lbl.configure(text=_loc(title_field))

        self._select_engine(self.selected_engine)
        self._select_palette(self.selected_palette)
        if not self.current_preview_source:
            self._redraw_preview_canvas()

    def _switch_tab(self, tab_key: str):
        self.active_tab = tab_key
        for k, frame in self.tab_frames.items():
            if k == tab_key:
                frame.pack(fill="x", expand=True)
            else:
                frame.pack_forget()
        for k, (btn, _) in self.tab_btns.items():
            is_act = (k == tab_key)
            btn.set_colors(
                bg_color=(self.c_accent if is_act else self.c_card),
                fg_color=(self.c_accent_fg if is_act else self.c_fg),
                hover_color=("#F6C358" if is_act else self.c_card_hover),
            )
        self.insp_canvas.yview_moveto(0.0)

    def _build_layout(self):
        # Modern 2026 Floating Top Command Bar
        topbar = tk.Frame(self, bg=self.c_panel, height=62,
                          highlightbackground=self.c_border, highlightthickness=1)
        topbar.pack(fill="x", side="top")
        topbar.pack_propagate(False)

        brand_box = tk.Frame(topbar, bg=self.c_panel)
        brand_box.pack(side="left", padx=(18, 12))
        tk.Label(brand_box, text="\u25c8  VectorWallGen", bg=self.c_panel, fg=self.c_accent,
                 font=("Sans", 13, "bold")).pack(side="left")
        self.tagline_lbl = tk.Label(brand_box, text=tr("tagline"), bg=self.c_card, fg=self.c_sci,
                                    font=("Monospace", 8, "bold"), padx=7, pady=2)
        self.tagline_lbl.pack(side="left", padx=(8, 0))

        # Language pills
        lang_frame = tk.Frame(topbar, bg=self.c_panel)
        lang_frame.pack(side="left", padx=(6, 12))
        for l_key in LANG_CHOICES:
            is_active = (l_key == LANG)
            b = PillButton(
                lang_frame, text=l_key.upper(),
                bg_color=(self.c_accent if is_active else self.c_card),
                fg_color=(self.c_accent_fg if is_active else self.c_muted),
                hover_color=("#F6C358" if is_active else self.c_card_hover),
                radius=8, height=28, padx=10, font=("Sans", 8, "bold"),
                command=lambda lk=l_key: self._set_language(lk))
            b.pack(side="left", padx=2)
            self.lang_btns[l_key] = b

        # Right-side quick actions (modern PillButtons)
        self.btn_folder = PillButton(
            topbar, text=tr("btn_folder"), bg_color=self.c_card, fg_color=self.c_fg,
            hover_color=self.c_card_hover, height=32, padx=11,
            command=self._open_output_dir)
        self.btn_folder.pack(side="right", padx=(3, 16))

        self.btn_set_wall = PillButton(
            topbar, text=tr("btn_setwall"), bg_color=self.c_card, fg_color=self.c_ok,
            hover_color=self.c_card_hover, height=32, padx=11, state="disabled",
            command=self._set_desktop_wallpaper)
        self.btn_set_wall.pack(side="right", padx=3)

        self.btn_copy_clip = PillButton(
            topbar, text=tr("btn_copy_clip"), bg_color=self.c_card, fg_color=self.c_fg,
            hover_color=self.c_card_hover, height=32, padx=11, state="disabled",
            command=self._copy_png_clipboard)
        self.btn_copy_clip.pack(side="right", padx=3)
        HoverTooltip(self.btn_copy_clip, lambda: tr("tip_copy_clip"))

        self.btn_open_html = PillButton(
            topbar, text=tr("btn_open_html"), bg_color=self.c_card, fg_color=self.c_sci,
            hover_color=self.c_card_hover, height=32, padx=10, state="disabled",
            command=self._open_last_html)
        self.btn_open_html.pack(side="right", padx=3)

        self.btn_open_file = PillButton(
            topbar, text=tr("btn_open_png"), bg_color=self.c_card, fg_color=self.c_fg,
            hover_color=self.c_card_hover, height=32, padx=10, state="disabled",
            command=self._open_last_file)
        self.btn_open_file.pack(side="right", padx=3)

        self.btn_save_preset = PillButton(
            topbar, text=tr("btn_save_preset"), bg_color=self.c_card, fg_color=self.c_fg,
            hover_color=self.c_card_hover, height=32, padx=10,
            command=self._save_preset)
        self.btn_save_preset.pack(side="right", padx=3)

        self.btn_load_preset = PillButton(
            topbar, text=tr("btn_load_preset"), bg_color=self.c_card, fg_color=self.c_fg,
            hover_color=self.c_card_hover, height=32, padx=10,
            command=self._load_preset)
        self.btn_load_preset.pack(side="right", padx=3)

        self.btn_randomize = PillButton(
            topbar, text=tr("btn_randomize"), bg_color=self.c_card, fg_color=self.c_art,
            hover_color=self.c_card_hover, height=32, padx=11,
            command=self._randomize_all)
        self.btn_randomize.pack(side="right", padx=(3, 8))

        self.btn_smart_pair = PillButton(
            topbar, text=tr("btn_smart_pair"), bg_color=self.c_card, fg_color=self.c_ok,
            hover_color=self.c_card_hover, height=32, padx=11,
            command=self._smart_pair_current_engine)
        self.btn_smart_pair.pack(side="right", padx=3)
        HoverTooltip(self.btn_smart_pair, lambda: tr("tip_smart_pair"))

        workspace = tk.Frame(self, bg=self.c_bg)
        workspace.pack(fill="both", expand=True)

        # Left Inspector Rail with Segmented Navigation Tabs
        inspector_wrap = tk.Frame(workspace, bg=self.c_panel, width=540,
                                  highlightbackground=self.c_border, highlightthickness=1)
        inspector_wrap.pack(side="left", fill="y")
        inspector_wrap.pack_propagate(False)

        tab_bar = tk.Frame(inspector_wrap, bg=self.c_bg, height=46, padx=12, pady=7)
        tab_bar.pack(fill="x", side="top")
        tab_bar.pack_propagate(False)
        for t_key, str_key in (("studio", "tab_studio"), ("comp", "tab_comp"), ("auto", "tab_auto")):
            tb = PillButton(
                tab_bar, text=tr(str_key),
                bg_color=(self.c_accent if t_key == "studio" else self.c_card),
                fg_color=(self.c_accent_fg if t_key == "studio" else self.c_fg),
                hover_color=("#F6C358" if t_key == "studio" else self.c_card_hover),
                radius=9, height=30, padx=12, font=("Sans", 9, "bold"),
                command=lambda tk_k=t_key: self._switch_tab(tk_k))
            tb.pack(side="left", padx=(0, 6))
            self.tab_btns[t_key] = (tb, str_key)

        # Sticky bottom action dock inside inspector
        action_dock = tk.Frame(inspector_wrap, bg=self.c_panel, padx=16, pady=12,
                               highlightbackground=self.c_border, highlightthickness=1)
        action_dock.pack(fill="x", side="bottom")

        dock_top = tk.Frame(action_dock, bg=self.c_panel)
        dock_top.pack(fill="x", pady=(0, 8))
        self.btn_draft = PillButton(
            dock_top, text=tr("btn_draft"), bg_color=self.c_card, fg_color=self.c_sci,
            hover_color=self.c_card_hover, height=36, padx=14, font=("Sans", 9, "bold"),
            command=lambda: self._start_generation(draft_mode=True))
        self.btn_draft.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.btn_pack = PillButton(
            dock_top, text=tr("btn_pack"), bg_color=self.c_card, fg_color=self.c_art,
            hover_color=self.c_card_hover, height=36, padx=14, font=("Sans", 9, "bold"),
            command=lambda: self._start_generation(draft_mode=False, mobile_pack=True))
        self.btn_pack.pack(side="left", fill="x", expand=True)

        self.btn_render = PillButton(
            action_dock, text=tr("btn_generate"), bg_color=self.c_accent, fg_color=self.c_accent_fg,
            hover_color="#F7C455", border_color=self.c_accent, height=44, padx=18,
            font=("Sans", 11, "bold"),
            command=lambda: self._start_generation(draft_mode=False))
        self.btn_render.pack(fill="x")

        # Scrollable tab body
        self.insp_canvas = tk.Canvas(inspector_wrap, bg=self.c_panel, highlightthickness=0)
        insp_scroll = ttk.Scrollbar(inspector_wrap, orient="vertical", command=self.insp_canvas.yview)
        self.insp_inner = tk.Frame(self.insp_canvas, bg=self.c_panel)
        self.insp_window = self.insp_canvas.create_window((0, 0), window=self.insp_inner, anchor="nw")
        self.insp_canvas.configure(yscrollcommand=insp_scroll.set)
        insp_scroll.pack(side="right", fill="y")
        self.insp_canvas.pack(side="left", fill="both", expand=True)
        self.insp_inner.bind("<Configure>",
                             lambda _e: self.insp_canvas.configure(scrollregion=self.insp_canvas.bbox("all")))
        self.insp_canvas.bind("<Configure>",
                              lambda e: self.insp_canvas.itemconfig(self.insp_window, width=e.width))

        self._build_inspector_tabs(self.insp_inner)

        # Right Stage (Telemetry Header + Preview Canvas + Session Filmstrip + Console)
        stage = tk.Frame(workspace, bg=self.c_bg)
        stage.pack(side="left", fill="both", expand=True, padx=16, pady=14)

        info_bar = tk.Frame(stage, bg=self.c_panel, height=48,
                            highlightbackground=self.c_border, highlightthickness=1)
        info_bar.pack(fill="x", pady=(0, 10))
        info_bar.pack_propagate(False)

        self.active_summary_lbl = tk.Label(info_bar, text="", bg=self.c_panel, fg=self.c_fg,
                                           font=("Sans", 10, "bold"), anchor="w")
        self.active_summary_lbl.pack(side="left", padx=14, fill="x", expand=True)

        self.btn_compare = PillButton(
            info_bar, text=tr("btn_compare"), bg_color=self.c_card, fg_color=self.c_muted,
            hover_color=self.c_card_hover, radius=7, height=28, padx=10, font=("Sans", 8, "bold"),
            command=self._toggle_compare_ab)
        self.btn_compare.pack(side="right", padx=(4, 8))
        HoverTooltip(self.btn_compare, lambda: tr("tip_compare"))

        self.zoom_btns = {}
        for z_key, z_val in (("zoom_fit", 1.0), ("zoom_150", 1.5), ("zoom_200", 2.0)):
            zb = tk.Button(info_bar, text=tr(z_key), bg=self.c_card, fg=self.c_muted,
                           relief="flat", font=("Sans", 8, "bold"), padx=8, pady=3,
                           cursor="hand2", command=lambda zv=z_val: self._set_zoom(zv))
            zb.pack(side="right", padx=2)
            self.zoom_btns[z_key] = zb

        self.status_badge = tk.Label(info_bar, text=tr("status_ready"), bg=self.c_card,
                                     fg=self.c_sci, font=("Monospace", 9, "bold"), padx=10, pady=3)
        self.status_badge.pack(side="right", padx=8)

        self.preview_canvas = tk.Canvas(stage, bg="#06080D",
                                        highlightbackground=self.c_border, highlightthickness=1,
                                        cursor="fleur")
        self.preview_canvas.pack(fill="both", expand=True)
        self.preview_canvas.bind("<Configure>", lambda _e: self._redraw_preview_canvas())
        self.preview_canvas.bind("<MouseWheel>", self._on_preview_zoom)
        self.preview_canvas.bind("<Button-4>", self._on_preview_zoom)
        self.preview_canvas.bind("<Button-5>", self._on_preview_zoom)
        self.preview_canvas.bind("<ButtonPress-1>", self._on_pan_start)
        self.preview_canvas.bind("<B1-Motion>", self._on_pan_move)

        hist_bar = tk.Frame(stage, bg=self.c_panel, height=78,
                            highlightbackground=self.c_border, highlightthickness=1)
        hist_bar.pack(fill="x", pady=(10, 0))
        hist_bar.pack_propagate(False)

        self.hist_lbl = tk.Label(hist_bar, text=tr("hist_label"), bg=self.c_card, fg=self.c_muted,
                                 font=("Monospace", 8, "bold"), width=10)
        self.hist_lbl.pack(side="left", fill="y")
        self.hist_strip = tk.Frame(hist_bar, bg=self.c_panel)
        self.hist_strip.pack(side="left", fill="both", expand=True, padx=6, pady=4)

        bottom_box = tk.Frame(stage, bg=self.c_panel,
                              highlightbackground=self.c_border, highlightthickness=1)
        bottom_box.pack(fill="x", pady=(10, 0))
        self.progress = ttk.Progressbar(bottom_box, mode="indeterminate", style="Horizontal.TProgressbar")
        self.progress.pack(fill="x")
        self.log_box = tk.Text(bottom_box, height=3, bg=self.c_panel, fg=self.c_muted,
                               font=("Monospace", 9), relief="flat", padx=10, pady=5,
                               state="disabled", wrap="word")
        self.log_box.pack(fill="x")

    def _section_header(self, parent, step_num, sec_key):
        hdr = tk.Frame(parent, bg=self.c_panel)
        hdr.pack(fill="x", padx=16, pady=(14, 6))
        tk.Label(hdr, text=step_num, bg=self.c_accent, fg=self.c_accent_fg,
                 font=("Monospace", 8, "bold"), padx=6, pady=2).pack(side="left")
        lbl = tk.Label(hdr, text=f"  {tr(sec_key)}", bg=self.c_panel, fg=self.c_fg,
                       font=("Sans", 10, "bold"))
        lbl.pack(side="left")
        self.sec_lbls[sec_key] = lbl

    def _build_inspector_tabs(self, parent):
        f_studio = tk.Frame(parent, bg=self.c_panel)
        f_comp = tk.Frame(parent, bg=self.c_panel)
        f_auto = tk.Frame(parent, bg=self.c_panel)
        self.tab_frames = {"studio": f_studio, "comp": f_comp, "auto": f_auto}
        f_studio.pack(fill="x", expand=True)

        # ================= TAB 1: STUDIO (ENGINES + PALETTES) =================
        self._section_header(f_studio, "01", "sec_engine")

        filter_row = tk.Frame(f_studio, bg=self.c_panel)
        filter_row.pack(fill="x", padx=16, pady=(0, 6))
        for cat_val, cat_key in (("ALL", "cat_all"), ("FAV", "cat_fav"), ("SCI", "cat_sci"),
                                 ("ART", "cat_art"), ("3D ", "cat_3d"), ("PRO", "cat_pro")):
            rb = tk.Radiobutton(filter_row, text=tr(cat_key), variable=self.cat_filter_var, value=cat_val,
                                indicatoron=False, bg=self.c_card, fg=self.c_fg, selectcolor=self.c_accent,
                                activebackground=self.c_card_hover, relief="flat", font=("Sans", 8, "bold"),
                                padx=7, pady=4, cursor="hand2",
                                command=self._refresh_engine_list)
            rb.pack(side="left", padx=(0, 3))
            self.cat_rbs[cat_key] = rb

        tk.Entry(f_studio, textvariable=self.search_var, bg=self.c_card, fg=self.c_fg,
                 insertbackground=self.c_fg, relief="flat", font=("Sans", 9),
                 highlightbackground=self.c_border, highlightthickness=1,
                 ).pack(fill="x", padx=16, pady=(0, 6), ipady=5)

        eng_frame = tk.Frame(f_studio, bg=self.c_bg,
                             highlightbackground=self.c_border, highlightthickness=1)
        eng_frame.pack(fill="x", padx=16, pady=(0, 6))
        self.eng_list_canvas = tk.Canvas(eng_frame, bg=self.c_bg, height=195, highlightthickness=0)
        eng_sb = ttk.Scrollbar(eng_frame, orient="vertical", command=self.eng_list_canvas.yview)
        self.eng_list_inner = tk.Frame(self.eng_list_canvas, bg=self.c_bg)
        self.eng_win = self.eng_list_canvas.create_window((0, 0), window=self.eng_list_inner, anchor="nw")
        self.eng_list_canvas.configure(yscrollcommand=eng_sb.set)
        eng_sb.pack(side="right", fill="y")
        self.eng_list_canvas.pack(side="left", fill="both", expand=True)
        self.eng_list_inner.bind("<Configure>",
                                 lambda _e: self.eng_list_canvas.configure(scrollregion=self.eng_list_canvas.bbox("all")))
        self.eng_list_canvas.bind("<Configure>",
                                  lambda e: self.eng_list_canvas.itemconfig(self.eng_win, width=e.width))

        self.eng_detail_card = tk.Frame(f_studio, bg=self.c_card, padx=12, pady=8,
                                        highlightbackground=self.c_border, highlightthickness=1)
        self.eng_detail_card.pack(fill="x", padx=16, pady=(0, 4))
        self.eng_detail_title = tk.Label(self.eng_detail_card, text="", bg=self.c_card,
                                         fg=self.c_accent, font=("Sans", 9, "bold"), anchor="w")
        self.eng_detail_title.pack(fill="x")
        self.eng_detail_desc = tk.Label(self.eng_detail_card, text="", bg=self.c_card, fg=self.c_fg,
                                        font=("Sans", 8), anchor="w", justify="left", wraplength=465)
        self.eng_detail_desc.pack(fill="x", pady=(2, 0))

        gpx_row = tk.Frame(f_studio, bg=self.c_panel)
        gpx_row.pack(fill="x", padx=16, pady=(2, 2))
        self.gpx_lbl = tk.Label(gpx_row, text=tr("gpx_none"), bg=self.c_panel, fg=self.c_muted,
                                font=("Sans", 8), anchor="w")
        self.gpx_lbl.pack(side="left", fill="x", expand=True)
        self.btn_gpx = tk.Button(gpx_row, text=tr("btn_gpx"), bg=self.c_card, fg=self.c_sci, relief="flat",
                                 font=("Sans", 8, "bold"), padx=8, pady=2, cursor="hand2",
                                 command=self._browse_gpx)
        self.btn_gpx.pack(side="right")

        self._refresh_engine_list()

        # Section 02: Palette
        self._section_header(f_studio, "02", "sec_palette")

        pal_frame = tk.Frame(f_studio, bg=self.c_bg,
                             highlightbackground=self.c_border, highlightthickness=1)
        pal_frame.pack(fill="x", padx=16, pady=(0, 6))
        self.pal_list_canvas = tk.Canvas(pal_frame, bg=self.c_bg, height=175, highlightthickness=0)
        pal_sb = ttk.Scrollbar(pal_frame, orient="vertical", command=self.pal_list_canvas.yview)
        self.pal_list_inner = tk.Frame(self.pal_list_canvas, bg=self.c_bg)
        self.pal_win = self.pal_list_canvas.create_window((0, 0), window=self.pal_list_inner, anchor="nw")
        self.pal_list_canvas.configure(yscrollcommand=pal_sb.set)
        pal_sb.pack(side="right", fill="y")
        self.pal_list_canvas.pack(side="left", fill="both", expand=True)
        self.pal_list_inner.bind("<Configure>",
                                 lambda _e: self.pal_list_canvas.configure(scrollregion=self.pal_list_canvas.bbox("all")))
        self.pal_list_canvas.bind("<Configure>",
                                  lambda e: self.pal_list_canvas.itemconfig(self.pal_win, width=e.width))

        custom_box = tk.Frame(f_studio, bg=self.c_card, padx=10, pady=8,
                              highlightbackground=self.c_border, highlightthickness=1)
        custom_box.pack(fill="x", padx=16, pady=(0, 4))
        top_c_row = tk.Frame(custom_box, bg=self.c_card)
        top_c_row.pack(fill="x", pady=(0, 5))
        self.custom_lbl = tk.Label(top_c_row, text=tr("custom_label"), bg=self.c_card, fg=self.c_muted,
                                   font=("Sans", 8, "bold"))
        self.custom_lbl.pack(side="left")
        self.btn_random_harmony = tk.Button(
            top_c_row, text=tr("btn_random_harmony"), bg=self.c_panel, fg=self.c_accent,
            relief="flat", font=("Sans", 8, "bold"), padx=8, pady=2, cursor="hand2",
            command=self._randomize_custom_harmony)
        self.btn_random_harmony.pack(side="right")

        swatches_row = tk.Frame(custom_box, bg=self.c_card)
        swatches_row.pack(fill="x")
        for c_key, lbl_key in (("bg", "lbl_bg"), ("accent", "lbl_accent"),
                               ("secondary", "lbl_secondary"), ("ink", "lbl_ink")):
            col_hex = self.custom_colors[c_key]
            cell = tk.Frame(swatches_row, bg=self.c_card)
            cell.pack(side="left", expand=True, fill="x", padx=2)
            btn = tk.Button(cell, text=f"{tr(lbl_key)}\n{col_hex}", bg=col_hex,
                            fg=self._contrast_fg(col_hex), relief="flat",
                            font=("Monospace", 8, "bold"), pady=4, cursor="hand2",
                            command=lambda k=c_key: self._pick_custom_color(k))
            btn.pack(fill="x")
            self.custom_btns[c_key] = (btn, lbl_key)

        self.pal_detail_card = tk.Frame(f_studio, bg=self.c_card, padx=12, pady=7,
                                        highlightbackground=self.c_border, highlightthickness=1)
        self.pal_detail_card.pack(fill="x", padx=16, pady=(0, 14))
        self.pal_detail_title = tk.Label(self.pal_detail_card, text="", bg=self.c_card,
                                         fg=self.c_accent, font=("Sans", 9, "bold"), anchor="w")
        self.pal_detail_title.pack(fill="x")
        self.pal_detail_desc = tk.Label(self.pal_detail_card, text="", bg=self.c_card, fg=self.c_fg,
                                        font=("Sans", 8), anchor="w", wraplength=465)
        self.pal_detail_desc.pack(fill="x")

        self._build_palette_list()

        # ================= TAB 2: COMPOSITION & FX =================
        self._section_header(f_comp, "03", "sec_res_seed")
        res_card = tk.Frame(f_comp, bg=self.c_card, padx=12, pady=10,
                            highlightbackground=self.c_border, highlightthickness=1)
        res_card.pack(fill="x", padx=16, pady=(0, 4))

        res_seed_box = tk.Frame(res_card, bg=self.c_card)
        res_seed_box.pack(fill="x", pady=(0, 8))

        tk.Entry(res_seed_box, textvariable=self.width_var, width=7, bg=self.c_panel,
                 fg=self.c_fg, insertbackground=self.c_fg, relief="flat",
                 font=("Monospace", 10, "bold"), justify="center",
                 highlightbackground=self.c_border, highlightthickness=1).pack(side="left", ipady=4)
        tk.Label(res_seed_box, text="\u00d7", bg=self.c_card, fg=self.c_muted,
                 font=("Sans", 10, "bold")).pack(side="left", padx=4)
        tk.Entry(res_seed_box, textvariable=self.height_var, width=7, bg=self.c_panel,
                 fg=self.c_fg, insertbackground=self.c_fg, relief="flat",
                 font=("Monospace", 10, "bold"), justify="center",
                 highlightbackground=self.c_border, highlightthickness=1).pack(side="left", ipady=4)

        tk.Label(res_seed_box, text="  SEED:", bg=self.c_card, fg=self.c_muted,
                 font=("Sans", 9, "bold")).pack(side="left")
        tk.Entry(res_seed_box, textvariable=self.seed_var, width=9, bg=self.c_panel,
                 fg=self.c_fg, insertbackground=self.c_fg, relief="flat",
                 font=("Monospace", 10, "bold"), justify="center",
                 highlightbackground=self.c_border, highlightthickness=1).pack(side="left", padx=(4, 4), ipady=4)
        tk.Button(res_seed_box, text="\U0001F3B2", bg=self.c_panel, fg=self.c_fg,
                  activebackground=self.c_card_hover, relief="flat", font=("Sans", 9, "bold"),
                  padx=8, pady=3, cursor="hand2",
                  command=self._randomize_seed).pack(side="left")

        presets = [("res_fhd", "1920", "1080"), ("res_2k", "2560", "1440"),
                   ("res_4k", "3840", "2160"), ("res_5k", "5120", "2880"),
                   ("res_21x9", "5120", "2160"), ("res_mobile", "1440", "3200")]
        p_row = tk.Frame(res_card, bg=self.c_card)
        p_row.pack(fill="x", pady=(0, 8))
        for res_key, wv, hv in presets:
            rb = tk.Button(p_row, text=tr(res_key), bg=self.c_panel, fg=self.c_fg,
                           activebackground=self.c_accent, activeforeground=self.c_accent_fg,
                           relief="flat", font=("Sans", 8, "bold"), padx=8, pady=3, cursor="hand2",
                           command=lambda w=wv, h=hv: (self.width_var.set(w),
                                                       self.height_var.set(h),
                                                       self._update_summary()))
            rb.pack(side="left", padx=(0, 4))
            self.res_btns[res_key] = rb

        split_row = tk.Frame(res_card, bg=self.c_card)
        split_row.pack(fill="x")
        self.split_lbl = tk.Label(split_row, text=tr("split_label"), bg=self.c_card, fg=self.c_fg,
                                  font=("Sans", 8, "bold"))
        self.split_lbl.pack(side="left")
        HoverTooltip(self.split_lbl, lambda: tr("tip_split"))
        for sp_val, sp_key in ((1, "split_1"), (2, "split_2"), (3, "split_3")):
            rb = tk.Radiobutton(split_row, text=tr(sp_key), variable=self.split_var, value=sp_val,
                                indicatoron=False, bg=self.c_panel, fg=self.c_fg,
                                selectcolor=self.c_accent, relief="flat",
                                font=("Sans", 8, "bold"), padx=8, pady=3, cursor="hand2",
                                command=lambda sv=sp_val: self._apply_monitor_span(sv))
            rb.pack(side="right", padx=2)
            self.split_rbs[sp_key] = rb

        # Section 04: Symmetry, Mood & Custom Signature
        self._section_header(f_comp, "04", "sec_kaleido")
        sym_card = tk.Frame(f_comp, bg=self.c_card, padx=12, pady=10,
                            highlightbackground=self.c_border, highlightthickness=1)
        sym_card.pack(fill="x", padx=16, pady=(0, 4))

        self.sym_lbl = tk.Label(sym_card, text=tr("sym_label"), bg=self.c_card, fg=self.c_fg,
                                font=("Sans", 8, "bold"), anchor="w")
        self.sym_lbl.pack(fill="x", pady=(0, 3))
        sym_row = tk.Frame(sym_card, bg=self.c_card)
        sym_row.pack(fill="x", pady=(0, 8))
        for s_val, s_key in (("none", "sym_none"), ("mirror-x", "sym_mx"),
                             ("mirror-y", "sym_my"), ("quad", "sym_quad"),
                             ("kaleido-6", "sym_rosette"), ("kaleido-8", "sym_octa"),
                             ("tile-2x2", "sym_tile")):
            rb = tk.Radiobutton(sym_row, text=tr(s_key), variable=self.sym_var, value=s_val,
                                indicatoron=False, bg=self.c_panel, fg=self.c_fg,
                                selectcolor=self.c_accent, relief="flat",
                                font=("Sans", 7, "bold"), padx=5, pady=3,
                                cursor="hand2")
            rb.pack(side="left", padx=(0, 3))
            self.sym_rbs[s_key] = rb

        self.mood_lbl = tk.Label(sym_card, text=tr("mood_label"), bg=self.c_card, fg=self.c_fg,
                                 font=("Sans", 8, "bold"), anchor="w")
        self.mood_lbl.pack(fill="x", pady=(0, 3))
        mood_row = tk.Frame(sym_card, bg=self.c_card)
        mood_row.pack(fill="x", pady=(0, 8))
        for m_val, m_key in (("neutral", "mood_neutral"), ("golden", "mood_golden"),
                             ("nocturne", "mood_nocturne"), ("aurora", "mood_aurora"),
                             ("blueprint", "mood_blueprint")):
            rb = tk.Radiobutton(mood_row, text=tr(m_key), variable=self.mood_var, value=m_val,
                                indicatoron=False, bg=self.c_panel, fg=self.c_fg,
                                selectcolor=self.c_sci, relief="flat",
                                font=("Sans", 7, "bold"), padx=6, pady=3,
                                cursor="hand2")
            rb.pack(side="left", padx=(0, 3))
            self.mood_rbs[m_key] = rb

        self.sig_lbl = tk.Label(sym_card, text=tr("sig_label"), bg=self.c_card, fg=self.c_muted,
                                font=("Sans", 8, "bold"), anchor="w")
        self.sig_lbl.pack(fill="x", pady=(0, 3))
        tk.Entry(sym_card, textvariable=self.sig_var, bg=self.c_panel, fg=self.c_fg,
                 insertbackground=self.c_fg, relief="flat", font=("Monospace", 9),
                 highlightbackground=self.c_border, highlightthickness=1,
                 ).pack(fill="x", ipady=4)

        # Section 05: HTML5 & Post-FX
        self._section_header(f_comp, "05", "sec_html_fx")
        fx_card = tk.Frame(f_comp, bg=self.c_card, padx=12, pady=10,
                           highlightbackground=self.c_border, highlightthickness=1)
        fx_card.pack(fill="x", padx=16, pady=(0, 14))

        sw_row = tk.Frame(fx_card, bg=self.c_card)
        sw_row.pack(fill="x", pady=(0, 4))
        self.stroke_lbl = tk.Label(sw_row, text=tr("stroke_label"), bg=self.c_card, fg=self.c_fg,
                                   font=("Sans", 8, "bold"))
        self.stroke_lbl.pack(side="left")
        self.sw_val_lbl = tk.Label(sw_row, text=f"{self.stroke_scale_var.get():.1f}x",
                                   bg=self.c_card, fg=self.c_accent,
                                   font=("Monospace", 9, "bold"), width=5)
        self.sw_val_lbl.pack(side="right")
        tk.Scale(sw_row, from_=0.4, to=2.5, resolution=0.1, orient="horizontal",
                 variable=self.stroke_scale_var, showvalue=False,
                 bg=self.c_card, fg=self.c_fg, troughcolor=self.c_bg, highlightthickness=0,
                 command=lambda v: self.sw_val_lbl.configure(text=f"{float(v):.1f}x"),
                 ).pack(side="right", fill="x", expand=True, padx=8)

        spd_row = tk.Frame(fx_card, bg=self.c_card)
        spd_row.pack(fill="x", pady=(0, 6))
        self.speed_lbl = tk.Label(spd_row, text=tr("speed_label"), bg=self.c_card, fg=self.c_fg,
                                  font=("Sans", 8, "bold"))
        self.speed_lbl.pack(side="left")
        self.spd_val_lbl = tk.Label(spd_row, text=f"{self.html_speed_var.get():.1f}x",
                                    bg=self.c_card, fg=self.c_sci,
                                    font=("Monospace", 9, "bold"), width=5)
        self.spd_val_lbl.pack(side="right")
        tk.Scale(spd_row, from_=0.2, to=3.0, resolution=0.1, orient="horizontal",
                 variable=self.html_speed_var, showvalue=False,
                 bg=self.c_card, fg=self.c_fg, troughcolor=self.c_bg, highlightthickness=0,
                 command=lambda v: self.spd_val_lbl.configure(text=f"{float(v):.1f}x"),
                 ).pack(side="right", fill="x", expand=True, padx=8)

        chk_opts = [
            (self.export_html_var, "chk_html", self.c_sci),
            (self.solar_cycle_var, "chk_solar", self.c_fg),
            (self.show_clock_var, "chk_clock", self.c_fg),
            (self.neon_glow_var, "chk_glow", self.c_fg),
            (self.film_grain_var, "chk_grain", self.c_fg),
            (self.clean_no_hud_var, "chk_clean", self.c_fg),
            (self.keep_svg_var, "chk_svg", self.c_muted),
        ]
        for var, chk_key, fg_col in chk_opts:
            cb = tk.Checkbutton(fx_card, text=tr(chk_key), variable=var, bg=self.c_card, fg=fg_col,
                                selectcolor=self.c_bg, activebackground=self.c_card, activeforeground=fg_col,
                                font=("Sans", 8, "bold" if var is self.export_html_var else "normal"),
                                cursor="hand2", anchor="w")
            cb.pack(fill="x", pady=1)
            self.fx_chks.append((cb, chk_key))

        # ================= TAB 3: AUTOMATION & CURATED PRESETS =================
        self._section_header(f_auto, "06", "sec_curated")
        gal_card = tk.Frame(f_auto, bg=self.c_card, padx=10, pady=8,
                            highlightbackground=self.c_border, highlightthickness=1)
        gal_card.pack(fill="x", padx=16, pady=(0, 4))
        for p_title, p_eng, p_pal, p_seed, p_sym, p_mood, p_glow in CURATED_PRESETS:
            row = tk.Frame(gal_card, bg=self.c_panel, padx=8, pady=5, cursor="hand2")
            row.pack(fill="x", pady=2)
            lbl1 = tk.Label(row, text=f"\u2726 {p_title}", bg=self.c_panel, fg=self.c_fg,
                            font=("Sans", 9, "bold"), anchor="w")
            lbl1.pack(side="left", fill="x", expand=True)
            lbl2 = tk.Label(row, text=f"{p_eng.upper()} \u00b7 {p_pal.upper()}", bg=self.c_card,
                            fg=self.c_accent, font=("Monospace", 8, "bold"), padx=6, pady=1)
            lbl2.pack(side="right")
            for w in (row, lbl1, lbl2):
                w.bind("<Button-1>", lambda _e, pr=(p_title, p_eng, p_pal, p_seed, p_sym, p_mood, p_glow): self._apply_curated_preset(pr))

        self._section_header(f_auto, "07", "sec_daemon")
        d_card = tk.Frame(f_auto, bg=self.c_card, padx=12, pady=10,
                          highlightbackground=self.c_border, highlightthickness=1)
        d_card.pack(fill="x", padx=16, pady=(0, 4))
        self.daemon_desc_lbl = tk.Label(d_card, text=tr("daemon_desc"), bg=self.c_card, fg=self.c_fg,
                                        font=("Sans", 8), anchor="w", justify="left", wraplength=465)
        self.daemon_desc_lbl.pack(fill="x", pady=(0, 8))
        self.daemon_status_lbl = tk.Label(d_card, text="", bg=self.c_panel, fg=self.c_sci,
                                          font=("Monospace", 8, "bold"), padx=8, pady=4, anchor="w")
        self.daemon_status_lbl.pack(fill="x", pady=(0, 8))

        d_btns = tk.Frame(d_card, bg=self.c_card)
        d_btns.pack(fill="x")
        self.btn_daemon_on = PillButton(
            d_btns, text=tr("btn_daemon_on"), bg_color=self.c_ok, fg_color=self.c_accent_fg,
            hover_color="#4ADE80", height=32, padx=12, font=("Sans", 8, "bold"),
            command=self._enable_systemd_daemon)
        self.btn_daemon_on.pack(side="left", padx=(0, 6))

        self.btn_daemon_off = PillButton(
            d_btns, text=tr("btn_daemon_off"), bg_color=self.c_panel, fg_color=self.c_fg,
            hover_color=self.c_card_hover, height=32, padx=12, font=("Sans", 8, "bold"),
            command=self._disable_systemd_daemon)
        self.btn_daemon_off.pack(side="left")
        self._refresh_daemon_status()

        self._section_header(f_auto, "08", "sec_output")
        dir_box = tk.Frame(f_auto, bg=self.c_panel)
        dir_box.pack(fill="x", padx=16, pady=(0, 18))
        tk.Entry(dir_box, textvariable=self.out_var, bg=self.c_card, fg=self.c_fg,
                 insertbackground=self.c_fg, relief="flat", font=("Sans", 9),
                 highlightbackground=self.c_border, highlightthickness=1,
                 ).pack(side="left", fill="x", expand=True, ipady=5)
        tk.Button(dir_box, text="...", bg=self.c_card, fg=self.c_fg,
                  activebackground=self.c_card_hover, relief="flat",
                  font=("Sans", 9, "bold"), padx=10, pady=4, cursor="hand2",
                  command=self._browse_dir).pack(side="left", padx=(6, 0))

    def _apply_monitor_span(self, cols: int):
        try:
            h = max(360, int(self.height_var.get()))
        except ValueError:
            h = 1440
        single_w = int(round(h * (16.0 / 9.0)))
        self.width_var.set(str(single_w * cols))
        self._update_summary()

    def _apply_curated_preset(self, preset):
        p_title, p_eng, p_pal, p_seed, p_sym, p_mood, p_glow = preset
        self.seed_var.set(str(p_seed))
        self.sym_var.set(p_sym)
        self.mood_var.set(p_mood)
        self.neon_glow_var.set(p_glow)
        self._select_engine(p_eng)
        self._select_palette(p_pal)
        self._log(tr("preset_loaded_log", name=p_title))
        self._start_generation(draft_mode=True)

    def _refresh_daemon_status(self):
        active = is_systemd_timer_active()
        self.daemon_status_lbl.configure(
            text=tr("daemon_active") if active else tr("daemon_inactive"),
            fg=self.c_ok if active else self.c_muted)

    def _enable_systemd_daemon(self):
        try:
            w = int(self.width_var.get())
            h = int(self.height_var.get())
            install_systemd_diurnal_timer(
                self.selected_engine, w, h, os.path.expanduser(self.out_var.get()),
                symmetry=self.sym_var.get(), mood=self.mood_var.get())
            self._log(tr("daemon_on_log"))
            self._refresh_daemon_status()
        except Exception as exc:
            self._log(tr("daemon_err_log", exc=exc))

    def _disable_systemd_daemon(self):
        try:
            remove_systemd_diurnal_timer()
            self._log(tr("daemon_off_log"))
            self._refresh_daemon_status()
        except Exception as exc:
            self._log(tr("daemon_err_log", exc=exc))

    def _toggle_compare_ab(self):
        self.compare_ab_mode = not self.compare_ab_mode
        self.btn_compare.set_colors(
            bg_color=(self.c_accent if self.compare_ab_mode else self.c_card),
            fg_color=(self.c_accent_fg if self.compare_ab_mode else self.c_muted),
        )
        self._redraw_preview_canvas()

    def _set_zoom(self, z_val):
        self.zoom_level = z_val
        self.pan_x = 0.0
        self.pan_y = 0.0
        self._redraw_preview_canvas()

    def _on_preview_zoom(self, event):
        if not self.current_preview_source or self.is_busy:
            return
        factor = 1.15 if (event.num == 4 or getattr(event, "delta", 0) > 0) else 0.87
        self.zoom_level = max(0.5, min(2.5, self.zoom_level * factor))
        self._update_summary()
        if self._zoom_job is not None:
            try:
                self.after_cancel(self._zoom_job)
            except Exception:
                pass
        self._zoom_job = self.after(180, self._redraw_preview_canvas)

    def _on_pan_start(self, event):
        self._drag_start = (event.x, event.y)

    def _on_pan_move(self, event):
        if self._drag_start and self.current_preview_source:
            self.pan_x += event.x - self._drag_start[0]
            self.pan_y += event.y - self._drag_start[1]
            self._drag_start = (event.x, event.y)
            if self._zoom_job is not None:
                try:
                    self.after_cancel(self._zoom_job)
                except Exception:
                    pass
            self._zoom_job = self.after(40, self._redraw_preview_canvas)

    def _browse_gpx(self):
        chosen = filedialog.askopenfilename(
            title=tr("dlg_gpx"),
            filetypes=[(tr("dlg_gpx_filter"), "*.gpx"), (tr("dlg_all_files"), "*.*")])
        if chosen:
            self.gpx_file_path = chosen
            self.gpx_lbl.configure(text=tr("gpx_loaded", name=os.path.basename(chosen)), fg=self.c_ok)
            self._select_engine("map")

    def _save_preset(self):
        data = {
            "lang": LANG,
            "engine": self.selected_engine,
            "palette": self.selected_palette,
            "custom_colors": self.custom_colors,
            "width": self.width_var.get(),
            "height": self.height_var.get(),
            "split_cols": self.split_var.get(),
            "signature": self.sig_var.get(),
            "seed": self.seed_var.get(),
            "symmetry": self.sym_var.get(),
            "mood": self.mood_var.get(),
            "stroke_scale": self.stroke_scale_var.get(),
            "html_speed": self.html_speed_var.get(),
            "neon_glow": self.neon_glow_var.get(),
            "film_grain": self.film_grain_var.get(),
            "clean_no_hud": self.clean_no_hud_var.get(),
        }
        path = filedialog.asksaveasfilename(
            title=tr("dlg_save_preset"),
            defaultextension=".json", filetypes=[(tr("dlg_preset_filter"), "*.json")],
            initialfile=f"preset-{self.selected_engine}-{self.seed_var.get()}.json")
        if path:
            try:
                with open(path, "w", encoding="utf-8") as fh:
                    json.dump(data, fh, indent=2)
                self._log(tr("preset_saved_log", path=path))
            except OSError as exc:
                messagebox.showerror(tr("err_preset_title"), tr("err_preset_msg", exc=exc))

    def _load_preset(self):
        path = filedialog.askopenfilename(
            title=tr("dlg_load_preset"),
            filetypes=[(tr("dlg_preset_filter"), "*.json")])
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if "custom_colors" in data:
                self.custom_colors.update(data["custom_colors"])
                for k, hex_val in self.custom_colors.items():
                    if k in self.custom_btns:
                        btn, lbl_key = self.custom_btns[k]
                        btn.configure(text=f"{tr(lbl_key)}\n{hex_val}", bg=hex_val, fg=self._contrast_fg(hex_val))
            self.width_var.set(str(data.get("width", "5120")))
            self.height_var.set(str(data.get("height", "2880")))
            self.split_var.set(int(data.get("split_cols", 1)))
            self.sig_var.set(str(data.get("signature", "")))
            self.seed_var.set(str(data.get("seed", "123456")))
            self.sym_var.set(data.get("symmetry", "none"))
            self.mood_var.set(data.get("mood", "neutral"))
            self.stroke_scale_var.set(float(data.get("stroke_scale", 1.0)))
            self.html_speed_var.set(float(data.get("html_speed", 1.0)))
            self.sw_val_lbl.configure(text=f"{self.stroke_scale_var.get():.1f}x")
            self.spd_val_lbl.configure(text=f"{self.html_speed_var.get():.1f}x")
            self.neon_glow_var.set(bool(data.get("neon_glow", False)))
            self.film_grain_var.set(bool(data.get("film_grain", False)))
            self.clean_no_hud_var.set(bool(data.get("clean_no_hud", False)))
            self._select_engine(data.get("engine", "map"))
            self._select_palette(data.get("palette", "sol"))
            self._log(tr("preset_loaded_log", name=os.path.basename(path)))
            self._start_generation(draft_mode=True)
        except Exception as exc:
            messagebox.showerror(tr("err_preset_title"), tr("err_preset_msg", exc=exc))

    def _contrast_fg(self, hex_col):
        h = hex_col.lstrip("#")
        lum = (0.299 * int(h[0:2], 16) + 0.587 * int(h[2:4], 16) + 0.114 * int(h[4:6], 16)) / 255.0
        return "#090C12" if lum > 0.52 else "#F8FAFC"

    def _pick_custom_color(self, key):
        chosen = colorchooser.askcolor(color=self.custom_colors[key],
                                       title=f"{tr('custom_label').split(':')[0]}: {key.upper()}")
        if chosen and chosen[1]:
            hex_val = chosen[1].upper()
            self.custom_colors[key] = hex_val
            btn, lbl_key = self.custom_btns[key]
            btn.configure(text=f"{tr(lbl_key)}\n{hex_val}", bg=hex_val, fg=self._contrast_fg(hex_val))
            self._select_palette("custom")

    def _randomize_custom_harmony(self):
        dark_bg = random.random() < 0.65
        h_base = random.random()
        if dark_bg:
            r, g, b = colorsys.hls_to_rgb(h_base, random.uniform(0.06, 0.13), random.uniform(0.18, 0.42))
            ri, gi, bi = colorsys.hls_to_rgb(h_base, 0.92, 0.12)
        else:
            r, g, b = colorsys.hls_to_rgb(h_base, random.uniform(0.91, 0.96), random.uniform(0.15, 0.35))
            ri, gi, bi = colorsys.hls_to_rgb(h_base, 0.12, 0.18)
        h_acc = (h_base + random.choice([0.38, 0.5, 0.62])) % 1.0
        h_sec = (h_base + random.choice([0.15, 0.25, 0.75])) % 1.0
        ra, ga, ba = colorsys.hls_to_rgb(h_acc, 0.54 if dark_bg else 0.46, 0.82)
        rs, gs, bs = colorsys.hls_to_rgb(h_sec, 0.56 if dark_bg else 0.42, 0.65)
        new_cols = {
            "bg": f"#{int(r*255):02X}{int(g*255):02X}{int(b*255):02X}",
            "accent": f"#{int(ra*255):02X}{int(ga*255):02X}{int(ba*255):02X}",
            "secondary": f"#{int(rs*255):02X}{int(gs*255):02X}{int(bs*255):02X}",
            "ink": f"#{int(ri*255):02X}{int(gi*255):02X}{int(bi*255):02X}",
        }
        self.custom_colors.update(new_cols)
        for k, hex_val in new_cols.items():
            btn, lbl_key = self.custom_btns[k]
            btn.configure(text=f"{tr(lbl_key)}\n{hex_val}", bg=hex_val, fg=self._contrast_fg(hex_val))
        self._select_palette("custom")

    def _toggle_favorite(self, key: str):
        if key in self.favorites:
            self.favorites.remove(key)
        else:
            self.favorites.add(key)
        self._save_app_state()
        self._refresh_engine_list()

    def _on_search_change(self, *_):
        if self._search_job is not None:
            try:
                self.after_cancel(self._search_job)
            except Exception:
                pass
        self._search_job = self.after(150, self._refresh_engine_list)

    def _refresh_engine_list(self):
        self._search_job = None
        for w in self.eng_list_inner.winfo_children():
            w.destroy()
        self.engine_cards.clear()

        cat_filter = self.cat_filter_var.get()
        query = self.search_var.get().strip().lower()

        for entry in ENGINES_CATALOG:
            key, cat, title_field, desc_field = entry
            title_txt = _loc(title_field)
            desc_txt = _loc(desc_field)
            if cat_filter == "FAV" and key not in self.favorites:
                continue
            if cat_filter not in ("ALL", "FAV") and cat != cat_filter:
                continue
            if query and query not in key.lower() and query not in title_txt.lower() and query not in desc_txt.lower():
                continue

            is_sel = (key == self.selected_engine)
            is_fav = (key in self.favorites)
            bg_col = self.c_card_active if is_sel else self.c_panel
            row = tk.Frame(self.eng_list_inner, bg=bg_col, padx=8, pady=4, cursor="hand2")
            row.pack(fill="x", pady=1)

            star_lbl = tk.Label(row, text="\u2605" if is_fav else "\u2606", bg=bg_col,
                                fg=self.c_accent if is_fav else self.c_muted,
                                font=("Sans", 10), cursor="hand2")
            star_lbl.pack(side="left", padx=(0, 5))
            star_lbl.bind("<Button-1>", lambda _e, k=key: self._toggle_favorite(k))

            badge_col = self.c_sci if cat == "SCI" else (self.c_art if cat == "ART"
                        else (self.c_pro if cat == "PRO" else self.c_3d))
            b_lbl = tk.Label(row, text=cat, bg=self.c_card, fg=badge_col,
                             font=("Monospace", 8, "bold"), width=4)
            b_lbl.pack(side="left", padx=(0, 8))
            t_lbl = tk.Label(row, text=f"{key:<11} \u00b7 {title_txt}", bg=bg_col, fg=self.c_fg,
                             font=("Sans", 9, "bold" if is_sel else "normal"), anchor="w")
            t_lbl.pack(side="left", fill="x", expand=True)

            for widget in (row, b_lbl, t_lbl):
                widget.bind("<Button-1>", lambda _e, k=key: self._select_engine(k))
            self.engine_cards[key] = (row, t_lbl)

    def _select_engine(self, key):
        self.selected_engine = key
        for entry in ENGINES_CATALOG:
            k, cat, title_field, desc_field = entry
            if k == key:
                self.eng_detail_title.configure(text=f"[{cat.strip()}] {key.upper()} \u2014 {_loc(title_field)}")
                self.eng_detail_desc.configure(text=_loc(desc_field))
                break
        self._refresh_engine_list()
        self._update_summary()

    def _build_palette_list(self):
        for entry in PALETTE_CATALOG:
            key, cat, title_field, desc_field = entry
            title_txt = _loc(title_field)
            row = tk.Frame(self.pal_list_inner, bg=self.c_panel, padx=8, pady=4, cursor="hand2")
            row.pack(fill="x", pady=1)

            badge_col = self.c_accent if cat == "USR" else (self.c_set if cat == "SET"
                        else (self.c_sci if cat == "SCI" else self.c_art))
            b_lbl = tk.Label(row, text=cat, bg=self.c_card, fg=badge_col,
                             font=("Monospace", 8, "bold"), width=4)
            b_lbl.pack(side="left", padx=(0, 8))

            swatch = tk.Canvas(row, width=64, height=14, bg=self.c_panel, highlightthickness=0)
            swatch.pack(side="left", padx=(0, 8))
            if key in self.all_themes:
                p = self.all_themes[key]
                cols = [p["bg_edge"], p["bg_center"], p["secondary"], p["accent"], p["text"]]
                for idx, col in enumerate(cols):
                    swatch.create_rectangle(idx * 12, 1, idx * 12 + 11, 13, fill=col, outline="")
            elif key == "custom":
                swatch.create_text(32, 7, text=tr("custom_4hex"), fill=self.c_accent,
                                   font=("Monospace", 7, "bold"))
            else:
                swatch.create_text(32, 7, text="MULTI", fill=self.c_set,
                                   font=("Monospace", 7, "bold"))

            t_lbl = tk.Label(row, text=title_txt, bg=self.c_panel, fg=self.c_fg,
                             font=("Sans", 9), anchor="w")
            t_lbl.pack(side="left", fill="x", expand=True)

            for widget in (row, b_lbl, swatch, t_lbl):
                widget.bind("<Button-1>", lambda _e, k=key: self._select_palette(k))
            self.palette_cards[key] = (row, swatch, t_lbl)

    def _select_palette(self, key):
        self.selected_palette = key
        for k, (row, swatch, t_lbl) in self.palette_cards.items():
            is_sel = (k == key)
            bg_col = self.c_card_active if is_sel else self.c_panel
            row.configure(bg=bg_col)
            swatch.configure(bg=bg_col)
            t_lbl.configure(bg=bg_col, font=("Sans", 9, "bold" if is_sel else "normal"))
        for entry in PALETTE_CATALOG:
            k, cat, title_field, desc_field = entry
            if k == key:
                self.pal_detail_title.configure(text=f"[{cat}] {_loc(title_field)}")
                self.pal_detail_desc.configure(text=_loc(desc_field))
                break
        self._update_summary()

    def _update_summary(self):
        try:
            w = self.width_var.get()
            h = self.height_var.get()
        except Exception:
            w, h = "?", "?"
        z = int(self.zoom_level * 100)
        sp = self.split_var.get()
        sp_tag = f" ({sp}\u00d7)" if sp > 1 else ""
        self.active_summary_lbl.configure(
            text=f"{self.selected_engine.upper()}  \u00b7  {self.selected_palette.upper()}"
                 f"  \u00b7  {w}\u00d7{h}{sp_tag}  \u00b7  SEED #{self.seed_var.get()}  \u00b7  ZOOM {z}%")

    def _randomize_seed(self):
        self.seed_var.set(str(random.randint(100000, 999999)))
        self._update_summary()

    def _smart_pair_current_engine(self):
        choices = SMART_PAIRINGS.get(self.selected_engine)
        if not choices:
            single_pals = [p[0] for p in PALETTE_CATALOG if p[1] not in ("SET", "USR")]
            pal = random.choice(single_pals)
        else:
            candidates = [p for p in choices if p != self.selected_palette] or list(choices)
            pal = random.choice(candidates)
        seed = random.randint(100000, 999999)
        self.seed_var.set(str(seed))
        self._select_palette(pal)
        self._log(tr("pair_applied_log", engine=self.selected_engine.upper(), palette=pal.upper(), seed=seed))
        self._start_generation(draft_mode=True)

    def _randomize_all(self):
        eng = random.choice(ENGINES_CATALOG)[0]
        single_pals = [p[0] for p in PALETTE_CATALOG if p[1] not in ("SET", "USR")]
        pal = random.choice(single_pals)
        self.seed_var.set(str(random.randint(100000, 999999)))
        self._select_engine(eng)
        self._select_palette(pal)
        self._start_generation(draft_mode=True)

    def _browse_dir(self):
        chosen = filedialog.askdirectory(initialdir=self.out_var.get())
        if chosen:
            self.out_var.set(chosen)

    def _open_output_dir(self):
        try:
            dirs = ensure_output_subdirs(self.out_var.get())
            if shutil.which("xdg-open"):
                subprocess.Popen(["xdg-open", dirs["base"]])
            else:
                self._log(tr("log_out_dir", path=dirs["base"]))
        except Exception as exc:
            self._log(f"[WARN] {exc}")

    def _open_last_file(self):
        target = self.last_final_png or self.current_preview_source
        if target and os.path.exists(target):
            subprocess.Popen(["xdg-open", target])

    def _open_last_html(self):
        if self.last_html_path and os.path.exists(self.last_html_path):
            subprocess.Popen(["xdg-open", self.last_html_path])

    def _copy_png_clipboard(self):
        if not self.last_final_png or not os.path.exists(self.last_final_png):
            return
        try:
            copy_png_to_clipboard(self.last_final_png)
            self._log(tr("clip_copied_log"))
        except Exception as exc:
            self._log(tr("clip_err_log", exc=exc))

    def _set_desktop_wallpaper(self):
        if not self.last_final_png or not os.path.exists(self.last_final_png):
            return
        try:
            set_linux_wallpaper(self.last_final_png)
            self._log(tr("log_set_wall", path=self.last_final_png))
        except Exception as exc:
            self._log(tr("log_set_wall_err", exc=exc))

    def _log(self, msg):
        try:
            self.log_box.configure(state="normal")
            self.log_box.insert("end", msg + "\n")
            self.log_box.see("end")
            self.log_box.configure(state="disabled")
        except Exception:
            pass

    def _push_history(self, engine, palette, seed, preview_svg):
        idx = len(self.history_items)
        thumb_path = f"/tmp/ultimatum_thumb_{idx}_{seed}.png"

        def worker():
            try:
                subprocess.run(
                    ["rsvg-convert", "--unlimited", "-w", "108", "-h", "60",
                     preview_svg, "-o", thumb_path],
                    check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
                self.after(0, self._on_thumb_ready, engine, palette, seed, preview_svg, thumb_path)
            except Exception:
                pass

        threading.Thread(target=worker, daemon=True).start()

    def _on_thumb_ready(self, engine, palette, seed, preview_svg, thumb_path):
        try:
            img = tk.PhotoImage(file=thumb_path)
            self.history_thumbs.append(img)
            item = {"engine": engine, "palette": palette, "seed": seed, "svg": preview_svg, "img": img}
            self.history_items.append(item)
            btn = tk.Button(self.hist_strip, image=img, bg=self.c_card,
                            activebackground=self.c_accent, relief="flat", bd=1, cursor="hand2",
                            command=lambda it=item: self._restore_history_item(it))
            btn.pack(side="left", padx=3)
            if len(self.hist_strip.winfo_children()) > 10:
                self.hist_strip.winfo_children()[0].destroy()
        except Exception:
            pass

    def _restore_history_item(self, item):
        self.seed_var.set(str(item["seed"]))
        self._select_engine(item["engine"])
        self._select_palette(item["palette"])
        if os.path.exists(item["svg"]):
            self.previous_preview_source = self.current_preview_source
            self.current_preview_source = item["svg"]
            self._preview_cache.clear()
            self._set_zoom(1.0)

    def _start_generation(self, draft_mode, mobile_pack=False):
        if self.is_busy:
            return
        try:
            width = int(self.width_var.get())
            height = int(self.height_var.get())
            seed = int(self.seed_var.get())
            if width <= 0 or height <= 0 or seed <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(tr("err_bad_dims_title"), tr("err_bad_dims_msg"))
            return

        self._save_app_state()

        if draft_mode:
            aspect = width / max(1, height)
            render_w = 1280
            render_h = max(360, int(round(render_w / aspect)))
        else:
            render_w, render_h = width, height

        self.is_busy = True
        for b in (self.btn_draft, self.btn_pack, self.btn_render):
            b.set_state("disabled")
        self.status_badge.configure(text=tr("status_rendering"), fg=self.c_accent)
        self.progress.start(10)

        custom_pal = build_custom_palette(
            self.custom_colors["bg"], self.custom_colors["accent"],
            self.custom_colors["secondary"], self.custom_colors["ink"], "USER-CUSTOM")

        opts = {
            "mode_type": self.selected_engine,
            "color_mode": self.selected_palette,
            "custom_palette": custom_pal,
            "width": render_w, "height": render_h, "seed": seed,
            "split_cols": self.split_var.get(),
            "signature": self.sig_var.get().strip(),
            "out_dir": os.path.expanduser(self.out_var.get().strip()),
            "keep_svg": self.keep_svg_var.get(),
            "export_html": self.export_html_var.get(),
            "solar_cycle": self.solar_cycle_var.get(),
            "show_clock": self.show_clock_var.get(),
            "html_speed": self.html_speed_var.get(),
            "stroke_scale": self.stroke_scale_var.get(),
            "symmetry": self.sym_var.get(),
            "mood": self.mood_var.get(),
            "film_grain": self.film_grain_var.get(),
            "neon_glow": self.neon_glow_var.get(),
            "clean_no_hud": self.clean_no_hud_var.get(),
            "draft_mode": draft_mode,
            "mobile_pack": mobile_pack,
        }
        tag = tr("tag_draft") if draft_mode else (tr("tag_pack") if mobile_pack else tr("tag_final"))
        self._log(tr("log_start",
                     tag=tag, engine=opts["mode_type"].upper(), palette=opts["color_mode"].upper(),
                     w=render_w, h=render_h, seed=seed))

        threading.Thread(target=self._worker_render, args=(opts,), daemon=True).start()

    def _worker_render(self, opts):
        mode_type = opts["mode_type"]
        color_mode = opts["color_mode"]
        width, height, seed = opts["width"], opts["height"], opts["seed"]
        draft_mode = opts["draft_mode"]
        renderers = get_all_renderers(gpx_path=self.gpx_file_path)

        if mode_type not in renderers:
            self.after(0, self._log, f"[ERR] Unknown engine: {mode_type}")
            self.after(0, self._on_render_done, None, None, None, draft_mode, mode_type, color_mode, seed)
            return

        if color_mode == "custom":
            selected = {"custom": opts["custom_palette"]}
        elif color_mode == "all":
            selected = {k: self.all_themes[k] for k in ("sol", "midsol", "midluna", "luna")}
        elif color_mode == "curated":
            selected = {k: self.all_themes[k] for k in ("parchment", "noir", "nordic", "terracotta")}
        elif color_mode == "all-24":
            selected = dict(self.all_themes)
        else:
            selected = {color_mode: self.all_themes.get(color_mode, self.all_themes["sol"])}

        if draft_mode:
            first_key = next(iter(selected))
            selected = {first_key: selected[first_key]}
            dirs = {"base": "/tmp", "html": "/tmp", "png": "/tmp", "svg": "/tmp"}
            prefix = f"ultimatum-draft-{self.render_counter}"
            suffix = ""
        else:
            dirs = ensure_output_subdirs(opts["out_dir"])
            sci_modes = ("map", "city", "world", "astro", "circuit", "abyss", "orbital",
                         "quantum", "mycelium", "gravity", "chrono", "seismo", "cybernet", "biolume", "cymatics", "topo_classic")
            if mode_type in sci_modes:
                series_prefix = "carto"
            elif mode_type in ("lorenz3d", "klein3d", "iso3d", "dla", "lenia"):
                series_prefix = "dim3d"
            else:
                series_prefix = "aetheria"
            prefix = f"{series_prefix}-{mode_type}"
            suffix = resolve_output_suffix(dirs, prefix, list(selected.keys()))

        tasks = []
        for name, palette in selected.items():
            pal_copy = dict(palette)
            if opts.get("signature"):
                pal_copy["label"] = f"{opts['signature']} // {pal_copy['name']}"
            tasks.append((name, pal_copy, width, height, ""))
            if opts.get("mobile_pack") and not draft_mode:
                tasks.append((name, pal_copy, 1440, 3200, "-mobile"))

        def render_one(task):
            name, palette, tw, th, tag_ext = task
            base_name = f"{prefix}-{name}{tag_ext}{suffix}"
            svg_path = os.path.join(dirs["svg"], f"{base_name}.svg")
            png_path = os.path.join(dirs["png"], f"{base_name}.png")
            html_path = os.path.join(dirs["html"], f"{base_name}.html")

            try:
                renderers[mode_type](tw, th, seed, palette, svg_path)
                postprocess_svg_file(
                    svg_path,
                    film_grain=opts["film_grain"], neon_glow=opts["neon_glow"],
                    clean_no_hud=opts["clean_no_hud"], stroke_scale=opts["stroke_scale"],
                    symmetry=opts["symmetry"], mood=opts["mood"])
            except Exception as exc:
                self.after(0, self._log, f"[ERR] Render {base_name}: {exc}")
                return (None, None, None)

            out_html = None
            if opts["export_html"]:
                try:
                    export_animated_html(svg_path, html_path,
                                         f"{mode_type.upper()} // {name.upper()}",
                                         palette, speed_mult=opts["html_speed"],
                                         solar_cycle=opts["solar_cycle"], show_clock=opts["show_clock"])
                    out_html = html_path
                    if not draft_mode:
                        self.after(0, self._log, tr("log_html", name=base_name))
                except Exception as exc:
                    self.after(0, self._log, f"[ERR] HTML {base_name}: {exc}")

            out_png = None
            prev = svg_path
            try:
                subprocess.run(
                    ["rsvg-convert", "--unlimited", "-w", str(tw), "-h", str(th),
                     svg_path, "-o", png_path],
                    check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    text=True, timeout=120)
                if not draft_mode:
                    out_png = png_path
                    self.after(0, self._log, tr("log_png", name=base_name))
                    if opts.get("split_cols", 1) > 1 and not tag_ext:
                        parts_created = split_panorama_png(png_path, opts["split_cols"])
                        for pp in parts_created:
                            self.after(0, self._log, f"[SPAN] -> {os.path.basename(pp)}")
                else:
                    self.after(0, self._log, tr("log_draft_ok", w=tw, h=th))

                if not draft_mode and not opts["keep_svg"] and os.path.exists(svg_path):
                    os.remove(svg_path)
                    prev = png_path
                elif not draft_mode and opts["keep_svg"]:
                    self.after(0, self._log, tr("log_svg", name=base_name))
            except FileNotFoundError:
                self.after(0, self._log, tr("log_no_rsvg", path=svg_path))
            except subprocess.CalledProcessError as err:
                self.after(0, self._log, tr("log_rsvg_err", err=(err.stderr or "").strip()))
            except subprocess.TimeoutExpired:
                self.after(0, self._log, f"[ERR] rsvg-convert timeout: {base_name}")
            return (prev, out_png, out_html)

        workers = max(1, min(4, len(tasks), os.cpu_count() or 2))
        last_preview = last_png = last_html = None
        try:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                results = list(pool.map(render_one, tasks))
            if results:
                last_preview, last_png, last_html = results[-1]
        except Exception as exc:
            self.after(0, self._log, f"[ERR] Render pool: {exc}")

        self.after(0, self._on_render_done,
                   last_preview, last_png, last_html, draft_mode, mode_type, color_mode, seed)

    def _on_render_done(self, preview_path, final_png, final_html,
                        draft_mode, mode_type, color_mode, seed):
        self.is_busy = False
        self.progress.stop()
        for b in (self.btn_draft, self.btn_pack, self.btn_render):
            b.set_state("normal")
        self.render_counter += 1
        badge = tr("status_preview", n=self.render_counter) if draft_mode else tr("status_saved", n=self.render_counter)
        self.status_badge.configure(text=badge, fg=self.c_ok if not draft_mode else self.c_sci)

        if preview_path and os.path.exists(preview_path):
            if self.current_preview_source and self.current_preview_source != preview_path:
                self.previous_preview_source = self.current_preview_source
            self.current_preview_source = preview_path
            self._preview_cache.clear()
            self._set_zoom(1.0)
            if preview_path.endswith(".svg"):
                self._push_history(mode_type, color_mode, seed, preview_path)

        if final_png and os.path.exists(final_png):
            self.last_final_png = final_png
            self.btn_open_file.set_state("normal")
            self.btn_copy_clip.set_state("normal")
            self.btn_set_wall.set_state("normal")

        if final_html and os.path.exists(final_html):
            self.last_html_path = final_html
            self.btn_open_html.set_state("normal")

    def _get_preview_image(self, source, target_w, target_h, suffix="cur"):
        key = (source, target_w, target_h, suffix)
        cached = self._preview_cache.get(key)
        if cached is not None:
            return cached
        tmp = f"/tmp/ultimatum_canvas_fit_{suffix}.png"
        if source.endswith(".svg"):
            subprocess.run(
                ["rsvg-convert", "--unlimited", "-w", str(target_w), "-h", str(target_h),
                 source, "-o", tmp],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
            img = tk.PhotoImage(file=tmp)
        else:
            if HAS_PIL:
                resample = getattr(getattr(Image, "Resampling", Image), "LANCZOS", None)
                pil_img = Image.open(source)
                if resample is not None:
                    pil_img = pil_img.resize((target_w, target_h), resample)
                else:
                    pil_img = pil_img.resize((target_w, target_h), Image.LANCZOS)
                img = ImageTk.PhotoImage(pil_img)
            else:
                raw = tk.PhotoImage(file=source)
                sub = max(1, raw.width() // target_w)
                img = raw.subsample(sub, sub)
        if len(self._preview_cache) >= 8:
            self._preview_cache.pop(next(iter(self._preview_cache)))
        self._preview_cache[key] = img
        return img

    def _redraw_preview_canvas(self):
        self._zoom_job = None
        self.preview_canvas.delete("all")
        cw = self.preview_canvas.winfo_width()
        ch = self.preview_canvas.winfo_height()
        if cw < 40 or ch < 40:
            return
        self._update_summary()

        if not self.current_preview_source or not os.path.exists(self.current_preview_source):
            self.preview_canvas.create_text(cw * 0.5, ch * 0.5 - 14, text=tr("canvas_ph_1"),
                                            fill="#4E5D78", font=("Sans", 15, "bold"))
            self.preview_canvas.create_text(cw * 0.5, ch * 0.5 + 16, text=tr("canvas_ph_2"),
                                            fill="#6E809E", font=("Sans", 10))
            return

        try:
            orig_w = max(1, int(self.width_var.get()))
            orig_h = max(1, int(self.height_var.get()))
        except ValueError:
            orig_w, orig_h = 16, 9

        avail_w = max(120, cw - 32)
        avail_h = max(80, ch - 32)
        ratio = min(avail_w / orig_w, avail_h / orig_h) * self.zoom_level
        target_w = max(64, min(2560, int(orig_w * ratio)))
        target_h = max(36, min(1440, int(orig_h * ratio)))

        try:
            if self.compare_ab_mode and self.previous_preview_source and os.path.exists(self.previous_preview_source):
                half_w = max(64, target_w // 2 - 4)
                half_h = max(36, target_h // 2)
                self.tk_prev_compare_img = self._get_preview_image(self.previous_preview_source, half_w, half_h, "prev")
                self.tk_preview_img = self._get_preview_image(self.current_preview_source, half_w, half_h, "cur")
                self.preview_canvas.create_image(cw * 0.25 + self.pan_x, ch * 0.5 + self.pan_y,
                                                 image=self.tk_prev_compare_img, anchor="center")
                self.preview_canvas.create_image(cw * 0.75 + self.pan_x, ch * 0.5 + self.pan_y,
                                                 image=self.tk_preview_img, anchor="center")
                self.preview_canvas.create_line(cw * 0.5, 16, cw * 0.5, ch - 16, fill=self.c_accent, width=2)
                self.preview_canvas.create_text(cw * 0.25, 24, text="A // PREVIOUS", fill=self.c_muted, font=("Monospace", 9, "bold"))
                self.preview_canvas.create_text(cw * 0.75, 24, text="B // CURRENT", fill=self.c_accent, font=("Monospace", 9, "bold"))
            else:
                self.tk_preview_img = self._get_preview_image(self.current_preview_source, target_w, target_h, "cur")
                self.preview_canvas.create_image(cw * 0.5 + self.pan_x, ch * 0.5 + self.pan_y,
                                                 image=self.tk_preview_img, anchor="center")
        except subprocess.TimeoutExpired:
            self.preview_canvas.create_text(cw * 0.5, ch * 0.5,
                                            text="Preview timeout", fill=self.c_muted)
        except Exception as exc:
            self.preview_canvas.create_text(cw * 0.5, ch * 0.5,
                                            text=f"Preview: {exc}", fill=self.c_muted)


# ==============================================================================
#  PUNKT WEJŚCIA (GUI / CLI / AUTO-WALLPAPER / DIAGNOSTICS)
# ==============================================================================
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
        out_dir = os.path.expanduser(input(tr("cli_prompt_out")).strip() or "~/.Pictures/Wallpapers")
        keep_svg, export_html = True, True
        if color_mode == "custom":
            print(tr("cli_custom_unsupported"))
            color_mode = "sol"

    dirs = ensure_output_subdirs(out_dir)
    if color_mode == "all":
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

    sci_modes = ("map", "city", "world", "astro", "circuit", "abyss", "orbital",
                 "quantum", "mycelium", "gravity", "chrono", "seismo", "cybernet", "biolume", "cymatics", "topo_classic")
    if mode_type in sci_modes:
        series_prefix = "carto"
    elif mode_type in ("lorenz3d", "klein3d", "iso3d", "dla", "lenia"):
        series_prefix = "dim3d"
    else:
        series_prefix = "aetheria"
    prefix = f"{series_prefix}-{mode_type}"
    suffix = resolve_output_suffix(dirs, prefix, list(selected.keys()))

    last_png = None
    for name, palette in selected.items():
        pal_copy = dict(palette)
        if getattr(args, "signature", ""):
            pal_copy["label"] = f"{args.signature} // {pal_copy['name']}"
        base_name = f"{prefix}-{name}{suffix}"
        svg_path = os.path.join(dirs["svg"], f"{base_name}.svg")
        png_path = os.path.join(dirs["png"], f"{base_name}.png")
        html_path = os.path.join(dirs["html"], f"{base_name}.html")

        renderers[mode_type](width, height, seed, pal_copy, svg_path)
        postprocess_svg_file(svg_path, symmetry=args.symmetry, mood=args.mood)

        if export_html:
            try:
                export_animated_html(svg_path, html_path,
                                     f"{mode_type.upper()} // {name.upper()}", pal_copy)
                print(f"  [HTML] {html_path}")
            except Exception as exc:
                print(f"  [WARN] HTML export failed: {exc}", file=sys.stderr)

        try:
            subprocess.run(
                ["rsvg-convert", "--unlimited", "-w", str(width), "-h", str(height),
                 svg_path, "-o", png_path],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, timeout=180)
            print(f"  [PNG]  {png_path}")
            last_png = png_path
            if getattr(args, "split", 1) > 1:
                for sp in split_panorama_png(png_path, args.split):
                    print(f"  [SPAN] {sp}")
            if not keep_svg and os.path.exists(svg_path):
                os.remove(svg_path)
        except FileNotFoundError:
            print(f"  [WARN] Saved SVG ({svg_path}), but 'rsvg-convert' is missing.", file=sys.stderr)
        except subprocess.CalledProcessError as err:
            print(f"  [ERR] rsvg-convert: {(err.stderr or '').strip()}", file=sys.stderr)

    if args.auto_wallpaper and last_png:
        try:
            set_linux_wallpaper(last_png)
            print(f"  [DESK] Wallpaper set: {last_png}")
        except Exception as exc:
            print(f"  [WARN] Set wallpaper failed: {exc}", file=sys.stderr)


def main():
    global LANG
    parser = argparse.ArgumentParser(description=f"VectorWallGen // STUDIO v{APP_VERSION}")
    parser.add_argument("--version", action="store_true", help="Print version and exit")
    parser.add_argument("--check", action="store_true", help="Check system dependencies and exit")
    parser.add_argument("--cli", action="store_true", help="Run interactive text-mode CLI")
    parser.add_argument("--auto-wallpaper", action="store_true", help="Generate and set wallpaper without GUI")
    parser.add_argument("--type", default="map", help="Engine (48 available)")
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
    parser.add_argument("--out", default=os.path.expanduser("~/.Pictures/Wallpapers"),
                        help="Output root directory")
    parser.add_argument("--gpx", default="", help="Optional .gpx track for map engine")
    parser.add_argument("--no-svg", action="store_true", help="Delete source SVG file")
    parser.add_argument("--no-html", action="store_true", help="Skip HTML generation")
    parser.add_argument("--lang", choices=LANG_CHOICES, default=None, help="UI / CLI language")
    args, _ = parser.parse_known_args()

    if args.version:
        print(f"VectorWallGen v{APP_VERSION}")
        return

    if args.check:
        print(run_environment_diagnostics())
        return

    if args.lang in LANG_CHOICES:
        LANG = args.lang

    if args.cli or args.auto_wallpaper or not HAS_TK:
        if not HAS_TK and not (args.cli or args.auto_wallpaper):
            print("[INFO] tkinter module missing - running in CLI mode.", file=sys.stderr)
        run_cli_mode(args)
    else:
        app = Studio2026GUI()
        app.mainloop()


if __name__ == "__main__":
    main()
