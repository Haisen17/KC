import tkinter as tk
import time
import json
import os
import winsound

# ── 配置 ──────────────────────────────────────────
CONFIG_FILE = os.path.join(os.path.dirname(__file__), "pomodoro_config.json")
DEFAULT_CONFIG = {
    "work": 25,
    "short_break": 5,
    "long_break": 15,
    "long_break_interval": 4,
}

STATUS_WORK = "work"
STATUS_SHORT = "short_break"
STATUS_LONG = "long_break"

BTN_START = "▶  开始"
BTN_PAUSE = "⏸  暂停"
BTN_RESUME = "▶  继续"

COLOR = {
    "bg": "#1a1a2e",
    "surface": "#16213e",
    "card": "#1f3050",
    "card_hover": "#2a4068",
    "fg": "#eaeaea",
    "fg_muted": "#8899bb",
    "work": "#ff6b6b",
    "break": "#51cf66",
}


def load_config():
    try:
        with open(CONFIG_FILE, encoding="utf-8") as f:
            return {**DEFAULT_CONFIG, **json.load(f)}
    except (FileNotFoundError, json.JSONDecodeError):
        return DEFAULT_CONFIG.copy()


def save_config(cfg):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)


def fmt(seconds):
    m, s = divmod(int(seconds), 60)
    return f"{m:02d}:{s:02d}"


# ── 应用 ──────────────────────────────────────────
class PomodoroApp:
    def __init__(self):
        self.config = load_config()
        self.root = tk.Tk()
        self.root.title("番茄钟")
        self.root.geometry("400x560")
        self.root.configure(bg=COLOR["bg"])
        self.root.resizable(False, False)

        self.phase = STATUS_WORK
        self._phase_total = self.config["work"] * 60
        self.remaining = self._phase_total
        self.running = False
        self.paused = False
        self.completed = 0
        self._timer = None
        self._last_tick = None

        self._base_height = 560
        self.always_on_top = tk.BooleanVar(value=True)

        self._build()
        self._update_ui()
        self._bind_keys()
        self.root.attributes("-topmost", True)

    def _build(self):
        root = self.root
        main = tk.Frame(root, bg=COLOR["bg"])
        main.pack(fill="both", expand=True)
        top_bar = tk.Frame(main, bg=COLOR["work"], height=3)
        top_bar.pack(fill="x")
        self.top_bar = top_bar

        self.status_lbl = tk.Label(
            main,
            text="FOCUS",
            font=("Segoe UI", 11, "normal"),
            bg=COLOR["bg"],
            fg=COLOR["fg_muted"],
        )
        self.status_lbl.pack(pady=(28, 0))

        self.count_lbl = tk.Label(
            main,
            text="🍅  0",
            font=("Segoe UI", 12),
            bg=COLOR["bg"],
            fg=COLOR["fg_muted"],
        )
        self.count_lbl.pack(pady=(4, 12))

        c_size = 280
        self.cv = tk.Canvas(
            main,
            width=c_size,
            height=c_size,
            bg=COLOR["bg"],
            highlightthickness=0,
        )
        self.cv.pack()
        self.cx = self.cy = c_size // 2
        self.radius = 110
        self.ring_width = 10

        self.bg_ring = self.cv.create_oval(
            self.cx - self.radius,
            self.cy - self.radius,
            self.cx + self.radius,
            self.cy + self.radius,
            outline=COLOR["card"],
            width=self.ring_width,
        )

        self.progress_arc = self.cv.create_arc(
            self.cx - self.radius,
            self.cy - self.radius,
            self.cx + self.radius,
            self.cy + self.radius,
            start=90,
            extent=0,
            outline=COLOR["work"],
            width=self.ring_width,
            style="arc",
        )

        self.time_text = self.cv.create_text(
            self.cx, self.cy,
            text="25:00",
            font=("Segoe UI", 52, "bold"),
            fill=COLOR["fg"],
        )

        dot_frame = tk.Frame(main, bg=COLOR["bg"])
        dot_frame.pack(pady=(14, 0))
        self.dots = []
        for _ in range(4):
            d = tk.Canvas(dot_frame, width=10, height=10, bg=COLOR["bg"], highlightthickness=0)
            oid = d.create_oval(1, 1, 9, 9, outline=COLOR["card"], width=1.5)
            d.pack(side="left", padx=4)
            self.dots.append((d, oid))

        btn_frame = tk.Frame(main, bg=COLOR["bg"])
        btn_frame.pack(pady=(22, 0))

        self.start_btn = self._mkbtn(
            btn_frame, BTN_START, self._toggle, COLOR["work"], 120
        )
        self.start_btn.pack(side="left", padx=5)

        self.reset_btn = self._mkbtn(
            btn_frame, "↺  重置", self._reset, COLOR["card_hover"], 100
        )
        self.reset_btn.pack(side="left", padx=5)

        self.setting_btn = self._mkbtn(
            btn_frame, "⚙", self._toggle_settings, COLOR["card_hover"], 44
        )
        self.setting_btn.pack(side="left", padx=5)

        self.settings_frm = tk.Frame(main, bg=COLOR["surface"], padx=20, pady=16)
        self._settings_visible = False

        title_row = tk.Frame(self.settings_frm, bg=COLOR["surface"])
        title_row.pack(fill="x", pady=(0, 10))
        tk.Label(
            title_row,
            text="⚙  设置",
            font=("Segoe UI", 12, "bold"),
            bg=COLOR["surface"],
            fg=COLOR["fg"],
        ).pack(side="left")

        fields = [
            ("工作时间（分）", "work"),
            ("短休息（分）", "short_break"),
            ("长休息（分）", "long_break"),
            ("长休息间隔（次）", "long_break_interval"),
        ]
        self._setting_vars = {}
        for label, key in fields:
            row = tk.Frame(self.settings_frm, bg=COLOR["surface"])
            row.pack(fill="x", pady=3)
            tk.Label(
                row,
                text=label,
                font=("Segoe UI", 10),
                bg=COLOR["surface"],
                fg=COLOR["fg_muted"],
            ).pack(side="left")
            var = tk.StringVar(value=str(self.config[key]))
            self._setting_vars[key] = var
            entry = tk.Entry(
                row,
                textvariable=var,
                width=5,
                font=("Segoe UI", 11),
                bg=COLOR["bg"],
                fg=COLOR["fg"],
                relief="flat",
                bd=0,
                insertbackground=COLOR["fg"],
                justify="center",
            )
            entry.pack(side="right")

        top_row = tk.Frame(self.settings_frm, bg=COLOR["surface"])
        top_row.pack(fill="x", pady=(10, 0))
        self.top_cb = tk.Canvas(top_row, width=18, height=18, bg=COLOR["surface"], highlightthickness=0)
        self.top_cb.pack(side="left")
        self._cb_box = self.top_cb.create_rectangle(2, 2, 17, 17, outline=COLOR["fg_muted"], width=1.5)
        self._cb_check = self.top_cb.create_line(5, 9, 8, 13, 14, 4, fill=COLOR["break"], width=2, tags="check")
        self.top_cb.bind("<Button-1>", self._toggle_top)
        tk.Label(
            top_row,
            text="窗口置顶",
            font=("Segoe UI", 10),
            bg=COLOR["surface"],
            fg=COLOR["fg_muted"],
        ).pack(side="left", padx=(8, 0))

        save_btn = tk.Button(
            self.settings_frm,
            text="✓  保存设置",
            command=self._save_settings,
            font=("Segoe UI", 10),
            bg=COLOR["break"],
            fg=COLOR["bg"],
            activebackground="#40c057",
            activeforeground=COLOR["bg"],
            relief="flat",
            bd=0,
            cursor="hand2",
            padx=12,
            pady=4,
        )
        save_btn.pack(pady=(12, 0))

    def _mkbtn(self, parent, text, cmd, color, width):
        return tk.Button(
            parent,
            text=text,
            command=cmd,
            font=("Segoe UI", 11),
            bg=color,
            fg=COLOR["fg"],
            activebackground=COLOR["card_hover"],
            activeforeground=COLOR["fg"],
            relief="flat",
            bd=0,
            cursor="hand2",
            padx=8,
            pady=6,
            width=width // 10,
        )

    def _update_ui(self):
        self.cv.itemconfig(self.time_text, text=fmt(self.remaining))
        pct = self.remaining / self._phase_total if self._phase_total > 0 else 0
        self.cv.itemconfig(self.progress_arc, extent=-360 * (1 - pct))

    def _update_phase_display(self):
        color = COLOR["work"] if self.phase == STATUS_WORK else COLOR["break"]
        self.cv.itemconfig(self.progress_arc, outline=color)
        labels = {STATUS_WORK: "FOCUS", STATUS_SHORT: "BREAK", STATUS_LONG: "LONG BREAK"}
        self.status_lbl.config(text=labels.get(self.phase, ""))
        self.top_bar.configure(bg=color)

    def _update_dots(self):
        for i, (d, oid) in enumerate(self.dots):
            c = COLOR["work"] if i < self.completed % 4 else COLOR["card"]
            d.itemconfig(oid, outline=c, fill=c if i < self.completed % 4 else "")

    def _update_count(self):
        self.count_lbl.config(text=f"🍅  {self.completed}")

    def _cancel_timer(self):
        if self._timer:
            self.root.after_cancel(self._timer)
            self._timer = None

    def _stop(self):
        self.running = False
        self.paused = False
        self.start_btn.config(text=BTN_START)
        self._cancel_timer()

    def _toggle(self):
        if self.paused:
            self.paused = False
            self.running = True
            self._last_tick = time.monotonic()
            self.start_btn.config(text=BTN_PAUSE)
            self._tick()
        elif self.running:
            self.running = False
            self.paused = True
            self.start_btn.config(text=BTN_RESUME)
            self._cancel_timer()
        else:
            self.running = True
            self.paused = False
            self._last_tick = time.monotonic()
            self.start_btn.config(text=BTN_PAUSE)
            self._tick()

    def _tick(self):
        if not self.running:
            return
        now = time.monotonic()
        self.remaining = max(0, self.remaining - (now - self._last_tick))
        self._last_tick = now
        self._update_ui()

        if self.remaining <= 0:
            self._done()
            return

        self._timer = self.root.after(200, self._tick)

    def _done(self):
        self._stop()

        try:
            winsound.PlaySound("*", winsound.SND_ALIAS)
        except Exception:
            pass

        if self.phase == STATUS_WORK:
            self.completed += 1
            self._update_count()
            self._update_dots()
            if self.completed % self.config["long_break_interval"] == 0:
                self.phase = STATUS_LONG
            else:
                self.phase = STATUS_SHORT
        else:
            self.phase = STATUS_WORK

        self._phase_total = self.config[self.phase] * 60
        self.remaining = self._phase_total
        self._update_ui()
        self._update_phase_display()

    def _reset(self):
        self._stop()
        self.phase = STATUS_WORK
        self._phase_total = self.config["work"] * 60
        self.remaining = self._phase_total
        self._update_ui()
        self._update_phase_display()

    def _toggle_settings(self, event=None):
        if self._settings_visible:
            self.settings_frm.pack_forget()
            self._settings_visible = False
            self.root.geometry(f"400x{self._base_height}")
        else:
            self.settings_frm.pack(fill="x", padx=24, pady=(16, 0))
            self._settings_visible = True
            self.root.geometry(f"400x{self._base_height + 100}")

    def _toggle_top(self, event=None):
        self.always_on_top.set(not self.always_on_top.get())
        self.root.attributes("-topmost", self.always_on_top.get())
        if self.always_on_top.get():
            self.top_cb.itemconfig(self._cb_check, state="normal")
        else:
            self.top_cb.itemconfig(self._cb_check, state="hidden")

    def _save_settings(self):
        for key, var in self._setting_vars.items():
            try:
                val = int(var.get())
                if val > 0:
                    self.config[key] = val
            except ValueError:
                pass
        save_config(self.config)
        if not self.running and not self.paused:
            self.phase = STATUS_WORK
            self._phase_total = self.config["work"] * 60
            self.remaining = self._phase_total
            self._update_ui()
            self._update_phase_display()
        self._toggle_settings()

    def _bind_keys(self):
        self.root.bind("<space>", lambda e: self._toggle())
        self.root.bind("<Escape>", lambda e: self._reset())
        self.root.bind("<Control-s>", lambda e: self._toggle_settings())

    def run(self):
        self._update_ui()
        self._update_phase_display()
        self._update_dots()
        self._update_count()
        self.root.mainloop()


if __name__ == "__main__":
    PomodoroApp().run()
