#!/usr/bin/env python3
"""Floating, always-on-top Debate Timer for Windows (zero external dependencies)."""

import sys
import threading
import time
import tkinter as tk

try:
    import winsound
except ImportError:
    winsound = None


APP_TITLE = "KPU HMTC 2027"
PRESET_MINUTES = (5, 10, 15, 30, 40)
DEFAULT_MINUTES = 5
WINDOW_ALPHA = 0.85

BG_COLOR = "#0e0e12"
BORDER_COLOR = "#2f2f38"
TEXT_COLOR = "#ffffff"
MUTED_COLOR = "#b4b4be"
WARN_COLOR = "#f9c74f"
DONE_COLOR = "#ff5c5c"
BTN_BG = "#23232b"
BTN_HOVER = "#343440"
PRIMARY_BG = "#3584e4"
PRIMARY_HOVER = "#4a95eb"


class SoundPlayer:
    def play_beep(self):
        threading.Thread(target=self._beep_worker, daemon=True).start()

    def play_alarm(self):
        threading.Thread(target=self._alarm_worker, daemon=True).start()

    def _beep_worker(self):
        if winsound is None:
            return
        try:
            winsound.Beep(880, 140)
        except Exception:
            pass

    def _alarm_worker(self):
        if winsound is None:
            return
        try:
            for _ in range(4):
                winsound.Beep(1046, 180)
                time.sleep(0.06)
                winsound.Beep(1046, 180)
                time.sleep(0.06)
                winsound.Beep(1318, 220)
                time.sleep(0.05)
        except Exception:
            pass


class DebateTimerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", WINDOW_ALPHA)
        self.root.configure(bg=BORDER_COLOR)

        self.sound = SoundPlayer()
        self.total_seconds = DEFAULT_MINUTES * 60
        self.remaining_seconds = self.total_seconds
        self.running = False
        self.compact = False
        self.always_on_top = True
        self.timer_after_id = None

        self._drag_start_x = 0
        self._drag_start_y = 0
        self._resize_start_x = 0
        self._resize_start_y = 0
        self._resize_start_w = 0
        self._resize_start_h = 0

        self.container = tk.Frame(root, bg=BG_COLOR)
        self.container.pack(fill="both", expand=True, padx=1, pady=1)

        self._build_context_menu()
        self._build_full_view()
        self._build_mini_view()

        self.root.bind("<space>", self._on_space)
        self.root.bind("<r>", self._on_reset_key)
        self.root.bind("<R>", self._on_reset_key)
        self.root.bind("<Configure>", self._on_configure)

        self._show_view("full")
        self._update_display()
        self._center_window(360, 260)

    def _center_window(self, w: int, h: int):
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 3
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def _make_button(self, parent, text, command, bg=BTN_BG, hover_bg=BTN_HOVER, fg=TEXT_COLOR,
                     font=("Segoe UI", 9, "bold"), padx=10, pady=5):
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=hover_bg,
            activeforeground=fg,
            bd=0,
            relief="flat",
            cursor="hand2",
            font=font,
            padx=padx,
            pady=pady,
            highlightthickness=0,
        )
        btn.bind("<Enter>", lambda _e: btn.configure(bg=hover_bg))
        btn.bind("<Leave>", lambda _e: btn.configure(bg=bg))
        return btn

    def _bind_drag_and_menu(self, widget):
        widget.bind("<ButtonPress-1>", self._start_drag)
        widget.bind("<B1-Motion>", self._do_drag)
        widget.bind("<Button-3>", self._show_context_menu)

    def _build_context_menu(self):
        self.top_var = tk.BooleanVar(value=True)
        self.ctx_menu = tk.Menu(self.root, tearoff=0, bg="#1b1b22", fg=TEXT_COLOR,
                                activebackground=PRIMARY_BG, activeforeground=TEXT_COLOR)
        self.ctx_menu.add_checkbutton(
            label="Always on Top",
            variable=self.top_var,
            command=self._toggle_always_on_top,
        )
        self.mode_menu_index = 1
        self.ctx_menu.add_command(label="Mode Mini", command=lambda: self._toggle_compact(not self.compact))
        self.ctx_menu.add_command(label="Reset", command=self._reset)
        self.ctx_menu.add_separator()
        self.ctx_menu.add_command(label="Tutup", command=self.root.destroy)

    def _build_full_view(self):
        self.full_frame = tk.Frame(self.container, bg=BG_COLOR)
        self._bind_drag_and_menu(self.full_frame)

        header = tk.Frame(self.full_frame, bg=BG_COLOR)
        header.pack(fill="x", padx=14, pady=(10, 0))
        self._bind_drag_and_menu(header)

        title = tk.Label(
            header,
            text=APP_TITLE,
            bg=BG_COLOR,
            fg=MUTED_COLOR,
            font=("Segoe UI", 9, "bold"),
        )
        title.pack(side="left")
        self._bind_drag_and_menu(title)

        btn_close = self._make_button(header, "×", self.root.destroy, padx=7, pady=1)
        btn_close.pack(side="right", padx=(4, 0))

        btn_min = self._make_button(header, "—", lambda: self._toggle_compact(True), padx=7, pady=1)
        btn_min.pack(side="right", padx=(4, 0))

        self.full_pause_icon_btn = self._make_button(header, "⏸", self._toggle_run, padx=7, pady=1)
        self.full_pause_icon_btn.pack(side="right")

        self.full_label = tk.Label(
            self.full_frame,
            text="05:00",
            bg=BG_COLOR,
            fg=TEXT_COLOR,
            font=("Consolas", 44, "bold"),
        )
        self.full_label.pack(fill="both", expand=True, padx=16, pady=(6, 6))
        self._bind_drag_and_menu(self.full_label)

        self.menu_box = tk.Frame(self.full_frame, bg=BG_COLOR)
        self.menu_box.pack(fill="x", padx=14, pady=(0, 6))
        self._bind_drag_and_menu(self.menu_box)

        presets_row = tk.Frame(self.menu_box, bg=BG_COLOR)
        presets_row.pack(pady=(0, 8))
        for mins in PRESET_MINUTES:
            b = self._make_button(
                presets_row,
                f"{mins}m",
                lambda m=mins: self._set_custom_time(m, 0),
                padx=10,
                pady=4,
            )
            b.pack(side="left", padx=3)

        custom_row = tk.Frame(self.menu_box, bg=BG_COLOR)
        custom_row.pack(pady=(0, 8))

        self.min_var = tk.StringVar(value=str(DEFAULT_MINUTES))
        self.sec_var = tk.StringVar(value="0")

        self.min_entry = tk.Spinbox(
            custom_row, from_=0, to=180, width=4, textvariable=self.min_var,
            bg=BTN_BG, fg=TEXT_COLOR, buttonbackground=BTN_HOVER,
            bd=0, font=("Segoe UI", 10), justify="center", insertbackground=TEXT_COLOR,
        )
        self.min_entry.pack(side="left")
        tk.Label(custom_row, text=" m  ", bg=BG_COLOR, fg=MUTED_COLOR, font=("Segoe UI", 9)).pack(side="left")

        self.sec_entry = tk.Spinbox(
            custom_row, from_=0, to=59, increment=5, width=4, textvariable=self.sec_var,
            bg=BTN_BG, fg=TEXT_COLOR, buttonbackground=BTN_HOVER,
            bd=0, font=("Segoe UI", 10), justify="center", insertbackground=TEXT_COLOR,
        )
        self.sec_entry.pack(side="left")
        tk.Label(custom_row, text=" s  ", bg=BG_COLOR, fg=MUTED_COLOR, font=("Segoe UI", 9)).pack(side="left")

        set_btn = self._make_button(custom_row, "Set", self._apply_custom_inputs, padx=10, pady=3)
        set_btn.pack(side="left", padx=(4, 0))

        ctrl_row = tk.Frame(self.menu_box, bg=BG_COLOR)
        ctrl_row.pack(pady=(0, 4))

        self.full_start_btn = self._make_button(
            ctrl_row, "Start", self._toggle_run,
            bg=PRIMARY_BG, hover_bg=PRIMARY_HOVER, padx=18, pady=6,
        )
        self.full_start_btn.pack(side="left", padx=4)

        reset_btn = self._make_button(ctrl_row, "Reset", self._reset, padx=14, pady=6)
        reset_btn.pack(side="left", padx=4)

        grip = tk.Label(self.full_frame, text="◢", bg=BG_COLOR, fg="#555562", cursor="size_nw_se", font=("Segoe UI", 8))
        grip.place(relx=1.0, rely=1.0, anchor="se", x=-2, y=-1)
        grip.bind("<ButtonPress-1>", self._start_resize)
        grip.bind("<B1-Motion>", self._do_resize)

    def _build_mini_view(self):
        self.mini_frame = tk.Frame(self.container, bg=BG_COLOR)
        self._bind_drag_and_menu(self.mini_frame)

        inner = tk.Frame(self.mini_frame, bg=BG_COLOR)
        inner.pack(fill="both", expand=True, padx=12, pady=6)
        self._bind_drag_and_menu(inner)

        self.mini_label = tk.Label(
            inner,
            text="05:00",
            bg=BG_COLOR,
            fg=TEXT_COLOR,
            font=("Consolas", 18, "bold"),
        )
        self.mini_label.pack(side="left", padx=(0, 8))
        self._bind_drag_and_menu(self.mini_label)

        self.mini_start_btn = self._make_button(inner, "▶", self._toggle_run, padx=7, pady=2)
        self.mini_start_btn.pack(side="left", padx=2)

        expand_btn = self._make_button(inner, "▢", lambda: self._toggle_compact(False), padx=7, pady=2)
        expand_btn.pack(side="left", padx=2)

    def _show_view(self, name: str):
        self.full_frame.pack_forget()
        self.mini_frame.pack_forget()
        if name == "mini":
            self.mini_frame.pack(fill="both", expand=True)
            self.root.geometry(f"190x48+{self.root.winfo_x()}+{self.root.winfo_y()}")
        else:
            self.full_frame.pack(fill="both", expand=True)
            h = 140 if self.running else 260
            w = max(320, self.root.winfo_width())
            self.root.geometry(f"{w}x{h}+{self.root.winfo_x()}+{self.root.winfo_y()}")

    def _start_drag(self, event):
        self._drag_start_x = event.x_root - self.root.winfo_x()
        self._drag_start_y = event.y_root - self.root.winfo_y()

    def _do_drag(self, event):
        x = event.x_root - self._drag_start_x
        y = event.y_root - self._drag_start_y
        self.root.geometry(f"+{x}+{y}")

    def _start_resize(self, event):
        self._resize_start_x = event.x_root
        self._resize_start_y = event.y_root
        self._resize_start_w = self.root.winfo_width()
        self._resize_start_h = self.root.winfo_height()

    def _do_resize(self, event):
        dw = event.x_root - self._resize_start_x
        dh = event.y_root - self._resize_start_y
        new_w = max(240, self._resize_start_w + dw)
        new_h = max(110, self._resize_start_h + dh)
        self.root.geometry(f"{new_w}x{new_h}")

    def _on_configure(self, _event):
        if self.compact:
            return
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        target_h = h if self.running else max(90, h - 140)
        size = max(28, min(int(w / 6.2), int(target_h * 0.72)))
        self.full_label.configure(font=("Consolas", size, "bold"))

    def _show_context_menu(self, event):
        self.ctx_menu.entryconfigure(
            self.mode_menu_index,
            label="Mode Penuh" if self.compact else "Mode Mini",
        )
        self.ctx_menu.tk_popup(event.x_root, event.y_root)

    def _toggle_always_on_top(self):
        self.always_on_top = self.top_var.get()
        self.root.attributes("-topmost", self.always_on_top)

    def _on_space(self, event):
        if isinstance(event.widget, (tk.Entry, tk.Spinbox)):
            return
        self._toggle_run()

    def _on_reset_key(self, event):
        if isinstance(event.widget, (tk.Entry, tk.Spinbox)):
            return
        self._reset()

    def _toggle_compact(self, compact: bool):
        self.compact = compact
        self._show_view("mini" if compact else "full")
        self._update_display()

    def _apply_custom_inputs(self):
        try:
            mins = max(0, int(self.min_var.get()))
            secs = max(0, min(59, int(self.sec_var.get())))
        except ValueError:
            return
        self._set_custom_time(mins, secs)

    def _set_custom_time(self, mins: int, secs: int):
        self._stop()
        self.total_seconds = max(1, mins * 60 + secs)
        self.remaining_seconds = self.total_seconds
        self.min_var.set(str(mins))
        self.sec_var.set(str(secs))
        self._update_display()

    def _toggle_run(self):
        if self.running:
            self._stop()
        else:
            self.running = True
            self._schedule_tick()
            self._update_display()
            if not self.compact:
                self._show_view("full")

    def _stop(self):
        self.running = False
        if self.timer_after_id is not None:
            self.root.after_cancel(self.timer_after_id)
            self.timer_after_id = None
        self._update_display()
        if not self.compact:
            self._show_view("full")

    def _reset(self):
        self._stop()
        self.remaining_seconds = self.total_seconds
        self._update_display()

    def _schedule_tick(self):
        self.timer_after_id = self.root.after(1000, self._tick)

    def _tick(self):
        if not self.running:
            return
        self.remaining_seconds -= 1
        if self.remaining_seconds in (3, 2, 1):
            self.sound.play_beep()
        elif self.remaining_seconds == 0:
            self.sound.play_alarm()
        self._update_display()
        self._schedule_tick()

    def _update_display(self):
        sign = "-" if self.remaining_seconds < 0 else ""
        abs_sec = abs(self.remaining_seconds)
        mins, secs = divmod(abs_sec, 60)
        text = f"{sign}{mins:02d}:{secs:02d}"

        if self.remaining_seconds <= 0:
            color = DONE_COLOR
        elif self.remaining_seconds <= 30:
            color = WARN_COLOR
        else:
            color = TEXT_COLOR

        self.full_label.configure(text=text, fg=color)
        self.mini_label.configure(text=text, fg=color)

        if self.running:
            self.menu_box.pack_forget()
            self.full_pause_icon_btn.pack(side="right")
        else:
            self.full_pause_icon_btn.pack_forget()
            self.menu_box.pack(fill="x", padx=14, pady=(0, 6))

        self.full_start_btn.configure(text="Pause" if self.running else "Start")
        self.mini_start_btn.configure(text="⏸" if self.running else "▶")


def main():
    root = tk.Tk()
    DebateTimerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
