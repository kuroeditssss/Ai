#!/usr/bin/env python3
"""
V8.0 Cinematic 2D King Studio Engine (Pure Code-Animated 2D Vector Paper-Cutout)
Adds on top of V7.0:
  - 1-point perspective Japanese street (vanishing-point walls, sidewalks, postbox)
  - Wide 2400px panoramic rainy street for true parallax camera panning
  - Animated sliding glass lattice doors on Goda Store (open_frac 0..1)
  - Volumetric diagonal golden sunbeams + floating dust motes in Tatami Room
  - Golden sunset river with steel railway bridge + animated moving train
  - Long dramatic sunset cast shadows under characters
  - Comic reaction icons ("...", "!", "?", anger vein, sparkles, musical notes)
  - Flying notebook/pencil physics prop for physical shove scenes
"""
import os
import math
import cairo
import numpy as np
from PIL import Image, ImageFilter, ImageDraw, ImageFont

import vector_rig_v7 as vr7

INK = vr7.INK
_rgb = vr7._rgb
_rrect = vr7._rrect
_fill_stroke = vr7._fill_stroke
_add_textured_ground = vr7._add_textured_ground


# ============================================================================
# 1. COMIC REACTION ICONS & PHYSICAL PROPS (2D KING SIGNATURE)
# ============================================================================

def draw_comic_bubble(ctx, x, y, kind="dots", scale=1.0, t=0.0):
    """Draw crisp 2D King comic reaction bubbles ('dots', 'exclaim', 'question', 'anger', 'sparkle', 'music')."""
    pop = 0.92 + 0.08 * math.sin(t * 7.0)
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale * pop, scale * pop)

    if kind in ("dots", "exclaim", "question"):
        # Clean white speech/thought pill with dark outline + little tail
        ctx.arc(0, 0, 32, 0, 2 * math.pi)
        _fill_stroke(ctx, (1.0, 1.0, 1.0), INK, 3.6)
        ctx.move_to(-8, 28); ctx.line_to(0, 42); ctx.line_to(10, 28); ctx.close_path()
        _fill_stroke(ctx, (1.0, 1.0, 1.0), INK, 3.2)

        if kind == "dots":
            for dx in (-13, 0, 13):
                ctx.arc(dx, 0, 4.2, 0, 2 * math.pi)
                ctx.set_source_rgb(*INK); ctx.fill()
        elif kind == "exclaim":
            _rrect(ctx, -4, -17, 8, 21, 3)
            ctx.set_source_rgb(*_rgb("#E02828")); ctx.fill()
            ctx.arc(0, 13, 4.5, 0, 2 * math.pi)
            ctx.set_source_rgb(*_rgb("#E02828")); ctx.fill()
        elif kind == "question":
            ctx.set_source_rgb(*_rgb("#D63031"))
            ctx.set_line_width(5.2)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.arc(0, -7, 9, math.pi * 0.95, math.pi * 2.2)
            ctx.line_to(0, 5)
            ctx.stroke()
            ctx.arc(0, 14, 3.8, 0, 2 * math.pi); ctx.fill()

    elif kind == "anger":
        # Classic anime red anger vein cross (💢)
        ctx.set_source_rgb(*_rgb("#E62E2E"))
        ctx.set_line_width(5.5)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for ang in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
            ctx.save()
            ctx.rotate(ang)
            ctx.move_to(5, 18); ctx.curve_to(7, 7, 7, 7, 18, 5)
            ctx.stroke()
            ctx.restore()

    elif kind == "sparkle":
        # Bright golden 4-point anime sparkle star (✨)
        for sx, sy, sr in [(0, 0, 20), (24, -18, 11), (-20, 16, 9)]:
            ctx.save()
            ctx.translate(sx, sy)
            ctx.move_to(0, -sr)
            ctx.curve_to(sr * 0.22, -sr * 0.22, sr * 0.22, -sr * 0.22, sr, 0)
            ctx.curve_to(sr * 0.22, sr * 0.22, sr * 0.22, sr * 0.22, 0, sr)
            ctx.curve_to(-sr * 0.22, sr * 0.22, -sr * 0.22, sr * 0.22, -sr, 0)
            ctx.curve_to(-sr * 0.22, -sr * 0.22, -sr * 0.22, -sr * 0.22, 0, -sr)
            ctx.close_path()
            _fill_stroke(ctx, _rgb("#FFD84D"), INK, 2.4)
            ctx.restore()

    elif kind == "music":
        # Floating anime musical note (♪)
        ctx.save()
        ctx.rotate(math.sin(t * 5.0) * 0.18)
        ctx.arc(-8, 12, 10, 0, 2 * math.pi)
        _fill_stroke(ctx, _rgb("#FF5E57"), INK, 3.0)
        ctx.set_source_rgb(*INK); ctx.set_line_width(4.5)
        ctx.move_to(1, 12); ctx.line_to(1, -24); ctx.line_to(22, -16); ctx.stroke()
        ctx.restore()

    ctx.restore()


def draw_cast_shadow(ctx, x, y, width=220, length=340, skew_x=-40, alpha=0.28):
    """Long dramatic 2D King sunset cast shadow stretching toward camera."""
    ctx.save()
    grad = cairo.LinearGradient(x, y, x + skew_x, y + length)
    grad.add_color_stop_rgba(0.0, 0.08, 0.06, 0.12, alpha)
    grad.add_color_stop_rgba(1.0, 0.08, 0.06, 0.12, 0.0)
    ctx.set_source(grad)
    ctx.move_to(x - width * 0.42, y)
    ctx.line_to(x + width * 0.42, y)
    ctx.line_to(x + skew_x + width * 0.72, y + length)
    ctx.line_to(x + skew_x - width * 0.72, y + length)
    ctx.close_path()
    ctx.fill()
    ctx.restore()


def draw_impact_starburst(ctx, x, y, radius=68, t=0.0):
    """Comic yellow impact burst when Gian shoves Nobita or laser hits."""
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(t * 2.5)
    pts = 10
    for i in range(pts * 2):
        r = radius if i % 2 == 0 else radius * 0.44
        a = i * math.pi / pts
        px, py = math.cos(a) * r, math.sin(a) * r
        if i == 0:
            ctx.move_to(px, py)
        else:
            ctx.line_to(px, py)
    ctx.close_path()
    _fill_stroke(ctx, _rgb("#FFE14D"), INK, 3.6)
    ctx.restore()


def draw_flying_notebook(ctx, x, y, rot=0.4, scale=1.0):
    """Flying school notebook dropped by scared Nobita."""
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    ctx.scale(scale, scale)
    _rrect(ctx, -34, -44, 68, 88, 6)
    _fill_stroke(ctx, _rgb("#3B82C4"), INK, 3.4)
    _rrect(ctx, -20, -24, 40, 22, 3)
    _fill_stroke(ctx, (0.98, 0.98, 0.96), INK, 2.2)
    ctx.restore()


def draw_volumetric_sunbeam(ctx, x_top, y_top, w_top, x_bot, y_bot, w_bot, t=0.0):
    """Diagonal golden volumetric sunbeam + floating glowing dust motes (exact Bo-Chan 0:33!)."""
    ctx.save()
    grad = cairo.LinearGradient(x_top, y_top, x_bot, y_bot)
    grad.add_color_stop_rgba(0.0, 1.0, 0.95, 0.72, 0.34)
    grad.add_color_stop_rgba(0.6, 1.0, 0.92, 0.65, 0.16)
    grad.add_color_stop_rgba(1.0, 1.0, 0.88, 0.55, 0.0)
    ctx.set_source(grad)
    ctx.move_to(x_top, y_top)
    ctx.line_to(x_top + w_top, y_top)
    ctx.line_to(x_bot + w_bot, y_bot)
    ctx.line_to(x_bot, y_bot)
    ctx.close_path()
    ctx.fill()

    # Floating glowing dust motes inside the beam
    for i in range(18):
        p = (t * 0.08 + i * 0.13) % 1.0
        mx = x_top + (x_bot - x_top) * p + ((i * 73) % 100) * 0.01 * (w_top + (w_bot - w_top) * p)
        my = y_top + (y_bot - y_top) * p + math.sin(t * 1.8 + i) * 14.0
        alpha = math.sin(p * math.pi) * 0.65
        ctx.set_source_rgba(1.0, 0.98, 0.82, alpha)
        ctx.arc(mx, my, 3.5 + (i % 3) * 1.5, 0, 2 * math.pi)
        ctx.fill()
    ctx.restore()


# ============================================================================
# 2. BRAND-NEW V8.0 CINEMATIC BACKGROUNDS (ZERO FLAT REPEATED STAGES!)
# ============================================================================

def build_perspective_street_bg_v8(w=1080, h=1920):
    """1-point perspective Japanese neighborhood alley (exact Bo-Chan 0:00 / Amara 0:05 depth!)."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)

    # Crisp daytime sky
    sky = cairo.LinearGradient(0, 0, 0, 820)
    sky.add_color_stop_rgb(0.0, *_rgb("#59A1E8"))
    sky.add_color_stop_rgb(1.0, *_rgb("#D7EEFF"))
    ctx.set_source(sky); ctx.rectangle(0, 0, w, 820); ctx.fill()

    # Soft clouds
    for cx, cy, rx, ry in [(220, 190, 145, 34), (780, 140, 175, 38)]:
        ctx.save(); ctx.translate(cx, cy); ctx.scale(1.0, ry / rx)
        ctx.set_source_rgba(1, 1, 1, 0.80); ctx.arc(0, 0, rx, 0, 2 * math.pi); ctx.fill(); ctx.restore()

    # Distant city skyline & houses at horizon (y=820)
    for bx, bw, bh, col in [(260, 130, 280, "#C7D8E8"), (410, 150, 340, "#B7CBE0"),
                            (580, 140, 260, "#CDDCEB"), (730, 120, 240, "#B9CDE0")]:
        ctx.rectangle(bx, 820 - bh, bw, bh)
        _fill_stroke(ctx, _rgb(col), _rgb("#7E95AD"), 2.5)
    # Distant cute blue-roof house at vanishing point
    ctx.move_to(445, 725); ctx.line_to(540, 645); ctx.line_to(635, 725); ctx.close_path()
    _fill_stroke(ctx, _rgb("#4B7EC2"), INK, 3.2)
    ctx.rectangle(460, 725, 160, 115)
    _fill_stroke(ctx, _rgb("#F5EFE4"), INK, 3.2)

    # 1-Point Perspective Paved Street converging to (540, 820)
    _add_textured_ground(ctx, w, h, 820, _rgb("#CFD3D8"), _rgb("#AEB4BC"), seed=21)
    # Sidewalk curbs converging to vanishing point
    for side in (-1, 1):
        ctx.move_to(540 + side * 145, 820)
        ctx.line_to(540 + side * 540, h)
        ctx.line_to(540 + side * 540, 820)
        ctx.close_path()
        _fill_stroke(ctx, _rgb("#DFE2E6"), INK, 3.2)

    # Left perspective golden-ochre house wall & fence converging to vanishing point
    ctx.move_to(0, 390); ctx.line_to(355, 680); ctx.line_to(355, 970); ctx.line_to(0, 1340); ctx.close_path()
    _fill_stroke(ctx, _rgb("#E8C466"), INK, 4.0)
    # Left wall horizontal siding lines in perspective
    ctx.set_source_rgba(0.35, 0.25, 0.12, 0.28); ctx.set_line_width(2.5)
    for k in range(1, 5):
        f = k / 5.0
        ctx.move_to(0, 390 + f * 950); ctx.line_to(355, 680 + f * 290); ctx.stroke()
    # Tree peeking above left wall
    ctx.arc(85, 330, 145, 0, 2 * math.pi); _fill_stroke(ctx, _rgb("#5EA34B"), INK, 3.8)

    # Right perspective cream-white house wall & fence converging to vanishing point
    ctx.move_to(w, 420); ctx.line_to(725, 690); ctx.line_to(725, 970); ctx.line_to(w, 1340); ctx.close_path()
    _fill_stroke(ctx, _rgb("#EFE8DA"), INK, 4.0)
    ctx.arc(w - 95, 350, 140, 0, 2 * math.pi); _fill_stroke(ctx, _rgb("#539644"), INK, 3.8)

    # Iconic red Japanese postbox on right sidewalk!
    _rrect(ctx, 845, 945, 58, 92, 8)
    _fill_stroke(ctx, _rgb("#D93838"), INK, 3.4)
    ctx.rectangle(866, 1037, 16, 68); _fill_stroke(ctx, _rgb("#787E88"), INK, 3.0)

    return vr7.blur_cairo_surface(surf, radius=2.2)


def build_panoramic_rain_street_v8(w=2400, h=1920):
    """Wide 2400px panoramic rainy Japanese street for smooth horizontal camera panning!"""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)

    sky = cairo.LinearGradient(0, 0, 0, 960)
    sky.add_color_stop_rgb(0.0, *_rgb("#23283E"))
    sky.add_color_stop_rgb(1.0, *_rgb("#585070"))
    ctx.set_source(sky); ctx.rectangle(0, 0, w, h); ctx.fill()

    # Houses repeating along panoramic street with varied roofs & glowing warm windows
    roofs = ["#C7634E", "#4A5A70", "#5B6D82", "#B56A55", "#48596E", "#635370"]
    for idx in range(6):
        hx = idx * 410 - 20
        hy = 585 + (idx % 2) * 30
        hw, hh = 390, 380
        ctx.move_to(hx - 20, hy + 80); ctx.line_to(hx + hw / 2, hy - 50); ctx.line_to(hx + hw + 20, hy + 80); ctx.close_path()
        _fill_stroke(ctx, _rgb(roofs[idx]), INK, 4.0)
        ctx.rectangle(hx, hy + 80, hw, hh)
        _fill_stroke(ctx, _rgb("#E6DDD0"), INK, 4.0)
        for wx in (hx + 48, hx + hw - 144):
            ctx.rectangle(wx, hy + 135, 96, 106)
            _fill_stroke(ctx, _rgb("#FCE286"), INK, 3.4)
            ctx.set_source_rgb(*INK); ctx.set_line_width(2.8)
            ctx.move_to(wx + 48, hy + 135); ctx.line_to(wx + 48, hy + 241); ctx.stroke()
            ctx.move_to(wx, hy + 188); ctx.line_to(wx + 96, hy + 188); ctx.stroke()

    # Concrete block wall
    ctx.rectangle(0, 960, w, 165)
    _fill_stroke(ctx, _rgb("#686E7D"), INK, 3.6)
    for col in range(0, w, 200):
        ctx.rectangle(col, 948, 26, 178); _fill_stroke(ctx, _rgb("#555B6A"), INK, 3.0)

    # Utility poles + power lines + glowing warm yellow streetlight cones every 650px
    for px in range(180, w, 650):
        ctx.rectangle(px - 12, 390, 24, 780); _fill_stroke(ctx, _rgb("#3F3E4C"), INK, 3.2)
        lx = px + 95
        ctx.set_source_rgb(*_rgb("#353440")); ctx.set_line_width(7.0)
        ctx.move_to(px, 550); ctx.line_to(lx, 570); ctx.stroke()
        # Soft light cone casting down onto wet road
        cone = cairo.LinearGradient(lx, 575, lx, 1280)
        cone.add_color_stop_rgba(0.0, 1.0, 0.90, 0.50, 0.42)
        cone.add_color_stop_rgba(1.0, 1.0, 0.85, 0.40, 0.0)
        ctx.set_source(cone)
        ctx.move_to(lx - 18, 575); ctx.line_to(lx + 18, 575)
        ctx.line_to(lx + 190, 1280); ctx.line_to(lx - 190, 1280); ctx.close_path(); ctx.fill()
        # Bulb glow
        g = cairo.RadialGradient(lx, 576, 6, lx, 576, 82)
        g.add_color_stop_rgba(0.0, 1.0, 0.94, 0.62, 0.95)
        g.add_color_stop_rgba(1.0, 1.0, 0.80, 0.35, 0.0)
        ctx.set_source(g); ctx.arc(lx, 576, 82, 0, 2 * math.pi); ctx.fill()

    # Power lines across entire panorama
    ctx.set_source_rgba(0.10, 0.10, 0.14, 0.55); ctx.set_line_width(3.0)
    for wy in (445, 485):
        ctx.move_to(0, wy); ctx.line_to(w, wy); ctx.stroke()

    # Wet asphalt road + dashed lane stripes
    _add_textured_ground(ctx, w, h, 1125, _rgb("#4F5462"), _rgb("#323642"), seed=58)
    ctx.set_source_rgba(0.92, 0.94, 0.97, 0.60)
    for rx in range(40, w, 240):
        ctx.rectangle(rx, 1245, 130, 14); ctx.fill()

    return vr7.blur_cairo_surface(surf, radius=3.0)


def draw_goda_store_sliding_doors(ctx, w, h, open_frac=0.0):
    """Animated glass lattice sliding doors on Goda Store (slides open smoothly!)."""
    # Left & right sliding doors open outward
    slide = int(open_frac * 290)
    door_w = 340
    for is_right in (False, True):
        gx = (w // 2 - door_w - slide) if not is_right else (w // 2 + slide)
        ctx.save()
        ctx.rectangle(0, 580, w, 740)
        ctx.clip()
        # Wooden door frame + semi-translucent glass panes
        ctx.rectangle(gx, 580, door_w, 740)
        _fill_stroke(ctx, None, _rgb("#4A392B"), 10.0)
        ctx.set_source_rgba(0.45, 0.62, 0.78, 0.52)
        ctx.rectangle(gx + 8, 588, door_w - 16, 724)
        ctx.fill()
        # Glass lattice mullions
        ctx.set_source_rgb(*_rgb("#4A392B")); ctx.set_line_width(6.0)
        for ry in range(690, 1300, 125):
            ctx.move_to(gx, ry); ctx.line_to(gx + door_w, ry); ctx.stroke()
        ctx.move_to(gx + door_w // 2, 580); ctx.line_to(gx + door_w // 2, 1320); ctx.stroke()
        ctx.restore()


def build_sunset_river_train_bg_v8(w=1080, h=1920):
    """Iconic 2D King golden sunset river with steel railway bridge (Amara 0:46 / Bo-Chan 0:49!)."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)

    # Rich warm golden-purple sunset sky
    sky = cairo.LinearGradient(0, 0, 0, 1020)
    sky.add_color_stop_rgb(0.0, *_rgb("#4A4470"))
    sky.add_color_stop_rgb(0.42, *_rgb("#C26F63"))
    sky.add_color_stop_rgb(0.80, *_rgb("#F2A858"))
    sky.add_color_stop_rgb(1.0, *_rgb("#FDE394"))
    ctx.set_source(sky); ctx.rectangle(0, 0, w, 1020); ctx.fill()

    # Glowing setting sun
    g = cairo.RadialGradient(540, 890, 18, 540, 890, 340)
    g.add_color_stop_rgba(0.0, 1.0, 0.98, 0.88, 0.96)
    g.add_color_stop_rgba(0.35, 1.0, 0.85, 0.45, 0.55)
    g.add_color_stop_rgba(1.0, 1.0, 0.65, 0.30, 0.0)
    ctx.set_source(g); ctx.arc(540, 890, 340, 0, 2 * math.pi); ctx.fill()

    # Soft sunset clouds
    for cx, cy, rx, ry in [(170, 340, 185, 48), (790, 270, 210, 50), (510, 460, 160, 36)]:
        ctx.save(); ctx.translate(cx, cy); ctx.scale(1.0, ry / rx)
        ctx.set_source_rgba(0.48, 0.35, 0.48, 0.45); ctx.arc(0, -6, rx, 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgba(1.0, 0.86, 0.52, 0.70); ctx.arc(0, 10, rx * 0.85, 0, math.pi); ctx.fill()
        ctx.restore()

    # Distant city silhouette across the river
    ctx.set_source_rgb(*_rgb("#5E4B52"))
    for bx, bw, bh in [(0, 140, 160), (130, 110, 210), (230, 160, 120),
                       (690, 150, 140), (830, 120, 200), (940, 150, 150)]:
        ctx.rectangle(bx, 980 - bh, bw, bh); ctx.fill()

    # Shimmering sunset river water
    riv = cairo.LinearGradient(0, 980, 0, 1340)
    riv.add_color_stop_rgb(0.0, *_rgb("#BA7865"))
    riv.add_color_stop_rgb(1.0, *_rgb("#7D6362"))
    ctx.set_source(riv); ctx.rectangle(0, 980, w, 360); ctx.fill()
    ctx.set_source_rgba(1.0, 0.92, 0.64, 0.72)
    for idx in range(9):
        bw = 210 - idx * 18
        ctx.rectangle(540 - bw / 2, 995 + idx * 32, bw, 11); ctx.fill()

    # Steel truss railway bridge across river (y=935)
    ctx.set_source_rgb(*_rgb("#3C333B"))
    ctx.rectangle(0, 955, w, 16); ctx.fill()
    ctx.set_line_width(4.5)
    for tx in range(0, w, 90):
        ctx.move_to(tx, 955); ctx.line_to(tx + 45, 895); ctx.line_to(tx + 90, 955); ctx.stroke()
    ctx.move_to(0, 895); ctx.line_to(w, 895); ctx.stroke()

    # Lush dusk grassy riverbank foreground + swaying grass tufts
    _add_textured_ground(ctx, w, h, 1320, _rgb("#7A8F56"), _rgb("#4F6138"), seed=91)
    # Riverbank guardrail fence
    ctx.set_source_rgb(*_rgb("#4B4540")); ctx.set_line_width(5.0)
    ctx.move_to(0, 1295); ctx.line_to(w, 1295); ctx.stroke()
    for fx in range(40, w, 130):
        ctx.move_to(fx, 1280); ctx.line_to(fx, 1340); ctx.stroke()

    return vr7.blur_cairo_surface(surf, radius=1.8)


def draw_moving_sunset_train(ctx, w, t, speed=140.0):
    """Animated silhouetted commuter train gliding across the steel railway bridge!"""
    train_x = ((t * speed) % (w + 680)) - 520
    ctx.save()
    for car in range(4):
        cx = train_x + car * 136
        _rrect(ctx, cx, 905, 128, 48, 6)
        _fill_stroke(ctx, _rgb("#3B333E"), INK, 2.5)
        # Warm glowing train passenger windows
        ctx.set_source_rgb(*_rgb("#FFE58A"))
        for wx in range(12, 112, 26):
            ctx.rectangle(cx + wx, 916, 18, 16); ctx.fill()
    ctx.restore()


def draw_macro_closeup_eyes_v9(ctx, w, h, t, local_t=0.0, label="ASLI SACH"):
    """Extreme macro close-up of Gian's glossy emotional eyes + falling teardrop + yellow tape (2D King retention spike!)."""
    SKIN = _rgb("#F6C39B")
    SKIN_SH = _rgb("#DF9F74")
    HAIR = _rgb("#1E1C22")
    blink = vr7.smooth_blink_amount(t, seed=9.2)

    # Full-frame skin background with soft warm vignette
    grad = cairo.RadialGradient(w * 0.5, h * 0.48, 80, w * 0.5, h * 0.48, w * 0.85)
    grad.add_color_stop_rgb(0.0, *SKIN)
    grad.add_color_stop_rgb(1.0, *SKIN_SH)
    ctx.set_source(grad); ctx.rectangle(0, 0, w, h); ctx.fill()

    # Jagged black hair fringe across top of frame
    ctx.move_to(0, 0); ctx.line_to(w, 0); ctx.line_to(w, 420)
    pts = [(940, 320), (800, 450), (650, 300), (520, 460), (380, 300), (220, 445), (90, 330), (0, 420)]
    for px, py in pts:
        ctx.line_to(px, py)
    ctx.close_path()
    _fill_stroke(ctx, HAIR, INK, 6.0)

    # Sad angled thick eyebrows
    ctx.set_source_rgb(*INK); ctx.set_line_width(22.0); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(140, 625); ctx.line_to(425, 540); ctx.stroke()
    ctx.move_to(940, 625); ctx.line_to(655, 540); ctx.stroke()

    # Giant glossy expressive eyes with subtle reflection & smooth blinking
    for ex in (335, 745):
        cy = 835
        ctx.save()
        ctx.translate(ex, cy)
        ctx.scale(1.0, 1.24)
        ctx.arc(0, 0, 138, 0, 2 * math.pi)
        _fill_stroke(ctx, (1.0, 1.0, 1.0), INK, 11.0)
        # Deep dark glossy iris
        ctx.arc(0, 12, 82, 0, 2 * math.pi)
        _fill_stroke(ctx, _rgb("#1F1D26"), INK, 4.0)
        # Warm emotional sheen at bottom of iris
        ctx.set_source_rgba(0.45, 0.72, 0.96, 0.42)
        ctx.arc(0, 44, 52, 0, math.pi); ctx.fill()
        # Big anime glossy catchlights
        ctx.set_source_rgb(1.0, 1.0, 1.0)
        ctx.arc(-28, -24, 24, 0, 2 * math.pi); ctx.fill()
        ctx.arc(24, 22, 11, 0, 2 * math.pi); ctx.fill()
        ctx.restore()

        # Smooth natural blink eyelid
        if blink > 0.04:
            lid_h = 345.0 * blink
            ctx.save()
            ctx.translate(ex, cy); ctx.scale(1.0, 1.24)
            ctx.arc(0, 0, 140, 0, 2 * math.pi); ctx.clip()
            ctx.set_source_rgb(*SKIN)
            ctx.rectangle(-160, -160, 320, lid_h); ctx.fill()
            ctx.set_source_rgb(*INK); ctx.set_line_width(10.0)
            ctx.move_to(-150, -160 + lid_h); ctx.line_to(150, -160 + lid_h); ctx.stroke()
            ctx.restore()

    # Rolling glistening teardrop from left eye!
    drop_p = min(1.0, max(0.0, local_t / 1.8))
    ty = 965 + drop_p * 330
    tx = 265 - math.sin(drop_p * math.pi) * 14
    ctx.save()
    ctx.move_to(tx, ty - 42)
    ctx.curve_to(tx + 34, ty + 8, tx + 28, ty + 48, tx, ty + 48)
    ctx.curve_to(tx - 28, ty + 48, tx - 34, ty + 8, tx, ty - 42)
    ctx.close_path()
    _fill_stroke(ctx, _rgb("#7BD3FF"), INK, 5.0)
    ctx.set_source_rgba(1, 1, 1, 0.75)
    ctx.arc(tx - 8, ty + 14, 7, 0, 2 * math.pi); ctx.fill()
    ctx.restore()

    # Big round nose tip at lower center
    ctx.arc(540, 1125, 72, 0, 2 * math.pi)
    _fill_stroke(ctx, _rgb("#EEA97B"), INK, 9.0)

    # Top tilted yellow tape label ("ASLI SACH")
    ctx.save()
    ctx.translate(540, 235)
    ctx.rotate(-0.04)
    _rrect(ctx, -235, -52, 470, 104, 6)
    _fill_stroke(ctx, _rgb("#F6D03E"), INK, 5.0)
    ctx.restore()
    im = vr7._cairo_to_pil(ctx.get_target())
    draw = ImageDraw.Draw(im)
    fnt_p = "/usr/share/fonts/truetype/remy-style-packs/Anton-Regular.ttf"
    fnt = ImageFont.truetype(fnt_p, 62) if os.path.exists(fnt_p) else ImageFont.load_default()
    tb = draw.textbbox((0, 0), label, font=fnt)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    draw.text((540 - tw // 2, 235 - th // 2 - tb[1]), label, fill=(24, 22, 28, 255), font=fnt)
    res_surf = vr7._pil_to_cairo(im)
    ctx.set_source_surface(res_surf, 0, 0); ctx.paint()


def draw_jaiko_holding_book(ctx, x, y, scale=1.0, t=0.0):
    """Jaiko happily holding the green spiral sketchbook Gian just gave her!"""
    vr7.draw_kid_v7(ctx, "jaiko", x, y, scale=scale, t=t, action="wave", expr="happy", seed=5.1)
    # Render the green sketchbook right in her raised hand
    bob = math.sin(t * 7.5) * 10.0
    ctx.save()
    ctx.translate(x - 62 * scale, y - 55 * scale + bob)
    ctx.rotate(-0.18)
    ctx.scale(scale * 0.82, scale * 0.82)
    vr7._sketchbook_prop_v7(ctx)
    ctx.restore()
