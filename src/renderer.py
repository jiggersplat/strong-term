"""
Cairo vector graphics renderer for StrongTerm.
Pixel-accurately modeled directly after the Strong Bad Email 1-200 Marathon YouTube video
(https://www.youtube.com/watch?v=QUOk5Cftpa4):
- Tandy 400 (Emails #1-#40): Tapered cream bezel, dark charcoal barrel-curved CRT surround with white inner rim,
  4 tilted green raster lines, top-left radial CRT glare, rainbow 5-pointed star with 3D extrusion,
  dual 3D cylindrical contrast knobs, and left rubber foot.
- Compy 386 (Emails #41-#118): Bowed beige outer casing, light-grey inner front bezel with black border,
  recessed 3D dark-grey CRT surround, top-left diagonal CRT glare, 'COMPY 386' lower-left badge,
  and two-tiered stepped pedestal base with left swivel disc.
- Lappy 486 (Emails #119-#200): Wide olive-tan clamshell lid with blue outer rim, top ridge bar,
  wide 4-way mitered bevels, green power LED + bold white 'Lappy 486' badge, bottom hinge & '///////' cooling vents,
  plus authentic in-screen blue 'subject:' header bar and bottom '[R]eply [F]orward [D]elete' action bar.
- CRT Face Reflection: Full-screen-proportioned reflection of Strong Bad's mask (dark crimson head oval,
  black cheek lobes with grey rim highlight, gull-wing silver V-horns, teal forehead shield, glowing green eyes
  with dual catchlights and animated blinking/squinting eyelids, and dark red muzzle with mouth box).
- Foreground Strong Bad: Authentic over-the-shoulder large crimson-maroon head dome in the lower-right corner
  with darker outer crescent rim shading and smooth auto-peek translucency.
- Authentic Video Overlays:
  - Full-screen CRT 'DELETED!!' / 'BALEETED!' / 'FLAGRANT SYSTEM ERROR' flash screens.
  - 'The Paper' (tractor-feed dot-matrix printer banner) and 'New Paper' (Lappy 486 inkjet banner) rolling down from top.
"""

import math
import cairo


def rounded_rect(cr, x, y, w, h, r):
    """Draw a rounded rectangle path in Cairo."""
    r = max(0.0, min(r, w / 2.0, h / 2.0))
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


def barrel_rect(cr, x, y, w, h, r, bow=6.0):
    """Draw a convex curved rectangle path mimicking vintage curved CRT glass."""
    r = max(0.0, min(r, w / 2.0, h / 2.0))
    cr.new_sub_path()
    cr.move_to(x + r, y)
    cr.curve_to(x + w * 0.35, y - bow, x + w * 0.65, y - bow, x + w - r, y)
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.curve_to(x + w + bow, y + h * 0.35, x + w + bow, y + h * 0.65, x + w, y + h - r)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.curve_to(x + w * 0.65, y + h + bow, x + w * 0.35, y + h + bow, x + r, y + h)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.curve_to(x - bow, y + h * 0.65, x - bow, y + h * 0.35, x, y + r)
    cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


def compute_monitor_geometry(width, height, model_style="compy386", show_backdrop=True):
    """
    Compute exact video-faithful bounding boxes `(comp_rect, screen_rect, vte_rect)`
    based on normalized measurements from the Strong Bad Email 1-200 marathon video.
    Leaves a subtle 22px bottom bar for the Homestar Runner style footer links.
    """
    footer_h = 22
    avail_h = max(300, height - footer_h)

    if model_style == "tandy400":
        cx = int(width * 0.038)
        cy = int(avail_h * 0.022)
        cw = int(width * 0.924)
        ch = int(avail_h * 0.955)

        sx = int(width * 0.104)
        sy = int(avail_h * 0.068)
        sw = int(width * 0.792)
        sh = int(avail_h * 0.762)

        vx = sx + 14
        vy = sy + 12
        vw = max(180, sw - 28)
        vh = max(140, sh - 24)

    elif model_style == "lappy486":
        cx = int(width * 0.016)
        cy = int(avail_h * 0.028)
        cw = int(width * 0.968)
        ch = int(avail_h * 0.968)

        sx = int(width * 0.100)
        sy = int(avail_h * 0.108)
        sw = int(width * 0.798)
        sh = int(avail_h * 0.675)

        # Reserve top subject header bar and bottom [R]eply [F]orward [D]elete bar inside Lappy screen
        subj_h = max(26, int(sh * 0.095))
        act_h = max(28, int(sh * 0.105))
        vx = sx + 10
        vy = sy + subj_h + 6
        vw = max(180, sw - 20)
        vh = max(120, sh - subj_h - act_h - 10)

    else:  # compy386
        cx = int(width * 0.064)
        cy = int(avail_h * 0.018)
        cw = int(width * 0.876)
        ch = int(avail_h * 0.970)

        sx = int(width * 0.140)
        sy = int(avail_h * 0.098)
        sw = int(width * 0.726)
        sh = int(avail_h * 0.686)

        vx = sx + 12
        vy = sy + 10
        vw = max(180, sw - 24)
        vh = max(140, sh - 20)

    return (cx, cy, cw, ch), (sx, sy, sw, sh), (vx, vy, vw, vh)


def draw_desk_and_backdrop(cr, width, height, show_backdrop=False, theme=None):
    """
    Draw Strong Bad's computer room wall, desk, and outer black cartoon viewport frame
    matching the exact colors and proportions of the YouTube marathon video.
    When `show_backdrop=False` (default floating monitor mode), draws only a sleek
    bottom navigation bar strip beneath the monitor.
    """
    footer_h = 22
    scene_h = max(280, height - footer_h)

    if not show_backdrop:
        # In floating mode, draw a clean rounded dark footer bar just under the monitor & Strong Bad
        bar_x = int(width * 0.06)
        bar_w = max(200, (width - 4) - bar_x)
        cr.save()
        rounded_rect(cr, bar_x, scene_h - 1, bar_w, footer_h + 1, 6)
        cr.set_source_rgba(0.05, 0.05, 0.05, 0.94)
        cr.fill_preserve()
        cr.set_source_rgba(0.35, 0.35, 0.35, 0.8)
        cr.set_line_width(1.2)
        cr.stroke()
        cr.restore()
        return

    # Full room backdrop mode: paint bottom black Homestar Runner nav bar strip
    cr.save()
    cr.rectangle(0, scene_h, width, footer_h)
    cr.set_source_rgb(0.0, 0.0, 0.0)
    cr.fill()
    cr.restore()

    model = theme.get("model_style", "compy386") if theme else "compy386"

    cr.save()
    # Black outer frame background behind rounded cartoon viewport corners
    cr.rectangle(0, 0, width, height)
    cr.set_source_rgb(0.0, 0.0, 0.0)
    cr.fill()

    # Clip to rounded cartoon viewport frame (like the 4:3 Flash stage in the DVD marathon)
    rounded_rect(cr, 2, 2, width - 4, scene_h - 2, 14)
    cr.clip()

    # 1. Computer Room Wall
    if model == "tandy400":
        # Slate-blue wall from Tandy 400 episodes (#345067 / #2b4458)
        cr.set_source_rgb(0.18, 0.28, 0.37)
        cr.paint()
        # Subtle lighter slate diagonal band across upper wall
        cr.move_to(0, 0)
        cr.line_to(width, 0)
        cr.line_to(width, scene_h * 0.52)
        cr.curve_to(width * 0.65, scene_h * 0.38, width * 0.35, scene_h * 0.48, 0, scene_h * 0.62)
        cr.close_path()
        cr.set_source_rgb(0.22, 0.33, 0.43)
        cr.fill()
    else:
        # Rich royal-blue wall from Compy 386 & Lappy 486 episodes (#0c3e69 / #0e4973)
        cr.set_source_rgb(0.04, 0.24, 0.41)
        cr.paint()
        # Lighter blue diagonal wall lighting shape (seen on left & right of Compy in burst_01.png)
        cr.move_to(0, scene_h * 0.28)
        cr.curve_to(width * 0.30, scene_h * 0.42, width * 0.70, scene_h * 0.35, width, scene_h * 0.50)
        cr.line_to(width, scene_h)
        cr.line_to(0, scene_h)
        cr.close_path()
        cr.set_source_rgb(0.06, 0.29, 0.46)
        cr.fill()

    # 2. Flat Cartoon Olive-Brown Desk Surface (starts at ~80.5% of scene height)
    desk_y = scene_h * 0.805
    cr.rectangle(0, desk_y, width, scene_h - desk_y)
    cr.set_source_rgb(0.44, 0.34, 0.08)  # #705614
    cr.fill()

    # Subtle darker brown lower desk shadow band
    desk_mid_y = scene_h * 0.875
    cr.rectangle(0, desk_mid_y, width, scene_h - desk_mid_y)
    cr.set_source_rgb(0.39, 0.30, 0.07)  # #634d12
    cr.fill()

    cr.restore()

    # Crisp cartoon black border around the stage
    cr.save()
    rounded_rect(cr, 2, 2, width - 4, scene_h - 2, 14)
    cr.set_source_rgb(0.0, 0.0, 0.0)
    cr.set_line_width(4.0)
    cr.stroke()
    cr.restore()


def draw_floating_computer(
    cr,
    comp_rect,
    screen_rect,
    theme,
    power_pulse=0.0,
    disk_active=False,
    lappy_subject="strongbad_email.exe",
):
    """Draw the Tandy 400, Compy 386, or Lappy 486 monitor frame around the screen."""
    model = theme.get("model_style", "compy386")
    if model == "tandy400":
        _draw_tandy400(cr, comp_rect, screen_rect, theme, power_pulse, disk_active)
    elif model == "lappy486":
        _draw_lappy486(cr, comp_rect, screen_rect, theme, power_pulse, disk_active, lappy_subject)
    else:
        _draw_compy386(cr, comp_rect, screen_rect, theme, power_pulse, disk_active)


def _draw_star_five_pointed(cr, cx, cy, r_out, r_in, tilt=-0.12):
    """Create a 5-pointed star path centered at (cx, cy)."""
    cr.new_sub_path()
    angle = -math.pi / 2.0 + tilt
    step = math.pi / 5.0
    for i in range(10):
        r = r_out if (i % 2 == 0) else r_in
        px = cx + r * math.cos(angle)
        py = cy + r * math.sin(angle)
        if i == 0:
            cr.move_to(px, py)
        else:
            cr.line_to(px, py)
        angle += step
    cr.close_path()


# =====================================================================
# 1. TANDY 400 (Emails #1 - #40)
# =====================================================================
def _draw_tandy400(cr, comp_rect, screen_rect, theme, power_pulse, disk_active):
    """
    Faithful to 04_tandy_email20_deleted.png & 16_tandy_email1_paper.png from the YouTube marathon:
    - Cream-beige outer monitor shell with arched top and slightly inward-tapering sides
    - Chunky black rubber foot under the bottom-left corner
    - Thick dark charcoal barrel-curved inner CRT surround with crisp white inner highlight rim
    - Bottom-left bezel: 3D-extruded 5-pointed rainbow star, two angled 3D cylindrical black knobs,
      and faint grey 'contrast' label beneath them.
    """
    cx, cy, cw, ch = comp_rect
    sx, sy, sw, sh = screen_rect

    mon_bot = cy + ch - int(ch * 0.038)
    mon_h = mon_bot - cy
    taper = cw * 0.010

    # 1. Chunky black trapezoidal rubber foot under bottom-left corner
    foot_x = cx + cw * 0.040
    foot_w = cw * 0.068
    foot_top = mon_bot - 4
    foot_bot = cy + ch + 2
    cr.move_to(foot_x, foot_top)
    cr.line_to(foot_x + foot_w, foot_top)
    cr.line_to(foot_x + foot_w - 5, foot_bot)
    cr.line_to(foot_x + 5, foot_bot)
    cr.close_path()
    cr.set_source_rgb(0.03, 0.03, 0.03)
    cr.fill()

    # 2. Outer Tandy 400 Cream-Beige Casing (slightly arched top + slightly tapered sides)
    r_c = 16.0
    cr.new_sub_path()
    cr.move_to(cx + r_c, cy + 4)
    cr.curve_to(cx + cw * 0.35, cy - 5, cx + cw * 0.65, cy - 5, cx + cw - r_c, cy + 4)
    cr.arc(cx + cw - r_c, cy + 4 + r_c, r_c, -math.pi / 2, 0)
    cr.line_to(cx + cw - taper, mon_bot - r_c)
    cr.arc(cx + cw - taper - r_c, mon_bot - r_c, r_c, 0, math.pi / 2)
    cr.line_to(cx + taper + r_c, mon_bot)
    cr.arc(cx + taper + r_c, mon_bot - r_c, r_c, math.pi / 2, math.pi)
    cr.line_to(cx, cy + 4 + r_c)
    cr.arc(cx + r_c, cy + 4 + r_c, r_c, math.pi, 3 * math.pi / 2)
    cr.close_path()

    casing_grad = cairo.LinearGradient(cx, cy, cx, mon_bot)
    casing_grad.add_color_stop_rgb(0.0, 0.85, 0.86, 0.76)  # #d9dcb2
    casing_grad.add_color_stop_rgb(0.82, 0.82, 0.83, 0.75)  # #d1d3c0
    casing_grad.add_color_stop_rgb(1.0, 0.77, 0.75, 0.63)   # #c4bf9f
    cr.set_source(casing_grad)
    cr.fill_preserve()
    cr.set_source_rgb(0.16, 0.17, 0.14)
    cr.set_line_width(3.0)
    cr.stroke()

    # 3. Bright cream highlight rim just outside the dark CRT surround
    pad_x = int(cw * 0.018)
    pad_top = int(mon_h * 0.022)
    pad_bot = int(mon_h * 0.024)
    bx = sx - pad_x
    by = sy - pad_top
    bw = sw + pad_x * 2
    bh = sh + pad_top + pad_bot

    barrel_rect(cr, bx - 3, by - 3, bw + 6, bh + 6, 16, bow=7.0)
    cr.set_source_rgb(0.90, 0.90, 0.84)
    cr.set_line_width(3.0)
    cr.stroke()

    # 4. Thick dark charcoal barrel-curved CRT surround (#2c2a2b)
    barrel_rect(cr, bx, by, bw, bh, 14, bow=6.5)
    cr.set_source_rgb(0.20, 0.20, 0.19)
    cr.fill_preserve()
    cr.set_source_rgb(0.10, 0.10, 0.09)
    cr.set_line_width(2.0)
    cr.stroke()

    # 5. Crisp white/light-grey inner highlight line along left, bottom, and right of CRT opening
    barrel_rect(cr, sx - 2, sy - 2, sw + 4, sh + 4, 8, bow=5.0)
    cr.set_source_rgb(0.86, 0.86, 0.82)
    cr.set_line_width(2.2)
    cr.stroke()

    # 6. Deep black CRT phosphor tube background
    barrel_rect(cr, sx, sy, sw, sh, 6, bow=4.0)
    cr.set_source_rgb(0.0, 0.0, 0.0)
    cr.fill()

    # 7. Lower-Left Bezel Controls (in the generous cream bezel band below `by + bh`)
    bezel_bot_y = by + bh
    strip_h = max(32.0, mon_bot - bezel_bot_y)
    star_cx = cx + cw * 0.036
    star_cy = bezel_bot_y + strip_h * 0.42
    star_r_out = min(18.0, strip_h * 0.42)
    star_r_in = star_r_out * 0.42

    # 3D grey extrusion shadow to the right of the star (matching 04_tandy_email20_deleted.png)
    _draw_star_five_pointed(cr, star_cx + 3.5, star_cy + 1.5, star_r_out, star_r_in, tilt=-0.15)
    cr.set_source_rgb(0.45, 0.46, 0.42)
    cr.fill()

    # Rainbow-striped 5-pointed star
    cr.save()
    _draw_star_five_pointed(cr, star_cx, star_cy, star_r_out, star_r_in, tilt=-0.15)
    cr.clip()
    stripe_colors = [
        (0.45, 0.72, 0.22),  # Top green tip
        (0.95, 0.78, 0.12),  # Yellow
        (0.94, 0.45, 0.10),  # Orange
        (0.88, 0.14, 0.14),  # Red
        (0.62, 0.22, 0.62),  # Purple
        (0.24, 0.46, 0.78),  # Blue bottom
    ]
    sh_stripe = (star_r_out * 2.0) / len(stripe_colors)
    sy_top = star_cy - star_r_out
    for idx, col in enumerate(stripe_colors):
        cr.rectangle(star_cx - star_r_out - 2, sy_top + idx * sh_stripe, star_r_out * 2 + 4, sh_stripe + 0.8)
        cr.set_source_rgb(*col)
        cr.fill()
    cr.restore()

    # Dual 3D angled cylindrical contrast knobs
    knob_r = min(12.5, strip_h * 0.30)
    knob1_x = star_cx + cw * 0.058
    knob2_x = knob1_x + cw * 0.062
    knobs_y = bezel_bot_y + strip_h * 0.46

    for kx in (knob1_x, knob2_x):
        # Soft beige-grey drop shadow on bezel beneath knob
        cr.arc(kx + 4.0, knobs_y + 5.0, knob_r * 1.05, 0, 2 * math.pi)
        cr.set_source_rgba(0.62, 0.59, 0.48, 0.65)
        cr.fill()

        # Black 3D cylinder base (shifted slightly down-right)
        cr.arc(kx + 2.5, knobs_y + 2.0, knob_r, 0, 2 * math.pi)
        cr.set_source_rgb(0.06, 0.06, 0.06)
        cr.fill_preserve()
        cr.set_source_rgb(0.0, 0.0, 0.0)
        cr.set_line_width(1.5)
        cr.stroke()

        # Front circular grey knob cap
        cr.arc(kx - 1.5, knobs_y - 1.0, knob_r * 0.82, 0, 2 * math.pi)
        cr.set_source_rgb(0.32, 0.32, 0.31)
        cr.fill_preserve()
        cr.set_source_rgb(0.08, 0.08, 0.08)
        cr.set_line_width(1.5)
        cr.stroke()

    # Faint grey lowercase 'contrast' label beneath the knobs
    cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(max(9.0, strip_h * 0.22))
    cr.set_source_rgb(0.64, 0.62, 0.54)
    cr.move_to(knob1_x - knob_r * 0.6, knobs_y + knob_r + strip_h * 0.24)
    cr.show_text("contrast")


# =====================================================================
# 2. COMPY 386 (Emails #41 - #118)
# =====================================================================
def _draw_compy386(cr, comp_rect, screen_rect, theme, power_pulse, disk_active):
    """
    Faithful to burst_01.png & 06_compy_email41_debut.png from the YouTube marathon:
    - Bowed warm-beige outer CRT housing with bold black cartoon outline
    - Light-grey inner front bezel panel with its own crisp black rounded border
    - Recessed dark-grey 3D screen frame (darker top/left shadow, medium-grey right/bottom highlight)
    - 'COMPY 386' in medium grey in the lower-left bezel panel
    - Two-tiered stepped pedestal stand with left swivel disc resting on the brown desk
    """
    cx, cy, cw, ch = comp_rect
    sx, sy, sw, sh = screen_rect

    stand_h = int(ch * 0.105)
    mon_h = ch - stand_h
    mon_bot = cy + mon_h

    # 1. Two-Tiered Stepped Pedestal Base (underneath the monitor)
    # Small curved swivel disc on the left under COMPY 386
    swiv_x = cx + cw * 0.115
    swiv_w = cw * 0.068
    cr.save()
    cr.move_to(swiv_x, mon_bot - 2)
    cr.curve_to(swiv_x + swiv_w * 0.25, mon_bot + stand_h * 0.22, swiv_x + swiv_w * 0.75, mon_bot + stand_h * 0.22, swiv_x + swiv_w, mon_bot - 2)
    cr.close_path()
    cr.set_source_rgb(0.68, 0.64, 0.54)
    cr.fill_preserve()
    cr.set_source_rgb(0.45, 0.42, 0.34)
    cr.set_line_width(1.5)
    cr.stroke()

    # Upper recessed neck tier (#aea78c)
    neck_x = cx + cw * 0.095
    neck_w = cw * 0.810
    neck_h = stand_h * 0.42
    cr.rectangle(neck_x, mon_bot - 1, neck_w, neck_h)
    cr.set_source_rgb(0.68, 0.65, 0.55)
    cr.fill()
    # Darker shadow strip right under monitor bottom edge
    cr.rectangle(neck_x, mon_bot - 1, neck_w, neck_h * 0.32)
    cr.set_source_rgb(0.61, 0.58, 0.48)
    cr.fill()

    # Lower flared trapezoidal pedestal foot (#cac3af top bevel, #b8b299 front face)
    foot_top_y = mon_bot + neck_h - 1
    foot_bot_y = cy + ch
    bevel_y = foot_top_y + (foot_bot_y - foot_top_y) * 0.48
    foot_x_top = neck_x
    foot_x_bot = cx + cw * 0.048
    foot_w_bot = cw * 0.904

    # Top bevel of pedestal foot
    cr.move_to(foot_x_top, foot_top_y)
    cr.line_to(foot_x_top + neck_w, foot_top_y)
    cr.line_to(foot_x_bot + foot_w_bot, bevel_y)
    cr.line_to(foot_x_bot, bevel_y)
    cr.close_path()
    cr.set_source_rgb(0.79, 0.76, 0.69)  # #cac3af
    cr.fill()

    # Front vertical face of pedestal foot
    cr.rectangle(foot_x_bot, bevel_y, foot_w_bot, foot_bot_y - bevel_y)
    cr.set_source_rgb(0.72, 0.70, 0.60)  # #b8b299
    cr.fill()
    cr.restore()

    # 2. Outer Bowed Warm-Beige Monitor Casing (#bcb4a7 / #b6ae96)
    r_out = 26.0
    bow_x = cw * 0.012
    cr.new_sub_path()
    cr.move_to(cx + r_out, cy)
    cr.line_to(cx + cw - r_out, cy)
    cr.arc(cx + cw - r_out, cy + r_out, r_out, -math.pi / 2, 0)
    cr.curve_to(cx + cw + bow_x, cy + mon_h * 0.35, cx + cw + bow_x, cy + mon_h * 0.65, cx + cw, mon_bot - r_out)
    cr.arc(cx + cw - r_out, mon_bot - r_out, r_out, 0, math.pi / 2)
    cr.line_to(cx + r_out, mon_bot)
    cr.arc(cx + r_out, mon_bot - r_out, r_out, math.pi / 2, math.pi)
    cr.curve_to(cx - bow_x, cy + mon_h * 0.65, cx - bow_x, cy + mon_h * 0.35, cx, cy + r_out)
    cr.arc(cx + r_out, cy + r_out, r_out, math.pi, 3 * math.pi / 2)
    cr.close_path()

    cr.set_source_rgb(0.73, 0.70, 0.61)  # #bab29c
    cr.fill_preserve()
    cr.set_source_rgb(0.08, 0.08, 0.06)
    cr.set_line_width(3.2)
    cr.stroke()

    # 3. Inner Light-Grey Front Bezel Panel (#c6c3c7) with crisp black border
    panel_pad_x = cw * 0.025
    panel_pad_top = mon_h * 0.028
    panel_pad_bot = mon_h * 0.032
    px = cx + panel_pad_x
    py = cy + panel_pad_top
    pw = cw - panel_pad_x * 2
    ph = mon_h - panel_pad_top - panel_pad_bot
    r_pan = 18.0

    cr.new_sub_path()
    cr.move_to(px + r_pan, py)
    cr.line_to(px + pw - r_pan, py)
    cr.arc(px + pw - r_pan, py + r_pan, r_pan, -math.pi / 2, 0)
    cr.curve_to(px + pw + bow_x * 0.7, py + ph * 0.35, px + pw + bow_x * 0.7, py + ph * 0.65, px + pw, py + ph - r_pan)
    cr.arc(px + pw - r_pan, py + ph - r_pan, r_pan, 0, math.pi / 2)
    cr.line_to(px + r_pan, py + ph)
    cr.arc(px + r_pan, py + ph - r_pan, r_pan, math.pi / 2, math.pi)
    cr.curve_to(px - bow_x * 0.7, py + ph * 0.65, px - bow_x * 0.7, py + ph * 0.35, px, py + r_pan)
    cr.arc(px + r_pan, py + r_pan, r_pan, math.pi, 3 * math.pi / 2)
    cr.close_path()

    cr.set_source_rgb(0.78, 0.77, 0.78)  # #c6c3c7
    cr.fill_preserve()
    cr.set_source_rgb(0.08, 0.08, 0.08)
    cr.set_line_width(2.4)
    cr.stroke()

    # 4. Recessed Dark-Grey CRT Screen Surround (darker top/left shadow #3e3b3f, lighter right/bottom #6e6e6e)
    rim_x = sx - int(cw * 0.018)
    rim_y = sy - int(mon_h * 0.020)
    rim_w = sw + int(cw * 0.036)
    rim_h = sh + int(mon_h * 0.040)

    rounded_rect(cr, rim_x, rim_y, rim_w, rim_h, 12)
    rim_grad = cairo.LinearGradient(rim_x, rim_y, rim_x + rim_w, rim_y + rim_h)
    rim_grad.add_color_stop_rgb(0.0, 0.25, 0.23, 0.25)   # Dark top-left shadow
    rim_grad.add_color_stop_rgb(0.48, 0.32, 0.31, 0.33)
    rim_grad.add_color_stop_rgb(0.52, 0.44, 0.44, 0.44)
    rim_grad.add_color_stop_rgb(1.0, 0.53, 0.53, 0.53)   # Lighter bottom-right highlight
    cr.set_source(rim_grad)
    cr.fill()

    # 5. Pure Black CRT Screen (#000000)
    rounded_rect(cr, sx, sy, sw, sh, 4)
    cr.set_source_rgb(0.0, 0.0, 0.0)
    cr.fill()

    # 6. Lower-Left 'COMPY 386' Badge (inside the light-grey front bezel panel below the screen)
    badge_y = rim_y + rim_h + (py + ph - (rim_y + rim_h)) * 0.68
    badge_x = rim_x + 4
    font_sz = max(13.0, (py + ph - (rim_y + rim_h)) * 0.46)

    cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    cr.set_font_size(font_sz)
    cr.set_source_rgb(0.46, 0.46, 0.46)
    cr.move_to(badge_x, badge_y)
    cr.show_text("COMPY ")
    ext = cr.text_extents("COMPY ")

    cr.select_font_face("Sans", cairo.FONT_SLANT_ITALIC, cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(font_sz)
    cr.move_to(badge_x + ext.x_advance, badge_y)
    cr.show_text("386")


# =====================================================================
# 3. LAPPY 486 (Emails #119 - #200+)
# =====================================================================
def _draw_lappy486(cr, comp_rect, screen_rect, theme, power_pulse, disk_active, lappy_subject="strongbad_email.exe"):
    """
    Faithful to 13_lappy_email119_read.png & 14_lappy_email174_newpaper.png from the YouTube marathon:
    - Outer teal-blue lid edge around the wide clamshell
    - Putty / olive-tan clamshell lid with horizontal top ridge bar
    - Wide 4-way mitered inward bevels around the LCD screen
    - Lower-left glowing green LED + bold white 'Lappy 486' badge with dark outline
    - Bottom laptop keyboard deck with center hinge latch and '///////' diagonal cooling vents
    - Inside the Lappy 486 LCD screen:
      - Top blue gradient 'subject:' header bar with white underline
      - Bottom white divider line and '[R]eply  [F]orward  [D]elete' action bar
    """
    cx, cy, cw, ch = comp_rect
    sx, sy, sw, sh = screen_rect

    deck_h = int(ch * 0.062)
    lid_h = ch - deck_h
    lid_bot = cy + lid_h

    # 1. Outer teal-blue lid rim (#0e4973)
    rounded_rect(cr, cx - 5, cy - 4, cw + 10, lid_h + 6, 8)
    cr.set_source_rgb(0.05, 0.28, 0.45)
    cr.fill_preserve()
    cr.set_source_rgb(0.03, 0.14, 0.24)
    cr.set_line_width(2.0)
    cr.stroke()

    # 2. Main Olive-Tan Clamshell Lid (#bbbe9f)
    rounded_rect(cr, cx, cy, cw, lid_h, 4)
    cr.set_source_rgb(0.73, 0.74, 0.62)
    cr.fill_preserve()
    cr.set_source_rgb(0.35, 0.36, 0.28)
    cr.set_line_width(2.0)
    cr.stroke()

    # Top horizontal ridge bar across the very top of the Lappy lid
    ridge_h = max(10.0, lid_h * 0.026)
    cr.rectangle(cx + 2, cy + 2, cw - 4, ridge_h)
    cr.set_source_rgb(0.76, 0.78, 0.66)
    cr.fill()
    cr.move_to(cx + 2, cy + 2 + ridge_h)
    cr.line_to(cx + cw - 2, cy + 2 + ridge_h)
    cr.set_source_rgb(0.58, 0.60, 0.46)
    cr.set_line_width(2.0)
    cr.stroke()

    # 3. Wide 4-Way Mitered Inward Bevel Frame
    bx = cx + int(cw * 0.016)
    by = cy + int(ridge_h + 4)
    bw = cw - int(cw * 0.032)
    bh = int((sy + sh) - by + lid_h * 0.082)

    # Top bevel trapezoid (darker olive-tan #a5a67b)
    cr.move_to(bx, by)
    cr.line_to(bx + bw, by)
    cr.line_to(sx + sw, sy)
    cr.line_to(sx, sy)
    cr.close_path()
    cr.set_source_rgb(0.65, 0.65, 0.48)
    cr.fill()

    # Left bevel trapezoid (medium-light olive-tan #b3b391)
    cr.move_to(bx, by)
    cr.line_to(sx, sy)
    cr.line_to(sx, sy + sh)
    cr.line_to(bx, by + bh)
    cr.close_path()
    cr.set_source_rgb(0.70, 0.70, 0.57)
    cr.fill()

    # Right bevel trapezoid (medium olive-tan #aaab84)
    cr.move_to(bx + bw, by)
    cr.line_to(bx + bw, by + bh)
    cr.line_to(sx + sw, sy + sh)
    cr.line_to(sx + sw, sy)
    cr.close_path()
    cr.set_source_rgb(0.67, 0.67, 0.52)
    cr.fill()

    # Bottom bevel trapezoid (lighter olive-tan #b8b896)
    cr.move_to(bx, by + bh)
    cr.line_to(sx, sy + sh)
    cr.line_to(sx + sw, sy + sh)
    cr.line_to(bx + bw, by + bh)
    cr.close_path()
    cr.set_source_rgb(0.72, 0.72, 0.59)
    cr.fill()

    # Miter seam lines at the 4 corners
    cr.set_source_rgba(0.42, 0.43, 0.32, 0.65)
    cr.set_line_width(1.6)
    cr.move_to(bx, by); cr.line_to(sx, sy)
    cr.move_to(bx + bw, by); cr.line_to(sx + sw, sy)
    cr.move_to(bx, by + bh); cr.line_to(sx, sy + sh)
    cr.move_to(bx + bw, by + bh); cr.line_to(sx + sw, sy + sh)
    cr.stroke()

    # 4. Black LCD Screen & Authentic Lappy Email Client Bars
    cr.rectangle(sx - 2, sy - 2, sw + 4, sh + 4)
    cr.set_source_rgb(0.0, 0.0, 0.0)
    cr.fill()

    # 4a. Top Blue Gradient Subject Header Bar inside the Lappy screen (13_lappy_email119_read.png)
    subj_h = max(24, int(sh * 0.088))
    subj_grad = cairo.LinearGradient(sx, sy, sx, sy + subj_h)
    subj_grad.add_color_stop_rgb(0.0, 0.30, 0.27, 0.72)  # #4d45b8
    subj_grad.add_color_stop_rgb(0.5, 0.45, 0.46, 0.78)  # #7375c7
    subj_grad.add_color_stop_rgb(1.0, 0.28, 0.25, 0.70)  # #4740b3
    cr.rectangle(sx + 2, sy + 2, sw - 4, subj_h)
    cr.set_source(subj_grad)
    cr.fill()

    # Subject text
    cr.select_font_face("Monospace", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(max(12.0, subj_h * 0.62))
    cr.set_source_rgb(0.95, 0.96, 1.0)
    cr.move_to(sx + 10, sy + subj_h * 0.76)
    cr.show_text(f"subject: {lappy_subject}")

    # White horizontal separator line under the blue subject bar
    sep_top_y = sy + subj_h + 5
    cr.move_to(sx + 2, sep_top_y)
    cr.line_to(sx + sw - 2, sep_top_y)
    cr.set_source_rgb(0.88, 0.88, 0.88)
    cr.set_line_width(2.0)
    cr.stroke()

    # 4b. Bottom '[R]eply   [F]orward   [D]elete' Action Bar inside the Lappy screen
    act_h = max(26, int(sh * 0.098))
    sep_bot_y = sy + sh - act_h
    cr.move_to(sx + 2, sep_bot_y)
    cr.line_to(sx + sw - 2, sep_bot_y)
    cr.set_source_rgb(0.88, 0.88, 0.88)
    cr.set_line_width(2.0)
    cr.stroke()

    act_font_sz = max(11.0, act_h * 0.46)
    cr.select_font_face("Monospace", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    cr.set_font_size(act_font_sz)

    actions = [("R", "eply"), ("F", "orward"), ("D", "elete")]
    cur_ax = sx + 6
    text_ay = sep_bot_y + act_h * 0.72
    box_h = act_h * 0.66
    box_y = sep_bot_y + (act_h - box_h) * 0.55

    for first_ch, rest_str in actions:
        ch_ext = cr.text_extents(first_ch)
        box_w = max(11.0, ch_ext.width + 4.0)
        # Blue highlight box behind first letter
        cr.rectangle(cur_ax, box_y, box_w, box_h)
        cr.set_source_rgb(0.20, 0.16, 0.72)  # #3329b8
        cr.fill()
        # First letter in white
        cr.set_source_rgb(0.96, 0.96, 1.0)
        cr.move_to(cur_ax + 2.0, text_ay)
        cr.show_text(first_ch)
        # Rest of label in white
        cr.move_to(cur_ax + box_w + 1.0, text_ay)
        cr.show_text(rest_str)
        rest_ext = cr.text_extents(rest_str)
        cur_ax += box_w + rest_ext.x_advance + 10.0

    # 5. Lower-Left Green Power LED & Bold White 'Lappy 486' Badge
    badge_strip_top = by + bh
    badge_strip_h = max(24.0, lid_bot - badge_strip_top)
    led_x = cx + cw * 0.042
    led_y = badge_strip_top + badge_strip_h * 0.45
    led_r = max(5.5, badge_strip_h * 0.22)

    pulse = 0.85 + 0.15 * math.sin(power_pulse)
    cr.new_sub_path()
    cr.arc(led_x, led_y, led_r, 0, 2 * math.pi)
    cr.set_source_rgb(0.08, 0.85 * pulse, 0.12)
    cr.fill_preserve()
    cr.set_source_rgb(0.12, 0.42, 0.12)
    cr.set_line_width(1.4)
    cr.stroke()

    # White specular dot on LED
    cr.new_sub_path()
    cr.arc(led_x - led_r * 0.28, led_y - led_r * 0.28, led_r * 0.28, 0, 2 * math.pi)
    cr.set_source_rgb(0.95, 1.0, 0.95)
    cr.fill()

    # 'Lappy 486' text in bold white with dark outline/shadow
    lbl_x = led_x + led_r + 12.0
    lbl_y = led_y + led_r * 0.75
    cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    cr.set_font_size(max(13.0, badge_strip_h * 0.48))
    cr.move_to(lbl_x, lbl_y)
    cr.text_path("Lappy 486")
    cr.set_source_rgb(0.32, 0.33, 0.25)
    cr.set_line_width(3.2)
    cr.stroke_preserve()
    cr.set_source_rgb(0.96, 0.96, 0.94)
    cr.fill()

    # 6. Bottom Laptop Base Deck, Hinge Block, and '///////' Cooling Vents
    deck_y = lid_bot
    cr.rectangle(cx - 2, deck_y, cw + 4, deck_h)
    cr.set_source_rgb(0.68, 0.69, 0.56)
    cr.fill_preserve()
    cr.set_source_rgb(0.38, 0.39, 0.30)
    cr.set_line_width(2.0)
    cr.stroke()

    # Horizontal seam across deck
    seam_y = deck_y + deck_h * 0.48
    cr.move_to(cx - 2, seam_y)
    cr.line_to(cx + cw + 2, seam_y)
    cr.set_source_rgb(0.52, 0.53, 0.41)
    cr.set_line_width(2.0)
    cr.stroke()

    # Center-left hinge block (from 13_lappy_email119_read.png: x=0.225W to 0.335W)
    hinge_x = cx + cw * 0.215
    hinge_w = cw * 0.095
    cr.rectangle(hinge_x, deck_y, hinge_w, seam_y - deck_y)
    cr.set_source_rgb(0.62, 0.63, 0.48)
    cr.fill_preserve()
    cr.set_source_rgb(0.42, 0.43, 0.32)
    cr.set_line_width(1.8)
    cr.stroke()

    # 7 diagonal cooling vent slits '///////' on bottom-left of deck
    cr.set_source_rgb(0.50, 0.51, 0.40)
    cr.set_line_width(2.2)
    vent_start_x = cx + cw * 0.015
    for i in range(8):
        vx = vent_start_x + i * (cw * 0.013)
        cr.move_to(vx, deck_y + deck_h - 2)
        cr.line_to(vx + 8, seam_y + 3)
    cr.stroke()


# =====================================================================
# CRT SCREEN REFLECTION OF STRONG BAD'S FACE
# =====================================================================
def draw_face_reflection(cr, screen_rect, width, height, theme, anim_state, reflection_opacity=0.22):
    """
    Draw the video-faithful CRT glass reflection of Strong Bad's face.
    Uses additive SCREEN blending (`cairo.OPERATOR_SCREEN`) so the terminal background
    remains 100% solid opaque black and bright terminal text is never darkened or washed out.
    """
    if reflection_opacity <= 0.01:
        return
    sx, sy, sw, sh = screen_rect
    head_bob = anim_state.get("head_bob", 0.0)
    head_yaw = anim_state.get("head_yaw", 0.0)
    eye_squint = anim_state.get("eye_squint", 0.0)

    # In the YouTube video, the reflection spans almost the full height of the black screen
    fx = sx + sw * 0.505 + head_yaw * 8.0
    fy = sy + sh * 0.535 - head_bob * 0.5
    ry = sh * 0.465
    rx = ry * 0.92

    cr.save()
    rounded_rect(cr, sx, sy, sw, sh, 4)
    cr.clip()

    # Render reflection into an intermediate group so internal shapes don't double-blend
    cr.push_group()
    # Fill group background with opaque black so OPERATOR_SCREEN only adds the face reflection
    cr.set_source_rgb(0.0, 0.0, 0.0)
    cr.paint()
    cr.translate(fx, fy)

    # 1. Outer Crimson Head Oval (#420505)
    cr.save()
    cr.scale(rx, ry)
    cr.arc(0, 0, 1.0, 0, 2 * math.pi)
    cr.restore()
    cr.set_source_rgb(0.28, 0.02, 0.02)
    cr.fill_preserve()

    # Clip all internal mask features to the head oval
    cr.save()
    cr.clip()

    # Slightly brighter crimson forehead dome at the top
    cr.save()
    cr.scale(rx * 0.86, ry * 0.78)
    cr.arc(0, -0.18, 1.0, 0, 2 * math.pi)
    cr.restore()
    cr.set_source_rgb(0.36, 0.03, 0.03)
    cr.fill()

    # 2. Large Black Mask Cheek/Eye Area (#0e1114)
    cr.move_to(-rx * 0.90, -ry * 0.05)
    cr.curve_to(-rx * 0.92, -ry * 0.58, -rx * 0.45, -ry * 0.72, 0, -ry * 0.40)
    cr.curve_to(rx * 0.45, -ry * 0.72, rx * 0.92, -ry * 0.58, rx * 0.90, -ry * 0.05)
    cr.curve_to(rx * 0.88, ry * 0.48, rx * 0.52, ry * 0.78, 0, ry * 0.42)
    cr.curve_to(-rx * 0.52, ry * 0.78, -rx * 0.88, ry * 0.48, -rx * 0.90, -ry * 0.05)
    cr.close_path()
    cr.set_source_rgb(0.05, 0.06, 0.07)
    cr.fill()

    # Subtle grey inner contour highlight along the lower-outer edges of the black mask (seen in 06_compy_email41_debut.png)
    cr.set_source_rgb(0.18, 0.20, 0.22)
    cr.set_line_width(max(2.0, rx * 0.022))
    # Left cheek contour arc
    cr.move_to(-rx * 0.86, ry * 0.05)
    cr.curve_to(-rx * 0.78, ry * 0.42, -rx * 0.55, ry * 0.62, -rx * 0.36, ry * 0.68)
    cr.stroke()
    # Right cheek contour arc
    cr.move_to(rx * 0.86, ry * 0.05)
    cr.curve_to(rx * 0.78, ry * 0.42, rx * 0.55, ry * 0.62, rx * 0.36, ry * 0.68)
    cr.stroke()

    # 3. Dark Red Muzzle / Chin Dome (#3b0404) below the eyes
    cr.save()
    cr.translate(0, ry * 0.56)
    cr.scale(rx * 0.44, ry * 0.44)
    cr.arc(0, 0, 1.0, 0, 2 * math.pi)
    cr.restore()
    cr.set_source_rgb(0.32, 0.02, 0.02)
    cr.fill()

    # 4. Muted Grey-Pink Rectangular Mouth Opening (visible in 16_tandy_email1_paper.png)
    mouth_w = rx * 0.50
    mouth_h = ry * 0.30
    cr.move_to(-mouth_w * 0.48, ry * 0.46)
    cr.curve_to(-mouth_w * 0.15, ry * 0.43, mouth_w * 0.15, ry * 0.43, mouth_w * 0.48, ry * 0.46)
    cr.line_to(mouth_w * 0.50, ry * 0.46 + mouth_h)
    cr.curve_to(mouth_w * 0.15, ry * 0.42 + mouth_h, -mouth_w * 0.15, ry * 0.42 + mouth_h, -mouth_w * 0.50, ry * 0.46 + mouth_h)
    cr.close_path()
    cr.set_source_rgb(0.34, 0.26, 0.26)
    cr.fill()

    # 5. Glowing Green Eyes tucked under the Silver V-Horns
    for side in (-1, 1):
        ex = side * rx * 0.31
        ey = -ry * 0.13
        erx = rx * 0.23
        ery = ry * 0.18

        cr.save()
        cr.save()
        cr.translate(ex, ey)
        cr.rotate(side * 0.26)
        cr.scale(erx, ery)
        cr.new_sub_path()
        cr.arc(0, 0, 1.0, 0, 2 * math.pi)
        cr.restore()
        cr.clip_preserve()

        # Radial green phosphor eye glow
        eye_grad = cairo.RadialGradient(ex, ey, erx * 0.1, ex, ey, erx)
        eye_grad.add_color_stop_rgb(0.0, 0.14, 0.50, 0.14)
        eye_grad.add_color_stop_rgb(0.7, 0.08, 0.34, 0.09)
        eye_grad.add_color_stop_rgb(1.0, 0.04, 0.21, 0.05)
        cr.set_source(eye_grad)
        cr.fill()

        # Two circular light-green specular catchlight dots in the upper-outer part of each eye
        dot1_x = ex + (erx * 0.42 if side == 1 else -erx * 0.48)
        dot1_y = ey - ery * 0.22
        dot2_x = dot1_x + (erx * 0.26 if side == 1 else erx * 0.26)
        dot2_y = dot1_y - ery * 0.26

        cr.new_sub_path()
        cr.arc(dot1_x, dot1_y, erx * 0.17, 0, 2 * math.pi)
        cr.set_source_rgb(0.32, 0.58, 0.32)
        cr.fill()

        cr.new_sub_path()
        cr.arc(dot2_x, dot2_y, erx * 0.10, 0, 2 * math.pi)
        cr.set_source_rgb(0.36, 0.62, 0.36)
        cr.fill()

        # Animated expression / squint eyelid (clipped cleanly to the eye oval)
        if eye_squint > 0.05:
            cr.save()
            cr.translate(ex, ey)
            cr.rotate(side * 0.26)
            cr.rectangle(-erx * 1.2, ery * (1.0 - eye_squint * 1.3), erx * 2.4, ery * 1.5)
            cr.set_source_rgb(0.04, 0.05, 0.06)
            cr.fill()
            cr.restore()
        cr.restore()

    # 6. Continuous Gull-Wing Silver V-Horn Brow Piece
    # Starts at sharp bottom point (0, ry * 0.16), sweeps up and outward to horn tips at (-rx*0.56, -ry*0.72) and (rx*0.56, -ry*0.72)
    cr.move_to(0, ry * 0.16)
    # Left outer edge curving up and outward over the left eye to the left horn tip
    cr.curve_to(-rx * 0.22, -ry * 0.12, -rx * 0.62, -ry * 0.30, -rx * 0.56, -ry * 0.72)
    # Left inner edge curving down to meet the blue shield
    cr.curve_to(-rx * 0.40, -ry * 0.44, -rx * 0.26, -ry * 0.22, 0, -ry * 0.10)
    # Right inner edge curving up to right horn tip
    cr.curve_to(rx * 0.26, -ry * 0.22, rx * 0.40, -ry * 0.44, rx * 0.56, -ry * 0.72)
    # Right outer edge curving down to center bottom vertex
    cr.curve_to(rx * 0.62, -ry * 0.30, rx * 0.22, -ry * 0.12, 0, ry * 0.16)
    cr.close_path()

    cr.set_source_rgb(0.36, 0.38, 0.40)  # #5c6166 silver-grey
    cr.fill_preserve()
    cr.set_source_rgb(0.18, 0.20, 0.22)
    cr.set_line_width(max(2.0, rx * 0.018))
    cr.stroke()

    # Darker inner bevel shading along the bottom V of the silver horns
    cr.move_to(0, ry * 0.13)
    cr.curve_to(-rx * 0.18, -ry * 0.10, -rx * 0.48, -ry * 0.26, -rx * 0.50, -ry * 0.56)
    cr.curve_to(-rx * 0.36, -ry * 0.32, -rx * 0.18, -ry * 0.12, 0, ry * 0.03)
    cr.curve_to(rx * 0.18, -ry * 0.12, rx * 0.36, -ry * 0.32, rx * 0.50, -ry * 0.56)
    cr.curve_to(rx * 0.48, -ry * 0.26, rx * 0.18, -ry * 0.10, 0, ry * 0.13)
    cr.close_path()
    cr.set_source_rgb(0.28, 0.30, 0.32)
    cr.fill()

    # 7. Teal-Blue Forehead Shield nestled inside the silver V
    sh_top_y = -ry * 0.33
    sh_bot_y = ry * 0.03
    sh_w = rx * 0.28

    cr.move_to(0, sh_bot_y)
    cr.curve_to(-sh_w * 0.55, -ry * 0.12, -sh_w * 0.95, -ry * 0.24, -sh_w, sh_top_y)
    cr.curve_to(-sh_w * 0.45, sh_top_y - ry * 0.08, sh_w * 0.45, sh_top_y - ry * 0.08, sh_w, sh_top_y)
    cr.curve_to(sh_w * 0.95, -ry * 0.24, sh_w * 0.55, -ry * 0.12, 0, sh_bot_y)
    cr.close_path()

    cr.set_source_rgb(0.14, 0.30, 0.38)  # #244d61
    cr.fill_preserve()
    cr.set_source_rgb(0.10, 0.22, 0.28)
    cr.set_line_width(max(2.0, rx * 0.018))
    cr.stroke()

    # Upper-left highlight band inside the blue shield (seen in 06_compy_email41_debut.png)
    cr.move_to(-sh_w * 0.82, sh_top_y + ry * 0.02)
    cr.curve_to(-sh_w * 0.35, sh_top_y - ry * 0.05, sh_w * 0.35, sh_top_y - ry * 0.05, sh_w * 0.82, sh_top_y + ry * 0.02)
    cr.set_source_rgb(0.19, 0.38, 0.47)
    cr.set_line_width(max(3.0, rx * 0.028))
    cr.stroke()

    cr.restore()  # Remove head oval clip

    # Composite the reflection onto the CRT glass using OPERATOR_SCREEN so terminal text stays 100% bright
    # and the black screen stays 100% opaque
    cr.pop_group_to_source()
    cr.set_operator(cairo.OPERATOR_SCREEN)
    cr.paint_with_alpha(reflection_opacity)
    cr.restore()


# =====================================================================
# CRT SCANLINES & GLASS CORNER GLARE
# =====================================================================
def draw_crt_scanlines(cr, screen_rect, theme):
    """
    Draw the soft upper-left CRT glass corner glare and model-specific scanlines
    faithful to 04_tandy_email20_deleted.png and 06_compy_email41_debut.png.
    """
    sx, sy, sw, sh = screen_rect
    model = theme.get("model_style", "compy386")

    cr.save()
    rounded_rect(cr, sx, sy, sw, sh, 4)
    cr.clip()

    # 1. Soft Top-Left CRT Corner Glare (only on CRT monitors: Tandy 400 & Compy 386)
    if model in ("tandy400", "compy386"):
        glare_r = min(sw * 0.18, sh * 0.24)
        gx = sx + glare_r * 0.28
        gy = sy + glare_r * 0.28
        glare_grad = cairo.RadialGradient(gx, gy, glare_r * 0.05, gx, gy, glare_r)
        glare_grad.add_color_stop_rgba(0.0, 0.90, 0.90, 0.90, 0.48)
        glare_grad.add_color_stop_rgba(0.45, 0.65, 0.65, 0.65, 0.24)
        glare_grad.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
        cr.rectangle(sx, sy, glare_r * 1.4, glare_r * 1.4)
        cr.set_source(glare_grad)
        cr.fill()

    # 2. Tandy 400 Tilted Green Raster Scanlines (4 lines sloping up from left to right)
    if model == "tandy400":
        cr.set_line_width(2.4)
        cr.set_source_rgba(0.14, 0.34, 0.09, 0.55)
        y_fracs = (0.25, 0.49, 0.72, 0.96)
        slope = sh * 0.12
        for yf in y_fracs:
            ly = sy + sh * yf
            cr.move_to(sx, ly)
            cr.line_to(sx + sw, ly - slope)
        cr.stroke()

    cr.restore()


# =====================================================================
# AUTHENTIC VIDEO SCREEN OVERLAYS (DELETED!! / VIRUS / THE PAPER)
# =====================================================================
def draw_screen_alert_overlay(cr, screen_rect, theme, alert_state):
    """
    Draw full-screen CRT flash overlays matching the YouTube video:
    - 'DELETED!!' on Tandy 400 (22_del_c.png): solid phosphor green #0c8212 screen with giant black blocky pixel text.
    - 'DELETED!!' / 'BALEETED!' on Compy/Lappy (26_compy_del3.png): solid royal blue #113f7c screen with white pixel text.
    - 'FLAGRANT SYSTEM ERROR' (11_compy_email118_virus.png): solid blue #3b4fa0 screen with white DOS text.
    """
    if not alert_state or alert_state.get("alpha", 0.0) <= 0.02:
        return

    sx, sy, sw, sh = screen_rect
    alpha = min(1.0, alert_state.get("alpha", 1.0))
    kind = alert_state.get("kind", "deleted")
    title = alert_state.get("title", "DELETED!!")
    sub = alert_state.get("subtitle", "")
    model = theme.get("model_style", "compy386")

    cr.save()
    rounded_rect(cr, sx, sy, sw, sh, 4)
    cr.clip()

    if kind == "virus":
        bg_rgb = (0.23, 0.31, 0.63)  # #3b4fa0 from 11_compy_email118_virus.png
        fg_rgb = (0.94, 0.95, 1.0)
    elif kind == "asplode":
        bg_rgb = (0.06, 0.32, 0.06)
        fg_rgb = (0.45, 1.0, 0.45)
    elif model == "tandy400":
        bg_rgb = (0.05, 0.51, 0.07)  # #0c8212 from 22_del_c.png
        fg_rgb = (0.0, 0.0, 0.0)     # Black blocky text
    else:
        bg_rgb = (0.07, 0.25, 0.49)  # #113f7c from 26_compy_del3.png
        fg_rgb = (0.95, 0.96, 1.0)   # Crisp white blocky text

    cr.set_source_rgba(bg_rgb[0], bg_rgb[1], bg_rgb[2], alpha * 0.80)
    cr.paint()

    cr.select_font_face("Monospace", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    if kind == "virus":
        f_sz = max(18.0, sw * 0.042)
        cr.set_font_size(f_sz)
        lines = [
            "FLAGRANT SYSTEM ERROR",
            "",
            "Computer over.",
            "Virus = Very Yes.",
        ]
        start_y = sy + sh * 0.38
        for idx, line in enumerate(lines):
            ext = cr.text_extents(line)
            lx = sx + (sw - ext.width) * 0.5
            ly = start_y + idx * (f_sz * 1.25)
            cr.set_source_rgba(fg_rgb[0], fg_rgb[1], fg_rgb[2], alpha)
            cr.move_to(lx, ly)
            cr.show_text(line)
    else:
        f_sz = max(36.0, sw * 0.105)
        cr.set_font_size(f_sz)
        ext = cr.text_extents(title)
        tx = sx + (sw - ext.width) * 0.5
        ty = sy + sh * 0.48
        # Slight pixel block shadow
        if fg_rgb[0] > 0.5:
            cr.set_source_rgba(0.0, 0.0, 0.0, alpha * 0.45)
            cr.move_to(tx + 3, ty + 3)
            cr.show_text(title)
        cr.set_source_rgba(fg_rgb[0], fg_rgb[1], fg_rgb[2], alpha)
        cr.move_to(tx, ty)
        cr.show_text(title)

        if sub:
            sub_sz = max(14.0, sw * 0.032)
            cr.set_font_size(sub_sz)
            sext = cr.text_extents(sub)
            cr.move_to(sx + (sw - sext.width) * 0.5, ty + f_sz * 0.75)
            cr.show_text(sub)

    cr.restore()


def draw_the_paper_overlay(cr, comp_rect, screen_rect, width, height, theme, paper_state):
    """
    Draw 'The Paper' (tractor-feed dot-matrix paper on Tandy 400 & Compy 386, from 16_tandy_email1_paper.png
    and 19_compy_email41_paper.png) or 'New Paper' (inkjet sheet on Lappy 486, from 14_lappy_email174_newpaper.png)
    feeding down from the top of the monitor!
    """
    if not paper_state or paper_state.get("progress", 0.0) <= 0.01:
        return

    prog = min(1.0, paper_state.get("progress", 0.0))
    text = paper_state.get("text", ">>The End<<")
    subtext = paper_state.get("subtext", "Click here to e-mail strong bad: strongbad@homestarrunner.com")
    model = theme.get("model_style", "compy386")

    paper_max_h = height * 0.215
    ph = paper_max_h * prog
    px = width * 0.038
    pw = width * 0.924
    py = 0.0

    cr.save()

    if model == "lappy486":
        # NEW PAPER (from 14_lappy_email174_newpaper.png)
        # Drop shadow onto monitor
        cr.rectangle(px + 4, py, pw, ph + 5)
        cr.set_source_rgba(0.0, 0.0, 0.0, 0.35)
        cr.fill()

        # Sleek white/silver paper body
        np_grad = cairo.LinearGradient(px, py, px + pw, py + ph)
        np_grad.add_color_stop_rgb(0.0, 0.95, 0.96, 0.95)
        np_grad.add_color_stop_rgb(0.75, 0.91, 0.92, 0.91)
        np_grad.add_color_stop_rgb(1.0, 0.83, 0.84, 0.83)
        cr.rectangle(px, py, pw, ph)
        cr.set_source(np_grad)
        cr.fill_preserve()
        cr.set_source_rgb(0.60, 0.62, 0.60)
        cr.set_line_width(1.8)
        cr.stroke()

        if prog > 0.45:
            # Left 3D stack of '@' paper icon
            icon_x = px + pw * 0.03
            icon_y = py + ph * 0.18
            icon_w = pw * 0.085
            icon_h = ph * 0.65
            cr.move_to(icon_x + 8, icon_y)
            cr.line_to(icon_x + icon_w, icon_y + 4)
            cr.line_to(icon_x + icon_w - 6, icon_y + icon_h)
            cr.line_to(icon_x, icon_y + icon_h - 4)
            cr.close_path()
            cr.set_source_rgb(0.86, 0.84, 0.75)
            cr.fill_preserve()
            cr.set_source_rgb(0.65, 0.63, 0.55)
            cr.set_line_width(1.2)
            cr.stroke()

            cr.select_font_face("Sans", cairo.FONT_SLANT_ITALIC, cairo.FONT_WEIGHT_BOLD)
            cr.set_font_size(max(12.0, icon_h * 0.42))
            cr.set_source_rgb(0.25, 0.25, 0.25)
            cr.move_to(icon_x + icon_w * 0.28, icon_y + icon_h * 0.55)
            cr.show_text("@")

            # Right Strong Bad seal envelope icon
            seal_cx = px + pw * 0.91
            seal_cy = py + ph * 0.42
            seal_r = min(pw * 0.042, ph * 0.34)
            cr.arc(seal_cx, seal_cy, seal_r, 0, 2 * math.pi)
            cr.set_source_rgb(0.68, 0.16, 0.16)
            cr.fill()
            # Tiny silver V & blue shield inside seal
            cr.move_to(seal_cx, seal_cy + seal_r * 0.4)
            cr.line_to(seal_cx - seal_r * 0.6, seal_cy - seal_r * 0.4)
            cr.line_to(seal_cx + seal_r * 0.6, seal_cy - seal_r * 0.4)
            cr.close_path()
            cr.set_source_rgb(0.55, 0.78, 0.85)
            cr.fill()

            # Center 'the end' text in dark teal dot-matrix style
            cr.select_font_face("Monospace", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            f_sz = max(20.0, ph * 0.38)
            cr.set_font_size(f_sz)
            lbl = "the end"
            ext = cr.text_extents(lbl)
            cr.set_source_rgb(0.26, 0.38, 0.36)
            cr.move_to(px + (pw - ext.width) * 0.5, py + ph * 0.60)
            cr.show_text(lbl)

    else:
        # CLASSIC THE PAPER (Tractor-feed continuous form dot-matrix paper from 16_tandy_email1_paper.png & 19_compy_email41_paper.png)
        skew = pw * 0.012
        # Drop shadow onto monitor bezel
        cr.move_to(px + skew, py)
        cr.line_to(px + pw + skew, py)
        cr.line_to(px + pw, py + ph + 5)
        cr.line_to(px, py + ph + 5)
        cr.close_path()
        cr.set_source_rgba(0.0, 0.0, 0.0, 0.35)
        cr.fill()

        # Main tractor-feed paper sheet (#dce2da with subtle horizontal pale-white bands)
        cr.move_to(px + skew, py)
        cr.line_to(px + pw + skew, py)
        cr.line_to(px + pw, py + ph)
        cr.line_to(px, py + ph)
        cr.close_path()
        cr.set_source_rgb(0.85, 0.88, 0.84)  # #d9e0d6
        cr.fill_preserve()

        cr.save()
        cr.clip()

        # Horizontal green-bar computer paper stripes
        stripe_h = paper_max_h * 0.24
        for idx in range(4):
            if idx % 2 == 1:
                sy_band = py + idx * stripe_h
                cr.rectangle(px - 10, sy_band, pw + 30, stripe_h)
                cr.set_source_rgb(0.92, 0.94, 0.92)  # #ebf0eb
                cr.fill()

        # Left and right vertical dashed perforation lines
        perf_margin = pw * 0.055
        cr.set_source_rgb(0.55, 0.58, 0.55)
        cr.set_line_width(1.6)
        cr.set_dash([5.0, 5.0])
        for side_x in (px + perf_margin, px + pw - perf_margin):
            cr.move_to(side_x + skew, py)
            cr.line_to(side_x, py + ph)
        cr.stroke()
        cr.set_dash([])

        # 3 Tractor-feed sprocket holes on left and right margins
        hole_r = min(8.5, paper_max_h * 0.075)
        for row_idx in range(3):
            hy = py + (row_idx + 0.5) * (paper_max_h / 3.0)
            if hy - hole_r > py + ph:
                continue
            row_skew = skew * (1.0 - hy / max(1.0, paper_max_h))
            for hx in (px + perf_margin * 0.48 + row_skew, px + pw - perf_margin * 0.48 + row_skew):
                # Dark hole interior
                cr.arc(hx, hy, hole_r, 0, 2 * math.pi)
                cr.set_source_rgb(0.18, 0.22, 0.20)
                cr.fill()
                # Light paper thickness crescent on right side of hole
                cr.arc(hx + 2.0, hy, hole_r * 0.85, -math.pi * 0.45, math.pi * 0.45)
                cr.set_source_rgb(0.75, 0.78, 0.75)
                cr.set_line_width(2.2)
                cr.stroke()

        # Dot-matrix text across center of The Paper ('>>The End<<')
        if prog > 0.35:
            cr.select_font_face("Monospace", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            f_sz = max(22.0, paper_max_h * 0.30)
            cr.set_font_size(f_sz)
            ext = cr.text_extents(text)
            tx = px + (pw - ext.width) * 0.5
            ty = py + ph * 0.58
            cr.set_source_rgb(0.38, 0.40, 0.38)
            cr.move_to(tx, ty)
            cr.show_text(text)

            if subtext and prog > 0.75:
                sub_sz = max(10.0, paper_max_h * 0.11)
                cr.set_font_size(sub_sz)
                sext = cr.text_extents(subtext)
                cr.set_source_rgb(0.45, 0.48, 0.45)
                cr.move_to(px + (pw - sext.width) * 0.5, py + ph * 0.86)
                cr.show_text(subtext)

        cr.restore()

    cr.restore()


# =====================================================================
# STRONG BAD FOREGROUND (Video-Faithful Over-The-Shoulder Head Dome)
# =====================================================================
def draw_strong_bad_foreground(cr, width, height, anim_state, opacity=1.0, theme=None, scale=1.0):
    """
    Draw Strong Bad's head in the lower-right foreground, tucked farther down and right
    so it preserves the cartoon over-the-shoulder look without obscuring the terminal window:
    - Positioned in the bottom-right corner (`cx = 0.885W`, `cy = 1.055 * scene_h`)
    - Features the authentic two-tone cartoon shading:
      - Main inner crimson dome (#6b0a0a on Compy/Lappy, #5e0508 on Tandy)
      - Darker outer crimson crescent rim shading (#4f0505 on Compy/Lappy, #450305 on Tandy)
      - Clean bold black cartoon outline (#0a0000)
    - Adjustable via `scale` in Settings (default 1.0) and smoothly supports peek translucency.
    """
    if opacity <= 0.02 or scale <= 0.05:
        return

    footer_h = 22
    scene_h = max(280, height - footer_h)

    head_bob = anim_state.get("head_bob", 0.0)
    head_yaw = anim_state.get("head_yaw", 0.0)
    left_punch = anim_state.get("left_punch", 0.0)
    right_punch = anim_state.get("right_punch", 0.0)

    # Subtle typing vibration from key punches
    punch_bob = (left_punch + right_punch) * 0.18

    # Tucked farther down and to the right so the terminal text area remains clear and unobstructed:
    rx = width * 0.175 * scale
    ry = scene_h * 0.245 * scale
    cx = width * 0.885 + head_yaw * 5.0
    cy = scene_h * 1.055 - head_bob * 0.8 - punch_bob

    model = theme.get("model_style", "compy386") if theme else "compy386"
    if model == "tandy400":
        main_rgb = (0.37, 0.02, 0.03)   # #5e0508
        shade_rgb = (0.27, 0.01, 0.02)  # #450305
    else:
        main_rgb = (0.42, 0.04, 0.04)   # #6b0a0a
        shade_rgb = (0.31, 0.02, 0.02)  # #4f0505

    cr.save()
    # Clip above the bottom Homestar Runner nav bar strip
    cr.rectangle(0, 0, width, scene_h)
    cr.clip()

    if opacity < 0.98:
        cr.push_group()

    # 1. Outer Head Dome Path (tilted slightly right, matching the cartoon)
    cr.save()
    cr.translate(cx, cy)
    cr.rotate(0.06)
    cr.scale(rx, ry)
    cr.arc(0, 0, 1.0, 0, 2 * math.pi)
    cr.restore()

    # Fill entire dome with the darker outer rim shade first
    cr.set_source_rgb(*shade_rgb)
    cr.fill_preserve()

    # 2. Inner Lighter Crimson Dome (shifted slightly down-left to leave the darker crescent rim on top-right)
    cr.save()
    cr.clip_preserve()
    cr.save()
    cr.translate(cx - rx * 0.065, cy + ry * 0.045)
    cr.rotate(0.06)
    cr.scale(rx * 0.955, ry * 0.945)
    cr.arc(0, 0, 1.0, 0, 2 * math.pi)
    cr.restore()
    cr.set_source_rgb(*main_rgb)
    cr.fill()
    cr.restore()

    # 3. Bold Dark Cartoon Outline around Strong Bad's Head Dome
    cr.set_source_rgb(0.08, 0.01, 0.01)
    cr.set_line_width(3.8)
    cr.stroke()

    if opacity < 0.98:
        cr.pop_group_to_source()
        cr.paint_with_alpha(opacity)

    cr.restore()


def draw_resize_grip(cr, comp_rect, width, height, show_backdrop=False):
    """
    Draw a single, clean corner resize hook (L-bracket + 3 diagonal grip ridges `///`)
    flush in the bottom-right corner of the window.
    """
    gx = width - 2
    gy = height - 2

    cr.save()
    # Solid dark corner backing tab flush with the bottom-right corner
    cr.move_to(gx - 24, gy)
    cr.line_to(gx, gy)
    cr.line_to(gx, gy - 24)
    cr.close_path()
    cr.set_source_rgba(0.08, 0.08, 0.08, 0.92)
    cr.fill()

    # Crisp bright outer L-hook bracket right in the corner
    cr.move_to(gx - 18, gy - 1)
    cr.line_to(gx - 1, gy - 1)
    cr.line_to(gx - 1, gy - 18)
    cr.set_source_rgba(0.95, 0.92, 0.78, 0.95)
    cr.set_line_width(2.0)
    cr.stroke()

    # 3 diagonal grip ridges (`///`) inside the corner hook
    for offset in (5, 10, 15):
        cr.move_to(gx - offset - 2, gy - 3)
        cr.line_to(gx - 3, gy - offset - 2)
        cr.set_source_rgba(0.0, 0.0, 0.0, 0.95)
        cr.set_line_width(2.2)
        cr.stroke()

        cr.move_to(gx - offset - 3, gy - 3)
        cr.line_to(gx - 3, gy - offset - 3)
        cr.set_source_rgba(0.92, 0.90, 0.80, 0.95)
        cr.set_line_width(1.4)
        cr.stroke()

    cr.restore()
