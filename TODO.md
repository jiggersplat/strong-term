# StrongTerm (`strong-term`) Implementation Plan

## Codebase Overview
- **`src/strong_term.py`**: Main GTK3 + VTE-2.91 application window (`StrongTermWindow`), event handlers, layout geometry, shell spawning, and self-test runner.
- **`src/renderer.py`**: Cairo vector graphics rendering for the backdrop/desk, computer monitor frames, CRT scanlines, CRT face reflection, and Strong Bad foreground (head, torso, arms, keyboard, boxing gloves).
- **`src/themes.py`**: Theme dictionaries (`COMPUTERS` for `compy386`, `tandy400`, `lappy486`) and `SBEMAIL_QUOTES`.
- **`src/audio.py`**: Synthesized WAV sound generator and async audio player (`StrongBadAudio`)—currently exists on disk, but is never imported or wired into `src/strong_term.py` or `build_deb.sh`.
- **`src/sb_helpers.sh`**: Shell functions (`sbemail`, `trogdor`, `deleted`)—currently fails to persist in the spawned interactive bash session.
- **`build_deb.sh`**: Packages the app into `strong-term_1.0.0_all.deb`.

---

## Item-by-Item Root Cause & Implementation Plan

### 1 & 2. Homestar Runner Terminal Bell Sound + Clicky Keyboard Noise with On/Off Toggle

#### Root Cause
`src/audio.py` already implements `StrongBadAudio` with `_synth_key_click()`, `_synth_enter_clack()`, and `_synth_sbemail_error_bell()`, and `README.md` mentions `F5` to toggle typing sound effects, **but `src/strong_term.py` never imports or instantiates `StrongBadAudio`**, never connects VTE's `"bell"` signal, and `build_deb.sh` does not copy `src/audio.py` into `/usr/share/strong-term/`.

#### Changes Required
1. **`src/strong_term.py`**:
   - Import `StrongBadAudio` from `audio`.
   - In `StrongTermWindow.__init__`:
     - Initialize `self.audio = StrongBadAudio(typing_enabled=True, bell_enabled=True)`.
     - Connect `self.connect("destroy", self._on_destroy)` so `self.audio.cleanup()` is always called on exit to remove the `/tmp/strong-term-sfx-*` directory.
   - **Terminal Bell (`bell` signal)**:
     - Keep `self.vte.set_audible_bell(False)` (so the system default beep doesn't play; VTE 2.91 still emits the `"bell"` signal when `\a` / `\x07` is received).
     - Connect `self.vte.connect("bell", self._on_vte_bell)`.
     - Add handler `_on_vte_bell(self, terminal)` that calls `self.audio.play_bell()` and triggers a brief visual reaction (`self.anim_state["head_bob"] = 7.0`).
   - **Clicky Keyboard Noise**:
     - In `_on_vte_key_press(self, widget, event)`:
       - Ignore pure modifier keys (`Shift_L`, `Shift_R`, `Control_L`, `Control_R`, `Alt_L`, `Alt_R`, `Super_L`, `Super_R`, `Caps_Lock`).
       - Detect heavy keys (`Gdk.KEY_Return`, `Gdk.KEY_KP_Enter`, `Gdk.KEY_space`, `Gdk.KEY_BackSpace`) and call `self.audio.play_key(is_heavy=True)`, otherwise `self.audio.play_key(is_heavy=False)`.
   - **On/Off Toggle (`F5` + Bezel Button + Context Menu)**:
     - Add `_on_toggle_sound(self, *_)` method in `StrongTermWindow`:
       - Toggles `self.audio.typing_enabled = not self.audio.typing_enabled`.
       - Updates the bezel button label (`SFX:ON (F5)` vs `SFX:OFF (F5)`).
     - Bind `Gdk.KEY_F5` in `_on_vte_key_press` to `self._on_toggle_sound()`.
     - Add a bezel button `self.btn_sfx = self._make_bezel_button("SFX:ON (F5)", "Toggle Clicky Keyboard Sounds (F5)", self._on_toggle_sound)` in `self.header_box`.
     - Add `"Toggle Typing Sound Effects (F5)"` and `"Toggle Terminal Error Bell"` items to the right-click context menu (`_build_context_menu`).
2. **`build_deb.sh`**:
   - Copy `src/audio.py` to `${BUILD_ROOT}/usr/share/strong-term/`.
   - Add `Recommends: pipewire-bin | pulseaudio-utils | alsa-utils` to `DEBIAN/control`.

---

### 3. Terminal Scrollback, Copy-Paste, and Keyboard Scrolling

#### Root Cause
1. **Window Move Drag Steals Left-Clicks Inside VTE (`src/strong_term.py:168, 451-477`)**:
   - `self.connect("button-press-event", self._on_window_button_press)` is connected on the top-level `Gtk.Window`.
   - When the user left-clicks (`event.button == 1`) inside the VTE terminal to focus or drag-select text, `_on_window_button_press` runs and unconditionally calls `self.begin_move_drag(...)` and returns `True`, stealing the mouse click from VTE and moving the window instead of selecting text!
2. **Unnecessary 30 FPS Full-Window Redraws (`src/strong_term.py:349`)**:
   - `_on_tick()` calls `self.queue_draw()` unconditionally every 33ms, forcing GTK to repaint the entire window including the VTE widget even when idle.
3. **Missing Scroll & Clipboard Bindings**:
   - Standard Linux terminal keyboard scrollback (`Shift+PageUp`, `Shift+PageDown`, `Shift+Up`, `Shift+Down`, `Shift+Home`, `Shift+End`) and clipboard shortcuts (`Ctrl+Insert`, `Shift+Insert`, "Select All", "Reset / Clear Terminal") should be explicitly supported and verified.

#### Changes Required
1. **Fix `_on_window_button_press` Hit-Testing**:
   - Translate event coordinates to window coordinates and compute `comp_rect, screen_rect = self._compute_geometry(width, height)`.
   - If `(win_x, win_y)` is inside `screen_rect` (`sx <= win_x <= sx + sw and sy <= win_y <= sy + sh`) and not in a resize border, return `False` immediately so `self.vte` handles left-click text selection, double/triple-click selection, and middle-click primary paste.
2. **Ensure Mouse Wheel / Trackpad Scrolling Works**:
   - Explicitly add `Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK` to `self.vte`.
   - Ensure `self.fg_area` pass-through and empty input shape region remain active so scroll events go directly to `self.vte`.
3. **Add Keyboard Scrollback & Clipboard Shortcuts in `_on_vte_key_press`**:
   - Allow `Shift+Page_Up`, `Shift+Page_Down`, `Shift+Home`, `Shift+End` to pass through to VTE (`return False`) and also handle `Shift+Up` / `Shift+Down` to scroll VTE's `vadjustment` by 1 line if needed.
   - Support `Ctrl+Shift+C` and `Ctrl+Insert` for Copy.
   - Support `Ctrl+Shift+V` and `Shift+Insert` for Paste.
   - Add `"Select All"` (`self.vte.select_all()`) and `"Clear / Reset Terminal"` (`self.vte.reset(True, True)`) to `_build_context_menu()`.

---

### 4. Visual Accuracy to Homestar Runner (`sbemail`): Distinct Computers, Accurate Back of Strong Bad's Head, and Toggleable CRT Face Reflection

#### Root Causes & Visual Reference Details
1. **All 3 computers (`compy386`, `tandy400`, `lappy486`) currently look identical except for color**:
   - `draw_floating_computer()` draws the exact same generic monitor box for all three themes.
   - Authentic *Homestar Runner* designs:
     - **Tandy 400** (Emails #1–#41): Bulky early-80s beige/putty all-in-one computer with a thick dark charcoal-brown inner CRT surround (`#2b2620`), heavy angled/trapezoidal lower skirt housing (no thin swivel neck), prominent horizontal side ventilation louvres along the upper casing, a dark brown/black badge plate on the upper-left bezel reading `"TANDY 400"` in orange/gold, and a chunky red/orange rocker power switch on the lower-right.
     - **Compy 386** (Emails #42–#118): Classic 90s beige/cream CRT monitor sitting on top of a **horizontal desktop PC case base** (with `5.25"` floppy drive bay with latch, `3.5"` floppy slot, green `TURBO` indicator LED, and square beige power button), with `"Compy 386"` badge on the upper-left bezel.
     - **Lappy 486** (Emails #119–#174): Comically thick, boxy dark-slate/charcoal 1990s clamshell laptop (`"28 lbs"`). Features top screen latch tabs, thick dark grey lid casing, a `"Lappy 486"` badge with a small yellow/cyan stripe emblem on the lower-left bezel, and a **wide ribbed cylindrical laptop hinge barrel** at the bottom connecting to a dark slate laptop keyboard deck with battery status LEDs.
2. **Back of Strong Bad's Head is the Wrong Color & Shape**:
   - Currently (`src/renderer.py:421-515`), the back of Strong Bad's head is drawn as a solid red dome with black side panels and white shoelace criss-crosses at the nape.
   - In *Homestar Runner* `sbemail` cartoons, from behind:
     - The **upper ~55% dome of the back of Strong Bad's head is BLACK** (`#141418`), matching the black upper half of his luchador mask.
     - The **lower ~45% of the back of his head is RED** (`#d91e18`), wrapping around his jaw/lower head from the front, separated from the black upper half by a clean, slightly curved horizontal mask seam.
     - A small **sky-blue luchador mask accent/crest** (`#48b8f8`) peeks at the upper crown/temples.
     - There are **no** white shoelace criss-crosses on the back of his neck in the cartoon—his round two-tone (black top, red bottom) head sits directly atop his bare tan/peach rounded shoulders with bold black cartoon outlines.
3. **Missing CRT Screen Reflection of Strong Bad's Face (Must be Toggleable)**:
   - In `sbemail` episodes, the dark CRT screen glass shows a faint **reflection of the front of Strong Bad's face** (his black upper mask, sky-blue angular eye markings, white squinting eyes, and red lower mask/mouth).

#### Changes Required
1. **`src/themes.py` & `src/renderer.py` — Distinct Computer Hardware Designs**:
   - Add `model_style` (`"compy386"`, `"tandy400"`, `"lappy486"`) to each entry in `COMPUTERS`.
   - Refactor `draw_floating_computer()` in `src/renderer.py` so each model draws its signature hardware silhouette, base/hinge/desktop-case, vents, floppy bays, and badges.
2. **`src/renderer.py` & `data/strong-term.svg` — Fix Back of Strong Bad's Head**:
   - Update `draw_strong_bad_foreground()` in `src/renderer.py`:
     - Draw the head oval with a **black upper half** (`#141418` with subtle top highlight) and **crimson-red lower half** (`#d91e18`), separated by a clean curved horizontal seam.
     - Add the subtle sky-blue side/crown mask accents (`#38b0ff`) and bold black outer stroke, removing the white criss-cross laces.
   - Update `data/strong-term.svg` to match the black-top / red-bottom back-of-head design.
3. **`src/renderer.py` & `src/strong_term.py` — Add Toggleable CRT Face Reflection (`draw_face_reflection`)**:
   - Implement `draw_face_reflection(cr, screen_rect, width, height, theme, anim_state)` in `src/renderer.py`:
     - Clipped to `screen_rect`.
     - Renders a low-opacity (`alpha ~ 0.09–0.13` so terminal text remains crisp and readable) CRT glass reflection of the **front** of Strong Bad's face: black upper dome, red lower face, iconic sky-blue angular eye mask markings, and white squinting eyes that shift with `head_yaw` and `head_bob`.
   - In `src/strong_term.py`:
     - Add `self.show_reflection = True`.
     - Call `draw_face_reflection(...)` in `_on_draw_foreground` when `self.show_reflection` is `True`.
     - Add `_on_toggle_reflection(self, *_)` bound to **`F6`**, a bezel button `FACE (F6)`, and a context menu item `"Toggle Face Reflection in Screen (F6)"`.

---

### 5. Resizable Window by Dragging the Bottom-Right Corner (and Edges/Corners)

#### Root Cause
1. **Child `Gdk.Window` Coordinate Skew & Overlay Coverage**:
   - In `_on_window_button_press`, `event.x` and `event.y` are relative to `event.window` (which is often `self.vte`'s internal `Gdk.Window` or a button's `Gdk.Window`), NOT the top-level `Gtk.Window`! Comparing `event.x > width - 36` against the top-level window's `width` fails whenever `event.window` is a child window or when `self.vte_align` consumes the event.
2. **Visual Corner vs Window Corner in Floating Mode**:
   - In floating mode (`show_backdrop=False`), the bottom 175px of the window outside Strong Bad is transparent, so the visible bottom-right corner of the **computer monitor bezel** is at `(cx + cw, cy + ch)` while the bottom-right corner of the **window** is at `(width, height)`. Users naturally try to drag **either** the bottom-right corner of the CRT bezel **or** the bottom-right corner of the window.
3. **No Visual Grip or Resize Cursor**:
   - There is no visual resize grip and no `motion-notify-event` handler to change the cursor to `nwse-resize` / `se-resize` when hovering over the resize corner/edges.

#### Changes Required
1. **Accurate Top-Level Window Coordinates**:
   - Add a helper `_get_window_coords(self, widget, event)` in `StrongTermWindow` that computes top-level window coordinates reliably via ` int(event.x_root) - win_root_x, int(event.y_root) - win_root_y` (using `self.get_window().get_root_coords(0, 0)`).
2. **Support Bottom-Right Corner (Window + CRT Bezel) and 8-Edge Resizing**:
   - Add `_detect_resize_edge(self, wx, wy, width, height)`:
     - Returns `Gdk.WindowEdge.SOUTH_EAST` if `(wx, wy)` is within 44px of the window's bottom-right corner `(width, height)` **OR** within 36px of the CRT monitor bezel's bottom-right corner `(cx + cw, cy + ch)`.
     - Also detects 12px outer edges/corners (`NORTH`, `SOUTH`, `EAST`, `WEST`, `NORTH_WEST`, `NORTH_EAST`, `SOUTH_WEST`) around the window perimeter and computer bezel perimeter.
   - Intercept resize clicks in both `_on_window_button_press` and `_on_vte_button_press` (in case a click lands near the edge) and call `self.begin_resize_drag(edge, event.button, int(event.x_root), int(event.y_root), event.time)`.
3. **Hover Cursor Feedback (`motion-notify-event`)**:
   - Connect `motion-notify-event` on the window to update the cursor (`"nwse-resize"`, `"nesw-resize"`, `"ew-resize"`, `"ns-resize"`, or default `None`) when hovering over any resize zone.
4. **Draw Visible Resize Grip in `src/renderer.py`**:
   - Draw a subtle retro ribbed diagonal resize grip in the bottom-right corner of the CRT monitor bezel and in the bottom-right corner of the window/backdrop.

---

## Summary of Files to Create / Modify

| File | Action | Purpose |
|---|---|---|
| `src/strong_term.py` | Modify | Wire `StrongBadAudio` (typing clicks, heavy Enter/Space clack, terminal `bell` signal, `F5` toggle, cleanup on destroy); fix `_on_window_button_press` so left-clicking inside VTE selects text instead of dragging window; add bottom-right corner (window + bezel) and 8-edge resize drag + hover cursors; add `F6` face reflection toggle; fix `_spawn_shell` (`--rcfile` + `PATH` injection); add scrollback/copy-paste shortcuts. |
| `src/renderer.py` | Modify | Make `compy386`, `tandy400`, and `lappy486` visually distinct hardware designs matching Homestar Runner; fix the back of Strong Bad's head (black top half, red bottom half, no white shoelaces); add `draw_face_reflection()` on the CRT glass; draw bottom-right corner resize grips. |
| `src/themes.py` | Modify | Add `model_style` and authentic per-computer hardware styling attributes for `compy386`, `tandy400`, and `lappy486`. |
| `src/sb_helpers.sh` | Modify | Source `/etc/bash.bashrc` and `~/.bashrc` when invoked via `--rcfile`, prepend `commands/` to `PATH`, and define `sbemail`, `trogdor`, and `deleted`. |
| `src/commands/trogdor`, `src/commands/sbemail`, `src/commands/deleted` | Create | Standalone executable scripts (`chmod 0755`) placed on `PATH` inside StrongTerm so `trogdor`, `sbemail`, and `deleted` work in any shell. |
| `data/strong-term.svg` | Modify | Update Strong Bad's back-of-head icon colors to match the authentic black-top / red-bottom mask. |
| `build_deb.sh` | Modify | Package `src/audio.py` and `src/commands/*` into `/usr/share/strong-term/` and update `DEBIAN/control`. |
| `README.md` | Modify | Document `F6` face reflection toggle and updated features. |

---

## Verification Checklist
1. **Self-Test**: Run `/usr/bin/python3 src/strong_term.py --self-test` and verify all 3 themes (`compy386`, `tandy400`, `lappy486`), face reflection, and Strong Bad foreground render without errors.
2. **Shell Commands (`trogdor`, `sbemail`, `deleted`)**: Test `/bin/bash --rcfile src/sb_helpers.sh -i -c "trogdor && sbemail && deleted"` and verify `src/commands/trogdor` is executable and outputs the ASCII Trogdor dragon with exit code `0`.
3. **Audio & Bell**: Verify `StrongBadAudio` synthesizes WAV files, `play_key()` and `play_bell()` execute without error, `F5` toggles typing sounds, and `cleanup()` removes the temp directory.
4. **Package Build**: Run `./build_deb.sh` and inspect `dpkg-deb -c strong-term_1.0.0_all.deb` to confirm `audio.py` and `/usr/share/strong-term/commands/*` are included.
