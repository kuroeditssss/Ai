#!/usr/bin/env python3
"""
V7.0 Studio-Grade Pure Code-Animated 2D Vector Paper-Cutout Engine
Designed to match 2d-king (Gian/Nobita/Amara) authentic hand-drawn Bezier anatomy,
cel-shading, 3D perspective concrete pipes, rich Japanese architectural backgrounds,
seamless white paper-cutout silhouettes, and smooth natural eyelid blinking.
"""
import os
import math
import cairo
import numpy as np
from PIL import Image, ImageFilter, ImageDraw, ImageFont

INK = (0.11, 0.10, 0.13)


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2.0, h / 2.0)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def _fill_stroke(ctx, fill_rgb, stroke_rgb=INK, lw=3.6):
    if fill_rgb is not None:
        ctx.set_source_rgb(*fill_rgb)
        ctx.fill_preserve()
    if stroke_rgb is not None and lw > 0:
        ctx.set_source_rgb(*stroke_rgb)
        ctx.set_line_width(lw)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke()
    else:
        ctx.new_path()


def _cairo_to_pil(surf):
    surf.flush()
    w, h = surf.get_width(), surf.get_height()
    arr = np.frombuffer(surf.get_data(), dtype=np.uint8).reshape((h, w, 4)).copy()
    # Cairo ARGB32 little-endian is BGRA premultiplied
    a = arr[:, :, 3:4].astype(np.float32) / 255.0
    rgb = arr[:, :, [2, 1, 0]].astype(np.float32)
    safe_a = np.where(a > 1e-4, a, 1.0)
    unpremul = np.clip(rgb / safe_a, 0, 255).astype(np.uint8)
    rgba = np.concatenate([unpremul, arr[:, :, 3:4]], axis=2)
    return Image.fromarray(rgba, mode="RGBA")


def _pil_to_cairo(im):
    rgba = np.array(im.convert("RGBA"), dtype=np.uint8)
    a = rgba[:, :, 3:4].astype(np.float32) / 255.0
    rgb_p = np.clip(rgba[:, :, :3].astype(np.float32) * a, 0, 255).astype(np.uint8)
    bgra = np.ascontiguousarray(np.concatenate([rgb_p[:, :, [2, 1, 0]], rgba[:, :, 3:4]], axis=2))
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, im.width, im.height)
    np.copyto(np.frombuffer(surf.get_data(), dtype=np.uint8).reshape((im.height, im.width, 4)), bgra)
    surf.mark_dirty()
    return surf


def blur_cairo_surface(surf, radius=4.5):
    if radius <= 0.1:
        return surf
    im = _cairo_to_pil(surf).filter(ImageFilter.GaussianBlur(radius=radius))
    return _pil_to_cairo(im)


def composite_as_paper_cutout(
    dst_ctx, draw_fn, box_w, box_h, dst_x, dst_y,
    anchor_x=0.5, anchor_y=0.5, border_px=7,
    shadow_dx=6, shadow_dy=10, shadow_alpha=0.28
):
    """Render onto tight ARGB buffer, add seamless white outer sticker silhouette + drop shadow."""
    pad = int(border_px + max(abs(shadow_dx), abs(shadow_dy)) + 12)
    bw, bh = int(box_w + pad * 2), int(box_h + pad * 2)
    buf = cairo.ImageSurface(cairo.FORMAT_ARGB32, bw, bh)
    bctx = cairo.Context(buf)
    ax = pad + box_w * anchor_x
    ay = pad + box_h * anchor_y
    bctx.translate(ax, ay)
    draw_fn(bctx)
    buf.flush()

    im = _cairo_to_pil(buf)
    alpha = im.split()[3]

    # Seamless dilated outer white border
    ksize = max(3, int(border_px) * 2 + 1)
    dilated = alpha.filter(ImageFilter.MaxFilter(ksize))
    # Soften 1px edge for crisp anti-aliased sticker feel
    dilated = dilated.filter(ImageFilter.GaussianBlur(radius=0.7))

    # Drop shadow from dilated silhouette
    sh_alpha = dilated.filter(ImageFilter.GaussianBlur(radius=5.0))
    sh_arr = (np.array(sh_alpha, dtype=np.float32) * shadow_alpha).astype(np.uint8)
    shadow_im = Image.new("RGBA", (bw, bh), (18, 16, 26, 0))
    shadow_im.putalpha(Image.fromarray(sh_arr, mode="L"))

    white_im = Image.new("RGBA", (bw, bh), (252, 252, 252, 0))
    white_im.putalpha(dilated)

    out = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    out.alpha_composite(shadow_im, dest=(int(shadow_dx), int(shadow_dy)))
    out.alpha_composite(white_im, dest=(0, 0))
    out.alpha_composite(im, dest=(0, 0))

    csurf = _pil_to_cairo(out)
    dst_ctx.save()
    dst_ctx.set_source_surface(csurf, dst_x - ax, dst_y - ay)
    dst_ctx.paint()
    dst_ctx.restore()


def smooth_blink_amount(t, seed=0.0):
    """Organic human-like eyelid blink curve (0=open, 1=closed) with occasional double-blinks."""
    period = 3.2 + (seed * 0.73) % 1.4
    phase = (t + seed * 1.19) % period
    # Primary blink: 0.16s smooth close+open
    if phase < 0.16:
        return math.sin((phase / 0.16) * math.pi) ** 1.3
    # Occasional natural double-blink every other cycle
    cycle_idx = int((t + seed * 1.19) // period)
    if (cycle_idx % 3 == 1) and (0.26 <= phase < 0.40):
        return math.sin(((phase - 0.26) / 0.14) * math.pi) ** 1.3
    return 0.0


def _add_textured_ground(ctx, w, h, y0, base_rgb, dark_rgb, seed=1):
    """Draw painterly textured dirt/sand/road ground (zero flat plastic rectangles)."""
    grad = cairo.LinearGradient(0, y0, 0, h)
    grad.add_color_stop_rgb(0.0, *base_rgb)
    grad.add_color_stop_rgb(1.0, *dark_rgb)
    ctx.set_source(grad)
    ctx.rectangle(0, y0, w, h - y0)
    ctx.fill()

    # Soft organic blotches (like watercolor/paper ground in 82396.mp4)
    rng = np.random.default_rng(seed)
    for _ in range(95):
        bx = float(rng.uniform(-40, w + 40))
        by = float(rng.uniform(y0 + 10, h))
        rx = float(rng.uniform(35, 130))
        ry = float(rng.uniform(12, 42))
        shade = float(rng.uniform(-0.08, 0.06))
        ctx.save()
        ctx.translate(bx, by)
        ctx.scale(1.0, ry / rx)
        if shade < 0:
            ctx.set_source_rgba(0.18, 0.14, 0.10, abs(shade))
        else:
            ctx.set_source_rgba(1.0, 0.96, 0.88, shade)
        ctx.arc(0, 0, rx, 0, 2 * math.pi)
        ctx.fill()
        ctx.restore()


# ============================================================================
# 1. EXACT 82396.MP4 GIAN CHARACTER RIG (BIG, CHUNKY, EXPRESSIVE, CEL-SHADED)
# ============================================================================

def _draw_arm_capsule(ctx, sx, sy, ex, ey, sleeve_col, sleeve_sh, skin_col, w_arm=32, hand_r=22, prop_fn=None):
    ang = math.atan2(ey - sy, ex - sx)
    length = math.hypot(ex - sx, ey - sy)
    ctx.save()
    ctx.translate(sx, sy)
    ctx.rotate(ang)
    # Rounded sleeve (upper 72% of arm)
    sl_len = max(18.0, length - hand_r * 0.6)
    _rrect(ctx, -w_arm * 0.45, -w_arm * 0.5, sl_len + w_arm * 0.45, w_arm, w_arm * 0.48)
    _fill_stroke(ctx, sleeve_col, INK, 3.6)
    # Soft cel-shadow along lower edge of sleeve
    ctx.set_source_rgba(*sleeve_sh, 0.45)
    _rrect(ctx, -w_arm * 0.3, w_arm * 0.08, sl_len + w_arm * 0.25, w_arm * 0.36, w_arm * 0.2)
    ctx.fill()
    # Cuff line
    ctx.set_source_rgb(*INK)
    ctx.set_line_width(3.0)
    ctx.move_to(sl_len - 4, -w_arm * 0.46)
    ctx.line_to(sl_len - 4, w_arm * 0.46)
    ctx.stroke()

    # Rounded cartoon hand with thumb bump
    ctx.translate(length, 0)
    ctx.arc(0, 0, hand_r, 0, 2 * math.pi)
    _fill_stroke(ctx, skin_col, INK, 3.6)
    # Subtle thumb arc
    ctx.arc(-hand_r * 0.35, -hand_r * 0.72, hand_r * 0.38, -math.pi * 0.9, math.pi * 0.2)
    _fill_stroke(ctx, skin_col, INK, 3.0)

    if prop_fn is not None:
        prop_fn(ctx)
    ctx.restore()


def _mic_prop_v7(ctx):
    ctx.save()
    ctx.rotate(-math.pi / 2)
    _rrect(ctx, -7, -38, 14, 42, 6)
    _fill_stroke(ctx, _rgb("#3B3F4A"), INK, 3.2)
    ctx.arc(0, -48, 18, 0, 2 * math.pi)
    _fill_stroke(ctx, _rgb("#D5DAE2"), INK, 3.4)
    # Mic grille stripe
    ctx.set_source_rgb(*INK)
    ctx.set_line_width(2.4)
    ctx.move_to(-16, -48)
    ctx.line_to(16, -48)
    ctx.stroke()
    ctx.restore()


def _sketchbook_prop_v7(ctx):
    ctx.save()
    ctx.rotate(0.18)
    _rrect(ctx, -6, -34, 52, 64, 7)
    _fill_stroke(ctx, _rgb("#47A894"), INK, 3.4)
    # White page edges
    _rrect(ctx, 36, -30, 8, 56, 3)
    _fill_stroke(ctx, (0.97, 0.97, 0.94), INK, 2.2)
    # Spiral rings on top
    for i in range(4):
        ctx.arc(4 + i * 10, -34, 4.5, 0, 2 * math.pi)
        _fill_stroke(ctx, (0.92, 0.92, 0.92), INK, 2.0)
    ctx.restore()


def _draw_gian_core_v7(ctx, t, action="idle", expr="sad", mouth_open=0.0, bruise=False, bandage=False, sweat=False, seed=0.0):
    SKIN = _rgb("#F6C39B")
    SKIN_SH = _rgb("#E0A277")
    ORANGE = _rgb("#F59B1A")
    ORANGE_SH = _rgb("#D47A0B")
    BLUE = _rgb("#2A6DBB")
    BLUE_SH = _rgb("#1C5091")
    HAIR = _rgb("#1E1C22")

    breathe = math.sin(t * 2.5 + seed) * 2.6
    blink = smooth_blink_amount(t, seed)
    seated = (action == "sit_pipes")

    # ---- LEGS & BIG CHUNKY SNEAKERS ----
    if seated:
        # Dangling bent legs in front of concrete pipe (exact 82396.mp4 Frame 1!)
        for sx in (-34, 34):
            _rrect(ctx, sx - 25, 42, 50, 74, 16)
            _fill_stroke(ctx, BLUE, INK, 4.0)
            # Inner leg cel shadow
            ctx.set_source_rgba(*BLUE_SH, 0.45)
            _rrect(ctx, sx - 20, 48, 15, 62, 7)
            ctx.fill()
            # Chunky rounded shoes
            _rrect(ctx, sx - 28, 108, 56, 26, 12)
            _fill_stroke(ctx, (0.95, 0.96, 0.98), INK, 3.8)
            ctx.set_source_rgb(*BLUE)
            ctx.set_line_width(3.0)
            ctx.move_to(sx - 22, 122)
            ctx.line_to(sx + 22, 122)
            ctx.stroke()
    else:
        walk_l = math.sin(t * 7.0) * 10.0 if action == "walk" else 0.0
        # Unified chunky blue pants (wide rounded hips + two thick curved legs, just like 82396.mp4!)
        ctx.move_to(-72, 22)
        ctx.curve_to(-82, 65, -80, 112, -74, 134)
        ctx.line_to(-16, 134)
        ctx.curve_to(-14, 108, -8, 86, 0, 86)
        ctx.curve_to(8, 86, 14, 108, 16, 134)
        ctx.line_to(74, 134)
        ctx.curve_to(80, 112, 82, 65, 72, 22)
        ctx.close_path()
        _fill_stroke(ctx, BLUE, INK, 4.2)
        # Left-edge cel shadow on pants
        ctx.set_source_rgba(*BLUE_SH, 0.42)
        ctx.move_to(-70, 26)
        ctx.curve_to(-78, 65, -76, 110, -70, 130)
        ctx.line_to(-48, 130)
        ctx.curve_to(-52, 95, -52, 60, -48, 26)
        ctx.close_path()
        ctx.fill()

        # Big rounded sneakers with blue stripe
        for sx, dy in ((-46, walk_l), (46, -walk_l)):
            _rrect(ctx, sx - 34, 126 + dy, 68, 28, 13)
            _fill_stroke(ctx, (0.96, 0.97, 0.99), INK, 3.8)
            ctx.set_source_rgb(*BLUE)
            ctx.set_line_width(3.5)
            ctx.move_to(sx - 28, 142 + dy)
            ctx.line_to(sx + 28, 142 + dy)
            ctx.stroke()

    # ---- CHUNKY PEAR/BARREL TORSO (EXACT 82396.MP4 SILHOUETTE) ----
    ty = -104 + breathe * 0.6
    ctx.save()
    ctx.move_to(-60, ty)
    ctx.curve_to(-82, ty + 28, -86, ty + 115, -74, ty + 148)
    ctx.curve_to(-35, ty + 158, 35, ty + 158, 74, ty + 148)
    ctx.curve_to(86, ty + 115, 82, ty + 28, 60, ty)
    ctx.curve_to(25, ty - 12, -25, ty - 12, -60, ty)
    ctx.close_path()
    _fill_stroke(ctx, ORANGE, INK, 4.2)

    # Clip to torso for crisp white chest stripe + cel-shading
    ctx.save()
    ctx.move_to(-58, ty + 2)
    ctx.curve_to(-80, ty + 28, -84, ty + 113, -72, ty + 146)
    ctx.curve_to(-35, ty + 156, 35, ty + 156, 72, ty + 146)
    ctx.curve_to(84, ty + 113, 80, ty + 28, 58, ty + 2)
    ctx.close_path()
    ctx.clip()
    # Thick white center stripe
    ctx.set_source_rgb(0.99, 0.99, 0.99)
    ctx.rectangle(-90, ty + 46, 180, 34)
    ctx.fill()
    ctx.set_source_rgb(*INK)
    ctx.set_line_width(3.0)
    ctx.move_to(-90, ty + 46); ctx.line_to(90, ty + 46); ctx.stroke()
    ctx.move_to(-90, ty + 80); ctx.line_to(90, ty + 80); ctx.stroke()
    # Soft left+bottom cel shadow on shirt
    ctx.set_source_rgba(*ORANGE_SH, 0.36)
    ctx.rectangle(-90, ty - 10, 30, 175)
    ctx.fill()
    ctx.rectangle(-90, ty + 128, 180, 34)
    ctx.fill()
    ctx.restore()
    ctx.restore()

    # ---- ARMS (ACTION-DRIVEN) ----
    sh_y = ty + 26
    if action == "sit_pipes":
        # Both arms curving down & inward with hands clasped on lap (exact Frame 1!)
        _draw_arm_capsule(ctx, -64, sh_y, -16, ty + 122, ORANGE, ORANGE_SH, SKIN, w_arm=30, hand_r=20)
        _draw_arm_capsule(ctx, 64, sh_y, 16, ty + 122, ORANGE, ORANGE_SH, SKIN, w_arm=30, hand_r=20)
    elif action == "bully_fist":
        wave = math.sin(t * 11.0) * 14.0
        _draw_arm_capsule(ctx, -66, sh_y, -108, ty - 42 + wave, ORANGE, ORANGE_SH, SKIN, w_arm=32, hand_r=24)
        _draw_arm_capsule(ctx, 66, sh_y, 92, ty + 96, ORANGE, ORANGE_SH, SKIN, w_arm=32, hand_r=22)
    elif action == "sing_pipes":
        sway = math.sin(t * 8.0) * 12.0
        _draw_arm_capsule(ctx, -66, sh_y, -112, ty - 28 + sway, ORANGE, ORANGE_SH, SKIN, w_arm=32, hand_r=22)
        _draw_arm_capsule(ctx, 66, sh_y, 108, ty - 34 - sway, ORANGE, ORANGE_SH, SKIN, w_arm=32, hand_r=22, prop_fn=_mic_prop_v7)
    elif action == "carry_box":
        bob = math.sin(t * 6.5) * 4.0
        # Big cardboard box held in front of chest (exact Frame 3!)
        _rrect(ctx, -56, ty + 34 + bob, 112, 82, 8)
        _fill_stroke(ctx, _rgb("#C5935A"), INK, 3.8)
        ctx.set_source_rgb(*_rgb("#A6753E"))
        ctx.rectangle(-14, ty + 36 + bob, 28, 32)
        ctx.fill()
        _draw_arm_capsule(ctx, -68, sh_y, -48, ty + 78 + bob, ORANGE, ORANGE_SH, SKIN, w_arm=30, hand_r=20)
        _draw_arm_capsule(ctx, 68, sh_y, 48, ty + 78 + bob, ORANGE, ORANGE_SH, SKIN, w_arm=30, hand_r=20)
    elif action == "wipe_sweat":
        wipe = math.sin(t * 5.0) * 12.0
        _draw_arm_capsule(ctx, -66, sh_y, -84, ty + 104, ORANGE, ORANGE_SH, SKIN, w_arm=32, hand_r=22)
        _draw_arm_capsule(ctx, 64, sh_y, 30 + wipe, ty - 62, ORANGE, ORANGE_SH, SKIN, w_arm=32, hand_r=22)
    elif action == "rub_cheek":
        rub = math.sin(t * 5.5) * 7.0
        _draw_arm_capsule(ctx, -66, sh_y, -82, ty + 102, ORANGE, ORANGE_SH, SKIN, w_arm=32, hand_r=22)
        _draw_arm_capsule(ctx, 64, sh_y, 42, ty - 28 + rub, ORANGE, ORANGE_SH, SKIN, w_arm=32, hand_r=22)
    elif action == "give_book":
        reach = math.sin(t * 3.0) * 6.0
        _draw_arm_capsule(ctx, -66, sh_y, -84, ty + 102, ORANGE, ORANGE_SH, SKIN, w_arm=32, hand_r=22)
        _draw_arm_capsule(ctx, 64, sh_y, 128 + reach, ty + 36, ORANGE, ORANGE_SH, SKIN, w_arm=32, hand_r=22, prop_fn=_sketchbook_prop_v7)
    elif action == "shield_wide":
        _draw_arm_capsule(ctx, -66, sh_y, -148, ty + 16, ORANGE, ORANGE_SH, SKIN, w_arm=34, hand_r=24)
        _draw_arm_capsule(ctx, 66, sh_y, 148, ty + 16, ORANGE, ORANGE_SH, SKIN, w_arm=34, hand_r=24)
    elif action == "hold_hand":
        _draw_arm_capsule(ctx, -66, sh_y, -86, ty + 102, ORANGE, ORANGE_SH, SKIN, w_arm=32, hand_r=22)
        _draw_arm_capsule(ctx, 64, sh_y, 134, ty + 62, ORANGE, ORANGE_SH, SKIN, w_arm=32, hand_r=21)
    else:  # protector / idle / walk
        sw = math.sin(t * 2.5) * 4.0
        _draw_arm_capsule(ctx, -68, sh_y, -92, ty + 96 + sw, ORANGE, ORANGE_SH, SKIN, w_arm=32, hand_r=22)
        _draw_arm_capsule(ctx, 68, sh_y, 92, ty + 96 - sw, ORANGE, ORANGE_SH, SKIN, w_arm=32, hand_r=22)

    # ---- HEAD (EXACT 82396.MP4 PEAR-SHAPED WIDE-CHEEK CARTOON HEAD) ----
    hy = ty - 58 + breathe * 0.45
    tilt = math.sin(t * 1.8 + seed) * 0.032
    ctx.save()
    ctx.translate(0, hy)
    ctx.rotate(tilt)

    # Big rounded ears
    for ex in (-58, 58):
        ctx.arc(ex, 6, 15, 0, 2 * math.pi)
        _fill_stroke(ctx, SKIN, INK, 3.6)

    # Pear-shaped wide-cheek head Bezier path (narrower forehead, fuller lower cheeks!)
    ctx.move_to(-46, -42)
    ctx.curve_to(-58, -14, -64, 18, -50, 42)
    ctx.curve_to(-32, 60, 32, 60, 50, 42)
    ctx.curve_to(64, 18, 58, -14, 46, -42)
    ctx.curve_to(26, -64, -26, -64, -46, -42)
    ctx.close_path()
    _fill_stroke(ctx, SKIN, INK, 4.0)

    # Soft cheek cel-shadow along bottom chin
    ctx.set_source_rgba(*SKIN_SH, 0.38)
    ctx.arc(0, 36, 40, 0.15 * math.pi, 0.85 * math.pi)
    ctx.fill()

    # Classic Gian zig-zag / spiky black hairline!
    ctx.move_to(-52, -16)
    ctx.curve_to(-55, -52, -32, -66, 0, -66)
    ctx.curve_to(32, -66, 55, -52, 52, -16)
    # Jagged forehead fringe
    ctx.line_to(42, -28)
    ctx.line_to(30, -20)
    ctx.line_to(18, -32)
    ctx.line_to(5, -20)
    ctx.line_to(-8, -32)
    ctx.line_to(-22, -20)
    ctx.line_to(-36, -29)
    ctx.close_path()
    _fill_stroke(ctx, HAIR, INK, 3.2)

    # ---- EYES WITH SMOOTH NATURAL BLINKING (CLOSELY-SET VERTICAL OVALS LIKE 82396.MP4) ----
    if expr == "warm":
        # Happy closed curved arcs
        for ex in (-16, 16):
            ctx.set_source_rgb(*INK)
            ctx.set_line_width(4.2)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.arc(ex, -2, 10, math.pi * 1.12, math.pi * 1.88)
            ctx.stroke()
    else:
        for ex in (-15, 15):
            # Vertical oval white sclera
            ctx.save()
            ctx.translate(ex, -6)
            ctx.scale(1.0, 1.32)
            ctx.arc(0, 0, 10.5, 0, 2 * math.pi)
            _fill_stroke(ctx, (1.0, 1.0, 1.0), INK, 3.0)
            # Pupil
            py = 2.0 if expr == "sad" else 0.0
            ctx.arc(0, py, 4.6, 0, 2 * math.pi)
            ctx.set_source_rgb(*INK)
            ctx.fill()
            # Tiny glossy catchlight
            ctx.arc(-1.8, py - 1.8, 1.6, 0, 2 * math.pi)
            ctx.set_source_rgb(1.0, 1.0, 1.0)
            ctx.fill()
            ctx.restore()

            # Smooth descending upper eyelid for natural eye-blinking!
            if blink > 0.04:
                lid_h = 28.0 * blink
                ctx.save()
                ctx.translate(ex, -6)
                ctx.scale(1.0, 1.32)
                ctx.arc(0, 0, 10.8, 0, 2 * math.pi)
                ctx.clip()
                ctx.set_source_rgb(*SKIN)
                ctx.rectangle(-14, -14, 28, lid_h)
                ctx.fill()
                ctx.set_source_rgb(*INK)
                ctx.set_line_width(3.0)
                ctx.move_to(-12, -14 + lid_h)
                ctx.line_to(12, -14 + lid_h)
                ctx.stroke()
                ctx.restore()

    # ---- THICK EXPRESSIVE EYEBROWS ----
    ctx.set_source_rgb(*INK)
    ctx.set_line_width(5.2)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    if expr == "angry":
        ctx.move_to(-32, -26); ctx.line_to(-8, -18); ctx.stroke()
        ctx.move_to(32, -26); ctx.line_to(8, -18); ctx.stroke()
    elif expr == "sad":
        ctx.move_to(-32, -19); ctx.line_to(-9, -27); ctx.stroke()
        ctx.move_to(32, -19); ctx.line_to(9, -27); ctx.stroke()
    else:
        ctx.move_to(-31, -24); ctx.line_to(-10, -25); ctx.stroke()
        ctx.move_to(31, -24); ctx.line_to(10, -25); ctx.stroke()

    # ---- ICONIC BIG ROUND NOSE ----
    ctx.arc(0, 8, 9.5, 0, 2 * math.pi)
    _fill_stroke(ctx, _rgb("#F0AF82"), INK, 3.0)

    # ---- OPTIONAL BRUISE / BANDAGE / SWEAT ----
    if bruise:
        ctx.save()
        ctx.translate(28, 18)
        ctx.scale(1.2, 0.78)
        ctx.set_source_rgba(0.82, 0.25, 0.30, 0.55)
        ctx.arc(0, 0, 12, 0, 2 * math.pi)
        ctx.fill()
        ctx.restore()
    if bandage:
        ctx.save()
        ctx.translate(26, 19)
        ctx.rotate(-0.18)
        _rrect(ctx, -17, -7, 34, 14, 5)
        _fill_stroke(ctx, (0.98, 0.97, 0.94), INK, 2.5)
        ctx.set_source_rgb(*_rgb("#E0D6C6"))
        ctx.rectangle(-6, -5, 12, 10)
        ctx.fill()
        ctx.restore()
    if sweat:
        sy = -26 + math.sin(t * 6.0) * 4.0
        ctx.move_to(34, sy)
        ctx.curve_to(43, sy + 13, 41, sy + 24, 34, sy + 24)
        ctx.curve_to(27, sy + 24, 25, sy + 13, 34, sy)
        ctx.close_path()
        _fill_stroke(ctx, _rgb("#68C5F8"), INK, 2.5)

    # ---- EXPRESSIVE MOUTH + RMS LIP-SYNC ----
    if expr == "sing" or mouth_open > 0.30:
        mh = 12.0 + 18.0 * max(mouth_open, 0.75 if expr == "sing" else 0.0)
        ctx.save()
        ctx.translate(0, 28)
        ctx.scale(1.0, mh / 18.0)
        ctx.arc(0, 0, 17, 0, 2 * math.pi)
        _fill_stroke(ctx, _rgb("#8B232B"), INK, 3.4)
        # Tongue highlight
        ctx.set_source_rgb(*_rgb("#E8666E"))
        ctx.arc(0, 7, 10, 0, math.pi)
        ctx.fill()
        ctx.restore()
    elif expr == "angry":
        # Wide shouting/grinning D-mouth like 82396.mp4 Frame 2!
        ctx.move_to(-24, 22)
        ctx.line_to(24, 22)
        ctx.curve_to(22, 44, -22, 44, -24, 22)
        ctx.close_path()
        _fill_stroke(ctx, (1.0, 1.0, 1.0), INK, 3.4)
    elif expr == "warm":
        ctx.set_source_rgb(*INK)
        ctx.set_line_width(4.0)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.arc(0, 18, 17, 0.18 * math.pi, 0.82 * math.pi)
        ctx.stroke()
    else:  # sad / worried frown
        ctx.set_source_rgb(*INK)
        ctx.set_line_width(4.0)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.arc(0, 42, 18, 1.20 * math.pi, 1.80 * math.pi)
        ctx.stroke()

    ctx.restore()  # end head


def draw_gian_v7(ctx, x, y, scale=1.0, t=0.0, action="idle", expr="sad", facing=1,
                 mouth_open=0.0, bruise=False, bandage=False, sweat=False, seed=0.0):
    bw = int(380 * scale)
    bh = int(430 * scale)

    def _draw(bctx):
        bctx.scale(scale * facing, scale)
        _draw_gian_core_v7(bctx, t, action, expr, mouth_open, bruise, bandage, sweat, seed)

    composite_as_paper_cutout(ctx, _draw, bw, bh, x, y, anchor_x=0.5, anchor_y=0.58, border_px=7)


# ============================================================================
# 2. EXACT 82396.MP4 SIDE CHARACTERS (NOBITA, JAIKO, SHIZUKA, SUNEO, VILLAIN)
# ============================================================================

def _draw_kid_core_v7(ctx, role, t, action="idle", expr="happy", seed=1.0):
    SKIN = _rgb("#FAD1B1")
    HAIR = _rgb("#1E1C22")
    breathe = math.sin(t * 2.8 + seed) * 2.0
    blink = smooth_blink_amount(t, seed)
    tremble = math.sin(t * 26.0) * 3.0 if action == "scared" else 0.0

    # Palette per character
    if role == "nobita":
        top_c, bot_c, shoe_c = _rgb("#F5CE2E"), _rgb("#2A4478"), _rgb("#3A7BD5")
    elif role == "jaiko":
        top_c, bot_c, shoe_c = _rgb("#F4EFE6"), _rgb("#DE5B6D"), _rgb("#C93A4C")
    elif role == "shizuka":
        top_c, bot_c, shoe_c = _rgb("#F279A6"), _rgb("#F279A6"), _rgb("#E05A8A")
    elif role == "suneo":
        top_c, bot_c, shoe_c = _rgb("#4DB8C4"), _rgb("#785538"), _rgb("#446699")
    else:  # villain
        top_c, bot_c, shoe_c = _rgb("#3A2B58"), _rgb("#231938"), _rgb("#191426")

    ctx.save()
    ctx.translate(tremble, breathe * 0.5)

    # Legs & shoes
    for sx in (-17, 17):
        _rrect(ctx, sx - 9, 44, 18, 42, 7)
        _fill_stroke(ctx, SKIN if role != "villain" else bot_c, INK, 3.2)
        _rrect(ctx, sx - 16, 78, 32, 17, 8)
        _fill_stroke(ctx, shoe_c, INK, 3.2)

    # Shorts / skirt
    if role in ("shizuka", "jaiko"):
        ctx.move_to(-32, 16); ctx.line_to(32, 16); ctx.line_to(44, 56); ctx.line_to(-44, 56); ctx.close_path()
        _fill_stroke(ctx, bot_c, INK, 3.4)
    else:
        _rrect(ctx, -34, 16, 68, 38, 10)
        _fill_stroke(ctx, bot_c, INK, 3.4)

    # Torso
    _rrect(ctx, -34, -58, 68, 80, 18)
    _fill_stroke(ctx, top_c, INK, 3.6)
    if role == "nobita":
        # Crisp white collar triangles
        ctx.move_to(-18, -58); ctx.line_to(0, -40); ctx.line_to(18, -58); ctx.close_path()
        _fill_stroke(ctx, (1, 1, 1), INK, 2.6)
    elif role == "villain":
        # Glowing cyan chest emblem
        _rrect(ctx, -14, -40, 28, 16, 5)
        _fill_stroke(ctx, _rgb("#38E4FF"), INK, 2.2)

    # Arms
    if action == "scared":
        _draw_arm_capsule(ctx, -34, -42, -68, -90, top_c, top_c, SKIN, w_arm=19, hand_r=13)
        _draw_arm_capsule(ctx, 34, -42, 68, -90, top_c, top_c, SKIN, w_arm=19, hand_r=13)
    elif action == "cover_ears":
        _draw_arm_capsule(ctx, -34, -42, -46, -104, top_c, top_c, SKIN, w_arm=19, hand_r=13)
        _draw_arm_capsule(ctx, 34, -42, 46, -104, top_c, top_c, SKIN, w_arm=19, hand_r=13)
    elif action == "wave":
        wv = math.sin(t * 7.5) * 14.0
        _draw_arm_capsule(ctx, -34, -42, -52, 8, top_c, top_c, SKIN, w_arm=19, hand_r=13)
        _draw_arm_capsule(ctx, 34, -42, 70, -82 + wv, top_c, top_c, SKIN, w_arm=19, hand_r=13)
    elif action == "point_laser":
        _draw_arm_capsule(ctx, -34, -42, -48, 8, top_c, top_c, SKIN, w_arm=20, hand_r=13)
        _draw_arm_capsule(ctx, 34, -42, 92, -42, top_c, top_c, SKIN, w_arm=20, hand_r=14)
    else:
        _draw_arm_capsule(ctx, -34, -42, -46, 12, top_c, top_c, SKIN, w_arm=19, hand_r=13)
        _draw_arm_capsule(ctx, 34, -42, 46, 12, top_c, top_c, SKIN, w_arm=19, hand_r=13)

    # Head
    hy = -104
    ctx.save()
    ctx.translate(0, hy)
    if role == "shizuka":
        for px in (-48, 48):
            ctx.arc(px, -4, 15, 0, 2 * math.pi)
            _fill_stroke(ctx, HAIR, INK, 3.0)
    # Ears
    for ex in (-42, 42):
        ctx.arc(ex, 4, 10, 0, 2 * math.pi)
        _fill_stroke(ctx, SKIN, INK, 3.0)
    # Round anime head
    ctx.arc(0, 0, 44, 0, 2 * math.pi)
    _fill_stroke(ctx, SKIN, INK, 3.6)

    # Hair per role
    if role == "jaiko":
        # Bob hair + cute red beret!
        ctx.arc(0, -8, 44, math.pi * 0.95, math.pi * 2.05)
        _fill_stroke(ctx, HAIR, INK, 3.0)
        ctx.save()
        ctx.translate(0, -36)
        ctx.scale(1.25, 0.55)
        ctx.arc(0, 0, 34, 0, 2 * math.pi)
        _fill_stroke(ctx, _rgb("#E05A78"), INK, 3.2)
        ctx.restore()
    elif role == "suneo":
        # Iconic pointed forward spikes
        ctx.move_to(-44, -8)
        ctx.curve_to(-40, -48, 10, -52, 54, -28)
        ctx.line_to(38, -14); ctx.line_to(52, -4); ctx.line_to(34, 0)
        ctx.curve_to(12, -24, -22, -24, -44, -8)
        ctx.close_path()
        _fill_stroke(ctx, HAIR, INK, 3.0)
    else:
        ctx.arc(0, -8, 44, math.pi * 1.02, math.pi * 1.98)
        ctx.close_path()
        _fill_stroke(ctx, HAIR, INK, 3.0)

    # Eyes + blinking
    if expr in ("warm", "happy") and blink < 0.5:
        for ex in (-14, 14):
            if role == "nobita":
                ctx.arc(ex, 0, 13, 0, 2 * math.pi)
                _fill_stroke(ctx, (1, 1, 1), INK, 2.8)
            ctx.set_source_rgb(*INK)
            ctx.set_line_width(3.2)
            ctx.arc(ex, 2, 6, math.pi * 1.15, math.pi * 1.85)
            ctx.stroke()
    elif expr == "tight_shut" or blink > 0.72:
        for ex in (-14, 14):
            ctx.set_source_rgb(*INK)
            ctx.set_line_width(3.4)
            ctx.move_to(ex - 8, 0); ctx.line_to(ex + 8, 0); ctx.stroke()
    else:
        for ex in (-14, 14):
            ctx.arc(ex, 0, 12 if role == "nobita" else 8, 0, 2 * math.pi)
            _fill_stroke(ctx, (1, 1, 1), INK, 2.8)
            ctx.arc(ex, 0, 3.5, 0, 2 * math.pi)
            ctx.set_source_rgb(*INK)
            ctx.fill()
    if role == "nobita":
        # Glasses bridge
        ctx.set_source_rgb(*INK)
        ctx.set_line_width(2.8)
        ctx.move_to(-2, 0); ctx.line_to(2, 0); ctx.stroke()

    # Mouth
    if expr == "shock":
        ctx.arc(0, 22, 9, 0, 2 * math.pi)
        _fill_stroke(ctx, _rgb("#992B34"), INK, 2.8)
    elif expr in ("happy", "warm"):
        ctx.set_source_rgb(*INK)
        ctx.set_line_width(3.4)
        ctx.arc(0, 14, 11, 0.18 * math.pi, 0.82 * math.pi)
        ctx.stroke()
    else:
        ctx.set_source_rgb(*INK)
        ctx.set_line_width(3.2)
        ctx.arc(0, 26, 9, 1.2 * math.pi, 1.8 * math.pi)
        ctx.stroke()

    ctx.restore()  # head
    ctx.restore()


def draw_kid_v7(ctx, role, x, y, scale=1.0, t=0.0, action="idle", expr="happy", facing=1, seed=1.0):
    bw = int(260 * scale)
    bh = int(320 * scale)

    def _draw(bctx):
        bctx.scale(scale * facing, scale)
        _draw_kid_core_v7(bctx, role, t, action, expr, seed)

    composite_as_paper_cutout(ctx, _draw, bw, bh, x, y, anchor_x=0.5, anchor_y=0.60, border_px=6)


# ============================================================================
# 3. 3D PERSPECTIVE CONCRETE PIPES (EXACT 82396.MP4 FRAME 1!)
# ============================================================================

def draw_concrete_pipes_3d_v7(ctx, x, y, scale=1.0):
    """3 huge perspective-shaded 3D concrete pipes with seamless white cutout border."""
    bw = int(760 * scale)
    bh = int(420 * scale)

    def _draw_one_pipe(bctx, cx, cy, r=92, dx=-72, dy=-22):
        # Cylindrical barrel body going diagonally back-left
        grad = cairo.LinearGradient(cx + dx, cy + dy - r, cx, cy + r)
        grad.add_color_stop_rgb(0.0, *_rgb("#AEB5BE"))
        grad.add_color_stop_rgb(0.45, *_rgb("#8D95A0"))
        grad.add_color_stop_rgb(1.0, *_rgb("#69717C"))
        bctx.move_to(cx + dx, cy + dy - r)
        bctx.line_to(cx, cy - r)
        bctx.arc(cx, cy, r, -math.pi / 2, math.pi / 2)
        bctx.line_to(cx + dx, cy + dy + r)
        bctx.arc(cx + dx, cy + dy, r, math.pi / 2, 3 * math.pi / 2)
        bctx.close_path()
        bctx.set_source(grad)
        bctx.fill_preserve()
        bctx.set_source_rgb(*INK)
        bctx.set_line_width(4.2)
        bctx.stroke()

        # Front circular concrete rim
        bctx.arc(cx, cy, r, 0, 2 * math.pi)
        _fill_stroke(bctx, _rgb("#B6BDC6"), INK, 4.2)
        # Deep dark hollow tunnel interior
        bctx.arc(cx, cy, r * 0.76, 0, 2 * math.pi)
        _fill_stroke(bctx, _rgb("#4B515B"), INK, 3.6)
        # Inner depth crescent highlight
        bctx.save()
        bctx.arc(cx, cy, r * 0.74, 0, 2 * math.pi)
        bctx.clip()
        bctx.arc(cx + 18, cy + 14, r * 0.74, 0, 2 * math.pi)
        bctx.set_source_rgb(*_rgb("#68707C"))
        bctx.fill()
        bctx.restore()

    def _draw(bctx):
        bctx.scale(scale, scale)
        # Bottom left & bottom right pipes
        _draw_one_pipe(bctx, -84, 72, r=88, dx=-76, dy=-20)
        _draw_one_pipe(bctx, 118, 72, r=88, dx=-76, dy=-20)
        # Top center pipe resting on the bottom two
        _draw_one_pipe(bctx, 18, -68, r=88, dx=-76, dy=-20)

    composite_as_paper_cutout(ctx, _draw, bw, bh, x, y, anchor_x=0.5, anchor_y=0.5, border_px=7)


# ============================================================================
# 4. LARGE DETAILED DELIVERY BICYCLE + PEDALING GIAN (EXACT 82396.MP4 FRAME 5!)
# ============================================================================

def draw_bicycle_gian_v7(ctx, x, y, scale=1.0, t=0.0):
    bw = int(520 * scale)
    bh = int(420 * scale)
    wheel_ang = t * 9.5
    pedal_ang = t * 8.0
    blink = smooth_blink_amount(t, seed=5.5)

    def _wheel(bctx, wx, wy, r=66):
        # Tire
        bctx.arc(wx, wy, r, 0, 2 * math.pi)
        bctx.set_source_rgb(*_rgb("#2C3038"))
        bctx.set_line_width(14.0)
        bctx.stroke()
        # Metallic rim
        bctx.arc(wx, wy, r - 6, 0, 2 * math.pi)
        bctx.set_source_rgb(*_rgb("#DCE2EA"))
        bctx.set_line_width(4.0)
        bctx.stroke()
        # Spinning spokes
        bctx.set_source_rgb(*_rgb("#C4CCD6"))
        bctx.set_line_width(2.4)
        for k in range(10):
            a = wheel_ang + k * (math.pi / 5.0)
            bctx.move_to(wx, wy)
            bctx.line_to(wx + math.cos(a) * (r - 8), wy + math.sin(a) * (r - 8))
            bctx.stroke()
        # Hub
        bctx.arc(wx, wy, 9, 0, 2 * math.pi)
        _fill_stroke(bctx, _rgb("#5A6470"), INK, 3.0)

    def _draw(bctx):
        bctx.scale(scale, scale)
        # Wheels
        _wheel(bctx, -112, 86, 66)
        _wheel(bctx, 118, 86, 66)

        # Bicycle steel frame
        bctx.set_source_rgb(*_rgb("#485568"))
        bctx.set_line_width(9.0)
        bctx.set_line_cap(cairo.LINE_CAP_ROUND)
        bctx.set_line_join(cairo.LINE_JOIN_ROUND)
        # Main triangle + fork + rear rack
        bctx.move_to(-112, 86); bctx.line_to(-18, 84); bctx.line_to(-48, -2); bctx.close_path(); bctx.stroke()
        bctx.move_to(-18, 84); bctx.line_to(84, -8); bctx.line_to(-48, -2); bctx.stroke()
        bctx.move_to(118, 86); bctx.line_to(80, -34); bctx.line_to(54, -38); bctx.stroke()
        # Rear cargo rack
        bctx.move_to(-168, 4); bctx.line_to(-52, 4); bctx.stroke()
        bctx.move_to(-112, 86); bctx.line_to(-146, 4); bctx.stroke()

        # Front wire basket
        bctx.move_to(90, -28); bctx.line_to(148, -28); bctx.line_to(138, 22); bctx.line_to(96, 22); bctx.close_path()
        _fill_stroke(bctx, _rgb("#687484"), INK, 3.4)

        # Stacked delivery cardboard boxes on rear rack
        for by_off in (-58, -114):
            _rrect(bctx, -172, by_off, 108, 60, 6)
            _fill_stroke(bctx, _rgb("#C5935A"), INK, 3.8)
            bctx.set_source_rgb(*_rgb("#A6753E"))
            bctx.rectangle(-132, by_off + 2, 28, 24)
            bctx.fill()

        # Gian's pedaling leg (blue pants + sneaker)
        px = -18 + math.cos(pedal_ang) * 26
        py = 84 + math.sin(pedal_ang) * 24
        bctx.set_source_rgb(*_rgb("#2A6DBB"))
        bctx.set_line_width(30.0)
        bctx.set_line_cap(cairo.LINE_CAP_ROUND)
        bctx.move_to(-32, -8); bctx.line_to(10, 34); bctx.line_to(px, py); bctx.stroke()
        bctx.set_source_rgb(*INK)
        bctx.set_line_width(3.5)
        _rrect(bctx, px - 18, py - 8, 42, 20, 9)
        _fill_stroke(bctx, (0.96, 0.97, 0.99), INK, 3.4)

        # Gian leaning forward torso (orange + white stripe)
        bctx.save()
        bctx.translate(-12, -46)
        bctx.rotate(0.28)
        _rrect(bctx, -44, -46, 88, 92, 34)
        _fill_stroke(bctx, _rgb("#F59B1A"), INK, 4.0)
        bctx.set_source_rgb(0.99, 0.99, 0.99)
        bctx.rectangle(-42, -8, 84, 24)
        bctx.fill()
        bctx.set_source_rgb(*INK); bctx.set_line_width(3.0)
        bctx.move_to(-42, -8); bctx.line_to(42, -8); bctx.stroke()
        bctx.move_to(-42, 16); bctx.line_to(42, 16); bctx.stroke()
        bctx.restore()

        # Arm reaching handlebars
        _draw_arm_capsule(bctx, -6, -64, 58, -36, _rgb("#F59B1A"), _rgb("#D47A0B"), _rgb("#F6C39B"), w_arm=28, hand_r=18)

        # Gian side/3-4 head (determined clenched teeth + blinking!)
        bctx.save()
        bctx.translate(16, -124)
        bctx.arc(0, 0, 44, 0, 2 * math.pi)
        _fill_stroke(bctx, _rgb("#F6C39B"), INK, 4.0)
        # Hair
        bctx.arc(-4, -8, 44, math.pi * 0.85, math.pi * 1.92)
        bctx.close_path()
        _fill_stroke(bctx, _rgb("#1E1C22"), INK, 3.2)
        # Eyes + blink
        for ex in (10, 28):
            bctx.arc(ex, -4, 7.5, 0, 2 * math.pi)
            _fill_stroke(bctx, (1, 1, 1), INK, 2.6)
            if blink < 0.72:
                bctx.arc(ex + 2, -4, 3.2, 0, 2 * math.pi)
                bctx.set_source_rgb(*INK)
                bctx.fill()
            else:
                bctx.set_source_rgb(*_rgb("#F6C39B"))
                bctx.arc(ex, -4, 8, 0, 2 * math.pi); bctx.fill()
                bctx.set_source_rgb(*INK); bctx.set_line_width(2.8)
                bctx.move_to(ex - 7, -4); bctx.line_to(ex + 7, -4); bctx.stroke()
        # Determined brow
        bctx.set_source_rgb(*INK); bctx.set_line_width(4.2)
        bctx.move_to(4, -18); bctx.line_to(34, -12); bctx.stroke()
        # Nose
        bctx.arc(28, 7, 7, 0, 2 * math.pi)
        _fill_stroke(bctx, _rgb("#F0AF82"), INK, 2.6)
        # Clenched determined teeth
        _rrect(bctx, 6, 17, 26, 13, 5)
        _fill_stroke(bctx, (1, 1, 1), INK, 2.8)
        bctx.restore()

    composite_as_paper_cutout(ctx, _draw, bw, bh, x, y, anchor_x=0.5, anchor_y=0.52, border_px=7)


# ============================================================================
# 5. CINEMATIC JAPANESE ARCHITECTURAL BACKGROUNDS (EXACT 82396.MP4 LOOK!)
# ============================================================================

def build_park_bg_v7(w=1080, h=1920, mode="day"):
    """Rich Japanese neighborhood park / street with concrete wall, glowing windows, streetlights & textured ground."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)

    # Sky gradient
    sky = cairo.LinearGradient(0, 0, 0, h * 0.56)
    if mode == "day":
        sky.add_color_stop_rgb(0.0, *_rgb("#63A4E6"))
        sky.add_color_stop_rgb(1.0, *_rgb("#D4ECFF"))
    elif mode == "rain":
        sky.add_color_stop_rgb(0.0, *_rgb("#2B3048"))
        sky.add_color_stop_rgb(1.0, *_rgb("#665B7A"))
    else:  # dusk
        sky.add_color_stop_rgb(0.0, *_rgb("#4B3F6B"))
        sky.add_color_stop_rgb(0.55, *_rgb("#B8766A"))
        sky.add_color_stop_rgb(1.0, *_rgb("#E8AE7D"))
    ctx.set_source(sky)
    ctx.rectangle(0, 0, w, h)
    ctx.fill()

    # Soft stylized clouds
    cloud_col = (1.0, 1.0, 1.0, 0.72) if mode == "day" else (0.76, 0.70, 0.80, 0.35)
    for cx, cy, rx, ry in [(190, 210, 140, 32), (560, 130, 175, 36), (920, 230, 145, 30)]:
        ctx.save()
        ctx.translate(cx, cy); ctx.scale(1.0, ry / rx)
        ctx.set_source_rgba(*cloud_col)
        ctx.arc(0, 0, rx, 0, 2 * math.pi)
        ctx.fill()
        ctx.restore()

    # Japanese 2-story houses with sloped roofs & glowing paned windows
    win_glow = _rgb("#FCE286") if mode != "day" else _rgb("#B2D8F2")
    houses = [
        (-40, 620, 380, 340, _rgb("#D8725A"), _rgb("#F0E6D8")),
        (330, 580, 410, 380, _rgb("#4F5E72"), _rgb("#EDE5D6")),
        (730, 600, 390, 360, _rgb("#5E6E80"), _rgb("#EAE0CF")),
    ]
    for hx, hy, hw, hh, roof_c, wall_c in houses:
        # Roof
        ctx.move_to(hx - 24, hy + 80); ctx.line_to(hx + hw / 2, hy - 55); ctx.line_to(hx + hw + 24, hy + 80); ctx.close_path()
        _fill_stroke(ctx, roof_c, INK, 4.0)
        # Wall
        ctx.rectangle(hx, hy + 80, hw, hh)
        _fill_stroke(ctx, wall_c, INK, 4.0)
        # Paned windows
        for wx in (hx + 48, hx + hw - 148):
            ctx.rectangle(wx, hy + 130, 96, 108)
            _fill_stroke(ctx, win_glow, INK, 3.6)
            ctx.set_source_rgb(*INK); ctx.set_line_width(3.0)
            ctx.move_to(wx + 48, hy + 130); ctx.line_to(wx + 48, hy + 238); ctx.stroke()
            ctx.move_to(wx, hy + 184); ctx.line_to(wx + 96, hy + 184); ctx.stroke()

    # Lush rounded painterly trees (like 82396.mp4 Frame 1 & 2)
    trees = [(18, 420, 145, _rgb("#D99A9E")), (540, 380, 195, _rgb("#68A357")), (960, 480, 130, _rgb("#5A934D"))]
    for tx, ty, tr, tcol in trees:
        ctx.rectangle(tx - 20, ty + tr - 30, 40, 520)
        _fill_stroke(ctx, _rgb("#755846"), INK, 3.6)
        ctx.arc(tx, ty, tr, 0, 2 * math.pi)
        _fill_stroke(ctx, tcol, INK, 4.0)
        # Subtle sunlight highlight on upper tree canopy
        ctx.set_source_rgba(1.0, 1.0, 0.88, 0.16)
        ctx.arc(tx - tr * 0.2, ty - tr * 0.25, tr * 0.62, 0, 2 * math.pi)
        ctx.fill()

    # Concrete block boundary wall with vertical pillars!
    wall_y = 955
    ctx.rectangle(0, wall_y, w, 170)
    _fill_stroke(ctx, _rgb("#A6ABB2") if mode == "day" else _rgb("#6F7482"), INK, 3.8)
    ctx.set_source_rgba(0.15, 0.16, 0.20, 0.35)
    ctx.set_line_width(2.5)
    for row in range(1, 4):
        ctx.move_to(0, wall_y + row * 42); ctx.line_to(w, wall_y + row * 42); ctx.stroke()
    for col in range(0, w, 180):
        ctx.rectangle(col, wall_y - 12, 26, 184)
        _fill_stroke(ctx, _rgb("#90969F") if mode == "day" else _rgb("#5E6472"), INK, 3.2)

    if mode == "rain":
        # Utility poles + power lines + warm glowing streetlights (exact 82396.mp4 Frame 5!)
        for px in (95, 985):
            ctx.rectangle(px - 12, 410, 24, 780)
            _fill_stroke(ctx, _rgb("#484654"), INK, 3.2)
            # Lamp arm + warm glowing bulb
            lx = px + 95 if px < 500 else px - 95
            ctx.set_source_rgb(*_rgb("#3A3844")); ctx.set_line_width(7.0)
            ctx.move_to(px, 570); ctx.line_to(lx, 590); ctx.stroke()
            # Warm radial glow halo
            g = cairo.RadialGradient(lx, 598, 6, lx, 598, 86)
            g.add_color_stop_rgba(0.0, 1.0, 0.92, 0.55, 0.95)
            g.add_color_stop_rgba(1.0, 1.0, 0.78, 0.30, 0.0)
            ctx.set_source(g); ctx.arc(lx, 598, 86, 0, 2 * math.pi); ctx.fill()
        # Power lines
        ctx.set_source_rgba(0.12, 0.12, 0.16, 0.55); ctx.set_line_width(3.0)
        for wy in (455, 495):
            ctx.move_to(0, wy); ctx.curve_to(360, wy + 34, 720, wy + 34, w, wy); ctx.stroke()

        # Wet paved asphalt road + white lane line
        _add_textured_ground(ctx, w, h, 1125, _rgb("#565A66"), _rgb("#373B46"), seed=55)
        ctx.set_source_rgba(0.92, 0.93, 0.96, 0.65)
        ctx.rectangle(0, 1210, w, 12)
        ctx.fill()
    else:
        # Green grass verge + textured sandy park ground
        ctx.rectangle(0, 1125, w, 68)
        _fill_stroke(ctx, _rgb("#6EA058") if mode == "day" else _rgb("#4B6D44"), INK, 3.2)
        g_top = _rgb("#D4B894") if mode == "day" else _rgb("#9A816B")
        g_bot = _rgb("#B29472") if mode == "day" else _rgb("#6D594B")
        _add_textured_ground(ctx, w, h, 1193, g_top, g_bot, seed=12)

    return blur_cairo_surface(surf, radius=4.2)


def build_goda_store_bg_v7(w=1080, h=1920):
    """Authentic Goda Store (剛田 雑貨店) wooden exterior, scalloped green awning, glass lattice doors & stacked boxes."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)

    # Dark wooden upper facade with horizontal planks
    ctx.set_source_rgb(*_rgb("#685649"))
    ctx.rectangle(0, 0, w, 580)
    ctx.fill()
    ctx.set_source_rgba(0.18, 0.14, 0.11, 0.45); ctx.set_line_width(3.0)
    for py in range(40, 580, 52):
        ctx.move_to(0, py); ctx.line_to(w, py); ctx.stroke()

    # Upper windows behind sign
    for wx in (40, w - 210):
        ctx.rectangle(wx, 40, 170, 200)
        _fill_stroke(ctx, _rgb("#4E6680"), INK, 3.6)

    # Shop interior + sliding glass lattice doors
    ctx.set_source_rgb(*_rgb("#5D5147"))
    ctx.rectangle(0, 580, w, 740)
    ctx.fill()
    # Warm interior shelves / posters
    for px in (540, 740):
        _rrect(ctx, px, 720, 92, 116, 6)
        _fill_stroke(ctx, _rgb("#E8DEC8"), INK, 3.0)
    # Left & right sliding glass lattice panels
    for gx in (0, w - 230):
        ctx.rectangle(gx, 580, 230, 740)
        _fill_stroke(ctx, _rgb("#5A7A9C"), INK, 4.0)
        ctx.set_source_rgb(*_rgb("#4A3A2E")); ctx.set_line_width(6.0)
        for ry in range(680, 1320, 120):
            ctx.move_to(gx, ry); ctx.line_to(gx + 230, ry); ctx.stroke()
        ctx.move_to(gx + 115, 580); ctx.line_to(gx + 115, 1320); ctx.stroke()

    # Scalloped wavy green awning with cast shadow!
    ctx.set_source_rgba(0.08, 0.06, 0.05, 0.35)
    ctx.rectangle(0, 595, w, 38)
    ctx.fill()
    ctx.set_source_rgb(*_rgb("#4E7D44"))
    ctx.rectangle(0, 495, w, 92)
    ctx.fill()
    for sx in range(0, w + 90, 90):
        ctx.arc(sx + 45, 585, 45, 0, math.pi)
        _fill_stroke(ctx, _rgb("#5D9151") if (sx // 90) % 2 == 0 else _rgb("#4A7740"), INK, 3.2)

    # Framed signboard: "剛田 雑貨店" / "GODA STORE"
    _rrect(ctx, 90, 220, w - 180, 195, 12)
    _fill_stroke(ctx, _rgb("#EFECE2"), INK, 6.0)
    _rrect(ctx, 108, 238, w - 216, 159, 6)
    _fill_stroke(ctx, None, _rgb("#5A5650"), 3.0)

    # Textured concrete store sidewalk
    _add_textured_ground(ctx, w, h, 1320, _rgb("#8C877E"), _rgb("#6C675E"), seed=33)

    # Stacked cardboard boxes on left & right foreground
    for bx, by_list in [(110, [1180, 1060, 940]), (810, [1180, 1060])]:
        for by in by_list:
            _rrect(ctx, bx, by, 185, 118, 6)
            _fill_stroke(ctx, _rgb("#B5844E"), INK, 4.0)
            ctx.set_source_rgb(*_rgb("#946636"))
            ctx.rectangle(bx + 76, by + 4, 34, 42)
            ctx.fill()

    # Render bold crisp store sign text using PIL (supports CJK or bold Latin cleanly)
    im = _cairo_to_pil(surf)
    draw = ImageDraw.Draw(im)
    font_candidates = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/remy-style-packs/Montserrat-Bold.ttf",
    ]
    font_path = next((p for p in font_candidates if os.path.exists(p)), None)
    text_str = "剛田 雑貨店" if (font_path and "CJK" in font_path) else "GODA STORE"
    fnt = ImageFont.truetype(font_path, 96) if font_path else ImageFont.load_default()
    tb = draw.textbbox((0, 0), text_str, font=fnt)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    draw.text(((w - tw) // 2, 318 - th // 2 - tb[1]), text_str, fill=(32, 30, 36, 255), font=fnt)
    return _pil_to_cairo(im.filter(ImageFilter.GaussianBlur(radius=2.6)))


def build_tatami_bg_v7(w=1080, h=1920):
    """Authentic warm Japanese tatami room with fusuma sliding doors, hanging lamp & woven mats."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)

    # Warm muted cream/olive plaster wall
    wall = cairo.LinearGradient(0, 0, 0, 1340)
    wall.add_color_stop_rgb(0.0, *_rgb("#7D735E"))
    wall.add_color_stop_rgb(1.0, *_rgb("#B2A78D"))
    ctx.set_source(wall); ctx.rectangle(0, 0, w, 1340); ctx.fill()

    # Wooden ceiling trim & crossbeam
    ctx.set_source_rgb(*_rgb("#614B38"))
    ctx.rectangle(0, 0, w, 110); ctx.fill()
    ctx.rectangle(0, 320, w, 34); ctx.fill()

    # Left wood-framed frosted window
    ctx.rectangle(0, 354, 240, 880)
    _fill_stroke(ctx, _rgb("#5A6878"), INK, 4.0)
    ctx.set_source_rgb(*_rgb("#5A4534")); ctx.set_line_width(8.0)
    for gy in range(470, 1200, 130):
        ctx.move_to(0, gy); ctx.line_to(240, gy); ctx.stroke()

    # Tall twin fusuma sliding doors with circular dark handles (exact Frame 4!)
    for dx in (350, 650):
        ctx.rectangle(dx, 354, 300, 986)
        _fill_stroke(ctx, _rgb("#DDD5BF"), _rgb("#6A5542"), 7.0)
    # Circular pull handles
    ctx.arc(616, 910, 15, 0, 2 * math.pi); _fill_stroke(ctx, _rgb("#4A3C30"), INK, 2.5)
    ctx.arc(684, 910, 15, 0, 2 * math.pi); _fill_stroke(ctx, _rgb("#4A3C30"), INK, 2.5)

    # Hanging geometric ceiling lamp with warm radial glow
    ctx.set_source_rgb(*_rgb("#3C322A")); ctx.set_line_width(5.0)
    ctx.move_to(540, 0); ctx.line_to(540, 220); ctx.stroke()
    g = cairo.RadialGradient(540, 260, 12, 540, 260, 280)
    g.add_color_stop_rgba(0.0, 1.0, 0.94, 0.70, 0.65)
    g.add_color_stop_rgba(1.0, 1.0, 0.85, 0.45, 0.0)
    ctx.set_source(g); ctx.arc(540, 260, 280, 0, 2 * math.pi); ctx.fill()
    ctx.move_to(470, 270); ctx.line_to(512, 214); ctx.line_to(568, 214); ctx.line_to(610, 270); ctx.close_path()
    _fill_stroke(ctx, _rgb("#F2E5B8"), _rgb("#6A5542"), 4.0)

    # Woven tatami mat floor
    _add_textured_ground(ctx, w, h, 1340, _rgb("#9C9C74"), _rgb("#7A7A58"), seed=44)
    # Dark green tatami border strips
    ctx.set_source_rgb(*_rgb("#48543D"))
    ctx.rectangle(0, 1340, w, 18); ctx.fill()
    ctx.rectangle(532, 1340, 16, h - 1340); ctx.fill()

    return blur_cairo_surface(surf, radius=3.5)


def build_scifi_bg_v7(w=1080, h=1920):
    """Dramatic Sci-Fi movie control room with glowing radar screen, console & floor perspective."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)

    bg = cairo.LinearGradient(0, 0, 0, h)
    bg.add_color_stop_rgb(0.0, *_rgb("#131C30"))
    bg.add_color_stop_rgb(0.65, *_rgb("#1E2D4A"))
    bg.add_color_stop_rgb(1.0, *_rgb("#121928"))
    ctx.set_source(bg); ctx.rectangle(0, 0, w, h); ctx.fill()

    # Tall metallic side pillars
    for px in (40, w - 210):
        _rrect(ctx, px, 220, 170, 960, 14)
        _fill_stroke(ctx, _rgb("#2A4166"), _rgb("#4B74A6"), 3.5)

    # Big glowing central radar/command monitor
    _rrect(ctx, 250, 260, 580, 360, 16)
    _fill_stroke(ctx, _rgb("#16324F"), _rgb("#4EE2FF"), 4.5)
    ctx.set_source_rgba(0.30, 0.88, 1.0, 0.30); ctx.set_line_width(3.0)
    for r in (60, 110, 155):
        ctx.arc(540, 440, r, 0, 2 * math.pi); ctx.stroke()
    # Alert red blip
    ctx.arc(595, 410, 12, 0, 2 * math.pi); ctx.set_source_rgb(1.0, 0.25, 0.25); ctx.fill()

    # Console strip with glowing buttons
    _rrect(ctx, 240, 680, 600, 120, 12)
    _fill_stroke(ctx, _rgb("#243652"), _rgb("#4B74A6"), 3.2)
    for idx, col in enumerate(["#FF4B4B", "#FFD147", "#42E87B", "#3CE0FF", "#FF4B4B", "#FFD147"]):
        _rrect(ctx, 285 + idx * 88, 718, 52, 34, 6)
        _fill_stroke(ctx, _rgb(col), INK, 2.2)

    # Sci-fi metallic floor
    _add_textured_ground(ctx, w, h, 1240, _rgb("#263348"), _rgb("#151D2B"), seed=77)
    return blur_cairo_surface(surf, radius=3.2)


def build_sunset_beach_bg_v7(w=1080, h=1920):
    """Golden sunset ocean beach with glowing sun bloom, sunset clouds, palm fronds, sailboat & sandy beach."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)

    # Rich warm sunset sky
    sky = cairo.LinearGradient(0, 0, 0, 1080)
    sky.add_color_stop_rgb(0.0, *_rgb("#534978"))
    sky.add_color_stop_rgb(0.45, *_rgb("#C26E65"))
    sky.add_color_stop_rgb(0.82, *_rgb("#F2A65A"))
    sky.add_color_stop_rgb(1.0, *_rgb("#FCE08B"))
    ctx.set_source(sky); ctx.rectangle(0, 0, w, 1080); ctx.fill()

    # Glowing radial sun bloom
    g = cairo.RadialGradient(540, 860, 20, 540, 860, 380)
    g.add_color_stop_rgba(0.0, 1.0, 0.98, 0.86, 0.95)
    g.add_color_stop_rgba(0.35, 1.0, 0.84, 0.45, 0.55)
    g.add_color_stop_rgba(1.0, 1.0, 0.65, 0.30, 0.0)
    ctx.set_source(g); ctx.arc(540, 860, 380, 0, 2 * math.pi); ctx.fill()

    # Stylized sunset clouds with bright golden undersides (exact Frame 6!)
    for cx, cy, rx, ry in [(150, 420, 190, 52), (560, 280, 210, 55), (930, 450, 200, 52)]:
        ctx.save()
        ctx.translate(cx, cy); ctx.scale(1.0, ry / rx)
        ctx.set_source_rgba(0.45, 0.36, 0.52, 0.55)
        ctx.arc(0, -8, rx, 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgba(1.0, 0.88, 0.55, 0.72)
        ctx.arc(0, 12, rx * 0.86, 0, math.pi); ctx.fill()
        ctx.restore()

    # Ocean water
    sea = cairo.LinearGradient(0, 1080, 0, 1320)
    sea.add_color_stop_rgb(0.0, *_rgb("#B47664"))
    sea.add_color_stop_rgb(1.0, *_rgb("#8D675E"))
    ctx.set_source(sea); ctx.rectangle(0, 1080, w, 240); ctx.fill()

    # Shimmering sun reflection bars on ocean
    ctx.set_source_rgba(1.0, 0.92, 0.65, 0.70)
    for idx in range(7):
        bw = 180 - idx * 20
        ctx.rectangle(540 - bw / 2, 1095 + idx * 24, bw, 10)
        ctx.fill()

    # Distant sailboat silhouette
    ctx.set_source_rgb(*_rgb("#5A4A48"))
    ctx.move_to(840, 1082); ctx.line_to(900, 1082); ctx.line_to(888, 1096); ctx.line_to(852, 1096); ctx.close_path(); ctx.fill()
    ctx.move_to(870, 1078); ctx.line_to(870, 1012); ctx.line_to(894, 1078); ctx.close_path(); ctx.fill()

    # Tropical palm fronds framing left & right edges (exact Frame 6!)
    for side in (-1, 1):
        ox = 0 if side == -1 else w
        for ang_deg in (-38, -14, 10, 32):
            ang = math.radians(ang_deg) if side == -1 else math.radians(180 - ang_deg)
            ctx.save()
            ctx.translate(ox, 1060)
            ctx.rotate(ang)
            ctx.move_to(0, 0)
            ctx.curve_to(65, -26, 130, -18, 185, 8)
            ctx.curve_to(125, 22, 65, 18, 0, 0)
            ctx.close_path()
            _fill_stroke(ctx, _rgb("#5A7E3E"), INK, 3.0)
            ctx.restore()

    # Warm sandy beach foreground
    _add_textured_ground(ctx, w, h, 1320, _rgb("#D9BE8F"), _rgb("#B3966A"), seed=88)
    return blur_cairo_surface(surf, radius=2.6)
