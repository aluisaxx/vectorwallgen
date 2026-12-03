import math
import time
import tkinter as tk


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
        self.bind("<ButtonRelease-1>", self._on_click)
        self._draw()

    def _recalc_width(self):
        if getattr(self, "_flex", False):
            self.configure(width=40)
            return
        w = max(38, int(len(self._text) * 8.2 + self._padx * 2))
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
        w = max(20, self.winfo_width() if self.winfo_width() > 1 else self.winfo_reqwidth())
        h = self._height
        ht = self._hover_t if self._state == "normal" else 0.0
        fill = lerp_hex(self._bg_base, self._bg_hover, ht)
        fg = self._fg_base if self._state == "normal" else "#5D6B82"
        border = lerp_hex(self._border, self._fg_base, ht * 0.45) if self._state == "normal" else self._border
        self._round_rect(1, 1, w - 1, h - 1, self._radius, fill=fill, outline=border, width=1)
        self.create_text(w * 0.5, h * 0.5 + (-1 if ht > 0.5 else 0), text=self._text, fill=fg, font=self._font)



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
        colors = {"info": self.accent, "ok": "#34D399", "err": "#F87171"}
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
