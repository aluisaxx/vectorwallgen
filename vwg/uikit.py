"""VectorWallGen UI kit: anti-aliased, canvas-drawn controls driven by one animation clock.

Stock Tk draws shapes without anti-aliasing and animates by redrawing whole widgets, which is
what made the old interface look dated and stutter. Here every rounded shape is rendered once
by Pillow at 3x and downsampled (smooth edges, real alpha), cached, and placed on a canvas.
Animations only move or swap existing canvas items (``coords`` / ``itemconfig``), never rebuild
them, and every animation in the app shares a single 60 fps clock.
"""

import math
import time
import tkinter as tk
import tkinter.font as tkfont
from collections import OrderedDict

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageTk

from . import theme as _theme

_SS = 3  # supersampling factor for shapes

# ----------------------------------------------------------------------------- colour helpers


def hex_rgb(c):
    c = c.lstrip("#")
    if len(c) == 8:
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4, 6))
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def mix(c1, c2, t):
    """Blend two #RRGGBB colours."""
    t = max(0.0, min(1.0, t))
    a, b = hex_rgb(c1), hex_rgb(c2)
    return "#%02X%02X%02X" % tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def with_alpha(c, a):
    r, g, b, _ = hex_rgb(c)
    return "#%02X%02X%02X%02X" % (r, g, b, int(max(0, min(1, a)) * 255))


def contrast_on(c):
    r, g, b, _ = hex_rgb(c)
    return "#0B0F17" if (0.299 * r + 0.587 * g + 0.114 * b) / 255 > 0.58 else "#FFFFFF"


# ----------------------------------------------------------------------------- easing

def ease_out_cubic(t):
    return 1 - (1 - t) ** 3


def ease_out_quint(t):
    return 1 - (1 - t) ** 5


def ease_in_out(t):
    return 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, t)))


def ease_out_back(t, s=1.4):
    t -= 1
    return t * t * ((s + 1) * t + s) + 1


# ----------------------------------------------------------------------------- fonts

_FONTS = {"ui": "Sans", "display": "Sans", "mono": "Monospace"}


def init_fonts(root):
    """Pick the most modern installed families (Inter / JetBrains Mono when available)."""
    try:
        fams = set(tkfont.families(root))
    except tk.TclError:
        return _FONTS

    def first(cands, default):
        for c in cands:
            if c in fams:
                return c
        return default
    _FONTS["ui"] = first(("Inter", "Inter Variable", "SF Pro Text", "Cantarell", "Noto Sans", "Ubuntu",
                          "Roboto", "Segoe UI", "DejaVu Sans"), "Sans")
    _FONTS["display"] = first(("Inter Display", "Inter", "SF Pro Display", "Cantarell", "Noto Sans",
                               "Ubuntu", "Roboto", "DejaVu Sans"), _FONTS["ui"])
    _FONTS["mono"] = first(("JetBrains Mono", "Fira Code", "Cascadia Code", "Source Code Pro",
                            "Noto Sans Mono", "DejaVu Sans Mono"), "Monospace")
    return _FONTS


def F(size, weight="normal", kind="ui"):
    return (_FONTS[kind], size, weight)


_MEASURE = {}


def text_w(widget, text, font):
    f = _MEASURE.get(font)
    if f is None:
        try:
            f = tkfont.Font(root=widget, font=font)
        except tk.TclError:
            return len(text) * 7
        _MEASURE[font] = f
    return f.measure(text)


_ELL = {}


def _ellipsize(widget, text, font, room):
    """Trim text with an ellipsis so it fits in room pixels (cached)."""
    key = (text, font, int(room))
    hit = _ELL.get(key)
    if hit is not None:
        return hit
    out = text
    if text_w(widget, text, font) > room:
        lo, hi = 0, len(text)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if text_w(widget, text[:mid].rstrip() + "\u2026", font) <= room:
                lo = mid
            else:
                hi = mid - 1
        out = text[:lo].rstrip() + "\u2026"
    if len(_ELL) > 4000:
        _ELL.clear()
    _ELL[key] = out
    return out


# ----------------------------------------------------------------------------- animation clock

class Clock:
    """One after()-loop for every animation in the app (keyed, so a new animation on the same
    key replaces the old one instead of fighting it)."""

    _inst = None

    def __init__(self, root):
        self.root = root
        self.anims = OrderedDict()
        self.job = None

    @classmethod
    def get(cls, widget=None):
        if cls._inst is None or not _alive(cls._inst.root):
            cls._inst = Clock(widget.winfo_toplevel() if widget is not None else tk._default_root)
        return cls._inst

    def animate(self, key, ms, step, ease=ease_out_cubic, done=None):
        self.anims.pop(key, None)
        self.anims[key] = [time.perf_counter(), max(1.0, ms) / 1000.0, step, ease, done]
        try:
            step(ease(0.0))
        except tk.TclError:
            self.anims.pop(key, None)
            return
        if self.job is None:
            self.job = self.root.after(15, self._tick)

    def cancel(self, key):
        self.anims.pop(key, None)

    def running(self, key):
        return key in self.anims

    def _tick(self):
        self.job = None
        now = time.perf_counter()
        finished = []
        for key, (t0, dur, step, ease, done) in list(self.anims.items()):
            t = min(1.0, (now - t0) / dur)
            try:
                step(ease(t))
            except tk.TclError:
                finished.append((key, None))
                continue
            if t >= 1.0:
                finished.append((key, done))
        for key, done in finished:
            if self.anims.get(key) is not None and self.anims[key][4] is done:
                self.anims.pop(key, None)
            if done:
                try:
                    done()
                except tk.TclError:
                    pass
        if self.anims:
            # aim for the next 60 Hz slot rather than a fixed delay so frames stay evenly spaced
            spent = (time.perf_counter() - now) * 1000
            self.job = self.root.after(max(1, int(16 - spent)), self._tick)


def _alive(w):
    try:
        return bool(w.winfo_exists())
    except tk.TclError:
        return False


def animate(widget, key, ms, step, ease=ease_out_cubic, done=None):
    Clock.get(widget).animate(key, ms, step, ease, done)


# ----------------------------------------------------------------------------- sprites

_CACHE = OrderedDict()
_CACHE_MAX = 900


def _cached(key, build):
    img = _CACHE.get(key)
    if img is not None:
        _CACHE.move_to_end(key)
        return img
    img = build()
    _CACHE[key] = img
    if len(_CACHE) > _CACHE_MAX:
        _CACHE.popitem(last=False)
    return img


def clear_sprite_cache():
    _CACHE.clear()


def rrect_pil(w, h, r, fill, outline=None, width=1.0, shadow=0, shadow_alpha=0.35, grad=None):
    """Anti-aliased rounded rectangle as an RGBA PIL image (optionally with a soft drop shadow
    and a vertical gradient fill grad=(top, bottom))."""
    pad = int(shadow * 2.2)
    W, H = int(w) + pad * 2, int(h) + pad * 2
    big = Image.new("RGBA", (W * _SS, H * _SS), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((pad, pad + shadow * 0.35, pad + w - 1, pad + h - 1 + shadow * 0.35),
                                             r, fill=(0, 0, 0, int(255 * shadow_alpha)))
        sh = sh.filter(ImageFilter.GaussianBlur(shadow * 0.75)).resize((W * _SS, H * _SS), Image.BILINEAR)
        big.alpha_composite(sh)
    box = (pad * _SS, pad * _SS, (pad + w) * _SS - 1, (pad + h) * _SS - 1)
    shape = Image.new("L", big.size, 0)
    ImageDraw.Draw(shape).rounded_rectangle(box, r * _SS, fill=255)
    if grad:
        top, bot = hex_rgb(grad[0]), hex_rgb(grad[1])
        g = Image.new("RGBA", (1, 256))
        for i in range(256):
            t = i / 255
            g.putpixel((0, i), tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(4)))
        fill_img = g.resize((big.width, (box[3] - box[1]) + 1), Image.BILINEAR)
        layer = Image.new("RGBA", big.size, (0, 0, 0, 0))
        layer.paste(fill_img, (0, box[1]))
    else:
        layer = Image.new("RGBA", big.size, hex_rgb(fill))
    layer.putalpha(ImageChops.multiply(shape, layer.split()[3]))
    big.alpha_composite(layer)
    if outline:
        ow = max(1, int(round(width * _SS)))
        o = Image.new("RGBA", big.size, (0, 0, 0, 0))
        ImageDraw.Draw(o).rounded_rectangle(box, r * _SS, outline=hex_rgb(outline), width=ow)
        big.alpha_composite(o)
    return big.resize((W, H), Image.LANCZOS)


def rrect(w, h, r, fill, outline=None, width=1.0, shadow=0, shadow_alpha=0.35, grad=None):
    key = ("rr", int(w), int(h), r, fill, outline, width, shadow, shadow_alpha, grad)
    return _cached(key, lambda: ImageTk.PhotoImage(
        rrect_pil(int(w), int(h), r, fill, outline, width, shadow, shadow_alpha, grad)))


def circle(d, fill, outline=None, width=1.0, shadow=0):
    return rrect(d, d, d / 2, fill, outline, width, shadow)


def ring_pil(d, width, frac0, frac1, color, track=None, glow=False):
    """Anti-aliased arc (fractions of a turn, clockwise from 12 o'clock)."""
    S = d * _SS
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    pad = width * _SS / 2 + 1
    box = (pad, pad, S - pad, S - pad)
    if track:
        dr.ellipse(box, outline=hex_rgb(track), width=int(width * _SS))
    if frac1 > frac0:
        dr.arc(box, -90 + 360 * frac0, -90 + 360 * frac1, fill=hex_rgb(color), width=int(width * _SS))
    return im.resize((d, d), Image.LANCZOS)


def corner_mask(r, inside, outside):
    """Quarter-circle corner tiles that round off a solid Frame placed on a solid background."""
    key = ("corner", r, inside, outside)

    def build():
        big = Image.new("RGBA", (r * 2 * _SS, r * 2 * _SS), hex_rgb(outside))
        ImageDraw.Draw(big).ellipse((0, 0, r * 2 * _SS - 1, r * 2 * _SS - 1), fill=hex_rgb(inside))
        full = big.resize((r * 2, r * 2), Image.LANCZOS)
        return [ImageTk.PhotoImage(full.crop(b)) for b in
                ((0, 0, r, r), (r, 0, 2 * r, r), (0, r, r, 2 * r), (r, r, 2 * r, 2 * r))]
    return _cached(key, build)


# ----------------------------------------------------------------------------- base widget

class CanvasWidget(tk.Canvas):
    """Canvas that sits seamlessly on its parent's background colour."""

    def __init__(self, parent, width, height, **kw):
        bg = kw.pop("bg", None) or _bg_of(parent)
        super().__init__(parent, width=width, height=height, bg=bg, highlightthickness=0, bd=0, **kw)
        self._bgc = bg


def _bg_of(w):
    try:
        return w.cget("bg")
    except tk.TclError:
        return _theme.CURRENT["panel"]


class _VarMixin:
    def _bind_var(self, var, cb):
        self._var = var
        self._trace = var.trace_add("write", lambda *_a: self._safe(cb))
        self.bind("<Destroy>", self._drop_var_trace, add="+")

    def _safe(self, cb):
        try:
            cb()
        except tk.TclError:
            self._drop_var_trace()

    def _drop_var_trace(self, _e=None):
        if getattr(self, "_trace", None):
            try:
                self._var.trace_remove("write", self._trace)
            except Exception:
                pass
            self._trace = None


# ----------------------------------------------------------------------------- Button

class Button(CanvasWidget):
    """Pill button. variants: primary (accent gradient), tonal, ghost, outline.

    Hover/press only swap cached sprites, so they cost nothing per frame."""

    def __init__(self, parent, text="", command=None, variant="tonal", icon=None, height=34,
                 width=None, radius=None, font=None, accent=None, fg=None, flex=False, tip=None):
        self._text, self._icon, self._cmd = text, icon, command
        self._variant, self._h, self._accent, self._fg_over = variant, height, accent, fg
        self._r = radius if radius is not None else height / 2
        self._font = font or F(10, "bold" if variant == "primary" else "normal")
        self._flex = flex
        self._state = "normal"
        self._hover = 0.0
        self._pressed = False
        w = width or self._natural_width()
        super().__init__(parent, w, height, cursor="hand2")
        self._img = self.create_image(0, 0, anchor="nw")
        self._lbl = self.create_text(0, 0, text="", font=self._font)
        self.bind("<Configure>", lambda _e: self._draw())
        self.bind("<Enter>", lambda _e: self._hover_to(1.0))
        self.bind("<Leave>", lambda _e: self._hover_to(0.0))
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<ButtonRelease-1>", self._release)
        if tip:
            Tooltip(self, tip)
        self._draw()

    def _natural_width(self):
        label = (self._icon + "  " if self._icon and self._text else (self._icon or "")) + self._text
        return int(text_w(tk._default_root, label, self._font) + self._h * 0.9 + 6)

    def _colors(self):
        t = _theme.CURRENT
        acc = self._accent or t["accent"]
        v = self._variant
        if v == "primary":
            base = acc
            return base, mix(base, "#FFFFFF", 0.14), None, (self._fg_over or contrast_on(base))
        if v == "ghost":
            return t["panel"], t["card_hover"], None, (self._fg_over or t["fg"])
        if v == "outline":
            return t["panel"], t["card"], t["border"], (self._fg_over or t["fg"])
        return t["card"], t["card_hover"], None, (self._fg_over or t["fg"])

    def _draw(self):
        if not _alive(self):
            return
        t = _theme.CURRENT
        w = max(10, self.winfo_width() if self.winfo_width() > 1 else int(self.cget("width")))
        h = self._h
        base, hov, border, fg = self._colors()
        k = round(self._hover * 4) / 4          # 5 cached hover steps
        fill = mix(base, hov, k)
        if self._pressed:
            fill = mix(fill, fg, 0.10)
        if self._state != "normal":
            fill, fg = (t["card"] if self._variant != "ghost" else t["panel"]), t["disabled"]
            border = None
        grad = None
        if self._variant == "primary" and self._state == "normal":
            grad = (mix(fill, "#FFFFFF", 0.10), mix(fill, "#000000", 0.06))
        inset = 1 if self._pressed else 0
        img = rrect(w - inset * 2, h - inset * 2, self._r - inset, fill, border, 1.0, grad=grad)
        self.itemconfigure(self._img, image=img)
        self.coords(self._img, inset, inset)
        label = (self._icon + "  " if self._icon and self._text else (self._icon or "")) + self._text
        self.itemconfigure(self._lbl, text=label, fill=fg, font=self._font)
        self.coords(self._lbl, w / 2, h / 2 + inset)
        self._img_ref = img

    def _hover_to(self, target):
        if self._state != "normal":
            return
        start = self._hover

        def step(e):
            self._hover = start + (target - start) * e
            self._draw()
        animate(self, ("btn", id(self)), 140, step)

    def _press(self, _e):
        if self._state == "normal":
            self._pressed = True
            self._draw()

    def _release(self, e):
        was = self._pressed
        self._pressed = False
        self._draw()
        if was and self._state == "normal" and 0 <= e.x <= self.winfo_width() and 0 <= e.y <= self._h:
            if self._cmd:
                self._cmd()

    def set_text(self, text, icon=None):
        self._text = text
        if icon is not None:
            self._icon = icon
        if not self._flex:
            self.configure(width=self._natural_width())
        self._draw()

    def set_state(self, state):
        self._state = state
        self.configure(cursor="hand2" if state == "normal" else "arrow")
        if state != "normal":
            self._hover = 0.0
        self._draw()

    def set_variant(self, variant, accent=None):
        self._variant = variant
        if accent:
            self._accent = accent
        self._draw()

    def pulse(self):
        """Short glow to confirm an action that became available."""
        def step(e):
            self._hover = 1.0 - e
            self._draw()
        animate(self, ("btn", id(self)), 700, step, ease=ease_in_out)


# ----------------------------------------------------------------------------- Segmented

class Segmented(CanvasWidget, _VarMixin):
    """Segmented control with a selection pill that glides between options."""

    def __init__(self, parent, options, variable, command=None, height=32, font=None, accent=None,
                 pad=3, equal=True, width=None, compact=False):
        self._opts = list(options)          # [(value, label)]
        self._h, self._pad, self._accent, self._equal = height, pad, accent, equal
        self._font = font or F(9, "bold")
        self._cmd = command
        self._compact = compact
        natural = self._natural()
        super().__init__(parent, width or natural, height, cursor="hand2")
        self._bg_item = self.create_image(0, 0, anchor="nw")
        self._sel_item = self.create_image(0, 0, anchor="nw")
        self._hov_item = self.create_image(0, 0, anchor="nw", state="hidden")
        self._labels = [self.create_text(0, 0, text=lbl, font=self._font) for _, lbl in self._opts]
        self._sel_x = None
        self._hover_i = None
        self._bind_var(variable, self._sync)
        self.bind("<Configure>", lambda _e: self._layout(animate_sel=False))
        self.bind("<Motion>", self._motion)
        self.bind("<Leave>", lambda _e: self._set_hover(None))
        self.bind("<ButtonRelease-1>", self._click)
        self._layout(animate_sel=False)

    def _natural(self):
        ws = [text_w(tk._default_root, lbl, self._font) + 22 for _, lbl in self._opts]
        return int((max(ws) * len(ws) if self._equal else sum(ws)) + self._pad * 2)

    def _cells(self):
        w = max(20, self.winfo_width() if self.winfo_width() > 1 else int(self.cget("width")))
        inner = w - self._pad * 2
        if self._equal:
            cw = inner / len(self._opts)
            return [(self._pad + i * cw, cw) for i in range(len(self._opts))]
        ws = [text_w(self, lbl, self._font) + 22 for _, lbl in self._opts]
        scale = inner / sum(ws)
        out, x = [], self._pad
        for wv in ws:
            out.append((x, wv * scale))
            x += wv * scale
        return out

    def _index(self):
        v = str(self._var.get())
        for i, (val, _) in enumerate(self._opts):
            if str(val) == v:
                return i
        return None

    def _layout(self, animate_sel=True):
        if not _alive(self):
            return
        t = _theme.CURRENT
        w = max(20, self.winfo_width() if self.winfo_width() > 1 else int(self.cget("width")))
        bgimg = rrect(w, self._h, self._h / 2 if not self._compact else 9, t["track"], t["border"], 1.0)
        self.itemconfigure(self._bg_item, image=bgimg)
        self._refs = [bgimg]
        cells = self._cells()
        for i, (x, cw) in enumerate(cells):
            self.coords(self._labels[i], x + cw / 2, self._h / 2)
        self._sync(animate_sel)

    def _sync(self, animate_sel=True):
        t = _theme.CURRENT
        acc = self._accent or t["accent"]
        idx = self._index()
        cells = self._cells()
        for i, item in enumerate(self._labels):
            self.itemconfigure(item, fill=contrast_on(acc) if i == idx else t["muted"])
        if idx is None:
            self.itemconfigure(self._sel_item, state="hidden")
            return
        x, cw = cells[idx]
        ih = self._h - self._pad * 2
        img = rrect(cw, ih, ih / 2 if not self._compact else 7, acc,
                    grad=(mix(acc, "#FFFFFF", 0.08), mix(acc, "#000000", 0.05)))
        self._sel_ref = img
        self.itemconfigure(self._sel_item, image=img, state="normal")
        target = x
        if self._sel_x is None or not animate_sel:
            self._sel_x = target
            self.coords(self._sel_item, target, self._pad)
            return
        start = self._sel_x

        def step(e):
            self._sel_x = start + (target - start) * e
            self.coords(self._sel_item, self._sel_x, self._pad)
        animate(self, ("seg", id(self)), 240, step, ease=ease_out_quint)

    def _hit(self, x):
        for i, (cx, cw) in enumerate(self._cells()):
            if cx <= x <= cx + cw:
                return i
        return None

    def _motion(self, e):
        self._set_hover(self._hit(e.x))

    def _set_hover(self, i):
        if i == self._hover_i:
            return
        self._hover_i = i
        t = _theme.CURRENT
        if i is None or i == self._index():
            self.itemconfigure(self._hov_item, state="hidden")
            return
        x, cw = self._cells()[i]
        ih = self._h - self._pad * 2
        img = rrect(cw, ih, ih / 2 if not self._compact else 7, t["card_hover"])
        self._hov_ref = img
        self.itemconfigure(self._hov_item, image=img, state="normal")
        self.coords(self._hov_item, x, self._pad)
        self.tag_lower(self._hov_item, self._sel_item)

    def _click(self, e):
        i = self._hit(e.x)
        if i is None:
            return
        self._var.set(self._opts[i][0])
        self.itemconfigure(self._hov_item, state="hidden")
        if self._cmd:
            self._cmd()

    def set_labels(self, labels):
        for i, lbl in enumerate(labels):
            self._opts[i] = (self._opts[i][0], lbl)
            self.itemconfigure(self._labels[i], text=lbl)
        self._layout(animate_sel=False)


# ----------------------------------------------------------------------------- ChipGrid

class ChipGrid(CanvasWidget, _VarMixin):
    """Grid of choice chips sharing one gliding selection pill (symmetry, mood, resolution...)."""

    def __init__(self, parent, options, variable, cols=4, command=None, chip_h=30, gap=6, font=None,
                 accent=None, width=420):
        self._opts = list(options)
        self._cols, self._ch, self._gap = cols, chip_h, gap
        self._font = font or F(9)
        self._accent = accent
        self._cmd = command
        rows = (len(self._opts) + cols - 1) // cols
        super().__init__(parent, width, rows * chip_h + (rows - 1) * gap, cursor="hand2")
        self._chips = [self.create_image(0, 0, anchor="nw") for _ in self._opts]
        self._sel = self.create_image(0, 0, anchor="nw", state="hidden")
        self._labels = [self.create_text(0, 0, text=lbl, font=self._font) for _, lbl in self._opts]
        self._sel_pos = None
        self._hover_i = None
        self._bind_var(variable, self._sync)
        self.bind("<Configure>", lambda _e: self._layout())
        self.bind("<Motion>", lambda e: self._set_hover(self._hit(e.x, e.y)))
        self.bind("<Leave>", lambda _e: self._set_hover(None))
        self.bind("<ButtonRelease-1>", self._click)
        self._layout()

    def _geom(self):
        w = max(40, self.winfo_width() if self.winfo_width() > 1 else int(self.cget("width")))
        cw = (w - self._gap * (self._cols - 1)) / self._cols
        return cw

    def _cell(self, i):
        cw = self._geom()
        r, c = divmod(i, self._cols)
        return c * (cw + self._gap), r * (self._ch + self._gap), cw

    def _layout(self):
        if not _alive(self):
            return
        t = _theme.CURRENT
        cw = self._geom()
        img = rrect(cw, self._ch, 9, t["card"], t["border"], 1.0)
        self._refs = [img]
        for i, item in enumerate(self._chips):
            x, y, _ = self._cell(i)
            self.itemconfigure(item, image=img)
            self.coords(item, x, y)
            self.coords(self._labels[i], x + cw / 2, y + self._ch / 2)
        self.tag_raise(self._sel)
        for lbl in self._labels:
            self.tag_raise(lbl)
        self._sel_pos = None
        self._sync()

    def _index(self):
        v = str(self._var.get())
        for i, (val, _) in enumerate(self._opts):
            if str(val) == v:
                return i
        return None

    def _sync(self):
        t = _theme.CURRENT
        acc = self._accent or t["accent"]
        idx = self._index()
        for i, item in enumerate(self._labels):
            self.itemconfigure(item, fill=contrast_on(acc) if i == idx else t["fg"])
        if idx is None:
            self.itemconfigure(self._sel, state="hidden")
            return
        x, y, cw = self._cell(idx)
        img = rrect(cw, self._ch, 9, acc, grad=(mix(acc, "#FFFFFF", 0.08), mix(acc, "#000000", 0.05)))
        self._sel_ref = img
        self.itemconfigure(self._sel, image=img, state="normal")
        if self._sel_pos is None:
            self._sel_pos = (x, y)
            self.coords(self._sel, x, y)
            return
        sx, sy = self._sel_pos

        def step(e):
            self._sel_pos = (sx + (x - sx) * e, sy + (y - sy) * e)
            self.coords(self._sel, *self._sel_pos)
        animate(self, ("grid", id(self)), 260, step, ease=ease_out_quint)

    def _hit(self, x, y):
        for i in range(len(self._opts)):
            cx, cy, cw = self._cell(i)
            if cx <= x <= cx + cw and cy <= y <= cy + self._ch:
                return i
        return None

    def _set_hover(self, i):
        if i == self._hover_i:
            return
        t = _theme.CURRENT
        cw = self._geom()
        if self._hover_i is not None and self._hover_i < len(self._chips):
            self.itemconfigure(self._chips[self._hover_i], image=self._refs[0])
        self._hover_i = i
        if i is not None:
            img = rrect(cw, self._ch, 9, t["card_hover"], mix(t["border"], t["fg"], 0.25), 1.0)
            self._hov_ref = img
            self.itemconfigure(self._chips[i], image=img)

    def _click(self, e):
        i = self._hit(e.x, e.y)
        if i is not None:
            self._var.set(self._opts[i][0])
            if self._cmd:
                self._cmd()

    def set_labels(self, labels):
        for i, lbl in enumerate(labels):
            self._opts[i] = (self._opts[i][0], lbl)
            self.itemconfigure(self._labels[i], text=lbl)


# ----------------------------------------------------------------------------- Toggle

class Toggle(CanvasWidget, _VarMixin):
    """Switch with label; the knob glides with a little overshoot."""

    def __init__(self, parent, text, variable, command=None, font=None, fg=None, width=None, height=30):
        self._text, self._cmd, self._fg = text, command, fg
        self._font = font or F(10)
        self._h = height
        super().__init__(parent, width or int(54 + text_w(tk._default_root, text, self._font)), height,
                         cursor="hand2")
        self._track = self.create_image(0, (height - 22) / 2, anchor="nw")
        self._knob = self.create_image(0, 0, anchor="center")
        self._lbl = self.create_text(50, height / 2, anchor="w", text=text, font=self._font)
        self._t = 1.0 if variable.get() else 0.0
        self._bind_var(variable, self._sync)
        self.bind("<ButtonRelease-1>", self._click)
        self.bind("<Enter>", lambda _e: self._paint(hover=True))
        self.bind("<Leave>", lambda _e: self._paint(hover=False))
        self._paint()

    def _paint(self, hover=False):
        t = _theme.CURRENT
        k = round(self._t * 6) / 6
        col = mix(mix(t["track"], t["card_hover"], 0.6 if hover else 0.0), t["accent"], k)
        tr = rrect(40, 22, 11, col, mix(t["border"], t["accent"], k), 1.0)
        kn = circle(16, "#FFFFFF" if k > 0.5 or _theme.CURRENT["name"] == "SOL" else mix(t["muted"], "#FFFFFF", 0.35),
                    shadow=2)
        self._refs = (tr, kn)
        self.itemconfigure(self._track, image=tr)
        self.coords(self._knob, 11 + 18 * self._t + 1, self._h / 2)
        self.itemconfigure(self._knob, image=kn)
        self.itemconfigure(self._lbl, fill=self._fg or t["fg"], text=self._text, font=self._font)

    def _sync(self):
        target = 1.0 if self._var.get() else 0.0
        start = self._t

        def step(e):
            self._t = start + (target - start) * e
            self._paint()
        animate(self, ("tog", id(self)), 260, step, ease=lambda x: min(1.0, ease_out_back(x, 1.2)))

    def _click(self, _e):
        self._var.set(not bool(self._var.get()))
        if self._cmd:
            self._cmd()

    def set_text(self, text):
        self._text = text
        self.configure(width=int(54 + text_w(self, text, self._font)))
        self._paint()


# ----------------------------------------------------------------------------- Slider

class Slider(CanvasWidget, _VarMixin):
    """Slider with an anti-aliased track, a filled range (from zero for bipolar ranges) and a
    knob that grows while hovered. Arrow keys nudge, double-click resets (if reset given)."""

    def __init__(self, parent, variable, lo, hi, step=0.01, command=None, accent=None, height=26,
                 width=180, reset=None):
        self._lo, self._hi, self._step, self._cmd = float(lo), float(hi), float(step), command
        self._accent, self._h, self._reset = accent, height, reset
        super().__init__(parent, width, height, cursor="hand2", takefocus=1)
        self._track = self.create_image(0, height / 2, anchor="w")
        self._fill = self.create_image(0, height / 2, anchor="w")
        self._knob = self.create_image(0, height / 2, anchor="center")
        self._grow = 0.0
        self._drag = False
        self._bind_var(variable, self._paint)
        self.bind("<Configure>", lambda _e: self._paint())
        self.bind("<Enter>", lambda _e: self._hover(1.0))
        self.bind("<Leave>", lambda _e: (not self._drag) and self._hover(0.0))
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<B1-Motion>", self._move)
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<Left>", lambda _e: self._nudge(-1))
        self.bind("<Right>", lambda _e: self._nudge(1))
        if reset is not None:
            self.bind("<Double-Button-1>", lambda _e: self._set(reset))
        self._paint()

    def _span(self):
        w = max(40, self.winfo_width() if self.winfo_width() > 1 else int(self.cget("width")))
        return 10, w - 10

    def _val(self):
        try:
            return float(self._var.get())
        except (tk.TclError, ValueError):
            return self._lo

    def _paint(self):
        if not _alive(self):
            return
        t = _theme.CURRENT
        acc = self._accent or t["accent"]
        x0, x1 = self._span()
        f = (self._val() - self._lo) / ((self._hi - self._lo) or 1)
        f = max(0.0, min(1.0, f))
        z = 0.0 if self._lo >= 0 else (0 - self._lo) / (self._hi - self._lo)
        tr = rrect(x1 - x0, 6, 3, t["track"], t["border"], 1.0)
        a, b = sorted((z, f))
        fw = max(6, (x1 - x0) * (b - a))
        fl = rrect(int(fw), 6, 3, acc)
        g = round(self._grow * 3) / 3
        kd = int(16 + 4 * g)
        kn = circle(kd, "#FFFFFF", mix(acc, "#FFFFFF", 0.15), 2.0 + g, shadow=3)
        self._refs = (tr, fl, kn)
        self.itemconfigure(self._track, image=tr)
        self.coords(self._track, x0, self._h / 2)
        self.itemconfigure(self._fill, image=fl, state="normal" if b - a > 0.004 else "hidden")
        self.coords(self._fill, x0 + (x1 - x0) * a, self._h / 2)
        self.itemconfigure(self._knob, image=kn)
        self.coords(self._knob, x0 + (x1 - x0) * f, self._h / 2 + 1)

    def _hover(self, target):
        start = self._grow

        def step(e):
            self._grow = start + (target - start) * e
            self._paint()
        animate(self, ("sl", id(self)), 150, step)

    def _x_to_val(self, x):
        x0, x1 = self._span()
        f = max(0.0, min(1.0, (x - x0) / (x1 - x0)))
        v = self._lo + f * (self._hi - self._lo)
        if self._step > 0:
            v = round(v / self._step) * self._step
        return max(self._lo, min(self._hi, round(v, 6)))

    def _set(self, v):
        if abs(self._val() - v) > 1e-9:
            self._var.set(v)
            if self._cmd:
                self._cmd(v)

    def _press(self, e):
        self.focus_set()
        self._drag = True
        self._set(self._x_to_val(e.x))

    def _move(self, e):
        if self._drag:
            self._set(self._x_to_val(e.x))

    def _release(self, _e):
        self._drag = False

    def _nudge(self, d):
        self._set(max(self._lo, min(self._hi, self._val() + d * self._step)))


# ----------------------------------------------------------------------------- Card

class Card(tk.Frame):
    """Solid frame with anti-aliased rounded corners (corner tiles in the parent colour)."""

    def __init__(self, parent, radius=14, padx=16, pady=14, bg=None, **kw):
        t = _theme.CURRENT
        self._outside = _bg_of(parent)
        bg = bg or t["card"]
        super().__init__(parent, bg=bg, padx=padx, pady=pady, **kw)
        self._r = radius
        tiles = corner_mask(radius, bg, self._outside)
        self._tiles = tiles
        anchors = (("nw", 0, 0), ("ne", 1, 0), ("sw", 0, 1), ("se", 1, 1))
        for img, (anc, rx, ry) in zip(tiles, anchors):
            lbl = tk.Label(self, image=img, bd=0, highlightthickness=0, bg=bg)
            lbl.place(relx=rx, rely=ry, anchor=anc, x=(padx if rx else -padx), y=(pady if ry else -pady))
            lbl.lower()


# ----------------------------------------------------------------------------- Tooltip

class Tooltip:
    def __init__(self, widget, text):
        self.widget, self.text, self.win, self.job = widget, text, None, None
        widget.bind("<Enter>", self._sched, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _sched(self, _e=None):
        self._cancel()
        self.job = self.widget.after(450, self._show)

    def _cancel(self):
        if self.job:
            try:
                self.widget.after_cancel(self.job)
            except Exception:
                pass
            self.job = None

    def _show(self):
        msg = self.text() if callable(self.text) else self.text
        if not msg:
            return
        t = _theme.CURRENT
        self.win = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        try:
            tw.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
        x = self.widget.winfo_rootx() + 8
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 8
        tw.wm_geometry(f"+{x}+{y}")
        fr = tk.Frame(tw, bg=t["tip_bg"], highlightbackground=t["tip_border"], highlightthickness=1)
        fr.pack()
        tk.Label(fr, text=msg, bg=t["tip_bg"], fg=t["tip_fg"], font=F(9), justify="left", wraplength=300,
                 padx=10, pady=6).pack()

        def fade(e):
            try:
                tw.attributes("-alpha", e)
            except tk.TclError:
                pass
        animate(self.widget, ("tip", id(self)), 140, fade)

    def _hide(self, _e=None):
        self._cancel()
        if self.win is not None:
            try:
                self.win.destroy()
            except tk.TclError:
                pass
            self.win = None


# ----------------------------------------------------------------------------- ListView

class ListView(CanvasWidget):
    """Fast list on one canvas: rows are canvas items, hover and selection are pills that glide.

    rows: list of dicts {key, title, sub, badge, badge_color, swatch:[colors] | None, star:bool|None}
    """

    ROW_H = 48

    def __init__(self, parent, height=300, on_select=None, on_star=None, on_double=None, width=380):
        super().__init__(parent, width, height)
        self._rows = []
        self._sel_key = None
        self._on_select, self._on_star, self._on_double = on_select, on_star, on_double
        self._hover_i = None
        self._sel_y = None
        self._scroll = 0.0
        self._target_scroll = 0.0
        self._sel_item = self.create_image(6, 0, anchor="nw", state="hidden")
        self._hov_item = self.create_image(6, 0, anchor="nw", state="hidden")
        self._bar = self.create_image(0, 0, anchor="nw", state="hidden")
        self.bind("<Configure>", lambda _e: self._on_resize())
        self.bind("<Motion>", self._motion)
        self.bind("<Leave>", lambda _e: self._set_hover(None))
        self.bind("<ButtonRelease-1>", self._click)
        self.bind("<Double-Button-1>", self._dbl)
        for ev in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.bind(ev, self._wheel)

    def _on_resize(self):
        m = self._max_scroll()
        if self._scroll > m or self._target_scroll > m:
            self._scroll = self._target_scroll = min(self._target_scroll, m)
        self.render()

    # data
    def set_rows(self, rows, selected=None):
        self._rows = rows
        if selected is not None:
            self._sel_key = selected
        self._scroll = self._target_scroll = 0.0
        self._sel_y = None
        self._hover_i = None
        self.render()
        self.reveal(self._sel_key, animate_scroll=False)

    def render(self):
        if not _alive(self):
            return
        t = _theme.CURRENT
        self.delete("row")
        w = max(60, self.winfo_width() if self.winfo_width() > 1 else int(self.cget("width")))
        y0 = -self._scroll
        rh = self.ROW_H
        hide = self.winfo_height() + rh
        for i, r in enumerate(self._rows):
            y = y0 + i * rh
            if y < -rh or y > hide:
                continue
            x = 16
            if r.get("star") is not None:
                self.create_text(x + 4, y + rh / 2, text="★" if r["star"] else "☆",
                                 fill=t["accent"] if r["star"] else t["faint"], font=F(11), tags=("row", f"star{i}"))
                x += 22
            if r.get("swatch"):
                sw = r["swatch"]
                for k, col in enumerate(sw[:5]):
                    self.create_oval(x + k * 11, y + rh / 2 - 7, x + k * 11 + 14, y + rh / 2 + 7, fill=col,
                                     outline=t["card"], width=2, tags="row")
                x += 11 * min(5, len(sw)) + 14
            elif r.get("badge"):
                self.create_oval(x, y + rh / 2 - 4, x + 8, y + rh / 2 + 4, fill=r.get("badge_color", t["muted"]),
                                 outline="", tags="row")
                x += 18
            sel = r["key"] == self._sel_key
            room = w - x - (58 if r.get("badge") else 22)
            title = _ellipsize(self, r["title"], F(10, "bold"), room)
            self.create_text(x, y + rh / 2 - (8 if r.get("sub") else 0), anchor="w", text=title,
                             fill=t["fg"], font=F(10, "bold" if sel else "normal"), tags="row")
            if r.get("sub"):
                self.create_text(x, y + rh / 2 + 9, anchor="w", text=_ellipsize(self, r["sub"], F(8), room), fill=t["muted"], font=F(8),
                                 tags="row")
            if r.get("badge"):
                self.create_text(w - 18, y + rh / 2, anchor="e", text=r["badge"],
                                 fill=r.get("badge_color", t["muted"]), font=F(8, "bold", "mono"), tags="row")
        self._place_pills(animate_sel=False)
        self.tag_lower(self._hov_item)
        self.tag_lower(self._sel_item)
        self.tag_raise(self._bar)
        self._draw_scrollbar()

    def _row_img(self, fill):
        w = max(60, self.winfo_width() if self.winfo_width() > 1 else int(self.cget("width")))
        return rrect(w - 12, self.ROW_H - 4, 12, fill)

    def _index_of(self, key):
        for i, r in enumerate(self._rows):
            if r["key"] == key:
                return i
        return None

    def _place_pills(self, animate_sel=True):
        t = _theme.CURRENT
        i = self._index_of(self._sel_key)
        if i is None:
            self.itemconfigure(self._sel_item, state="hidden")
        else:
            img = self._row_img(t["card_active"])
            self._sel_ref = img
            self.itemconfigure(self._sel_item, image=img, state="normal")
            target = i * self.ROW_H + 2
            if self._sel_y is None or not animate_sel:
                self._sel_y = target
                self.coords(self._sel_item, 6, target - self._scroll)
            else:
                start = self._sel_y

                def step(e):
                    self._sel_y = start + (target - start) * e
                    self.coords(self._sel_item, 6, self._sel_y - self._scroll)
                animate(self, ("lsel", id(self)), 260, step, ease=ease_out_quint)
        if self._hover_i is not None and self._hover_i != i:
            img = self._row_img(t["card_hover"])
            self._hov_ref = img
            self.itemconfigure(self._hov_item, image=img, state="normal")
            self.coords(self._hov_item, 6, self._hover_i * self.ROW_H + 2 - self._scroll)
        else:
            self.itemconfigure(self._hov_item, state="hidden")

    def select(self, key, animate_sel=True):
        self._sel_key = key
        self.render() if not animate_sel else None
        if animate_sel:
            self._place_pills(True)
            self.render_text_only()
        self.reveal(key)

    def render_text_only(self):
        # re-render rows (bold selection) while keeping the gliding pill where it is
        sel_y = self._sel_y
        self.render()
        if sel_y is not None:
            self._sel_y = sel_y
            self._place_pills(True)

    def _view_h(self):
        """Visible height; before the first layout, the configured one (winfo_height is 1 then)."""
        h = self.winfo_height()
        return h if h > 1 else max(1, int(float(self.cget("height"))))

    def reveal(self, key, animate_scroll=True):
        i = self._index_of(key)
        if i is None:
            return
        h = self._view_h()
        top, bot = i * self.ROW_H, (i + 1) * self.ROW_H
        if top < self._target_scroll:
            self.scroll_to(top - 8, animate_scroll)
        elif bot > self._target_scroll + h:
            self.scroll_to(bot - h + 8, animate_scroll)

    def _max_scroll(self):
        return max(0.0, len(self._rows) * self.ROW_H - self._view_h() + 6)

    def scroll_to(self, y, animated=True):
        y = max(0.0, min(self._max_scroll(), y))
        self._target_scroll = y
        if not animated:
            self._scroll = y
            self.render()
            return
        start = self._scroll

        def step(e):
            self._scroll = start + (y - start) * e
            self.render()
        animate(self, ("lscroll", id(self)), 220, step, ease=ease_out_cubic)

    def _wheel(self, e):
        d = -1 if (getattr(e, "num", 0) == 4 or getattr(e, "delta", 0) > 0) else 1
        self.scroll_to(self._target_scroll + d * self.ROW_H * 2)
        return "break"

    def _draw_scrollbar(self):
        t = _theme.CURRENT
        h = self._view_h()
        total = len(self._rows) * self.ROW_H
        if total <= h:
            self.itemconfigure(self._bar, state="hidden")
            return
        bh = max(28, h * h / total)
        y = (h - bh) * (self._scroll / max(1, self._max_scroll()))
        w = max(60, self.winfo_width())
        img = rrect(4, int(bh), 2, t["border"])
        self._bar_ref = img
        self.itemconfigure(self._bar, image=img, state="normal")
        self.coords(self._bar, w - 6, y)

    def _row_at(self, y):
        i = int((y + self._scroll) // self.ROW_H)
        return i if 0 <= i < len(self._rows) else None

    def _motion(self, e):
        self._set_hover(self._row_at(e.y))

    def _set_hover(self, i):
        if i == self._hover_i:
            return
        self._hover_i = i
        self._place_pills(animate_sel=False) if not Clock.get(self).running(("lsel", id(self))) else None
        t = _theme.CURRENT
        if i is None or self._rows[i]["key"] == self._sel_key:
            self.itemconfigure(self._hov_item, state="hidden")
        else:
            img = self._row_img(t["card_hover"])
            self._hov_ref = img
            self.itemconfigure(self._hov_item, image=img, state="normal")
            self.coords(self._hov_item, 6, i * self.ROW_H + 2 - self._scroll)
        self.configure(cursor="hand2" if i is not None else "")

    def _click(self, e):
        i = self._row_at(e.y)
        if i is None:
            return
        r = self._rows[i]
        if r.get("star") is not None and e.x < 34 and self._on_star:
            self._on_star(r["key"])
            return
        if self._on_select:
            self._on_select(r["key"])

    def _dbl(self, e):
        i = self._row_at(e.y)
        if i is not None and self._on_double:
            self._on_double(self._rows[i]["key"])
