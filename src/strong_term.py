#!/usr/bin/env python3
"""
StrongTerm - Strong Bad Email Linux Terminal Emulator.

Features:
- Floating retro computer frame (Compy 386, Tandy 400, Lappy 486)
- Over-the-shoulder view of the back of Strong Bad's luchador mask head & boxing gloves
- Animated boxing gloves & head bobbing as you type
- Full VTE-2.91 Linux terminal emulation with copy/paste, zoom, custom shell commands, and transparency
"""

import argparse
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
    draw_crt_scanlines,
    draw_desk_and_backdrop,
    draw_face_reflection,
    draw_floating_computer,
    draw_strong_bad_foreground,
)
from themes import COMPUTER_ORDER, COMPUTERS, SBEMAIL_QUOTES


class StrongTermWindow(Gtk.Window):
    """Main GTK3 RGBA window with floating CRT computer and Strong Bad in the foreground."""

    def __init__(self, initial_computer="compy386", command=None, working_dir=None, show_backdrop=False):
        super().__init__(title="StrongTerm - Strong Bad Email Terminal")

        self.current_computer = initial_computer if initial_computer in COMPUTERS else "compy386"
        self.show_backdrop = show_backdrop
        self.show_scanlines = True
        self.show_reflection = True
        self.show_strongbad = True
        self.font_size = 13
        self.command = command
        self.working_dir = working_dir or os.getcwd()

        # Animation state for Strong Bad's head and boxing gloves
        self.anim_state = {
            "head_bob": 0.0,
            "head_yaw": 0.0,
            "left_punch": 0.0,
            "right_punch": 0.0,
        }
        self._next_glove = "left"
        self._last_key_time = 0.0
        self._power_phase = 0.0

        self.set_default_size(940, 720)
        self.set_size_request(680, 520)
        self.set_decorated(False)
        self.set_app_paintable(True)

        # Enable RGBA visual for true floating window / transparent desktop overlay
        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual is not None and screen.is_composited():
            self.set_visual(visual)

        self._build_ui()
        self._apply_theme(self.current_computer, show_banner=True)
        self._spawn_shell()

        # 30 FPS animation timer for boxing glove return & CRT LED pulse
        GLib.timeout_add(33, self._on_tick)

    def _compute_geometry(self, width, height):
        """Calculate the bounding boxes for the floating computer and inner VTE screen."""
        comp_x = 38
        comp_y = 14
        comp_w = width - 76
        # Reserve bottom area for Strong Bad's head and boxing gloves
        sb_reserve = 175 if self.show_strongbad else 30
        comp_h = max(260, height - sb_reserve - comp_y)

        screen_x = comp_x + 30
        screen_y = comp_y + 38
        screen_w = max(200, comp_w - 60)
        screen_h = max(160, comp_h - 86)

        return (comp_x, comp_y, comp_w, comp_h), (screen_x, screen_y, screen_w, screen_h)

    def _build_ui(self):
        """Construct the overlay container, VTE terminal, and floating bezel controls."""
        self.overlay = Gtk.Overlay()
        self.add(self.overlay)

        # Alignment / margin container that positions the VTE widget inside the CRT screen rect
        self.vte_align = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.vte_align.set_margin_start(68)
        self.vte_align.set_margin_end(68)
        self.vte_align.set_margin_top(52)
        self.vte_align.set_margin_bottom(223)

        self.vte = Vte.Terminal()
        self.vte.set_scrollback_lines(10000)
        self.vte.set_audible_bell(False)
        self.vte.set_cursor_blink_mode(Vte.CursorBlinkMode.ON)
        self.vte.set_cursor_shape(Vte.CursorShape.BLOCK)
        self.vte.set_mouse_autohide(True)
        self.vte.set_hexpand(True)
        self.vte.set_vexpand(True)

        self.vte.connect("child-exited", self._on_child_exited)
        self.vte.connect("key-press-event", self._on_vte_key_press)
        self.vte.connect("button-press-event", self._on_vte_button_press)
        self.vte.connect("commit", self._on_vte_commit)

        self.vte_align.pack_start(self.vte, True, True, 0)
        self.overlay.add(self.vte_align)

        # Foreground transparent drawing layer for CRT scanlines + Strong Bad's head & boxing gloves
        self.fg_area = Gtk.DrawingArea()
        self.fg_area.set_hexpand(True)
        self.fg_area.set_vexpand(True)
        self.fg_area.connect("draw", self._on_draw_foreground)
        self.fg_area.connect("realize", self._on_fg_realize)
        self.overlay.add_overlay(self.fg_area)
        self.overlay.set_overlay_pass_through(self.fg_area, True)

        # Floating top-right bezel control buttons (Computer switcher, SBEmail quote, Backdrop, Minimize, Close)
        self.header_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        self.header_box.set_halign(Gtk.Align.END)
        self.header_box.set_valign(Gtk.Align.START)
        self.header_box.set_margin_top(19)
        self.header_box.set_margin_end(56)

        self._apply_button_css()

        btn_comp = self._make_bezel_button("COMPY/TANDY (F2)", "Switch Strong Bad's Computer (F2)", self._on_cycle_computer)
        btn_email = self._make_bezel_button("SBEMAIL (F3)", "Print a random Strong Bad Email (F3)", self._on_inject_sbemail)
        btn_room = self._make_bezel_button("ROOM (F4)", "Toggle Floating vs Basement Room Backdrop (F4)", self._on_toggle_backdrop)
        btn_face = self._make_bezel_button("FACE (F6)", "Toggle Strong Bad CRT Screen Reflection (F6)", self._on_toggle_reflection)
        btn_min = self._make_bezel_button("_", "Minimize Window", lambda *_: self.iconify())
        btn_max = self._make_bezel_button("[]", "Toggle Maximize", self._on_toggle_maximize)
        btn_close = self._make_bezel_button("X", "Close Terminal", lambda *_: self.destroy(), is_close=True)

        for b in (btn_comp, btn_email, btn_room, btn_face, btn_min, btn_max, btn_close):
            self.header_box.pack_start(b, False, False, 0)

        self.overlay.add_overlay(self.header_box)

        # Window-level events for custom drawing, resizing, and dragging by the CRT bezel
        self.connect("draw", self._on_draw_background)
        self.connect("configure-event", self._on_configure)
        self.add_events(
            Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.BUTTON_RELEASE_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK
        )
        self.connect("button-press-event", self._on_window_button_press)

        self._build_context_menu()

    def _apply_button_css(self):
        css = b"""
        button.bezel-btn {
            background: rgba(25, 25, 25, 0.82);
            color: #55ff55;
            border: 1px solid rgba(120, 120, 120, 0.6);
            border-radius: 4px;
            padding: 1px 6px;
            min-height: 18px;
            min-width: 18px;
            font-family: Monospace;
            font-size: 10px;
            font-weight: bold;
        }
        button.bezel-btn:hover {
            background: rgba(50, 50, 50, 0.95);
            color: #ffff66;
        }
        button.bezel-close {
            background: rgba(150, 20, 20, 0.88);
            color: #ffffff;
        }
        button.bezel-close:hover {
            background: rgba(220, 30, 30, 1.0);
        }
        """
        provider = Gtk.CssProvider()
        provider.load_from_data(css)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

    def _make_bezel_button(self, label, tooltip, callback, is_close=False):
        btn = Gtk.Button(label=label)
        btn.set_tooltip_text(tooltip)
        btn.set_can_focus(False)
        ctx = btn.get_style_context()
        ctx.add_class("bezel-btn")
        if is_close:
            ctx.add_class("bezel-close")
        btn.connect("clicked", callback)
        return btn

    def _on_fg_realize(self, widget):
        """Make the foreground DrawingArea click-through so mouse events reach VTE."""
        gdk_win = widget.get_window()
        if gdk_win is not None:
            empty_region = cairo.Region(cairo.RectangleInt(0, 0, 0, 0))
            gdk_win.input_shape_combine_region(empty_region, 0, 0)

    def _on_configure(self, widget, event):
        """Keep VTE margins aligned with the floating CRT screen rectangle on window resize."""
        _, (sx, sy, sw, sh) = self._compute_geometry(event.width, event.height)
        self.vte_align.set_margin_start(int(sx))
        self.vte_align.set_margin_top(int(sy))
        self.vte_align.set_margin_end(max(20, int(event.width - (sx + sw))))
        self.vte_align.set_margin_bottom(max(20, int(event.height - (sy + sh))))
        return False

    def _apply_theme(self, comp_key, show_banner=False):
        """Apply CRT phosphor colors, palette, and font to the VTE terminal."""
        self.current_computer = comp_key
        theme = COMPUTERS[comp_key]

        fg = Gdk.RGBA()
        fg.parse(theme["screen_fg"])
        bg = Gdk.RGBA()
        bg.parse(theme["screen_bg"])
        bg.alpha = 0.94

        cursor = Gdk.RGBA()
        cursor.parse(theme["cursor_color"])

        palette = []
        for hex_c in theme["palette"]:
            c = Gdk.RGBA()
            c.parse(hex_c)
            palette.append(c)

        self.vte.set_colors(fg, bg, palette)
        self.vte.set_color_cursor(cursor)
        self._update_font()

        if show_banner:
            for line in theme["intro"]:
                self.vte.feed(line.encode("utf-8"))

        self.queue_draw()

    def _update_font(self):
        font_desc = Pango.FontDescription(f"Monospace Bold {self.font_size}")
        self.vte.set_font(font_desc)

    def _spawn_shell(self):
        """Launch the user's interactive shell inside VTE with Strong Bad helper aliases."""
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

    def _trigger_glove_punch(self):
        """Animate Strong Bad's boxing gloves punching the keys and his head bobbing."""
        self._last_key_time = time.monotonic()
        if self._next_glove == "left":
            self.anim_state["left_punch"] = 18.0
            self.anim_state["head_yaw"] = -0.85
            self._next_glove = "right"
        else:
            self.anim_state["right_punch"] = 18.0
            self.anim_state["head_yaw"] = 0.85
            self._next_glove = "left"
        self.anim_state["head_bob"] = 5.5
        self.fg_area.queue_draw()

    def _on_tick(self):
        """Smoothly decay boxing glove punches and pulse CRT LEDs."""
        self._power_phase = (self._power_phase + 0.12) % (2 * math.pi)
        changed = False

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
        else:
            self.anim_state["head_yaw"] = 0.0

        if changed:
            self.fg_area.queue_draw()
        self.queue_draw()
        return True

    def _on_vte_commit(self, terminal, text, size):
        """Triggered whenever characters are committed by user typing."""
        self._trigger_glove_punch()

    def _on_vte_key_press(self, widget, event):
        """Handle terminal shortcuts and animate Strong Bad's boxing gloves on keystrokes."""
        self._trigger_glove_punch()

        ctrl = bool(event.state & Gdk.ModifierType.CONTROL_MASK)
        shift = bool(event.state & Gdk.ModifierType.SHIFT_MASK)
        keyval = event.keyval

        # Function key shortcuts for Strong Bad features
        if keyval == Gdk.KEY_F2:
            self._on_cycle_computer()
            return True
        if keyval == Gdk.KEY_F3:
            self._on_inject_sbemail()
            return True
        if keyval == Gdk.KEY_F4:
            self._on_toggle_backdrop()
            return True
        if keyval == Gdk.KEY_F6:
            self._on_toggle_reflection()
            return True
        if keyval == Gdk.KEY_F11:
            self._on_toggle_maximize()
            return True

        # Standard Linux terminal shortcuts: Ctrl+Shift+C / Ctrl+Shift+V / Zoom
        if ctrl and shift:
            if keyval in (Gdk.KEY_C, Gdk.KEY_c):
                self.vte.copy_clipboard_format(Vte.Format.TEXT)
                return True
            if keyval in (Gdk.KEY_V, Gdk.KEY_v):
                self.vte.paste_clipboard()
                return True
            if keyval in (Gdk.KEY_plus, Gdk.KEY_equal, Gdk.KEY_KP_Add):
                self.font_size = min(28, self.font_size + 1)
                self._update_font()
                return True

        if ctrl:
            if keyval in (Gdk.KEY_minus, Gdk.KEY_KP_Subtract):
                self.font_size = max(8, self.font_size - 1)
                self._update_font()
                return True
            if keyval in (Gdk.KEY_0, Gdk.KEY_KP_0):
                self.font_size = 13
                self._update_font()
                return True

        return False

    def _build_context_menu(self):
        """Right-click context menu for copy/paste, computer switching, and Strong Bad extras."""
        self.menu = Gtk.Menu()

        item_copy = Gtk.MenuItem(label="Copy (Ctrl+Shift+C)")
        item_copy.connect("activate", lambda *_: self.vte.copy_clipboard_format(Vte.Format.TEXT))
        self.menu.append(item_copy)

        item_paste = Gtk.MenuItem(label="Paste (Ctrl+Shift+V)")
        item_paste.connect("activate", lambda *_: self.vte.paste_clipboard())
        self.menu.append(item_paste)

        self.menu.append(Gtk.SeparatorMenuItem())

        item_comp = Gtk.MenuItem(label="Switch Computer: Compy 386 / Tandy 400 / Lappy 486 (F2)")
        item_comp.connect("activate", self._on_cycle_computer)
        self.menu.append(item_comp)

        item_sb = Gtk.MenuItem(label="Read Random Strong Bad Email (F3)")
        item_sb.connect("activate", self._on_inject_sbemail)
        self.menu.append(item_sb)

        item_scan = Gtk.MenuItem(label="Toggle CRT Scanlines")
        item_scan.connect("activate", self._on_toggle_scanlines)
        self.menu.append(item_scan)

        item_face = Gtk.MenuItem(label="Toggle Face Reflection in Screen (F6)")
        item_face.connect("activate", self._on_toggle_reflection)
        self.menu.append(item_face)

        item_head = Gtk.MenuItem(label="Toggle Strong Bad Head & Gloves")
        item_head.connect("activate", self._on_toggle_strongbad)
        self.menu.append(item_head)

        item_room = Gtk.MenuItem(label="Toggle Floating vs Basement Room Backdrop (F4)")
        item_room.connect("activate", self._on_toggle_backdrop)
        self.menu.append(item_room)

        self.menu.append(Gtk.SeparatorMenuItem())

        item_quit = Gtk.MenuItem(label="DELETED! (Quit Terminal)")
        item_quit.connect("activate", lambda *_: self.destroy())
        self.menu.append(item_quit)

        self.menu.show_all()

    def _on_vte_button_press(self, widget, event):
        if event.type == Gdk.EventType.BUTTON_PRESS and event.button == 3:
            self.menu.popup_at_pointer(event)
            return True
        return False

    def _on_window_button_press(self, widget, event):
        """Allow dragging or resizing the floating computer window from anywhere on the bezel/head."""
        if event.type == Gdk.EventType.BUTTON_PRESS:
            if event.button == 3:
                self.menu.popup_at_pointer(event)
                return True
            if event.button == 1:
                width = self.get_allocated_width()
                height = self.get_allocated_height()
                # Bottom-right corner resize grip
                if event.x > width - 36 and event.y > height - 36:
                    self.begin_resize_drag(
                        Gdk.WindowEdge.SOUTH_EAST,
                        event.button,
                        int(event.x_root),
                        int(event.y_root),
                        event.time,
                    )
                else:
                    self.begin_move_drag(
                        event.button,
                        int(event.x_root),
                        int(event.y_root),
                        event.time,
                    )
                return True
        return False

    def _on_cycle_computer(self, *_):
        idx = COMPUTER_ORDER.index(self.current_computer)
        next_comp = COMPUTER_ORDER[(idx + 1) % len(COMPUTER_ORDER)]
        self._apply_theme(next_comp, show_banner=True)

    def _on_inject_sbemail(self, *_):
        title, body = random.choice(SBEMAIL_QUOTES)
        formatted = (
            f"\r\n\033[1;33m--- [ {title.upper()} ] ---\033[0m\r\n"
            + body.replace("\n", "\r\n")
            + "\r\n\033[1;31m[ D E L E T E D ! ]\033[0m\r\n"
        )
        self.vte.feed(formatted.encode("utf-8"))
        self._trigger_glove_punch()

    def _on_toggle_backdrop(self, *_):
        self.show_backdrop = not self.show_backdrop
        self.queue_draw()

    def _on_toggle_scanlines(self, *_):
        self.show_scanlines = not self.show_scanlines
        self.fg_area.queue_draw()

    def _on_toggle_reflection(self, *_):
        self.show_reflection = not self.show_reflection
        self.fg_area.queue_draw()

    def _on_toggle_strongbad(self, *_):
        self.show_strongbad = not self.show_strongbad
        w = self.get_allocated_width()
        h = self.get_allocated_height()
        _, (sx, sy, sw, sh) = self._compute_geometry(w, h)
        self.vte_align.set_margin_bottom(max(20, int(h - (sy + sh))))
        self.queue_draw()

    def _on_toggle_maximize(self, *_):
        if self.is_maximized():
            self.unmaximize()
        else:
            self.maximize()

    def _on_child_exited(self, terminal, status):
        self.destroy()

    def _on_draw_background(self, widget, cr):
        """Paint transparent window background and the floating CRT computer monitor frame."""
        width = widget.get_allocated_width()
        height = widget.get_allocated_height()

        # Clear window to full transparency
        cr.save()
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0.0, 0.0, 0.0, 0.0)
        cr.paint()
        cr.restore()

        draw_desk_and_backdrop(cr, width, height, show_backdrop=self.show_backdrop)

        comp_rect, screen_rect = self._compute_geometry(width, height)
        disk_active = (time.monotonic() - self._last_key_time) < 0.18
        draw_floating_computer(
            cr,
            comp_rect,
            screen_rect,
            COMPUTERS[self.current_computer],
            power_pulse=self._power_phase,
            disk_active=disk_active,
        )
        return False

    def _on_draw_foreground(self, widget, cr):
        """Paint CRT scanlines and Strong Bad's head & boxing gloves in front of the computer."""
        width = widget.get_allocated_width()
        height = widget.get_allocated_height()
        _, screen_rect = self._compute_geometry(width, height)

        if self.show_scanlines:
            draw_crt_scanlines(cr, screen_rect, COMPUTERS[self.current_computer])

        if self.show_reflection:
            draw_face_reflection(
                cr,
                screen_rect,
                width,
                height,
                COMPUTERS[self.current_computer],
                self.anim_state,
            )

        if self.show_strongbad:
            draw_strong_bad_foreground(cr, width, height, self.anim_state)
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
        default="compy386",
        help="Select initial Strong Bad computer model (default: compy386)",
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
        help="Start with Strong Bad's basement room backdrop enabled (default: floating mode)",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run an offscreen Cairo rendering & module verification self-test and exit",
    )
    return parser.parse_args(argv)


def run_self_test():
    """Render both background and foreground layers to an offscreen Cairo image surface."""
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 940, 720)
    cr = cairo.Context(surface)
    comp_rect = (38, 14, 864, 530)
    screen_rect = (68, 52, 804, 444)
    for key, theme in COMPUTERS.items():
        draw_desk_and_backdrop(cr, 940, 720, show_backdrop=True)
        draw_floating_computer(cr, comp_rect, screen_rect, theme, power_pulse=1.0, disk_active=True)
        draw_crt_scanlines(cr, screen_rect, theme)
        draw_face_reflection(
            cr,
            screen_rect,
            940,
            720,
            theme,
            {"head_bob": 4.0, "head_yaw": 0.5},
        )
        draw_strong_bad_foreground(
            cr,
            940,
            720,
            {"head_bob": 4.0, "head_yaw": 0.5, "left_punch": 12.0, "right_punch": 0.0},
        )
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
    )
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    win.vte.grab_focus()
    Gtk.main()
    return 0


if __name__ == "__main__":
    sys.exit(main())
