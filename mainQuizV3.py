# The Summit Python Quiz - V3 "Ascent" edition
#
# Same quiz logic as V2 (3 lives, easy / medium / hard modules) with a brand
# new interface: every question is a camp on a mountain trail and your climber
# moves up towards the summit as you answer.
#
# New: you can quit in the middle of a quiz - press the Quit button (top right)
# or the Esc key, then choose to keep climbing, go back to the level menu, or
# exit the app.
#
# Keep this file in the SAME folder as: easy.py, medium.py, hard.py and
# summit_theme.py

import math
import tkinter as tk

import summit_theme as st
from easy import easy_questions
from medium import medium_questions
from hard import hard_questions

START_LIVES = 3

LEVELS = {
    "Level 1: Easy": ("Easy", easy_questions),
    "Level 2: Medium": ("Medium", medium_questions),
    "Level 3: Hard": ("Hard", hard_questions),
}

# Looks only: (route name, altitude, number of peaks, accent colour)
LEVEL_STYLE = {
    "Level 1: Easy": ("BASE CAMP", "1,200 m", 1, st.AURORA),
    "Level 2: Medium": ("THE RIDGE", "2,800 m", 2, st.VIOLET),
    "Level 3: Hard": ("THE SUMMIT", "4,100 m", 3, st.ROSE),
}

# each answer letter gets its own colour
OPTION_COLOURS = {"A": st.AURORA, "B": st.SKYBLUE, "C": st.GLOW, "D": st.ROSE}

TRAIL_W = 150
MAIN_X = 190


# ----------------------------------------------------------------------
# Small custom widgets
# ----------------------------------------------------------------------
class ProgressBar(st.SCanvas):
    """A slim bar that glides to its new value."""

    def __init__(self, master, accent, bg=st.PANEL):
        super().__init__(master, height=8, bg=bg, highlightthickness=0, bd=0)
        self.accent = accent
        self.shown, self.maximum = 0.0, 1
        self.bind("<Configure>", lambda e: self.redraw())

    def set(self, value, maximum):
        self.maximum = max(1, maximum)

        def setter(v):
            self.shown = v
            self.redraw()
        st.tween(self, self.shown, value, setter, ms=450)

    def redraw(self):
        self.delete("all")
        w = self.winfo_width()
        st.round_rect(self, 0, 0, w, 8, r=4, fill=st.FIELD, outline="")
        fill = w * self.shown / self.maximum
        if fill > 10:
            st.round_rect(self, 0, 0, fill, 8, r=4, fill=self.accent, outline="")
            st.round_rect(self, max(0, fill - 26), 0, fill, 8, r=4,
                          fill=st.mix(self.accent, st.ICE, 0.55), outline="")


class OptionRow(tk.Frame):
    """One multiple-choice answer: a letter badge and the text."""

    def __init__(self, master, letter, text, command):
        super().__init__(master, bg=st.FIELD, highlightthickness=1, highlightbackground=st.LINE,
                         cursor="hand2")
        self.letter, self.command, self.locked = letter, command, False
        self.colour = OPTION_COLOURS.get(letter, st.AURORA)
        self._v = 0.0
        self.badge = tk.Label(self, text=letter, width=3, font=st.ui(12, "bold"),
                              bg=st.PANEL_HI, fg=self.colour)
        self.badge.pack(side="left", fill="y")
        self.label = tk.Label(self, text=text, font=st.ui(12), bg=st.FIELD, fg=st.TEXT,
                              anchor="w", justify="left", padx=st.px(14), pady=st.px(10),
                              wraplength=st.px(560))
        self.label.pack(side="left", fill="x", expand=True)
        self.parts = (self, self.badge, self.label)
        for w in self.parts:
            w.bind("<Enter>", lambda e: self._hover(True))
            w.bind("<Leave>", self._leave)
            w.bind("<Button-1>", lambda e: self.command(self.letter))
        self.bind("<Configure>", lambda e: self.label.config(wraplength=max(st.px(200), e.width - st.px(90))))

    def _leave(self, event):
        under = self.winfo_containing(event.x_root, event.y_root)
        if under in self.parts:
            return
        self._hover(False)

    def _hover(self, on):
        if self.locked:
            return
        st.tween(self, self._v, 1.0 if on else 0.0, self._apply, ms=150, slot="_hv_job")

    def _apply(self, v):
        self._v = v
        if self.locked:
            return
        shade = st.mix(st.FIELD, st.PANEL_HI, 0.8 * v)
        self.config(highlightbackground=st.mix(st.LINE, self.colour, v), bg=shade)
        self.label.config(bg=shade)
        self.badge.config(bg=st.mix(st.PANEL_HI, self.colour, 0.28 * v))

    def mark(self, state):
        """state: 'right', 'wrong' or 'dim'"""
        self.locked = True
        self.config(cursor="arrow")
        self.label.config(cursor="arrow")
        self.badge.config(cursor="arrow")
        if state == "right":
            bg, edge, badge_bg, badge_fg = st.mix(st.FIELD, st.AURORA, 0.22), st.AURORA, st.AURORA, st.INK
        elif state == "wrong":
            bg, edge, badge_bg, badge_fg = st.mix(st.FIELD, st.DANGER, 0.22), st.DANGER, st.DANGER, "#1a0508"
        else:
            bg, edge, badge_bg, badge_fg = st.FIELD, st.LINE, st.PANEL, st.MUTED
        self.config(bg=bg, highlightbackground=edge)
        self.label.config(bg=bg, fg=st.TEXT if state != "dim" else st.MUTED)
        self.badge.config(bg=badge_bg, fg=badge_fg)


class LevelCard(tk.Frame):
    """A route card on the start screen."""

    def __init__(self, master, level_key, count, command):
        route, altitude, peaks, accent = LEVEL_STYLE[level_key]
        super().__init__(master, bg=st.PANEL, highlightthickness=2, highlightbackground=st.LINE,
                         cursor="hand2", width=st.px(250), height=st.px(205))
        self.pack_propagate(False)
        self.accent, self.command, self.level_key = accent, command, level_key
        self._v = 0.0

        self.art = st.SCanvas(self, width=246, height=70, bg=st.PANEL, highlightthickness=0)
        self.art.pack(pady=(st.px(8), 0))
        self._draw_peaks(peaks)
        self.route = tk.Label(self, text=route, font=st.ui(9, "bold"), fg=accent, bg=st.PANEL)
        self.route.pack(anchor="w", padx=st.px(18), pady=(st.px(8), 0))
        self.title = tk.Label(self, text=level_key, font=st.display(15), fg=st.TEXT, bg=st.PANEL)
        self.title.pack(anchor="w", padx=st.px(18))
        self.meta = tk.Label(self, text=f"{count} question{'s' if count != 1 else ''}  -  {altitude}", font=st.ui(10),
                             fg=st.MUTED, bg=st.PANEL)
        self.meta.pack(anchor="w", padx=st.px(18), pady=(st.px(2), 0))
        self.parts = (self, self.art, self.route, self.title, self.meta)
        for w in self.parts:
            w.bind("<Enter>", lambda e: self._set(True))
            w.bind("<Leave>", self._leave)
            w.bind("<Button-1>", lambda e: self.command(self.level_key))

    def _draw_peaks(self, n):
        c = self.art
        c.delete("all")
        c.create_line(10, 62, 236, 62, fill=st.LINE)
        widths = 70
        start = 123 - (n * widths) / 2 + 6
        for k in range(n):
            height = 26 + 14 * k + (8 if n == 3 and k == 2 else 0)
            x0 = start + k * (widths - 14)
            c.create_polygon(x0, 62, x0 + widths / 2, 62 - height, x0 + widths, 62,
                             fill=st.mix(st.PANEL, self.accent, 0.35), outline=self.accent, width=2)
        # a small star above the tallest peak
        tx = start + (n - 1) * (widths - 14) + widths / 2
        ty = 62 - (26 + 14 * (n - 1) + (8 if n == 3 else 0)) - 8
        c.create_oval(tx - 3, ty - 3, tx + 3, ty + 3, fill=st.GLOW, outline="")

    def _leave(self, event):
        under = self.winfo_containing(event.x_root, event.y_root)
        if under is not None and str(under).startswith(str(self)):
            return
        self._set(False)

    def _set(self, on):
        st.tween(self, self._v, 1.0 if on else 0.0, self._apply, ms=170, slot="_hv_job")

    def _apply(self, v):
        self._v = v
        bg = st.mix(st.PANEL, st.PANEL_HI, v)
        self.config(highlightbackground=st.mix(st.LINE, self.accent, v), bg=bg)
        for w in self.parts[1:]:
            w.config(bg=bg)
        self.title.config(fg=st.mix(st.TEXT, st.ICE, v))


# ----------------------------------------------------------------------
# The app
# ----------------------------------------------------------------------
class QuizApp(tk.Tk):
    def __init__(self):
        super().__init__()
        st.setup_fonts(self)
        self.title("The Summit - Python Quiz")
        st.setup_window(self, 1000, 700, 940, 660)
        self.configure(bg=st.BG_DEEP)

        self.bg = st.Backdrop(self)
        self.bg.pack(fill="both", expand=True)
        self.bg.add_frame_callback(self._frame)
        self.bg.bind("<Configure>", lambda e: self._relayout(), add="+")

        self.live = []            # widgets of the current screen
        self.trail = None
        self.relayout = None
        self.climb = 0.0
        self.dialog = None        # the "quit?" box, when it is open
        self.paused = False

        # quiz state
        self.level_name = ""
        self.level_key = ""
        self.items = []
        self.results = []
        self.index = 0
        self.score = 0
        self.lives = START_LIVES
        self.streak = 0
        self.answered = False
        self.option_buttons = {}
        self.entry = None

        self.show_start()

    # ---------- helpers ----------
    def clear(self):
        self.unbind("<Key>")
        self.bg.delete("screen")
        self.bg.set_beacon(None)
        for w in self.live:
            w.destroy()
        self.live = []
        self.trail = None
        self.relayout = None
        self.option_buttons = {}
        self.entry = None
        self.dialog = None
        self.paused = False

    def put(self, widget, **place):
        widget.place(**st.place_px(place))
        self.live.append(widget)
        return widget

    def _relayout(self):
        if self.relayout:
            self.relayout()

    # ---------- start screen ----------
    def show_start(self):
        self.clear()
        self.bg.set_beacon(0.5, 108, 48)
        for i, (label, (_, questions)) in enumerate(LEVELS.items()):
            card = LevelCard(self.bg, label, len(questions), self.start_quiz)
            self.put(card, relx=0.5, x=(i - 1) * 272, y=345, anchor="n")
            st.rise(card, dy=26, ms=380, delay=70 * i)
        quit_card = st.card(self.bg)
        self.put(quit_card, relx=0.5, y=596, anchor="n")
        st.GlowButton(quit_card, "Quit", self.destroy, width=120, height=38, kind="ghost").pack(
            padx=st.px(8), pady=st.px(8))
        st.rise(quit_card, dy=26, ms=380, delay=240)

        def draw_text():
            self.bg.delete("screen")
            cx = self.bg.winfo_width() / 2
            self.bg.create_text(cx, 202, text="T H E     S U M M I T", fill=st.AURORA,
                                font=st.ui(11, "bold"), tags="screen")
            self.bg.create_text(cx, 240, text="Welcome to Python Quiz!", fill=st.TEXT,
                                font=st.display(30), tags="screen")
            self.bg.create_text(cx, 282, text="This quiz is designed to test your coding knowledge.",
                                fill=st.MUTED, font=st.ui(12), tags="screen")
            self.bg.create_text(cx, 306, text=f"You have {START_LIVES} lives. Good luck!",
                                fill=st.GLOW, font=st.ui(12, "bold"), tags="screen")
            self.bg.create_text(cx, 576, text="Which difficulty would you like to play on?",
                                fill=st.MUTED, font=st.ui(11), tags="screen")
        draw_text()
        self.relayout = draw_text

    # ---------- starting / resetting a quiz ----------
    def start_quiz(self, level_key):
        self.level_key = level_key
        self.level_name, questions = LEVELS[level_key]
        self.items = list(questions.items())
        self.results = [None] * len(self.items)
        self.index = 0
        self.climb = 0.0
        self.score = 0
        self.lives = START_LIVES
        self.streak = 0
        self.show_question()

    # ---------- question screen ----------
    def show_question(self):
        self.clear()
        self.answered = False
        question, data = self.items[self.index]
        route, _, _, accent = LEVEL_STYLE[self.level_key]

        # the trail (left)
        self.trail = st.SCanvas(self.bg, bg=st.PANEL, highlightthickness=1, highlightbackground=st.LINE)
        self.put(self.trail, x=26, rely=0.05, width=TRAIL_W, relheight=0.9)
        self.sparks = st.Sparks(self.trail)

        # the main card (right)
        self.main = st.card(self.bg)
        self.put(self.main, x=MAIN_X, rely=0.05, relwidth=1, width=-(MAIN_X + 26), relheight=0.9)
        st.rise(self.main, dy=14, ms=240)
        body = tk.Frame(self.main, bg=st.PANEL)
        body.pack(fill="both", expand=True, padx=st.px(28), pady=st.px(22))

        # header: route + question number, and the stats + Quit button on the right
        header = tk.Frame(body, bg=st.PANEL)
        header.pack(fill="x")
        left = tk.Frame(header, bg=st.PANEL)
        left.pack(side="left")
        tk.Label(left, text=f"{route}  -  {self.level_name.upper()}", font=st.ui(9, "bold"),
                 fg=accent, bg=st.PANEL).pack(anchor="w")
        tk.Label(left, text=f"Question {self.index + 1} of {len(self.items)}", font=st.display(17),
                 fg=st.TEXT, bg=st.PANEL).pack(anchor="w")
        stats = tk.Frame(header, bg=st.PANEL)
        stats.pack(side="right")
        self.score_lbl = tk.Label(stats, font=st.ui(11, "bold"), fg=st.TEXT, bg=st.PANEL)
        self.score_lbl.grid(row=0, column=0, padx=(0, st.px(18)))
        self.streak_lbl = tk.Label(stats, font=st.ui(11, "bold"), fg=st.GLOW, bg=st.PANEL)
        self.streak_lbl.grid(row=0, column=1, padx=(0, st.px(18)))
        self.lives_lbl = tk.Label(stats, font=st.ui(14, "bold"), fg=st.EMBER, bg=st.PANEL)
        self.lives_lbl.grid(row=0, column=2)
        self.quit_btn = st.GlowButton(stats, "Quit", self.confirm_quit, width=76, height=34, kind="danger",
                                      font=st.ui(10, "bold"))
        self.quit_btn.grid(row=0, column=3, padx=(st.px(20), 0))
        self.refresh_stats()

        self.bar = ProgressBar(body, accent)
        self.bar.pack(fill="x", pady=(st.px(14), st.px(18)))
        self.bar.shown = self.index
        self.bar.set(self.index + (0 if not self.answered else 1), len(self.items))

        # the question itself (can contain line breaks for code)
        qbox = tk.Frame(body, bg=st.FIELD)
        qbox.pack(fill="x", pady=(0, st.px(14)))
        tk.Frame(qbox, bg=accent, width=st.px(4)).pack(side="left", fill="y")
        qlabel = tk.Label(qbox, text=question, font=st.mono(13), fg=st.TEXT, bg=st.FIELD,
                          justify="left", anchor="w", padx=st.px(16), pady=st.px(14), wraplength=st.px(560))
        qlabel.pack(side="left", fill="x", expand=True)
        qbox.bind("<Configure>", lambda e: qlabel.config(wraplength=max(st.px(200), e.width - st.px(60))))

        self.option_buttons = {}
        self.entry = None
        if "options" in data:
            for line in data["options"].split("\n"):
                letter = line.split(".")[0].strip().upper()
                text = line.split(".", 1)[1].strip() if "." in line else line
                row = OptionRow(body, letter, text, self.submit)
                row.pack(fill="x", pady=st.px(4))
                self.option_buttons[letter] = row
        else:
            row = tk.Frame(body, bg=st.PANEL)
            row.pack(fill="x", pady=st.px(4))
            self.answer_var = tk.StringVar()
            self.entry = st.make_entry(row, self.answer_var, font=st.ui(13))
            self.entry.pack(side="left", fill="x", expand=True, ipady=st.px(8))
            self.entry.focus()
            self.submit_btn = st.GlowButton(row, "Submit", lambda: self.submit(self.answer_var.get()),
                                            width=110, height=40)
            self.submit_btn.pack(side="left", padx=(st.px(10), 0))

        self.feedback = tk.Label(body, text="", font=st.ui(12, "bold"), fg=st.TEXT, bg=st.PANEL,
                                 justify="left", anchor="w", wraplength=st.px(560))
        self.feedback.pack(fill="x", pady=(st.px(14), 0))
        body.bind("<Configure>", lambda e: self.feedback.config(wraplength=max(st.px(200), e.width - st.px(10))))

        bottom = tk.Frame(body, bg=st.PANEL)
        bottom.pack(side="bottom", fill="x")
        hint = "Press A, B, C or D to answer" if "options" in data else "Press Enter to submit"
        tk.Label(bottom, text=hint + "  -  Enter for next  -  Esc to quit", font=st.ui(9), fg=st.MUTED,
                 bg=st.PANEL).pack(side="left")
        self.next_btn = st.GlowButton(bottom, "Next question", self.next_step, width=170, height=42)
        self.next_btn.pack(side="right")
        self.next_btn.set_enabled(False)

        self.bind("<Key>", self.on_key)

    def on_key(self, event):
        if event.keysym == "Escape":
            if self.dialog is not None:
                self.cancel_quit()
            else:
                self.confirm_quit()
            return
        if self.paused:
            return
        if event.keysym in ("Return", "KP_Enter"):
            if self.answered:
                self.next_step()
            elif self.entry is not None:
                self.submit(self.answer_var.get())
        elif not self.answered and self.entry is None and event.char.upper() in self.option_buttons:
            self.submit(event.char.upper())

    def refresh_stats(self):
        self.score_lbl.config(text=f"Score  {self.score}")
        self.streak_lbl.config(text=f"Streak  {self.streak}" if self.streak >= 2 else "")
        self.lives_lbl.config(text="▲" * self.lives + "△" * (START_LIVES - self.lives))

    # ---------- quitting in the middle of a quiz ----------
    def confirm_quit(self):
        """Pause the quiz and ask what to do."""
        if self.paused or self.trail is None:
            return
        self.paused = True
        dlg = st.card(self.bg)
        dlg.config(highlightbackground=st.VIOLET, highlightthickness=2)
        self.dialog = dlg
        inner = tk.Frame(dlg, bg=st.PANEL)
        inner.pack(padx=st.px(40), pady=st.px(28))
        tk.Label(inner, text="Leave the climb?", font=st.display(22), fg=st.TEXT, bg=st.PANEL).pack()
        tk.Label(inner, justify="center", font=st.ui(11), fg=st.MUTED, bg=st.PANEL,
                 text=f"You are at camp {self.index + 1} of {len(self.items)} with a score of {self.score}.\n"
                      "If you quit now, this attempt will end.").pack(pady=(st.px(8), st.px(18)))
        st.GlowButton(inner, "Keep climbing", self.cancel_quit, width=280, height=44).pack(pady=st.px(4))
        st.GlowButton(inner, "Quit to the level menu", self.quit_to_menu, width=280, height=42,
                      kind="ghost").pack(pady=st.px(4))
        st.GlowButton(inner, "Exit the app", self.destroy, width=280, height=40,
                      kind="danger").pack(pady=st.px(4))
        self.put(dlg, relx=0.5, rely=0.5, anchor="center")
        dlg.lift()
        dlg.focus_set()
        st.rise(dlg, dy=18, ms=220)

    def cancel_quit(self):
        if self.dialog is not None:
            self.dialog.destroy()
            if self.dialog in self.live:
                self.live.remove(self.dialog)
        self.dialog = None
        self.paused = False
        if self.entry is not None and not self.answered:
            self.entry.focus_set()

    def quit_to_menu(self):
        self.show_start()          # clear() closes the box and resets the pause

    # ---------- checking answers ----------
    def submit(self, answer):
        if self.answered or self.paused:
            return
        _, data = self.items[self.index]
        correct_answer = data["answer"]

        if "options" in data:
            given = answer.strip().upper()
            is_correct = given == correct_answer.upper()
        else:
            given = answer.strip().lower()
            if not given:
                self.feedback.config(text="Please type an answer first.", fg=st.DANGER)
                return
            is_correct = given == correct_answer.lower()

        self.answered = True
        self.results[self.index] = is_correct

        if is_correct:
            self.score += 1
            self.streak += 1
            self.feedback.config(text="Correct answer!", fg=st.AURORA)
            x, y = self.camp_points(self.trail.winfo_width(), self.trail.winfo_height())[self.index]
            self.sparks.burst(x, y, 40)
        else:
            self.lives -= 1
            self.streak = 0
            self.feedback.config(text=f"Incorrect answer. The correct answer was: {correct_answer}",
                                 fg=st.DANGER)
            self.shake()

        # colour the option rows / lock the typing box
        if "options" in data:
            for letter, row in self.option_buttons.items():
                if letter == correct_answer.upper():
                    row.mark("right")
                elif letter == given:
                    row.mark("wrong")
                else:
                    row.mark("dim")
        else:
            self.entry.config(state="disabled")
            self.submit_btn.set_enabled(False)

        self.refresh_stats()
        self.bar.set(self.index + 1, len(self.items))

        # decide what the next button should say
        if self.lives == 0:
            self.next_btn.set_text("Continue")
        elif self.index + 1 >= len(self.items):
            self.next_btn.set_text("See results")
        self.next_btn.set_enabled(True)

    def shake(self):
        offsets = [10, -10, 7, -7, 4, -4, 0]
        main = self.main

        def step(i):
            if i < len(offsets) and st._alive(main):
                main.place_configure(x=st.px(MAIN_X + offsets[i]))
                self.after(32, step, i + 1)
        step(0)

    def next_step(self):
        if not self.answered or self.paused:
            return
        if self.lives == 0:
            self.show_end(game_over=True)
        elif self.index + 1 >= len(self.items):
            self.show_end(game_over=False)
        else:
            self.index += 1
            self.show_question()

    # ---------- the trail ----------
    def camp_points(self, w, h):
        n = len(self.items)
        top, bottom = 100, h - 52
        pts = []
        for i in range(n):
            f = i / (n - 1) if n > 1 else 0
            pts.append((w / 2 + 32 * math.sin(i * 1.25), bottom - (bottom - top) * f))
        return pts

    def _frame(self, _bg, t):
        if self.trail is None or not st._alive(self.trail):
            return
        c = self.trail
        w, h = c.winfo_width(), c.winfo_height()
        if w < 30 or h < 100:
            return
        accent = LEVEL_STYLE[self.level_key][3]
        c.delete("all")
        pts = self.camp_points(w, h)
        n = len(pts)
        self.climb += (self.index - self.climb) * (1 - math.exp(-7.0 * self.bg.dt))   # glide, any frame rate

        # summit emblem at the top
        c.create_polygon(w / 2 - 34, 66, w / 2, 20, w / 2 + 34, 66, fill=st.PANEL_HI,
                         outline=accent, width=2)
        c.create_polygon(w / 2, 20, w / 2 - 11, 38, w / 2 - 3, 35, w / 2 + 3, 40, w / 2 + 11, 38, fill=st.ICE)
        pulse = 0.5 + 0.5 * math.sin(t * 2.4)
        c.create_oval(w / 2 - 3 - 2 * pulse, 12 - 2 * pulse, w / 2 + 3 + 2 * pulse, 12 + 2 * pulse + 6,
                      fill=st.GLOW, outline="")
        c.create_text(w / 2, 78, text="SUMMIT", fill=st.MUTED, font=st.ui(8, "bold"))
        c.create_text(w / 2, h - 22, text="BASE CAMP", fill=st.MUTED, font=st.ui(8, "bold"))

        # the path: faint all the way, bright up to the climber
        if n > 1:
            flat = [v for p in pts for v in p]
            c.create_line(*flat, fill=st.LINE, width=3, smooth=True, dash=(5, 5))
            upto = int(self.climb)
            part = [v for p in pts[:upto + 1] for v in p]
            i0 = min(upto, n - 1)
            if i0 < n - 1:
                f = self.climb - i0
                part += [pts[i0][0] + (pts[i0 + 1][0] - pts[i0][0]) * f,
                         pts[i0][1] + (pts[i0 + 1][1] - pts[i0][1]) * f]
            if len(part) >= 4:
                c.create_line(*part, fill=accent, width=3, smooth=True)

        # camps
        for i, (x, y) in enumerate(pts):
            result = self.results[i] if i < len(self.results) else None
            if result is True:
                c.create_oval(x - 7, y - 7, x + 7, y + 7, fill=st.AURORA, outline=st.ICE)
            elif result is False:
                c.create_oval(x - 7, y - 7, x + 7, y + 7, fill=st.EMBER, outline="#ffd0c4")
            else:
                c.create_oval(x - 6, y - 6, x + 6, y + 6, fill=st.PANEL_HI, outline=st.LINE, width=2)
            if n <= 16:
                side = 1 if math.sin(i * 1.25) >= 0 else -1
                c.create_text(x + side * 20, y, text=str(i + 1), fill=st.MUTED, font=st.ui(8))

        # the climber
        i0 = max(0, min(int(self.climb), n - 1))
        i1 = min(i0 + 1, n - 1)
        f = self.climb - i0
        cx = pts[i0][0] + (pts[i1][0] - pts[i0][0]) * f
        cy = pts[i0][1] + (pts[i1][1] - pts[i0][1]) * f
        r = 11 + 3 * pulse
        c.create_oval(cx - r, cy - r, cx + r, cy + r, outline=st.mix(st.PANEL, st.GLOW, 0.7), width=2)
        c.create_oval(cx - 6, cy - 6, cx + 6, cy + 6, fill=st.GLOW, outline=st.ICE)
        self.sparks.step()

    # ---------- end screen ----------
    def show_end(self, game_over):
        self.clear()
        total = len(self.items)
        self.bg.set_beacon(0.5, 108, 48)

        panel = st.card(self.bg)
        self.put(panel, relx=0.5, y=205, anchor="n", width=520, height=420)
        st.rise(panel, dy=24, ms=360)
        inner = tk.Frame(panel, bg=st.PANEL)
        inner.pack(fill="both", expand=True, padx=st.px(30), pady=st.px(24))

        if game_over:
            title, sub, colour = "Game over", "You ran out of lives.", st.EMBER
            detail = f"You turned back at camp {self.index + 1} of {total}."
        else:
            title, sub, colour = "Quiz complete!", "Well done for finishing the quiz.", st.AURORA
            detail = "You reached the summit."
        tk.Label(inner, text=title, font=st.display(28), fg=colour, bg=st.PANEL).pack()
        tk.Label(inner, text=sub, font=st.ui(12), fg=st.MUTED, bg=st.PANEL).pack(pady=(st.px(2), 0))
        tk.Label(inner, text=detail, font=st.ui(10), fg=st.MUTED, bg=st.PANEL).pack()

        score_lbl = tk.Label(inner, text="", font=st.display(20), fg=st.TEXT, bg=st.PANEL)
        score_lbl.pack(pady=(st.px(16), 0))
        st.tween(score_lbl, 0, self.score,
                 lambda v: score_lbl.config(text=f"Final score: {round(v)} / {total}"), ms=700)
        ratio = self.score / total if total else 0
        rank = ("Summiteer" if ratio >= 0.9 else "Ridge Runner" if ratio >= 0.7
                else "Trail Walker" if ratio >= 0.4 else "Base Camper")
        tk.Label(inner, text=f"{round(ratio * 100)}% correct   -   Rank: {rank}", font=st.ui(11, "bold"),
                 fg=st.GLOW, bg=st.PANEL).pack(pady=(st.px(4), st.px(12)))
        tk.Label(inner, text="Would you like to restart?", font=st.ui(11), fg=st.MUTED,
                 bg=st.PANEL).pack(pady=(0, st.px(8)))
        st.GlowButton(inner, "Play again (same level)", lambda: self.start_quiz(self.level_key),
                      width=260, height=42).pack(pady=st.px(4))
        st.GlowButton(inner, "Choose a different level", self.show_start, width=260, height=42,
                      kind="ghost").pack(pady=st.px(4))
        st.GlowButton(inner, "Quit", self.destroy, width=120, height=36, kind="danger").pack(pady=(st.px(8), 0))

        if not game_over:
            for fx, delay in ((0.3, 100), (0.7, 350), (0.5, 650)):
                self.after(delay, lambda fx=fx: self.bg.burst(self.bg.winfo_width() * fx, 150, 55))


if __name__ == "__main__":
    QuizApp().mainloop()
