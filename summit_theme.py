# summit_theme.py - the shared "Summit" look for all three V3 apps.
#
# Keep this file in the SAME folder as:
#   TheSummitSTAmetricToolKitV3.py, mainQuizV3.py, TheSummitEventPlannerV3.py
#
# It holds the colours, fonts, animated twilight backdrop (stars, aurora and
# mountain ridges), the pulsing summit beacon, and the custom buttons.
#
# What's new in this version
#   - Crisp on high-resolution screens: on Windows the apps now switch on DPI
#     awareness (no more blurry stretched text) and every drawing / layout size
#     is scaled to match (see px() and SCanvas below).
#   - Smoother: frame timing is based on real elapsed time, the sky is a true
#     per-pixel gradient image, stars only repaint when they change, hover
#     effects fade instead of snapping, and screens glide in.
#   - Colour: a dark indigo night with aurora-mint, violet, rose and amber.

import math
import random
import sys
import time
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk


# ----------------------------------------------------------------------
# High-DPI support. This must run before the first Tk window is created,
# which is why it sits at the top of the module that every app imports first.
# ----------------------------------------------------------------------
def _enable_hidpi():
    if sys.platform != "win32":
        return
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


_enable_hidpi()

S = 1.0          # screen scale factor (1.0 = 96 dpi). Set in setup_fonts().


def px(value):
    """Scale a 'design' pixel size to this screen (whole pixels)."""
    return int(round(value * S))


# ----------------------------------------------------------------------
# Palette: indigo night + aurora + alpenglow
# ----------------------------------------------------------------------
SKY_TOP = "#05040f"
SKY_LOW = "#1c1450"
HORIZON = "#5a2d8e"      # soft purple haze behind the ridges
BG_DEEP = "#06050f"
BG = "#0b0918"
PANEL = "#110e26"
PANEL_HI = "#1c1743"
PANEL_HOVER = "#282266"
FIELD = "#0b0920"
LINE = "#2d2766"
TEXT = "#eceafc"
MUTED = "#9d99c9"
AURORA = "#4de3c8"       # main accent (mint)
ICE = "#c8f3ff"
GLOW = "#ffbf5e"         # alpenglow (warm accent)
EMBER = "#ff7e6b"
DANGER = "#ff5c7c"
VIOLET = "#a58bff"
ROSE = "#ff7fb8"
SKYBLUE = "#5cb8ff"
INK = "#06121a"          # dark text that sits on bright buttons

UI_FONT = "Helvetica"
MONO_FONT = "Courier"
DISPLAY_FONT = "Helvetica"


def setup_fonts(root):
    """Work out the screen scale and pick the nicest fonts this computer has."""
    global UI_FONT, MONO_FONT, DISPLAY_FONT, S
    if sys.platform == "win32":
        try:
            S = max(1.0, float(root.winfo_fpixels("1i")) / 96.0)
        except tk.TclError:
            S = 1.0
    have = set(tkfont.families(root))

    def pick(options, fallback):
        for name in options:
            if name in have:
                return name
        return fallback

    UI_FONT = pick(("Segoe UI Variable Text", "Segoe UI", "SF Pro Text", "Helvetica Neue", "Ubuntu",
                    "Inter", "DejaVu Sans"), "Helvetica")
    MONO_FONT = pick(("Cascadia Code", "Consolas", "Menlo", "DejaVu Sans Mono", "Courier New"), "Courier")
    DISPLAY_FONT = pick(("Segoe UI Variable Display", "Bahnschrift", "Segoe UI Semibold", "Avenir Next",
                         "Inter Display", UI_FONT), UI_FONT)


def setup_window(root, width, height, min_width, min_height):
    """Size and centre the window (scaled for the screen, never bigger than it)."""
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    w, h = min(px(width), sw - 40), min(px(height), sh - 90)
    x, y = max(0, (sw - w) // 2), max(0, (sh - h) // 2 - 20)
    root.geometry(f"{w}x{h}+{x}+{y}")
    root.minsize(min(px(min_width), w), min(px(min_height), h))


def ui(size, weight="normal"):
    return (UI_FONT, size, weight)


def mono(size, weight="normal"):
    return (MONO_FONT, size, weight)


def display(size, weight="bold"):
    return (DISPLAY_FONT, size, weight)


# ----------------------------------------------------------------------
# Small helpers
# ----------------------------------------------------------------------
def _rgb(hex_colour):
    h = hex_colour.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def mix(c1, c2, t):
    """Blend two hex colours (t=0 -> c1, t=1 -> c2). Stands in for transparency."""
    t = max(0.0, min(1.0, t))
    a, b = _rgb(c1), _rgb(c2)
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def place_px(options):
    """Scale the pixel options of a .place() call (x, y, width, height)."""
    out = dict(options)
    for key in ("x", "y", "width", "height"):
        if key in out:
            out[key] = px(out[key])
    return out


def _alive(widget):
    try:
        return bool(widget.winfo_exists())
    except tk.TclError:
        return False


# ----------------------------------------------------------------------
# SCanvas: a canvas you draw on in 'design pixels'. Everything you draw,
# and winfo_width()/winfo_height(), is automatically scaled for the screen,
# so one drawing routine looks right (and sharp) at any resolution.
# ----------------------------------------------------------------------
class SCanvas(tk.Canvas):
    def __init__(self, master, **kw):
        for key in ("width", "height"):
            if key in kw:
                kw[key] = px(kw[key])
        super().__init__(master, **kw)

    @staticmethod
    def _scaled(args):
        if len(args) == 1 and isinstance(args[0], (list, tuple)):
            args = args[0]
        return [a * S for a in args]

    @staticmethod
    def _opts(kw):
        if "width" in kw:
            kw["width"] = kw["width"] * S
        dash = kw.get("dash")
        if isinstance(dash, (tuple, list)):
            kw["dash"] = tuple(max(1, int(round(d * S))) for d in dash)
        return kw

    def create_line(self, *args, **kw):
        return super().create_line(*self._scaled(args), **self._opts(kw))

    def create_polygon(self, *args, **kw):
        return super().create_polygon(*self._scaled(args), **self._opts(kw))

    def create_oval(self, *args, **kw):
        return super().create_oval(*self._scaled(args), **self._opts(kw))

    def create_rectangle(self, *args, **kw):
        return super().create_rectangle(*self._scaled(args), **self._opts(kw))

    def create_text(self, *args, **kw):
        return super().create_text(*self._scaled(args), **self._opts(kw))

    def coords(self, *args):
        if len(args) <= 1:
            return [v / S for v in super().coords(*args)]
        return super().coords(args[0], *self._scaled(args[1:]))

    def winfo_width(self):
        return super().winfo_width() / S

    def winfo_height(self):
        return super().winfo_height() / S


def round_rect(canvas, x1, y1, x2, y2, r=12, **kw):
    r = max(0.5, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(pts, smooth=True, **kw)


def card(master, **kw):
    """A flat 'glass' panel."""
    kw.setdefault("bg", PANEL)
    return tk.Frame(master, highlightthickness=1, highlightbackground=LINE, bd=0, **kw)


def make_entry(master, textvariable=None, width=20, font=None, justify="left"):
    return tk.Entry(master, textvariable=textvariable, width=width, font=font or ui(12),
                    bg=FIELD, fg=TEXT, insertbackground=AURORA, relief="flat", bd=0,
                    highlightthickness=px(2), highlightbackground=LINE, highlightcolor=AURORA,
                    disabledbackground=FIELD, disabledforeground=MUTED, justify=justify)


# ----------------------------------------------------------------------
# Animation helpers (time based, so they run at the same speed on any PC)
# ----------------------------------------------------------------------
def tween(widget, start, end, setter, ms=500, steps=None, slot="_tween_job"):
    """Smoothly glide from start to end, calling setter(value) on the way."""
    def cancel(_event=None):
        job = getattr(widget, slot, None)
        if job:
            try:
                widget.after_cancel(job)
            except tk.TclError:
                pass
            setattr(widget, slot, None)

    cancel()
    if not getattr(widget, "_tween_bound", False):      # stop cleanly if the widget is destroyed
        widget._tween_bound = True
        widget.bind("<Destroy>", cancel, add="+")

    t0 = time.perf_counter()

    def step():
        if not _alive(widget):
            return
        p = min(1.0, (time.perf_counter() - t0) * 1000.0 / max(1, ms))
        if p >= 1.0:
            setattr(widget, slot, None)
            setter(end)
            return
        eased = 1 - (1 - p) ** 3
        setter(start + (end - start) * eased)
        setattr(widget, slot, widget.after(12, step))

    step()


def rise(widget, dy=20, ms=300, delay=0):
    """Glide a freshly placed widget up into position."""
    try:
        base = int(float(widget.place_info().get("y", 0)))
    except (ValueError, tk.TclError):
        return
    offset = px(dy)
    widget.place_configure(y=base + offset)

    def go():
        if _alive(widget):
            tween(widget, 1.0, 0.0, lambda v: widget.place_configure(y=base + int(round(offset * v))),
                  ms=ms, slot="_rise_job")
    if delay:
        widget.after(delay, go)
    else:
        go()


def style_ttk(root):
    """Dark styling for the few ttk widgets we still use."""
    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure("Summit.Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXT,
                borderwidth=0, rowheight=px(28), font=ui(11))
    s.map("Summit.Treeview", background=[("selected", PANEL_HI)], foreground=[("selected", AURORA)])
    s.layout("Summit.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
    s.configure("Summit.Vertical.TScrollbar", background=PANEL_HI, troughcolor=PANEL,
                bordercolor=PANEL, arrowcolor=MUTED, lightcolor=PANEL_HI, darkcolor=PANEL_HI,
                gripcount=0)
    s.map("Summit.Vertical.TScrollbar", background=[("disabled", PANEL_HI), ("active", VIOLET), ("!active", PANEL_HI)])
    s.configure("Summit.TCombobox", fieldbackground=FIELD, background=PANEL_HI, foreground=TEXT,
                arrowcolor=AURORA, bordercolor=LINE, lightcolor=LINE, darkcolor=LINE,
                selectbackground=FIELD, selectforeground=TEXT)
    s.map("Summit.TCombobox", fieldbackground=[("readonly", FIELD)],
          foreground=[("readonly", TEXT)])
    root.option_add("*TCombobox*Listbox.background", FIELD)
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", PANEL_HI)
    root.option_add("*TCombobox*Listbox.selectForeground", AURORA)


# ----------------------------------------------------------------------
# The summit beacon: pulsing rings, a mountain emblem and a glowing star
# ----------------------------------------------------------------------
RING_COLOURS = (AURORA, SKYBLUE, VIOLET, ROSE)


def draw_beacon(c, cx, cy, r, t, tag="beacon"):
    c.delete(tag)
    halo_bg = "#130f33"
    # expanding rings, each a different aurora colour
    for i in range(4):
        p = ((t * 0.35) + i / 4) % 1
        rr = r * (0.75 + 0.95 * p)
        c.create_oval(cx - rr, cy - rr, cx + rr, cy + rr,
                      outline=mix(halo_bg, RING_COLOURS[i], (1 - p) * 0.8), width=2, tags=tag)
    # soft glow disc (stacked circles fake a gradient)
    for k in range(7, 0, -1):
        rr = r * (0.5 + 0.09 * k)
        c.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, outline="",
                      fill=mix("#0d0a26", "#41349a", (7 - k) / 7), tags=tag)
    # mountain emblem
    base = cy + 0.45 * r
    c.create_polygon(cx + 0.05 * r, base, cx + 0.40 * r, cy - 0.12 * r, cx + 0.82 * r, base,
                     fill="#1b1550", outline=mix(VIOLET, "#1b1550", 0.35), width=2, tags=tag)
    ax, ay = cx - 0.10 * r, cy - 0.56 * r
    c.create_polygon(cx - 0.78 * r, base, ax, ay, cx + 0.58 * r, base,
                     fill="#130f3a", outline=AURORA, width=2, tags=tag)
    c.create_polygon(ax, ay, ax - 0.20 * r, ay + 0.29 * r, ax - 0.06 * r, ay + 0.24 * r,
                     ax + 0.04 * r, ay + 0.31 * r, ax + 0.12 * r, ay + 0.24 * r,
                     ax + 0.21 * r, ay + 0.29 * r, fill=ICE, outline="", tags=tag)
    # the beacon star above the peak
    pulse = 0.5 + 0.5 * math.sin(t * 2.4)
    sy = ay - 0.30 * r
    gr = r * (0.10 + 0.07 * pulse)
    c.create_oval(ax - gr * 2.2, sy - gr * 2.2, ax + gr * 2.2, sy + gr * 2.2,
                  outline="", fill=mix("#130f33", GLOW, 0.25 + 0.2 * pulse), tags=tag)
    c.create_oval(ax - gr, sy - gr, ax + gr, sy + gr, outline="", fill=GLOW, tags=tag)


# ----------------------------------------------------------------------
# Sparks: a little celebration that can be drawn on any SCanvas
# ----------------------------------------------------------------------
class Sparks:
    COLOURS = (AURORA, ICE, GLOW, ROSE, VIOLET)

    def __init__(self, canvas):
        self.canvas = canvas
        self.particles = []
        self._last = time.perf_counter()

    def burst(self, x, y, n=45):
        rnd = random.Random()
        for _ in range(n):
            ang = rnd.random() * 6.283
            sp = 2 + rnd.random() * 5
            life = rnd.randint(30, 70)
            self.particles.append([x, y, math.cos(ang) * sp, math.sin(ang) * sp - 3,
                                   life, life, rnd.choice(self.COLOURS)])

    def step(self):
        """Move and draw the sparks. Call once per frame, after the scene is drawn."""
        now = time.perf_counter()
        k = max(0.0, min(3.0, (now - self._last) / 0.033))   # 1.0 = one old 30 fps frame
        self._last = now
        c = self.canvas
        c.delete("spark")
        alive = []
        for p in self.particles:
            p[0] += p[2] * k
            p[1] += p[3] * k
            p[3] += 0.12 * k
            p[4] -= k
            if p[4] > 0:
                alive.append(p)
                s = 1.2 + 2.4 * (p[4] / p[5])
                c.create_oval(p[0] - s, p[1] - s, p[0] + s, p[1] + s, fill=p[6], outline="", tags="spark")
        self.particles = alive


# ----------------------------------------------------------------------
# The animated backdrop: gradient sky, twinkling stars, aurora, ridges
# ----------------------------------------------------------------------
class Backdrop(SCanvas):
    """Fills the window. Put your screens on top with .place(); anything drawn
    by callbacks (see add_frame_callback) appears above the scenery.
    self.t is time in seconds, self.dt is the length of the last frame."""

    RIDGES = (  # colour, baseline (fraction of height), amplitude, seed
        ("#1b1550", 0.72, 0.16, 3),
        ("#130e38", 0.82, 0.13, 11),
        ("#0b0824", 0.92, 0.09, 29),
    )
    STAR_TINTS = ("#ffffff", "#ffffff", "#c4e8ff", "#d9ccff", "#ffe2c0")
    LEVELS = 12

    def __init__(self, master, **kw):
        super().__init__(master, bg=BG_DEEP, highlightthickness=0, bd=0, **kw)
        self.t = 0.0
        self.dt = 1 / 60
        self.motion = True
        self.w = self.h = 0
        self.stars = []
        self.star_levels = []
        self.star_palettes = [[mix(SKY_TOP, tint, 0.25 + 0.75 * i / (self.LEVELS - 1))
                               for i in range(self.LEVELS)] for tint in self.STAR_TINTS]
        self.ribbons = []
        self.sparks = Sparks(self)
        self.callbacks = []
        self.beacon = None      # (x fraction, y pixels, radius) or None
        self._sky = None
        self._job = None
        self._resize_job = None
        self._last = time.perf_counter()
        self.bind("<Configure>", self._on_resize)
        self.bind("<Destroy>", self._on_destroy)
        self._tick()

    def add_frame_callback(self, fn):
        self.callbacks.append(fn)

    def set_beacon(self, fx=None, y=0, r=60):
        self.beacon = None if fx is None else (fx, y, r)
        if fx is None:
            self.delete("beacon")

    def set_motion(self, on):
        self.motion = on

    # ---------- scenery ----------
    def _on_resize(self, event):
        self.w, self.h = event.width / S, event.height / S
        if self._resize_job:
            self.after_cancel(self._resize_job)
        # wait until the window stops resizing, then rebuild the scenery once
        self._resize_job = self.after(1 if not self.ribbons else 70, self._build)

    def _build(self):
        self._resize_job = None
        self.delete("bg")
        w, h = self.w, self.h
        if w < 10 or h < 10:
            return
        pw, ph = max(1, px(w)), max(2, px(h))

        # sky: a real per-pixel gradient (no visible bands), with a purple haze at the horizon
        rows = []
        for y in range(ph):
            f = y / (ph - 1)
            col = mix(SKY_TOP, SKY_LOW, f ** 1.5)
            col = mix(col, HORIZON, 0.38 * math.exp(-((f - 0.74) / 0.17) ** 2))
            rows.append("{%s}" % col)
        column = tk.PhotoImage(width=1, height=ph)
        column.put(" ".join(rows))
        self._sky = column.zoom(pw, 1)
        self.create_image(0, 0, anchor="nw", image=self._sky, tags="bg")

        rnd = random.Random(7)
        self.stars, self.star_levels = [], []
        for _ in range(int(w * h / 7000) + 40):
            x, y = rnd.random() * w, rnd.random() * h * 0.72
            size = rnd.choice((1, 1, 1, 1.6))
            item = self.create_oval(x, y, x + size, y + size, fill="#ffffff", outline="", tags="bg")
            self.stars.append((item, rnd.random() * 6.28, 0.6 + rnd.random() * 1.6,
                               rnd.randrange(len(self.STAR_TINTS))))
            self.star_levels.append(-1)

        # aurora ribbons: a wide soft layer with a brighter core on top
        self.ribbons = []
        specs = ((AURORA, 0.15, 0.05, 0.11, 1.0),
                 (VIOLET, 0.22, 0.045, 0.09, 1.7),
                 (ROSE, 0.28, 0.04, 0.07, 0.7))
        for n, (colour, y0, amp, thick, speed) in enumerate(specs):
            for factor, strength in ((1.0, 0.13), (0.45, 0.24)):
                item = self.create_polygon(0, 0, 0, 0, 0, 0, fill=mix(SKY_LOW, colour, strength),
                                           outline="", smooth=True, tags="bg")
                self.ribbons.append((item, y0, amp, thick, speed, n, factor))

        for colour, base, amp, seed in self.RIDGES:
            rr = random.Random(seed)
            p1, p2 = rr.random() * 6, rr.random() * 6
            pts = [-30, h + 30]
            x = -30
            while x <= w + 30:
                v = (0.62 * (1 - abs(math.sin(x / (w * 0.11) + p1))) +
                     0.30 * (1 - abs(math.sin(x / (w * 0.045) + p2))) + 0.08 * rr.random())
                pts += [x, h * base - amp * h * v]
                x += 9
            pts += [w + 30, h + 30]
            self.create_polygon(pts, fill=colour, outline="", smooth=True, splinesteps=4, tags="bg")
        self.tag_lower("bg")

    def _animate(self):
        t, w, h = self.t, self.w, self.h
        cols, levels = self.star_palettes, self.LEVELS - 0.001
        for k, (item, phase, speed, tint) in enumerate(self.stars):
            level = int((0.5 + 0.5 * math.sin(t * speed + phase)) * levels)
            if level != self.star_levels[k]:          # only repaint stars that actually changed
                self.star_levels[k] = level
                self.itemconfigure(item, fill=cols[tint][level])
        samples = 22
        for item, y0, amp, thick, speed, n, factor in self.ribbons:
            top, bottom = [], []
            for i in range(samples + 1):
                x = -0.12 * w + 1.24 * w * i / samples
                yt = h * y0 + h * amp * math.sin(x / (w * 0.18) + t * 0.5 * speed + n)
                full = h * thick * (0.65 + 0.35 * math.sin(x / (w * 0.12) - t * 0.4 * speed + n * 2))
                yt += full * (1 - factor) / 2
                top += [x, yt]
                bottom = [x, yt + full * factor] + bottom
            self.coords(item, *(top + bottom))

    def burst(self, x, y, n=45):
        self.sparks.burst(x, y, n)

    def _tick(self):
        start = time.perf_counter()
        self.dt = max(0.001, min(0.1, start - self._last))
        self._last = start
        if self.motion:
            self.t += self.dt
        if self.w > 10:
            self._animate()
            for fn in self.callbacks:
                fn(self, self.t)
            if self.beacon:
                fx, y, r = self.beacon
                draw_beacon(self, self.w * fx, y, r, self.t)
            self.sparks.step()
        cost_ms = (time.perf_counter() - start) * 1000.0
        self._job = self.after(max(4, int(16 - cost_ms)), self._tick)     # aim for ~60 frames a second

    def _on_destroy(self, _event):
        for job in (self._job, self._resize_job):
            if job:
                try:
                    self.after_cancel(job)
                except tk.TclError:
                    pass
        self._job = self._resize_job = None


# ----------------------------------------------------------------------
# A rounded, glowing button
# ----------------------------------------------------------------------
class GlowButton(SCanvas):
    KINDS = {
        "primary": dict(fill=AURORA, hover=ICE, text=INK, outline=None),
        "ghost": dict(fill=PANEL_HI, hover=PANEL_HOVER, text=TEXT, outline=LINE),
        "warm": dict(fill=GLOW, hover="#ffdca0", text="#1b1002", outline=None),
        "danger": dict(fill="#2b1126", hover="#43183a", text="#ffb6c6", outline=DANGER),
    }

    def __init__(self, master, text, command, width=170, height=42, kind="primary", font=None, bg=PANEL):
        super().__init__(master, width=width, height=height, bg=bg, highlightthickness=0, bd=0,
                         cursor="hand2")
        self.text, self.command, self.kind = text, command, kind
        self.bw, self.bh = width, height          # design pixels
        self.font = font or ui(11, "bold")
        self.enabled = True
        self._hover = 0.0
        self._target = 0.0
        self._down = False
        self._job = None
        self.bind("<Enter>", lambda e: self._set_target(1.0))
        self.bind("<Leave>", lambda e: self._set_target(0.0))
        self.bind("<Button-1>", self._press)
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<Destroy>", lambda e: self._cancel())
        self._draw()

    def _cancel(self):
        if self._job:
            try:
                self.after_cancel(self._job)
            except tk.TclError:
                pass
            self._job = None

    def _set_target(self, v):
        if not self.enabled:
            v = 0.0
        self._target = v
        if not self._job:
            self._job = self.after(12, self._anim)

    def _anim(self):
        self._job = None
        if abs(self._hover - self._target) < 0.02:
            self._hover = self._target
        else:
            self._hover += (self._target - self._hover) * 0.28
            self._job = self.after(12, self._anim)
        self._draw()

    def _press(self, _e):
        if self.enabled:
            self._down = True
            self._draw()

    def _release(self, e):
        was_down, self._down = self._down, False
        if self.enabled and was_down and 0 <= e.x / S <= self.bw and 0 <= e.y / S <= self.bh:
            self._draw()
            if self.command:
                self.command()
        elif self.enabled:
            self._draw()

    def _draw(self):
        self.delete("all")
        k = self.KINDS[self.kind]
        if self.enabled:
            fill = mix(k["fill"], k["hover"], self._hover)
            if self._down:
                fill = mix(fill, "#000000", 0.2)
            outline = k["outline"]
            if outline:
                outline = mix(outline, VIOLET, self._hover)
            text = k["text"]
        else:
            fill, outline, text = FIELD, LINE, MUTED
        r = min(12, self.bh / 2.6)
        round_rect(self, 2, 2, self.bw - 2, self.bh - 2, r=r, fill=fill, outline=outline or fill, width=1)
        if self.enabled and not k["outline"]:        # a faint highlight along the top edge
            self.create_line(r + 3, 3.5, self.bw - r - 3, 3.5, fill=mix(fill, "#ffffff", 0.22), width=1)
        self.create_text(self.bw / 2, self.bh / 2, text=self.text, fill=text, font=self.font)

    def set_text(self, text):
        self.text = text
        self._draw()

    def set_enabled(self, enabled):
        self.enabled = enabled
        self.configure(cursor="hand2" if enabled else "arrow")
        self._hover = self._target = 0.0
        self._down = False
        self._draw()
