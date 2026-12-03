import colorsys
from concurrent.futures import ThreadPoolExecutor
import json
import os
import random
import shutil
import subprocess
import threading
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, ttk

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

from . import i18n
from .i18n import tr, loc, CONFIG_DIR, STATE_FILE
from .palettes import (
    build_unified_palettes, build_custom_palette, SMART_PAIRINGS,
    CURATED_PRESETS, PALETTE_CATALOG
)
from .catalog import ENGINES_CATALOG
from .engines_3d_pro import get_all_renderers
from .postprocess import postprocess_svg_file, export_animated_html
from .system_io import (
    ensure_output_subdirs, resolve_output_suffix, split_panorama_png,
    install_systemd_diurnal_timer, remove_systemd_diurnal_timer,
    is_systemd_timer_active, set_linux_wallpaper, copy_png_to_clipboard
)
from .widgets import HoverTooltip, PillButton

class Studio2026GUI(tk.Tk):
    def __init__(self):
        self.ui_scale = 1.15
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
                if _saved_lang in i18n.LANG_CHOICES:
                    i18n.set_lang(_saved_lang)
        except Exception:
            pass

        self.title(tr("app_title"))
        self.geometry(f"{int(1680 * min(1.25, self.ui_scale))}x{int(1020 * min(1.25, self.ui_scale))}")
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
        self.chromatic_var = tk.BooleanVar(value=False)
        self.scanlines_var = tk.BooleanVar(value=False)
        self.vignette_var = tk.BooleanVar(value=False)
        self.clean_no_hud_var = tk.BooleanVar(value=False)
        self.keep_svg_var = tk.BooleanVar(value=True)
        self.cat_filter_var = tk.StringVar(value="ALL")
        self.search_var = tk.StringVar()
        self.lang_var = tk.StringVar(value=i18n.get_lang())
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
                "lang": i18n.get_lang(),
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
            "chromatic": self.chromatic_var.get(),
            "scanlines": self.scanlines_var.get(),
            "vignette": self.vignette_var.get(),
                "chromatic": self.chromatic_var.get(),
                "scanlines": self.scanlines_var.get(),
                "vignette": self.vignette_var.get(),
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
            self.chromatic_var.set(bool(st.get("chromatic", False)))
            self.scanlines_var.set(bool(st.get("scanlines", False)))
            self.vignette_var.set(bool(st.get("vignette", False)))
            self.clean_no_hud_var.set(bool(st.get("clean_no_hud", False)))
            self.keep_svg_var.set(bool(st.get("keep_svg", True)))
            self._select_engine(st.get("engine", "map"))
            self._select_palette(st.get("palette", "sol"))
            self._apply_language()
        except Exception:
            self._select_engine("map")
            self._select_palette("sol")

    def _set_language(self, lang: str):
        if lang not in i18n.LANG_CHOICES or lang == i18n.get_lang():
            return
        i18n.set_lang(lang)
        self.lang_var.set(lang)
        self._save_app_state()
        self._apply_language()

    def _apply_language(self):
        self.title(tr("app_title"))
        self.tagline_lbl.configure(text=tr("tagline"))

        for l_key, btn in self.lang_btns.items():
            is_active = (l_key == i18n.get_lang())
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
                t_lbl.configure(text=loc(title_field))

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
        for l_key in i18n.LANG_CHOICES:
            is_active = (l_key == i18n.get_lang())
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
            font=("Sans", max(11, int(11.5 * self.ui_scale)), "bold"),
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
                 insertbackground=self.c_fg, relief="flat", font=("Sans", max(9, int(9.5 * self.ui_scale))),
                 highlightbackground=self.c_border, highlightthickness=1,
                 ).pack(fill="x", padx=16, pady=(0, 6), ipady=int(7 * self.ui_scale))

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
        for col_i in range(4):
            sym_row.columnconfigure(col_i, weight=1, uniform="sym_grp")
        for idx_s, (s_val, s_key) in enumerate((("none", "sym_none"), ("mirror-x", "sym_mx"),
                                                ("mirror-y", "sym_my"), ("quad", "sym_quad"),
                                                ("kaleido-6", "sym_rosette"), ("kaleido-8", "sym_octa"),
                                                ("kaleido-12", "sym_k12"), ("spiral-4", "sym_spiral"),
                                                ("radial-echo", "sym_echo"), ("tile-2x2", "sym_tile"))):
            rb = tk.Radiobutton(sym_row, text=tr(s_key), variable=self.sym_var, value=s_val,
                                indicatoron=False, bg=self.c_panel, fg=self.c_fg,
                                selectcolor=self.c_accent, relief="flat",
                                font=("Sans", max(8, int(8.2 * self.ui_scale)), "bold"), padx=4, pady=4,
                                highlightthickness=1, highlightbackground=self.c_border, cursor="hand2")
            rb.grid(row=idx_s // 4, column=idx_s % 4, sticky="ew", padx=2, pady=2)
            self.sym_rbs[s_key] = rb

        self.mood_lbl = tk.Label(sym_card, text=tr("mood_label"), bg=self.c_card, fg=self.c_fg,
                                 font=("Sans", 8, "bold"), anchor="w")
        self.mood_lbl.pack(fill="x", pady=(0, 3))
        mood_row = tk.Frame(sym_card, bg=self.c_card)
        mood_row.pack(fill="x", pady=(0, 8))
        for col_i in range(4):
            mood_row.columnconfigure(col_i, weight=1, uniform="mood_grp")
        for idx_m, (m_val, m_key) in enumerate((("neutral", "mood_neutral"), ("golden", "mood_golden"),
                                                ("nocturne", "mood_nocturne"), ("aurora", "mood_aurora"),
                                                ("blueprint", "mood_blueprint"), ("cyber-bloom", "mood_cyber"),
                                                ("solar-flare", "mood_solar"), ("crt-amber", "mood_crt"))):
            rb = tk.Radiobutton(mood_row, text=tr(m_key), variable=self.mood_var, value=m_val,
                                indicatoron=False, bg=self.c_panel, fg=self.c_fg,
                                selectcolor=self.c_sci, relief="flat",
                                font=("Sans", max(8, int(8.2 * self.ui_scale)), "bold"), padx=4, pady=4,
                                highlightthickness=1, highlightbackground=self.c_border, cursor="hand2")
            rb.grid(row=idx_m // 4, column=idx_m % 4, sticky="ew", padx=2, pady=2)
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
            (self.chromatic_var, "opt_chromatic", self.c_fg),
            (self.scanlines_var, "opt_scanlines", self.c_fg),
            (self.vignette_var, "opt_vignette", self.c_fg),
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
                 insertbackground=self.c_fg, relief="flat", font=("Sans", max(9, int(9.5 * self.ui_scale))),
                 highlightbackground=self.c_border, highlightthickness=1,
                 ).pack(side="left", fill="x", expand=True, ipady=int(7 * self.ui_scale))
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
            "lang": i18n.get_lang(),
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
            title_txt = loc(title_field)
            desc_txt = loc(desc_field)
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
                                font=("Sans", max(10, int(10.5 * self.ui_scale))), cursor="hand2")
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
                self.eng_detail_title.configure(text=f"[{cat.strip()}] {key.upper()} \u2014 {loc(title_field)}")
                self.eng_detail_desc.configure(text=loc(desc_field))
                break
        self._refresh_engine_list()
        self._update_summary()

    def _build_palette_list(self):
        for entry in PALETTE_CATALOG:
            key, cat, title_field, desc_field = entry
            title_txt = loc(title_field)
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
                             font=("Sans", max(9, int(9.5 * self.ui_scale))), anchor="w")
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
                self.pal_detail_title.configure(text=f"[{cat}] {loc(title_field)}")
                self.pal_detail_desc.configure(text=loc(desc_field))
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
                    symmetry=opts["symmetry"], mood=opts["mood"],
                    chromatic=self.chromatic_var.get(),
                    scanlines=self.scanlines_var.get(),
                    vignette=self.vignette_var.get(),
                )
            except Exception as exc:
                self.after(0, self._log, f"[ERR] Render {base_name}: {exc}")
                return (None, None, None)

            out_html = None
            if opts["export_html"]:
                try:
                    export_animated_html(svg_path, html_path,
                                         f"{mode_type.upper()} // {name.upper()}",
                                         palette, speed_mult=opts["html_speed"],
                                         solar_cycle=opts["solar_cycle"], show_clock=opts["show_clock"],
                                         subtitle=f"seed {seed} // {tw}x{th}")
                    out_html = html_path
                    if not draft_mode:
                        self.after(0, self._log, tr("log_html", name=base_name))
                except Exception as exc:
                    self.after(0, self._log, f"[ERR] HTML {base_name}: {type(exc).__name__}: {exc}")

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
                                            fill="#6E809E", font=("Sans", max(10, int(10.5 * self.ui_scale))))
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

