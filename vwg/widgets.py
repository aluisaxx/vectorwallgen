import math
import time
import tkinter as tk
import tkinter.font as tkfont

from . import theme as _theme

_FONT_CACHE = {}


def text_width(widget, text, font):
    """Pixel width of text in font (cached Font objects; falls back to an estimate)."""
    try:
        key = tuple(font) if isinstance(font, (list, tuple)) else font
        f = _FONT_CACHE.get(key)
        if f is None:
            f = tkfont.Font(root=widget, font=font)
            _FONT_CACHE[key] = f
        return f.measure(text)
    except Exception:
        return int(len(text) * 8.2)


# ----------------------------------------------------------------------------- animation helpers

def _hex_to_rgb(c):
    c = c.lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def lerp_hex(c1, c2, t):
    """Blend two #RRGGBB colours."""
    try:
        a, b = _hex_to_rgb(c1), _hex_to_rgb(c2)
    except (ValueError, IndexError):
        return c2
    t = max(0.0, min(1.0, t))
    return "#%02X%02X%02X" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def ease_out_cubic(t):
    return 1 - (1 - t) ** 3


def ease_in_out(t):
    return 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, t)))


class Tween:
    """Tiny after()-driven tween: calls step(eased_t) for `ms` milliseconds at ~60 fps."""

    def __init__(self, widget, ms, step, ease=ease_out_cubic, done=None):
        self.widget, self.ms, self.step, self.ease, self.done = widget, max(1, ms), step, ease, done
        self.t0 = time.perf_counter()
        self.job = None
        self.cancelled = False
        self._tick()

    def _tick(self):
        if self.cancelled:
            return
        t = min(1.0, (time.perf_counter() - self.t0) * 1000.0 / self.ms)
        try:
            self.step(self.ease(t))
        except tk.TclError:
            return
        if t < 1.0:
            self.job = self.widget.after(16, self._tick)
        elif self.done:
            self.done()

    def cancel(self):
        self.cancelled = True
        if self.job is not None:
            try:
                self.widget.after_cancel(self.job)
            except Exception:
                pass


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
        t = _theme.CURRENT
        frame = tk.Frame(tw, bg=t["tip_bg"], highlightbackground=t["tip_border"], highlightthickness=1, padx=10, pady=6)
        frame.pack()
        tk.Label(frame, text=msg, bg=t["tip_bg"], fg=t["tip_fg"], font=("Sans", 8),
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
                 font=("Sans", 9, "bold"), padx=14, state="normal", flex=False):
        self._flex = flex  # flex buttons take their width from the layout instead of the label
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
        self._hover_t = 0.0
        self._tween = None

        parent_bg = parent.cget("bg")
        super().__init__(parent, height=height, bg=parent_bg, highlightthickness=0, bd=0,
                         cursor="hand2" if state == "normal" else "arrow")
        self._recalc_width()
        self.bind("<Configure>", lambda _e: self._draw())
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_click)
        self._pressed = False
        self._draw()

    def _on_press(self, _e):
        if self._state == "normal":
            self._pressed = True
            self._draw()

    def _recalc_width(self):
        if getattr(self, "_flex", False):
            self.configure(width=40)
            return
        w = max(38, int(text_width(self, self._text, self._font) + self._padx * 2 + 4))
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

    def _animate_hover(self, target):
        if self._tween is not None:
            self._tween.cancel()
        start = self._hover_t

        def step(t):
            self._hover_t = start + (target - start) * t
            self._draw()
        self._tween = Tween(self, 140, step)

    def _on_enter(self, _e):
        if self._state == "normal":
            self._hovered = True
            self._animate_hover(1.0)

    def _on_leave(self, _e):
        self._hovered = False
        self._animate_hover(0.0)

    def flash(self):
        """Brief accent pulse, used to confirm keyboard-triggered actions."""
        self._hover_t = 1.0
        self._draw()
        self._animate_hover(0.0)

    def _on_click(self, e):
        was = self._pressed
        self._pressed = False
        self._draw()
        inside = 0 <= e.x <= self.winfo_width() and 0 <= e.y <= self.winfo_height()
        if was and inside and self._state == "normal" and self._command:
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
        w = max(20, self.winfo_width() if self.winfo_width() > 1 else self.winfo_reqwidth())
        h = self._height
        ht = self._hover_t if self._state == "normal" else 0.0
        fill = lerp_hex(self._bg_base, self._bg_hover, ht)
        if getattr(self, "_pressed", False):
            fill = lerp_hex(fill, self._fg_base, 0.12)
        fg = self._fg_base if self._state == "normal" else _theme.CURRENT["disabled"]
        border = lerp_hex(self._border, self._fg_base, ht * 0.45) if self._state == "normal" else self._border
        inset = 1.5 if getattr(self, "_pressed", False) else 0.0   # tactile press: the pill sinks slightly
        self._round_rect(1 + inset, 1 + inset, w - 1 - inset, h - 1 - inset, self._radius, fill=fill,
                         outline=border, width=1)
        self.create_text(w * 0.5, h * 0.5 + (-1 if ht > 0.5 and not inset else 0), text=self._text, fill=fg,
                         font=self._font)



class ShimmerBar(tk.Canvas):
    """Slim progress bar: animated shimmer while busy, eased fill for determinate progress."""

    def __init__(self, parent, accent="#F0B43C", track="#171E2E", height=4, **kw):
        super().__init__(parent, height=height, bg=track, highlightthickness=0, bd=0, **kw)
        self.accent, self.track, self.h = accent, track, height
        self._busy = False
        self._phase = 0.0
        self._value = 0.0
        self._shown = 0.0
        self._job = None
        self.bind("<Configure>", lambda _e: self._draw())

    def start(self):
        self._busy = True
        self._value = 0.0
        self._shown = 0.0
        if self._job is None:
            self._loop()

    def set_progress(self, frac):
        self._value = max(0.0, min(1.0, frac))

    def stop(self):
        self._value = 1.0
        self._busy = False

    def _loop(self):
        self._phase = (self._phase + 0.018) % 1.0
        self._shown += (self._value - self._shown) * 0.18
        self._draw()
        if self._busy or self._shown < 0.995:
            self._job = self.after(16, self._loop)
        else:
            self._job = None
            self.after(350, self._clear)

    def _clear(self):
        if not self._busy:
            self._shown = 0.0
            self.delete("all")

    def _draw(self):
        self.delete("all")
        w = max(1, self.winfo_width())
        if self._shown > 0.001:
            self.create_rectangle(0, 0, w * self._shown, self.h, fill=self.accent, width=0)
        if self._busy:
            seg = w * 0.22
            x = -seg + (w + seg) * ease_in_out(self._phase)
            n = 10
            for i in range(n):
                t = i / (n - 1)
                col = lerp_hex(self.track, self.accent, 1 - abs(t - 0.5) * 2)
                self.create_rectangle(x + seg * i / n, 0, x + seg * (i + 1) / n + 1, self.h, fill=col, width=0)


class ToastStack:
    """Bottom-right notification cards that slide in and out over a host widget."""

    def __init__(self, host, bg="#1E2738", fg="#F3F6FA", border="#3B4963", accent="#F0B43C"):
        self.host, self.bg, self.fg, self.border, self.accent = host, bg, fg, border, accent
        self.cards = []

    def show(self, text, kind="info", ms=2600):
        colors = {"info": self.accent, "ok": _theme.CURRENT["ok"], "err": _theme.CURRENT["err"]}
        frame = tk.Frame(self.host, bg=self.bg, highlightbackground=self.border, highlightthickness=1)
        tk.Frame(frame, bg=colors.get(kind, self.accent), width=4).pack(side="left", fill="y")
        tk.Label(frame, text=text, bg=self.bg, fg=self.fg, font=("Sans", 9, "bold"),
                 padx=12, pady=8).pack(side="left")
        frame.bind("<Button-1>", lambda _e: self._dismiss(frame))
        self.cards.append(frame)
        self._layout(animate_new=frame)
        self.host.after(ms, lambda: self._dismiss(frame))

    def _target_y(self, idx_from_bottom):
        return -16 - idx_from_bottom * 48

    def _layout(self, animate_new=None):
        for i, card in enumerate(reversed(self.cards)):
            ty = self._target_y(i)
            if card is animate_new:
                def step(t, c=card, ty=ty):
                    c.place(relx=1.0, rely=1.0, x=-16 + (1 - t) * 60, y=ty + (1 - t) * 30, anchor="se")
                Tween(self.host, 260, step)
            else:
                card.place(relx=1.0, rely=1.0, x=-16, y=ty, anchor="se")

    def _dismiss(self, card):
        if card not in self.cards:
            return
        def step(t):
            try:
                card.place_configure(x=-16 + t * 80)
            except tk.TclError:
                pass

        def done():
            if card in self.cards:
                self.cards.remove(card)
            try:
                card.destroy()
            except tk.TclError:
                pass
            self._layout()
        Tween(self.host, 200, step, done=done)


# ----------------------------------------------------------------------------- v16 controls

class _VarWidget(tk.Canvas):
    """Canvas control bound to a Tk variable; removes its trace when destroyed."""

    def _bind_var(self, variable):
        self._var = variable
        self._trace = variable.trace_add("write", lambda *_a: self._on_var())
        self.bind("<Destroy>", self._unbind_var, add="+")

    def _unbind_var(self, _e=None):
        if getattr(self, "_trace", None):
            try:
                self._var.trace_remove("write", self._trace)
            except Exception:
                pass
            self._trace = None

    def _on_var(self):
        try:
            self._sync()
        except tk.TclError:
            self._unbind_var()

    def configure(self, cnf=None, **kw):  # drop-in support for .configure(text=...)
        if "text" in kw:
            self._text = kw.pop("text")
            self._relayout()
        if cnf or kw:
            return super().configure(cnf, **kw)

    config = configure

    def set_text(self, text):
        self.configure(text=text)

    def _relayout(self):
        self._draw()


def _round_rect(cv, x1, y1, x2, y2, r, **kw):
    r = max(0.0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
           x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return cv.create_polygon(pts, smooth=True, **kw)


class ChipToggle(_VarWidget):
    """Segmented-control chip: one value of a shared variable, animated selection fill."""

    def __init__(self, parent, text, variable, value, command=None, accent=None, height=28,
                 font=("Sans", 8, "bold"), padx=10, radius=8, flex=False):
        t = _theme.CURRENT
        super().__init__(parent, height=height, bg=parent.cget("bg"), highlightthickness=0, bd=0, cursor="hand2")
        self._text, self._value, self._command = text, value, command
        self._accent = accent or t["accent"]
        self._font, self._padx, self._radius, self._h, self._flex = font, padx, radius, height, flex
        self._sel_t = 1.0 if str(variable.get()) == str(value) else 0.0
        self._hov_t = 0.0
        self._tw = None
        self._bind_var(variable)
        self._relayout()
        self.bind("<Configure>", lambda _e: self._draw())
        self.bind("<Enter>", lambda _e: self._hover(1.0))
        self.bind("<Leave>", lambda _e: self._hover(0.0))
        self.bind("<ButtonRelease-1>", self._click)

    def _relayout(self):
        if not self._flex:
            super().configure(width=max(30, int(text_width(self, self._text, self._font) + self._padx * 2 + 4)))
        else:
            super().configure(width=30)
        self._draw()

    def _hover(self, target):
        start = self._hov_t

        def step(t):
            self._hov_t = start + (target - start) * t
            self._draw()
        Tween(self, 120, step)

    def _click(self, _e):
        self._var.set(self._value)
        if self._command:
            self._command()

    def _sync(self):
        target = 1.0 if str(self._var.get()) == str(self._value) else 0.0
        if target == self._sel_t:
            return
        if self._tw is not None:
            self._tw.cancel()
        start = self._sel_t

        def step(t):
            self._sel_t = start + (target - start) * t
            self._draw()
        self._tw = Tween(self, 180, step)

    def _draw(self):
        t = _theme.CURRENT
        self.delete("all")
        w = max(20, self.winfo_width() if self.winfo_width() > 1 else self.winfo_reqwidth())
        h = self._h
        base = lerp_hex(t["card"], t["card_hover"], self._hov_t)
        fill = lerp_hex(base, self._accent, self._sel_t)
        border = lerp_hex(t["border"], self._accent, max(self._sel_t, self._hov_t * 0.5))
        fg = lerp_hex(t["fg"], t["accent_fg"] if self._accent == t["accent"] else _contrast(self._accent), self._sel_t)
        _round_rect(self, 1, 1, w - 1, h - 1, self._radius, fill=fill, outline=border, width=1)
        self.create_text(w / 2, h / 2, text=self._text, fill=fg, font=self._font)


def _contrast(hex_col):
    try:
        r, g, b = _hex_to_rgb(hex_col)
    except Exception:
        return "#FFFFFF"
    return "#0B0F17" if (0.299 * r + 0.587 * g + 0.114 * b) / 255 > 0.6 else "#FFFFFF"


class Switch(_VarWidget):
    """Toggle switch with a sliding knob and a label (replaces Checkbutton)."""

    def __init__(self, parent, text, variable, fg=None, font=("Sans", 8), height=24, command=None):
        super().__init__(parent, height=height, bg=parent.cget("bg"), highlightthickness=0, bd=0, cursor="hand2")
        self._text, self._fg, self._font, self._h, self._command = text, fg, font, height, command
        self._on_t = 1.0 if variable.get() else 0.0
        self._hov = False
        self._tw = None
        self._bind_var(variable)
        self._relayout()
        self.bind("<Configure>", lambda _e: self._draw())
        self.bind("<Enter>", lambda _e: self._set_hover(True))
        self.bind("<Leave>", lambda _e: self._set_hover(False))
        self.bind("<ButtonRelease-1>", self._click)

    def _relayout(self):
        super().configure(width=int(46 + text_width(self, self._text, self._font)))
        self._draw()

    def _set_hover(self, on):
        self._hov = on
        self._draw()

    def _click(self, _e):
        self._var.set(not bool(self._var.get()))
        if self._command:
            self._command()

    def _sync(self):
        target = 1.0 if self._var.get() else 0.0
        if self._tw is not None:
            self._tw.cancel()
        start = self._on_t

        def step(t):
            self._on_t = start + (target - start) * t
            self._draw()
        self._tw = Tween(self, 170, step)

    def _draw(self):
        t = _theme.CURRENT
        self.delete("all")
        h = self._h
        tw_, th_ = 30, 16
        y0 = (h - th_) / 2
        track = lerp_hex(t["track"] if not self._hov else t["card_hover"], t["accent"], self._on_t)
        _round_rect(self, 2, y0, 2 + tw_, y0 + th_, th_ / 2, fill=track,
                    outline=lerp_hex(t["border"], t["accent"], self._on_t), width=1)
        kx = 2 + th_ / 2 + (tw_ - th_) * ease_in_out(self._on_t)
        kr = th_ / 2 - 2.5
        knob = lerp_hex(t["muted"], t["accent_fg"] if t["accent_fg"] != t["bg"] else "#FFFFFF", self._on_t)
        self.create_oval(kx - kr, h / 2 - kr, kx + kr, h / 2 + kr, fill=knob, outline="")
        self.create_text(40, h / 2, text=self._text, anchor="w", fill=self._fg or t["fg"], font=self._font)


class Slider(_VarWidget):
    """Rounded track slider; fills from zero for bipolar ranges. Drag, click, arrow keys."""

    def __init__(self, parent, variable, from_, to, resolution=0.01, command=None, accent=None, height=22):
        super().__init__(parent, height=height, bg=parent.cget("bg"), highlightthickness=0, bd=0,
                         cursor="sb_h_double_arrow", width=120, takefocus=1)
        self._lo, self._hi, self._res, self._command = float(from_), float(to), float(resolution), command
        self._accent = accent
        self._h = height
        self._hov_t = 0.0
        self._drag = False
        self._bind_var(variable)
        self.bind("<Configure>", lambda _e: self._draw())
        self.bind("<Enter>", lambda _e: self._hover(1.0))
        self.bind("<Leave>", lambda _e: self._hover(0.0) if not self._drag else None)
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<B1-Motion>", self._move)
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<Left>", lambda _e: self._nudge(-1))
        self.bind("<Right>", lambda _e: self._nudge(1))
        self._draw()

    def _hover(self, target):
        start = self._hov_t

        def step(t):
            self._hov_t = start + (target - start) * t
            self._draw()
        Tween(self, 140, step)

    def _x_to_val(self, x):
        w = max(30, self.winfo_width())
        f = max(0.0, min(1.0, (x - 9) / (w - 18)))
        v = self._lo + f * (self._hi - self._lo)
        if self._res > 0:
            v = round(v / self._res) * self._res
        return max(self._lo, min(self._hi, v))

    def _set(self, v):
        if abs(float(self._var.get()) - v) > 1e-12:
            self._var.set(v)
            if self._command:
                self._command(v)

    def _press(self, e):
        self.focus_set()
        self._drag = True
        self._set(self._x_to_val(e.x))

    def _move(self, e):
        if self._drag:
            self._set(self._x_to_val(e.x))

    def _release(self, _e):
        self._drag = False
        self._draw()

    def _nudge(self, d):
        self._set(max(self._lo, min(self._hi, float(self._var.get()) + d * self._res)))

    def _sync(self):
        self._draw()

    def _draw(self):
        t = _theme.CURRENT
        acc = self._accent or t["accent"]
        self.delete("all")
        w = max(30, self.winfo_width() if self.winfo_width() > 1 else 120)
        h = self._h
        cy = h / 2
        x0, x1 = 9, w - 9
        try:
            v = float(self._var.get())
        except (tk.TclError, ValueError):
            v = self._lo
        f = (v - self._lo) / ((self._hi - self._lo) or 1.0)
        zero = 0.0 if self._lo >= 0 else (0 - self._lo) / (self._hi - self._lo)
        _round_rect(self, x0, cy - 2, x1, cy + 2, 2, fill=t["track"], outline="")
        a, b = sorted((zero, f))
        if b - a > 0.002:
            _round_rect(self, x0 + (x1 - x0) * a, cy - 2, x0 + (x1 - x0) * b, cy + 2, 2, fill=acc, outline="")
        if self._lo < 0 < self._hi:
            zx = x0 + (x1 - x0) * zero
            self.create_line(zx, cy - 5, zx, cy + 5, fill=t["border"])
        kx = x0 + (x1 - x0) * f
        r = 5.5 + 1.8 * self._hov_t + (1.0 if self._drag else 0.0)
        if self._hov_t > 0.01:
            halo = lerp_hex(self.cget("bg"), acc, 0.25 * self._hov_t)
            self.create_oval(kx - r - 4, cy - r - 4, kx + r + 4, cy + r + 4, fill=halo, outline="")
        self.create_oval(kx - r, cy - r, kx + r, cy + r, fill=lerp_hex(t["panel"], "#FFFFFF", 0.6),
                         outline=acc, width=2)
