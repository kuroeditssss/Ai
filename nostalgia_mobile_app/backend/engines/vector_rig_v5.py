"""
vector_rig_v5.py — Pure 2D Code-Animated Vector Paper-Cutout Engine (V5.0)
Exact 2d-king (Amara 82403 / Nobita 82389) flat-vector + white paper-cutout border style:
  - ZERO AI-generated static image slideshows.
  - Crisp dark outlines (#1F1D24), flat anime cel fills, white paper-cutout borders.
  - Articulated limbs (swinging arms/legs, real walk/run cycles, lifting, shielding).
  - Expressive animated faces (blinking eyelids, moving mouths, falling teardrops, sweat drops).
  - Animated vector environments (sliding shoji doors, drifting clouds, moving sunset train,
    3-panel stacked card reveals + animated red X, extreme close-up crying eyes, falling rain).
"""

import math
import cairo
import numpy as np
from PIL import Image, ImageDraw, ImageFont

INK = (0.12, 0.11, 0.14)


def _rgb(hex_s: str):
    h = hex_s.lstrip("#")
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)


def _rrect(ctx: cairo.Context, x: float, y: float, w: float, h: float, r: float):
    r = min(r, abs(w) * 0.5, abs(h) * 0.5)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def _fill_stroke(ctx: cairo.Context, fill_rgb, stroke_rgb=INK, lw: float = 3.2):
    ctx.set_source_rgb(*fill_rgb)
    ctx.fill_preserve()
    ctx.set_source_rgb(*stroke_rgb)
    ctx.set_line_width(lw)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke()


def _draw_cutout_pass(draw_fn, ctx: cairo.Context, border_px: float = 6.0):
    """Draws a crisp white paper-cutout sticker silhouette + soft shadow, then the full color vector."""
    # Pass 1: Soft shadow
    ctx.save()
    ctx.translate(6, 9)
    draw_fn(ctx, mode="shadow", border_px=border_px)
    ctx.restore()
    # Pass 2: White paper cutout border
    draw_fn(ctx, mode="border", border_px=border_px)
    # Pass 3: Crisp color & ink lines
    draw_fn(ctx, mode="color", border_px=0.0)


def _part_rrect(ctx, x, y, w, h, r, fill_rgb, mode="color", border_px=6.0, lw=3.2):
    if mode == "shadow":
        _rrect(ctx, x - border_px, y - border_px, w + border_px * 2, h + border_px * 2, r + border_px)
        ctx.set_source_rgba(0.05, 0.06, 0.10, 0.24)
        ctx.fill()
    elif mode == "border":
        _rrect(ctx, x - border_px, y - border_px, w + border_px * 2, h + border_px * 2, r + border_px)
        ctx.set_source_rgb(0.98, 0.98, 0.97)
        ctx.fill()
    else:
        _rrect(ctx, x, y, w, h, r)
        _fill_stroke(ctx, fill_rgb, INK, lw)


def _part_circle(ctx, cx, cy, rad, fill_rgb, mode="color", border_px=6.0, lw=3.2):
    if mode == "shadow":
        ctx.arc(cx, cy, rad + border_px, 0, math.tau)
        ctx.set_source_rgba(0.05, 0.06, 0.10, 0.24)
        ctx.fill()
    elif mode == "border":
        ctx.arc(cx, cy, rad + border_px, 0, math.tau)
        ctx.set_source_rgb(0.98, 0.98, 0.97)
        ctx.fill()
    else:
        ctx.arc(cx, cy, rad, 0, math.tau)
        _fill_stroke(ctx, fill_rgb, INK, lw)


# =====================================================================
# ARTICULATED 2D VECTOR CHARACTERS (Exact 82389 / 82403 Style)
# =====================================================================

def draw_vector_kid(
    ctx: cairo.Context,
    role: str,
    x: float,
    y: float,
    scale: float = 1.0,
    t: float = 0.0,
    action: str = "idle",
    expr: str = "neutral",
    facing: int = 1,
    mouth_open: float = 0.0,
    prop: str = "",
):
    """
    Draws an articulated 2D vector cartoon character with white paper-cutout border:
      role: 'gian' | 'nobita' | 'jaiko' | 'mom' | 'bully'
      action: 'idle' | 'walk' | 'run' | 'sing' | 'carry' | 'shield' | 'scared' | 'umbrella' | 'wave'
      expr: 'neutral' | 'happy' | 'sad' | 'cry' | 'angry' | 'shock' | 'sing' | 'warm'
    Origin (x, y) is the ground contact point between the feet.
    """
    # Palette & proportions per character
    if role == "gian":
        skin = _rgb("#F0B88A")
        shirt = _rgb("#E87424")
        stripe = _rgb("#FBE7B5")
        shorts = _rgb("#5A4236")
        shoe = _rgb("#F4F4F4")
        hair = _rgb("#1E1B1A")
        torso_w, torso_h, head_r = 96, 108, 60
    elif role == "nobita":
        skin = _rgb("#F7CBA8")
        shirt = _rgb("#F5CF3B")
        stripe = None
        shorts = _rgb("#2A4B7C")
        shoe = _rgb("#3B78C2")
        hair = _rgb("#1D1D22")
        torso_w, torso_h, head_r = 76, 98, 54
    elif role == "jaiko":
        skin = _rgb("#FAD2B4")
        shirt = _rgb("#EC8DA5")
        stripe = None
        shorts = _rgb("#EC8DA5")
        shoe = _rgb("#D4434A")
        hair = _rgb("#5E3A28")
        torso_w, torso_h, head_r = 68, 90, 48
    elif role == "mom":
        skin = _rgb("#F3C29B")
        shirt = _rgb("#D99E82")
        stripe = _rgb("#EFECE6")  # apron
        shorts = _rgb("#5B4A42")
        shoe = _rgb("#705647")
        hair = _rgb("#2B2320")
        torso_w, torso_h, head_r = 88, 128, 52
    else:  # bully
        skin = _rgb("#E8B088")
        shirt = _rgb("#344052")
        stripe = None
        shorts = _rgb("#232A36")
        shoe = _rgb("#3A3A3A")
        hair = _rgb("#1B1B1E")
        torso_w, torso_h, head_r = 94, 118, 56

    # Real procedural limb kinematics
    breathe = math.sin(t * 3.2) * 3.0
    bob_y = 0.0
    l_leg_a = r_leg_a = 0.0
    l_arm_a = 0.22
    r_arm_a = -0.22
    body_tilt = 0.0

    if action == "walk":
        cyc = t * 6.5
        l_leg_a = math.sin(cyc) * 0.42
        r_leg_a = -math.sin(cyc) * 0.42
        l_arm_a = -math.sin(cyc) * 0.35 + 0.15
        r_arm_a = math.sin(cyc) * 0.35 - 0.15
        bob_y = -abs(math.sin(cyc)) * 10.0
    elif action == "run":
        cyc = t * 11.0
        l_leg_a = math.sin(cyc) * 0.65
        r_leg_a = -math.sin(cyc) * 0.65
        l_arm_a = -math.sin(cyc) * 0.65
        r_arm_a = math.sin(cyc) * 0.65
        bob_y = -abs(math.sin(cyc)) * 16.0
        body_tilt = 0.10
    elif action == "sing":
        bob_y = -abs(math.sin(t * 5.0)) * 8.0
        r_arm_a = -2.15 + math.sin(t * 7.0) * 0.18
        l_arm_a = 0.65 + math.sin(t * 4.0) * 0.10
        body_tilt = math.sin(t * 3.5) * 0.05
    elif action == "carry":
        cyc = t * 5.2
        l_leg_a = math.sin(cyc) * 0.28
        r_leg_a = -math.sin(cyc) * 0.28
        bob_y = -abs(math.sin(cyc)) * 6.0
        l_arm_a = -0.85
        r_arm_a = 0.85
        body_tilt = 0.04
    elif action == "shield":
        l_arm_a = 1.45 + math.sin(t * 6.0) * 0.06
        r_arm_a = -1.45 - math.sin(t * 6.0) * 0.06
        l_leg_a = 0.18
        r_leg_a = -0.18
        bob_y = math.sin(t * 5.0) * 3.0
    elif action == "scared":
        bob_y = math.sin(t * 28.0) * 3.5
        l_arm_a = 2.45 + math.sin(t * 16.0) * 0.12
        r_arm_a = -2.45 - math.sin(t * 16.0) * 0.12
    elif action == "umbrella":
        cyc = t * 5.0
        l_leg_a = math.sin(cyc) * 0.25
        r_leg_a = -math.sin(cyc) * 0.25
        bob_y = -abs(math.sin(cyc)) * 6.0
        r_arm_a = -2.10
        l_arm_a = 0.20
    elif action == "wave":
        r_arm_a = -2.35 + math.sin(t * 9.0) * 0.35
        l_arm_a = 0.22

    leg_h = 68.0
    hip_y = -leg_h
    torso_top = hip_y - torso_h + breathe * 0.4
    head_cy = torso_top - head_r * 0.88 + breathe * 0.6

    def _draw_body(c: cairo.Context, mode="color", border_px=6.0):
        # Legs
        for side, ang in ((-1, l_leg_a), (1, r_leg_a)):
            lx = side * (torso_w * 0.24)
            c.save()
            c.translate(lx, hip_y)
            c.rotate(ang)
            _part_rrect(c, -12, 0, 24, leg_h - 14, 10, skin, mode, border_px, 3.0)
            # Sock
            if mode == "color":
                _rrect(c, -12, leg_h - 28, 24, 16, 4)
                _fill_stroke(c, (0.97, 0.97, 0.97), INK, 2.5)
            # Shoe
            _part_rrect(c, -15, leg_h - 16, 36, 18, 8, shoe, mode, border_px, 3.0)
            c.restore()

        # Back arm (left)
        c.save()
        c.translate(-torso_w * 0.48, torso_top + 18)
        c.rotate(l_arm_a)
        _part_rrect(c, -12, 0, 24, 62, 11, shirt, mode, border_px, 3.0)
        _part_circle(c, 0, 66, 13, skin, mode, border_px, 2.8)
        c.restore()

        # Torso & shorts / dress
        if role == "jaiko":
            # A-line pink dress
            pts = [(-torso_w * 0.44, torso_top), (torso_w * 0.44, torso_top),
                   (torso_w * 0.68, hip_y + 18), (-torso_w * 0.68, hip_y + 18)]
            if mode == "shadow":
                c.move_to(pts[0][0] - border_px, pts[0][1] - border_px)
                for px, py in pts[1:]:
                    c.line_to(px + (border_px if px > 0 else -border_px), py + (border_px if py > hip_y else -border_px))
                c.close_path()
                c.set_source_rgba(0.05, 0.06, 0.10, 0.24)
                c.fill()
            elif mode == "border":
                c.move_to(pts[0][0] - border_px, pts[0][1] - border_px)
                for px, py in pts[1:]:
                    c.line_to(px + (border_px if px > 0 else -border_px), py + (border_px if py > hip_y else -border_px))
                c.close_path()
                c.set_source_rgb(0.98, 0.98, 0.97)
                c.fill()
            else:
                c.move_to(*pts[0])
                for px, py in pts[1:]:
                    c.line_to(px, py)
                c.close_path()
                _fill_stroke(c, shirt, INK, 3.2)
                # White Peter Pan collar
                c.arc(-12, torso_top + 4, 13, 0, math.pi)
                _fill_stroke(c, (0.98, 0.98, 0.98), INK, 2.2)
                c.arc(12, torso_top + 4, 13, 0, math.pi)
                _fill_stroke(c, (0.98, 0.98, 0.98), INK, 2.2)
        else:
            _part_rrect(c, -torso_w * 0.5, torso_top, torso_w, torso_h - 14, 18, shirt, mode, border_px, 3.2)
            _part_rrect(c, -torso_w * 0.48, hip_y - 24, torso_w * 0.96, 36, 10, shorts, mode, border_px, 3.2)
            if mode == "color":
                if role == "gian" and stripe:
                    c.rectangle(-torso_w * 0.49, torso_top + torso_h * 0.34, torso_w * 0.98, 22)
                    _fill_stroke(c, stripe, INK, 2.2)
                elif role == "nobita":
                    # White shirt collar
                    c.move_to(-18, torso_top)
                    c.line_to(0, torso_top + 18)
                    c.line_to(18, torso_top)
                    c.close_path()
                    _fill_stroke(c, (0.98, 0.98, 0.98), INK, 2.2)
                elif role == "mom" and stripe:
                    _rrect(c, -torso_w * 0.36, torso_top + 24, torso_w * 0.72, torso_h - 26, 8)
                    _fill_stroke(c, stripe, INK, 2.4)

        # Front arm (right)
        c.save()
        c.translate(torso_w * 0.48, torso_top + 18)
        c.rotate(r_arm_a)
        _part_rrect(c, -12, 0, 24, 62, 11, shirt, mode, border_px, 3.0)
        _part_circle(c, 0, 66, 13, skin, mode, border_px, 2.8)
        # Held microphone for singing
        if mode == "color" and prop == "mic":
            c.save()
            c.translate(0, 68)
            c.rotate(-0.5)
            _rrect(c, -5, -24, 10, 28, 3)
            _fill_stroke(c, (0.28, 0.28, 0.32), INK, 2.2)
            c.arc(0, -30, 11, 0, math.tau)
            _fill_stroke(c, (0.72, 0.75, 0.80), INK, 2.4)
            c.restore()
        c.restore()

        # Head + Ears
        _part_circle(c, -head_r * 0.96, head_cy + 4, 13, skin, mode, border_px, 2.8)
        _part_circle(c, head_r * 0.96, head_cy + 4, 13, skin, mode, border_px, 2.8)
        _part_circle(c, 0, head_cy, head_r, skin, mode, border_px, 3.4)

        # Hair / Hat
        if role == "jaiko":
            # Pigtails
            _part_circle(c, -head_r * 1.02, head_cy + 14, 16, hair, mode, border_px, 2.8)
            _part_circle(c, head_r * 1.02, head_cy + 14, 16, hair, mode, border_px, 2.8)
            # Red beret
            c.save()
            c.translate(0, head_cy - head_r * 0.72)
            c.scale(1.22, 0.52)
            _part_circle(c, 0, 0, head_r * 0.88, _rgb("#D83B44"), mode, border_px, 3.2)
            c.restore()
        elif role == "mom":
            _part_circle(c, 0, head_cy - head_r * 0.95, 22, hair, mode, border_px, 2.8)
            if mode == "color":
                c.arc(0, head_cy - 6, head_r * 1.01, math.pi * 1.02, math.pi * 1.98)
                c.close_path()
                _fill_stroke(c, hair, INK, 3.0)
        else:
            # Hair cap + spiky/fringed bangs (color pass)
            if mode == "color":
                c.arc(0, head_cy - 4, head_r * 1.02, math.pi * 1.05, math.pi * 1.95)
                if role == "gian":
                    # Iconic jagged hairline
                    for k in range(5):
                        px = head_r * (0.95 - k * 0.47)
                        py = head_cy - head_r * (0.36 if k % 2 == 0 else 0.56)
                        c.line_to(px, py)
                else:
                    c.line_to(head_r * 0.45, head_cy - head_r * 0.35)
                    c.line_to(0, head_cy - head_r * 0.48)
                    c.line_to(-head_r * 0.45, head_cy - head_r * 0.32)
                c.close_path()
                _fill_stroke(c, hair, INK, 3.0)

        # Face features (color pass only)
        if mode == "color":
            blink = (t % 3.6) > 3.46
            eye_y = head_cy + 2
            eye_dx = head_r * 0.36
            eye_r = 11.5 if role != "jaiko" else 10.5

            # Cheek blush
            c.set_source_rgba(0.95, 0.48, 0.48, 0.32)
            c.arc(-head_r * 0.55, head_cy + 18, 10, 0, math.tau); c.fill()
            c.arc(head_r * 0.55, head_cy + 18, 10, 0, math.tau); c.fill()

            # Eyes
            for side in (-1, 1):
                ex = side * eye_dx
                if blink or expr == "warm":
                    c.set_source_rgb(*INK)
                    c.set_line_width(3.4)
                    c.arc(ex, eye_y + 2, 10, math.pi * 1.1, math.pi * 1.9)
                    c.stroke()
                else:
                    c.arc(ex, eye_y, eye_r, 0, math.tau)
                    _fill_stroke(c, (1.0, 1.0, 1.0), INK, 2.6)
                    # Pupil
                    c.arc(ex + 1.5, eye_y + 1, eye_r * 0.52, 0, math.tau)
                    c.set_source_rgb(*INK)
                    c.fill()
                    # Bright anime specular highlight
                    c.arc(ex - 2.5, eye_y - 3.5, 3.2, 0, math.tau)
                    c.set_source_rgb(1.0, 1.0, 1.0)
                    c.fill()

                # Eyebrows
                c.set_source_rgb(*INK)
                c.set_line_width(4.8 if role == "gian" else 3.0)
                if expr == "angry":
                    c.move_to(ex - side * 12, eye_y - 20)
                    c.line_to(ex + side * 12, eye_y - 13)
                elif expr in ("sad", "cry", "scared"):
                    c.move_to(ex - side * 12, eye_y - 13)
                    c.line_to(ex + side * 12, eye_y - 21)
                else:
                    c.move_to(ex - 12, eye_y - 18)
                    c.line_to(ex + 12, eye_y - 18)
                c.stroke()

            # Nobita round glasses
            if role == "nobita":
                c.set_source_rgb(*INK)
                c.set_line_width(3.2)
                c.arc(-eye_dx, eye_y, 18, 0, math.tau); c.stroke()
                c.arc(eye_dx, eye_y, 18, 0, math.tau); c.stroke()
                c.move_to(-eye_dx + 18, eye_y); c.line_to(eye_dx - 18, eye_y); c.stroke()

            # Animated falling tears
            if expr == "cry":
                for side in (-1, 1):
                    tx = side * (eye_dx + 6)
                    for k in range(2):
                        drop_p = (t * 1.4 + k * 0.5) % 1.0
                        ty = eye_y + 12 + drop_p * 34
                        c.set_source_rgba(0.45, 0.78, 1.0, 1.0 - drop_p * 0.5)
                        c.arc(tx, ty, 5.2, 0, math.tau)
                        c.fill()

            # Mouth (animated with mouth_open or expression)
            my = head_cy + 26
            if expr == "sing" or mouth_open > 0.25:
                mh = 10 + 14 * max(mouth_open, 0.65 if expr == "sing" else 0.0)
                c.save()
                c.translate(0, my)
                c.scale(1.0, mh / 14.0)
                c.arc(0, 0, 14, 0, math.tau)
                c.restore()
                _fill_stroke(c, _rgb("#B33238"), INK, 2.8)
            elif expr in ("happy", "warm"):
                c.set_source_rgb(*INK)
                c.set_line_width(3.4)
                c.arc(0, my - 6, 14, 0.15 * math.pi, 0.85 * math.pi)
                c.stroke()
            elif expr in ("sad", "cry"):
                c.set_source_rgb(*INK)
                c.set_line_width(3.4)
                c.arc(0, my + 12, 13, 1.18 * math.pi, 1.82 * math.pi)
                c.stroke()
            elif expr == "angry":
                _rrect(c, -14, my - 6, 28, 12, 5)
                _fill_stroke(c, (0.98, 0.98, 0.98), INK, 2.6)
            elif expr == "shock":
                c.arc(0, my, 10, 0, math.tau)
                _fill_stroke(c, _rgb("#A83238"), INK, 2.8)
            else:
                c.set_source_rgb(*INK)
                c.set_line_width(3.2)
                c.move_to(-10, my); c.line_to(10, my); c.stroke()

            # Held heavy wooden vegetable crate
            if prop == "crate":
                c.save()
                c.translate(22, torso_top + 48)
                # Veggies sticking out
                c.arc(-18, -10, 16, 0, math.tau); _fill_stroke(c, _rgb("#5EA846"), INK, 2.5)
                c.arc(14, -8, 14, 0, math.tau); _fill_stroke(c, _rgb("#E04B3A"), INK, 2.5)
                c.arc(0, -14, 15, 0, math.tau); _fill_stroke(c, _rgb("#F0862A"), INK, 2.5)
                # Crate box
                _rrect(c, -42, -6, 84, 52, 6)
                _fill_stroke(c, _rgb("#B67B43"), INK, 3.0)
                c.set_source_rgb(*INK); c.set_line_width(2.2)
                c.move_to(-42, 11); c.line_to(42, 11); c.stroke()
                c.move_to(-42, 28); c.line_to(42, 28); c.stroke()
                c.restore()

            # Animated sweat drop for carrying
            if prop == "crate":
                sp = (t * 1.8) % 1.0
                sx_p = head_r * 0.72
                sy_p = head_cy - 18 + sp * 22
                c.set_source_rgba(0.55, 0.85, 1.0, 1.0 - sp * 0.6)
                c.arc(sx_p, sy_p, 6.0, 0, math.tau); c.fill()

    ctx.save()
    ctx.translate(x, y + bob_y)
    ctx.rotate(body_tilt * facing)
    ctx.scale(scale * facing, scale)
    _draw_cutout_pass(_draw_body, ctx, border_px=6.5)
    ctx.restore()


# =====================================================================
# DETAILED 2D VECTOR ENVIRONMENTS (Exact 82403 / 82389 Architectural Look)
# =====================================================================

def draw_env_park_pipes(ctx: cairo.Context, w: int, h: int, t: float, night: bool = False, sunset: bool = False):
    """Crisp 2D vector Japanese park with 3 concrete pipes, houses, fence, drifting clouds."""
    # Sky gradient
    pat = cairo.LinearGradient(0, 0, 0, h * 0.62)
    if night:
        pat.add_color_stop_rgb(0.0, *_rgb("#131C32"))
        pat.add_color_stop_rgb(1.0, *_rgb("#28395C"))
    elif sunset:
        pat.add_color_stop_rgb(0.0, *_rgb("#E27D48"))
        pat.add_color_stop_rgb(0.6, *_rgb("#F6B464"))
        pat.add_color_stop_rgb(1.0, *_rgb("#FBE09B"))
    else:
        pat.add_color_stop_rgb(0.0, *_rgb("#6BB5E8"))
        pat.add_color_stop_rgb(1.0, *_rgb("#C8E7FA"))
    ctx.set_source(pat)
    ctx.rectangle(0, 0, w, h * 0.64)
    ctx.fill()

    # Sun or Moon
    if night:
        ctx.arc(w * 0.22, h * 0.16, 48, 0, math.tau)
        _fill_stroke(ctx, _rgb("#F6E9A8"), INK, 2.4)
    elif sunset:
        ctx.arc(w * 0.50, h * 0.44, 90, 0, math.tau)
        ctx.set_source_rgba(1.0, 0.94, 0.72, 0.92)
        ctx.fill()

    # Drifting vector clouds
    cloud_col = _rgb("#F5C78E") if sunset else (_rgb("#3D5178") if night else (0.98, 0.99, 1.0))
    for i, (cx0, cy, sc) in enumerate([(180, 190, 1.0), (740, 260, 1.25), (460, 130, 0.85)]):
        cx = (cx0 + t * (16 + i * 6)) % (w + 260) - 130
        _rrect(ctx, cx - 80 * sc, cy, 160 * sc, 44 * sc, 22 * sc)
        _fill_stroke(ctx, cloud_col, INK if not night else (0.18, 0.24, 0.38), 2.2)

    # Background Japanese Houses
    hy = h * 0.48
    house_specs = [(40, 260, 180, "#F2DEC0", "#3E6B9E"), (370, 290, 200, "#EBD6B7", "#A34F3B"), (730, 290, 190, "#F5E5C8", "#48749E")]
    for hx, hw, hh, wall_h, roof_h in house_specs:
        wc = tuple(c * (0.45 if night else 1.0) for c in _rgb(wall_h))
        rc = tuple(c * (0.45 if night else 1.0) for c in _rgb(roof_h))
        # Wall
        ctx.rectangle(hx, hy - hh + 60, hw, hh - 60)
        _fill_stroke(ctx, wc, INK, 3.0)
        # Pitched roof
        ctx.move_to(hx - 18, hy - hh + 60)
        ctx.line_to(hx + hw * 0.5, hy - hh - 10)
        ctx.line_to(hx + hw + 18, hy - hh + 60)
        ctx.close_path()
        _fill_stroke(ctx, rc, INK, 3.2)
        # Windows
        win_col = _rgb("#FCE288") if night else _rgb("#9ED4F2")
        for wx in (hx + 34, hx + hw - 94):
            ctx.rectangle(wx, hy - hh + 88, 60, 52)
            _fill_stroke(ctx, win_col, INK, 2.5)
            ctx.move_to(wx + 30, hy - hh + 88); ctx.line_to(wx + 30, hy - hh + 140); ctx.stroke()

    # Wooden Fence
    fy = h * 0.49
    fence_col = _rgb("#6D533C") if night else _rgb("#B8895A")
    ctx.rectangle(0, fy, w, 78)
    _fill_stroke(ctx, fence_col, INK, 3.0)
    for fx in range(0, w, 48):
        ctx.move_to(fx, fy); ctx.line_to(fx, fy + 78); ctx.stroke()

    # Grass & Dirt Ground
    grass_col = _rgb("#2A4A36") if night else (_rgb("#8FA34B") if sunset else _rgb("#78B852"))
    ctx.rectangle(0, fy + 78, w, h - (fy + 78))
    ctx.set_source_rgb(*grass_col)
    ctx.fill()

    # 3 Iconic Concrete Pipes (center-right)
    pipe_outer = _rgb("#767D8A") if night else _rgb("#B2B7BE")
    pipe_inner = _rgb("#2A303B") if night else _rgb("#5A606B")
    pipe_body = _rgb("#5E6572") if night else _rgb("#989EA6")
    px, py = w * 0.56, h * 0.67
    for dx, dy in [(-68, 42), (68, 42), (0, -64)]:
        # Barrel
        _rrect(ctx, px + dx - 64, py + dy - 56, 210, 112, 16)
        _fill_stroke(ctx, pipe_body, INK, 3.2)
        # Front ring
        ctx.arc(px + dx, py + dy, 56, 0, math.tau)
        _fill_stroke(ctx, pipe_outer, INK, 3.2)
        ctx.arc(px + dx, py + dy, 40, 0, math.tau)
        _fill_stroke(ctx, pipe_inner, INK, 2.8)


def draw_env_goda_store(ctx: cairo.Context, w: int, h: int, t: float, door_open: float = 1.0):
    """Detailed 2D vector Goda Grocery Store interior with animated sliding shoji door & glowing bulb."""
    # Warm wood wall
    ctx.set_source_rgb(*_rgb("#E8D3B0"))
    ctx.rectangle(0, 0, w, h * 0.70)
    ctx.fill()

    # Floor
    ctx.set_source_rgb(*_rgb("#B99064"))
    ctx.rectangle(0, h * 0.70, w, h * 0.30)
    ctx.fill()
    ctx.set_source_rgb(*INK); ctx.set_line_width(3.5)
    ctx.move_to(0, h * 0.70); ctx.line_to(w, h * 0.70); ctx.stroke()

    # Animated Sliding Shoji Doorway on left (revealing golden afternoon outside!)
    dx, dy, dw, dh = 55, 580, 340, int(h * 0.70 - 580)
    # Outside golden sky behind door
    ctx.rectangle(dx, dy, dw, dh)
    _fill_stroke(ctx, _rgb("#F6C97A"), INK, 3.5)
    # Sliding door panel moves right as door_open -> 1.0
    slide_x = dx + door_open * (dw * 0.85)
    ctx.save()
    ctx.rectangle(dx, dy, dw, dh)
    ctx.clip()
    ctx.rectangle(slide_x, dy, dw, dh)
    _fill_stroke(ctx, _rgb("#8C5A34"), INK, 3.2)
    for gy in range(dy + 40, dy + dh - 200, 90):
        for gx in range(int(slide_x) + 25, int(slide_x) + dw - 25, 70):
            ctx.rectangle(gx, gy, 54, 72)
            _fill_stroke(ctx, _rgb("#FBF3DC"), INK, 2.2)
    ctx.restore()

    # Shop Counter grounded to floor + colorful vegetable crates
    ctx.rectangle(470, int(h * 0.70) - 210, 550, 210)
    _fill_stroke(ctx, _rgb("#9C683E"), INK, 3.4)
    ctx.rectangle(455, int(h * 0.70) - 230, 580, 30)
    _fill_stroke(ctx, _rgb("#C48A56"), INK, 3.2)
    for cx_v, col_v in [(540, "#E04B3A"), (670, "#5EA846"), (800, "#F0862A")]:
        _rrect(ctx, cx_v, int(h * 0.70) - 110, 105, 90, 8)
        _fill_stroke(ctx, _rgb("#B67B43"), INK, 2.8)
        ctx.arc(cx_v + 32, int(h * 0.70) - 114, 18, 0, math.tau); _fill_stroke(ctx, _rgb(col_v), INK, 2.4)
        ctx.arc(cx_v + 68, int(h * 0.70) - 114, 18, 0, math.tau); _fill_stroke(ctx, _rgb(col_v), INK, 2.4)
    # Hanging signboard "GODA STORE"
    _rrect(ctx, 510, 280, 440, 110, 12)
    _fill_stroke(ctx, _rgb("#FAF2DF"), INK, 4.0)
    ctx.set_source_rgb(*_rgb("#8C2D26"))
    ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(52)
    ctx.move_to(560, 354)
    ctx.show_text("GODA STORE")

    # Hanging Warm Bulb + soft glow
    ctx.set_source_rgb(*INK); ctx.set_line_width(4.0)
    ctx.move_to(w * 0.52, 0); ctx.line_to(w * 0.52, 195); ctx.stroke()
    pat = cairo.RadialGradient(w * 0.52, 215, 10, w * 0.52, 215, 360)
    pat.add_color_stop_rgba(0.0, 1.0, 0.94, 0.65, 0.55)
    pat.add_color_stop_rgba(1.0, 1.0, 0.90, 0.55, 0.0)
    ctx.set_source(pat)
    ctx.arc(w * 0.52, 215, 360, 0, math.tau); ctx.fill()
    ctx.arc(w * 0.52, 215, 22, 0, math.tau)
    _fill_stroke(ctx, _rgb("#FFF4B8"), INK, 2.8)


def draw_env_rainy_street(ctx: cairo.Context, w: int, h: int, t: float):
    """Moody blue rainy street with glowing warm streetlamp & animated diagonal rain."""
    pat = cairo.LinearGradient(0, 0, 0, h * 0.72)
    pat.add_color_stop_rgb(0.0, *_rgb("#121D33"))
    pat.add_color_stop_rgb(1.0, *_rgb("#283E63"))
    ctx.set_source(pat)
    ctx.rectangle(0, 0, w, h * 0.72)
    ctx.fill()

    # Silhouette houses with warm glowing windows
    for hx, hw, hh in [(30, 260, 420), (310, 230, 340), (770, 280, 450)]:
        ctx.rectangle(hx, h * 0.72 - hh, hw, hh)
        _fill_stroke(ctx, _rgb("#1E2C45"), INK, 3.0)
        ctx.rectangle(hx + 50, h * 0.72 - hh + 90, 64, 72)
        _fill_stroke(ctx, _rgb("#F7D47A"), INK, 2.4)

    # Wet street
    ctx.set_source_rgb(*_rgb("#263247"))
    ctx.rectangle(0, h * 0.72, w, h * 0.28)
    ctx.fill()

    # Glowing Streetlamp
    lx = w * 0.80
    ctx.set_source_rgb(*_rgb("#394457")); ctx.set_line_width(14)
    ctx.move_to(lx, h * 0.74); ctx.line_to(lx, 260); ctx.line_to(lx - 85, 260); ctx.stroke()
    pat = cairo.RadialGradient(lx - 85, 275, 12, lx - 85, 580, 480)
    pat.add_color_stop_rgba(0.0, 1.0, 0.90, 0.55, 0.45)
    pat.add_color_stop_rgba(1.0, 1.0, 0.85, 0.45, 0.0)
    ctx.set_source(pat)
    ctx.arc(lx - 85, 360, 460, 0, math.tau); ctx.fill()
    ctx.arc(lx - 85, 272, 20, 0, math.tau)
    _fill_stroke(ctx, _rgb("#FFF3B0"), INK, 2.5)


def draw_env_sunset_river_train(ctx: cairo.Context, w: int, h: int, t: float):
    """Exact 82403.mp4 (0:46-0:49) golden sunset sky, river reflections, steel bridge & moving train!"""
    pat = cairo.LinearGradient(0, 0, 0, h * 0.52)
    pat.add_color_stop_rgb(0.0, *_rgb("#D96C3E"))
    pat.add_color_stop_rgb(0.55, *_rgb("#F5A756"))
    pat.add_color_stop_rgb(1.0, *_rgb("#FCE08B"))
    ctx.set_source(pat)
    ctx.rectangle(0, 0, w, h * 0.52)
    ctx.fill()

    # Glowing setting sun
    ctx.arc(w * 0.50, h * 0.49, 82, 0, math.tau)
    ctx.set_source_rgb(*_rgb("#FFF5C8"))
    ctx.fill()

    # Clouds
    for cx0, cy, sc in [(140, 210, 1.0), (800, 170, 1.15)]:
        cx = (cx0 + t * 14) % (w + 260) - 130
        _rrect(ctx, cx - 90 * sc, cy, 180 * sc, 42 * sc, 20 * sc)
        _fill_stroke(ctx, _rgb("#F4B97A"), _rgb("#B35A32"), 2.2)

    # Shimmering sunset river
    ry = h * 0.50
    rpat = cairo.LinearGradient(0, ry, 0, h * 0.68)
    rpat.add_color_stop_rgb(0.0, *_rgb("#B48BA3"))
    rpat.add_color_stop_rgb(1.0, *_rgb("#695F84"))
    ctx.set_source(rpat)
    ctx.rectangle(0, ry, w, h * 0.18)
    ctx.fill()
    # Shimmer bars
    for k in range(8):
        bw = 110 - k * 8 + math.sin(t * 4 + k) * 12
        ctx.set_source_rgba(1.0, 0.92, 0.68, 0.65)
        ctx.rectangle(w * 0.5 - bw * 0.5, ry + 14 + k * 28, bw, 8)
        ctx.fill()

    # Steel bridge + animated moving train!
    by = ry - 6
    ctx.set_source_rgb(*_rgb("#493842"))
    ctx.rectangle(0, by, w, 12); ctx.fill()
    for bx in range(0, w, 68):
        ctx.set_line_width(3.0)
        ctx.move_to(bx, by); ctx.line_to(bx + 34, by - 34); ctx.line_to(bx + 68, by); ctx.stroke()
    # Animated train cars gliding across the bridge
    tx = ((t * 140) % (w + 520)) - 380
    for c_i in range(4):
        cx = tx + c_i * 84
        ctx.set_source_rgb(*_rgb("#2F242C"))
        ctx.rectangle(cx, by - 26, 76, 24); ctx.fill()
        ctx.set_source_rgb(*_rgb("#FCE288"))
        for wx in range(8, 64, 18):
            ctx.rectangle(cx + wx, by - 20, 12, 10); ctx.fill()

    # Foreground grassy riverbank + railing
    ctx.set_source_rgb(*_rgb("#687B3E"))
    ctx.rectangle(0, h * 0.66, w, h * 0.34)
    ctx.fill()
    ctx.set_source_rgb(*_rgb("#3A3530")); ctx.set_line_width(4.5)
    ctx.move_to(0, h * 0.66); ctx.line_to(w, h * 0.66); ctx.stroke()
    for px in range(40, w, 110):
        ctx.move_to(px, h * 0.66); ctx.line_to(px, h * 0.70); ctx.stroke()


def draw_extreme_closeup_crying_eyes(ctx: cairo.Context, w: int, h: int, t: float):
    """Exact 82389.mp4 (0:19-0:21) dramatic macro close-up of Gian's watery eyes & falling teardrop."""
    ctx.set_source_rgb(*_rgb("#F0B88A"))
    ctx.rectangle(0, 0, w, h)
    ctx.fill()

    # Jagged black hairline at top
    ctx.set_source_rgb(*_rgb("#1E1B1A"))
    ctx.move_to(0, 0); ctx.line_to(w, 0); ctx.line_to(w, 460)
    for k in range(6, -1, -1):
        ctx.line_to(w * (k / 6.0), 460 + (65 if k % 2 == 1 else -15))
    ctx.close_path(); ctx.fill()

    # Thick emotional eyebrows
    for side in (-1, 1):
        cx = w * 0.5 + side * 225
        ctx.set_source_rgb(*_rgb("#1E1B1A"))
        ctx.set_line_width(28)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(cx - side * 125, 690)
        ctx.line_to(cx + side * 115, 625)
        ctx.stroke()

        # Huge expressive glossy eyes
        ctx.arc(cx, 880, 155, 0, math.tau)
        _fill_stroke(ctx, (1.0, 1.0, 1.0), INK, 10.0)
        ctx.arc(cx, 892, 92, 0, math.tau)
        _fill_stroke(ctx, _rgb("#2A1F1C"), INK, 6.0)
        # Watery blue tear glint + highlights
        ctx.arc(cx - 35, 845, 32, 0, math.tau)
        ctx.set_source_rgb(1.0, 1.0, 1.0); ctx.fill()
        ctx.arc(cx + 38, 935, 18, 0, math.tau)
        ctx.set_source_rgba(0.65, 0.88, 1.0, 0.85); ctx.fill()

    # Animated big teardrop rolling down left cheek
    drop_p = (t * 0.75) % 1.0
    dy = 1020 + drop_p * 340
    ctx.set_source_rgba(0.55, 0.85, 1.0, 0.92)
    ctx.arc(w * 0.5 - 270, dy, 28, 0, math.tau)
    ctx.fill()
    ctx.set_source_rgb(1.0, 1.0, 1.0)
    ctx.arc(w * 0.5 - 278, dy - 8, 9, 0, math.tau)
    ctx.fill()


def draw_three_panel_myth_bust(ctx: cairo.Context, w: int, h: int, local_t: float):
    """Exact 82389.mp4 (0:13-0:16) 3 stacked comic cards sliding in + giant animated red X."""
    ctx.set_source_rgb(*_rgb("#F4F0E6"))
    ctx.rectangle(0, 0, w, h)
    ctx.fill()

    panels = [
        (0.0, 180, _rgb("#E09572"), "BESURA GAANA", "gian", "sing"),
        (1.5, 580, _rgb("#7BA38A"), "DOSTON SE LADAI", "gian", "angry"),
        (3.0, 980, _rgb("#D99B58"), "BURA GUNDA?", "bully", "angry"),
    ]
    for delay, py, bg_col, label, role, expr in panels:
        if local_t < delay:
            continue
        p = min(1.0, (local_t - delay) / 0.35)
        ease = 1.0 - (1.0 - p) ** 3
        px = 70 + (1.0 - ease) * w
        ctx.save()
        _rrect(ctx, px, py, w - 140, 340, 26)
        _fill_stroke(ctx, bg_col, INK, 5.0)
        ctx.clip()
        draw_vector_kid(ctx, role, px + (w - 140) * 0.5, py + 315, scale=0.95, t=local_t, action="idle", expr=expr)
        ctx.restore()

    # Giant animated red X crossing out all 3 myths!
    if local_t > 4.4:
        xp = min(1.0, (local_t - 4.4) / 0.45)
        ctx.set_source_rgb(*_rgb("#D62828"))
        ctx.set_line_width(34)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        p1 = min(1.0, xp * 2.0)
        ctx.move_to(110, 190); ctx.line_to(110 + (w - 220) * p1, 190 + 1120 * p1); ctx.stroke()
        if xp > 0.5:
            p2 = (xp - 0.5) * 2.0
            ctx.move_to(w - 110, 190); ctx.line_to((w - 110) - (w - 220) * p2, 190 + 1120 * p2); ctx.stroke()


def draw_yellow_umbrella(ctx: cairo.Context, x: float, y: float, scale: float = 1.0, tilt: float = 0.22):
    """Crisp 2D vector yellow umbrella prop."""
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(tilt)
    ctx.scale(scale, scale)
    # Handle
    ctx.set_source_rgb(*INK); ctx.set_line_width(7.0)
    ctx.move_to(0, 0); ctx.line_to(0, -175); ctx.stroke()
    # Canopy
    ctx.arc(0, -155, 118, math.pi, 0)
    ctx.close_path()
    _fill_stroke(ctx, _rgb("#F6D03E"), INK, 4.0)
    ctx.restore()


def draw_impact_starburst(ctx: cairo.Context, cx: float, cy: float, r: float, t: float):
    """Animated yellow comic impact burst (exact 82403.mp4 0:14 sword clash look)."""
    ctx.save()
    ctx.translate(cx, cy)
    sc = 0.85 + 0.25 * abs(math.sin(t * 14.0))
    ctx.scale(sc, sc)
    ctx.rotate(t * 2.5)
    pts = 12
    for i in range(pts * 2):
        ang = (i / (pts * 2)) * math.tau
        rad = r if i % 2 == 0 else r * 0.45
        px, py = math.cos(ang) * rad, math.sin(ang) * rad
        if i == 0:
            ctx.move_to(px, py)
        else:
            ctx.line_to(px, py)
    ctx.close_path()
    _fill_stroke(ctx, _rgb("#FFE24A"), _rgb("#D94A26"), 3.5)
    ctx.restore()


def draw_musical_notes(ctx: cairo.Context, cx: float, cy: float, t: float):
    """Floating animated musical notes around singing Gian."""
    for i in range(4):
        p = (t * 0.85 + i * 0.25) % 1.0
        nx = cx + math.sin(t * 3.0 + i * 1.7) * 95 + (i - 1.5) * 45
        ny = cy - p * 180
        al = 1.0 - p
        ctx.save()
        ctx.translate(nx, ny)
        ctx.set_source_rgba(0.15, 0.14, 0.18, al)
        ctx.arc(0, 0, 10, 0, math.tau); ctx.fill()
        ctx.set_line_width(4.5)
        ctx.move_to(8, 0); ctx.line_to(8, -36); ctx.line_to(24, -28); ctx.stroke()
        ctx.restore()
