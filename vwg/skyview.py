"""A small animated sky for the "This moment" page.

It shows the scene that the time and the weather pick: rain streaks, drifting snow, a storm with
lightning, fog banks, wind, twinkling stars with a moon, or a sun whose rays turn slowly; the
sky gradient follows the hour (night, dawn, day, golden hour). Everything moves on a single
after() loop that only runs while the widget is on screen. Each frame moves existing canvas
items; nothing is rebuilt, so the animation stays smooth.
"""

import math
import random
import time
import tkinter as tk

from PIL import Image, ImageDraw, ImageFilter, ImageTk

from .uikit import hex_rgb, mix

# sky gradients (top, bottom) for each light
_SKY = {
    "night": ("#070B18", "#1A2340"),
    "dawn": ("#2B2F5A", "#E58A6B"),
    "day": ("#3D7CC9", "#A9D3F2"),
    "golden": ("#3B3466", "#F2A65A"),
    "overcast": ("#4A5566", "#8C97A6"),
    "storm": ("#151A24", "#3B4252"),
}


def _light(scene):
    kind = scene.get("kind", "summer")
    hour = scene.get("hour", 12.0)
    rise, sset = scene.get("sunrise", 6.0) or 6.0, scene.get("sunset", 19.0) or 19.0
    if kind == "storm":
        return "storm"
    if scene.get("night"):
        return "night"
    if abs(hour - sset) < 1.2:
        return "golden"
    if abs(hour - rise) < 1.2:
        return "dawn"
    if kind in ("rain", "fog", "snow"):
        return "overcast"
    return "day"


def _rounded_gradient(w, h, top, bottom, radius):
    a, b = hex_rgb(top), hex_rgb(bottom)
    col = Image.new("RGBA", (1, h))
    for y in range(h):
        t = (y / max(1, h - 1)) ** 1.15
        col.putpixel((0, y), tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,))
    img = col.resize((w, h))
    mask = Image.new("L", (w * 3, h * 3), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w * 3 - 1, h * 3 - 1), radius * 3, fill=255)
    img.putalpha(mask.resize((w, h), Image.LANCZOS))
    return img


def _glow(d, color, alpha=0.55):
    s = d * 3
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    r, g, b, _ = hex_rgb(color)
    ImageDraw.Draw(img).ellipse((d, d, 2 * d, 2 * d), fill=(r, g, b, int(255 * alpha)))
    return img.filter(ImageFilter.GaussianBlur(d * 0.45))


def _disc(d, color, crescent=False):
    s = d * 4
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    r, g, b, _ = hex_rgb(color)
    dr = ImageDraw.Draw(img)
    dr.ellipse((0, 0, s - 1, s - 1), fill=(r, g, b, 255))
    if crescent:
        dr.ellipse((int(s * 0.32), int(-s * 0.12), int(s * 1.25), int(s * 0.82)), fill=(0, 0, 0, 0))
    return img.resize((d, d), Image.LANCZOS)


def _fog_band(w, h, color, alpha):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    r, g, b, _ = hex_rgb(color)
    ImageDraw.Draw(img).rounded_rectangle((h // 2, h // 4, w - h // 2, h - h // 4), h // 4,
                                          fill=(r, g, b, int(255 * alpha)))
    return img.filter(ImageFilter.GaussianBlur(h * 0.22))


class SkyView(tk.Canvas):
    """Animated mini sky. ``set_scene(scene)`` takes the dict that ``scenes.pick_scene`` returns."""

    def __init__(self, parent, width=380, height=170, bg="#000000", radius=16):
        super().__init__(parent, width=width, height=height, bg=bg, highlightthickness=0, bd=0)
        self.W, self.H, self.radius = width, height, radius
        self.scene = {"kind": "summer", "hour": 12.0}
        self.parts = []
        self.refs = {}
        self.job = None
        self.t0 = time.perf_counter()
        self.flash = 0.0
        self.rng = random.Random(7)
        self.bind("<Map>", lambda _e: self.start(), add="+")
        self.bind("<Unmap>", lambda _e: self.stop(), add="+")
        self.bind("<Destroy>", lambda _e: self.stop(), add="+")
        self._build()

    # ---------------------------------------------------------------- public
    def set_scene(self, scene):
        self.scene = dict(scene or {})
        self._build()

    def start(self):
        if self.job is None:
            self._last = time.perf_counter()
            self.job = self.after(16, self._tick)

    def stop(self):
        if self.job is not None:
            try:
                self.after_cancel(self.job)
            except tk.TclError:
                pass
            self.job = None

    # ---------------------------------------------------------------- scene
    def _build(self):
        self.delete("all")
        self.parts = []
        self.refs = {}
        W, H = self.W, self.H
        light = _light(self.scene)
        top, bottom = _SKY[light]
        self.refs["sky"] = ImageTk.PhotoImage(_rounded_gradient(W, H, top, bottom, self.radius))
        self.create_image(0, 0, image=self.refs["sky"], anchor="nw")
        self.flash_item = None
        kind = self.scene.get("kind", "summer")
        rng = self.rng
        rng.seed(hash((kind, light)) & 0xFFFF)
        dark = light in ("night", "storm", "overcast")

        # celestial body
        if light == "night" or kind == "night":
            for _ in range(46):
                x, y = rng.uniform(8, W - 8), rng.uniform(6, H * 0.72)
                s = rng.choice((1, 1, 1.5, 2))
                it = self.create_oval(x - s, y - s, x + s, y + s, fill="#FFFFFF", outline="")
                self.parts.append(("star", it, rng.uniform(0, 6.28), rng.uniform(0.6, 1.8)))
            self.refs["mglow"] = ImageTk.PhotoImage(_glow(46, "#C9D6FF", 0.30))
            self.refs["moon"] = ImageTk.PhotoImage(_disc(34, "#EEF2FF", crescent=True))
            self.create_image(W * 0.78, H * 0.32, image=self.refs["mglow"])
            self.create_image(W * 0.78, H * 0.32, image=self.refs["moon"])
        elif light in ("day", "golden", "dawn"):
            sun = "#FFD36B" if light == "day" else "#FFB070"
            sx, sy = W * 0.78, H * (0.30 if light == "day" else 0.62)
            self.refs["sglow"] = ImageTk.PhotoImage(_glow(70, sun, 0.45))
            self.create_image(sx, sy, image=self.refs["sglow"])
            rays = []
            for k in range(12):
                rays.append(self.create_line(sx, sy, sx, sy, fill=mix(sun, bottom, 0.25), width=2, capstyle="round"))
            self.parts.append(("rays", rays, sx, sy))
            self.refs["sun"] = ImageTk.PhotoImage(_disc(38, sun))
            self.create_image(sx, sy, image=self.refs["sun"])

        # weather
        if kind in ("rain", "storm"):
            col = mix("#BFD8FF", bottom, 0.35)
            n = 70 if kind == "storm" else 52
            for _ in range(n):
                x, y = rng.uniform(-20, W), rng.uniform(-H, H)
                ln = rng.uniform(9, 16)
                it = self.create_line(x, y, x - ln * 0.25, y + ln, fill=col, width=1.2, capstyle="round")
                self.parts.append(("rain", it, rng.uniform(260, 380), ln))
        if kind in ("snow", "winter"):
            for _ in range(48 if kind == "snow" else 26):
                x, y = rng.uniform(0, W), rng.uniform(-H, H)
                s = rng.uniform(1.2, 2.8)
                it = self.create_oval(x - s, y - s, x + s, y + s, fill="#FFFFFF", outline="")
                self.parts.append(("snow", it, rng.uniform(18, 38), rng.uniform(0, 6.28), s))
        if kind in ("fog",) or (kind in ("rain", "storm", "autumn") and dark):
            for k in range(4 if kind == "fog" else 2):
                fw, fh = int(W * rng.uniform(0.7, 1.1)), int(H * rng.uniform(0.25, 0.4))
                key = f"fog{k}"
                self.refs[key] = ImageTk.PhotoImage(_fog_band(fw, fh, "#DCE3EA" if not dark else "#8A95A5",
                                                              0.30 if kind == "fog" else 0.22))
                y = H * rng.uniform(0.25, 0.9)
                it = self.create_image(rng.uniform(-fw * 0.3, W), y, image=self.refs[key], anchor="w")
                self.parts.append(("fog", it, rng.uniform(6, 16) * rng.choice((-1, 1)), fw))
        if kind == "wind":
            col = mix("#FFFFFF", bottom, 0.25)
            for _ in range(9):
                y = rng.uniform(H * 0.2, H * 0.9)
                ln = rng.uniform(40, 90)
                x = rng.uniform(-ln, W)
                it = self.create_line(x, y, x + ln * 0.5, y - 4, x + ln, y, smooth=True, fill=col, width=1.6,
                                      capstyle="round")
                self.parts.append(("wind", it, rng.uniform(140, 240), ln, y, rng.uniform(0, 6.28)))
        if kind == "spring":
            for _ in range(16):
                x, y = rng.uniform(0, W), rng.uniform(-H, H)
                s = rng.uniform(2.2, 3.6)
                it = self.create_oval(x - s, y - s * 0.7, x + s, y + s * 0.7, fill=rng.choice(("#FFC1D6", "#FFE3EC")),
                                      outline="")
                self.parts.append(("petal", it, rng.uniform(14, 26), rng.uniform(0, 6.28), s))
        if kind == "autumn":
            for _ in range(12):
                x, y = rng.uniform(0, W), rng.uniform(-H, H)
                s = rng.uniform(2.6, 4.0)
                it = self.create_oval(x - s, y - s * 0.6, x + s, y + s * 0.6,
                                      fill=rng.choice(("#E0823D", "#C8553D", "#E8B04A")), outline="")
                self.parts.append(("petal", it, rng.uniform(20, 34), rng.uniform(0, 6.28), s))
        if kind == "summer" and not dark:
            col = mix("#FFFFFF", bottom, 0.4)
            for _ in range(10):
                x, y = rng.uniform(0, W), rng.uniform(H * 0.4, H)
                it = self.create_oval(x - 1.5, y - 1.5, x + 1.5, y + 1.5, fill=col, outline="")
                self.parts.append(("mote", it, rng.uniform(5, 11), rng.uniform(0, 6.28), x, y))
        if kind == "storm":
            # the flash: a few pre-blended white veils, swapped as the light fades (no dithering)
            self.flash_imgs = []
            for a in (0.10, 0.20, 0.32, 0.45):
                veil = _rounded_gradient(W, H, "#FFFFFF", "#DCE2FF", self.radius)
                veil.putalpha(veil.getchannel("A").point(lambda v, a=a: int(v * a)))
                self.flash_imgs.append(ImageTk.PhotoImage(veil))
            self.refs["flash"] = self.flash_imgs
            self.flash_item = self.create_image(0, 0, image=self.flash_imgs[0], anchor="nw", state="hidden")
            self.bolt = self.create_line(0, 0, 0, 0, fill="#F4F1FF", width=2, state="hidden", joinstyle="miter")
            self.next_bolt = time.perf_counter() + 1.2
        # ground line: a soft horizon so the sky reads as a landscape
        hz = mix(bottom, "#000000", 0.35)
        self.create_polygon(0, H, 0, H * 0.86, W * 0.25, H * 0.82, W * 0.55, H * 0.87, W * 0.8, H * 0.83, W, H * 0.86,
                            W, H, fill=hz, outline="", smooth=True)

    # ---------------------------------------------------------------- frames
    def _tick(self):
        self.job = None
        now = time.perf_counter()
        dt = min(0.05, now - self._last)
        self._last = now
        t = now - self.t0
        W, H = self.W, self.H
        try:
            for p in self.parts:
                k = p[0]
                if k == "rain":
                    _, it, v, ln = p
                    self.move(it, -v * 0.25 * dt, v * dt)
                    x0, y0, _x1, _y1 = self.coords(it)
                    if y0 > H:
                        self.move(it, self.rng.uniform(0, W) - x0, -H - ln - self.rng.uniform(0, 30))
                elif k in ("snow", "petal"):
                    _, it, v, ph, s = p
                    sway = math.sin(t * 1.3 + ph) * 18 * dt
                    self.move(it, sway, v * dt)
                    x0, y0, _x1, _y1 = self.coords(it)
                    if y0 > H:
                        self.move(it, self.rng.uniform(0, W) - x0, -H - 10)
                elif k == "star":
                    _, it, ph, sp = p
                    a = 0.55 + 0.45 * math.sin(t * sp + ph)
                    self.itemconfigure(it, fill=mix("#26304F", "#FFFFFF", a))
                elif k == "rays":
                    _, rays, sx, sy = p
                    n = len(rays)
                    for i, it in enumerate(rays):
                        ang = t * 0.25 + i * 2 * math.pi / n
                        r0 = 26
                        r1 = 34 + 5 * math.sin(t * 1.7 + i)
                        self.coords(it, sx + r0 * math.cos(ang), sy + r0 * math.sin(ang),
                                    sx + r1 * math.cos(ang), sy + r1 * math.sin(ang))
                elif k == "fog":
                    _, it, v, fw = p
                    self.move(it, v * dt, 0)
                    x, _y = self.coords(it)
                    if v > 0 and x > W:
                        self.move(it, -W - fw, 0)
                    elif v < 0 and x < -fw:
                        self.move(it, W + fw, 0)
                elif k == "wind":
                    _, it, v, ln, y, ph = p
                    x0 = self.coords(it)[0] + v * dt
                    if x0 > W:
                        x0 = -ln
                    wy = y + 4 * math.sin(t * 2.0 + ph)
                    self.coords(it, x0, wy, x0 + ln * 0.5, wy - 4 - 3 * math.sin(t * 3 + ph), x0 + ln, wy)
                elif k == "mote":
                    _, it, amp, ph, x, y = p
                    nx, ny = x + amp * math.sin(t * 0.5 + ph), y + amp * 0.6 * math.cos(t * 0.37 + ph)
                    self.coords(it, nx - 1.5, ny - 1.5, nx + 1.5, ny + 1.5)
            if self.flash_item is not None:
                if now >= self.next_bolt:
                    self._strike()
                    self.flash = 1.0
                    self.next_bolt = now + self.rng.uniform(2.2, 5.0)
                if self.flash > 0:
                    self.flash = max(0.0, self.flash - dt * 3.2)
                    on = self.flash > 0.05
                    lvl = int(min(0.999, self.flash) * len(self.flash_imgs) * 1.15) - 1
                    if lvl >= 0:
                        self.itemconfigure(self.flash_item, state="normal",
                                           image=self.flash_imgs[min(lvl, len(self.flash_imgs) - 1)])
                    else:
                        self.itemconfigure(self.flash_item, state="hidden")
                    self.itemconfigure(self.bolt, state="normal" if on else "hidden",
                                       fill=mix("#5A6178", "#F4F1FF", self.flash))
        except tk.TclError:
            return
        spent = (time.perf_counter() - now) * 1000
        self.job = self.after(max(1, int(16 - spent)), self._tick)

    def _strike(self):
        W, H = self.W, self.H
        x, y = self.rng.uniform(W * 0.15, W * 0.65), 0.0
        pts = [x, y]
        while y < H * 0.82:
            y += self.rng.uniform(10, 20)
            x += self.rng.uniform(-12, 12)
            pts += [x, y]
        self.coords(self.bolt, *pts)
        self.tag_raise(self.bolt)
