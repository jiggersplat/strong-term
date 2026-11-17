#!/usr/bin/env python3
"""
StrongTerm - Strong Bad Email Linux Terminal Emulator.

Modeled after the Strong Bad Email YouTube Marathon (https://www.youtube.com/watch?v=QUOk5Cftpa4)
while remaining a fast, rock-solid, fully customizable Linux terminal emulator:
- Authentic retro computer hardware (Compy 386, Tandy 400, Lappy 486)
- Solid 100% opaque CRT screen with subtle additive (`OPERATOR_SCREEN`) face reflection
- Strong Bad's head tucked in the lower-right corner (with adjustable size and auto-peek)
- Real Linux bash prompt (`PS1`) preserved out of the box
- Persistent low-latency PulseAudio/ALSA streaming audio engine so WSLg's `RDPSink` stays
  awake and every keystroke click plays immediately without blocking the GTK UI thread
- Interactive Settings Dialog (`F9`, `Ctrl+,`, `settings(F9)` button, or right-click menu)
  with persistent settings saved to `~/.config/strong-term/settings.json`
"""

import argparse
import json
import math
import os
import random
import sys
import time

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Vte", "2.91")
gi.require_version("Pango", "1.0")
from gi.repository import Gdk, GLib, Gtk, Pango, Vte

# Support both local execution and installed /usr/share/strong-term package layout
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from renderer import (
    compute_monitor_geometry,
    draw_crt_scanlines,
    draw_desk_and_backdrop,
    draw_face_reflection,
    draw_floating_computer,
    draw_resize_grip,
    draw_screen_alert_overlay,
    draw_strong_bad_foreground,
    draw_the_paper_overlay,
)
from themes import COMPUTER_ORDER, COMPUTERS, SBEMAIL_QUOTES

try:
    from audio import StrongBadAudio
except ImportError:
    StrongBadAudio = None

CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".config", "strong-term")
CONFIG_PATH = os.path.join(CONFIG_DIR, "settings.json")

DEFAULT_SETTINGS = {
    "settings_version": 2,
    "computer": "compy386",
    "window_width": 940,
    "window_height": 720,
    "font_size": 14,
    "sb_scale": 1.0,
    "reflection_opacity": 0.20,
    "show_backdrop": False,
    "show_scanlines": True,
    "show_reflection": True,
    "show_strongbad": True,
    "show_scrollbar": True,
    "scrollback_lines": 10000,
    "copy_on_select": False,
    "typing_sound": True,
    "typing_volume": 0.85,
    "voice_sound": True,
    "bell_sound": True,
}


def load_user_settings():
    settings = dict(DEFAULT_SETTINGS)
    if os.path.isfile(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                settings.update(data)
                if data.get("settings_version", 1) < 2:
                    settings["show_backdrop"] = False
                    settings["show_scanlines"] = True
                    settings["settings_version"] = 2
                    save_user_settings(settings)
        except Exception:
            pass
    return settings


def save_user_settings(settings):
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2)
    except Exception:
        pass


class StrongTermSettingsDialog(Gtk.Dialog):
    """Interactive Settings dialog for customizing terminal dimensions, font size, visuals, and audio."""

    def __init__(self, parent_win):
        super().__init__(
            title="StrongTerm Settings",
            transient_for=parent_win,
            flags=Gtk.DialogFlags.MODAL | Gtk.DialogFlags.DESTROY_WITH_PARENT,
        )
        self.parent_win = parent_win
        self.set_default_size(420, 440)
        self.set_border_width(14)

        self.add_button("Reset Defaults", Gtk.ResponseType.REJECT)
        self.add_button("Close", Gtk.ResponseType.CLOSE)

        box = self.get_content_area()
        box.set_spacing(10)

        grid = Gtk.Grid()
        grid.set_column_spacing(14)
        grid.set_row_spacing(10)
        box.pack_start(grid, True, True, 0)

        row = 0

        # 1. Computer Model
        lbl_comp = Gtk.Label(label="Computer Model:", xalign=0)
        self.combo_comp = Gtk.ComboBoxText()
        for key in COMPUTER_ORDER:
            self.combo_comp.append(key, COMPUTERS[key]["name"])
        self.combo_comp.set_active_id(parent_win.current_computer)
        self.combo_comp.connect("changed", self._on_comp_changed)
        grid.attach(lbl_comp, 0, row, 1, 1)
        grid.attach(self.combo_comp, 1, row, 1, 1)
        row += 1

        # 2. Terminal Window Width (px)
        cur_w, cur_h = parent_win.get_size()
        lbl_w = Gtk.Label(label="Window Width (px):", xalign=0)
        adj_w = Gtk.Adjustment(value=cur_w, lower=600, upper=3840, step_increment=20, page_increment=100)
        self.spin_w = Gtk.SpinButton(adjustment=adj_w, climb_rate=1, digits=0)
        self.spin_w.set_hexpand(True)
        self.spin_w.connect("value-changed", self._on_size_changed)
        grid.attach(lbl_w, 0, row, 1, 1)
        grid.attach(self.spin_w, 1, row, 1, 1)
        row += 1

        # 3. Terminal Window Height (px)
        lbl_h = Gtk.Label(label="Window Height (px):", xalign=0)
        adj_h = Gtk.Adjustment(value=cur_h, lower=450, upper=2160, step_increment=20, page_increment=100)
        self.spin_h = Gtk.SpinButton(adjustment=adj_h, climb_rate=1, digits=0)
        self.spin_h.set_hexpand(True)
        self.spin_h.connect("value-changed", self._on_size_changed)
        grid.attach(lbl_h, 0, row, 1, 1)
        grid.attach(self.spin_h, 1, row, 1, 1)
        row += 1

        # 4. Terminal Font Size (pt)
        lbl_font = Gtk.Label(label="Font Size (pt):", xalign=0)
        adj_font = Gtk.Adjustment(value=parent_win.font_size, lower=8, upper=36, step_increment=1, page_increment=2)
        self.spin_font = Gtk.SpinButton(adjustment=adj_font, climb_rate=1, digits=0)
        self.spin_font.connect("value-changed", self._on_font_changed)
        grid.attach(lbl_font, 0, row, 1, 1)
        grid.attach(self.spin_font, 1, row, 1, 1)
        row += 1

        # 5. Strong Bad Head Size (%)
        lbl_sb = Gtk.Label(label="Strong Bad Head Size (%):", xalign=0)
        adj_sb = Gtk.Adjustment(value=int(parent_win.sb_scale * 100), lower=0, upper=200, step_increment=5, page_increment=20)
        self.scale_sb = Gtk.Scale(orientation=Gtk.Orientation.HORIZONTAL, adjustment=adj_sb)
        self.scale_sb.set_digits(0)
        self.scale_sb.set_hexpand(True)
        self.scale_sb.connect("value-changed", self._on_sb_scale_changed)
        grid.attach(lbl_sb, 0, row, 1, 1)
        grid.attach(self.scale_sb, 1, row, 1, 1)
        row += 1

        # 6. CRT Face Reflection Intensity (%)
        lbl_refl = Gtk.Label(label="Face Reflection Brightness (%):", xalign=0)
        adj_refl = Gtk.Adjustment(value=int(parent_win.reflection_opacity * 100), lower=0, upper=75, step_increment=2, page_increment=10)
        self.scale_refl = Gtk.Scale(orientation=Gtk.Orientation.HORIZONTAL, adjustment=adj_refl)
        self.scale_refl.set_digits(0)
        self.scale_refl.set_hexpand(True)
        self.scale_refl.connect("value-changed", self._on_refl_changed)
        grid.attach(lbl_refl, 0, row, 1, 1)
        grid.attach(self.scale_refl, 1, row, 1, 1)
        row += 1

        # 7. Separate Keyboard Clicking & Voice Clip Settings
        self.chk_typing = Gtk.CheckButton(label="Enable Keyboard Clicking Sounds (F5)")
        self.chk_typing.set_active(bool(parent_win.audio and parent_win.audio.typing_enabled))
        self.chk_typing.connect("toggled", self._on_typing_toggled)
        grid.attach(self.chk_typing, 0, row, 2, 1)
        row += 1

        lbl_kvol = Gtk.Label(label="Keyboard Click Volume (%):", xalign=0)
        cur_kvol = int((parent_win.audio.typing_volume if parent_win.audio else 0.85) * 100)
        adj_kvol = Gtk.Adjustment(value=cur_kvol, lower=10, upper=100, step_increment=5, page_increment=15)
        self.scale_kvol = Gtk.Scale(orientation=Gtk.Orientation.HORIZONTAL, adjustment=adj_kvol)
        self.scale_kvol.set_digits(0)
        self.scale_kvol.set_hexpand(True)
        self.scale_kvol.connect("value-changed", self._on_kvol_changed)
        grid.attach(lbl_kvol, 0, row, 1, 1)
        grid.attach(self.scale_kvol, 1, row, 1, 1)
        row += 1

        self.chk_bell = Gtk.CheckButton(label="Enable Strong Bad Voice Clips & Bells (F10)")
        self.chk_bell.set_active(bool(parent_win.audio and parent_win.audio.voice_enabled))
        self.chk_bell.connect("toggled", self._on_bell_toggled)
        grid.attach(self.chk_bell, 0, row, 2, 1)
        row += 1

        self.chk_backdrop = Gtk.CheckButton(label="Show Strong Bad's Computer Room Backdrop (F4)")
        self.chk_backdrop.set_active(parent_win.show_backdrop)
        self.chk_backdrop.connect("toggled", self._on_backdrop_toggled)
        grid.attach(self.chk_backdrop, 0, row, 2, 1)
        row += 1

        self.chk_scan = Gtk.CheckButton(label="Show CRT Corner Glare & Scanlines")
        self.chk_scan.set_active(parent_win.show_scanlines)
        self.chk_scan.connect("toggled", self._on_scan_toggled)
        grid.attach(self.chk_scan, 0, row, 2, 1)
        row += 1

        self.chk_scrollbar = Gtk.CheckButton(label="Show CRT Scrollbar")
        self.chk_scrollbar.set_active(parent_win.show_scrollbar)
        self.chk_scrollbar.connect("toggled", self._on_scrollbar_toggled)
        grid.attach(self.chk_scrollbar, 0, row, 2, 1)
        row += 1

        self.chk_copy_select = Gtk.CheckButton(label="Copy Text to Clipboard on Select")
        self.chk_copy_select.set_active(parent_win.copy_on_select)
        self.chk_copy_select.connect("toggled", self._on_copy_select_toggled)
        grid.attach(self.chk_copy_select, 0, row, 2, 1)
        row += 1

        self.connect("response", self._on_response)
        self.show_all()

    def _on_comp_changed(self, combo):
        comp_id = combo.get_active_id()
        if comp_id and comp_id in COMPUTERS:
            self.parent_win.set_computer_model(comp_id)

    def _on_size_changed(self, *_):
        w = int(self.spin_w.get_value())
        h = int(self.spin_h.get_value())
        self.parent_win.resize(w, h)
        self.parent_win._sync_vte_margins(w, h)
        self.parent_win.save_current_settings()

    def _on_font_changed(self, spin):
        self.parent_win.font_size = int(spin.get_value())
        self.parent_win._update_font()
        self.parent_win.save_current_settings()

    def _on_sb_scale_changed(self, scale):
        val = scale.get_value() / 100.0
        self.parent_win.sb_scale = val
        self.parent_win.show_strongbad = (val > 0.02)
        self.parent_win.fg_area.queue_draw()
        self.parent_win.save_current_settings()

    def _on_refl_changed(self, scale):
        val = scale.get_value() / 100.0
        self.parent_win.reflection_opacity = val
        self.parent_win.show_reflection = (val > 0.01)
        self.parent_win.fg_area.queue_draw()
        self.parent_win.save_current_settings()

    def _on_typing_toggled(self, chk):
        if self.parent_win.audio:
            self.parent_win.audio.typing_enabled = chk.get_active()
            label = "keys:on(F5)" if self.parent_win.audio.typing_enabled else "keys:off(F5)"
            if hasattr(self.parent_win, "btn_keys"):
                self.parent_win.btn_keys.set_label(label)
        self.parent_win.save_current_settings()

    def _on_kvol_changed(self, scale):
        if self.parent_win.audio:
            self.parent_win.audio.set_typing_volume(scale.get_value() / 100.0)
        self.parent_win.save_current_settings()

    def _on_bell_toggled(self, chk):
        if self.parent_win.audio:
            self.parent_win.audio.voice_enabled = chk.get_active()
            label = "voice:on(F10)" if self.parent_win.audio.voice_enabled else "voice:off(F10)"
            if hasattr(self.parent_win, "btn_voice"):
                self.parent_win.btn_voice.set_label(label)
        self.parent_win.save_current_settings()

    def _on_backdrop_toggled(self, chk):
        self.parent_win.show_backdrop = chk.get_active()
        self.parent_win._sync_vte_margins()
        self.parent_win.queue_draw()
        self.parent_win.fg_area.queue_draw()
        self.parent_win.save_current_settings()

    def _on_scan_toggled(self, chk):
        self.parent_win.show_scanlines = chk.get_active()
        self.parent_win.fg_area.queue_draw()
        self.parent_win.save_current_settings()

    def _on_scrollbar_toggled(self, chk):
        self.parent_win.show_scrollbar = chk.get_active()
        self.parent_win._apply_scrollbar_visibility()
        self.parent_win.save_current_settings()

    def _on_copy_select_toggled(self, chk):
        self.parent_win.copy_on_select = chk.get_active()
        self.parent_win.save_current_settings()

    def _on_response(self, dialog, response_id):
        if response_id == Gtk.ResponseType.REJECT:
            # Reset to defaults
            self.combo_comp.set_active_id(DEFAULT_SETTINGS["computer"])
            self.spin_w.set_value(DEFAULT_SETTINGS["window_width"])
            self.spin_h.set_value(DEFAULT_SETTINGS["window_height"])
            self.spin_font.set_value(DEFAULT_SETTINGS["font_size"])
            self.scale_sb.set_value(int(DEFAULT_SETTINGS["sb_scale"] * 100))
            self.scale_refl.set_value(int(DEFAULT_SETTINGS["reflection_opacity"] * 100))
            self.chk_typing.set_active(DEFAULT_SETTINGS["typing_sound"])
            self.scale_kvol.set_value(int(DEFAULT_SETTINGS["typing_volume"] * 100))
            self.chk_bell.set_active(DEFAULT_SETTINGS["voice_sound"])
            self.chk_backdrop.set_active(DEFAULT_SETTINGS["show_backdrop"])
            self.chk_scan.set_active(DEFAULT_SETTINGS["show_scanlines"])
            self.chk_scrollbar.set_active(DEFAULT_SETTINGS["show_scrollbar"])
            self.chk_copy_select.set_active(DEFAULT_SETTINGS["copy_on_select"])
            self.parent_win.show_scrollbar = DEFAULT_SETTINGS["show_scrollbar"]
            self.parent_win._apply_scrollbar_visibility()
            return
        self.destroy()


class StrongTermWindow(Gtk.Window):
    """Main GTK3 window faithful to the Strong Bad Email YouTube marathon."""

    def __init__(
        self,
        initial_computer=None,
        command=None,
        working_dir=None,
        show_backdrop=None,
        show_scrollbar=None,
        scrollback_lines=None,
    ):
        super().__init__(title="StrongTerm - Strong Bad Email Terminal")

        self.settings = load_user_settings()

        comp = initial_computer or self.settings.get("computer", "compy386")
        self.current_computer = comp if comp in COMPUTERS else "compy386"
        self.show_backdrop = self.settings.get("show_backdrop", False) if show_backdrop is None else show_backdrop
        self.show_scanlines = self.settings.get("show_scanlines", True)
        self.show_reflection = self.settings.get("show_reflection", True)
        self.show_strongbad = self.settings.get("show_strongbad", True)
        if show_scrollbar is not None:
            self.show_scrollbar = bool(show_scrollbar)
        else:
            self.show_scrollbar = bool(self.settings.get("show_scrollbar", True))
        if scrollback_lines is not None:
            self.scrollback_lines = int(scrollback_lines)
        else:
            self.scrollback_lines = int(self.settings.get("scrollback_lines", 10000))
        self.copy_on_select = bool(self.settings.get("copy_on_select", False))
        self.sb_scale = float(self.settings.get("sb_scale", 1.0))
        self.reflection_opacity = float(self.settings.get("reflection_opacity", 0.20))
        self.sb_opacity = 1.0
        self.sb_ghost_mode = False
        self.sb_hovered = False
        self.sb_cursor_occluded = False
        self.font_size = int(self.settings.get("font_size", 14))
        self.win_width = int(self.settings.get("window_width", 940))
        self.win_height = int(self.settings.get("window_height", 720))
        self.command = command
        self.working_dir = working_dir or os.getcwd()
        self.lappy_subject = "strongbad_email.exe"

        # Per-instance IPC event file so shell commands (`rm`, `deleted`, `thepaper`, `virus`)
        # can trigger graphical CRT overlays directly on the monitor
        self.event_file = f"/tmp/strong-term-events-{os.getpid()}.txt"

        # Audio manager with persistent low-latency PCM stream
        if StrongBadAudio:
            try:
                voice_cfg = self.settings.get("voice_sound", self.settings.get("bell_sound", True))
                self.audio = StrongBadAudio(
                    typing_enabled=bool(self.settings.get("typing_sound", True)),
                    voice_enabled=bool(voice_cfg),
                    typing_volume=float(self.settings.get("typing_volume", 0.85)),
                    computer=self.current_computer,
                )
            except Exception as exc:
                sys.stderr.write(f"[StrongTerm] Error initializing audio: {exc}\n")
                self.audio = None
        else:
            self.audio = None

        # Animation state for Strong Bad's head, CRT face reflection, and overlays
        self.anim_state = {
            "head_bob": 0.0,
            "head_yaw": 0.0,
            "left_punch": 0.0,
            "right_punch": 0.0,
            "eye_squint": 0.0,
        }
        self.paper_state = {
            "active": False,
            "progress": 0.0,
            "hold_until": 0.0,
            "text": ">>The End<<",
            "subtext": "Click here to e-mail strong bad: strongbad@homestarrunner.com",
        }
        self.alert_state = {
            "alpha": 0.0,
            "hold_until": 0.0,
            "kind": "deleted",
            "title": "DELETED!!",
            "subtitle": "",
        }
        self._next_glove = "left"
        self._last_key_time = 0.0
        self._power_phase = 0.0
        self._next_blink_time = time.monotonic() + random.uniform(4.0, 8.0)

        # State for preventing WSLg/XWayland focus-click key-repeat bursts and window drag grabs
        self._last_focus_time = time.monotonic()
        self._active_hw_keycode = None
        self._first_keydown_time = 0.0
        self._drag_origin = None

        self.set_default_size(self.win_width, self.win_height)
        self.set_size_request(600, 450)
        self.set_decorated(False)
        self.set_app_paintable(True)

        # Enable RGBA visual for rounded cartoon stage corners or floating desktop overlay
        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual is not None and screen.is_composited():
            self.set_visual(visual)

        self._build_ui()
        self._apply_theme(self.current_computer, show_banner=True)
        self._spawn_shell()

        self.connect("destroy", self._on_destroy)
        self.connect("focus-in-event", self._on_focus_in)

        # 30 FPS animation timer (only redraws when animations are active)
        GLib.timeout_add(33, self._on_tick)

    def save_current_settings(self):
        w, h = self.get_size()
        self.settings.update({
            "settings_version": 2,
            "computer": self.current_computer,
            "window_width": w,
            "window_height": h,
            "font_size": self.font_size,
            "sb_scale": round(self.sb_scale, 2),
            "reflection_opacity": round(self.reflection_opacity, 2),
            "show_backdrop": self.show_backdrop,
            "show_scanlines": self.show_scanlines,
            "show_reflection": self.show_reflection,
            "show_strongbad": self.show_strongbad,
            "show_scrollbar": self.show_scrollbar,
            "scrollback_lines": self.scrollback_lines,
            "copy_on_select": self.copy_on_select,
            "typing_sound": bool(self.audio.typing_enabled) if self.audio else True,
            "typing_volume": round(float(self.audio.typing_volume), 2) if self.audio else 0.85,
            "voice_sound": bool(self.audio.voice_enabled) if self.audio else True,
            "bell_sound": bool(self.audio.voice_enabled) if self.audio else True,
        })
        save_user_settings(self.settings)

    def _on_destroy(self, *_):
        self.save_current_settings()
        if os.path.exists(self.event_file):
            try:
                os.remove(self.event_file)
            except OSError:
                pass
        if self.audio:
            try:
                self.audio.cleanup()
            except Exception:
                pass

    def _on_focus_in(self, *_):
        self._last_focus_time = time.monotonic()
        self._active_hw_keycode = None
        return False

    def _compute_geometry(self, width, height):
        """Calculate the bounding boxes for the computer monitor, CRT screen, and inner VTE widget."""
        style = COMPUTERS[self.current_computer].get("model_style", "compy386")
        return compute_monitor_geometry(width, height, style, self.show_backdrop)

    def _build_ui(self):
        """Construct the overlay container, VTE terminal, and bottom Homestar Runner nav bar."""
        self.overlay = Gtk.Overlay()
        self.add(self.overlay)

        # Alignment / margin container that positions the VTE widget cleanly inside the screen rect
        self.vte_align = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        _, _, (vx, vy, vw, vh) = self._compute_geometry(self.win_width, self.win_height)
        self.vte_align.set_margin_start(int(vx))
        self.vte_align.set_margin_top(int(vy))
        self.vte_align.set_margin_end(max(16, int(self.win_width - (vx + vw))))
        self.vte_align.set_margin_bottom(max(24, int(self.win_height - (vy + vh))))

        # Scrolled container providing native adjustment binding and scrolling
        self.scrolled_window = Gtk.ScrolledWindow()
        self.scrolled_window.set_hexpand(True)
        self.scrolled_window.set_vexpand(True)
        self.scrolled_window.set_shadow_type(Gtk.ShadowType.NONE)
        self.scrolled_window.set_kinetic_scrolling(False)
        v_policy = Gtk.PolicyType.AUTOMATIC if self.show_scrollbar else Gtk.PolicyType.NEVER
        self.scrolled_window.set_policy(Gtk.PolicyType.NEVER, v_policy)
        self.scrolled_window.add_events(Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK)
        self.scrolled_window.connect("scroll-event", self._on_vte_scroll_event)

        self.vte = Vte.Terminal()
        self.vte.set_scrollback_lines(self.scrollback_lines)
        self.vte.set_scroll_on_keystroke(True)
        self.vte.set_scroll_on_output(False)
        self.vte.set_audible_bell(False)
        self.vte.set_cursor_blink_mode(Vte.CursorBlinkMode.ON)
        self.vte.set_cursor_shape(Vte.CursorShape.UNDERLINE)
        self.vte.set_mouse_autohide(True)
        self.vte.set_hexpand(True)
        self.vte.set_vexpand(True)
        self.vte.add_events(Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK)

        self.vte.connect("child-exited", self._on_child_exited)
        self.vte.connect("key-press-event", self._on_vte_key_press)
        self.vte.connect("key-release-event", self._on_vte_key_release)
        self.vte.connect("button-press-event", self._on_vte_button_press)
        self.vte.connect("focus-in-event", self._on_focus_in)
        self.vte.connect("motion-notify-event", self._on_vte_motion)
        self.vte.connect("scroll-event", self._on_vte_scroll_event)
        self.vte.connect("selection-changed", self._on_vte_selection_changed)
        self.vte.connect("commit", self._on_vte_commit)
        self.vte.connect("bell", self._on_vte_bell)
        self.vte.connect("window-title-changed", self._on_vte_title_changed)

        self.scrolled_window.add(self.vte)
        self.vte_align.pack_start(self.scrolled_window, True, True, 0)
        self.overlay.add(self.vte_align)

        # Foreground transparent drawing layer for CRT scanlines, face reflection, The Paper, and Strong Bad
        self.fg_area = Gtk.DrawingArea()
        self.fg_area.set_hexpand(True)
        self.fg_area.set_vexpand(True)
        self.fg_area.add_events(Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK)
        self.fg_area.connect("draw", self._on_draw_foreground)
        self.fg_area.connect("realize", self._on_fg_realize)
        self.fg_area.connect("scroll-event", self._on_window_scroll_event)
        self.overlay.add_overlay(self.fg_area)
        self.overlay.set_overlay_pass_through(self.fg_area, True)

        # Classic Homestar Runner bottom navigation bar strip (`11_compy_email118_virus.png`)
        self.footer_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.footer_box.set_halign(Gtk.Align.CENTER)
        self.footer_box.set_valign(Gtk.Align.END)
        self.footer_box.set_margin_bottom(1)

        self._apply_button_css()

        self.btn_comp = self._make_nav_button(
            "model(F2)",
            "Switch Computer: Compy 386 / Tandy 400 / Lappy 486 (F2)",
            self._on_cycle_computer,
        )
        btn_email = self._make_nav_button(
            "sbemail(F3)",
            "Read a random Strong Bad Email (F3)",
            self._on_inject_sbemail,
        )
        btn_paper = self._make_nav_button(
            "paper(F8)",
            "Drop down The Paper / New Paper (F8)",
            self._on_toggle_paper,
        )
        btn_del = self._make_nav_button(
            "deleted",
            "Trigger DELETED!! / BALEETED! CRT flash",
            lambda *_: self.trigger_screen_alert("deleted"),
        )
        btn_room = self._make_nav_button(
            "room(F4)",
            "Toggle Computer Room Backdrop vs Floating Monitor (F4)",
            self._on_toggle_backdrop,
        )
        keys_label = "keys:on(F5)" if (self.audio and self.audio.is_available() and self.audio.typing_enabled) else "keys:off(F5)"
        self.btn_keys = self._make_nav_button(
            keys_label,
            "Toggle Keyboard Clicking Sounds (F5)",
            self._on_toggle_typing_sound,
        )
        voice_label = "voice:on(F10)" if (self.audio and self.audio.is_available() and self.audio.voice_enabled) else "voice:off(F10)"
        self.btn_voice = self._make_nav_button(
            voice_label,
            "Toggle Strong Bad Voice Clips & Bells (F10)",
            self._on_toggle_voice_sound,
        )
        btn_face = self._make_nav_button(
            "face(F6)",
            "Toggle Strong Bad CRT Face Reflection (F6)",
            self._on_toggle_reflection,
        )
        self.btn_peek = self._make_nav_button(
            "peek(F7)",
            "Toggle Translucent Peek Mode for Strong Bad (F7)",
            self._on_toggle_ghost,
        )
        btn_settings = self._make_nav_button(
            "settings(F9)",
            "Open StrongTerm Settings: Window Size, Font Size, Head Size, Audio (F9)",
            self._on_open_settings,
        )
        btn_min = self._make_nav_button("_", "Minimize Window", lambda *_: self.iconify())
        btn_max = self._make_nav_button("[]", "Toggle Maximize (F11)", self._on_toggle_maximize)
        btn_close = self._make_nav_button("x", "Close Terminal", lambda *_: self.destroy(), is_close=True)

        for b in (
            self.btn_comp,
            btn_email,
            btn_paper,
            btn_del,
            btn_room,
            self.btn_keys,
            self.btn_voice,
            btn_face,
            self.btn_peek,
            btn_settings,
            btn_min,
            btn_max,
            btn_close,
        ):
            self.footer_box.pack_start(b, False, False, 0)

        self.overlay.add_overlay(self.footer_box)

        # Dedicated bottom-right corner hook EventBox so the corner hook is always clickable and shows `se-resize` cursor
        self.corner_grip_box = Gtk.EventBox()
        self.corner_grip_box.set_visible_window(False)
        self.corner_grip_box.set_size_request(34, 34)
        self.corner_grip_box.set_halign(Gtk.Align.END)
        self.corner_grip_box.set_valign(Gtk.Align.END)
        self.corner_grip_box.set_tooltip_text("Drag corner hook to resize window")
        self.corner_grip_box.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.ENTER_NOTIFY_MASK)
        self.corner_grip_box.connect("button-press-event", self._on_grip_button_press)
        self.corner_grip_box.connect("realize", self._on_grip_realize)
        self.overlay.add_overlay(self.corner_grip_box)

        # Window-level events for custom drawing, resizing, motion, Lappy bar clicks, and bezel dragging
        self.connect("draw", self._on_draw_background)
        self.connect("configure-event", self._on_configure)
        self.add_events(
            Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.BUTTON_RELEASE_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK
            | Gdk.EventMask.SCROLL_MASK
            | Gdk.EventMask.SMOOTH_SCROLL_MASK
        )
        self.connect("button-press-event", self._on_window_button_press)
        self.connect("button-release-event", self._on_window_button_release)
        self.connect("motion-notify-event", self._on_window_motion)
        self.connect("scroll-event", self._on_window_scroll_event)

        self._build_context_menu()

    def _apply_scrollbar_visibility(self):
        v_policy = Gtk.PolicyType.AUTOMATIC if self.show_scrollbar else Gtk.PolicyType.NEVER
        if hasattr(self, "scrolled_window"):
            self.scrolled_window.set_policy(Gtk.PolicyType.NEVER, v_policy)

    def _apply_button_css(self):
        """Style the bottom navigation links and retro CRT scrollbar."""
        css = b"""
        button.hr-nav-btn {
            background: transparent;
            background-image: none;
            color: #8c8c8c;
            border: none;
            box-shadow: none;
            padding: 0px 4px;
            min-height: 18px;
            min-width: 14px;
            font-family: Sans, Monospace;
            font-size: 11px;
            font-weight: bold;
        }
        button.hr-nav-btn:hover {
            background: rgba(255, 255, 255, 0.10);
            color: #ffffff;
        }
        button.hr-nav-close {
            color: #cc5555;
        }
        button.hr-nav-close:hover {
            background: rgba(200, 30, 30, 0.85);
            color: #ffffff;
        }

        /* Retro phosphor CRT scrollbar styling */
        scrollbar {
            background: transparent;
            background-color: transparent;
            background-image: none;
            border: none;
            -GtkScrollbar-has-backward-stepper: false;
            -GtkScrollbar-has-forward-stepper: false;
        }
        scrollbar trough {
            background-color: rgba(0, 0, 0, 0.25);
            border: none;
            border-radius: 4px;
        }
        scrollbar slider {
            background-color: rgba(140, 140, 140, 0.45);
            border-radius: 4px;
            min-width: 8px;
            min-height: 24px;
            border: 1px solid rgba(255, 255, 255, 0.15);
        }
        scrollbar slider:hover {
            background-color: rgba(220, 220, 220, 0.75);
        }
        scrollbar slider:active {
            background-color: rgba(255, 255, 255, 0.95);
        }
        .compy386 scrollbar slider {
            background-color: rgba(51, 255, 51, 0.35);
            border: 1px solid rgba(51, 255, 51, 0.50);
        }
        .compy386 scrollbar slider:hover {
            background-color: rgba(51, 255, 51, 0.75);
        }
        .tandy400 scrollbar slider {
            background-color: rgba(228, 132, 0, 0.35);
            border: 1px solid rgba(228, 132, 0, 0.50);
        }
        .tandy400 scrollbar slider:hover {
            background-color: rgba(228, 132, 0, 0.75);
        }
        .lappy486 scrollbar slider {
            background-color: rgba(255, 255, 255, 0.40);
            border: 1px solid rgba(255, 255, 255, 0.60);
        }
        .lappy486 scrollbar slider:hover {
            background-color: rgba(255, 255, 255, 0.85);
        }
        """
        provider = Gtk.CssProvider()
        provider.load_from_data(css)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

    def _make_nav_button(self, label, tooltip, callback, is_close=False):
        btn = Gtk.Button(label=label)
        btn.set_tooltip_text(tooltip)
        btn.set_can_focus(False)
        ctx = btn.get_style_context()
        ctx.add_class("hr-nav-btn")
        if is_close:
            ctx.add_class("hr-nav-close")
        btn.connect("clicked", callback)
        return btn

    def _on_fg_realize(self, widget):
        """Make the foreground DrawingArea click-through so mouse events reach VTE."""
        gdk_win = widget.get_window()
        if gdk_win is not None:
            if hasattr(gdk_win, "set_pass_through"):
                gdk_win.set_pass_through(True)
            empty_region = cairo.Region(cairo.RectangleInt(0, 0, 0, 0))
            gdk_win.input_shape_combine_region(empty_region, 0, 0)

    def _sync_vte_margins(self, width=None, height=None):
        """Keep VTE margins aligned with the current computer model's inner screen area."""
        if width is None or height is None:
            width = max(600, self.get_allocated_width())
            height = max(450, self.get_allocated_height())
        _, _, (vx, vy, vw, vh) = self._compute_geometry(width, height)
        self.vte_align.set_margin_start(int(vx))
        self.vte_align.set_margin_top(int(vy))
        self.vte_align.set_margin_end(max(16, int(width - (vx + vw))))
        self.vte_align.set_margin_bottom(max(24, int(height - (vy + vh))))

    def _on_configure(self, widget, event):
        self._sync_vte_margins(event.width, event.height)
        return False

    def _on_vte_title_changed(self, terminal):
        title = terminal.get_window_title()
        if title:
            if ":" in title:
                title = title.split(":", 1)[-1].strip()
            self.lappy_subject = title[:44]
            if self.current_computer == "lappy486":
                self.queue_draw()

    def _apply_theme(self, comp_key, show_banner=False):
        """Apply CRT phosphor colors, cursor shape, palette, and 100% opaque background to VTE."""
        self.current_computer = comp_key
        theme = COMPUTERS[comp_key]

        fg = Gdk.RGBA()
        fg.parse(theme["screen_fg"])
        bg = Gdk.RGBA()
        bg.parse(theme["screen_bg"])
        # 100% solid opaque terminal screen background (never transparent to the desktop!)
        bg.alpha = 1.0

        cursor = Gdk.RGBA()
        cursor.parse(theme["cursor_color"])

        palette = []
        for hex_c in theme["palette"]:
            c = Gdk.RGBA()
            c.parse(hex_c)
            palette.append(c)

        self.vte.set_colors(fg, bg, palette)
        self.vte.set_color_cursor(cursor)
        if hasattr(self.vte, "set_color_highlight"):
            self.vte.set_color_highlight(fg)
        if hasattr(self.vte, "set_color_highlight_foreground"):
            self.vte.set_color_highlight_foreground(bg)

        if theme.get("cursor_shape") == "block":
            self.vte.set_cursor_shape(Vte.CursorShape.BLOCK)
        else:
            self.vte.set_cursor_shape(Vte.CursorShape.UNDERLINE)

        self._update_font()
        self._sync_vte_margins()

        if hasattr(self, "scrolled_window"):
            ctx = self.scrolled_window.get_style_context()
            for c in COMPUTER_ORDER:
                ctx.remove_class(c)
            ctx.add_class(comp_key)

        if show_banner:
            for line in theme["intro"]:
                self.vte.feed(line.encode("utf-8"))

        self.queue_draw()
        if hasattr(self, "fg_area"):
            self.fg_area.queue_draw()

    def _update_font(self):
        font_desc = Pango.FontDescription(f"Monospace Bold {self.font_size}")
        self.vte.set_font(font_desc)

    def _spawn_shell(self):
        """Launch the user's interactive shell inside VTE with their real Linux prompt."""
        user_shell = os.environ.get("SHELL", "/bin/bash")
        commands_dir = os.path.join(SCRIPT_DIR, "commands")
        current_path = os.environ.get("PATH", "/usr/bin:/bin")
        if os.path.isdir(commands_dir):
            new_path = f"{commands_dir}:{current_path}"
        else:
            new_path = current_path

        env_dict = dict(os.environ)
        env_dict["PATH"] = new_path
        env_dict["TERM"] = "xterm-256color"
        env_dict["STRONG_TERM_COMPUTER"] = self.current_computer
        env_dict["STRONG_TERM_EVENT_FILE"] = self.event_file
        envv = [f"{k}={v}" for k, v in env_dict.items()]

        helper_script = os.path.join(SCRIPT_DIR, "sb_helpers.sh")
        if self.command:
            argv = ["/bin/sh", "-c", self.command]
        elif os.path.basename(user_shell) == "bash" and os.path.exists(helper_script):
            argv = [user_shell, "--rcfile", helper_script, "-i"]
        else:
            argv = [user_shell]

        if hasattr(self.vte, "spawn_async"):
            self.vte.spawn_async(
                Vte.PtyFlags.DEFAULT,
                self.working_dir,
                argv,
                envv,
                GLib.SpawnFlags.DEFAULT,
                None,
                None,
                -1,
                None,
                None,
                None,
            )
        else:
            self.vte.spawn_sync(
                Vte.PtyFlags.DEFAULT,
                self.working_dir,
                argv,
                envv,
                GLib.SpawnFlags.DEFAULT,
                None,
                None,
                None,
            )

        if self.audio:
            self.audio.play_startup()

    def _trigger_glove_punch(self):
        """Animate Strong Bad's head bobbing subtly as you type."""
        self._last_key_time = time.monotonic()
        if self._next_glove == "left":
            self.anim_state["left_punch"] = 10.0
            self.anim_state["head_yaw"] = -0.45
            self._next_glove = "right"
        else:
            self.anim_state["right_punch"] = 10.0
            self.anim_state["head_yaw"] = 0.45
            self._next_glove = "left"
        self.anim_state["head_bob"] = 3.5

    def trigger_paper(self, text=">>The End<<", subtext="Click here to e-mail strong bad: strongbad@homestarrunner.com"):
        """Roll down 'The Paper' (or Lappy 'New Paper') from the top of the monitor."""
        self.paper_state["active"] = True
        self.paper_state["text"] = text or ">>The End<<"
        self.paper_state["subtext"] = subtext
        self.paper_state["hold_until"] = time.monotonic() + 4.5
        if self.audio:
            self.audio.play_paper()
        self.fg_area.queue_draw()

    def trigger_screen_alert(self, kind="deleted", title=None, subtitle=""):
        """Trigger a full-screen CRT alert flash (`DELETED!!`, `BALEETED!`, `FLAGRANT SYSTEM ERROR`)."""
        now = time.monotonic()
        self.alert_state["kind"] = kind
        if title:
            self.alert_state["title"] = title
        elif kind == "deleted":
            if self.current_computer == "tandy400":
                self.alert_state["title"] = "DELETED!!"
            else:
                self.alert_state["title"] = random.choice(["DELETED!!", "BALEETED!", "DELTEATED!"])
        elif kind == "asplode":
            self.alert_state["title"] = "A SPLODE!"
        self.alert_state["subtitle"] = subtitle
        self.alert_state["alpha"] = 1.0
        self.alert_state["hold_until"] = now + (2.8 if kind == "virus" else 1.4)
        self.anim_state["eye_squint"] = 0.55
        self.anim_state["head_bob"] = 10.0

        if self.audio:
            if kind == "virus":
                self.audio.play_virus()
            elif kind == "asplode":
                self.audio.play_asplode()
            else:
                self.audio.play_bell()
        self.fg_area.queue_draw()

    def _poll_ipc_events(self):
        """Read any visual overlay triggers written by shell helper commands (`rm`, `thepaper`, `virus`)."""
        if not os.path.exists(self.event_file):
            return
        try:
            if os.path.getsize(self.event_file) == 0:
                return
            with open(self.event_file, "r+", encoding="utf-8", errors="ignore") as f:
                lines = [ln.strip() for ln in f.readlines() if ln.strip()]
                f.seek(0)
                f.truncate()
        except OSError:
            return

        for line in lines:
            parts = line.split(":", 2)
            cmd = parts[0].upper()
            arg1 = parts[1] if len(parts) > 1 else ""
            arg2 = parts[2] if len(parts) > 2 else ""
            if cmd == "PAPER":
                self.trigger_paper(
                    text=arg1 or ">>The End<<",
                    subtext=arg2 or "Click here to e-mail strong bad: strongbad@homestarrunner.com",
                )
            elif cmd == "DELETED":
                self.trigger_screen_alert("deleted", title=arg1 or None, subtitle=arg2)
            elif cmd == "VIRUS":
                self.trigger_screen_alert("virus")
            elif cmd == "ASPLODE":
                self.trigger_screen_alert("asplode", title="YOUR HEAD A SPLODE!", subtitle=arg1)
            elif cmd == "SUBJECT" and arg1:
                self.lappy_subject = arg1[:44]
                self.queue_draw()

    def _check_cursor_occlusion(self):
        """Auto-peek when the user's terminal cursor is in the very bottom-right corner behind Strong Bad."""
        try:
            col, row = self.vte.get_cursor_position()
            cols = max(1, self.vte.get_column_count())
            rows = max(1, self.vte.get_row_count())
            vadj = self.vte.get_vadjustment()
            top_row = int(vadj.get_value()) if vadj is not None else max(0, row - rows + 1)
            vis_row = row - top_row
            self.sb_cursor_occluded = (vis_row >= rows * 0.72 and col >= cols * 0.65)
        except Exception:
            self.sb_cursor_occluded = False

    def _on_vte_bell(self, terminal):
        """Play authentic Strong Bad DELETED! / BZZT-BOOP! sound when terminal bell rings."""
        if self.audio:
            self.audio.play_bell()
        self.anim_state["head_bob"] = 10.0
        self.anim_state["eye_squint"] = 0.45
        self.fg_area.queue_draw()

    def _on_grip_realize(self, widget):
        gdk_win = widget.get_window()
        if gdk_win is not None:
            cursor = Gdk.Cursor.new_from_name(self.get_display(), "se-resize")
            gdk_win.set_cursor(cursor)

    def _on_grip_button_press(self, widget, event):
        if event.type == Gdk.EventType.BUTTON_PRESS and event.button == 1:
            self.begin_resize_drag(
                Gdk.WindowEdge.SOUTH_EAST,
                event.button,
                int(event.x_root),
                int(event.y_root),
                event.time,
            )
            return True
        return False

    def _detect_resize_edge(self, x, y, width, height):
        """Return a `Gdk.WindowEdge` if `(x, y)` is on a corner hook or outer resize border."""
        comp_rect, _, _ = self._compute_geometry(width, height)
        cx, cy, cw, ch = comp_rect
        mon_bot = cy + int(ch * 0.895)

        # 1. Bottom-right corner hooks (window corner hook, monitor bezel corner hook, monitor base corner)
        if (
            (x >= width - 38 and y >= height - 38)
            or (abs(x - (cx + cw)) < 28 and abs(y - mon_bot) < 28)
            or (abs(x - (cx + cw)) < 28 and abs(y - (cy + ch)) < 28)
        ):
            return Gdk.WindowEdge.SOUTH_EAST

        # 2. Other corners
        if (x <= 24 and y >= height - 28) or (abs(x - cx) < 22 and abs(y - mon_bot) < 24):
            return Gdk.WindowEdge.SOUTH_WEST
        if (x >= width - 24 and y <= 24) or (abs(x - (cx + cw)) < 22 and abs(y - cy) < 22):
            return Gdk.WindowEdge.NORTH_EAST
        if (x <= 24 and y <= 24) or (abs(x - cx) < 22 and abs(y - cy) < 22):
            return Gdk.WindowEdge.NORTH_WEST

        # 3. Outer edges of monitor housing / window
        if abs(x - (cx + cw)) < 12 or x >= width - 10:
            return Gdk.WindowEdge.EAST
        if abs(x - cx) < 12 or x <= 10:
            return Gdk.WindowEdge.WEST
        if abs(y - cy) < 12 or y <= 10:
            return Gdk.WindowEdge.NORTH
        return None

    def _update_resize_cursor(self, x, y):
        gdk_win = self.get_window()
        if gdk_win is None:
            return
        width = self.get_allocated_width()
        height = self.get_allocated_height()
        edge = self._detect_resize_edge(x, y, width, height)
        cursor_map = {
            Gdk.WindowEdge.SOUTH_EAST: "se-resize",
            Gdk.WindowEdge.SOUTH_WEST: "sw-resize",
            Gdk.WindowEdge.NORTH_EAST: "ne-resize",
            Gdk.WindowEdge.NORTH_WEST: "nw-resize",
            Gdk.WindowEdge.EAST: "ew-resize",
            Gdk.WindowEdge.WEST: "ew-resize",
            Gdk.WindowEdge.NORTH: "ns-resize",
            Gdk.WindowEdge.SOUTH: "ns-resize",
        }
        cname = cursor_map.get(edge)
        if cname != getattr(self, "_current_cursor_name", None):
            self._current_cursor_name = cname
            cursor = Gdk.Cursor.new_from_name(self.get_display(), cname) if cname else None
            gdk_win.set_cursor(cursor)

    def _check_sb_hover(self, win_x, win_y):
        """Detect when mouse hovers over Strong Bad's lower-right head dome to trigger peek fade."""
        width = self.get_allocated_width()
        height = self.get_allocated_height()
        scale = max(0.2, self.sb_scale)
        dx = (win_x - width * 0.885) / max(1.0, width * 0.175 * scale)
        dy = (win_y - height * 1.02) / max(1.0, height * 0.245 * scale)
        is_hover = (dx * dx + dy * dy <= 1.0) and (win_y < height - 24)
        if is_hover != self.sb_hovered:
            self.sb_hovered = is_hover
            self.fg_area.queue_draw()

    def _on_window_motion(self, widget, event):
        # Start window drag only if button 1 is held down AND cursor moved past 8px threshold
        if self._drag_origin is not None:
            if event.state & Gdk.ModifierType.BUTTON1_MASK:
                ox, oy, btn, _ = self._drag_origin
                if math.hypot(event.x_root - ox, event.y_root - oy) > 8.0:
                    self._drag_origin = None
                    self.begin_move_drag(btn, int(event.x_root), int(event.y_root), event.time)
                    return True
            else:
                self._drag_origin = None

        self._update_resize_cursor(event.x, event.y)
        self._check_sb_hover(event.x, event.y)
        return False

    def _on_window_button_release(self, widget, event):
        self._drag_origin = None
        return False

    def _on_vte_motion(self, widget, event):
        win_x = event.x + self.vte_align.get_margin_start()
        win_y = event.y + self.vte_align.get_margin_top()
        self._update_resize_cursor(win_x, win_y)
        self._check_sb_hover(win_x, win_y)
        return False

    def _on_tick(self):
        """Update animations, poll shell overlay events, and redraw ONLY when state changed."""
        now = time.monotonic()
        self._power_phase = (self._power_phase + 0.12) % (2 * math.pi)
        changed = False

        self._poll_ipc_events()
        old_occ = self.sb_cursor_occluded
        self._check_cursor_occlusion()
        if self.sb_cursor_occluded != old_occ:
            changed = True

        for key in ("left_punch", "right_punch", "head_bob"):
            if self.anim_state[key] > 0.1:
                self.anim_state[key] *= 0.68
                changed = True
            elif self.anim_state[key] != 0.0:
                self.anim_state[key] = 0.0
                changed = True

        if abs(self.anim_state["head_yaw"]) > 0.02:
            self.anim_state["head_yaw"] *= 0.78
            changed = True
        elif self.anim_state["head_yaw"] != 0.0:
            self.anim_state["head_yaw"] = 0.0
            changed = True

        # Periodic subtle eye blink / squint in CRT reflection
        if now >= self._next_blink_time:
            self.anim_state["eye_squint"] = max(self.anim_state["eye_squint"], 0.65)
            self._next_blink_time = now + random.uniform(4.5, 9.0)
            changed = True
        elif self.anim_state["eye_squint"] > 0.02 and now >= self.alert_state["hold_until"]:
            self.anim_state["eye_squint"] *= 0.76
            if self.anim_state["eye_squint"] < 0.03:
                self.anim_state["eye_squint"] = 0.0
            changed = True

        # Animate The Paper / New Paper roll-down and retraction
        if self.paper_state["active"]:
            if now < self.paper_state["hold_until"]:
                if self.paper_state["progress"] < 1.0:
                    self.paper_state["progress"] = min(1.0, self.paper_state["progress"] + 0.14)
                    changed = True
            else:
                self.paper_state["progress"] = max(0.0, self.paper_state["progress"] - 0.12)
                changed = True
                if self.paper_state["progress"] <= 0.01:
                    self.paper_state["active"] = False
                    self.paper_state["progress"] = 0.0

        # Animate full-screen CRT alert fadeout (`DELETED!!`, `FLAGRANT SYSTEM ERROR`)
        if self.alert_state["alpha"] > 0.01:
            if now >= self.alert_state["hold_until"]:
                self.alert_state["alpha"] = max(0.0, self.alert_state["alpha"] - 0.14)
                changed = True

        # Smooth peek translucency transition on hover, F7 toggle, or when cursor is behind Strong Bad's head
        should_peek = self.sb_ghost_mode or self.sb_hovered or self.sb_cursor_occluded
        target_opacity = 0.22 if should_peek else 1.0
        if abs(self.sb_opacity - target_opacity) > 0.02:
            self.sb_opacity += (target_opacity - self.sb_opacity) * 0.32
            changed = True
        elif self.sb_opacity != target_opacity:
            self.sb_opacity = target_opacity
            changed = True

        if changed:
            self.fg_area.queue_draw()
        return True

    def _on_vte_commit(self, terminal, text, size):
        """Fallback for compose/IME character commits that bypassed key-press."""
        now = time.monotonic()
        if getattr(self, "_last_key_press_time", 0.0) and (now - self._last_key_press_time < 0.08):
            return
        self._trigger_glove_punch()
        if self.audio:
            is_space = (text == " ")
            is_heavy = (text in ("\r", "\n"))
            self.audio.play_key(is_heavy=is_heavy, is_space=is_space)

    def _on_vte_key_release(self, widget, event):
        if event.hardware_keycode == self._active_hw_keycode:
            self._active_hw_keycode = None
        return False

    def _on_vte_key_press(self, widget, event):
        """Handle terminal shortcuts, zero-latency typing audio, and WSLg focus-click repeat guard."""
        now = time.monotonic()
        ctrl = bool(event.state & Gdk.ModifierType.CONTROL_MASK)
        shift = bool(event.state & Gdk.ModifierType.SHIFT_MASK)
        keyval = event.keyval
        hw_code = event.hardware_keycode

        modifier_keys = {
            Gdk.KEY_Shift_L, Gdk.KEY_Shift_R,
            Gdk.KEY_Control_L, Gdk.KEY_Control_R,
            Gdk.KEY_Alt_L, Gdk.KEY_Alt_R,
            Gdk.KEY_Super_L, Gdk.KEY_Super_R,
            Gdk.KEY_Caps_Lock,
        }

        # Standard terminal keyboard scrolling shortcuts:
        # Shift+PageUp / Shift+PageDown: scroll one full page
        # Shift+Home / Shift+End: scroll to top of scrollback / scroll to active prompt
        # Shift+Up / Shift+Down: scroll line by line
        if shift:
            vadj = self.vte.get_vadjustment()
            if vadj is not None:
                lower = vadj.get_lower()
                page_size = vadj.get_page_size()
                upper = max(lower, vadj.get_upper() - page_size)
                page_inc = vadj.get_page_increment() or max(10.0, page_size * 0.8)
                step_inc = vadj.get_step_increment() or 1.0
                cur = vadj.get_value()

                if keyval in (Gdk.KEY_Page_Up, Gdk.KEY_KP_Page_Up):
                    vadj.set_value(max(lower, cur - page_inc))
                    return True
                if keyval in (Gdk.KEY_Page_Down, Gdk.KEY_KP_Page_Down):
                    vadj.set_value(min(upper, cur + page_inc))
                    return True
                if keyval in (Gdk.KEY_Home, Gdk.KEY_KP_Home):
                    vadj.set_value(lower)
                    return True
                if keyval in (Gdk.KEY_End, Gdk.KEY_KP_End):
                    vadj.set_value(upper)
                    return True
                if keyval in (Gdk.KEY_Up, Gdk.KEY_KP_Up):
                    vadj.set_value(max(lower, cur - step_inc))
                    return True
                if keyval in (Gdk.KEY_Down, Gdk.KEY_KP_Down):
                    vadj.set_value(min(upper, cur + step_inc))
                    return True

        # Guard against WSLg/XWayland synthetic key-repeat bursts right after clicking to focus the window:
        # When the same hardware keycode fires again without a key-release within the initial repeat delay
        # (< 420ms right after focusing/clicking, or < 240ms normally), swallow the bogus repeat!
        if keyval not in modifier_keys:
            if hw_code == self._active_hw_keycode:
                repeat_threshold = 0.42 if (now - self._last_focus_time) < 2.0 else 0.24
                if (now - self._first_keydown_time) < repeat_threshold:
                    return True
            else:
                self._active_hw_keycode = hw_code
                self._first_keydown_time = now

            self._trigger_glove_punch()
            self._last_key_press_time = now
            if self.audio:
                is_heavy = keyval in (
                    Gdk.KEY_Return,
                    Gdk.KEY_KP_Enter,
                    Gdk.KEY_space,
                    Gdk.KEY_BackSpace,
                )
                is_space = (keyval == Gdk.KEY_space)
                self.audio.play_key(is_heavy=is_heavy, is_space=is_space)

        # Function key shortcuts for Strong Bad features & Settings
        if keyval == Gdk.KEY_F2:
            self._on_cycle_computer()
            return True
        if keyval == Gdk.KEY_F3:
            self._on_inject_sbemail()
            return True
        if keyval == Gdk.KEY_F4:
            self._on_toggle_backdrop()
            return True
        if keyval == Gdk.KEY_F5:
            self._on_toggle_typing_sound()
            return True
        if keyval == Gdk.KEY_F6:
            self._on_toggle_reflection()
            return True
        if keyval == Gdk.KEY_F7:
            self._on_toggle_ghost()
            return True
        if keyval == Gdk.KEY_F8:
            self._on_toggle_paper()
            return True
        if keyval == Gdk.KEY_F9 or (ctrl and keyval == Gdk.KEY_comma):
            self._on_open_settings()
            return True
        if keyval == Gdk.KEY_F10:
            self._on_toggle_voice_sound()
            return True
        if keyval == Gdk.KEY_F11:
            self._on_toggle_maximize()
            return True

        # Standard Linux terminal shortcuts: Copy / Paste / Zoom
        if (ctrl and shift and keyval in (Gdk.KEY_C, Gdk.KEY_c)) or (ctrl and keyval == Gdk.KEY_Insert):
            self.vte.copy_clipboard_format(Vte.Format.TEXT)
            return True
        if ctrl and not shift and keyval in (Gdk.KEY_C, Gdk.KEY_c) and self.vte.get_has_selection():
            self.vte.copy_clipboard_format(Vte.Format.TEXT)
            self.vte.unselect_all()
            return True
        if (ctrl and shift and keyval in (Gdk.KEY_V, Gdk.KEY_v)) or (shift and keyval == Gdk.KEY_Insert):
            self.vte.paste_clipboard()
            return True

        if ctrl and (keyval in (Gdk.KEY_plus, Gdk.KEY_equal, Gdk.KEY_KP_Add)):
            self.font_size = min(36, self.font_size + 1)
            self._update_font()
            self.save_current_settings()
            return True
        if ctrl and keyval in (Gdk.KEY_minus, Gdk.KEY_KP_Subtract):
            self.font_size = max(8, self.font_size - 1)
            self._update_font()
            self.save_current_settings()
            return True
        if ctrl and keyval in (Gdk.KEY_0, Gdk.KEY_KP_0):
            self.font_size = 14
            self._update_font()
            self.save_current_settings()
            return True

        return False

    def _on_vte_scroll_event(self, widget, event):
        """Handle Ctrl+Wheel font zoom or fallback wheel scroll on VTE terminal."""
        if event.state & Gdk.ModifierType.CONTROL_MASK:
            success, dx, dy = (
                event.get_scroll_deltas()
                if event.direction == Gdk.ScrollDirection.SMOOTH
                else (True, 0.0, -1.0 if event.direction == Gdk.ScrollDirection.UP else 1.0)
            )
            if success and dy != 0.0:
                if dy < 0:
                    self.font_size = min(36, self.font_size + 1)
                else:
                    self.font_size = max(8, self.font_size - 1)
                self._update_font()
                self.save_current_settings()
                return True

        if not self.show_scrollbar:
            # When scrollbar is hidden, manually advance vadjustment so wheel scrolling always works
            return self._on_window_scroll_event(widget, event)

        return False

    def _on_window_scroll_event(self, widget, event):
        """Scroll terminal when mouse wheel is turned anywhere over the monitor window."""
        if event.state & Gdk.ModifierType.CONTROL_MASK:
            return self._on_vte_scroll_event(widget, event)

        vadj = self.vte.get_vadjustment()
        if not vadj:
            return False

        step = max(1.0, vadj.get_step_increment())
        page_size = vadj.get_page_size()
        lower = vadj.get_lower()
        upper = max(lower, vadj.get_upper() - page_size)
        cur = vadj.get_value()
        scroll_unit = step * 3.0

        if event.direction == Gdk.ScrollDirection.UP:
            new_val = max(lower, cur - scroll_unit)
            if new_val != cur:
                vadj.set_value(new_val)
            return True
        elif event.direction == Gdk.ScrollDirection.DOWN:
            new_val = min(upper, cur + scroll_unit)
            if new_val != cur:
                vadj.set_value(new_val)
            return True
        elif event.direction == Gdk.ScrollDirection.SMOOTH:
            success, dx, dy = event.get_scroll_deltas()
            if success and dy != 0.0:
                new_val = max(lower, min(upper, cur + dy * scroll_unit))
                if new_val != cur:
                    vadj.set_value(new_val)
                return True
        return False

    def _build_context_menu(self):
        """Right-click context menu for copy/paste, Settings, computer switching, and Strong Bad extras."""
        self.menu = Gtk.Menu()

        self.item_copy = Gtk.MenuItem(label="Copy (Ctrl+Shift+C)")
        self.item_copy.connect("activate", lambda *_: self.vte.copy_clipboard_format(Vte.Format.TEXT))
        self.menu.append(self.item_copy)

        item_paste = Gtk.MenuItem(label="Paste (Ctrl+Shift+V)")
        item_paste.connect("activate", lambda *_: self.vte.paste_clipboard())
        self.menu.append(item_paste)

        item_select_all = Gtk.MenuItem(label="Select All")
        item_select_all.connect("activate", lambda *_: self.vte.select_all())
        self.menu.append(item_select_all)

        item_copy_select = Gtk.CheckMenuItem(label="Copy Text on Select")
        item_copy_select.set_active(self.copy_on_select)
        item_copy_select.connect("toggled", self._on_toggle_copy_on_select)
        self.menu.append(item_copy_select)

        self.menu.append(Gtk.SeparatorMenuItem())

        item_settings = Gtk.MenuItem(label="Settings: Size, Font, Head, Audio... (F9)")
        item_settings.connect("activate", self._on_open_settings)
        self.menu.append(item_settings)

        item_comp = Gtk.MenuItem(label="Switch Computer: Compy 386 / Tandy 400 / Lappy 486 (F2)")
        item_comp.connect("activate", self._on_cycle_computer)
        self.menu.append(item_comp)

        item_sb = Gtk.MenuItem(label="Read Random Strong Bad Email (F3)")
        item_sb.connect("activate", self._on_inject_sbemail)
        self.menu.append(item_sb)

        item_paper = Gtk.MenuItem(label="Drop Down The Paper / New Paper (F8)")
        item_paper.connect("activate", self._on_toggle_paper)
        self.menu.append(item_paper)

        item_del = Gtk.MenuItem(label="Trigger DELETED!! Screen Flash")
        item_del.connect("activate", lambda *_: self.trigger_screen_alert("deleted"))
        self.menu.append(item_del)

        item_virus = Gtk.MenuItem(label="Trigger FLAGRANT SYSTEM ERROR (Virus)")
        item_virus.connect("activate", lambda *_: self.trigger_screen_alert("virus"))
        self.menu.append(item_virus)

        item_keys = Gtk.MenuItem(label="Toggle Keyboard Clicking Sounds (F5)")
        item_keys.connect("activate", self._on_toggle_typing_sound)
        self.menu.append(item_keys)

        item_voice = Gtk.MenuItem(label="Toggle Strong Bad Voice Clips & Bells (F10)")
        item_voice.connect("activate", self._on_toggle_voice_sound)
        self.menu.append(item_voice)

        item_scan = Gtk.MenuItem(label="Toggle CRT Glare & Scanlines")
        item_scan.connect("activate", self._on_toggle_scanlines)
        self.menu.append(item_scan)

        item_face = Gtk.MenuItem(label="Toggle Face Reflection in Screen (F6)")
        item_face.connect("activate", self._on_toggle_reflection)
        self.menu.append(item_face)

        item_ghost = Gtk.MenuItem(label="Toggle Strong Bad Ghost / Peek Mode (F7)")
        item_ghost.connect("activate", self._on_toggle_ghost)
        self.menu.append(item_ghost)

        item_head = Gtk.MenuItem(label="Toggle Strong Bad Foreground Head")
        item_head.connect("activate", self._on_toggle_strongbad)
        self.menu.append(item_head)

        item_room = Gtk.MenuItem(label="Toggle Computer Room Backdrop (F4)")
        item_room.connect("activate", self._on_toggle_backdrop)
        self.menu.append(item_room)

        item_scrollbar = Gtk.CheckMenuItem(label="Show CRT Scrollbar")
        item_scrollbar.set_active(self.show_scrollbar)
        item_scrollbar.connect("toggled", self._on_toggle_scrollbar)
        self.menu.append(item_scrollbar)

        self.menu.append(Gtk.SeparatorMenuItem())

        item_reset = Gtk.MenuItem(label="Reset Terminal")
        item_reset.connect("activate", lambda *_: self.vte.reset(True, True))
        self.menu.append(item_reset)

        item_quit = Gtk.MenuItem(label="DELETED! (Quit Terminal)")
        item_quit.connect("activate", lambda *_: self.destroy())
        self.menu.append(item_quit)

        self.menu.show_all()

    def _popup_context_menu(self, event):
        if hasattr(self, "item_copy"):
            self.item_copy.set_sensitive(self.vte.get_has_selection())
        self.menu.popup_at_pointer(event)

    def _on_vte_selection_changed(self, terminal):
        if self.copy_on_select and terminal.get_has_selection():
            terminal.copy_clipboard_format(Vte.Format.TEXT)

    def _on_toggle_copy_on_select(self, widget=None):
        if widget is not None and hasattr(widget, "get_active"):
            self.copy_on_select = widget.get_active()
        else:
            self.copy_on_select = not self.copy_on_select
        self.save_current_settings()

    def _on_vte_button_press(self, widget, event):
        self._last_focus_time = time.monotonic()
        self._active_hw_keycode = None
        if event.type == Gdk.EventType.BUTTON_PRESS and event.button == 3:
            self._popup_context_menu(event)
            return True
        if event.button == 1 and not self.vte.has_focus():
            self.vte.grab_focus()
        return False

    def _on_window_button_press(self, widget, event):
        """Handle right-click menu, corner resize, Lappy bar clicks, and thresholded bezel dragging."""
        self._last_focus_time = time.monotonic()
        self._active_hw_keycode = None
        if Gtk.get_event_widget(event) is self.vte or (
            event.window is not None and event.window == self.vte.get_window()
        ):
            return False
        if event.type == Gdk.EventType.BUTTON_PRESS:
            if event.button == 3:
                self._popup_context_menu(event)
                return True
            if event.button == 1:
                width = self.get_allocated_width()
                height = self.get_allocated_height()
                comp_rect, screen_rect, vte_rect = self._compute_geometry(width, height)
                sx, sy, sw, sh = screen_rect
                vx, vy, vw, vh = vte_rect
                cx, cy, cw, ch = comp_rect

                # 0. If The Paper is rolled down at the top, clicking it retracts it
                if self.paper_state["active"] and event.y <= height * 0.22:
                    self.paper_state["hold_until"] = 0.0
                    return True

                # 1. Corner hook & edge resize
                resize_edge = self._detect_resize_edge(event.x, event.y, width, height)
                if resize_edge is not None:
                    self.begin_resize_drag(
                        resize_edge,
                        event.button,
                        int(event.x_root),
                        int(event.y_root),
                        event.time,
                    )
                    return True

                # 2. Interactive Lappy 486 Bottom '[R]eply  [F]orward  [D]elete' Bar
                if self.current_computer == "lappy486":
                    act_h = max(26, int(sh * 0.098))
                    if sx <= event.x <= sx + sw and (sy + sh - act_h) <= event.y <= (sy + sh):
                        rel_x = event.x - sx
                        if rel_x < 75:
                            self.vte.grab_focus()
                            self.vte.feed_child(b"\n")
                        elif rel_x < 165:
                            self._on_inject_sbemail()
                        else:
                            self.trigger_screen_alert("deleted")
                        return True

                # 3. Check if click landed inside VTE terminal rect
                if vx <= event.x <= vx + vw and vy <= event.y <= vy + vh:
                    return False

                # 4. Otherwise, click was on the bezel / desk / wall: focus VTE and record drag origin
                # (Only start window move drag in `_on_window_motion` if user actually drags > 8px!)
                self.vte.grab_focus()
                self._drag_origin = (event.x_root, event.y_root, event.button, event.time)
                return True
        return False

    def set_computer_model(self, comp_key):
        self._apply_theme(comp_key, show_banner=False)
        if self.audio:
            self.audio.set_computer(comp_key)
            self.audio.play_startup()
        self.save_current_settings()

    def _on_cycle_computer(self, *_):
        idx = COMPUTER_ORDER.index(self.current_computer)
        next_comp = COMPUTER_ORDER[(idx + 1) % len(COMPUTER_ORDER)]
        self.set_computer_model(next_comp)

    def _on_open_settings(self, *_):
        dlg = StrongTermSettingsDialog(self)
        dlg.run()

    def _on_inject_sbemail(self, *_):
        subj, body = random.choice(SBEMAIL_QUOTES)
        self.lappy_subject = subj
        color_code = "\033[1;32m" if self.current_computer == "tandy400" else "\033[1;37m"
        formatted = (
            f"\r\n{color_code}"
            + body.replace("\n", "\r\n")
            + "\033[0m\r\n\r\n"
        )
        self.vte.feed(formatted.encode("utf-8"))
        self._trigger_glove_punch()
        self.trigger_paper()

    def _on_toggle_paper(self, *_):
        if self.paper_state["active"] and self.paper_state["hold_until"] > time.monotonic():
            self.paper_state["hold_until"] = 0.0
        else:
            self.trigger_paper()

    def _on_toggle_typing_sound(self, *_):
        if self.audio and self.audio.is_available():
            self.audio.typing_enabled = not self.audio.typing_enabled
            label = "keys:on(F5)" if self.audio.typing_enabled else "keys:off(F5)"
            if hasattr(self, "btn_keys"):
                self.btn_keys.set_label(label)
            self.save_current_settings()
        elif self.audio:
            sys.stderr.write("[StrongTerm Audio] Cannot toggle key clicks: No audio player found in PATH.\n")

    def _on_toggle_voice_sound(self, *_):
        if self.audio and self.audio.is_available():
            self.audio.voice_enabled = not self.audio.voice_enabled
            label = "voice:on(F10)" if self.audio.voice_enabled else "voice:off(F10)"
            if hasattr(self, "btn_voice"):
                self.btn_voice.set_label(label)
            self.save_current_settings()
        elif self.audio:
            sys.stderr.write("[StrongTerm Audio] Cannot toggle voice clips: No audio player found in PATH.\n")

    def _on_toggle_ghost(self, *_):
        self.sb_ghost_mode = not self.sb_ghost_mode
        label = "peek:on(F7)" if self.sb_ghost_mode else "peek(F7)"
        if hasattr(self, "btn_peek"):
            self.btn_peek.set_label(label)
        self.fg_area.queue_draw()

    def _on_toggle_backdrop(self, *_):
        self.show_backdrop = not self.show_backdrop
        self._sync_vte_margins()
        self.queue_draw()
        self.fg_area.queue_draw()
        self.save_current_settings()

    def _on_toggle_scanlines(self, *_):
        self.show_scanlines = not self.show_scanlines
        self.fg_area.queue_draw()
        self.save_current_settings()

    def _on_toggle_reflection(self, *_):
        self.show_reflection = not self.show_reflection
        self.fg_area.queue_draw()
        self.save_current_settings()

    def _on_toggle_strongbad(self, *_):
        self.show_strongbad = not self.show_strongbad
        self.fg_area.queue_draw()
        self.save_current_settings()

    def _on_toggle_scrollbar(self, widget=None):
        if widget is not None and hasattr(widget, "get_active"):
            self.show_scrollbar = widget.get_active()
        else:
            self.show_scrollbar = not self.show_scrollbar
        self._apply_scrollbar_visibility()
        self.save_current_settings()

    def _on_toggle_maximize(self, *_):
        if self.is_maximized():
            self.unmaximize()
        else:
            self.maximize()

    def _on_child_exited(self, terminal, status):
        self.destroy()

    def _on_draw_background(self, widget, cr):
        """Paint computer room wall, brown desk, Homestar Runner footer, and the 100% opaque retro monitor."""
        width = widget.get_allocated_width()
        height = widget.get_allocated_height()
        theme = COMPUTERS[self.current_computer]

        cr.save()
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0.0, 0.0, 0.0, 0.0)
        cr.paint()
        cr.restore()

        draw_desk_and_backdrop(cr, width, height, show_backdrop=self.show_backdrop, theme=theme)

        comp_rect, screen_rect, _ = self._compute_geometry(width, height)
        disk_active = (time.monotonic() - self._last_key_time) < 0.18
        draw_floating_computer(
            cr,
            comp_rect,
            screen_rect,
            theme,
            power_pulse=self._power_phase,
            disk_active=disk_active,
            lappy_subject=self.lappy_subject,
        )
        return False

    def _on_draw_foreground(self, widget, cr):
        """Paint subtle additive CRT reflection, scanlines, alerts, The Paper, and Strong Bad's head."""
        width = widget.get_allocated_width()
        height = widget.get_allocated_height()
        theme = COMPUTERS[self.current_computer]
        comp_rect, screen_rect, _ = self._compute_geometry(width, height)

        if self.show_reflection and self.reflection_opacity > 0.01:
            draw_face_reflection(
                cr,
                screen_rect,
                width,
                height,
                theme,
                self.anim_state,
                reflection_opacity=self.reflection_opacity,
            )

        if self.alert_state["alpha"] > 0.01:
            draw_screen_alert_overlay(cr, screen_rect, theme, self.alert_state)

        if self.show_scanlines:
            draw_crt_scanlines(cr, screen_rect, theme)

        if self.paper_state["progress"] > 0.01:
            draw_the_paper_overlay(cr, comp_rect, screen_rect, width, height, theme, self.paper_state)

        if self.show_strongbad and self.sb_scale > 0.02:
            draw_strong_bad_foreground(
                cr,
                width,
                height,
                self.anim_state,
                opacity=self.sb_opacity,
                theme=theme,
                scale=self.sb_scale,
            )

        draw_resize_grip(cr, comp_rect, width, height, show_backdrop=self.show_backdrop)
        return False


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        prog="strong-term",
        description="Strong Bad Email Linux Terminal Emulator (Compy 386 / Tandy 400 / Lappy 486)",
    )
    parser.add_argument(
        "-c",
        "--computer",
        choices=COMPUTER_ORDER,
        default=None,
        help="Select initial Strong Bad computer model (compy386, tandy400, lappy486)",
    )
    parser.add_argument(
        "-e",
        "--command",
        help="Execute a specific command inside the terminal instead of the default shell",
    )
    parser.add_argument(
        "-w",
        "--working-directory",
        help="Set the initial working directory",
    )
    parser.add_argument(
        "--backdrop",
        action="store_true",
        default=None,
        help="Start with Strong Bad's computer room backdrop enabled",
    )
    parser.add_argument(
        "--no-backdrop",
        action="store_false",
        dest="backdrop",
        help="Start in floating monitor mode without the computer room wall and desk",
    )
    parser.add_argument(
        "--scrollbar",
        action="store_true",
        default=None,
        help="Show the retro CRT terminal scrollbar",
    )
    parser.add_argument(
        "--no-scrollbar",
        action="store_false",
        dest="scrollbar",
        help="Hide the CRT terminal scrollbar",
    )
    parser.add_argument(
        "--scrollback-lines",
        type=int,
        default=None,
        help="Set scrollback history line limit (default: 10000)",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run an offscreen Cairo rendering & module verification self-test and exit",
    )
    return parser.parse_args(argv)


def run_self_test():
    """Render both background, overlays, and foreground layers to an offscreen Cairo image surface."""
    W, H = 940, 720
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(surface)
    for key, theme in COMPUTERS.items():
        style = theme.get("model_style", "compy386")
        comp_rect, screen_rect, _ = compute_monitor_geometry(W, H, style, show_backdrop=True)
        draw_desk_and_backdrop(cr, W, H, show_backdrop=True, theme=theme)
        draw_floating_computer(cr, comp_rect, screen_rect, theme, power_pulse=1.0, disk_active=True)
        draw_face_reflection(
            cr,
            screen_rect,
            W,
            H,
            theme,
            {"head_bob": 4.0, "head_yaw": 0.5, "eye_squint": 0.2},
            reflection_opacity=0.20,
        )
        draw_screen_alert_overlay(cr, screen_rect, theme, {"kind": "deleted", "alpha": 0.8, "title": "DELETED!!"})
        draw_crt_scanlines(cr, screen_rect, theme)
        draw_the_paper_overlay(cr, comp_rect, screen_rect, W, H, theme, {"progress": 1.0, "text": ">>The End<<"})
        draw_strong_bad_foreground(
            cr,
            W,
            H,
            {"head_bob": 4.0, "head_yaw": 0.5, "left_punch": 12.0, "right_punch": 0.0},
            opacity=1.0,
            theme=theme,
            scale=1.0,
        )
        draw_resize_grip(cr, comp_rect, W, H, show_backdrop=False)
    print("StrongTerm Cairo render & theme self-test passed.")
    return 0


def main(argv=None):
    args = parse_args(argv)
    if args.self_test:
        return run_self_test()

    win = StrongTermWindow(
        initial_computer=args.computer,
        command=args.command,
        working_dir=args.working_directory,
        show_backdrop=args.backdrop,
        show_scrollbar=args.scrollbar,
        scrollback_lines=args.scrollback_lines,
    )
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    win.vte.grab_focus()
    Gtk.main()
    return 0


if __name__ == "__main__":
    sys.exit(main())
