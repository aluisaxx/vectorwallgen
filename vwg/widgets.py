import tkinter as tk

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
        w = max(20, self.winfo_width() if self.winfo_width() > 1 else self.winfo_reqwidth())
        h = self._height
        fill = self._bg_hover if (self._hovered and self._state == "normal") else self._bg_base
        fg = self._fg_base if self._state == "normal" else "#5D6B82"
        self._round_rect(1, 1, w - 1, h - 1, self._radius, fill=fill, outline=self._border, width=1)
        self.create_text(w * 0.5, h * 0.5, text=self._text, fill=fg, font=self._font)

