"""Cairo vector graphics renderer for Strong Bad and his floating retro computer."""

import math
import cairo


def rounded_rect(cr, x, y, w, h, r):
    """Draw a rounded rectangle path in Cairo."""
    r = min(r, w / 2.0, h / 2.0)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


def draw_desk_and_backdrop(cr, width, height, show_backdrop=True):
    """Draw Strong Bad's basement computer room wall & desk or transparent floating aura."""
    if show_backdrop:
        # Classic Strong Bad basement dark teal/slate gradient wall
        wall_grad = cairo.LinearGradient(0, 0, 0, height)
        wall_grad.add_color_stop_rgba(0.0, 0.08, 0.11, 0.16, 0.96)
        wall_grad.add_color_stop_rgba(0.68, 0.12, 0.16, 0.22, 0.98)
        wall_grad.add_color_stop_rgba(1.0, 0.07, 0.09, 0.12, 0.99)
        rounded_rect(cr, 4, 4, width - 8, height - 8, 18)
        cr.set_source(wall_grad)
        cr.fill_preserve()
        cr.set_source_rgba(0.25, 0.32, 0.42, 0.7)
        cr.set_line_width(2.0)
        cr.stroke()

        # Wood-grain desk surface near bottom
        desk_y = height * 0.68
        desk_h = height - desk_y - 6
        cr.save()
        rounded_rect(cr, 6, 6, width - 12, height - 12, 16)
        cr.clip()
        desk_grad = cairo.LinearGradient(0, desk_y, 0, height)
        desk_grad.add_color_stop_rgb(0.0, 0.36, 0.23, 0.13)
        desk_grad.add_color_stop_rgb(0.15, 0.30, 0.19, 0.10)
        desk_grad.add_color_stop_rgb(1.0, 0.18, 0.11, 0.06)
        cr.rectangle(6, desk_y, width - 12, desk_h)
        cr.set_source(desk_grad)
        cr.fill()

        # Desk top bevel line
        cr.move_to(6, desk_y)
        cr.line_to(width - 6, desk_y)
        cr.set_source_rgb(0.12, 0.07, 0.03)
        cr.set_line_width(3.5)
        cr.stroke()
        cr.restore()


def draw_floating_computer(cr, comp_rect, screen_rect, theme, power_pulse=0.0, disk_active=False):
    """Draw the floating CRT / Lappy computer monitor frame around the VTE screen area."""
    model = theme.get("model_style", "compy386")
    if model == "tandy400":
        _draw_tandy400(cr, comp_rect, screen_rect, theme, power_pulse, disk_active)
    elif model == "lappy486":
        _draw_lappy486(cr, comp_rect, screen_rect, theme, power_pulse, disk_active)
    else:
        _draw_compy386(cr, comp_rect, screen_rect, theme, power_pulse, disk_active)


def _draw_monitor_shadow(cr, cx, cy, cw, ch):
    """Ambient drop shadow beneath the floating computer housing."""
    shadow_grad = cairo.RadialGradient(
        cx + cw * 0.5, cy + ch + 18, cw * 0.08,
        cx + cw * 0.5, cy + ch + 18, cw * 0.55
    )
    shadow_grad.add_color_stop_rgba(0.0, 0.0, 0.0, 0.0, 0.65)
    shadow_grad.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
    cr.save()
    cr.scale(1.0, 0.25)
    cr.arc(cx + cw * 0.5, (cy + ch + 12) * 4.0, cw * 0.52, 0, 2 * math.pi)
    cr.restore()
    cr.set_source(shadow_grad)
    cr.fill()


def _draw_compy386(cr, comp_rect, screen_rect, theme, power_pulse, disk_active):
    """
    Compy 386 (Emails #42–#118):
    Classic 90s beige/cream CRT monitor sitting atop a horizontal desktop PC case base.
    Features:
    - Upper CRT monitor housing with bevel and swivel neck stand
    - Horizontal desktop PC case base beneath monitor
    - 5.25" floppy drive bay with flip latch
    - 3.5" floppy disk slot with eject button
    - Green TURBO LED & activity LED
    - Square beige power push-button
    - Compy 386 badge on upper-left monitor bezel
    """
    cx, cy, cw, ch = comp_rect
    sx, sy, sw, sh = screen_rect
    r_o, g_o, b_o = theme["bezel_outer"]
    r_border = theme["bezel_border"]

    _draw_monitor_shadow(cr, cx, cy, cw, ch)

    # Base Desktop PC Case Dimensions
    base_h = 36
    base_y = cy + ch - 12
    base_w = cw + 14
    base_x = cx - 7

    # Monitor swivel stand connecting desktop unit to CRT monitor
    stand_w = cw * 0.32
    stand_x = cx + (cw - stand_w) / 2.0
    stand_y = base_y - 14
    stand_h = 18
    rounded_rect(cr, stand_x, stand_y, stand_w, stand_h, 4)
    cr.set_source_rgb(r_o * 0.74, g_o * 0.74, b_o * 0.74)
    cr.fill_preserve()
    cr.set_source_rgb(*r_border)
    cr.set_line_width(2.5)
    cr.stroke()

    # Desktop PC unit body
    rounded_rect(cr, base_x, base_y, base_w, base_h, 5)
    base_grad = cairo.LinearGradient(base_x, base_y, base_x, base_y + base_h)
    base_grad.add_color_stop_rgb(0.0, min(1.0, r_o * 1.04), min(1.0, g_o * 1.04), min(1.0, b_o * 1.04))
    base_grad.add_color_stop_rgb(1.0, r_o * 0.84, g_o * 0.84, b_o * 0.84)
    cr.set_source(base_grad)
    cr.fill_preserve()
    cr.set_source_rgb(*r_border)
    cr.set_line_width(3.0)
    cr.stroke()

    # Horizontal seam accent on desktop unit
    cr.move_to(base_x + 6, base_y + 12)
    cr.line_to(base_x + base_w - 6, base_y + 12)
    cr.set_source_rgba(0.2, 0.2, 0.2, 0.3)
    cr.set_line_width(1.5)
    cr.stroke()

    # 5.25" Floppy Bay on Desktop Case (Center-Right)
    f525_x = cx + cw * 0.34
    f525_y = base_y + 8
    f525_w = 118
    f525_h = 20
    rounded_rect(cr, f525_x, f525_y, f525_w, f525_h, 2)
    cr.set_source_rgb(0.18, 0.17, 0.15)
    cr.fill_preserve()
    cr.set_source_rgb(*r_border)
    cr.set_line_width(1.5)
    cr.stroke()

    # 5.25" floppy slot
    cr.rectangle(f525_x + 8, f525_y + 8, f525_w - 28, 4)
    cr.set_source_rgb(0.05, 0.05, 0.05)
    cr.fill()
    # 5.25" drive lever latch
    rounded_rect(cr, f525_x + f525_w - 18, f525_y + 5, 12, 10, 2)
    cr.set_source_rgb(0.35, 0.34, 0.30)
    cr.fill_preserve()
    cr.set_source_rgb(0.08, 0.08, 0.08)
    cr.set_line_width(1.0)
    cr.stroke()

    # 3.5" Floppy Bay (Right of 5.25" bay)
    f35_x = f525_x + f525_w + 14
    f35_w = 88
    f35_h = 20
    if f35_x + f35_w < base_x + base_w - 55:
        rounded_rect(cr, f35_x, f525_y, f35_w, f35_h, 2)
        cr.set_source_rgb(0.22, 0.21, 0.19)
        cr.fill_preserve()
        cr.set_source_rgb(*r_border)
        cr.set_line_width(1.5)
        cr.stroke()
        # 3.5" slot
        cr.rectangle(f35_x + 6, f525_y + 8, f35_w - 22, 3)
        cr.set_source_rgb(0.06, 0.06, 0.06)
        cr.fill()
        # Eject button
        rounded_rect(cr, f35_x + f35_w - 14, f525_y + 7, 10, 6, 1)
        cr.set_source_rgb(0.65, 0.62, 0.54)
        cr.fill()

    # Turbo LED & HDD Activity LED on Desktop Base (Left side of drive bays)
    t_led_x = base_x + 32
    t_led_y = base_y + 18
    # Turbo LED (Green)
    cr.arc(t_led_x, t_led_y, 4.0, 0, 2 * math.pi)
    cr.set_source_rgb(0.2, 0.95, 0.2)
    cr.fill_preserve()
    cr.set_source_rgb(0.1, 0.1, 0.1)
    cr.set_line_width(1.2)
    cr.stroke()
    # Turbo text
    cr.select_font_face("Monospace", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    cr.set_font_size(8)
    cr.set_source_rgb(0.18, 0.18, 0.16)
    cr.move_to(t_led_x + 8, t_led_y + 3)
    cr.show_text("TURBO")

    # HDD LED
    h_led_x = t_led_x + 58
    cr.arc(h_led_x, t_led_y, 4.0, 0, 2 * math.pi)
    if disk_active:
        cr.set_source_rgb(1.0, 0.65, 0.1)
    else:
        cr.set_source_rgb(0.35, 0.22, 0.08)
    cr.fill_preserve()
    cr.set_source_rgb(0.1, 0.1, 0.1)
    cr.set_line_width(1.2)
    cr.stroke()
    cr.set_source_rgb(0.18, 0.18, 0.16)
    cr.move_to(h_led_x + 8, t_led_y + 3)
    cr.show_text("HDD")

    # Power push button (Square beige button on far right)
    pbtn_x = base_x + base_w - 38
    pbtn_y = base_y + 10
    rounded_rect(cr, pbtn_x, pbtn_y, 18, 16, 2)
    cr.set_source_rgb(0.92, 0.89, 0.80)
    cr.fill_preserve()
    cr.set_source_rgb(*r_border)
    cr.set_line_width(1.5)
    cr.stroke()
    # Power indicator dot
    pulse = 0.75 + 0.25 * math.sin(power_pulse)
    lr, lg, lb = theme["led_color"]
    cr.arc(pbtn_x - 12, pbtn_y + 8, 3.5, 0, 2 * math.pi)
    cr.set_source_rgb(lr * pulse, lg * pulse, lb * pulse)
    cr.fill()

    # --- CRT Monitor Housing ---
    mon_h = ch - 20
    rounded_rect(cr, cx, cy, cw, mon_h, 16)
    bezel_grad = cairo.LinearGradient(cx, cy, cx, cy + mon_h)
    bezel_grad.add_color_stop_rgb(0.0, min(1.0, r_o * 1.05), min(1.0, g_o * 1.05), min(1.0, b_o * 1.05))
    bezel_grad.add_color_stop_rgb(1.0, r_o * 0.90, g_o * 0.90, b_o * 0.90)
    cr.set_source(bezel_grad)
    cr.fill_preserve()
    cr.set_source_rgb(*r_border)
    cr.set_line_width(3.8)
    cr.stroke()

    # Side vents on Compy monitor housing
    cr.set_source_rgba(0.15, 0.15, 0.15, 0.32)
    cr.set_line_width(2.0)
    for i in range(5):
        vy = cy + 42 + i * 11
        cr.move_to(cx + 8, vy)
        cr.line_to(cx + 18, vy)
        cr.move_to(cx + cw - 18, vy)
        cr.line_to(cx + cw - 8, vy)
    cr.stroke()

    # Inner recessed CRT bezel
    inner_pad = 12
    rounded_rect(cr, sx - inner_pad, sy - inner_pad, sw + inner_pad * 2, sh + inner_pad * 2, 12)
    cr.set_source_rgb(*theme["bezel_inner"])
    cr.fill_preserve()
    cr.set_source_rgb(*r_border)
    cr.set_line_width(2.5)
    cr.stroke()

    # CRT Phosphor screen background (behind VTE)
    rounded_rect(cr, sx - 2, sy - 2, sw + 4, sh + 4, 6)
    gr, gg, gb = theme["glow_rgb"]
    cr.set_source_rgb(gr * 0.04, gg * 0.04, gb * 0.04)
    cr.fill_preserve()
    cr.set_source_rgba(gr, gg, gb, 0.45)
    cr.set_line_width(1.5)
    cr.stroke()

    # Compy 386 Badge on upper-left bezel
    cr.select_font_face("Monospace", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    badge_x = cx + 24
    badge_y = cy + 22
    # Shadow text
    cr.set_font_size(13)
    cr.set_source_rgba(0.95, 0.95, 0.95, 0.8)
    cr.move_to(badge_x, badge_y + 1)
    cr.show_text("Compy 386")
    cr.set_source_rgb(0.15, 0.15, 0.15)
    cr.move_to(badge_x, badge_y)
    cr.show_text("Compy 386")

    cr.set_font_size(10)
    cr.set_source_rgb(0.40, 0.38, 0.34)
    cr.move_to(badge_x + 92, badge_y)
    cr.show_text("// 386 DX TURBO")


def _draw_tandy400(cr, comp_rect, screen_rect, theme, power_pulse, disk_active):
    """
    Tandy 400 (Emails #1–#41):
    Bulky early-80s beige/putty all-in-one computer casing.
    Features:
    - Heavy angled/trapezoidal lower skirt housing with ribbed front (no swivel neck!)
    - Thick dark charcoal-brown inner CRT surround (#2b2620)
    - Prominent horizontal side ventilation louvres along upper casing
    - Dark brown/black badge plate on upper-left bezel with gold "TANDY 400"
    - Chunky red/orange rocker power switch on lower-right
    """
    cx, cy, cw, ch = comp_rect
    sx, sy, sw, sh = screen_rect
    r_o, g_o, b_o = theme["bezel_outer"]
    r_border = theme["bezel_border"]

    _draw_monitor_shadow(cr, cx, cy, cw, ch)

    # Tandy all-in-one trapezoidal lower skirt housing
    skirt_h = 32
    skirt_y = cy + ch - 16
    cr.save()
    cr.move_to(cx - 10, skirt_y + skirt_h)
    cr.line_to(cx + 6, skirt_y)
    cr.line_to(cx + cw - 6, skirt_y)
    cr.line_to(cx + cw + 10, skirt_y + skirt_h)
    cr.close_path()
    skirt_grad = cairo.LinearGradient(cx, skirt_y, cx, skirt_y + skirt_h)
    skirt_grad.add_color_stop_rgb(0.0, r_o * 0.92, g_o * 0.92, b_o * 0.92)
    skirt_grad.add_color_stop_rgb(1.0, r_o * 0.72, g_o * 0.72, b_o * 0.72)
    cr.set_source(skirt_grad)
    cr.fill_preserve()
    cr.set_source_rgb(*r_border)
    cr.set_line_width(3.2)
    cr.stroke()

    # Front ribs along the trapezoidal skirt
    cr.set_source_rgba(0.12, 0.10, 0.08, 0.35)
    cr.set_line_width(2.0)
    for ry in (skirt_y + 9, skirt_y + 17, skirt_y + 24):
        inset = (ry - skirt_y) * 0.28
        cr.move_to(cx + 10 - inset, ry)
        cr.line_to(cx + cw - 10 + inset, ry)
    cr.stroke()
    cr.restore()

    # Main Tandy 400 Monitor Housing (boxy, early-80s all-in-one)
    housing_h = ch - 12
    rounded_rect(cr, cx, cy, cw, housing_h, 10)
    housing_grad = cairo.LinearGradient(cx, cy, cx, cy + housing_h)
    housing_grad.add_color_stop_rgb(0.0, min(1.0, r_o * 1.04), min(1.0, g_o * 1.04), min(1.0, b_o * 1.04))
    housing_grad.add_color_stop_rgb(1.0, r_o * 0.86, g_o * 0.86, b_o * 0.86)
    cr.set_source(housing_grad)
    cr.fill_preserve()
    cr.set_source_rgb(*r_border)
    cr.set_line_width(4.0)
    cr.stroke()

    # Prominent horizontal side louvre vents along top sides
    cr.set_source_rgba(0.12, 0.10, 0.08, 0.45)
    cr.set_line_width(2.5)
    for i in range(8):
        vy = cy + 34 + i * 9
        cr.move_to(cx + 6, vy)
        cr.line_to(cx + 22, vy)
        cr.move_to(cx + cw - 22, vy)
        cr.line_to(cx + cw - 6, vy)
    cr.stroke()

    # Top ventilation grille slots on Tandy top casing
    cr.set_line_width(2.0)
    for j in range(12):
        vx = cx + cw * 0.25 + j * (cw * 0.50 / 12.0)
        cr.move_to(vx, cy + 5)
        cr.line_to(vx + 6, cy + 12)
    cr.stroke()

    # Thick dark charcoal-brown inner CRT bezel (#2b2620)
    inner_pad = 16
    rounded_rect(cr, sx - inner_pad, sy - inner_pad, sw + inner_pad * 2, sh + inner_pad * 2, 14)
    cr.set_source_rgb(0.17, 0.15, 0.13)
    cr.fill_preserve()
    cr.set_source_rgb(*r_border)
    cr.set_line_width(3.0)
    cr.stroke()

    # CRT Phosphor screen background (amber)
    rounded_rect(cr, sx - 2, sy - 2, sw + 4, sh + 4, 6)
    gr, gg, gb = theme["glow_rgb"]
    cr.set_source_rgb(gr * 0.04, gg * 0.04, gb * 0.04)
    cr.fill_preserve()
    cr.set_source_rgba(gr, gg, gb, 0.45)
    cr.set_line_width(1.5)
    cr.stroke()

    # Dark brown/black badge plate on upper-left bezel reading "TANDY 400" in orange/gold
    plate_w = 120
    plate_h = 20
    plate_x = cx + 22
    plate_y = cy + 18
    rounded_rect(cr, plate_x, plate_y, plate_w, plate_h, 3)
    cr.set_source_rgb(0.12, 0.10, 0.08)
    cr.fill_preserve()
    cr.set_source_rgb(0.35, 0.28, 0.18)
    cr.set_line_width(1.5)
    cr.stroke()

    cr.select_font_face("Monospace", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    cr.set_font_size(12)
    cr.set_source_rgb(1.0, 0.68, 0.10)
    cr.move_to(plate_x + 8, plate_y + 14)
    cr.show_text("TANDY 400")

    # Chunky red/orange rocker power switch on the lower right
    switch_w = 26
    switch_h = 16
    switch_x = sx + sw - 20
    switch_y = sy + sh + inner_pad + 6
    # Switch bezel surround
    rounded_rect(cr, switch_x - 3, switch_y - 3, switch_w + 6, switch_h + 6, 2)
    cr.set_source_rgb(0.12, 0.10, 0.08)
    cr.fill()
    # Red/orange rocker switch
    rounded_rect(cr, switch_x, switch_y, switch_w, switch_h, 2)
    cr.set_source_rgb(0.88, 0.22, 0.10)
    cr.fill_preserve()
    cr.set_source_rgb(0.3, 0.05, 0.05)
    cr.set_line_width(1.5)
    cr.stroke()
    # Rocker switch line indicator
    cr.move_to(switch_x + switch_w * 0.5, switch_y + 2)
    cr.line_to(switch_x + switch_w * 0.5, switch_y + switch_h - 2)
    cr.set_source_rgb(1.0, 0.8, 0.8)
    cr.set_line_width(2.0)
    cr.stroke()

    # Amber power LED indicator beside switch
    led_x = switch_x - 22
    led_y = switch_y + switch_h * 0.5
    pulse = 0.75 + 0.25 * math.sin(power_pulse)
    lr, lg, lb = theme["led_color"]
    cr.arc(led_x, led_y, 4.5, 0, 2 * math.pi)
    cr.set_source_rgb(lr * pulse, lg * pulse, lb * pulse)
    cr.fill_preserve()
    cr.set_source_rgb(0.1, 0.1, 0.1)
    cr.set_line_width(1.2)
    cr.stroke()

    # Single wide retro 5.25" floppy bay on lower center
    tf_w = 125
    tf_h = 14
    tf_x = cx + cw * 0.42
    tf_y = sy + sh + inner_pad + 6
    rounded_rect(cr, tf_x, tf_y, tf_w, tf_h, 2)
    cr.set_source_rgb(0.15, 0.13, 0.10)
    cr.fill_preserve()
    cr.set_source_rgb(*r_border)
    cr.set_line_width(1.5)
    cr.stroke()
    # Floppy slit
    cr.rectangle(tf_x + 6, tf_y + 5, tf_w - 22, 3)
    cr.set_source_rgb(0.04, 0.03, 0.02)
    cr.fill()
    # LED
    cr.arc(tf_x + tf_w - 9, tf_y + 7, 2.8, 0, 2 * math.pi)
    if disk_active:
        cr.set_source_rgb(1.0, 0.25, 0.1)
    else:
        cr.set_source_rgb(0.3, 0.1, 0.05)
    cr.fill()


def _draw_lappy486(cr, comp_rect, screen_rect, theme, power_pulse, disk_active):
    """
    Lappy 486 (Emails #119–#174):
    Comically thick, boxy dark-slate/charcoal clamshell laptop ("28 lbs").
    Features:
    - Top lid latch tabs on upper bezel
    - Thick dark grey clamshell lid casing
    - "Lappy 486" badge with yellow/cyan diagonal stripe emblem on lower-left bezel
    - Wide ribbed cylindrical laptop hinge barrel at bottom connecting to deck
    - Dark slate laptop keyboard deck base with battery status LEDs
    """
    cx, cy, cw, ch = comp_rect
    sx, sy, sw, sh = screen_rect
    r_o, g_o, b_o = theme["bezel_outer"]
    r_border = theme["bezel_border"]

    _draw_monitor_shadow(cr, cx, cy, cw, ch)

    # Wide Ribbed Cylindrical Laptop Hinge Barrel at Bottom
    hinge_h = 22
    hinge_y = cy + ch - 14
    hinge_w = cw * 0.88
    hinge_x = cx + (cw - hinge_w) / 2.0

    # Lower clamshell deck base extending below the hinge
    deck_h = 24
    deck_y = hinge_y + 6
    deck_w = cw + 8
    deck_x = cx - 4
    rounded_rect(cr, deck_x, deck_y, deck_w, deck_h, 4)
    cr.set_source_rgb(r_o * 0.70, g_o * 0.70, b_o * 0.72)
    cr.fill_preserve()
    cr.set_source_rgb(*r_border)
    cr.set_line_width(2.5)
    cr.stroke()

    # Laptop battery status LEDs on lower deck (Green, Yellow, Red)
    for idx, (led_col, is_on) in enumerate([
        ((0.2, 0.9, 0.2), True),
        ((0.9, 0.8, 0.2), True),
        ((0.9, 0.2, 0.2), disk_active),
    ]):
        lx = deck_x + 36 + idx * 16
        ly = deck_y + 12
        cr.arc(lx, ly, 3.2, 0, 2 * math.pi)
        if is_on:
            cr.set_source_rgb(*led_col)
        else:
            cr.set_source_rgb(led_col[0] * 0.3, led_col[1] * 0.3, led_col[2] * 0.3)
        cr.fill_preserve()
        cr.set_source_rgb(0.08, 0.08, 0.08)
        cr.set_line_width(1.0)
        cr.stroke()

    # Cylinder hinge barrel
    rounded_rect(cr, hinge_x, hinge_y, hinge_w, hinge_h, 8)
    hinge_grad = cairo.LinearGradient(hinge_x, hinge_y, hinge_x, hinge_y + hinge_h)
    hinge_grad.add_color_stop_rgb(0.0, r_o * 0.65, g_o * 0.65, b_o * 0.68)
    hinge_grad.add_color_stop_rgb(0.35, min(1.0, r_o * 1.15), min(1.0, g_o * 1.15), min(1.0, b_o * 1.18))
    hinge_grad.add_color_stop_rgb(1.0, r_o * 0.50, g_o * 0.50, b_o * 0.52)
    cr.set_source(hinge_grad)
    cr.fill_preserve()
    cr.set_source_rgb(*r_border)
    cr.set_line_width(2.5)
    cr.stroke()

    # Ribbed hinge segments
    cr.set_source_rgba(0.05, 0.05, 0.08, 0.5)
    cr.set_line_width(2.0)
    rib_step = 24
    num_ribs = int(hinge_w / rib_step)
    for r in range(1, num_ribs):
        rx = hinge_x + r * rib_step
        cr.move_to(rx, hinge_y + 2)
        cr.line_to(rx, hinge_y + hinge_h - 2)
    cr.stroke()

    # Clamshell Screen Lid Casing (thick dark slate)
    lid_h = ch - 14
    rounded_rect(cr, cx, cy, cw, lid_h, 8)
    lid_grad = cairo.LinearGradient(cx, cy, cx, cy + lid_h)
    lid_grad.add_color_stop_rgb(0.0, min(1.0, r_o * 1.10), min(1.0, g_o * 1.10), min(1.0, b_o * 1.14))
    lid_grad.add_color_stop_rgb(1.0, r_o * 0.82, g_o * 0.82, b_o * 0.85)
    cr.set_source(lid_grad)
    cr.fill_preserve()
    cr.set_source_rgb(*r_border)
    cr.set_line_width(4.0)
    cr.stroke()

    # Screen Latch Tabs at Top
    for lx in (cx + cw * 0.18, cx + cw * 0.82 - 28):
        rounded_rect(cr, lx, cy - 4, 28, 8, 2)
        cr.set_source_rgb(0.15, 0.16, 0.19)
        cr.fill_preserve()
        cr.set_source_rgb(*r_border)
        cr.set_line_width(1.5)
        cr.stroke()

    # Inner recessed LCD screen bezel
    inner_pad = 12
    rounded_rect(cr, sx - inner_pad, sy - inner_pad, sw + inner_pad * 2, sh + inner_pad * 2, 8)
    cr.set_source_rgb(*theme["bezel_inner"])
    cr.fill_preserve()
    cr.set_source_rgb(*r_border)
    cr.set_line_width(2.5)
    cr.stroke()

    # LCD Blue/Cyan Screen Background
    rounded_rect(cr, sx - 2, sy - 2, sw + 4, sh + 4, 4)
    gr, gg, gb = theme["glow_rgb"]
    cr.set_source_rgb(gr * 0.04, gg * 0.04, gb * 0.04)
    cr.fill_preserve()
    cr.set_source_rgba(gr, gg, gb, 0.45)
    cr.set_line_width(1.5)
    cr.stroke()

    # Top Bezel text
    cr.select_font_face("Monospace", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    cr.set_font_size(12)
    cr.set_source_rgb(0.75, 0.78, 0.85)
    cr.move_to(cx + 26, cy + 20)
    cr.show_text("LAPPY 486 // 28 LBS WORKSTATION")

    # Lappy 486 Badge with yellow/cyan stripe emblem on lower-left bezel
    badge_x = sx
    badge_y = sy + sh + inner_pad + 6
    badge_w = 120
    badge_h = 18
    rounded_rect(cr, badge_x, badge_y, badge_w, badge_h, 3)
    cr.set_source_rgb(0.12, 0.13, 0.16)
    cr.fill_preserve()
    cr.set_source_rgb(0.4, 0.42, 0.48)
    cr.set_line_width(1.2)
    cr.stroke()

    # Yellow/Cyan stripe emblem on left of badge
    cr.rectangle(badge_x + 5, badge_y + 4, 5, 10)
    cr.set_source_rgb(1.0, 0.85, 0.1)
    cr.fill()
    cr.rectangle(badge_x + 11, badge_y + 4, 5, 10)
    cr.set_source_rgb(0.2, 0.85, 1.0)
    cr.fill()

    cr.set_font_size(11)
    cr.set_source_rgb(0.9, 0.92, 0.98)
    cr.move_to(badge_x + 22, badge_y + 13)
    cr.show_text("Lappy 486")

    # Power status LED on lower right
    led_x = sx + sw - 14
    led_y = badge_y + 9
    pulse = 0.75 + 0.25 * math.sin(power_pulse)
    lr, lg, lb = theme["led_color"]
    cr.arc(led_x, led_y, 4.5, 0, 2 * math.pi)
    cr.set_source_rgb(lr * pulse, lg * pulse, lb * pulse)
    cr.fill_preserve()
    cr.set_source_rgb(0.08, 0.08, 0.08)
    cr.set_line_width(1.2)
    cr.stroke()



def draw_face_reflection(cr, screen_rect, width, height, theme, anim_state):
    """
    Draw a faint, authentic Homestar Runner CRT screen reflection of Strong Bad's face.
    In sbemail cartoons:
    - Faint reflection on the curved glass of the computer monitor
    - Shows front of Strong Bad's face:
      - Black upper mask dome
      - Crimson-red lower mask & mouth area
      - Sky-blue angular luchador eye-markings
      - White squinting cartoon eyes
    - Low opacity (alpha ~ 0.09-0.12) so terminal text remains completely readable
    - Moves subtly with typing anim_state (head_bob, head_yaw)
    """
    sx, sy, sw, sh = screen_rect
    head_bob = anim_state.get("head_bob", 0.0)
    head_yaw = anim_state.get("head_yaw", 0.0)

    # Scale reflection based on screen dimensions
    face_scale = min(sw / 750.0, sh / 550.0)
    face_scale = max(0.65, min(1.25, face_scale))

    # Center of reflection inside the screen, slightly lowered
    fx = sx + sw * 0.5 + head_yaw * 12.0
    fy = sy + sh * 0.58 - head_bob * 0.8
    rx = 85 * face_scale
    ry = 78 * face_scale

    cr.save()
    # Clip strictly inside the CRT phosphor screen rect
    rounded_rect(cr, sx, sy, sw, sh, 4)
    cr.clip()

    cr.save()
    cr.translate(fx, fy)

    # Base head silhouette (ellipse)
    cr.save()
    cr.scale(1.05, 0.95)
    cr.arc(0, 0, rx, 0, 2 * math.pi)
    cr.restore()

    # Clip inside reflection face boundary
    cr.save()
    cr.clip_preserve()

    # Lower face: crimson-red mask
    cr.set_source_rgba(0.85, 0.12, 0.10, 0.09)
    cr.paint()

    # Upper face: black mask dome
    seam_y = ry * 0.04
    cr.move_to(-rx * 1.2, -ry * 1.2)
    cr.line_to(rx * 1.2, -ry * 1.2)
    cr.line_to(rx * 1.2, seam_y)
    cr.curve_to(
        rx * 0.5, seam_y + 8 * face_scale,
        -rx * 0.5, seam_y + 8 * face_scale,
        -rx * 1.2, seam_y,
    )
    cr.close_path()
    cr.set_source_rgba(0.06, 0.06, 0.08, 0.11)
    cr.fill()

    # Sky-blue luchador mask eye accents surrounding eyes
    # Left blue eye marking
    cr.move_to(-rx * 0.65, -ry * 0.28)
    cr.line_to(-rx * 0.15, -ry * 0.38)
    cr.line_to(-rx * 0.12, ry * 0.02)
    cr.line_to(-rx * 0.62, ry * 0.08)
    cr.close_path()
    cr.set_source_rgba(0.24, 0.72, 1.0, 0.12)
    cr.fill()

    # Right blue eye marking
    cr.move_to(rx * 0.65, -ry * 0.28)
    cr.line_to(rx * 0.15, -ry * 0.38)
    cr.line_to(rx * 0.12, ry * 0.02)
    cr.line_to(rx * 0.62, ry * 0.08)
    cr.close_path()
    cr.set_source_rgba(0.24, 0.72, 1.0, 0.12)
    cr.fill()

    # Center crown forehead diamond
    cr.move_to(0, -ry * 0.82)
    cr.line_to(10 * face_scale, -ry * 0.65)
    cr.line_to(0, -ry * 0.48)
    cr.line_to(-10 * face_scale, -ry * 0.65)
    cr.close_path()
    cr.set_source_rgba(0.24, 0.72, 1.0, 0.11)
    cr.fill()

    # White cartoon squinting eyes
    eye_w = 16 * face_scale
    eye_h = 10 * face_scale
    # Left eye
    cr.save()
    cr.translate(-rx * 0.38, -ry * 0.15)
    cr.scale(1.0, eye_h / eye_w)
    cr.arc(0, 0, eye_w, 0, 2 * math.pi)
    cr.restore()
    cr.set_source_rgba(0.96, 0.96, 0.96, 0.14)
    cr.fill()

    # Right eye
    cr.save()
    cr.translate(rx * 0.38, -ry * 0.15)
    cr.scale(1.0, eye_h / eye_w)
    cr.arc(0, 0, eye_w, 0, 2 * math.pi)
    cr.restore()
    cr.set_source_rgba(0.96, 0.96, 0.96, 0.14)
    cr.fill()

    # Dark cartoon pupils
    cr.arc(-rx * 0.36 + head_yaw * 2.0, -ry * 0.15, 3.5 * face_scale, 0, 2 * math.pi)
    cr.arc(rx * 0.36 + head_yaw * 2.0, -ry * 0.15, 3.5 * face_scale, 0, 2 * math.pi)
    cr.set_source_rgba(0.08, 0.08, 0.10, 0.15)
    cr.fill()

    # Squiggly Strong Bad mouth line
    cr.move_to(-rx * 0.25, ry * 0.42)
    cr.curve_to(
        -rx * 0.10, ry * 0.48,
        rx * 0.10, ry * 0.36,
        rx * 0.25, ry * 0.42,
    )
    cr.set_source_rgba(0.08, 0.08, 0.10, 0.12)
    cr.set_line_width(2.5 * face_scale)
    cr.stroke()

    cr.restore()  # Remove inner face clip

    # Faint head outline
    cr.set_source_rgba(0.05, 0.05, 0.08, 0.10)
    cr.set_line_width(3.0 * face_scale)
    cr.stroke()

    cr.restore()  # Restore translation
    cr.restore()  # Restore screen clip


def draw_crt_scanlines(cr, screen_rect, theme):
    """Draw subtle CRT scanlines and glass reflection over the VTE terminal."""
    sx, sy, sw, sh = screen_rect
    cr.save()
    rounded_rect(cr, sx, sy, sw, sh, 4)
    cr.clip()

    # Horizontal scanlines every 3px
    cr.set_source_rgba(0.0, 0.0, 0.0, 0.16)
    cr.set_line_width(1.0)
    y = int(sy)
    end_y = int(sy + sh)
    while y < end_y:
        cr.move_to(sx, y + 0.5)
        cr.line_to(sx + sw, y + 0.5)
        y += 3
    cr.stroke()

    # Subtle CRT corner vignette & phosphor glass sheen
    gr, gg, gb = theme["glow_rgb"]
    sheen = cairo.LinearGradient(sx, sy, sx + sw * 0.4, sy + sh * 0.5)
    sheen.add_color_stop_rgba(0.0, gr, gg, gb, 0.06)
    sheen.add_color_stop_rgba(0.5, 1.0, 1.0, 1.0, 0.02)
    sheen.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
    cr.rectangle(sx, sy, sw, sh)
    cr.set_source(sheen)
    cr.fill()
    cr.restore()


def _draw_boxing_glove(cr, gx, gy, scale, side, punch_offset, tilt):
    """Draw one of Strong Bad's red boxing gloves poised at the keyboard."""
    cr.save()
    cr.translate(gx, gy - punch_offset)
    cr.rotate(tilt)
    cr.scale(scale * (-1 if side == "right" else 1), scale)

    # Glove wrist cuff
    rounded_rect(cr, -30, 16, 60, 30, 8)
    cuff_grad = cairo.LinearGradient(-30, 16, 30, 46)
    cuff_grad.add_color_stop_rgb(0.0, 0.78, 0.10, 0.10)
    cuff_grad.add_color_stop_rgb(1.0, 0.52, 0.05, 0.05)
    cr.set_source(cuff_grad)
    cr.fill_preserve()
    cr.set_source_rgb(0.06, 0.06, 0.06)
    cr.set_line_width(3.5)
    cr.stroke()

    # White/gold wrist lace tag on the back of cuff
    rounded_rect(cr, -16, 23, 32, 14, 3)
    cr.set_source_rgb(0.92, 0.88, 0.78)
    cr.fill_preserve()
    cr.set_source_rgb(0.1, 0.1, 0.1)
    cr.set_line_width(2.0)
    cr.stroke()

    # Main padded boxing glove fist
    cr.arc(0, -6, 38, 0, 2 * math.pi)
    glove_grad = cairo.RadialGradient(-10, -18, 6, 0, -6, 40)
    glove_grad.add_color_stop_rgb(0.0, 0.98, 0.22, 0.18)
    glove_grad.add_color_stop_rgb(0.7, 0.82, 0.09, 0.09)
    glove_grad.add_color_stop_rgb(1.0, 0.55, 0.04, 0.04)
    cr.set_source(glove_grad)
    cr.fill_preserve()
    cr.set_source_rgb(0.06, 0.06, 0.06)
    cr.set_line_width(3.8)
    cr.stroke()

    # Thumb bulge on inner side
    cr.arc(28, -4, 18, 0, 2 * math.pi)
    cr.set_source(glove_grad)
    cr.fill_preserve()
    cr.set_source_rgb(0.06, 0.06, 0.06)
    cr.set_line_width(3.5)
    cr.stroke()

    # Cartoon specular highlight arc
    cr.arc(-12, -20, 14, math.pi * 1.1, math.pi * 1.65)
    cr.set_source_rgba(1.0, 0.72, 0.68, 0.65)
    cr.set_line_width(4.0)
    cr.stroke()

    cr.restore()


def draw_strong_bad_foreground(cr, width, height, anim_state):
    """
    Draw the iconic over-the-shoulder / behind-the-head view of Strong Bad:
    - Back of Strong Bad's red/black/sky-blue luchador mask with lace-up ties
    - His bare muscular cartoon shoulders & arms reaching toward the keyboard
    - Animated red boxing gloves hammering the keyboard when typing
    """
    cx = width * 0.5
    base_y = height
    head_bob = anim_state.get("head_bob", 0.0)
    head_yaw = anim_state.get("head_yaw", 0.0)
    left_punch = anim_state.get("left_punch", 0.0)
    right_punch = anim_state.get("right_punch", 0.0)

    # Scale relative to window size so Strong Bad sits naturally in front of the screen
    sb_scale = min(width / 900.0, height / 680.0)
    sb_scale = max(0.68, min(1.30, sb_scale))

    # Keyboard base resting on the desk in front of Strong Bad
    kb_w = 340 * sb_scale
    kb_h = 34 * sb_scale
    kb_x = cx - kb_w / 2.0
    kb_y = base_y - 165 * sb_scale

    cr.save()
    # Slight perspective trapezoid for retro mechanical keyboard
    cr.move_to(kb_x + 18, kb_y)
    cr.line_to(kb_x + kb_w - 18, kb_y)
    cr.line_to(kb_x + kb_w, kb_y + kb_h)
    cr.line_to(kb_x, kb_y + kb_h)
    cr.close_path()
    cr.set_source_rgb(0.80, 0.77, 0.68)
    cr.fill_preserve()
    cr.set_source_rgb(0.15, 0.14, 0.12)
    cr.set_line_width(3.0)
    cr.stroke()

    # Keycap rows on keyboard
    cr.set_source_rgb(0.28, 0.27, 0.24)
    for row in range(3):
        ry = kb_y + 5 + row * (8 * sb_scale)
        for col in range(14):
            kx = kb_x + 22 + col * ((kb_w - 44) / 14.0)
            cr.rectangle(kx, ry, 14 * sb_scale, 5 * sb_scale)
    cr.fill()
    cr.restore()

    # Left and Right Boxing Gloves positioned over the keyboard
    left_glove_x = cx - 140 * sb_scale + head_yaw * 4.0
    right_glove_x = cx + 140 * sb_scale + head_yaw * 4.0
    glove_y = kb_y + 12 * sb_scale

    # Draw Strong Bad's bare arms curving from his shoulders out to the boxing gloves
    cr.save()
    arm_skin = cairo.LinearGradient(0, base_y - 150 * sb_scale, 0, base_y)
    arm_skin.add_color_stop_rgb(0.0, 0.95, 0.74, 0.60)
    arm_skin.add_color_stop_rgb(1.0, 0.82, 0.60, 0.46)

    # Left arm
    cr.move_to(cx - 88 * sb_scale, base_y - 38 * sb_scale)
    cr.curve_to(
        cx - 175 * sb_scale, base_y - 55 * sb_scale,
        left_glove_x - 35 * sb_scale, glove_y + 55 * sb_scale,
        left_glove_x, glove_y + 22 * sb_scale - left_punch,
    )
    cr.set_source(arm_skin)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_line_width(40 * sb_scale)
    cr.stroke_preserve()
    cr.set_source_rgb(0.08, 0.08, 0.08)
    cr.set_line_width(46 * sb_scale)
    cr.stroke()
    # Re-fill inner skin tone over outline
    cr.move_to(cx - 88 * sb_scale, base_y - 38 * sb_scale)
    cr.curve_to(
        cx - 175 * sb_scale, base_y - 55 * sb_scale,
        left_glove_x - 35 * sb_scale, glove_y + 55 * sb_scale,
        left_glove_x, glove_y + 22 * sb_scale - left_punch,
    )
    cr.set_source(arm_skin)
    cr.set_line_width(38 * sb_scale)
    cr.stroke()

    # Right arm
    cr.move_to(cx + 88 * sb_scale, base_y - 38 * sb_scale)
    cr.curve_to(
        cx + 175 * sb_scale, base_y - 55 * sb_scale,
        right_glove_x + 35 * sb_scale, glove_y + 55 * sb_scale,
        right_glove_x, glove_y + 22 * sb_scale - right_punch,
    )
    cr.set_source_rgb(0.08, 0.08, 0.08)
    cr.set_line_width(46 * sb_scale)
    cr.stroke_preserve()
    cr.set_source(arm_skin)
    cr.set_line_width(38 * sb_scale)
    cr.stroke()
    cr.restore()

    # Draw the two boxing gloves
    _draw_boxing_glove(cr, left_glove_x, glove_y, sb_scale * 0.92, "left", left_punch, -0.22)
    _draw_boxing_glove(cr, right_glove_x, glove_y, sb_scale * 0.92, "right", right_punch, 0.22)

    # Strong Bad's torso / bare back & shoulders at bottom center
    cr.save()
    torso_y = base_y + 10 * sb_scale
    cr.move_to(cx - 135 * sb_scale, torso_y)
    cr.curve_to(
        cx - 125 * sb_scale, base_y - 82 * sb_scale,
        cx + 125 * sb_scale, base_y - 82 * sb_scale,
        cx + 135 * sb_scale, torso_y,
    )
    cr.close_path()
    cr.set_source(arm_skin)
    cr.fill_preserve()
    cr.set_source_rgb(0.06, 0.06, 0.06)
    cr.set_line_width(4.0)
    cr.stroke()
    cr.restore()

    # Back of Strong Bad's Iconic Luchador Mask Head
    # In Homestar Runner sbemail cartoons:
    # - Upper ~55% of the back of his head is black (#141418 with subtle top highlight)
    # - Lower ~45% is crimson-red (#d91e18) wrapping around his jaw/cheeks
    # - Separated by a clean, slightly curved horizontal seam
    # - Subtle sky-blue luchador mask accent/crest (#38b0ff) peeks at upper crown/temples
    # - Bold black cartoon outline, sitting cleanly on shoulders (no shoelace ties)
    head_x = cx + head_yaw * 8.0
    head_y = base_y - 115 * sb_scale - head_bob
    head_rx = 88 * sb_scale
    head_ry = 82 * sb_scale

    cr.save()
    cr.translate(head_x, head_y)

    # Drop shadow of head onto shoulders/desk
    cr.save()
    cr.scale(1.05, 0.92)
    cr.arc(0, 12, head_rx, 0, 2 * math.pi)
    cr.set_source_rgba(0.0, 0.0, 0.0, 0.35)
    cr.fill()
    cr.restore()

    # Head oval path definition
    cr.save()
    cr.scale(1.06, 0.96)
    cr.arc(0, 0, head_rx, 0, 2 * math.pi)
    cr.restore()

    # Lower ~45% crimson-red base fill
    red_grad = cairo.RadialGradient(-24 * sb_scale, 20 * sb_scale, 10, 0, 10, head_rx * 1.1)
    red_grad.add_color_stop_rgb(0.0, 0.94, 0.18, 0.15)
    red_grad.add_color_stop_rgb(0.65, 0.80, 0.10, 0.10)
    red_grad.add_color_stop_rgb(1.0, 0.52, 0.04, 0.04)
    cr.set_source(red_grad)
    cr.fill_preserve()

    # Clip inside head boundary to render upper black dome and sky-blue accents
    cr.save()
    cr.clip_preserve()

    # Upper ~55% dome: Black luchador mask (#141418)
    # Clean, slightly curved horizontal seam across the middle of the back of his head
    seam_y = head_ry * 0.05
    cr.move_to(-head_rx * 1.2, -head_ry * 1.2)
    cr.line_to(head_rx * 1.2, -head_ry * 1.2)
    cr.line_to(head_rx * 1.2, seam_y)
    cr.curve_to(
        head_rx * 0.45, seam_y + 12 * sb_scale,
        -head_rx * 0.45, seam_y + 12 * sb_scale,
        -head_rx * 1.2, seam_y,
    )
    cr.close_path()
    black_grad = cairo.RadialGradient(-20 * sb_scale, -35 * sb_scale, 8, 0, -20 * sb_scale, head_rx * 1.0)
    black_grad.add_color_stop_rgb(0.0, 0.22, 0.22, 0.26)
    black_grad.add_color_stop_rgb(0.5, 0.12, 0.12, 0.15)
    black_grad.add_color_stop_rgb(1.0, 0.06, 0.06, 0.08)
    cr.set_source(black_grad)
    cr.fill()

    # Horizontal mask seam line between black top and red bottom
    cr.move_to(-head_rx * 1.1, seam_y)
    cr.curve_to(
        -head_rx * 0.45, seam_y + 12 * sb_scale,
        head_rx * 0.45, seam_y + 12 * sb_scale,
        head_rx * 1.1, seam_y,
    )
    cr.set_source_rgb(0.06, 0.06, 0.08)
    cr.set_line_width(3.2)
    cr.stroke()

    # Subtle sky-blue luchador mask crest accents at upper temples/crown
    # Left blue temple accent
    cr.move_to(-head_rx * 0.95, -head_ry * 0.22)
    cr.curve_to(
        -head_rx * 0.58, -head_ry * 0.38,
        -head_rx * 0.54, -head_ry * 0.05,
        -head_rx * 0.92, seam_y,
    )
    cr.close_path()
    cr.set_source_rgb(0.24, 0.72, 1.0)
    cr.fill_preserve()
    cr.set_source_rgb(0.05, 0.05, 0.05)
    cr.set_line_width(2.5)
    cr.stroke()

    # Right blue temple accent
    cr.move_to(head_rx * 0.95, -head_ry * 0.22)
    cr.curve_to(
        head_rx * 0.58, -head_ry * 0.38,
        head_rx * 0.54, -head_ry * 0.05,
        head_rx * 0.92, seam_y,
    )
    cr.close_path()
    cr.set_source_rgb(0.24, 0.72, 1.0)
    cr.fill_preserve()
    cr.set_source_rgb(0.05, 0.05, 0.05)
    cr.set_line_width(2.5)
    cr.stroke()

    # Small blue diamond / chevron crest peak at the top crown center
    cr.move_to(0, -head_ry * 0.88)
    cr.line_to(12 * sb_scale, -head_ry * 0.68)
    cr.line_to(0, -head_ry * 0.48)
    cr.line_to(-12 * sb_scale, -head_ry * 0.68)
    cr.close_path()
    cr.set_source_rgb(0.24, 0.72, 1.0)
    cr.fill_preserve()
    cr.set_source_rgb(0.05, 0.05, 0.05)
    cr.set_line_width(2.0)
    cr.stroke()

    cr.restore()  # Remove head clip

    # Bold cartoon outline around Strong Bad's head
    cr.set_source_rgb(0.05, 0.05, 0.05)
    cr.set_line_width(4.5)
    cr.stroke()

    cr.restore()
