"""VectorWallGen Studio: a canvas-drawn, anti-aliased Tk interface (SOL light / LUNA dark).

Layout: an icon rail (pages, theme, language) | an inspector of rounded cards with a sticky
generate dock | a stage with the preview, floating glass toolbars, toasts and a filmstrip.
All motion goes through uikit's single animation clock and only moves existing canvas items.
"""

import colorsys
import json
import os
import queue
import random
import shutil
import subprocess
import tempfile
import threading
import time
from concurrent.futures import as_completed
from math import cos as math_cos, sin as math_sin
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, ttk

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageTk

from . import i18n
from . import theme as ui_theme
from .i18n import tr, loc, CONFIG_DIR, STATE_FILE
from .palettes import (build_unified_palettes, build_custom_palette, SMART_PAIRINGS, CURATED_PRESETS,
                       PALETTE_CATALOG)
from .catalog import ENGINES_CATALOG, series_prefix
from .composer import xml_text
from .raster import rasterize
from .render_worker import render_job, quick_job, get_pool, warm_up_pool, shutdown_pool
from .simdrive import SIM_DRIVE_DEFAULT, sim_mode_for
from .monitors import describe, detect_monitors, set_span_wallpaper, span_size
from .themepair import pair_for, apply_theme_pair as themepair_apply, stop_theme_pair as themepair_stop
from .livewall import (live_size, live_status, render_live_loop, render_timelapse, start_live_wallpaper,
                       stop_live_wallpaper)
from .system_io import (read_png_preset, write_png_preset, ensure_output_subdirs, resolve_output_suffix,
                        install_systemd_diurnal_timer, remove_systemd_diurnal_timer, is_systemd_timer_active, set_linux_wallpaper,
                        copy_png_to_clipboard)
from .uikit import (F, Button, Card, ChipGrid, Clock, ListView, Segmented, Slider, Toggle, Tooltip, animate,
                    circle, contrast_on, ease_in_out, ease_out_cubic, ease_out_quint, init_fonts, mix, ring_pil,
                    rrect, rrect_pil, text_w, with_alpha)

HAS_PIL = True
_LANCZOS = getattr(getattr(Image, "Resampling", Image), "LANCZOS", None)
_BILINEAR = getattr(getattr(Image, "Resampling", Image), "BILINEAR", None)

PAGES = ("studio", "now", "comp", "auto", "gallery")
PAGE_ICONS = {"studio": "◈", "now": "☁", "comp": "◐", "auto": "⟳", "gallery": "★"}
MOOD_LABELS = {"neutral": "mood_neutral", "golden": "mood_golden", "nocturne": "mood_nocturne", "aurora": "mood_aurora",
               "blueprint": "mood_blueprint", "cyber-bloom": "mood_cyber", "solar-flare": "mood_solar",
               "crt-amber": "mood_crt", "teal-orange": "mood_teal", "rose-dusk": "mood_rose", "deep-sea": "mood_sea",
               "ember": "mood_ember"}
CAT_COLORS = {"SCI": "sci", "ART": "art", "3D": "d3", "PRO": "pro"}
PREVIEW_RADIUS = 18
RAIL_W = 78
INSPECTOR_W = 432


def _rounded(pil, radius):
    """RGBA copy of pil with anti-aliased rounded corners."""
    w, h = pil.size
    ss = 3
    mask = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w * ss - 1, h * ss - 1), radius * ss, fill=255)
    mask = mask.resize((w, h), _LANCZOS)
    out = pil.convert("RGBA")
    out.putalpha(mask)
    return out


class Studio2026GUI(tk.Tk):
    def __init__(self):
        super().__init__(className="vectorwallgen")
        try:
            ico = os.path.expanduser("~/.local/share/vectorwallgen/icon.png")
            if os.path.exists(ico):
                self._app_icon_img = tk.PhotoImage(file=ico)
                self.iconphoto(True, self._app_icon_img)
        except Exception:
            pass
        self.ui_theme_name = ui_theme.DEFAULT_THEME
        st = self._read_state()
        if st.get("lang") in i18n.LANG_CHOICES:
            i18n.set_lang(st["lang"])
        if st.get("ui_theme") in ui_theme.THEMES:
            self.ui_theme_name = st["ui_theme"]
        init_fonts(self)
        self._apply_theme_tokens(self.ui_theme_name)

        self.title(tr("app_title"))
        scr_w, scr_h = self.winfo_screenwidth(), self.winfo_screenheight()
        win_w, win_h = min(1760, int(scr_w * 0.94)), min(1060, int(scr_h * 0.90))
        self.geometry(f"{win_w}x{win_h}+{max(0, (scr_w - win_w) // 2)}+{max(0, (scr_h - win_h) // 3)}")
        self.minsize(min(1180, win_w), min(720, win_h))

        # ---- session state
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
        self.is_busy = False
        self.render_counter = 0
        self.zoom_level = 1.0
        self.pan_x = self.pan_y = 0.0
        self._drag_start = None
        self._zoom_job = None
        self._search_job = None
        self.history_items = []
        self._ui_q = queue.Queue()
        self._tmpdir = tempfile.mkdtemp(prefix="vwg-session-")
        self._preview_pil = None
        self._prev_preview_pil = None
        self._shown_rgba = None            # rounded RGBA of what the preview shows (for fades)
        self._preview_photo = None
        self._busy = None                  # render-animation state
        self.variations = []
        self._var_rects = []
        self._toasts = []
        self._progress_val = 0.0
        self._progress_shown = 0.0
        self._log_lines = []
        self._log_open = False
        self._theme_busy = False

        # ---- Tk variables (survive rebuilds)
        self.width_var = tk.StringVar(value="5120")
        self.height_var = tk.StringVar(value="2880")
        self.seed_var = tk.StringVar(value=str(random.randint(100000, 999999)))
        self.out_var = tk.StringVar(value=os.path.expanduser("~/Pictures/Wallpapers"))
        self.split_var = tk.IntVar(value=1)
        self.sig_var = tk.StringVar(value="")
        self.live_audio_var = tk.BooleanVar(value=False)  # live wallpaper reacts to music
        self.scene_var = tk.BooleanVar(value=False)    # daily timer: scene follows time, season, weather
        self.weather_loc_var = tk.StringVar(value="")  # "lat, lon" for the weather (optional)
        self.sym_var = tk.StringVar(value="none")
        self.mood_var = tk.StringVar(value="neutral")
        self.stroke_scale_var = tk.DoubleVar(value=1.0)
        self.html_speed_var = tk.DoubleVar(value=1.0)
        self.export_html_var = tk.BooleanVar(value=True)
        self.solar_cycle_var = tk.BooleanVar(value=True)
        self.show_clock_var = tk.BooleanVar(value=True)
        self.neon_glow_var = tk.BooleanVar(value=False)
        self.film_grain_var = tk.BooleanVar(value=False)
        self.chromatic_var = tk.BooleanVar(value=False)
        self.scanlines_var = tk.BooleanVar(value=False)
        self.vignette_var = tk.BooleanVar(value=False)
        self.clean_no_hud_var = tk.BooleanVar(value=False)
        self.keep_svg_var = tk.BooleanVar(value=True)
        self.duotone_var = tk.BooleanVar(value=False)
        self.paper_var = tk.BooleanVar(value=False)
        self.sim_drive_var = tk.DoubleVar(value=SIM_DRIVE_DEFAULT)
        self.sim_look_var = tk.StringVar(value="auto")   # pattern / hybrid / simulation / auto
        self.res_var = tk.StringVar(value="")
        self.grade_vars = {k: tk.DoubleVar(value=0.0) for k in
                           ("exposure", "contrast", "saturation", "hue_shift", "temperature", "bloom")}
        self.cat_filter_var = tk.StringVar(value="ALL")
        self.search_var = tk.StringVar()
        self.lang_var = tk.StringVar(value=i18n.get_lang())
        self.zoom_var = tk.StringVar(value="1.0")
        self.search_var.trace_add("write", self._on_search_change)
        self.cat_filter_var.trace_add("write", self._on_search_change)
        for _gv in self.grade_vars.values():
            _gv.trace_add("write", self._on_grade_change)
        self.sim_drive_var.trace_add("write", lambda *_a: self._update_sim_hint())
        self.sim_look_var.trace_add("write", lambda *_a: self._update_sim_hint())
        self.width_var.trace_add("write", lambda *_a: self._update_summary())
        self.height_var.trace_add("write", lambda *_a: self._update_summary())
        self.seed_var.trace_add("write", lambda *_a: self._update_summary())

        self._monitors = []
        self.last_span = None
        self._shown_key = None             # recipe (minus look settings) of the picture on the stage
        self._quick = {"inflight": False, "pending": False, "token": 0, "files": []}
        self._look_job = None
        for _v in (self.sim_drive_var, self.sim_look_var, self.stroke_scale_var, self.sym_var, self.mood_var, self.neon_glow_var,
                   self.film_grain_var, self.clean_no_hud_var, self.chromatic_var, self.scanlines_var,
                   self.vignette_var, self.duotone_var, self.paper_var):
            _v.trace_add("write", self._on_look_change)

        self._load_state_values(st)
        self._undo, self._redo = [], []
        self._restoring = False
        for _v in [self.width_var, self.height_var, self.seed_var, self.split_var, self.sig_var, self.sym_var,
                   self.mood_var, self.stroke_scale_var, self.html_speed_var, self.sim_drive_var,
                   self.sim_look_var, self.neon_glow_var, self.film_grain_var, self.clean_no_hud_var, self.chromatic_var,
                   self.scanlines_var, self.vignette_var, self.duotone_var, self.paper_var,
                   *self.grade_vars.values()]:
            _v.trace_add("write", self._snapshot_soon)
        self._build()
        self._history_mark = json.dumps(self._preset_dict(), sort_keys=True)
        self._bind_shortcuts()
        self._bind_wheel()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(30, self._pump_ui_queue)
        self.after(400, warm_up_pool)
        # warm numpy (used by live grading) off the UI thread so the first slider drag is instant
        self.after(900, lambda: threading.Thread(target=lambda: self._grade_affine({}), daemon=True).start())

    # ================================================================== infrastructure
    def _post(self, fn, *args):
        self._ui_q.put((fn, args))

    def _pump_ui_queue(self):
        try:
            for _ in range(64):
                fn, args = self._ui_q.get_nowait()
                try:
                    fn(*args)
                except Exception as exc:
                    self._log(f"[UI] {type(exc).__name__}: {exc}")
        except queue.Empty:
            pass
        self.after(30, self._pump_ui_queue)

    def _on_close(self):
        try:
            self._save_app_state()
        except Exception:
            pass
        shutdown_pool()
        shutil.rmtree(self._tmpdir, ignore_errors=True)
        self.destroy()

    def _apply_theme_tokens(self, name):
        t = ui_theme.set_current(name)
        self.ui_theme_name = name if name in ui_theme.THEMES else ui_theme.DEFAULT_THEME
        self.t = t
        self.c_bg, self.c_panel, self.c_card = t["bg"], t["panel"], t["card"]
        self.c_fg, self.c_muted, self.c_faint = t["fg"], t["muted"], t["faint"]
        self.c_accent, self.c_border = t["accent"], t["border"]
        self.c_ok, self.c_sci, self.c_stage = t["ok"], t["sci"], t["stage"]
        self.configure(bg=t["bg"])

    def _bind_shortcuts(self):
        self.bind("<Control-g>", lambda _e: self._start_generation(draft_mode=False))
        self.bind("<Control-d>", lambda _e: self._start_generation(draft_mode=True))
        self.bind("<Control-r>", lambda _e: self._randomize_all())
        self.bind("<Control-s>", lambda _e: self._save_preset())
        self.bind("<Control-e>", lambda _e: self._start_generation(draft_mode=True, variations=True))
        self.bind("<Control-f>", lambda _e: self._focus_search())
        self.bind("<Control-l>", lambda _e: self._set_ui_theme("sol" if self.ui_theme_name == "luna" else "luna"))
        self.bind("<Escape>", lambda _e: self._exit_variations())
        self.bind("<Control-E>", lambda _e: self._start_generation(draft_mode=True, explore=True))
        self.bind("<Control-b>", lambda _e: self._star_current())
        self.bind("<Control-z>", lambda _e: self._undo_redo(False))
        self.bind("<Control-y>", lambda _e: self._undo_redo(True))
        self.bind("<Control-Shift-Z>", lambda _e: self._undo_redo(True))
        for i, p in enumerate(PAGES, 1):
            self.bind(f"<Alt-Key-{i}>", lambda _e, pg=p: self._switch_tab(pg))

    def _bind_wheel(self):
        def on_wheel(event):
            cv = getattr(self, "insp_canvas", None)
            if cv is None:
                return
            w = self.winfo_containing(event.x_root, event.y_root)
            while w is not None and w is not cv:
                w = getattr(w, "master", None)
            if w is cv:
                d = -1 if (event.num == 4 or getattr(event, "delta", 0) > 0) else 1
                self._smooth_scroll(d * 90)
        for ev in ("<Button-4>", "<Button-5>", "<MouseWheel>"):
            self.bind_all(ev, on_wheel, add="+")

    def _smooth_scroll(self, dy):
        cv = self.insp_canvas
        bbox = cv.bbox("all")
        if not bbox:
            return
        total = max(1, bbox[3])
        view_h = max(1, cv.winfo_height())
        if total <= view_h:
            return
        cur = cv.yview()[0] * total
        target = getattr(self, "_scroll_target", cur)
        if not Clock.get(self).running("insp-scroll"):
            target = cur
        target = max(0, min(total - view_h, target + dy))
        self._scroll_target = target

        def step(e):
            cv.yview_moveto((cur + (target - cur) * e) / total)
        animate(self, "insp-scroll", 260, step, ease=ease_out_cubic)

    # ================================================================== state
    def _read_state(self):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as fh:
                return json.load(fh)
        except Exception:
            return {}

    def _save_app_state(self):
        try:
            os.makedirs(CONFIG_DIR, exist_ok=True)
            state = {
                "lang": i18n.get_lang(), "engine": self.selected_engine, "palette": self.selected_palette,
                "favorites": sorted(self.favorites), "custom_colors": self.custom_colors,
                "width": self.width_var.get(), "height": self.height_var.get(), "split_cols": self.split_var.get(),
                "signature": self.sig_var.get(), "out_dir": self.out_var.get(),
                "stroke_scale": self.stroke_scale_var.get(), "html_speed": self.html_speed_var.get(),
                "symmetry": self.sym_var.get(), "mood": self.mood_var.get(),
                "export_html": self.export_html_var.get(), "solar_cycle": self.solar_cycle_var.get(),
                "show_clock": self.show_clock_var.get(), "neon_glow": self.neon_glow_var.get(),
                "film_grain": self.film_grain_var.get(), "chromatic": self.chromatic_var.get(),
                "scanlines": self.scanlines_var.get(), "vignette": self.vignette_var.get(),
                "clean_no_hud": self.clean_no_hud_var.get(), "keep_svg": self.keep_svg_var.get(),
                "duotone": self.duotone_var.get(), "paper": self.paper_var.get(),
                "grade": {k: round(v.get(), 3) for k, v in self.grade_vars.items()},
                "active_tab": self.active_tab, "ui_theme": self.ui_theme_name,
                "sim_drive": round(float(self.sim_drive_var.get()), 3),
                "sim_look": self.sim_look_var.get(),
                "scene": bool(self.scene_var.get()), "weather_loc": self.weather_loc_var.get(),
                "live_audio": bool(self.live_audio_var.get()),
            }
            with open(STATE_FILE, "w", encoding="utf-8") as fh:
                json.dump(state, fh, indent=2)
        except Exception:
            pass

    def _load_state_values(self, st):
        if not st:
            return
        try:
            if isinstance(st.get("favorites"), list):
                self.favorites = set(st["favorites"])
            self.custom_colors.update(st.get("custom_colors") or {})
            self.width_var.set(str(st.get("width", "5120")))
            self.height_var.set(str(st.get("height", "2880")))
            self.split_var.set(int(st.get("split_cols", 1)))
            self.sig_var.set(str(st.get("signature", "")))
            self.out_var.set(st.get("out_dir", self.out_var.get()))
            self.stroke_scale_var.set(float(st.get("stroke_scale", 1.0)))
            self.html_speed_var.set(float(st.get("html_speed", 1.0)))
            self.sym_var.set(st.get("symmetry", "none"))
            self.mood_var.set(st.get("mood", "neutral"))
            for name in ("export_html", "solar_cycle", "show_clock", "neon_glow", "film_grain", "chromatic",
                         "scanlines", "vignette", "clean_no_hud", "keep_svg", "duotone", "paper"):
                if name in st:
                    getattr(self, f"{name}_var").set(bool(st[name]))
            for k, v in (st.get("grade") or {}).items():
                if k in self.grade_vars:
                    self.grade_vars[k].set(float(v))
            self.sim_drive_var.set(float(st.get("sim_drive", SIM_DRIVE_DEFAULT)))
            if st.get("sim_look") in ("auto", "pattern", "hybrid", "simulation"):
                self.sim_look_var.set(st["sim_look"])
            self.scene_var.set(bool(st.get("scene", False)))
            self.live_audio_var.set(bool(st.get("live_audio", False)))
            self.weather_loc_var.set(str(st.get("weather_loc", "")))
            if st.get("active_tab") in PAGES:
                self.active_tab = st["active_tab"]
            if any(e[0] == st.get("engine") for e in ENGINES_CATALOG):
                self.selected_engine = st["engine"]
            if any(p[0] == st.get("palette") for p in PALETTE_CATALOG):
                self.selected_palette = st["palette"]
        except Exception:
            pass

    # ================================================================== theme & language
    def _set_ui_theme(self, name):
        if name == self.ui_theme_name or name not in ui_theme.THEMES or self._theme_busy:
            return
        if self.is_busy:
            self._toast(tr("toast_theme_busy"), "info")
            return
        self._transition_rebuild(lambda: self._apply_theme_tokens(name),
                                 lambda: self._toast(tr("toast_theme", name=ui_theme.CURRENT["name"]), "ok"))

    def _set_language(self, lang):
        if lang not in i18n.LANG_CHOICES or lang == i18n.get_lang() or self._theme_busy or self.is_busy:
            return
        self._transition_rebuild(lambda: (i18n.set_lang(lang), self.lang_var.set(lang),
                                          self.title(tr("app_title"))), None)

    def _transition_rebuild(self, change, after):
        """Fade the window out, rebuild every widget with the new tokens/strings, fade back in."""
        self._theme_busy = True
        self._save_app_state()
        try:
            self.attributes("-alpha", 1.0)
            alpha_ok = True
        except tk.TclError:
            alpha_ok = False

        def set_alpha(a):
            if alpha_ok:
                try:
                    self.attributes("-alpha", a)
                except tk.TclError:
                    pass

        def rebuild():
            change()
            self._build()
            self.update_idletasks()
            animate(self, "win-alpha", 240, lambda e: set_alpha(0.15 + 0.85 * e), done=finish)

        def finish():
            set_alpha(1.0)
            self._theme_busy = False
            self._save_app_state()
            if after:
                after()
        animate(self, "win-alpha", 160, lambda e: set_alpha(1.0 - 0.85 * e), ease=ease_in_out, done=rebuild)

    # ================================================================== build
    def _build(self):
        old = getattr(self, "shell", None)
        if old is not None:
            old.destroy()
        self._style_ttk()
        self.shell = tk.Frame(self, bg=self.c_bg)
        self.shell.pack(fill="both", expand=True)
        self._build_rail(self.shell)
        self._build_inspector(self.shell)
        self._build_stage(self.shell)
        self._switch_tab(self.active_tab, animate_=False)
        self._select_engine(self.selected_engine, animate_=False)
        self._select_palette(self.selected_palette, animate_=False)
        self._update_summary()
        for it in self.history_items[-14:]:
            self._draw_filmstrip()
        self.after(80, self._redraw_preview_canvas)
        self._refresh_actions()
        self._refresh_daemon_status()

    def _style_ttk(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

    # ------------------------------------------------------------------ rail
    def _build_rail(self, parent):
        t = self.t
        rail = tk.Canvas(parent, width=RAIL_W, bg=t["panel"], highlightthickness=0, bd=0)
        rail.pack(side="left", fill="y")
        self.rail = rail
        # brand mark
        logo = rrect(44, 44, 14, t["accent"], grad=(mix(t["accent"], "#FFFFFF", 0.18), mix(t["accent"], "#000000", 0.12)))
        self._rail_refs = [logo]
        rail.create_image(RAIL_W / 2, 38, image=logo)
        rail.create_text(RAIL_W / 2, 38, text="◈", fill=contrast_on(t["accent"]), font=F(18, "bold"))
        # page items
        self._nav_sel = rail.create_image(RAIL_W / 2, 0, anchor="center")
        self._nav_hover = rail.create_image(RAIL_W / 2, 0, anchor="center", state="hidden")
        self._nav_items = {}
        for i, page in enumerate(PAGES):
            y = 112 + i * 74
            icon = rail.create_text(RAIL_W / 2, y - 9, text=PAGE_ICONS[page], font=F(17), fill=t["muted"])
            lbl = rail.create_text(RAIL_W / 2, y + 17, text=tr(f"nav_{page}"), font=F(8, "bold"), fill=t["muted"])
            self._nav_items[page] = (y, icon, lbl)
        self._nav_y = None
        sel = rrect(60, 62, 16, t["card_active"])
        hov = rrect(60, 62, 16, t["card"])
        self._rail_refs += [sel, hov]
        rail.itemconfigure(self._nav_sel, image=sel)
        rail.itemconfigure(self._nav_hover, image=hov)
        rail.tag_lower(self._nav_hover)
        rail.tag_lower(self._nav_sel)

        def hit(y):
            for page, (py, _, _) in self._nav_items.items():
                if py - 32 <= y <= py + 32:
                    return page
            return None

        def motion(e):
            page = hit(e.y) if abs(e.x - RAIL_W / 2) < 32 else None
            if page and page != self.active_tab:
                rail.coords(self._nav_hover, RAIL_W / 2, self._nav_items[page][0] + 3)
                rail.itemconfigure(self._nav_hover, state="normal")
            else:
                rail.itemconfigure(self._nav_hover, state="hidden")
            on_btn = self._rail_button_at(e.x, e.y) is not None
            rail.configure(cursor="hand2" if page or on_btn else "")

        def click(e):
            page = hit(e.y) if abs(e.x - RAIL_W / 2) < 32 else None
            if page:
                self._switch_tab(page)
                return
            b = self._rail_button_at(e.x, e.y)
            if b == "theme":
                self._set_ui_theme("sol" if self.ui_theme_name == "luna" else "luna")
            elif b == "lang":
                langs = list(i18n.LANG_CHOICES)
                self._set_language(langs[(langs.index(i18n.get_lang()) + 1) % len(langs)])
        rail.bind("<Motion>", motion)
        rail.bind("<Leave>", lambda _e: rail.itemconfigure(self._nav_hover, state="hidden"))
        rail.bind("<ButtonRelease-1>", click)
        rail.bind("<Configure>", lambda _e: self._draw_rail_bottom())

    def _rail_button_at(self, x, y):
        h = self.rail.winfo_height()
        if abs(x - RAIL_W / 2) > 22:
            return None
        if h - 128 <= y <= h - 84:
            return "theme"
        if h - 72 <= y <= h - 28:
            return "lang"
        return None

    def _draw_rail_bottom(self):
        t = self.t
        rail = self.rail
        rail.delete("bottom")
        h = rail.winfo_height()
        btn = circle(44, t["card"], t["border"])
        self._rail_bottom_refs = [btn]
        is_sol = self.ui_theme_name == "sol"
        rail.create_image(RAIL_W / 2, h - 106, image=btn, tags="bottom")
        rail.create_text(RAIL_W / 2, h - 106, text="☾" if is_sol else "☀", font=F(16),
                         fill=t["set"] if is_sol else t["accent"], tags="bottom")
        rail.create_image(RAIL_W / 2, h - 50, image=btn, tags="bottom")
        rail.create_text(RAIL_W / 2, h - 50, text=i18n.get_lang().upper(), font=F(10, "bold"), fill=t["fg"],
                         tags="bottom")

    def _move_nav(self, page, animate_=True):
        if page not in self._nav_items:
            return
        t = self.t
        target = self._nav_items[page][0] + 3
        if self._nav_y is None or not animate_:
            for p, (_, icon, lbl) in self._nav_items.items():
                on = p == page
                self.rail.itemconfigure(icon, fill=t["accent"] if on else t["muted"])
                self.rail.itemconfigure(lbl, fill=t["fg"] if on else t["muted"])
            self._nav_y = target
            self.rail.coords(self._nav_sel, RAIL_W / 2, target)
            return
        start = self._nav_y
        # each item's colour follows the pill: it lights up as the pill arrives and dims as it leaves
        cols = {p: (self.rail.itemcget(icon, "fill"), self.rail.itemcget(lbl, "fill"))
                for p, (_, icon, lbl) in self._nav_items.items()}

        def step(e):
            self._nav_y = start + (target - start) * e
            self.rail.coords(self._nav_sel, RAIL_W / 2, self._nav_y)
            for p, (_, icon, lbl) in self._nav_items.items():
                on = p == page
                ci, cl = cols[p]
                try:
                    self.rail.itemconfigure(icon, fill=mix(ci, t["accent"] if on else t["muted"], e))
                    self.rail.itemconfigure(lbl, fill=mix(cl, t["fg"] if on else t["muted"], e))
                except (tk.TclError, ValueError):
                    pass
        animate(self, "nav", 420, step, ease=ease_out_quint)

    # ------------------------------------------------------------------ inspector
    def _build_inspector(self, parent):
        t = self.t
        insp = tk.Frame(parent, bg=t["panel"], width=INSPECTOR_W)
        insp.pack(side="left", fill="y")
        insp.pack_propagate(False)
        tk.Frame(parent, bg=t["border"], width=1).pack(side="left", fill="y")
        self.insp = insp

        head = tk.Frame(insp, bg=t["panel"], padx=24, pady=0)
        head.pack(fill="x", pady=(22, 10))
        self.page_title = tk.Label(head, text="", bg=t["panel"], fg=t["fg"], font=F(20, "bold", "display"),
                                   anchor="w")
        self.page_title.pack(fill="x")
        self.page_sub = tk.Label(head, text="", bg=t["panel"], fg=t["muted"], font=F(10), anchor="w")
        self.page_sub.pack(fill="x", pady=(2, 0))

        # sticky generate dock
        dock = tk.Frame(insp, bg=t["panel"], padx=20, pady=16)
        dock.pack(side="bottom", fill="x")
        tk.Frame(insp, bg=t["border"], height=1).pack(side="bottom", fill="x")
        row = tk.Frame(dock, bg=t["panel"])
        row.pack(fill="x", pady=(0, 10))
        for c in range(3):
            row.columnconfigure(c, weight=1, uniform="dock")
        self.btn_draft = Button(row, tr("gen_preview"), icon="▶", variant="tonal", height=38, flex=True,
                                command=lambda: self._start_generation(draft_mode=True), tip="Ctrl+D")
        self.btn_draft.grid(row=0, column=0, sticky="ew", padx=(0, 4))
        self.btn_variations = Button(row, tr("gen_vars"), variant="tonal", height=38, flex=True,
                                     command=lambda: self._start_generation(draft_mode=True, variations=True),
                                     tip=lambda: tr("tip_variations") + "  (Ctrl+E)")
        self.btn_variations.grid(row=0, column=1, sticky="ew", padx=4)
        self.btn_pack = Button(row, tr("gen_pack"), variant="tonal", height=38, flex=True,
                               command=lambda: self._start_generation(draft_mode=False, mobile_pack=True))
        self.btn_pack.grid(row=0, column=2, sticky="ew", padx=(4, 0))
        self.btn_render = Button(dock, tr("gen_final"), icon="✦", variant="primary", height=48, flex=True,
                                 font=F(12, "bold"), command=lambda: self._start_generation(draft_mode=False),
                                 tip="Ctrl+G")
        self.btn_render.pack(fill="x")

        # scrollable body
        body = tk.Frame(insp, bg=t["panel"])
        body.pack(fill="both", expand=True)
        self.insp_canvas = tk.Canvas(body, bg=t["panel"], highlightthickness=0, bd=0)
        self.insp_canvas.pack(fill="both", expand=True)
        self.insp_inner = tk.Frame(self.insp_canvas, bg=t["panel"])
        self.insp_window = self.insp_canvas.create_window((0, 0), window=self.insp_inner, anchor="nw")
        self.insp_inner.bind("<Configure>", lambda _e: self.insp_canvas.configure(
            scrollregion=(0, 0, self.insp_inner.winfo_width(), self.insp_inner.winfo_reqheight() + 8)))
        self.insp_canvas.bind("<Configure>", lambda e: self.insp_canvas.itemconfigure(self.insp_window, width=e.width))
        # veil used for the page-reveal transition
        self.veil = tk.Canvas(body, bg=t["panel"], highlightthickness=0, bd=0)

        self.pages = {p: tk.Frame(self.insp_inner, bg=t["panel"]) for p in PAGES}
        self._build_page_studio(self.pages["studio"])
        self._build_page_now(self.pages["now"])
        self._build_page_comp(self.pages["comp"])
        self._build_page_auto(self.pages["auto"])
        self._build_page_gallery(self.pages["gallery"])

    def _card(self, parent, title_key, hint=None, pady=(0, 14)):
        t = self.t
        card = Card(parent, radius=16, padx=18, pady=16, bg=t["card"])
        card.pack(fill="x", padx=20, pady=pady)
        head = tk.Frame(card, bg=t["card"])
        head.pack(fill="x", pady=(0, 10))
        tk.Label(head, text=tr(title_key), bg=t["card"], fg=t["fg"], font=F(11, "bold"), anchor="w").pack(side="left")
        if hint:
            tk.Label(head, text=hint, bg=t["card"], fg=t["faint"], font=F(8, "bold", "mono")).pack(side="right")
        return card

    def _label(self, parent, text, muted=False, size=9, bold=False, **kw):
        t = self.t
        return tk.Label(parent, text=text, bg=parent.cget("bg"), fg=t["muted"] if muted else t["fg"],
                        font=F(size, "bold" if bold else "normal"), anchor="w", **kw)

    def _entry(self, parent, var, width=8, mono=True, justify="left", ph=None):
        t = self.t
        wrap = tk.Frame(parent, bg=t["track"], highlightthickness=1, highlightbackground=t["border"],
                        highlightcolor=t["accent"])
        ent = tk.Entry(wrap, textvariable=var, width=width, bg=t["track"], fg=t["fg"], insertbackground=t["accent"],
                       relief="flat", bd=0, highlightthickness=0, font=F(10, "normal", "mono" if mono else "ui"),
                       justify=justify,
                       selectbackground=t["accent"], selectforeground=contrast_on(t["accent"]))
        ent.pack(fill="x", padx=10, pady=7)
        ent.bind("<FocusIn>", lambda _e: wrap.configure(highlightbackground=t["accent"]), add="+")
        ent.bind("<FocusOut>", lambda _e: wrap.configure(highlightbackground=t["border"]), add="+")
        if ph:
            lbl = tk.Label(wrap, text=ph, bg=t["track"], fg=t["faint"], font=F(10), cursor="xterm")

            def upd(*_a):
                try:
                    if var.get() or self.focus_get() is ent:
                        lbl.place_forget()
                    else:
                        lbl.place(x=11, rely=0.5, anchor="w")
                except (tk.TclError, KeyError):
                    pass
            lbl.bind("<Button-1>", lambda _e: ent.focus_set())
            ent.bind("<FocusIn>", upd, add="+")
            ent.bind("<FocusOut>", upd, add="+")
            self.after(30, upd)
        wrap.entry = ent
        return wrap

    # ---- page: studio
    def _build_page_studio(self, page):
        t = self.t
        card = self._card(page, "card_engine", hint=f"{len(ENGINES_CATALOG)}")
        self.search_box = self._entry(card, self.search_var, mono=False, ph="⌕  " + tr("search_ph2"))
        self.search_box.pack(fill="x", pady=(0, 10))
        self.search_entry = self.search_box.entry
        cats = [("ALL", tr("cat_all2")), ("FAV", "★"), ("SCI", "SCI"), ("ART", "ART"), ("3D ", "3D"),
                ("PRO", "PRO")]
        Segmented(card, cats, self.cat_filter_var, height=32,
                  equal=False, width=INSPECTOR_W - 76).pack(fill="x", pady=(0, 10))
        self.eng_list = ListView(card, height=292, width=INSPECTOR_W - 76, on_select=self._select_engine,
                                 on_star=self._toggle_favorite,
                                 on_double=lambda _k: self._start_generation(draft_mode=True))
        self.eng_list.configure(bg=t["card"])
        self.eng_list.pack(fill="x")
        self.eng_detail = tk.Label(card, text="", bg=t["card"], fg=t["muted"], font=F(9), anchor="w",
                                   justify="left", wraplength=INSPECTOR_W - 80)
        self.eng_detail.pack(fill="x", pady=(10, 0))
        gpx = tk.Frame(card, bg=t["card"])
        self.gpx_row = gpx      # only shown for the map engine, the one that can draw a track
        self.gpx_lbl = self._label(gpx, self._gpx_text(), muted=True, size=9)
        self.gpx_lbl.pack(side="left", fill="x", expand=True)
        self.gpx_clear_btn = Button(gpx, "✕", variant="outline", height=28, font=F(9), command=self._clear_gpx,
                                    tip=lambda: tr("tip_gpx_clear"))
        Button(gpx, tr("gpx_btn2"), variant="outline", height=28, font=F(9),
               command=self._browse_gpx).pack(side="right")
        self._refresh_engine_list()
        self._sync_gpx_row()

        card = self._card(page, "card_palette", hint=f"{len(PALETTE_CATALOG)}")
        self.pal_list = ListView(card, height=244, width=INSPECTOR_W - 76, on_select=self._select_palette)
        self.pal_list.configure(bg=t["card"])
        self.pal_list.pack(fill="x")
        self._fill_palette_list()

        card = self._card(page, "card_custom")
        sw = tk.Frame(card, bg=t["card"])
        sw.pack(fill="x")
        self.custom_btns = {}
        for c, (k, lbl_key) in enumerate((("bg", "lbl_bg"), ("accent", "lbl_accent"),
                                           ("secondary", "lbl_secondary"), ("ink", "lbl_ink"))):
            sw.columnconfigure(c, weight=1, uniform="sw")
            col = self.custom_colors[k]
            b = Button(sw, tr(lbl_key), variant="primary", accent=col, height=40, flex=True, radius=12, font=F(9, "bold"),
                       command=lambda kk=k: self._pick_custom_color(kk), tip=col)
            b.grid(row=0, column=c, sticky="ew", padx=3)
            self.custom_btns[k] = b
        row = tk.Frame(card, bg=t["card"])
        row.pack(fill="x", pady=(12, 0))
        Button(row, tr("btn_harmony"), icon="✧", variant="outline", height=32, font=F(9),
               command=self._randomize_custom_harmony).pack(side="left")
        Button(row, tr("btn_from_photo"), icon="▣", variant="outline", height=32, font=F(9),
               command=self._palette_from_photo).pack(side="left", padx=(8, 0))

    # ---- page: this moment (scene from the time, the season and the weather)
    def _build_page_now(self, page):
        from .skyview import SkyView
        t = self.t
        self._moment = None
        self._moment_at = 0.0
        card = self._card(page, "card_now")
        self.sky = SkyView(card, width=INSPECTOR_W - 76, height=172, bg=t["card"])
        self.sky.pack(fill="x")
        self.now_head = tk.Label(card, text=tr("now_looking"), bg=t["card"], fg=t["fg"], font=F(15, "bold"),
                                 anchor="w")
        self.now_head.pack(fill="x", pady=(14, 2))
        self.now_sub = tk.Label(card, text="", bg=t["card"], fg=t["muted"], font=F(9), anchor="w", justify="left",
                                wraplength=INSPECTOR_W - 80)
        self.now_sub.pack(fill="x")
        chips = tk.Frame(card, bg=t["card"])
        chips.pack(fill="x", pady=(12, 0))
        self.now_chips = []
        for _i in range(3):
            lb = tk.Label(chips, text="", bg=t["track"], fg=t["fg"], font=F(9, "bold", "mono"), padx=10, pady=5)
            lb.pack(side="left", padx=(0, 6))
            self.now_chips.append(lb)
        row = tk.Frame(card, bg=t["card"])
        row.pack(fill="x", pady=(14, 0))
        Button(row, tr("btn_paint_now"), icon="✦", variant="primary", height=38,
               command=self._paint_moment).pack(side="left", padx=(0, 8))
        Button(row, tr("btn_now_refresh"), icon="⟳", variant="outline", height=38,
               command=lambda: self._refresh_moment(force=True)).pack(side="left")

        card = self._card(page, "card_now_place")
        tk.Label(card, text=tr("scene_loc"), bg=t["card"], fg=t["muted"], font=F(9), anchor="w", justify="left",
                 wraplength=INSPECTOR_W - 80).pack(fill="x", pady=(0, 8))
        loc_row = tk.Frame(card, bg=t["card"])
        loc_row.pack(fill="x")
        self._entry(loc_row, self.weather_loc_var, mono=True, ph="52.23, 21.01").pack(side="left", fill="x",
                                                                                     expand=True)
        Button(loc_row, tr("btn_now_check"), variant="tonal", height=34,
               command=lambda: self._refresh_moment(force=True)).pack(side="left", padx=(8, 0))
        self.now_weather_lbl = tk.Label(card, text="", bg=t["card"], fg=t["muted"], font=F(8, "bold", "mono"),
                                        anchor="w", justify="left", wraplength=INSPECTOR_W - 80)
        self.now_weather_lbl.pack(fill="x", pady=(10, 0))

        card = self._card(page, "card_now_daily")
        tk.Label(card, text=tr("now_daily_desc"), bg=t["card"], fg=t["muted"], font=F(9), anchor="w",
                 justify="left", wraplength=INSPECTOR_W - 80).pack(fill="x", pady=(0, 10))
        Toggle(card, tr("tg_scene"), self.scene_var).pack(anchor="w", pady=(0, 10))
        Button(card, tr("btn_now_daily"), icon="⟳", variant="tonal", height=34,
               command=self._enable_moment_daily).pack(anchor="w")

    def _refresh_moment(self, force=False):
        """Pick the scene for right now (weather in a background thread, if a location is set)."""
        if not force and self._moment is not None and time.time() - self._moment_at < 600:
            return
        self._moment_at = time.time()
        self.now_head.configure(text=tr("now_looking"))
        text = self.weather_loc_var.get()
        engines = {e[0] for e in ENGINES_CATALOG}

        def work():
            from .scenes import fetch_weather, parse_location, pick_scene
            loc_ = parse_location(text)
            weather = fetch_weather(loc_) if loc_ else None
            try:
                scene = pick_scene(weather=weather, location=loc_, available=engines)
            except Exception as exc:
                self._post(self._log, f"[WARN] scene: {exc}")
                return
            self._post(self._show_moment, scene, weather, loc_, bool(text.strip()))
        threading.Thread(target=work, daemon=True).start()

    def _show_moment(self, scene, weather, loc_, wanted_weather):
        self._moment = scene
        hour = scene.get("hour", 12.0)
        part = ("now_night" if scene.get("night") else "now_morning" if hour < 11 else
                "now_afternoon" if hour < 17 else "now_evening")
        head_txt = tr("now_k_" + scene["kind"])
        if scene["kind"] != "night":
            head_txt += f" · {tr(part)}"
        self.now_head.configure(text=head_txt)
        self.now_sub.configure(text=tr("now_pick", engine=scene["engine"], palette=scene["palette"]))
        mood = tr(MOOD_LABELS.get(scene["mood"], "mood_neutral"))
        for lb, txt in zip(self.now_chips, (scene["engine"], scene["palette"], mood)):
            lb.configure(text=txt)
        if weather:
            self.now_weather_lbl.configure(text=tr("now_weather", temp=f"{weather['temp']:.0f}",
                                                   wind=f"{weather['wind']:.0f}", cloud=f"{weather['cloud']:.0f}"),
                                           fg=self.t["ok"])
        elif wanted_weather and not loc_:
            self.now_weather_lbl.configure(text=tr("now_bad_loc"), fg=self.t["err"])
        elif wanted_weather:
            self.now_weather_lbl.configure(text=tr("now_offline"), fg=self.t["muted"])
        else:
            self.now_weather_lbl.configure(text=tr("now_no_loc"), fg=self.t["muted"])
        self.sky.set_scene(scene)
        # the headline slides in
        head = self.now_head
        def step(e):
            try:
                head.configure(fg=mix(self.t["card"], self.t["fg"], e))
                head.pack_configure(padx=(int(14 * (1 - e)), 0))
            except tk.TclError:
                pass
        animate(self, "now-head", 520, step, ease=ease_out_quint)

    def _paint_moment(self):
        if self.is_busy:
            self._toast(tr("toast_theme_busy"), "info")
            return
        scene = self._moment
        if scene is None:
            from .scenes import pick_scene
            scene = pick_scene(available={e[0] for e in ENGINES_CATALOG})
            self._show_moment(scene, None, None, False)
        self.seed_var.set(str(random.randint(100000, 999999)))
        self.mood_var.set(scene["mood"])
        self._select_engine(scene["engine"])
        self._select_palette(scene["palette"])
        self._log(f"[SCENE] {scene['kind']}: {scene['engine']} · {scene['palette']} · {scene['mood']}"
                  f"  ({scene.get('reason', '')})")
        self._toast(tr("toast_now", what=tr("now_k_" + scene["kind"])), "ok")
        self._start_generation(draft_mode=True)

    def _enable_moment_daily(self):
        self.scene_var.set(True)
        self._enable_systemd_daemon()
        if is_systemd_timer_active():
            self._toast(tr("toast_now_daily"), "ok", ms=3200)
        else:
            self._toast(tr("toast_err"), "err")

    # ---- page: gallery (favourites)
    def _build_page_gallery(self, page):
        t = self.t
        self.gallery_card = self._card(page, "card_gallery")
        tk.Label(self.gallery_card, text=tr("gallery_desc"), bg=t["card"], fg=t["muted"], font=F(9), anchor="w",
                 justify="left", wraplength=INSPECTOR_W - 80).pack(fill="x", pady=(0, 10))
        self.gallery_grid = tk.Frame(self.gallery_card, bg=t["card"])
        self.gallery_grid.pack(fill="x")
        self._gallery_refs = []
        self._fill_gallery()

    def _fill_gallery(self):
        from . import gallery
        grid = getattr(self, "gallery_grid", None)
        if grid is None:
            return
        t = self.t
        for w in grid.winfo_children():
            w.destroy()
        self._gallery_refs = []
        items = gallery.entries()
        if not items:
            tk.Label(grid, text=tr("gallery_empty"), bg=t["card"], fg=t["faint"], font=F(9), anchor="w",
                     justify="left", wraplength=INSPECTOR_W - 80).pack(fill="x", pady=8)
            return
        tile_w = (INSPECTOR_W - 76 - 12) // 2
        for c in range(2):
            grid.columnconfigure(c, weight=1, uniform="gal")
        for i, e in enumerate(items):
            cell = tk.Frame(grid, bg=t["card"])
            cell.grid(row=i // 2, column=i % 2, sticky="nsew", padx=3, pady=4)
            img = None
            if e.get("thumb"):
                try:
                    th = Image.open(e["thumb"]).convert("RGB")
                    th.thumbnail((tile_w, tile_w), _LANCZOS)
                    img = ImageTk.PhotoImage(_rounded(th, 10))
                except Exception:
                    img = None
            pic = tk.Label(cell, image=img, bg=t["card"], cursor="hand2", bd=0) if img else \
                tk.Label(cell, text="?", bg=t["track"], fg=t["faint"], height=4, cursor="hand2")
            if img:
                self._gallery_refs.append(img)
            pic.pack(fill="x")
            r = e.get("recipe", {})
            row = tk.Frame(cell, bg=t["card"])
            row.pack(fill="x", pady=(3, 0))
            tk.Label(row, text=f"{str(r.get('engine', '?')).upper()} · #{r.get('seed', '?')}", bg=t["card"],
                     fg=t["fg"], font=F(8, "bold", "mono"), anchor="w").pack(side="left")
            x = tk.Label(row, text="✕", bg=t["card"], fg=t["faint"], font=F(9, "bold"), cursor="hand2")
            x.pack(side="right")
            x.bind("<Button-1>", lambda _e, fid=e["id"]: self._unstar(fid))
            tk.Label(cell, text=f"{r.get('palette', '?')} · {e.get('added', '')}", bg=t["card"], fg=t["muted"],
                     font=F(8), anchor="w").pack(fill="x")
            pic.bind("<Button-1>", lambda _e, ent=e: self._open_favourite(ent))
            Tooltip(pic, lambda r=r: f"{r.get('engine')} · {r.get('palette')} · {r.get('mood', 'neutral')} · "
                                     f"{r.get('width')}×{r.get('height')}")

    def _star_current(self):
        from . import gallery
        img = self._shown_rgba if self._shown_rgba is not None else self._preview_pil
        if img is None or self.variations:
            return
        recipe = self._preset_dict()
        if gallery.contains(recipe):
            self._toast(tr("toast_starred_already"), "info", ms=1600)
            return
        try:
            gallery.add(recipe, self._preview_pil if self._preview_pil is not None else img)
        except Exception as exc:
            self._toast(f"{type(exc).__name__}: {exc}", "err", ms=3200)
            return
        self._fill_gallery()
        self._toast(tr("toast_starred"), "ok", ms=1600)

    def _unstar(self, fid):
        from . import gallery
        gallery.remove(fid)
        self._fill_gallery()

    def _open_favourite(self, e):
        self._exit_variations(redraw=False)
        self._apply_preset_dict(e.get("recipe", {}))
        if e.get("preview") and os.path.exists(e["preview"]):
            self._load_preview_async(e["preview"])
        else:
            self._start_generation(True)

    # ---- page: compose
    def _build_page_comp(self, page):
        t = self.t
        card = self._card(page, "card_canvas")
        row = tk.Frame(card, bg=t["card"])
        row.pack(fill="x")
        self._label(row, tr("lbl_size"), muted=True).grid(row=0, column=0, sticky="w")
        self._label(row, tr("lbl_seed"), muted=True).grid(row=0, column=3, sticky="w", padx=(14, 0))
        self._entry(row, self.width_var, width=6, justify="center").grid(row=1, column=0, sticky="ew", pady=(4, 0))
        self._label(row, "×", muted=True, size=11).grid(row=1, column=1, padx=6, pady=(4, 0))
        self._entry(row, self.height_var, width=6, justify="center").grid(row=1, column=2, sticky="ew", pady=(4, 0))
        self._entry(row, self.seed_var, width=8, justify="center").grid(row=1, column=3, sticky="ew", padx=(14, 6),
                                                                         pady=(4, 0))
        Button(row, "", icon="⚄", variant="tonal", height=36, width=40, font=F(15),
               command=self._randomize_seed, tip=tr("act_shuffle")).grid(row=1, column=4, pady=(4, 0))
        res = [("1920x1080", "FHD"), ("2560x1440", "2K"), ("3840x2160", "4K"), ("5120x2880", "5K"),
               ("5120x2160", "21:9"), ("1440x3200", tr("res_mobile"))]
        ChipGrid(card, res, self.res_var, cols=6, chip_h=30, gap=5, width=INSPECTOR_W - 76,
                 command=self._apply_res).pack(fill="x", pady=(12, 10))
        mon = tk.Frame(card, bg=t["card"])
        mon.pack(fill="x")
        self._label(mon, tr("lbl_monitors"), muted=True).pack(side="left")
        Segmented(mon, [(1, "1×"), (2, "2×"), (3, "3×"), (0, tr("mon_auto"))], self.split_var, height=30, width=210,
                  command=lambda: self._apply_monitor_span(self.split_var.get())).pack(side="right")

        card = self._card(page, "card_sim")
        Segmented(card, [("auto", tr("look_auto")), ("pattern", tr("look_pattern")),
                         ("hybrid", tr("look_hybrid")), ("simulation", tr("look_sim"))],
                  self.sim_look_var, height=32, width=INSPECTOR_W - 76).pack(fill="x", pady=(0, 12))
        row = tk.Frame(card, bg=t["card"])
        row.pack(fill="x")
        self.sim_val_lbl = tk.Label(row, text="", bg=t["card"], fg=t["d3"], font=F(10, "bold", "mono"), width=5,
                                    anchor="e")
        self.sim_val_lbl.pack(side="right")
        Slider(row, self.sim_drive_var, 0.0, 1.5, step=0.05, accent=t["d3"], width=300,
               reset=SIM_DRIVE_DEFAULT).pack(side="left", fill="x", expand=True)
        self.sim_hint_lbl = tk.Label(card, text="", bg=t["card"], fg=t["muted"], font=F(9), anchor="w",
                                     justify="left", wraplength=INSPECTOR_W - 80)
        self.sim_hint_lbl.pack(fill="x", pady=(8, 0))
        self._update_sim_hint()
        row = tk.Frame(card, bg=t["card"])
        row.pack(fill="x", pady=(10, 0))
        Button(row, tr("btn_timelapse"), icon="⏵", variant="tonal", height=32, font=F(9),
               command=lambda: self._render_timelapse("mp4"), tip=lambda: tr("tip_timelapse")).pack(side="left",
                                                                                                   padx=(0, 8))
        Button(row, "GIF", variant="outline", height=32, font=F(9),
               command=lambda: self._render_timelapse("gif"), tip=lambda: tr("tip_timelapse")).pack(side="left")
        tg = Toggle(card, tr("tg_live_audio"), self.live_audio_var)
        tg.pack(anchor="w", pady=(10, 0))
        Tooltip(tg, lambda: tr("tip_live_audio"))

        card = self._card(page, "card_sym")
        syms = [("none", "sym_none"), ("mirror-x", "sym_mx"), ("mirror-y", "sym_my"), ("quad", "sym_quad"),
                ("kaleido-6", "sym_rosette"), ("kaleido-8", "sym_octa"), ("kaleido-12", "sym_k12"),
                ("spiral-4", "sym_spiral"), ("radial-echo", "sym_echo"), ("tile-2x2", "sym_tile")]
        ChipGrid(card, [(v, tr(k)) for v, k in syms], self.sym_var, cols=3, width=INSPECTOR_W - 76).pack(fill="x")

        card = self._card(page, "card_mood")
        moods = [("neutral", "mood_neutral"), ("golden", "mood_golden"), ("nocturne", "mood_nocturne"),
                 ("aurora", "mood_aurora"), ("blueprint", "mood_blueprint"), ("cyber-bloom", "mood_cyber"),
                 ("solar-flare", "mood_solar"), ("crt-amber", "mood_crt"), ("teal-orange", "mood_teal"),
                 ("rose-dusk", "mood_rose"), ("deep-sea", "mood_sea"), ("ember", "mood_ember")]
        ChipGrid(card, [(v, tr(k)) for v, k in moods], self.mood_var, cols=3, accent=t["sci"],
                 width=INSPECTOR_W - 76).pack(fill="x")

        card = self._card(page, "card_grade")
        self.grade_val_lbls = {}
        for g_key, lbl_key, lo, hi, step, fmt in (
                ("exposure", "grade_exposure", -1.0, 1.0, 0.05, "{:+.2f}"),
                ("contrast", "grade_contrast", -0.6, 0.8, 0.05, "{:+.2f}"),
                ("saturation", "grade_saturation", -1.0, 1.0, 0.05, "{:+.2f}"),
                ("hue_shift", "grade_hue", -180.0, 180.0, 5.0, "{:+.0f}°"),
                ("temperature", "grade_temp", -1.0, 1.0, 0.05, "{:+.2f}"),
                ("bloom", "grade_bloom", 0.0, 1.5, 0.05, "{:.2f}")):
            self._slider_row(card, tr(lbl_key), self.grade_vars[g_key], lo, hi, step, fmt, reset=0.0)
        tg = tk.Frame(card, bg=t["card"])
        tg.pack(fill="x", pady=(8, 0))
        Toggle(tg, tr("tg_duotone"), self.duotone_var).pack(anchor="w")
        Toggle(tg, tr("tg_paper"), self.paper_var).pack(anchor="w")
        Button(card, tr("btn_grade_reset").replace("↺ ", ""), icon="↺", variant="outline", height=30,
               font=F(9), command=self._reset_grade).pack(anchor="w", pady=(10, 0))

        card = self._card(page, "card_fx")
        self._slider_row(card, tr("lbl_stroke"), self.stroke_scale_var, 0.4, 2.5, 0.1, "{:.1f}×", reset=1.0)
        self._slider_row(card, tr("lbl_speed"), self.html_speed_var, 0.2, 3.0, 0.1, "{:.1f}×", reset=1.0,
                         accent=t["sci"])
        for var, key in ((self.export_html_var, "tg_html"), (self.solar_cycle_var, "tg_solar"),
                         (self.show_clock_var, "tg_clock"), (self.neon_glow_var, "tg_glow"),
                         (self.film_grain_var, "tg_grain"), (self.chromatic_var, "opt_chromatic"),
                         (self.scanlines_var, "opt_scanlines"), (self.vignette_var, "opt_vignette"),
                         (self.clean_no_hud_var, "tg_clean"), (self.keep_svg_var, "tg_svg")):
            Toggle(card, tr(key), var).pack(anchor="w")
        self._label(card, tr("lbl_signature"), muted=True).pack(fill="x", pady=(10, 4))
        self._entry(card, self.sig_var, mono=False).pack(fill="x")

    def _slider_row(self, parent, label, var, lo, hi, step, fmt, reset=None, accent=None):
        t = self.t
        row = tk.Frame(parent, bg=t["card"])
        row.pack(fill="x", pady=1)
        tk.Label(row, text=label, bg=t["card"], fg=t["fg"], font=F(9), width=15, anchor="w").pack(side="left")
        val = tk.Label(row, text="", bg=t["card"], fg=accent or t["accent"], font=F(9, "bold", "mono"), width=7,
                       anchor="e")
        val.pack(side="right")

        def upd(*_a):
            try:
                val.configure(text=fmt.format(float(var.get())))
            except (tk.TclError, ValueError):
                pass
        Slider(row, var, lo, hi, step=step, accent=accent, width=170, reset=reset,
               command=lambda _v: upd()).pack(side="left", fill="x", expand=True, padx=(4, 4))
        tr_id = var.trace_add("write", upd)
        row.bind("<Destroy>", lambda _e: self._safe_untrace(var, tr_id), add="+")
        upd()

    @staticmethod
    def _safe_untrace(var, tr_id):
        try:
            var.trace_remove("write", tr_id)
        except Exception:
            pass

    # ---- page: automate
    def _build_page_auto(self, page):
        t = self.t
        card = self._card(page, "card_presets", hint=str(len(CURATED_PRESETS)))
        self.preset_list = ListView(card, height=330, width=INSPECTOR_W - 76,
                                    on_select=lambda k: self._apply_curated_preset(CURATED_PRESETS[int(k)]))
        self.preset_list.configure(bg=t["card"])
        self.preset_list.pack(fill="x")
        rows = []
        for i, (title, eng, pal, *_r) in enumerate(CURATED_PRESETS):
            p = self.all_themes.get(pal)
            rows.append({"key": str(i), "title": title, "sub": f"{eng} · {pal}",
                         "swatch": [p["bg_edge"], p["bg_center"], p["secondary"], p["accent"]] if p else None})
        self.preset_list.set_rows(rows)

        card = self._card(page, "card_file")
        row = tk.Frame(card, bg=t["card"])
        row.pack(fill="x")
        Button(row, tr("btn_load2"), icon="⭳", variant="tonal", height=34, command=self._load_preset,
               tip=lambda: tr("tip_load_png")).pack(side="left", padx=(0, 8))
        Button(row, tr("btn_save2"), icon="⭱", variant="tonal", height=34, command=self._save_preset,
               tip="Ctrl+S").pack(side="left")

        card = self._card(page, "card_daemon")
        tk.Label(card, text=tr("daemon_desc"), bg=t["card"], fg=t["muted"], font=F(9), anchor="w", justify="left",
                 wraplength=INSPECTOR_W - 80).pack(fill="x")
        self.daemon_status_lbl = tk.Label(card, text="", bg=t["card"], fg=t["muted"], font=F(9, "bold", "mono"),
                                          anchor="w")
        self.daemon_status_lbl.pack(fill="x", pady=(8, 8))
        Toggle(card, tr("tg_scene"), self.scene_var).pack(anchor="w")
        tk.Label(card, text=tr("scene_loc"), bg=t["card"], fg=t["muted"], font=F(9), anchor="w", justify="left",
                 wraplength=INSPECTOR_W - 80).pack(fill="x", pady=(6, 4))
        self._entry(card, self.weather_loc_var, mono=True).pack(fill="x", pady=(0, 10))
        row = tk.Frame(card, bg=t["card"])
        row.pack(fill="x")
        Button(row, tr("btn_on"), variant="primary", accent=t["ok"], height=34,
               command=self._enable_systemd_daemon).pack(side="left", padx=(0, 8))
        Button(row, tr("btn_off"), variant="outline", height=34, command=self._disable_systemd_daemon).pack(side="left")

        card = self._card(page, "card_pair")
        tk.Label(card, text=tr("pair_desc"), bg=t["card"], fg=t["muted"], font=F(9), anchor="w", justify="left",
                 wraplength=INSPECTOR_W - 80).pack(fill="x")
        self.pair_status_lbl = tk.Label(card, text="", bg=t["card"], fg=t["muted"], font=F(9, "bold", "mono"),
                                        anchor="w")
        self.pair_status_lbl.pack(fill="x", pady=(8, 8))
        row = tk.Frame(card, bg=t["card"])
        row.pack(fill="x")
        Button(row, tr("btn_pair"), icon="◐", variant="primary", height=34,
               command=self._render_theme_pair).pack(side="left", padx=(0, 8))
        Button(row, tr("btn_off"), variant="outline", height=34, command=self._stop_theme_pair).pack(side="left")
        self._refresh_pair_status()

        card = self._card(page, "card_folder")
        self._entry(card, self.out_var, mono=False).pack(fill="x")
        row = tk.Frame(card, bg=t["card"])
        row.pack(fill="x", pady=(10, 0))
        Button(row, tr("btn_browse"), variant="tonal", height=32, command=self._browse_dir).pack(side="left",
                                                                                                padx=(0, 8))
        Button(row, tr("btn_open_folder"), icon="↗", variant="outline", height=32,
               command=self._open_output_dir).pack(side="left")

    # ------------------------------------------------------------------ stage
    def _build_stage(self, parent):
        t = self.t
        stage = tk.Frame(parent, bg=t["bg"])
        stage.pack(side="left", fill="both", expand=True, padx=26, pady=(20, 14))

        head = tk.Frame(stage, bg=t["bg"])
        head.pack(fill="x", pady=(0, 14))
        left = tk.Frame(head, bg=t["bg"])
        left.pack(side="left", fill="x", expand=True)
        self.stage_title = tk.Label(left, text="", bg=t["bg"], fg=t["fg"], font=F(20, "bold", "display"), anchor="w")
        self.stage_title.pack(fill="x")
        self.stage_meta = tk.Label(left, text="", bg=t["bg"], fg=t["muted"], font=F(9, "normal", "mono"), anchor="w")
        self.stage_meta.pack(fill="x", pady=(3, 0))
        right = tk.Frame(head, bg=t["bg"])
        right.pack(side="right")
        self.status_cv = tk.Canvas(right, width=150, height=34, bg=t["bg"], highlightthickness=0)
        self.status_cv.pack(side="left", padx=(0, 10))
        Button(right, tr("act_pair"), icon="✧", variant="tonal", height=34,
               command=self._smart_pair_current_engine, tip=lambda: tr("tip_smart_pair")).pack(side="left", padx=4)
        Button(right, tr("act_shuffle"), icon="⚄", variant="tonal", height=34, command=self._randomize_all,
               tip="Ctrl+R").pack(side="left", padx=(4, 0))
        self._status_text = tr("status_ready2")
        self._status_color = t["muted"]
        self._draw_status()

        # bottom: filmstrip + log line
        bottom = tk.Frame(stage, bg=t["bg"])
        bottom.pack(side="bottom", fill="x", pady=(12, 0))
        self.film = tk.Canvas(bottom, height=86, bg=t["bg"], highlightthickness=0)
        self.film.pack(fill="x")
        self.film.bind("<Configure>", lambda _e: self._draw_filmstrip())
        self.film.bind("<Motion>", self._film_motion)
        self.film.bind("<Leave>", lambda _e: self._film_hover(None))
        self.film.bind("<ButtonRelease-1>", self._film_click)
        self._film_hover_i = None
        logrow = tk.Frame(bottom, bg=t["bg"])
        logrow.pack(fill="x", pady=(8, 0))
        self.log_line = tk.Label(logrow, text="", bg=t["bg"], fg=t["faint"], font=F(8, "normal", "mono"), anchor="w")
        self.log_line.pack(side="left", fill="x", expand=True)
        self.btn_log = Button(logrow, tr("log_toggle"), variant="ghost", height=24, font=F(8, "bold"),
                              command=self._toggle_log)
        self.btn_log.pack(side="right")
        self.log_card = Card(bottom, radius=12, padx=12, pady=8, bg=t["panel"])
        self.log_box = tk.Text(self.log_card, height=6, bg=t["panel"], fg=t["muted"], font=F(8, "normal", "mono"),
                               relief="flat", bd=0, highlightthickness=0, wrap="word")
        self.log_box.pack(fill="both", expand=True)
        self.log_box.insert("end", "\n".join(self._log_lines[-200:]))
        self.log_box.configure(state="disabled")
        if self._log_lines:
            self.log_line.configure(text=self._log_lines[-1])
        if self._log_open:
            self.log_card.pack(fill="x", pady=(8, 0))

        # preview
        self.preview_canvas = tk.Canvas(stage, bg=t["bg"], highlightthickness=0, cursor="fleur")
        self.preview_canvas.pack(fill="both", expand=True)
        cv = self.preview_canvas
        cv.bind("<Configure>", lambda _e: self._on_preview_resize())
        for ev in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            cv.bind(ev, self._on_preview_zoom)
        cv.bind("<ButtonPress-1>", self._on_pan_start)
        cv.bind("<B1-Motion>", self._on_pan_move)
        cv.bind("<ButtonRelease-1>", self._on_pan_end)
        cv.bind("<Motion>", self._on_preview_motion)
        cv.bind("<Leave>", lambda _e: self._tb_hover(None))
        self._tb_hover_key = None

    # ================================================================== status, log, toasts
    def _draw_status(self):
        cv = getattr(self, "status_cv", None)
        if cv is None:
            return
        t = self.t
        cv.delete("all")
        txt = self._status_text
        w = int(44 + text_w(cv, txt, F(9, "bold")))
        cv.configure(width=w + 4)
        pill = rrect(w, 30, 15, t["card"])
        self._status_ref = pill
        cv.create_image(2, 2, image=pill, anchor="nw")
        self._status_dot = cv.create_oval(14, 13, 22, 21, fill=self._status_color, outline="")
        cv.create_text(30, 17, text=txt, anchor="w", fill=t["fg"], font=F(9, "bold"))

    def _set_status(self, text, color):
        self._status_text, self._status_color = text, color
        self._draw_status()

    def _log(self, msg):
        for line in str(msg).splitlines() or [""]:
            self._log_lines.append(line)
        self._log_lines = self._log_lines[-400:]
        try:
            self.log_box.configure(state="normal")
            self.log_box.insert("end", ("\n" if self.log_box.index("end-1c") != "1.0" else "") + str(msg))
            self.log_box.see("end")
            self.log_box.configure(state="disabled")
            self.log_line.configure(text=self._log_lines[-1][:160])
        except (tk.TclError, AttributeError):
            pass

    def _toggle_log(self):
        self._log_open = not self._log_open
        if self._log_open:
            self.log_card.pack(fill="x", pady=(8, 0))
        else:
            self.log_card.pack_forget()

    def _toast(self, text, kind="info", ms=2400):
        """Glass toast that rises from the bottom of the preview and slides away."""
        cv = getattr(self, "preview_canvas", None)
        if cv is None:
            return
        t = self.t
        col = {"info": t["accent"], "ok": t["ok"], "err": t["err"]}.get(kind, t["accent"])
        tag = f"toast{time.perf_counter_ns()}"
        w = int(56 + text_w(cv, text, F(10, "bold")))
        h = 40
        glass = rrect(w, h, 20, with_alpha(t["panel"], 0.94), with_alpha(t["border"], 0.9), 1.0, shadow=10,
                      shadow_alpha=0.35)
        dot = circle(10, col)
        entry = {"tag": tag, "refs": (glass, dot), "h": h}
        cw, ch = cv.winfo_width(), cv.winfo_height()
        pad = int(10 * 2.2)
        cv.create_image(cw / 2 - w / 2 - pad, ch, image=glass, anchor="nw", tags=(tag, "toast"))
        cv.create_image(cw / 2 - w / 2 + 20, ch + h / 2 + pad, image=dot, tags=(tag, "toast"))
        cv.create_text(cw / 2 - w / 2 + 34, ch + h / 2 + pad, text=text, anchor="w", fill=t["fg"],
                       font=F(10, "bold"), tags=(tag, "toast"))
        self._toasts.append(entry)
        self._layout_toasts(new=entry)
        self.after(ms, lambda: self._dismiss_toast(entry))

    def _layout_toasts(self, new=None):
        cv = self.preview_canvas
        ch = cv.winfo_height()
        for i, entry in enumerate(reversed(self._toasts)):
            target = ch - 132 - i * (entry["h"] + 10) - 22
            bbox = cv.bbox(entry["tag"])
            if not bbox:
                continue
            start = bbox[1]
            tag = entry["tag"]
            moved = {"y": start}

            def step(e, tag=tag, s=start, tgt=target, moved=moved):
                y = s + (tgt - s) * e
                cv.move(tag, 0, y - moved["y"])
                moved["y"] = y
            animate(self, ("toast", tag), 420 if entry is new else 260, step, ease=ease_out_quint)

    def _dismiss_toast(self, entry):
        if entry not in self._toasts:
            return
        cv = getattr(self, "preview_canvas", None)
        tag = entry["tag"]
        if cv is None or not cv.winfo_exists():
            self._toasts.remove(entry)
            return
        moved = {"x": 0.0}

        def step(e):
            x = 60 * e
            cv.move(tag, x - moved["x"], 0)
            moved["x"] = x

        def done():
            cv.delete(tag)
            if entry in self._toasts:
                self._toasts.remove(entry)
            self._layout_toasts()
        # slide sideways while the next toasts settle
        animate(self, ("toastout", tag), 180, step, ease=ease_in_out, done=done)

    # ================================================================== pages
    def _switch_tab(self, page, animate_=True):
        if page not in PAGES:
            return
        prev = self.active_tab
        self.active_tab = page
        self._move_nav(page, animate_)
        self.page_title.configure(text=tr(f"page_{page}_t"))
        self.page_sub.configure(text=tr(f"page_{page}_s"))
        for p, frame in self.pages.items():
            if p == page:
                frame.pack(fill="x")
            else:
                frame.pack_forget()
        self.insp_canvas.yview_moveto(0.0)
        Clock.get(self).cancel("insp-scroll")
        if page == "now" and hasattr(self, "sky"):
            self._refresh_moment()
        if animate_ and prev != page:
            self._reveal_page()
            self._cascade_cards(self.pages[page], down=PAGES.index(page) > PAGES.index(prev))

    def _cascade_cards(self, frame, down=True):
        """Cards settle into place one after another, like a deck being laid out."""
        cards = [c for c in frame.winfo_children() if isinstance(c, Card)][:6]
        gap = 22 if down else -10
        for i, card in enumerate(cards):
            try:
                base = card.pack_info().get("pady", (0, 14))
            except tk.TclError:
                continue
            parts = [int(float(v)) for v in (str(base).replace("(", " ").replace(")", " ").replace(",", " ").split())]
            if not parts:
                continue
            top, bottom = parts[0], parts[-1]
            delay = i * 0.11

            def step(e, card=card, top=top, bottom=bottom, delay=delay):
                k = max(0.0, min(1.0, (e - delay) / (1.0 - delay))) if delay < 1 else 1.0
                k = 1 - (1 - k) ** 4
                try:
                    card.pack_configure(pady=(max(0, int(round(top + gap * (1 - k)))) if gap > 0 else top,
                                              bottom + (int(round(-gap * (1 - k))) if gap < 0 else 0)))
                except tk.TclError:
                    pass
            animate(self, ("cascade", i), 620, step, ease=lambda x: x)

    def _reveal_page(self):
        """Soft top-down reveal: a panel-coloured veil with a feathered edge glides away.
        Only one widget moves, so the transition stays smooth however busy the page is."""
        body = self.insp_canvas.master
        veil = self.veil
        h = max(200, body.winfo_height())
        w = max(200, body.winfo_width())
        t = self.t
        feather = 90
        try:
            grad = Image.new("RGBA", (1, feather))
            r, g, b = (int(t["panel"][i:i + 2], 16) for i in (1, 3, 5))
            for y in range(feather):
                grad.putpixel((0, y), (r, g, b, int(255 * (y / feather) ** 1.4)))
            edge = ImageTk.PhotoImage(grad.resize((w, feather)))
        except Exception:
            edge = None
        veil.delete("all")
        veil.configure(width=w, height=h + feather)
        if edge is not None:
            veil.create_image(0, 0, image=edge, anchor="nw")
            veil._edge = edge
        veil.create_rectangle(0, feather, w, h + feather * 2, fill=t["panel"], outline="")
        veil.place(x=0, y=-feather, width=w, height=h + feather)
        tk.Misc.lift(veil)

        def step(e):
            veil.place_configure(y=-feather + (h + feather) * e)

        animate(self, "veil", 380, step, ease=ease_out_cubic, done=veil.place_forget)

    def _focus_search(self):
        if self.active_tab != "studio":
            self._switch_tab("studio")
        self.search_entry.focus_set()
        self.search_entry.select_range(0, "end")

    # ================================================================== engines & palettes
    def _gpx_text(self):
        return tr("gpx_loaded", name=os.path.basename(self.gpx_file_path)) if self.gpx_file_path else tr("gpx_none2")

    def _engine_rows(self):
        t = self.t
        cat_filter = self.cat_filter_var.get().strip()
        query = self.search_var.get().strip().lower()
        rows = []
        for key, cat, title_field, desc_field in ENGINES_CATALOG:
            cat = cat.strip()
            title, desc = loc(title_field), loc(desc_field)
            if cat_filter == "FAV" and key not in self.favorites:
                continue
            if cat_filter not in ("ALL", "FAV") and cat != cat_filter:
                continue
            if query and query not in key.lower() and query not in title.lower() and query not in desc.lower():
                continue
            rows.append({"key": key, "title": title, "sub": key, "badge": cat,
                         "badge_color": t[CAT_COLORS.get(cat, "muted")], "star": key in self.favorites})
        return rows

    def _refresh_engine_list(self):
        self._search_job = None
        lst = getattr(self, "eng_list", None)
        if lst is not None:
            lst.set_rows(self._engine_rows(), self.selected_engine)

    def _on_search_change(self, *_):
        if self._search_job is not None:
            try:
                self.after_cancel(self._search_job)
            except Exception:
                pass
        self._search_job = self.after(90, self._refresh_engine_list)

    def _toggle_favorite(self, key):
        self.favorites.symmetric_difference_update({key})
        self._save_app_state()
        lst = self.eng_list
        rows = self._engine_rows()
        scroll = lst._scroll
        lst._rows = rows
        lst._scroll = lst._target_scroll = min(scroll, lst._max_scroll())
        lst.render()

    def _select_engine(self, key, animate_=True):
        if key != self.selected_engine:
            self._snapshot_soon()
        self.selected_engine = key
        for k, cat, title_field, desc_field in ENGINES_CATALOG:
            if k == key:
                self._engine_title = loc(title_field)
                if getattr(self, "eng_detail", None) is not None:
                    self.eng_detail.configure(text=loc(desc_field))
                break
        lst = getattr(self, "eng_list", None)
        if lst is not None:
            if lst._index_of(key) is None:
                self.cat_filter_var.set("ALL")
                self.search_var.set("")
                self._refresh_engine_list()
            else:
                lst.select(key, animate_sel=animate_)
        self._update_summary()
        self._update_sim_hint()
        self._sync_gpx_row()

    def _sync_gpx_row(self):
        """Show the GPX controls only while the map engine is selected (no other engine reads a track)."""
        row = getattr(self, "gpx_row", None)
        if row is None:
            return
        try:
            if self.selected_engine == "map":
                if not row.winfo_manager():
                    row.pack(fill="x", pady=(10, 0))
            elif row.winfo_manager():
                row.pack_forget()
        except tk.TclError:
            pass

    def _fill_palette_list(self):
        rows = []
        for key, cat, title_field, desc_field in PALETTE_CATALOG:
            p = self.all_themes.get(key)
            if p:
                sw = [p["bg_edge"], p["bg_center"], p["secondary"], p["accent"], p["text"]]
            elif key == "custom":
                sw = [self.custom_colors[k] for k in ("bg", "secondary", "accent", "ink")]
            else:
                sw = None
            rows.append({"key": key, "title": loc(title_field), "sub": loc(desc_field)[:58],
                         "swatch": sw, "badge": None if sw else "SET",
                         "badge_color": self.t["set"]})
        self.pal_list.set_rows(rows, self.selected_palette)

    def _select_palette(self, key, animate_=True):
        if key != self.selected_palette:
            self._snapshot_soon()
        self.selected_palette = key
        lst = getattr(self, "pal_list", None)
        if lst is not None:
            lst.select(key, animate_sel=animate_)
        self._update_summary()
        self._refresh_pair_status()

    def _update_summary(self):
        if not hasattr(self, "stage_title"):
            return
        try:
            w, h = self.width_var.get(), self.height_var.get()
        except tk.TclError:
            w, h = "?", "?"
        self.res_var.set(f"{w}x{h}")
        self.zoom_var.set(str(float(round(self.zoom_level, 2))))
        title = getattr(self, "_engine_title", self.selected_engine)
        self.stage_title.configure(text=title)
        sp = self.split_var.get()
        meta = [self.selected_engine.upper(), self.selected_palette.upper(), f"{w}×{h}" +
                (f" ({sp}×)" if sp > 1 else (f" ({tr('mon_auto')})" if sp == 0 else "")), f"#{self.seed_var.get()}"]
        if self.zoom_level != 1.0:
            meta.append(f"{int(self.zoom_level * 100)}%")
        self.stage_meta.configure(text="   ·   ".join(meta))

    def _update_sim_hint(self):
        lbl = getattr(self, "sim_hint_lbl", None)
        if lbl is None:
            return
        try:
            mode, _gain = sim_mode_for(self.selected_engine)
            v = float(self.sim_drive_var.get())
            self.sim_val_lbl.configure(text=f"{v:.2f}")
            if mode is None:
                lbl.configure(text=tr("sim_native", engine=self.selected_engine.upper()))
            else:
                from .simdrive import drive_style
                style = drive_style(mode, self.sim_look_var.get())
                lbl.configure(text=tr("sim_mode_" + mode, engine=self.selected_engine.upper())
                              + ("" if v > 0 else "  " + tr("sim_off")) + "\n"
                              + tr("look_hint_" + (style or "pattern")))
        except tk.TclError:
            pass

    # ================================================================== small actions
    def _apply_res(self):
        w, h = self.res_var.get().split("x")
        self.width_var.set(w)
        self.height_var.set(h)

    def _apply_monitor_span(self, cols):
        if cols == 0:
            self._detect_monitor_layout()
            return
        try:
            h = max(360, int(self.height_var.get()))
        except ValueError:
            h = 1440
        self.width_var.set(str(int(round(h * 16 / 9)) * cols))

    def _detect_monitor_layout(self, quiet=False):
        """Detect the real monitor layout and size the canvas to one continuous span across it."""
        mons = detect_monitors()
        if not mons:
            self._monitors = []
            if not quiet:
                self._toast(tr("toast_mon_none"), "err")
                self.split_var.set(1)
            return False
        self._monitors = mons
        w, h, _scale = span_size(mons)
        self.width_var.set(str(w))
        self.height_var.set(str(h))
        self._log(f"[SPAN] {describe(mons)} -> {w}x{h}")
        if not quiet:
            self._toast(tr("toast_mon", n=len(mons), w=w, h=h), "ok")
        return True

    def _reset_grade(self):
        for var in self.grade_vars.values():
            var.set(0.0)
        self.duotone_var.set(False)
        self.paper_var.set(False)

    def _collect_fx(self):
        fx = {
            "film_grain": self.film_grain_var.get(), "neon_glow": self.neon_glow_var.get(),
            "clean_no_hud": self.clean_no_hud_var.get(), "stroke_scale": self.stroke_scale_var.get(),
            "symmetry": self.sym_var.get(), "mood": self.mood_var.get(),
            "chromatic": self.chromatic_var.get(), "scanlines": self.scanlines_var.get(),
            "vignette": self.vignette_var.get(), "duotone": self.duotone_var.get(), "paper": self.paper_var.get(),
        }
        fx.update({k: float(v.get()) for k, v in self.grade_vars.items()})
        fx["sim_drive"] = float(self.sim_drive_var.get())
        fx["sim_look"] = self.sim_look_var.get()
        return fx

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
        lbl = getattr(self, "daemon_status_lbl", None)
        if lbl is None:
            return
        active = is_systemd_timer_active()
        lbl.configure(text=("●  " if active else "○  ") + (tr("daemon_active") if active
                                                                      else tr("daemon_inactive")),
                      fg=self.c_ok if active else self.c_muted)

    def _enable_systemd_daemon(self):
        try:
            install_systemd_diurnal_timer(self.selected_engine, int(self.width_var.get()), int(self.height_var.get()),
                                          os.path.expanduser(self.out_var.get()), symmetry=self.sym_var.get(),
                                          mood=self.mood_var.get(), scene=bool(self.scene_var.get()),
                                          weather=self.weather_loc_var.get())
            self._log(tr("daemon_on_log"))
        except Exception as exc:
            self._log(tr("daemon_err_log", exc=exc))
        self._refresh_daemon_status()

    def _disable_systemd_daemon(self):
        try:
            remove_systemd_diurnal_timer()
            self._log(tr("daemon_off_log"))
        except Exception as exc:
            self._log(tr("daemon_err_log", exc=exc))
        self._refresh_daemon_status()

    def _browse_gpx(self):
        chosen = filedialog.askopenfilename(title=tr("dlg_gpx"), filetypes=[(tr("dlg_gpx_filter"), "*.gpx"),
                                                                            (tr("dlg_all_files"), "*.*")])
        if chosen:
            self.gpx_file_path = chosen
            self.gpx_lbl.configure(text=self._gpx_text(), fg=self.c_ok)
            self.gpx_clear_btn.pack(side="right", padx=(6, 0))
            self._select_engine("map")

    def _clear_gpx(self):
        """Forget the loaded track: the map engine goes back to its own terrain."""
        self.gpx_file_path = ""
        self.gpx_lbl.configure(text=self._gpx_text(), fg=self.c_muted)
        self.gpx_clear_btn.pack_forget()
        self._toast(tr("toast_gpx_cleared"), "info")

    def _preset_dict(self):
        return {
            "app": "vectorwallgen", "version": 1,
            "lang": i18n.get_lang(), "engine": self.selected_engine, "palette": self.selected_palette,
            "custom_colors": dict(self.custom_colors), "width": self.width_var.get(), "height": self.height_var.get(),
            "split_cols": self.split_var.get(), "signature": self.sig_var.get(), "seed": self.seed_var.get(),
            "symmetry": self.sym_var.get(), "mood": self.mood_var.get(),
            "stroke_scale": round(float(self.stroke_scale_var.get()), 3),
            "html_speed": round(float(self.html_speed_var.get()), 3),
            "neon_glow": self.neon_glow_var.get(), "film_grain": self.film_grain_var.get(),
            "clean_no_hud": self.clean_no_hud_var.get(), "chromatic": self.chromatic_var.get(),
            "scanlines": self.scanlines_var.get(), "vignette": self.vignette_var.get(),
            "duotone": self.duotone_var.get(), "paper": self.paper_var.get(),
            "grade": {k: round(v.get(), 3) for k, v in self.grade_vars.items()},
            "sim_drive": round(float(self.sim_drive_var.get()), 3),
            "sim_look": self.sim_look_var.get(),
        }

    def _apply_preset_dict(self, data):
        self._restoring = True
        try:
            if "custom_colors" in data:
                self.custom_colors.update(data["custom_colors"])
                self._paint_swatches()
            self.width_var.set(str(data.get("width", "5120")))
            self.height_var.set(str(data.get("height", "2880")))
            self.split_var.set(int(data.get("split_cols", 1)))
            self.sig_var.set(str(data.get("signature", "")))
            self.seed_var.set(str(data.get("seed", "123456")))
            self.sym_var.set(data.get("symmetry", "none"))
            self.mood_var.set(data.get("mood", "neutral"))
            self.stroke_scale_var.set(float(data.get("stroke_scale", 1.0)))
            self.html_speed_var.set(float(data.get("html_speed", 1.0)))
            self.sim_drive_var.set(float(data.get("sim_drive", SIM_DRIVE_DEFAULT)))
            self.sim_look_var.set(data.get("sim_look", "auto") if data.get("sim_look") in
                                  ("auto", "pattern", "hybrid", "simulation") else "auto")
            for name in ("neon_glow", "film_grain", "clean_no_hud", "chromatic", "scanlines", "vignette",
                         "duotone", "paper"):
                getattr(self, f"{name}_var").set(bool(data.get(name, False)))
            for k, var in self.grade_vars.items():
                var.set(float((data.get("grade") or {}).get(k, 0.0)))
            self._select_engine(data.get("engine", "map"))
            self._select_palette(data.get("palette", "sol"))
        finally:
            self._restoring = False
        self._history_mark = json.dumps(self._preset_dict(), sort_keys=True)

    def _save_preset(self):
        data = self._preset_dict()
        path = filedialog.asksaveasfilename(title=tr("dlg_save_preset"), defaultextension=".json",
                                            filetypes=[(tr("dlg_preset_filter"), "*.json")],
                                            initialfile=f"preset-{self.selected_engine}-{self.seed_var.get()}.json")
        if path:
            try:
                with open(path, "w", encoding="utf-8") as fh:
                    json.dump(data, fh, indent=2)
                self._log(tr("preset_saved_log", path=path))
                self._toast(tr("toast_preset"), "ok")
            except OSError as exc:
                messagebox.showerror(tr("err_preset_title"), tr("err_preset_msg", exc=exc))

    def _load_preset(self):
        path = filedialog.askopenfilename(title=tr("dlg_load_preset"),
                                          filetypes=[(tr("dlg_preset_png_filter"), "*.json *.png"),
                                                     (tr("dlg_preset_filter"), "*.json"), ("PNG", "*.png")])
        if path:
            self._load_preset_path(path)

    def _load_preset_path(self, path):
        try:
            if path.lower().endswith(".png"):
                data = read_png_preset(path)
                if data is None:
                    self._toast(tr("toast_no_recipe"), "err", ms=3200)
                    return
            else:
                with open(path, "r", encoding="utf-8") as fh:
                    data = json.load(fh)
            self._push_undo()
            self._apply_preset_dict(data)
            self._log(tr("preset_loaded_log", name=os.path.basename(path)))
            self._start_generation(draft_mode=True)
        except Exception as exc:
            messagebox.showerror(tr("err_preset_title"), tr("err_preset_msg", exc=exc))

    # ---- undo / redo of settings (debounced snapshots of the whole recipe)
    def _snapshot_soon(self, *_a):
        if getattr(self, "_restoring", False):
            return
        job = getattr(self, "_snap_job", None)
        if job is not None:
            try:
                self.after_cancel(job)
            except Exception:
                pass
        self._snap_job = self.after(450, self._snapshot)

    def _snapshot(self):
        self._snap_job = None
        try:
            cur = json.dumps(self._preset_dict(), sort_keys=True)
        except (tk.TclError, ValueError):
            return
        prev = getattr(self, "_history_mark", None)
        if prev is None:
            self._history_mark = cur
            return
        if cur != prev:
            self._undo.append(prev)
            self._undo = self._undo[-80:]
            self._redo = []
            self._history_mark = cur

    def _push_undo(self):
        self._snapshot()
        mark = getattr(self, "_history_mark", None)
        if mark and (not self._undo or self._undo[-1] != mark):
            self._undo.append(mark)
            self._redo = []

    def _undo_redo(self, redo=False):
        w = self.focus_get()
        if isinstance(w, tk.Entry):
            return
        self._snapshot()
        src, dst = (self._redo, self._undo) if redo else (self._undo, self._redo)
        if not src:
            self._toast(tr("toast_nothing_redo" if redo else "toast_nothing_undo"), "info", ms=1400)
            return
        dst.append(self._history_mark)
        state = src.pop()
        self._apply_preset_dict(json.loads(state))
        self._toast(tr("toast_redo" if redo else "toast_undo"), "info", ms=1200)

    def _paint_swatches(self):
        for k, b in getattr(self, "custom_btns", {}).items():
            b.set_variant("primary", accent=self.custom_colors[k])
        if getattr(self, "pal_list", None) is not None:
            self._fill_palette_list()

    def _pick_custom_color(self, key):
        chosen = colorchooser.askcolor(color=self.custom_colors[key], title=key.upper())
        if chosen and chosen[1]:
            self.custom_colors[key] = chosen[1].upper()
            self._paint_swatches()
            self._select_palette("custom")

    def _palette_from_photo(self, path=None):
        from .photopalette import IMAGE_TYPES, colors_from_image
        if path is None:
            path = filedialog.askopenfilename(
                title=tr("dlg_photo"),
                filetypes=[(tr("dlg_photo_filter"), " ".join("*" + e for e in IMAGE_TYPES)),
                           (tr("dlg_all_files"), "*.*")])
        if not path:
            return
        try:
            cols = colors_from_image(path)
        except Exception as exc:
            self._toast(tr("toast_photo_failed", err=f"{type(exc).__name__}: {exc}"), "err", ms=3200)
            return
        self.custom_colors.update(cols)
        self._paint_swatches()
        self._select_palette("custom")
        self._toast(tr("toast_photo_palette", name=os.path.basename(path)), "ok", ms=2000)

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

        def hx(a, b_, c):
            return f"#{int(a * 255):02X}{int(b_ * 255):02X}{int(c * 255):02X}"
        self.custom_colors.update({"bg": hx(r, g, b), "accent": hx(ra, ga, ba), "secondary": hx(rs, gs, bs),
                                   "ink": hx(ri, gi, bi)})
        self._paint_swatches()
        self._select_palette("custom")

    def _randomize_seed(self):
        self.seed_var.set(str(random.randint(100000, 999999)))

    def _smart_pair_current_engine(self):
        choices = SMART_PAIRINGS.get(self.selected_engine)
        if not choices:
            pal = random.choice([p[0] for p in PALETTE_CATALOG if p[1] not in ("SET", "USR")])
        else:
            pal = random.choice([p for p in choices if p != self.selected_palette] or list(choices))
        seed = random.randint(100000, 999999)
        self.seed_var.set(str(seed))
        self._select_palette(pal)
        self._log(tr("pair_applied_log", engine=self.selected_engine.upper(), palette=pal.upper(), seed=seed))
        self._start_generation(draft_mode=True)

    def _randomize_all(self):
        eng = random.choice(ENGINES_CATALOG)[0]
        pal = random.choice([p[0] for p in PALETTE_CATALOG if p[1] not in ("SET", "USR")])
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
        if target and os.path.exists(target) and shutil.which("xdg-open"):
            subprocess.Popen(["xdg-open", target])

    def _open_last_html(self):
        if self.last_html_path and os.path.exists(self.last_html_path) and shutil.which("xdg-open"):
            subprocess.Popen(["xdg-open", self.last_html_path])

    def _copy_png_clipboard(self):
        if not self.last_final_png or not os.path.exists(self.last_final_png):
            return
        try:
            copy_png_to_clipboard(self.last_final_png)
            self._log(tr("clip_copied_log"))
            self._toast(tr("toast_copied"), "ok")
        except Exception as exc:
            self._log(tr("clip_err_log", exc=exc))

    def _set_desktop_wallpaper(self):
        if not self.last_final_png or not os.path.exists(self.last_final_png):
            return
        try:
            themepair_stop()
            if self._live_playing:
                stop_live_wallpaper()
                self._live_state = False
            span = getattr(self, "last_span", None)
            if span and span[0] == self.last_final_png:
                how = set_span_wallpaper(span[0], span[1])
                self._log(f"[DESK] span: {how}")
            else:
                set_linux_wallpaper(self.last_final_png)
            self._log(tr("log_set_wall", path=self.last_final_png))
            self._toast(tr("toast_wall"), "ok")
        except Exception as exc:
            self._log(tr("log_set_wall_err", exc=exc))

    # ================================================================== light / dark pair
    def _pair_keys(self):
        pal = None
        if self.selected_palette == "custom":
            pal = next(iter(self._selected_palettes().values()))
        key = self.selected_palette if self.selected_palette in self.all_themes or pal else "sol"
        light, dark = pair_for(key, self.all_themes, pal)
        return light, dark

    def _refresh_pair_status(self):
        lbl = getattr(self, "pair_status_lbl", None)
        if lbl is None or not lbl.winfo_exists():
            return
        light, dark = self._pair_keys()
        lbl.configure(text=f"☀ {light.upper()}   ☾ {dark.upper()}")

    def _stop_theme_pair(self):
        themepair_stop()
        self._toast(tr("toast_pair_off"), "info")

    def _render_theme_pair(self):
        """Render the current recipe with a light and a dark palette and hand both to the desktop."""
        if self.is_busy:
            return
        try:
            width, height, seed = int(self.width_var.get()), int(self.height_var.get()), int(self.seed_var.get())
            if width <= 0 or height <= 0 or seed <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(tr("err_bad_dims_title"), tr("err_bad_dims_msg"))
            return
        self._save_app_state()
        self._exit_variations(redraw=False)
        light, dark = self._pair_keys()
        custom = next(iter(self._selected_palettes().values())) if self.selected_palette == "custom" else None
        dirs = ensure_output_subdirs(os.path.expanduser(self.out_var.get().strip()))
        mode_type = self.selected_engine
        prefix = f"{series_prefix(mode_type)}-{mode_type}"
        signature = self.sig_var.get().strip()
        fx = self._collect_fx()
        recipe = self._preset_dict()
        jobs = []
        for tag, key in (("light", light), ("dark", dark)):
            pal = dict(custom if (custom is not None and key == "custom") else self.all_themes[key])
            if signature:
                pal["label"] = f"{xml_text(signature)} // {pal['name']}"
            base = f"{prefix}-{key}-{seed}-{tag}"
            jobs.append({"mode_type": mode_type, "gpx": self.gpx_file_path, "seed": seed, "width": width,
                         "height": height, "palette": pal, "fx": fx, "lang": i18n.get_lang(),
                         "svg_path": os.path.join(dirs["svg"], f"{base}.svg"),
                         "png_path": os.path.join(dirs["png"], f"{base}.png"),
                         "html_path": os.path.join(dirs["html"], f"{base}.html"), "export_html": False,
                         "html": {}, "draft": False, "keep_svg": self.keep_svg_var.get(), "split_cols": 1,
                         "tag": tag, "name": key})
        self.is_busy = True
        self._busy_t0 = time.perf_counter()
        for b in (self.btn_draft, self.btn_pack, self.btn_render, self.btn_variations):
            b.set_state("disabled")
        self._set_status(tr("status_rendering2"), self.t["accent"])
        self._progress_val = 0.0
        self._start_busy_overlay()
        self._log(f"[PAIR] {mode_type.upper()}  ☀ {light.upper()}  ☾ {dark.upper()}")

        def work():
            results = {}
            try:
                pool = get_pool()
                futs = {pool.submit(render_job, j): j for j in jobs}
                for n, fut in enumerate(as_completed(futs), 1):
                    try:
                        r = fut.result()
                    except Exception:
                        shutdown_pool()
                        r = render_job(futs[fut])
                    results[r["tag"]] = r
                    for line in r["logs"]:
                        self._post(self._log, line)
                    self._post(self._set_progress, n / len(jobs))
            except Exception as exc:
                self._post(self._log, f"[ERR] {type(exc).__name__}: {exc}")
            how = None
            ok = all(results.get(t, {}).get("png") for t in ("light", "dark"))
            if ok:
                for tag, key in (("light", light), ("dark", dark)):
                    try:
                        write_png_preset(results[tag]["png"], dict(recipe, palette=key))
                    except Exception:
                        pass
                try:
                    how = themepair_apply(results["light"]["png"], results["dark"]["png"])
                except Exception as exc:
                    self._post(self._log, f"[WARN] pair: {exc}")
            self._post(self._on_pair_done, results, how, {k: float(fx.get(k, 0.0)) for k in self._GRADE_KEYS})
        threading.Thread(target=work, daemon=True).start()

    def _on_pair_done(self, results, how, grade):
        self.is_busy = False
        self._progress_val = 1.0
        for b in (self.btn_draft, self.btn_pack, self.btn_render, self.btn_variations):
            b.set_state("normal")
        self._stop_busy_overlay()
        self._set_status(tr("status_ready2"), self.t["ok"])
        if not all(results.get(t, {}).get("png") for t in ("light", "dark")):
            self._toast(tr("toast_err"), "err")
            return
        shown = results["dark" if self.ui_theme_name == "luna" else "light"]
        self.last_final_png = shown["png"]
        self.last_span = None
        self._load_preview_async(shown["png"], vec=shown.get("svg"), grade=grade)
        if how:
            self._log(f"[DESK] pair: {how}")
            self._toast(tr("toast_pair_on", how=how), "ok", ms=3200)
        self._refresh_actions(pulse=True)

    # ================================================================== live drag preview
    def _base_key(self):
        """Everything that shapes the engine's raw design; look settings are left out."""
        try:
            size = (int(self.width_var.get()), int(self.height_var.get()), int(self.seed_var.get()))
        except (tk.TclError, ValueError):
            return None
        custom = tuple(sorted(self.custom_colors.items())) if self.selected_palette == "custom" else None
        return (self.selected_engine, self.selected_palette, custom, self.sig_var.get().strip(),
                self.gpx_file_path) + size

    def _on_look_change(self, *_a):
        """A look setting moved: re-render the stage picture quickly, without the render overlay."""
        if self._look_job is None:
            self._look_job = self.after(24, self._quick_submit)

    def _quick_ready(self):
        return (self._shown_key is not None and not self.is_busy and not self.variations
                and bool(self.current_preview_source) and self._shown_key == self._base_key())

    def _quick_submit(self):
        self._look_job = None
        q = self._quick
        if not self._quick_ready():
            return
        if q["inflight"]:
            q["pending"] = True
            return
        engine, _pal, _c, _sig, _gpx, width, height, seed = self._shown_key
        aspect = width / max(1, height)
        rw = 1280
        rh = max(240, int(round(rw / aspect)))
        palette = dict(next(iter(self._selected_palettes().values())))
        signature = self.sig_var.get().strip()
        if signature:
            palette["label"] = f"{xml_text(signature)} // {palette['name']}"
        fx = self._collect_fx()
        q["token"] += 1
        tok = q["token"]
        bkey = abs(hash(self._shown_key)) % (10 ** 10)
        job = {"mode_type": engine, "gpx": self.gpx_file_path, "seed": seed, "width": rw, "height": rh,
               "palette": palette, "fx": fx, "token": tok, "raster_w": rw, "raster_h": rh,
               "base_path": os.path.join(self._tmpdir, f"base-{bkey}-{rw}x{rh}.svg"),
               "svg_path": os.path.join(self._tmpdir, f"quick-{tok}.svg"),
               "png_path": os.path.join(self._tmpdir, f"quick-{tok}.png")}
        grade = {k: float(fx.get(k, 0.0)) for k in self._GRADE_KEYS}
        key = self._shown_key
        q["inflight"] = True

        def finished(fut):
            try:
                res = fut.result()
            except Exception as exc:
                res = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
            img = None
            if res.get("ok"):
                try:
                    img = self._decode_preview(res["png"])
                except Exception as exc:
                    res.update(ok=False, error=str(exc))
            self._post(self._on_quick_done, res, img, grade, key)
        try:
            get_pool().submit(quick_job, job).add_done_callback(finished)
        except Exception:
            shutdown_pool()
            threading.Thread(target=lambda: finished(_Done(quick_job(job))), daemon=True).start()

    def _on_quick_done(self, res, img, grade, key):
        q = self._quick
        q["inflight"] = False
        if res.get("ok") and img is not None and key == self._shown_key and self._quick_ready():
            self._render_grade = dict(grade)
            self._live_grade = None
            self._current_vec = res["svg"]
            self._sharpening = None
            self.current_preview_source = res["png"]
            self._preview_pil = img
            self._fit_key = None
            self._redraw_preview_canvas()
            self._update_live_grade()
            q["files"].append((res["png"], res["svg"]))
            keep = {self.current_preview_source, self.previous_preview_source}
            while len(q["files"]) > 2:
                png, svg = q["files"].pop(0)
                if png not in keep:
                    for f in (png, svg):
                        try:
                            os.remove(f)
                        except OSError:
                            pass
        elif not res.get("ok"):
            self._log(f"[WARN] live preview: {res.get('error')}")
        if q["pending"]:
            q["pending"] = False
            self._quick_submit()

    # ================================================================== live animated wallpaper
    @property
    def _live_playing(self):
        st = getattr(self, "_live_state", None)
        if st is None:
            try:
                st = self._live_state = bool(live_status())
            except Exception:
                st = self._live_state = False
        return st

    def _toggle_live_wallpaper(self):
        """Stop the playing live wallpaper, or render the current settings as a loop and play it."""
        if self._live_playing:
            stop_live_wallpaper()
            self._live_state = False
            self._toast(tr("toast_live_off"), "info")
            self._refresh_actions()
            return
        if self.is_busy:
            return
        try:
            width, height, seed = int(self.width_var.get()), int(self.height_var.get()), int(self.seed_var.get())
            if width <= 0 or height <= 0 or seed <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(tr("err_bad_dims_title"), tr("err_bad_dims_msg"))
            return
        self._save_app_state()
        self._exit_variations(redraw=False)
        name, palette = next(iter(self._selected_palettes().items()))
        palette = dict(palette)
        signature = self.sig_var.get().strip()
        if signature:
            palette["label"] = f"{xml_text(signature)} // {palette['name']}"
        lw, lh = live_size(width, height)
        mode_type = self.selected_engine
        job = {"mode_type": mode_type, "gpx": self.gpx_file_path, "seed": seed, "width": lw, "height": lh,
               "palette": palette, "fx": self._collect_fx()}
        dirs = ensure_output_subdirs(os.path.expanduser(self.out_var.get().strip()))
        video = os.path.join(dirs["base"], "live", f"{series_prefix(mode_type)}-{mode_type}-{name}-{seed}.mp4")
        self.is_busy = True
        self._busy_t0 = time.perf_counter()
        for b in (self.btn_draft, self.btn_pack, self.btn_render, self.btn_variations):
            b.set_state("disabled")
        self._set_status(tr("status_live"), self.t["accent"])
        self._progress_val = 0.0
        self._start_busy_overlay()
        if self._busy is not None:
            self._busy["live"] = True
        self._toast(tr("toast_live_render"), "info")
        self._refresh_actions()

        def work():
            res = render_live_loop(job, video, progress=lambda v: self._post(self._set_progress, v),
                                   log=lambda m: self._post(self._log, m))
            play = start_live_wallpaper(video, poster=res["poster"],
                                        audio=bool(self.live_audio_var.get())) if res["ok"] else None
            self._post(self._on_live_done, res, play, grade)
        grade = {k: float(job["fx"].get(k, 0.0)) for k in self._GRADE_KEYS}
        threading.Thread(target=work, daemon=True).start()

    def _render_timelapse(self, fmt="mp4"):
        """Export the simulation drive flowing from 0 to its current value as an MP4 or GIF."""
        if self.is_busy:
            return
        mode, _g = sim_mode_for(self.selected_engine)
        if mode is None or float(self.sim_drive_var.get()) <= 0:
            self._toast(tr("toast_lapse_none"), "err", ms=3200)
            return
        try:
            width, height, seed = int(self.width_var.get()), int(self.height_var.get()), int(self.seed_var.get())
            if width <= 0 or height <= 0 or seed <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(tr("err_bad_dims_title"), tr("err_bad_dims_msg"))
            return
        self._exit_variations(redraw=False)
        name, palette = next(iter(self._selected_palettes().items()))
        palette = dict(palette)
        signature = self.sig_var.get().strip()
        if signature:
            palette["label"] = f"{xml_text(signature)} // {palette['name']}"
        lw, lh = live_size(width, height, cap=1920 if fmt == "mp4" else 960)
        mode_type = self.selected_engine
        job = {"mode_type": mode_type, "gpx": self.gpx_file_path, "seed": seed, "width": lw, "height": lh,
               "palette": palette, "fx": self._collect_fx()}
        dirs = ensure_output_subdirs(os.path.expanduser(self.out_var.get().strip()))
        out = os.path.join(dirs["base"], "timelapse", f"{series_prefix(mode_type)}-{mode_type}-{name}-{seed}.{fmt}")
        self.is_busy = True
        self._busy_t0 = time.perf_counter()
        for b in (self.btn_draft, self.btn_pack, self.btn_render, self.btn_variations):
            b.set_state("disabled")
        self._set_status(tr("status_lapse"), self.t["accent"])
        self._progress_val = 0.0
        self._start_busy_overlay()
        if self._busy is not None:
            self._busy["live"] = True
        self._refresh_actions()

        def work():
            res = render_timelapse(job, out, fps=24 if fmt == "mp4" else 15,
                                   progress=lambda v: self._post(self._set_progress, v),
                                   log=lambda m: self._post(self._log, m))
            self._post(self._on_lapse_done, res)
        threading.Thread(target=work, daemon=True).start()

    def _on_lapse_done(self, res):
        self.is_busy = False
        self._progress_val = 1.0
        for b in (self.btn_draft, self.btn_pack, self.btn_render, self.btn_variations):
            b.set_state("normal")
        self._stop_busy_overlay()
        self._set_status(tr("status_ready2"), self.t["ok"])
        if res["ok"]:
            self._log(f"[LAPSE] {res['video']} ({res['frames']} frames, {res['secs']:.0f} s)")
            self._toast(tr("toast_lapse", name=os.path.basename(res["video"])), "ok", ms=3200)
        else:
            self._log(f"[ERR] Time-lapse: {res['error']}")
            self._toast(tr("toast_live_err"), "err")
        self._refresh_actions()

    def _on_live_done(self, res, play, grade=None):
        self.is_busy = False
        self._progress_val = 1.0
        for b in (self.btn_draft, self.btn_pack, self.btn_render, self.btn_variations):
            b.set_state("normal")
        self._stop_busy_overlay()
        self._set_status(tr("status_ready2"), self.t["ok"])
        if not res["ok"]:
            self._log(f"[ERR] Live wallpaper: {res['error']}")
            self._toast(tr("toast_live_err"), "err")
        else:
            self._log(tr("log_live", path=res["video"], frames=res["frames"], secs=res["secs"]))
            self._log(("[DESK] " if play["ok"] else "[WARN] ") + play["message"])
            self._live_state = bool(play["ok"])
            if res.get("poster"):
                self._load_preview_async(res["poster"], grade=grade)
            if play["ok"]:
                self._toast(tr("toast_live_on", backend=play["backend"]), "ok")
            else:
                self._toast(tr("toast_live_noplayer"), "info", ms=4200)
        self._refresh_actions()

    # ================================================================== filmstrip
    def _add_history_thumb(self, engine, palette, seed, source, thumb_img, vec=None, grade=None):
        if thumb_img is None:
            return
        th = thumb_img.copy()
        th.thumbnail((136, 77), _LANCZOS)
        self.history_items.append({"engine": engine, "palette": palette, "seed": seed, "svg": source,
                                   "pil": _rounded(th, 10), "lift": 0.0, "vec": vec, "grade": grade})
        self.history_items = self.history_items[-14:]
        self._draw_filmstrip(animate_new=True)

    def _draw_filmstrip(self, animate_new=False):
        cv = getattr(self, "film", None)
        if cv is None:
            return
        t = self.t
        cv.delete("all")
        self._film_refs = []
        x = 0
        cv.create_text(0, 43, text=tr("history2").upper(), anchor="w", fill=t["faint"], font=F(8, "bold"),
                       angle=0, tags="lbl")
        x = 78
        self._film_boxes = []
        for i, it in enumerate(self.history_items):
            img = it.get("tk")
            if img is None:
                img = ImageTk.PhotoImage(it["pil"])
                it["tk"] = img
            w, h = it["pil"].size
            y = 6 + (77 - h) / 2
            tag = f"th{i}"
            cv.create_image(x + w / 2, y + h / 2, image=img, tags=(tag,))
            self._film_boxes.append((x, y, x + w, y + h, tag))
            x += w + 10
        if animate_new and self._film_boxes:
            x1, y1, x2, y2, tag = self._film_boxes[-1]
            moved = {"y": 24.0}
            cv.move(tag, 0, 24)

            def step(e):
                y = 24 * (1 - e)
                cv.move(tag, 0, y - moved["y"])
                moved["y"] = y
            animate(self, ("film", tag), 420, step, ease=ease_out_quint)

    def _film_index(self, x, y):
        for i, (x1, y1, x2, y2, _tag) in enumerate(getattr(self, "_film_boxes", [])):
            if x1 <= x <= x2 and y1 - 4 <= y <= y2 + 4:
                return i
        return None

    def _film_motion(self, e):
        self._film_hover(self._film_index(e.x, e.y))

    def _film_hover(self, i):
        if i == self._film_hover_i:
            return
        cv = self.film
        t = self.t
        cv.delete("ring")
        prev = self._film_hover_i
        self._film_hover_i = i
        for idx, target in ((prev, 0.0), (i, -4.0)):
            if idx is None or idx >= len(self._film_boxes):
                continue
            tag = self._film_boxes[idx][4]
            it = self.history_items[idx]
            start = it.get("lift", 0.0)

            def step(e, tag=tag, it=it, start=start, target=target):
                y = start + (target - start) * e
                cv.move(tag, 0, y - it.get("lift", 0.0))
                it["lift"] = y
            animate(self, ("lift", tag), 160, step)
        if i is not None:
            x1, y1, x2, y2, _ = self._film_boxes[i]
            ring = rrect(int(x2 - x1) + 6, int(y2 - y1) + 6, 13, with_alpha(t["accent"], 0.0), t["accent"], 2.0)
            self._film_ring = ring
            cv.create_image(x1 - 3, y1 - 7, image=ring, anchor="nw", tags="ring")
            cv.configure(cursor="hand2")
            it = self.history_items[i]
            self.log_line.configure(text=f"{it['engine'].upper()} · {it['palette'].upper()} · #{it['seed']}")
        else:
            cv.configure(cursor="")
            if self._log_lines:
                self.log_line.configure(text=self._log_lines[-1][:160])

    def _film_click(self, e):
        i = self._film_index(e.x, e.y)
        if i is None:
            return
        it = self.history_items[i]
        self._exit_variations(redraw=False)
        self.seed_var.set(str(it["seed"]))
        self._select_engine(it["engine"])
        self._select_palette(it["palette"])
        if os.path.exists(it["svg"]):
            self._load_preview_async(it["svg"], it.get("vec"), it.get("grade"))

    # ================================================================== generation
    def _start_generation(self, draft_mode, mobile_pack=False, variations=False, explore=False):
        if self.is_busy:
            return
        if explore:
            variations = True
        if self.split_var.get() == 0 and not self._monitors:
            self._detect_monitor_layout(quiet=True)
        try:
            width, height, seed = int(self.width_var.get()), int(self.height_var.get()), int(self.seed_var.get())
            if width <= 0 or height <= 0 or seed <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(tr("err_bad_dims_title"), tr("err_bad_dims_msg"))
            return
        self._save_app_state()
        self._exit_variations(redraw=False)
        if draft_mode:
            aspect = width / max(1, height)
            render_w = 1280 if not variations else (640 if explore else 960)
            render_h = max(240, int(round(render_w / aspect)))
        else:
            render_w, render_h = width, height

        mode_type, color_mode = self.selected_engine, self.selected_palette
        selected = self._selected_palettes()
        if draft_mode:
            first = next(iter(selected))
            selected = {first: selected[first]}

        signature = self.sig_var.get().strip()
        fx = self._collect_fx()
        lang = i18n.get_lang()
        self.render_counter += 1
        jobs = []

        def make_job(name, palette, tw, th, job_seed, base_name, dirs, tag="", overrides=None):
            pal_copy = dict(palette)
            job_fx = dict(fx, **(overrides or {}))
            if signature:
                pal_copy["label"] = f"{xml_text(signature)} // {pal_copy['name']}"
            job = {
                "mode_type": mode_type, "gpx": self.gpx_file_path, "seed": job_seed,
                "width": tw, "height": th, "palette": pal_copy, "fx": job_fx, "lang": lang,
                "overrides": dict(overrides or {}),
                "svg_path": os.path.join(dirs["svg"], f"{base_name}.svg"),
                "png_path": os.path.join(dirs["png"], f"{base_name}.png"),
                "html_path": os.path.join(dirs["html"], f"{base_name}.html"),
                "export_html": self.export_html_var.get() and not variations,
                "html": {"title": f"{mode_type.upper()} // {name.upper()}", "speed": self.html_speed_var.get(),
                         "solar": self.solar_cycle_var.get(), "clock": self.show_clock_var.get(),
                         "subtitle": f"seed {job_seed} // {tw}x{th}"},
                "draft": draft_mode, "keep_svg": self.keep_svg_var.get(),
                "split_cols": max(1, self.split_var.get()) if not tag else 1, "tag": tag, "name": name,
                "monitors": self._monitors if (self.split_var.get() == 0 and not tag and not draft_mode) else None,
            }
            if draft_mode and not variations:
                job["raster_w"], job["raster_h"] = tw * 2, th * 2
            return job

        if draft_mode:
            dirs = {k: self._tmpdir for k in ("base", "html", "png", "svg")}
            name, palette = next(iter(selected.items()))
            if explore:
                for i, (s_, ov) in enumerate(self._breed(seed, fx)):
                    jobs.append(make_job(name, palette, render_w, render_h, s_,
                                         f"draft-{self.render_counter}-x{i}", dirs, tag=f"var{i}", overrides=ov))
            elif variations:
                seeds = [seed] + [random.randint(100000, 999999) for _ in range(3)]
                for i, s_ in enumerate(seeds):
                    jobs.append(make_job(name, palette, render_w, render_h, s_,
                                         f"draft-{self.render_counter}-v{i}", dirs, tag=f"var{i}"))
            else:
                jobs.append(make_job(name, palette, render_w, render_h, seed, f"draft-{self.render_counter}", dirs))
        else:
            dirs = ensure_output_subdirs(os.path.expanduser(self.out_var.get().strip()))
            prefix = f"{series_prefix(mode_type)}-{mode_type}"
            suffix = resolve_output_suffix(dirs, prefix, list(selected.keys()))
            for name, palette in selected.items():
                jobs.append(make_job(name, palette, render_w, render_h, seed, f"{prefix}-{name}{suffix}", dirs))
                if mobile_pack:
                    jobs.append(make_job(name, palette, 1440, 3200, seed, f"{prefix}-{name}-mobile{suffix}",
                                         dirs, tag="mobile"))

        self.is_busy = True
        self._busy_t0 = time.perf_counter()
        for b in (self.btn_draft, self.btn_pack, self.btn_render, self.btn_variations):
            b.set_state("disabled")
        self._set_status(tr("status_rendering2"), self.t["accent"])
        self._progress_val = 0.0
        self._start_busy_overlay()
        tag = tr("tag_draft") if draft_mode else (tr("tag_pack") if mobile_pack else tr("tag_final"))
        self._log(tr("log_start", tag=tag, engine=mode_type.upper(), palette=color_mode.upper(), w=render_w,
                     h=render_h, seed=seed))
        ctx = {"grade": {k: float(fx.get(k, 0.0)) for k in self._GRADE_KEYS}, "recipe": self._preset_dict(),
               "key": self._base_key(),
               "draft": draft_mode, "variations": variations, "explore": explore,
               "mode_type": mode_type, "color_mode": color_mode,
               "seed": seed, "n": len(jobs)}
        threading.Thread(target=self._run_jobs, args=(jobs, ctx), daemon=True).start()

    def _selected_palettes(self):
        color_mode = self.selected_palette
        if color_mode == "custom":
            return {"custom": build_custom_palette(self.custom_colors["bg"], self.custom_colors["accent"],
                                                   self.custom_colors["secondary"], self.custom_colors["ink"],
                                                   "USER-CUSTOM")}
        if color_mode == "all":
            return {k: self.all_themes[k] for k in ("sol", "midsol", "midluna", "luna")}
        if color_mode == "curated":
            return {k: self.all_themes[k] for k in ("parchment", "noir", "nordic", "terracotta")}
        if color_mode == "all-24":
            return dict(self.all_themes)
        return {color_mode: self.all_themes.get(color_mode, self.all_themes["sol"])}

    def _set_progress(self, v):
        self._progress_val = v

    def _run_jobs(self, jobs, ctx):
        """Background thread: fan jobs out to worker processes, stream logs/progress back."""
        results = []
        try:
            pool = get_pool()
            futs = {pool.submit(render_job, j): j for j in jobs}
            done = 0
            for fut in as_completed(futs):
                try:
                    res = fut.result()
                except Exception as exc:
                    shutdown_pool()
                    self._post(self._log, f"[WARN] worker pool restarted: {type(exc).__name__}")
                    res = render_job(futs[fut])
                results.append(res)
                done += 1
                for line in res["logs"]:
                    self._post(self._log, line)
                self._post(self._set_progress, done / max(1, ctx["n"]))
        except Exception as exc:
            self._post(self._log, f"[ERR] Render pool: {type(exc).__name__}: {exc}")
        for r in results:
            if r.get("png") and os.path.exists(r["png"]):
                try:
                    write_png_preset(r["png"], ctx["recipe"])     # the recipe travels inside the image
                except Exception as exc:
                    self._post(self._log, f"[WARN] recipe: {exc}")
        order = {j["tag"]: i for i, j in enumerate(jobs)}
        results.sort(key=lambda r: order.get(r.get("tag", ""), 0))
        payload = {"results": results, "pil": None, "thumb": None, "variations": []}
        try:
            if ctx["variations"]:
                overrides = {j["tag"]: j.get("overrides", {}) for j in jobs}
                for r in results:
                    if r.get("preview") and r["preview"].endswith(".png") and os.path.exists(r["preview"]):
                        payload["variations"].append((r["seed"], self._decode_preview(r["preview"], 1280),
                                                      r["preview"], overrides.get(r.get("tag"), {})))
            else:
                main = next((r for r in reversed(results) if r.get("preview") and r.get("tag") != "mobile"), None)
                if main and main["preview"].endswith(".png"):
                    payload["pil"] = self._decode_preview(main["preview"])
                    payload["thumb"] = payload["pil"].copy()
                    payload["thumb"].thumbnail((272, 154), _LANCZOS)
                    # pre-render the reveal frames here, off the UI thread
                    payload["fit"] = self._fit_preview_pil(payload["pil"])
        except Exception as exc:
            self._post(self._log, f"[WARN] preview decode: {exc}")
        self._post(self._on_render_done, ctx, payload)

    @staticmethod
    def _decode_preview(path, max_w=2560):
        img = Image.open(path)
        img.draft("RGB", (max_w, max_w))
        img = img.convert("RGB")
        if img.width > max_w:
            img.thumbnail((max_w, max_w), _LANCZOS)
        return img

    def _on_render_done(self, ctx, payload):
        self.is_busy = False
        self._progress_val = 1.0
        for b in (self.btn_draft, self.btn_pack, self.btn_render, self.btn_variations):
            b.set_state("normal")
        results = payload["results"]
        secs = time.perf_counter() - self._busy_t0
        ok = [r for r in results if r.get("ok")]
        draft_mode = ctx["draft"]
        self._set_status(tr("status_preview2", n=self.render_counter) if draft_mode
                         else tr("status_saved2", n=self.render_counter),
                         self.t["sci"] if draft_mode else self.t["ok"])
        if not ok:
            self._stop_busy_overlay()
            self._toast(tr("toast_err"), "err")
            self._redraw_preview_canvas()
            return
        if ctx["variations"] and payload["variations"]:
            self._stop_busy_overlay()
            self.variations = payload["variations"]
            self._var_grade = ctx["grade"]
            self._redraw_preview_canvas()
            self._toast(tr("explore_pick") if ctx.get("explore") else tr("var_pick"), "info",
                        ms=4200 if ctx.get("explore") else 3000)
            return
        main = next((r for r in reversed(results) if r.get("preview") and r.get("tag") != "mobile"), ok[-1])
        self.variations = []
        self._set_preview(main["preview"], payload.get("pil"), fit=payload.get("fit"), vec=main.get("svg"),
                          grade=ctx["grade"])
        self._shown_key = ctx["key"]
        if payload.get("thumb") is not None:
            self._add_history_thumb(ctx["mode_type"], ctx["color_mode"], ctx["seed"], main["preview"],
                                    payload["thumb"], vec=main.get("svg"), grade=ctx["grade"])
        finals = sorted((r for r in ok if r.get("png")), key=lambda r: r.get("tag") != "mobile")
        htmls = [r for r in ok if r.get("html")]
        if htmls:
            self.last_html_path = htmls[-1]["html"]
        if finals:
            self.last_final_png = finals[-1]["png"]
            parts = finals[-1].get("parts")
            self.last_span = (self.last_final_png, parts) if parts else None
            self._toast(tr("toast_saved", name=os.path.basename(self.last_final_png)), "ok")
        else:
            self._toast(tr("toast_preview", secs=secs), "info", ms=1800)
        self._refresh_actions(pulse=bool(finals))

    # ================================================================== preview: geometry & drawing
    def _preview_box(self):
        cv = self.preview_canvas
        cw, ch = cv.winfo_width(), cv.winfo_height()
        return cw, ch

    def _fit_size(self, iw, ih):
        cw, ch = self._preview_box()
        avail_w, avail_h = max(120, cw - 8), max(80, ch - 64)
        ratio = min(avail_w / iw, avail_h / ih)
        return int(round(iw * ratio)), int(round(ih * ratio))

    def _fit_preview_pil(self, pil):
        """Rounded, fitted RGBA of pil for the current canvas size (safe off the UI thread)."""
        try:
            tw, th = self._fit_size(*pil.size)
        except Exception:
            return None
        return (tw, th, _rounded(pil.resize((tw, th), _LANCZOS), PREVIEW_RADIUS))

    def _on_preview_resize(self):
        if self._zoom_job is not None:
            try:
                self.after_cancel(self._zoom_job)
            except Exception:
                pass
        self._zoom_job = self.after(60, self._redraw_preview_canvas)

    def _draw_toolbar(self):
        """Floating glass toolbars over the preview (zoom / compare at left, result actions at right)."""
        cv = self.preview_canvas
        t = self.t
        cv.delete("tb")
        cw, ch = self._preview_box()
        self._tb_hits = []
        self._tb_refs = []
        y = ch - 28
        groups = [
            ("left", [("zoom_1.0", tr("zoom_fit")), ("zoom_1.5", "150%"), ("zoom_2.0", "200%"), ("ab", "A/B"),
                      ("explore", tr("act_explore"))]),
            ("right", [("star", tr("act_star")), ("png", tr("act_png")), ("html", tr("act_html")),
                       ("copy", tr("act_copy")),
                       ("wall", tr("act_wall")),
                       ("live", tr("act_live_stop") if self._live_playing else tr("act_live")),
                       ("folder", tr("act_folder"))]),
        ]
        enabled = {"png": bool(self.last_final_png), "copy": bool(self.last_final_png),
                   "wall": bool(self.last_final_png), "html": bool(self.last_html_path), "folder": True,
                   "live": self._live_playing or not self.is_busy,
                   "star": self._preview_pil is not None and not self.variations}
        for side, items in groups:
            widths = [int(text_w(cv, lbl, F(9, "bold")) + 28) for _, lbl in items]
            total = sum(widths) + 8
            x0 = 3 if side == "left" else cw - total - 3
            glass = rrect(total, 40, 20, with_alpha(t["panel"], 0.92), with_alpha(t["border"], 0.95), 1.0,
                          shadow=8, shadow_alpha=0.28)
            self._tb_refs.append(glass)
            cv.create_image(x0 - 17, y - 20 - 17, image=glass, anchor="nw", tags="tb")
            x = x0 + 4
            for (key, lbl), w in zip(items, widths):
                active = (key == f"zoom_{float(round(self.zoom_level, 2))}") or (key == "ab" and self.compare_ab_mode)
                is_on = enabled.get(key, True)
                hover = key == self._tb_hover_key and is_on
                if active or hover:
                    fill = t["accent"] if active else t["card_hover"]
                    pill = rrect(w, 32, 16, fill)
                    self._tb_refs.append(pill)
                    cv.create_image(x, y - 16, image=pill, anchor="nw", tags="tb")
                fg = contrast_on(t["accent"]) if active else (t["fg"] if is_on else t["disabled"])
                cv.create_text(x + w / 2, y, text=lbl, fill=fg, font=F(9, "bold"), tags="tb")
                self._tb_hits.append((x, y - 16, x + w, y + 16, key, is_on))
                x += w

    def _tb_key_at(self, x, y):
        for x1, y1, x2, y2, key, on in getattr(self, "_tb_hits", []):
            if x1 <= x <= x2 and y1 <= y <= y2:
                return key, on
        return None, False

    def _tb_hover(self, key):
        if key != self._tb_hover_key:
            self._tb_hover_key = key
            self._draw_toolbar()

    def _tb_action(self, key):
        if key.startswith("zoom_"):
            self._set_zoom(float(key[5:]))
        elif key == "ab":
            self._toggle_compare_ab()
        elif key == "explore":
            self._start_generation(draft_mode=True, explore=True)
        elif key == "png":
            self._open_last_file()
        elif key == "html":
            self._open_last_html()
        elif key == "copy":
            self._copy_png_clipboard()
        elif key == "wall":
            self._set_desktop_wallpaper()
        elif key == "live":
            self._toggle_live_wallpaper()
        elif key == "folder":
            self._open_output_dir()
        elif key == "star":
            self._star_current()

    def _refresh_actions(self, pulse=False):
        if getattr(self, "preview_canvas", None) is not None and self.preview_canvas.winfo_exists():
            self._draw_toolbar()

    def _draw_progress(self):
        cv = self.preview_canvas
        t = self.t
        cv.delete("prog")
        if self._progress_shown <= 0.001 and not self.is_busy:
            return
        cw, ch = self._preview_box()
        w = int(min(420, cw * 0.4))
        x0 = (cw - w) / 2
        y = ch - 64
        track = rrect(w, 4, 2, with_alpha(t["fg"], 0.12))
        fill_w = max(4, int(w * self._progress_shown))
        fill = rrect(fill_w, 4, 2, t["accent"])
        self._prog_refs = (track, fill)
        cv.create_image(x0, y, image=track, anchor="nw", tags="prog")
        cv.create_image(x0, y, image=fill, anchor="nw", tags="prog")

    def _redraw_preview_canvas(self, fade=False):
        self._zoom_job = None
        cv = getattr(self, "preview_canvas", None)
        if cv is None or not cv.winfo_exists():
            return
        cw, ch = self._preview_box()
        if cw < 40 or ch < 40:
            return
        self._update_summary()
        cv.delete("img", "shadow", "corner", "vmask", "empty", "var", "ab")
        if self.variations:
            self._draw_variations(cw, ch)
        elif not self.current_preview_source or not os.path.exists(self.current_preview_source):
            self._draw_empty_state(cw, ch)
        elif self.compare_ab_mode and self.previous_preview_source and self._prev_preview_pil is not None:
            self._draw_compare(cw, ch)
        else:
            self._draw_image()
        self._draw_toolbar()
        cv.tag_raise("busy")
        cv.tag_raise("toast")

    def _source_pil(self, source, pil):
        if pil is not None:
            return pil
        try:
            if source.endswith(".svg"):
                tmp = os.path.join(self._tmpdir, "canvas_fit.png")
                rasterize(source, tmp, 1600, timeout=30)
                return Image.open(tmp).convert("RGB")
            return self._decode_preview(source)
        except Exception:
            return None

    # ---- viewport renderer: only the visible part of the picture is ever resampled, so zoom
    # and pan cost the same at 100% and 400%. While moving we use a quick bilinear pass; a
    # high-quality pass follows once the motion settles, and deep zooms re-rasterise the SVG.
    def _viewport(self):
        cw, ch = self._preview_box()
        return 4, 4, cw - 4, ch - 60

    def _view_geom(self, pil):
        vx0, vy0, vx1, vy1 = self._viewport()
        aw, ah = max(80, vx1 - vx0), max(60, vy1 - vy0)
        iw, ih = pil.size
        s = min(aw / iw, ah / ih) * self.zoom_level
        dw, dh = iw * s, ih * s
        # clamp the pan so a zoomed picture always covers the frame and a fitted one stays centred
        lim_x, lim_y = max(0.0, (dw - aw) / 2), max(0.0, (dh - ah) / 2)
        self.pan_x = max(-lim_x, min(lim_x, self.pan_x))
        self.pan_y = max(-lim_y, min(lim_y, self.pan_y))
        ix0 = (vx0 + vx1) / 2 + self.pan_x - dw / 2
        iy0 = (vy0 + vy1) / 2 + self.pan_y - dh / 2
        x0, y0 = max(vx0, ix0), max(vy0, iy0)
        x1, y1 = min(vx1, ix0 + dw), min(vy1, iy0 + dh)
        return ix0, iy0, dw, dh, (x0, y0, x1, y1)

    def _image_center(self):
        pil = self._preview_pil
        if pil is not None and getattr(self, "preview_canvas", None) is not None:
            _ix, _iy, _dw, _dh, (x0, y0, x1, y1) = self._view_geom(pil)
            return (x0 + x1) / 2, (y0 + y1) / 2
        vx0, vy0, vx1, vy1 = self._viewport()
        return (vx0 + vx1) / 2, (vy0 + vy1) / 2

    _MASKS = {}

    @classmethod
    def _round_mask(cls, w, h, fine):
        key = (w, h, fine)
        m = cls._MASKS.get(key)
        if m is None:
            if fine:
                ss = 3
                m = Image.new("L", (w * ss, h * ss), 0)
                ImageDraw.Draw(m).rounded_rectangle((0, 0, w * ss - 1, h * ss - 1), PREVIEW_RADIUS * ss, fill=255)
                m = m.resize((w, h), _LANCZOS)
            else:
                m = Image.new("L", (w, h), 0)
                ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), PREVIEW_RADIUS, fill=255)
            if len(cls._MASKS) > 24:
                cls._MASKS.clear()
            cls._MASKS[key] = m
        return m

    _CORNERS = {}

    def _corner_tiles(self, color):
        """Four anti-aliased corner tiles (bg colour outside the arc, transparent inside) that
        round the preview without an alpha mask, so each frame is a plain RGB paste."""
        tiles = self._CORNERS.get(color)
        if tiles is None:
            r, ss = PREVIEW_RADIUS, 3
            rgb = tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))
            big = Image.new("RGBA", (r * 2 * ss, r * 2 * ss), rgb + (255,))
            ImageDraw.Draw(big).ellipse((0, 0, r * 2 * ss - 1, r * 2 * ss - 1), fill=rgb + (0,))
            full = big.resize((r * 2, r * 2), _LANCZOS)
            tiles = [ImageTk.PhotoImage(full.crop(b)) for b in
                     ((0, 0, r, r), (r, 0, 2 * r, r), (0, r, r, 2 * r), (r, r, 2 * r, 2 * r))]
            self._CORNERS[color] = tiles
        return tiles

    def _mip_source(self, pil, scale):
        """Source image to sample from: a cached half-size copy when we are downscaling a lot."""
        if scale >= 0.55:
            return pil, 1.0
        mip = getattr(self, "_mip", None)
        if mip is None or mip[0] is not pil:
            mip = (pil, pil.reduce(2))
            self._mip = mip
        return mip[1], 0.5

    def _tile_plan(self, pil, fast, margin):
        ix0, iy0, dw, dh, (x0, y0, x1, y1) = self._view_geom(pil)
        w, h = int(round(x1 - x0)), int(round(y1 - y0))
        if w < 8 or h < 8:
            return None
        # when zoomed in, render a tile a bit larger than the frame so that panning only
        # moves the canvas item; we resample again only when the tile edge comes into view
        m = (0 if fast else 240) if margin is None else margin
        rx0, ry0 = max(ix0, x0 - m), max(iy0, y0 - m)
        rx1, ry1 = min(ix0 + dw, x1 + m), min(iy0 + dh, y1 + m)
        rx0, ry0 = ix0 + int(rx0 - ix0), iy0 + int(ry0 - iy0)
        rw, rh = max(8, int(round(rx1 - rx0))), max(8, int(round(ry1 - ry0)))
        return {"pil": pil, "ix0": ix0, "iy0": iy0, "dw": dw, "dh": dh, "vis": (x0, y0, x1, y1), "w": w, "h": h,
                "rx0": rx0, "ry0": ry0, "rw": rw, "rh": rh, "fast": fast, "zoom": self.zoom_level,
                "live": getattr(self, "_live_grade", None)}

    def _tile_pixels(self, plan):
        """Pure PIL work for a plan (safe to run in a worker thread)."""
        pil, dw, dh = plan["pil"], plan["dw"], plan["dh"]
        fast = plan["fast"]
        src = self._mip_source(pil, dw / pil.width)[0] if fast else pil
        sx, sy = src.width / dw, src.height / dh
        rx0, ry0, rw, rh = plan["rx0"], plan["ry0"], plan["rw"], plan["rh"]
        ix0, iy0 = plan["ix0"], plan["iy0"]
        box = (max(0.0, (rx0 - ix0) * sx), max(0.0, (ry0 - iy0) * sy),
               min(float(src.width), (rx0 + rw - ix0) * sx), min(float(src.height), (ry0 + rh - iy0) * sy))
        out = src.resize((rw, rh), _BILINEAR if fast else _LANCZOS, box=box)
        out = self._apply_live_grade(out, plan.get("live"), dh)
        vis = None
        if not fast:
            x0, y0 = plan["vis"][:2]
            ox, oy = int(round(x0 - rx0)), int(round(y0 - ry0))
            vis = out.crop((ox, oy, ox + plan["w"], oy + plan["h"])).convert("RGBA")
            vis.putalpha(self._round_mask(plan["w"], plan["h"], True))
        return out, vis

    def _shadow_sprite(self, w, h):
        """Soft drop shadow for the preview, blurred at quarter resolution (a few ms, cached)."""
        key = (w, h, self.ui_theme_name)
        cache = self.__dict__.setdefault("_shadow_cache", {})
        sh = cache.get(key)
        if sh is None:
            blur, pad = 22, int(22 * 2.2)
            W, H = w + pad * 2, h + pad * 2
            f = 0.25
            small = Image.new("L", (max(4, int(W * f)), max(4, int(H * f))), 0)
            a = int(255 * (0.45 if self.ui_theme_name == "luna" else 0.22))
            off = blur * 0.35
            ImageDraw.Draw(small).rounded_rectangle((pad * f, (pad + off) * f, (pad + w) * f, (pad + h + off) * f),
                                                    PREVIEW_RADIUS * f, fill=a)
            small = small.filter(ImageFilter.GaussianBlur(blur * 0.75 * f))
            alpha = small.resize((W, H), _BILINEAR)
            img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            img.putalpha(alpha)
            if len(cache) > 8:
                cache.clear()
            sh = cache[key] = ImageTk.PhotoImage(img)
        return sh

    def _draw_image(self, rgba=None, fast=False, margin=None):
        pil = self._preview_pil = self._source_pil(self.current_preview_source, self._preview_pil)
        if pil is None:
            return
        plan = self._tile_plan(pil, fast, margin)
        if plan is None:
            return
        if rgba is not None and rgba.size == (plan["w"], plan["h"]):
            x0, y0 = plan["vis"][:2]
            plan.update(rx0=x0, ry0=y0, rw=plan["w"], rh=plan["h"])
            out, vis = rgba, rgba
        else:
            out, vis = self._tile_pixels(plan)
        self._apply_tile(plan, out, vis)

    def _apply_tile(self, plan, out, vis):
        cv = self.preview_canvas
        t = self.t
        if vis is not None:
            self._shown_rgba = vis
        rx0, ry0, rw, rh = plan["rx0"], plan["ry0"], plan["rw"], plan["rh"]
        x0, y0, x1, y1 = plan["vis"]
        w, h = plan["w"], plan["h"]
        vx0, vy0, vx1, vy1 = self._viewport()
        self._tile = {"pil": plan["pil"], "dw": plan["dw"], "tx0": rx0 - plan["ix0"], "ty0": ry0 - plan["iy0"],
                      "w": rw, "h": rh}
        photo = getattr(self, "_preview_photo", None)
        if photo is not None and getattr(self, "_photo_size", None) == (rw, rh) and out.mode == "RGB":
            photo.paste(out)                       # reuse the Tk image: a paste is ~4x cheaper than a new one
        else:
            self._preview_photo = ImageTk.PhotoImage(out)
            self._photo_size = (rw, rh) if out.mode == "RGB" else None
        items = cv.find_withtag("img")
        if items:
            cv.coords(items[0], rx0, ry0)
            cv.itemconfigure(items[0], image=self._preview_photo, anchor="nw")
        else:
            cv.create_image(rx0, ry0, image=self._preview_photo, anchor="nw", tags="img")
        self._place_frame_mask(rx0 < vx0 - 0.5 or ry0 < vy0 - 0.5 or rx0 + rw > vx1 + 0.5 or ry0 + rh > vy1 + 0.5)
        # rounded corners: four tiny bg-coloured tiles laid over the picture
        tiles = self._corner_tiles(t["bg"])
        r = PREVIEW_RADIUS
        spots = ((x0, y0), (x0 + w - r, y0), (x0, y0 + h - r), (x0 + w - r, y0 + h - r))
        corners = cv.find_withtag("corner")
        if len(corners) != 4:
            cv.delete("corner")
            corners = [cv.create_image(px, py, image=tiles[i], anchor="nw", tags="corner")
                       for i, (px, py) in enumerate(spots)]
        else:
            for item, (px, py) in zip(corners, spots):
                cv.coords(item, px, py)
        for tag in ("corner", "tb", "prog", "busy", "toast"):
            cv.tag_raise(tag)
        sh_items = cv.find_withtag("shadow")
        if plan["fast"]:
            if sh_items and getattr(self, "_shadow_size", None) != (w, h):
                cv.itemconfigure(sh_items[0], state="hidden")
            elif sh_items:
                cv.coords(sh_items[0], (x0 + x1) / 2, (y0 + y1) / 2)
        else:
            sh = self._shadow_sprite(w, h)
            self._shadow_ref, self._shadow_size = sh, (w, h)
            if sh_items:
                cv.coords(sh_items[0], (x0 + x1) / 2, (y0 + y1) / 2)
                cv.itemconfigure(sh_items[0], image=sh, state="normal")
            else:
                cv.create_image((x0 + x1) / 2, (y0 + y1) / 2, image=sh, tags="shadow")
            cv.tag_lower("shadow", "img")
            self._maybe_sharpen(plan["dw"])

    # ---- quick frames are resampled on a worker thread too (PIL releases the GIL while it
    # resizes), so the UI thread only pastes pixels and the zoom animation never stalls
    def _submit_fast(self, margin=None):
        pil = self._preview_pil
        if pil is None:
            return
        plan = self._tile_plan(pil, True, margin)
        if plan is None:
            return
        self._view_seq = getattr(self, "_view_seq", 0) + 1
        plan["seq"] = self._view_seq
        if getattr(self, "_fast_evt", None) is None:
            self._fast_lock = threading.Lock()
            self._fast_evt = threading.Event()
            self._fast_req = self._fast_res = None
            threading.Thread(target=self._fast_worker, daemon=True).start()
        with self._fast_lock:
            self._fast_req = plan
        self._fast_evt.set()
        self._fast_last = time.perf_counter()
        if not getattr(self, "_fast_poll", None):
            self._fast_poll = self.after(4, self._poll_fast)

    def _fast_worker(self):
        while True:
            self._fast_evt.wait()
            self._fast_evt.clear()
            with self._fast_lock:
                plan, self._fast_req = self._fast_req, None
            if plan is None:
                continue
            try:
                out, _vis = self._tile_pixels(plan)
            except Exception:
                continue
            with self._fast_lock:
                self._fast_res = (plan, out)

    def _poll_fast(self):
        self._fast_poll = None
        with self._fast_lock:
            res, self._fast_res = self._fast_res, None
        if res is not None:
            plan, out = res
            if (plan["pil"] is self._preview_pil and getattr(self, "_fine_seq", -1) != plan["seq"]
                    and not self.variations and not self.compare_ab_mode):
                try:
                    self._apply_tile(plan, out, None)
                    # the view may have panned while this frame was being resampled
                    ix0, iy0, dw, _dh, _v = self._view_geom(plan["pil"])
                    if abs(dw - plan["dw"]) < 0.5:
                        items = self.preview_canvas.find_withtag("img")
                        if items:
                            self.preview_canvas.coords(items[0], ix0 + self._tile["tx0"], iy0 + self._tile["ty0"])
                except tk.TclError:
                    return
        if time.perf_counter() - self._fast_last < 0.4:
            self._fast_poll = self.after(4, self._poll_fast)

    # ---- live grading: the grade is a colour matrix, so the preview can show the new grade
    # exactly and instantly by applying (new grade) x (grade it was rendered with)^-1 to it
    _GRADE_KEYS = ("exposure", "contrast", "saturation", "hue_shift", "temperature", "bloom")

    def _grade_now(self):
        out = {}
        for k in self._GRADE_KEYS:
            try:
                out[k] = float(self.grade_vars[k].get())
            except (tk.TclError, ValueError):
                out[k] = 0.0
        return out

    @staticmethod
    def _grade_affine(g):
        import numpy as np
        from .postprocess import _grade_matrix
        vals = [float(v) for v in _grade_matrix(**{k: g.get(k, 0.0) for k in
                                                  ("exposure", "contrast", "saturation", "hue_shift",
                                                   "temperature")}).split()]
        m = np.array(vals).reshape(4, 5)
        a = np.eye(4)
        a[:3, :3] = m[:3, :3]
        a[:3, 3] = m[:3, 4]
        return a

    def _update_live_grade(self):
        """Recompute the preview's live colour transform and redraw (quick frame, then quality)."""
        self._grade_job = None
        base = getattr(self, "_render_grade", None)
        if base is None or not self.current_preview_source or self.is_busy or self.variations:
            return
        now = self._grade_now()
        if all(abs(now[k] - base.get(k, 0.0)) < 1e-4 for k in self._GRADE_KEYS):
            live = None
        else:
            import numpy as np
            try:
                d = self._grade_affine(now) @ np.linalg.inv(self._grade_affine(base))
            except Exception:
                return
            m12 = tuple(float(v) for v in np.concatenate([d[:3, :3], d[:3, 3:4] * 255.0], axis=1).reshape(-1))
            live = {"m12": m12, "bloom": max(0.0, now["bloom"] - base.get("bloom", 0.0))}
        if live == getattr(self, "_live_grade", None):
            return
        self._live_grade = live
        if not self.compare_ab_mode:
            self._submit_fast(margin=0)
            self._schedule_fine(180)

    def _on_grade_change(self, *_a):
        if getattr(self, "_grade_job", None) is None:
            self._grade_job = self.after(16, self._update_live_grade)

    @staticmethod
    def _apply_live_grade(img, live, display_h):
        if not live:
            return img
        if any(abs(v - (1.0 if i in (0, 5, 10) else 0.0)) > 1e-4 for i, v in enumerate(live["m12"])):
            img = img.convert("RGB", live["m12"])
        b = live.get("bloom", 0.0)
        if b > 0.01:
            from PIL import ImageChops
            px = max(0.35, display_h / 1440.0)
            glow = Image.blend(img.filter(ImageFilter.GaussianBlur(6 * px)),
                               img.filter(ImageFilter.GaussianBlur(22 * px)), 0.5)
            img = Image.blend(img, ImageChops.screen(img, glow), min(1.0, 0.6 * b))
        return img

    def _fine_async(self):
        """Quality pass after motion stops: resampled in a worker thread, swapped in if the view
        has not moved meanwhile. The UI thread only pastes the result."""
        self._zoom_job = None
        if (self.variations or self.compare_ab_mode or self.is_busy or not self.current_preview_source
                or self._preview_pil is None or self._drag_start or Clock.get(self).running("zoom")):
            if not self._drag_start and not Clock.get(self).running("zoom"):
                self._redraw_preview_canvas()
            return
        plan = self._tile_plan(self._preview_pil, False, None)
        if plan is None:
            return
        seq = getattr(self, "_view_seq", 0)
        token = object()
        self._fine_token = token

        def work():
            try:
                out, vis = self._tile_pixels(plan)
            except Exception:
                return
            self._post(apply, out, vis)

        def apply(out, vis):
            if (getattr(self, "_fine_token", None) is not token or self._preview_pil is not plan["pil"]
                    or self.variations or self.compare_ab_mode or self.is_busy):
                return
            now = self._tile_plan(self._preview_pil, False, None)
            if now is None or any(abs(now[k] - plan[k]) > 0.5 for k in ("ix0", "iy0", "dw")) \
                    or now["live"] != plan["live"]:
                return
            self._fine_seq = seq
            try:
                self._apply_tile(plan, out, vis)
            except tk.TclError:
                pass
        threading.Thread(target=work, daemon=True).start()

    def _place_frame_mask(self, needed):
        """Bg-coloured bands around the frame hide the parts of an oversized tile."""
        cv = self.preview_canvas
        if not needed:
            cv.delete("vmask")
            return
        cw, ch = self._preview_box()
        vx0, vy0, vx1, vy1 = self._viewport()
        rects = ((-2, -2, cw + 2, vy0), (-2, vy1, cw + 2, ch + 2), (-2, vy0, vx0, vy1), (vx1, vy0, cw + 2, vy1))
        items = cv.find_withtag("vmask")
        if len(items) != 4:
            cv.delete("vmask")
            for r in rects:
                cv.create_rectangle(*r, fill=self.t["bg"], outline="", tags="vmask")
        else:
            for item, r in zip(items, rects):
                cv.coords(item, *r)
        cv.tag_raise("vmask", "img")

    def _pan_view(self):
        """Pan by moving the already-rendered tile when it still covers the frame."""
        pil = self._preview_pil
        tile = getattr(self, "_tile", None)
        if pil is None:
            return
        ix0, iy0, dw, dh, (x0, y0, x1, y1) = self._view_geom(pil)
        if tile and tile["pil"] is pil and abs(tile["dw"] - dw) < 0.5:
            sx0, sy0 = ix0 + tile["tx0"], iy0 + tile["ty0"]
            if sx0 <= x0 + 0.5 and sy0 <= y0 + 0.5 and sx0 + tile["w"] >= x1 - 0.5 and sy0 + tile["h"] >= y1 - 0.5:
                items = self.preview_canvas.find_withtag("img")
                if items:
                    self.preview_canvas.coords(items[0], sx0, sy0)
                    self._schedule_fine(220)
                    return
        self._view_frame(margin=160)

    def _view_frame(self, margin=None):
        """Coalesce motion into at most one quick frame per display refresh, then a quality pass."""
        if getattr(self, "_view_pending", False):
            return
        self._view_pending = True

        def run():
            self._view_pending = False
            if self.current_preview_source and not self.variations and not self.compare_ab_mode:
                self._submit_fast(margin)
            self._schedule_fine(220 if margin else 140)
        self.after(8, run)

    def _schedule_fine(self, ms=140):
        if self._zoom_job is not None:
            try:
                self.after_cancel(self._zoom_job)
            except Exception:
                pass
        self._zoom_job = self.after(ms, self._fine_async)

    def _maybe_sharpen(self, display_w):
        """Deep zoom: re-rasterise the vector source at the needed width in the background."""
        vec = getattr(self, "_current_vec", None)
        pil = self._preview_pil
        if not vec or pil is None or not os.path.exists(vec) or display_w <= pil.width * 1.08:
            return
        need = int(min(7680, (display_w * 1.25 + 511) // 512 * 512))
        if need <= pil.width or getattr(self, "_sharpening", None) == (vec, need):
            return
        self._sharpening = (vec, need)
        src = self.current_preview_source

        def work():
            tmp = os.path.join(self._tmpdir, f"sharp-{os.getpid()}-{need}.png")
            img = None
            try:
                rasterize(vec, tmp, need, timeout=120)
                img = Image.open(tmp).convert("RGB")
                os.remove(tmp)
            except Exception:
                img = None
            self._post(swap, img)

        def swap(img):
            self._sharpening = None
            if img is None or self.current_preview_source != src or self.variations:
                return
            if abs(img.width / img.height - pil.width / pil.height) > 0.01:
                return
            self._preview_pil = img
            self._log(f"[ZOOM] SVG → {img.width}×{img.height}")
            if not self.is_busy:
                self._fine_async()
        threading.Thread(target=work, daemon=True).start()

    def _draw_compare(self, cw, ch):
        cv = self.preview_canvas
        t = self.t
        half_w = max(64, (cw - 40) // 2)
        out = []
        for i, pil in enumerate((self._prev_preview_pil, self._preview_pil)):
            if pil is None:
                continue
            hw = half_w
            hh = int(hw * pil.height / pil.width)
            if hh > ch - 90:
                hh = ch - 90
                hw = int(hh * pil.width / pil.height)
            img = ImageTk.PhotoImage(_rounded(pil.resize((hw, hh), _LANCZOS), 14))
            out.append(img)
            x = cw * (0.25 if i == 0 else 0.75)
            cv.create_image(x, (ch - 56) / 2, image=img, tags="ab")
            cv.create_text(x, (ch - 56) / 2 - hh / 2 - 14, text="A" if i == 0 else "B", font=F(10, "bold"),
                           fill=t["muted"] if i == 0 else t["accent"], tags="ab")
        self._ab_refs = out

    def _draw_variations(self, cw, ch):
        cv = self.preview_canvas
        t = self.t
        n = len(self.variations)
        cols = 3 if n > 4 else (2 if n > 1 else 1)
        rows = (n + cols - 1) // cols
        gap = 18
        cell_w = (cw - gap * (cols - 1)) / cols
        cell_h = (ch - 70 - gap * (rows - 1)) / rows
        aspect = self.variations[0][1].width / max(1, self.variations[0][1].height)
        tw = int(min(cell_w, cell_h * aspect))
        th = int(tw / aspect)
        self._var_rects, self._var_imgs = [], []
        for i, (seed, img, _path, ov) in enumerate(self.variations):
            r, c = divmod(i, cols)
            x = c * (cell_w + gap) + (cell_w - tw) / 2
            y = r * (cell_h + gap) + (cell_h - th) / 2
            tkimg = ImageTk.PhotoImage(_rounded(img.resize((max(8, tw), max(8, th)), _LANCZOS), 14))
            self._var_imgs.append(tkimg)
            cv.create_image(x, y, image=tkimg, anchor="nw", tags="var")
            label = self._mutation_label(seed, ov, parent=(n == 9 and i == 4))
            lw = int(text_w(cv, label, F(9, "bold", "mono")) + 22)
            chip = rrect(lw, 26, 13, t["accent"] if (n == 9 and i == 4) else with_alpha(t["panel"], 0.9))
            self._var_imgs.append(chip)
            cv.create_image(x + 10, y + 10, image=chip, anchor="nw", tags="var")
            cv.create_text(x + 10 + lw / 2, y + 23, text=label,
                           fill=contrast_on(t["accent"]) if (n == 9 and i == 4) else t["fg"],
                           font=F(9, "bold", "mono"), tags="var")
            self._var_rects.append((x, y, x + tw, y + th))

    def _draw_empty_state(self, cw, ch):
        cv = self.preview_canvas
        t = self.t
        cx, cy = cw / 2, (ch - 56) / 2
        w, h = int(min(cw - 20, 760)), int(min(ch - 90, 430))
        frame = rrect(w, h, 24, with_alpha(t["panel"], 0.6), t["border"], 1.0)
        self._empty_refs = [frame]
        cv.create_image(cx, cy, image=frame, tags="empty")
        logo = rrect(76, 76, 24, t["accent"], grad=(mix(t["accent"], "#FFFFFF", 0.18), mix(t["accent"], "#000000", 0.12)),
                     shadow=14, shadow_alpha=0.3)
        self._empty_refs.append(logo)
        cv.create_image(cx, cy - 56, image=logo, tags="empty")
        cv.create_text(cx, cy - 56, text="◈", fill=contrast_on(t["accent"]), font=F(30, "bold"), tags="empty")
        cv.create_text(cx, cy + 22, text=tr("empty_title"), fill=t["fg"], font=F(18, "bold", "display"), tags="empty")
        cv.create_text(cx, cy + 54, text=tr("kbd_hint"), fill=t["muted"], font=F(9), tags="empty",
                       width=w - 60, justify="center")

    # ================================================================== preview: interaction
    def _set_preview(self, source, pil_img=None, fit=None, vec=None, grade=None):
        self._shown_key = None   # callers that know the recipe set it again
        self._render_grade = dict(grade) if grade else self._grade_now()
        self._live_grade = None
        self.after(50, self._update_live_grade)
        if vec is None and source and source.endswith(".png"):
            guess = source[:-4] + ".svg"
            vec = guess if os.path.exists(guess) else None
        elif vec is None and source and source.endswith(".svg"):
            vec = source
        self._current_vec = vec
        self._sharpening = None
        if self.current_preview_source and self.current_preview_source != source:
            self.previous_preview_source = self.current_preview_source
            self._prev_preview_pil = self._preview_pil
        self.current_preview_source = source
        self._preview_pil = pil_img
        self._fit_key = None
        self.zoom_level, self.pan_x, self.pan_y = 1.0, 0.0, 0.0
        old = self._shown_rgba if self._busy is None else self._busy.get("blur_rgba")
        new_rgba = None
        if fit is not None and pil_img is not None and fit[:2] == self._fit_size(*pil_img.size):
            new_rgba = fit[2]
        self._stop_busy_overlay(keep_bg=True)
        self._reveal(old, new_rgba)

    def _reveal(self, old_rgba, new_rgba):
        """Cross-fade from the blurred/previous picture to the new one. Frames are blended at
        a fixed count and turned into photos lazily, so each frame costs one small paste."""
        cv = self.preview_canvas
        cv.delete("img", "shadow", "corner", "vmask", "empty", "var", "ab", "busy")
        self._draw_image(rgba=new_rgba)
        self._draw_toolbar()
        new = self._shown_rgba
        if new is None:
            return
        if old_rgba is None or old_rgba.size != new.size:
            bg = Image.new("RGBA", new.size, (0, 0, 0, 0))
            old_rgba = bg
        frames = {}
        n = 9
        item = cv.find_withtag("img")
        if not item:
            return

        def step(e):
            k = min(n, int(round(e * n)))
            if k >= n:
                cv.itemconfigure(item[0], image=self._preview_photo)
                return
            img = frames.get(k)
            if img is None:
                img = ImageTk.PhotoImage(Image.blend(old_rgba, new, k / n))
                frames[k] = img
            self._fade_ref = img
            cv.itemconfigure(item[0], image=img)
        animate(self, "reveal", 420, step, ease=ease_in_out)

    def _load_preview_async(self, source, vec=None, grade=None):
        def work():
            try:
                img = self._decode_preview(source) if source.endswith(".png") else self._source_pil(source, None)
            except Exception:
                img = None
            self._post(lambda: self._set_preview(source, img, vec=vec, grade=grade))
        threading.Thread(target=work, daemon=True).start()

    def _exit_variations(self, redraw=True):
        if self.variations:
            self.variations = []
            self._var_rects = []
            if redraw:
                self._redraw_preview_canvas()

    def _pick_variation(self, idx):
        seed, img, path, ov = self.variations[idx]
        self.seed_var.set(str(seed))
        self._apply_overrides(ov)
        self.variations = []
        self._var_rects = []
        self._log(f"[VAR] seed #{seed}")
        self._shown_rgba = None
        g = getattr(self, "_var_grade", None)
        if g is not None and "hue_shift" in ov:
            g = dict(g, hue_shift=ov["hue_shift"])
        self._set_preview(path, img, grade=g)
        self._shown_key = self._base_key()
        if self._look_job is not None:      # the picked tile already shows these settings
            self.after_cancel(self._look_job)
            self._look_job = None
        self._add_history_thumb(self.selected_engine, self.selected_palette, seed, path, img,
                                vec=getattr(self, "_current_vec", None), grade=g)

    # ---- seed explorer / breeding grid
    _MUTATE_MOODS = ("neutral", "golden", "nocturne", "aurora", "teal-orange", "rose-dusk", "deep-sea", "ember")
    _MUTATE_SYMS = ("none", "none", "none", "mirror-x", "quad", "kaleido-6", "kaleido-8")

    def _breed(self, seed, fx):
        """Parent in the middle of a 3×3 grid; four new seeds and four mutations of the look around it."""
        rng = random.Random()
        kids = []
        for k in range(8):
            if k % 2 == 0:   # same look, new seed
                kids.append((rng.randint(100000, 999999), {}))
                continue
            ov = {}
            drive = float(fx.get("sim_drive", SIM_DRIVE_DEFAULT))
            ov["sim_drive"] = round(min(1.5, max(0.0, drive + rng.choice((-1, 1)) * rng.uniform(0.15, 0.45))), 2)
            if rng.random() < 0.5:
                ov["mood"] = rng.choice([m for m in self._MUTATE_MOODS if m != fx.get("mood")])
            if rng.random() < 0.35:
                ov["symmetry"] = rng.choice([s for s in self._MUTATE_SYMS if s != fx.get("symmetry")])
            if rng.random() < 0.4:
                ov["stroke_scale"] = round(min(2.5, max(0.4, float(fx.get("stroke_scale", 1.0))
                                                        * rng.uniform(0.7, 1.45))), 1)
            if rng.random() < 0.3:
                ov["hue_shift"] = float(rng.choice((-40, -25, 25, 40)))
            kids.append((seed, ov))
        return kids[:4] + [(seed, {})] + kids[4:]

    def _mutation_label(self, seed, ov, parent=False):
        if parent:
            return f"★ #{seed}"
        if not ov:
            return f"#{seed}"
        bits = [f"drive {ov['sim_drive']:.2f}"] if "sim_drive" in ov else []
        bits += [ov[k] for k in ("mood", "symmetry") if k in ov]
        if "stroke_scale" in ov:
            bits.append(f"{ov['stroke_scale']:.1f}×")
        if "hue_shift" in ov:
            bits.append(f"{ov['hue_shift']:+.0f}°")
        return " · ".join(bits)

    def _apply_overrides(self, ov):
        varmap = {"sim_drive": self.sim_drive_var, "mood": self.mood_var, "symmetry": self.sym_var,
                  "stroke_scale": self.stroke_scale_var, "hue_shift": self.grade_vars["hue_shift"]}
        for k, v in ov.items():
            if k in varmap:
                varmap[k].set(v)

    def _toggle_compare_ab(self):
        self.compare_ab_mode = not self.compare_ab_mode
        self._fine_token = None
        Clock.get(self).cancel("zoom")
        self._redraw_preview_canvas()

    def _set_zoom(self, z):
        cx, cy = self._image_center()
        self._zoom_to(z, (cx, cy), ms=300)

    def _zoom_to(self, target, anchor, ms=150):
        """Animated zoom that keeps the point under `anchor` fixed on screen."""
        pil = self._preview_pil
        if pil is None or not self.current_preview_source or self.variations:
            self.zoom_level = target
            self._redraw_preview_canvas()
            return
        target = max(1.0, min(4.0, target))
        self._zoom_target = target
        ix0, iy0, dw, dh, _vis = self._view_geom(pil)
        mx, my = anchor
        u, v = (mx - ix0) / dw, (my - iy0) / dh
        z0 = self.zoom_level
        vx0, vy0, vx1, vy1 = self._viewport()
        aw, ah = vx1 - vx0, vy1 - vy0
        s1 = min(aw / pil.width, ah / pil.height)

        def step(e):
            z = z0 + (target - z0) * e
            self.zoom_level = z
            ndw, ndh = pil.width * s1 * z, pil.height * s1 * z
            self.pan_x = mx - u * ndw + ndw / 2 - (vx0 + vx1) / 2
            self.pan_y = my - v * ndh + ndh / 2 - (vy0 + vy1) / 2
            self._submit_fast()

        def done():
            self._update_summary()
            self._draw_toolbar()
            self._schedule_fine(60)
        animate(self, "zoom", ms, step, ease=ease_out_cubic, done=done)

    def _on_preview_zoom(self, event):
        if not self.current_preview_source or self.is_busy or self.variations or self.compare_ab_mode:
            return
        factor = 1.2 if (event.num == 4 or getattr(event, "delta", 0) > 0) else 1 / 1.2
        base = getattr(self, "_zoom_target", self.zoom_level) if Clock.get(self).running("zoom") else self.zoom_level
        self._zoom_to(base * factor, (event.x, event.y), ms=160)

    def _on_pan_start(self, event):
        key, on = self._tb_key_at(event.x, event.y)
        if key:
            if on:
                self._tb_action(key)
            return
        if self._var_rects:
            for i, (x1, y1, x2, y2) in enumerate(self._var_rects):
                if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                    self._pick_variation(i)
                    return
            return
        self._drag_start = (event.x, event.y)

    def _on_pan_end(self, _event):
        if self._drag_start is not None:
            self._drag_start = None
            self._schedule_fine(60)

    def _on_pan_move(self, event):
        if self._drag_start and self.current_preview_source and not self.variations and not self.is_busy \
                and self.zoom_level > 1.0 and not self.compare_ab_mode:
            dx, dy = event.x - self._drag_start[0], event.y - self._drag_start[1]
            self.pan_x += dx
            self.pan_y += dy
            self._drag_start = (event.x, event.y)
            Clock.get(self).cancel("zoom")
            self._pan_view()

    def _on_preview_motion(self, event):
        key, on = self._tb_key_at(event.x, event.y)
        self._tb_hover(key if on else None)
        cv = self.preview_canvas
        cv.configure(cursor="hand2" if (key and on) else ("hand2" if self._var_rects else "fleur"))
        if not self._var_rects:
            return
        cv.delete("varhover")
        for x1, y1, x2, y2 in self._var_rects:
            if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                ring = rrect(int(x2 - x1) + 8, int(y2 - y1) + 8, 18, with_alpha(self.t["accent"], 0.0),
                             self.t["accent"], 2.5)
                self._varhover_ref = ring
                cv.create_image(x1 - 4, y1 - 4, image=ring, anchor="nw", tags="varhover")

    # ================================================================== render animation
    def _start_busy_overlay(self):
        """The current picture softens into a blur while a glass card with a progress ring spins."""
        if self.zoom_level != 1.0 and self.current_preview_source:
            Clock.get(self).cancel("zoom")
            self.zoom_level, self.pan_x, self.pan_y = 1.0, 0.0, 0.0
            self._redraw_preview_canvas()
        b = {"t0": time.perf_counter(), "frames": {}, "blur_rgba": None, "base": self._shown_rgba}
        if self._shown_rgba is not None:
            src = self._shown_rgba
            small = src.resize((max(8, src.width // 5), max(8, src.height // 5)), _BILINEAR)
            small = small.filter(ImageFilter.GaussianBlur(5))
            rgb = small.convert("RGB")
            rgb = ImageEnhance.Brightness(rgb).enhance(0.55 if self.ui_theme_name == "luna" else 0.88)
            rgb = ImageEnhance.Color(rgb).enhance(0.7)
            blurred = rgb.resize(src.size, _BILINEAR).convert("RGBA")
            blurred.putalpha(src.split()[3])
            b["blur_rgba"] = blurred
        self._busy = b
        self._progress_shown = 0.0
        self.preview_canvas.delete("empty", "var", "ab")
        if not getattr(self, "_busy_job", None):
            self._busy_tick()

    def _stop_busy_overlay(self, keep_bg=False):
        job = getattr(self, "_busy_job", None)
        if job:
            try:
                self.after_cancel(job)
            except Exception:
                pass
        self._busy_job = None
        self._busy = None
        cv = getattr(self, "preview_canvas", None)
        if cv is not None and cv.winfo_exists():
            cv.delete("busy")
            if not keep_bg:
                self._redraw_preview_canvas()
        self._fade_progress_out()

    def _fade_progress_out(self):
        start = self._progress_shown

        def step(e):
            self._progress_shown = start + (1.0 - start) * min(1.0, e * 2)
            try:
                self._draw_progress()
            except tk.TclError:
                pass

        def done():
            self._progress_shown = 0.0
            try:
                self.preview_canvas.delete("prog")
            except tk.TclError:
                pass
        animate(self, "progress", 500, step, done=done)

    def _busy_tick(self):
        b = self._busy
        cv = self.preview_canvas
        if b is None or not cv.winfo_exists():
            self._busy_job = None
            return
        t = self.t
        now = time.perf_counter()
        ta = now - b["t0"]
        cw, ch = self._preview_box()
        cx, cy = self._image_center()
        cv.delete("busy")
        # 1) blur the shown picture in over 450 ms (8 cached steps)
        if b["blur_rgba"] is not None:
            k = min(8, int(ease_out_cubic(min(1.0, ta / 0.45)) * 8))
            img = b["frames"].get(k)
            if img is None:
                img = ImageTk.PhotoImage(Image.blend(b["base"], b["blur_rgba"], k / 8))
                b["frames"][k] = img
            items = cv.find_withtag("img")
            if items:
                cv.itemconfigure(items[0], image=img)
            else:
                cv.create_image(cx, cy, image=img, tags="busy")
        # 2) glass card
        card = rrect(236, 214, 28, with_alpha(t["panel"], 0.90), with_alpha(t["border"], 0.9), 1.0, shadow=18,
                     shadow_alpha=0.35)
        b["card"] = card
        cv.create_image(cx, cy, image=card, tags="busy")
        # 3) progress ring (AA, regenerated per frame: ~1 ms at this size)
        self._progress_shown += (self._progress_val - self._progress_shown) * 0.12
        spin = (ta * 0.85) % 1.0
        arc_len = 0.18 + 0.12 * (0.5 + 0.5 * math_sin(ta * 2.6))
        ring = ring_pil(96, 6, 0.0, 0.0, t["accent"], track=mix(t["panel"], t["fg"], 0.10))
        arc = ring_pil(96, 6, spin, spin + arc_len, t["accent"])
        ring.alpha_composite(arc)
        if self._progress_shown > 0.01:
            ring.alpha_composite(ring_pil(96, 6, 0.0, self._progress_shown, t["ok"]))
        b["ring"] = ImageTk.PhotoImage(ring)
        ry = cy - 26
        cv.create_image(cx, ry, image=b["ring"], tags="busy")
        # orbiting particles
        for j, (rad, spd, d, col) in enumerate(((60, 1.3, 7, t["sci"]), (64, -0.9, 6, t["art"]), (56, 0.6, 5, t["d3"]))):
            ang = ta * spd * 2.0 + j * 2.1
            dot = circle(d, col)
            b[f"dot{j}"] = dot
            cv.create_image(cx + rad * math_cos(ang), ry + rad * math_sin(ang), image=dot, tags="busy")
        pct = f"{int(self._progress_shown * 100)}%" if self._progress_shown > 0.01 else "◈"
        cv.create_text(cx, ry, text=pct, fill=t["fg"], font=F(13, "bold"), tags="busy")
        cv.create_text(cx, cy + 50, text=self._status_text if b.get("live") else tr("status_rendering2"), fill=t["fg"], font=F(12, "bold"), tags="busy")
        mode, _g = sim_mode_for(self.selected_engine)
        cv.create_text(cx, cy + 72, text=f"{self.selected_engine}  ·  sim {mode or 'native'}  ·  "
                                         f"{now - self._busy_t0:4.1f}s",
                       fill=t["muted"], font=F(8, "normal", "mono"), tags="busy")
        # status dot breathes
        try:
            self.status_cv.itemconfigure(self._status_dot, fill=mix(t["accent"], t["bg"], 0.45 + 0.45 * math_sin(ta * 5)))
        except (tk.TclError, AttributeError):
            pass
        cv.tag_raise("toast")
        spent = (time.perf_counter() - now) * 1000
        self._busy_job = self.after(max(1, int(16 - spent)), self._busy_tick)


class _Done:
    """A finished-future stand-in for the thread fallback of the quick preview."""
    def __init__(self, value):
        self._value = value

    def result(self):
        return self._value


def run():
    app = Studio2026GUI()
    app.mainloop()
