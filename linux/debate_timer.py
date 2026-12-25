#!/usr/bin/env python3
"""Floating, always-on-top Debate Timer for moderators & OBS Window Capture (Linux GTK3)."""

import math
import os
os.environ.setdefault('GDK_BACKEND', 'x11')
import shutil
import struct
import subprocess
import wave
import gi

gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
from gi.repository import Gtk, Gdk, GLib


APP_TITLE = 'KPU HMTC 2027'
PRESET_MINUTES = (5, 10, 15, 30, 40)
DEFAULT_MINUTES = 5
BG_ALPHA = 0.72

CSS = b"""
window.debate-window {
    background-color: transparent;
    color: #ffffff;
}
.title-text {
    font-size: 12px;
    font-weight: 700;
    color: rgba(255, 255, 255, 0.72);
}
.timer-display {
    font-size: 56px;
    font-weight: 800;
    font-family: monospace;
    color: #ffffff;
}
.timer-mini {
    font-size: 22px;
    font-weight: 800;
    font-family: monospace;
    color: #ffffff;
}
.timer-warn {
    color: #f9c74f;
}
.timer-done {
    color: #ff5c5c;
}
button.ctrl-btn {
    background: rgba(255, 255, 255, 0.10);
    color: #ffffff;
    border: none;
    border-radius: 8px;
    padding: 6px 12px;
    font-weight: 600;
}
button.ctrl-btn:hover {
    background: rgba(255, 255, 255, 0.20);
}
button.primary-btn {
    background: #3584e4;
    color: #ffffff;
}
button.primary-btn:hover {
    background: #4a95eb;
}
button.icon-btn {
    background: rgba(255, 255, 255, 0.08);
    color: #ffffff;
    border: none;
    border-radius: 999px;
    min-width: 26px;
    min-height: 26px;
    padding: 2px 6px;
    font-weight: 700;
}
button.icon-btn:hover {
    background: rgba(255, 255, 255, 0.20);
}
spinbutton {
    background: rgba(255, 255, 255, 0.08);
    color: #ffffff;
    border-radius: 6px;
}
"""


def _write_tone_wav(path, segments, sample_rate=22050):
    if os.path.exists(path):
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, 'w') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for freq, duration_s, amp in segments:
            n_samples = int(sample_rate * duration_s)
            for i in range(n_samples):
                if freq <= 0:
                    val = 0
                else:
                    env = 1.0
                    fade = min(int(sample_rate * 0.01), n_samples // 4)
                    if i < fade:
                        env = i / max(1, fade)
                    elif i > n_samples - fade:
                        env = (n_samples - i) / max(1, fade)
                    val = int(32767 * amp * env * math.sin(2.0 * math.pi * freq * i / sample_rate))
                frames.extend(struct.pack('<h', val))
        wf.writeframes(bytes(frames))


class SoundPlayer:
    def __init__(self):
        cache_dir = os.path.expanduser('~/.cache/debate-timer')
        self.beep_wav = os.path.join(cache_dir, 'beep.wav')
        self.alarm_wav = os.path.join(cache_dir, 'alarm.wav')
        _write_tone_wav(self.beep_wav, [(880, 0.14, 0.55)])
        alarm_seq = []
        for _ in range(4):
            alarm_seq.extend([
                (1046, 0.18, 0.7),
                (0, 0.06, 0.0),
                (1046, 0.18, 0.7),
                (0, 0.06, 0.0),
                (1318, 0.22, 0.75),
                (0, 0.05, 0.0),
            ])
        _write_tone_wav(self.alarm_wav, alarm_seq)
        self.player = (
            shutil.which('pw-play')
            or shutil.which('paplay')
            or shutil.which('aplay')
        )

    def play(self, wav_path):
        if not self.player:
            return
        try:
            subprocess.Popen(
                [self.player, wav_path],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception:
            pass


class DebateTimerWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title=APP_TITLE)
        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual is not None and screen.is_composited():
            self.set_visual(visual)
        self.set_app_paintable(True)
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_resizable(True)
        self.always_on_top = True
        self.set_wmclass('debate-timer', APP_TITLE)
        self.get_style_context().add_class('debate-window')

        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

        self.sound = SoundPlayer()
        self.total_seconds = DEFAULT_MINUTES * 60
        self.remaining_seconds = self.total_seconds
        self.running = False
        self.compact = False
        self.timer_id = None

        self.connect('draw', self._on_draw)
        self.connect('button-press-event', self._on_drag_start)
        self.connect('key-press-event', self._on_key_press)
        self.connect('destroy', Gtk.main_quit)

        self.stack = Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.stack.set_transition_duration(120)
        self.add(self.stack)

        self._build_full_view()
        self._build_mini_view()
        self._update_display()

    def _build_full_view(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        box.set_margin_top(10)
        box.set_margin_bottom(12)
        box.set_margin_start(16)
        box.set_margin_end(16)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        title = Gtk.Label(label=APP_TITLE)
        title.get_style_context().add_class('title-text')
        title.set_halign(Gtk.Align.START)
        header.pack_start(title, True, True, 0)

        self.full_pause_icon_btn = Gtk.Button(label='⏸')
        self.full_pause_icon_btn.set_tooltip_text('Pause (Spasi)')
        self.full_pause_icon_btn.get_style_context().add_class('icon-btn')
        self.full_pause_icon_btn.connect('clicked', lambda _b: self._toggle_run())
        header.pack_end(self.full_pause_icon_btn, False, False, 0)

        min_btn = Gtk.Button(label='—')
        min_btn.set_tooltip_text('Perkecil ke mode mini')
        min_btn.get_style_context().add_class('icon-btn')
        min_btn.connect('clicked', lambda _b: self._toggle_compact(True))
        header.pack_end(min_btn, False, False, 0)

        close_btn = Gtk.Button(label='×')
        close_btn.set_tooltip_text('Tutup')
        close_btn.get_style_context().add_class('icon-btn')
        close_btn.connect('clicked', lambda _b: self.close())
        header.pack_end(close_btn, False, False, 0)
        box.pack_start(header, False, False, 0)

        self.full_label = Gtk.Label()
        self.full_label.get_style_context().add_class('timer-display')
        box.pack_start(self.full_label, False, False, 4)

        self.menu_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)

        presets = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        presets.set_halign(Gtk.Align.CENTER)
        for mins in PRESET_MINUTES:
            b = Gtk.Button(label=f'{mins}m')
            b.get_style_context().add_class('ctrl-btn')
            b.connect('clicked', lambda _btn, m=mins: self._set_custom_time(m, 0))
            presets.pack_start(b, False, False, 0)
        self.menu_box.pack_start(presets, False, False, 0)

        custom_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        custom_row.set_halign(Gtk.Align.CENTER)
        self.min_spin = Gtk.SpinButton.new_with_range(0, 180, 1)
        self.min_spin.set_value(DEFAULT_MINUTES)
        self.sec_spin = Gtk.SpinButton.new_with_range(0, 59, 5)
        self.sec_spin.set_value(0)
        apply_btn = Gtk.Button(label='Set')
        apply_btn.get_style_context().add_class('ctrl-btn')
        apply_btn.connect(
            'clicked',
            lambda _b: self._set_custom_time(
                int(self.min_spin.get_value()), int(self.sec_spin.get_value())
            ),
        )
        custom_row.pack_start(self.min_spin, False, False, 0)
        custom_row.pack_start(Gtk.Label(label='m'), False, False, 0)
        custom_row.pack_start(self.sec_spin, False, False, 0)
        custom_row.pack_start(Gtk.Label(label='s'), False, False, 0)
        custom_row.pack_start(apply_btn, False, False, 2)
        self.menu_box.pack_start(custom_row, False, False, 0)

        controls = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        controls.set_halign(Gtk.Align.CENTER)
        self.full_start_btn = Gtk.Button(label='Start')
        self.full_start_btn.get_style_context().add_class('ctrl-btn')
        self.full_start_btn.get_style_context().add_class('primary-btn')
        self.full_start_btn.connect('clicked', lambda _b: self._toggle_run())

        reset_btn = Gtk.Button(label='Reset')
        reset_btn.get_style_context().add_class('ctrl-btn')
        reset_btn.connect('clicked', lambda _b: self._reset())

        controls.pack_start(self.full_start_btn, False, False, 0)
        controls.pack_start(reset_btn, False, False, 0)
        self.menu_box.pack_start(controls, False, False, 2)

        box.pack_start(self.menu_box, False, False, 0)
        self.stack.add_named(box, 'full')

    def _build_mini_view(self):
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        box.set_margin_top(6)
        box.set_margin_bottom(6)
        box.set_margin_start(12)
        box.set_margin_end(10)

        self.mini_label = Gtk.Label()
        self.mini_label.get_style_context().add_class('timer-mini')
        box.pack_start(self.mini_label, False, False, 0)

        self.mini_start_btn = Gtk.Button(label='▶')
        self.mini_start_btn.get_style_context().add_class('icon-btn')
        self.mini_start_btn.connect('clicked', lambda _b: self._toggle_run())
        box.pack_start(self.mini_start_btn, False, False, 0)

        expand_btn = Gtk.Button(label='▢')
        expand_btn.set_tooltip_text('Perbesar')
        expand_btn.get_style_context().add_class('icon-btn')
        expand_btn.connect('clicked', lambda _b: self._toggle_compact(False))
        box.pack_start(expand_btn, False, False, 0)

        self.stack.add_named(box, 'mini')

    def _on_draw(self, widget, cr):
        w = widget.get_allocated_width()
        h = widget.get_allocated_height()
        r = 14.0
        cr.save()
        cr.set_operator(1)  # CAIRO_OPERATOR_SOURCE
        cr.new_sub_path()
        cr.arc(w - r, r, r, -math.pi / 2, 0)
        cr.arc(w - r, h - r, r, 0, math.pi / 2)
        cr.arc(r, h - r, r, math.pi / 2, math.pi)
        cr.arc(r, r, r, math.pi, 3 * math.pi / 2)
        cr.close_path()
        cr.set_source_rgba(14 / 255, 14 / 255, 18 / 255, BG_ALPHA)
        cr.fill_preserve()
        cr.set_source_rgba(1.0, 1.0, 1.0, 0.16)
        cr.set_line_width(1.0)
        cr.stroke()
        cr.restore()
        return False

    def _on_drag_start(self, _widget, event):
        if event.button == 3:
            self._show_context_menu(event)
            return True
        if event.button == 1:
            w, h = self.get_size()
            x, y = event.x, event.y
            edge_margin = 10
            left = x <= edge_margin
            right = x >= w - edge_margin
            top = y <= edge_margin
            bottom = y >= h - edge_margin
            edge = None
            if top and left:
                edge = Gdk.WindowEdge.NORTH_WEST
            elif top and right:
                edge = Gdk.WindowEdge.NORTH_EAST
            elif bottom and left:
                edge = Gdk.WindowEdge.SOUTH_WEST
            elif bottom and right:
                edge = Gdk.WindowEdge.SOUTH_EAST
            elif left:
                edge = Gdk.WindowEdge.WEST
            elif right:
                edge = Gdk.WindowEdge.EAST
            elif top:
                edge = Gdk.WindowEdge.NORTH
            elif bottom:
                edge = Gdk.WindowEdge.SOUTH

            if edge is not None:
                self.begin_resize_drag(edge, event.button, int(event.x_root), int(event.y_root), event.time)
            else:
                self.begin_move_drag(event.button, int(event.x_root), int(event.y_root), event.time)
        return False

    def _show_context_menu(self, event):
        menu = Gtk.Menu()

        top_item = Gtk.CheckMenuItem(label='Always on Top')
        top_item.set_active(self.always_on_top)
        top_item.connect('toggled', self._on_toggle_always_on_top)
        menu.append(top_item)

        mini_item = Gtk.MenuItem(label='Mode Penuh' if self.compact else 'Mode Mini')
        mini_item.connect('activate', lambda _i: self._toggle_compact(not self.compact))
        menu.append(mini_item)

        reset_item = Gtk.MenuItem(label='Reset')
        reset_item.connect('activate', lambda _i: self._reset())
        menu.append(reset_item)

        menu.append(Gtk.SeparatorMenuItem())

        close_item = Gtk.MenuItem(label='Tutup')
        close_item.connect('activate', lambda _i: self.close())
        menu.append(close_item)

        menu.show_all()
        menu.popup_at_pointer(event)

    def _on_toggle_always_on_top(self, item):
        self.always_on_top = item.get_active()
        self.set_keep_above(self.always_on_top)

    def _on_key_press(self, _widget, event):
        key = Gdk.keyval_name(event.keyval)
        if key == 'space':
            self._toggle_run()
            return True
        if key in ('r', 'R'):
            self._reset()
            return True
        return False

    def _toggle_compact(self, compact):
        self.compact = compact
        self.stack.set_visible_child_name('mini' if compact else 'full')
        self.resize(1, 1)

    def _set_custom_time(self, mins, secs):
        self._stop()
        self.total_seconds = max(1, mins * 60 + secs)
        self.remaining_seconds = self.total_seconds
        self.min_spin.set_value(mins)
        self.sec_spin.set_value(secs)
        self._update_display()

    def _toggle_run(self):
        if self.running:
            self._stop()
        else:
            self.running = True
            self.timer_id = GLib.timeout_add_seconds(1, self._tick)
            self._update_display()

    def _stop(self):
        self.running = False
        if self.timer_id is not None:
            GLib.source_remove(self.timer_id)
            self.timer_id = None
        self._update_display()

    def _reset(self):
        self._stop()
        self.remaining_seconds = self.total_seconds
        self._update_display()

    def _tick(self):
        if not self.running:
            return False
        self.remaining_seconds -= 1
        if self.remaining_seconds in (3, 2, 1):
            self.sound.play(self.sound.beep_wav)
        elif self.remaining_seconds == 0:
            self.sound.play(self.sound.alarm_wav)
        self._update_display()
        return True

    def _update_display(self):
        sign = '-' if self.remaining_seconds < 0 else ''
        abs_sec = abs(self.remaining_seconds)
        mins, secs = divmod(abs_sec, 60)
        text = f'{sign}{mins:02d}:{secs:02d}'
        for lbl in (self.full_label, self.mini_label):
            lbl.set_text(text)
            ctx = lbl.get_style_context()
            ctx.remove_class('timer-warn')
            ctx.remove_class('timer-done')
            if self.remaining_seconds <= 0:
                ctx.add_class('timer-done')
            elif self.remaining_seconds <= 30:
                ctx.add_class('timer-warn')

        self.menu_box.set_visible(not self.running)
        self.full_pause_icon_btn.set_visible(self.running)
        self.full_start_btn.set_label('Pause' if self.running else 'Start')
        self.mini_start_btn.set_label('⏸' if self.running else '▶')
        self.resize(1, 1)


if __name__ == '__main__':
    win = DebateTimerWindow()
    win.show_all()
    win.stack.set_visible_child_name('full')
    win._update_display()
    Gtk.main()
