"""
vector_rig_v6.py — Pro 2D Code-Animated Vector Paper-Cutout Engine (V6.0)
100% Pure Code (ZERO AI static image slideshows), engineered to match 2d-king (Gian 82396 / Nobita 82389):
  1. True Silhouette White Paper-Cutout Border via alpha dilation (zero limb joint seams!) + soft drop shadow.
  2. Cinematic Background Depth-of-Field Gaussian Blur (sharp foreground characters/pipes/props over soft BG).
  3. Natural Smooth Eyelid Blinking (asynchronous per character) + breathing + RMS mouth lip-sync.
  4. Exact Iconic Character Proportions + 2-Joint Articulated Arms (shoulder + elbow) for sitting on pipes,
     wiping sweat, handing a sketchbook, pedaling a spoked bicycle in rain, shielding from laser, holding hands.
  5. High-Detail Coded Locations: Neighborhood Park + 3 Pipes, Goda Store + Boxes, Tatami Room,
     Rainy Street + Scrolling Bicycle, Sci-Fi Movie Control Room, Golden Sunset Ocean Beach.
"""

import math
import cairo
import numpy as np
from PIL import Image, ImageFilter

INK = (0.13, 0.12, 0.15)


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


def _cairo_to_pil(surf: cairo.ImageSurface) -> Image.Image:
    w, h = surf.get_width(), surf.get_height()
    arr = np.frombuffer(surf.get_data(), dtype=np.uint8).reshape((h, w, 4)).copy()
    # BGRA premultiplied -> RGBA straight
    a = arr[:, :, 3:4].astype(np.float32) / 255.0
    rgb = arr[:, :, [2, 1, 0]].astype(np.float32)
    mask = a > 1e-4
    rgb = np.where(mask, np.clip(rgb / np.maximum(a, 1e-4), 0, 255), 0).astype(np.uint8)
    rgba = np.concatenate([rgb, arr[:, :, 3:4]], axis=2)
    return Image.fromarray(rgba, mode="RGBA")


def _pil_to_cairo(im: Image.Image) -> cairo.ImageSurface:
    im = im.convert("RGBA")
    arr = np.array(im, dtype=np.uint8)
    a = arr[:, :, 3:4].astype(np.float32) / 255.0
    bgra = np.empty_like(arr)
    bgra[:, :, 0] = (arr[:, :, 2] * a[:, :, 0]).astype(np.uint8)
    bgra[:, :, 1] = (arr[:, :, 1] * a[:, :, 0]).astype(np.uint8)
    bgra[:, :, 2] = (arr[:, :, 0] * a[:, :, 0]).astype(np.uint8)
    bgra[:, :, 3] = arr[:, :, 3]
    surf = cairo.ImageSurface.create_for_data(bytearray(bgra.tobytes()), cairo.FORMAT_ARGB32, im.width, im.height)
    return surf


def blur_cairo_surface(surf: cairo.ImageSurface, radius: float = 4.5) -> cairo.ImageSurface:
    """Applies cinematic Depth-of-Field Gaussian blur to a background Cairo surface."""
    if radius <= 0.1:
        return surf
    im = _cairo_to_pil(surf).convert("RGB").filter(ImageFilter.GaussianBlur(radius=radius))
    return _pil_to_cairo(im.convert("RGBA"))


def composite_as_paper_cutout(
    dst_ctx: cairo.Context,
    draw_fn,
    box_w: int,
    box_h: int,
    dst_x: float,
    dst_y: float,
    anchor_x: float = 0.5,
    anchor_y: float = 0.85,
    border_px: int = 5,
    shadow_dx: int = 6,
    shadow_dy: int = 8,
    shadow_alpha: float = 0.28,
):
    """
    Renders draw_fn onto an offscreen transparent surface, then wraps the ENTIRE
    outer silhouette in a single seamless white paper-cutout border + soft drop shadow!
    Zero internal joint seams!
    """
    tmp = cairo.ImageSurface(cairo.FORMAT_ARGB32, box_w, box_h)
    tctx = cairo.Context(tmp)
    tctx.translate(box_w * anchor_x, box_h * anchor_y)
    draw_fn(tctx)

    im = _cairo_to_pil(tmp)
    alpha = im.getchannel("A")

    # Dilate alpha for crisp white sticker border
    k = border_px * 2 + 1
    border_a = alpha.filter(ImageFilter.MaxFilter(k))
    # Smooth anti-aliased outer edge slightly
    border_a = border_a.filter(ImageFilter.GaussianBlur(0.8))
    b_arr = np.array(border_a, dtype=np.float32)
    b_arr = np.clip((b_arr - 40.0) * 1.6, 0, 255).astype(np.uint8)
    border_a = Image.fromarray(b_arr, mode="L")

    pad = max(abs(shadow_dx), abs(shadow_dy)) + 10
    out_w, out_h = box_w + pad * 2, box_h + pad * 2
    canvas = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))

    # Drop shadow
    sh_a = border_a.filter(ImageFilter.GaussianBlur(5.0))
    sh_arr = (np.array(sh_a, dtype=np.float32) * shadow_alpha).astype(np.uint8)
    sh_img = Image.new("RGBA", (box_w, box_h), (16, 14, 20, 255))
    sh_img.putalpha(Image.fromarray(sh_arr, mode="L"))
    canvas.alpha_composite(sh_img, (pad + shadow_dx, pad + shadow_dy))

    # Seamless white paper-cutout border
    white_img = Image.new("RGBA", (box_w, box_h), (250, 248, 244, 255))
    white_img.putalpha(border_a)
    canvas.alpha_composite(white_img, (pad, pad))

    # Crisp vector artwork on top
    canvas.alpha_composite(im, (pad, pad))

    surf = _pil_to_cairo(canvas)
    dst_ctx.save()
    dst_ctx.set_source_surface(surf, dst_x - (box_w * anchor_x + pad), dst_y - (box_h * anchor_y + pad))
    dst_ctx.paint()
    dst_ctx.restore()


def smooth_blink_amount(t: float, seed: float = 0.0) -> float:
    """Returns 0.0 (fully open) to 1.0 (fully closed) with realistic smooth eyelid blink."""
    period = 3.2 + (seed % 1.3)
    phase = (t + seed * 1.73) % period
    # Primary blink at end of cycle (0.17s total duration)
    if phase > period - 0.17:
        u = (phase - (period - 0.17)) / 0.17
        return math.sin(u * math.pi)
    return 0.0


def _draw_2joint_arm(ctx, sx, sy, a1, a2, l1, l2, sleeve_col, skin_col, w_arm=24, hand_r=13, prop_fn=None):
    """Draws a smooth 2-joint articulated arm (shoulder -> elbow -> hand)."""
    ctx.save()
    ctx.translate(sx, sy)
    ctx.rotate(a1)
    # Upper arm
    _rrect(ctx, -w_arm * 0.5, -6, w_arm, l1 + 10, w_arm * 0.48)
    _fill_stroke(ctx, sleeve_col, INK, 3.0)
    # Elbow joint & forearm
    ctx.translate(0, l1)
    ctx.rotate(a2)
    _rrect(ctx, -w_arm * 0.45, -6, w_arm * 0.90, l2 + 8, w_arm * 0.44)
    _fill_stroke(ctx, sleeve_col, INK, 3.0)
    # Hand
    ctx.arc(0, l2 + 4, hand_r, 0, math.tau)
    _fill_stroke(ctx, skin_col, INK, 2.8)
    if prop_fn:
        ctx.save()
        ctx.translate(0, l2 + 4)
        prop_fn(ctx)
        ctx.restore()
    ctx.restore()


# =====================================================================
# ICONIC V6.0 CHARACTERS (Exact 82396 Gian & 82389 Nobita Anatomy)
# =====================================================================

def _draw_gian_core(
    ctx: cairo.Context,
    t: float = 0.0,
    action: str = "idle",
    expr: str = "sad",
    mouth_open: float = 0.0,
    bruise: bool = False,
    bandage: bool = False,
    sweat: bool = False,
    seed: float = 0.0,
):
    """Exact 82396.mp4 Gian: broad rounded head, round nose, thick brows, husky orange-striped sweater, blue pants."""
    skin = _rgb("#F1BC91")
    shirt = _rgb("#F09429")
    stripe = _rgb("#FAF6EC")
    pants = _rgb("#2C63AD")
    shoe = _rgb("#F5F5F5")
    hair = _rgb("#1F1C1A")

    breathe = math.sin(t * 3.0 + seed) * 2.5
    blink = smooth_blink_amount(t, seed)

    # Pose kinematics
    seated = (action == "sit_pipes")
    l_leg_a = r_leg_a = 0.0
    l_a1, l_a2 = 0.25, -0.15
    r_a1, r_a2 = -0.25, 0.15
    bob_y = 0.0
    head_tilt = math.sin(t * 1.8) * 0.03

    if action == "sit_pipes":
        # Sitting on concrete pipe with elbows resting on knees, hands clasped!
        l_a1, l_a2 = 0.35, -0.75
        r_a1, r_a2 = -0.35, 0.75
        bob_y = breathe * 0.8
    elif action == "bully_fist":
        r_a1, r_a2 = -2.55 + math.sin(t * 9.0) * 0.16, -0.35
        l_a1, l_a2 = 0.28, -0.20
        bob_y = -abs(math.sin(t * 5.0)) * 6.0
    elif action == "sing_pipes":
        r_a1, r_a2 = -2.25 + math.sin(t * 8.0) * 0.18, -0.45
        l_a1, l_a2 = 1.95 + math.sin(t * 6.0) * 0.15, 0.25
        bob_y = -abs(math.sin(t * 6.0)) * 7.0
        head_tilt = math.sin(t * 5.0) * 0.06
    elif action == "carry_box":
        l_a1, l_a2 = 0.25, -1.25
        r_a1, r_a2 = -0.25, 1.25
        bob_y = math.sin(t * 4.5) * 3.0
    elif action == "wipe_sweat":
        l_a1, l_a2 = 0.20, -0.15
        r_a1, r_a2 = -2.35, -0.95 + math.sin(t * 8.0) * 0.18
        bob_y = breathe
    elif action == "rub_cheek":
        l_a1, l_a2 = 0.22, -0.15
        r_a1, r_a2 = -2.05, -1.10 + math.sin(t * 5.0) * 0.12
    elif action == "give_book":
        l_a1, l_a2 = 0.22, -0.15
        r_a1, r_a2 = -1.35, -0.15
    elif action == "shield_wide":
        l_a1, l_a2 = 1.52 + math.sin(t * 6.0) * 0.05, 0.05
        r_a1, r_a2 = -1.52 - math.sin(t * 6.0) * 0.05, -0.05
        l_leg_a, r_leg_a = 0.18, -0.18
        bob_y = math.sin(t * 5.0) * 2.5
    elif action == "hold_hand":
        l_a1, l_a2 = 0.22, -0.15
        r_a1, r_a2 = -1.05, 0.15
    elif action == "protector":
        l_a1, l_a2 = 0.35, -0.15
        r_a1, r_a2 = -0.35, 0.15
        l_leg_a, r_leg_a = 0.14, -0.14
    elif action == "walk":
        cyc = t * 6.2
        l_leg_a = math.sin(cyc) * 0.38
        r_leg_a = -math.sin(cyc) * 0.38
        l_a1 = -math.sin(cyc) * 0.35 + 0.15
        r_a1 = math.sin(cyc) * 0.35 - 0.15
        bob_y = -abs(math.sin(cyc)) * 8.0

    ctx.save()
    ctx.translate(0, bob_y)

    hip_y = -68.0 if not seated else -54.0
    torso_w, torso_h = 128.0, 122.0
    torso_top = hip_y - torso_h + breathe * 0.5
    head_cy = torso_top - 56.0 + breathe * 0.6

    # Legs & Blue Pants
    if seated:
        # Seated knees + shoes tucked on concrete pipe
        for side in (-1, 1):
            _rrect(ctx, side * 26 - 24, hip_y - 16, 48, 62, 16)
            _fill_stroke(ctx, pants, INK, 3.4)
            _rrect(ctx, side * 26 - 22, hip_y + 38, 46, 22, 10)
            _fill_stroke(ctx, shoe, INK, 3.2)
    else:
        for side, ang in ((-1, l_leg_a), (1, r_leg_a)):
            ctx.save()
            ctx.translate(side * 34, hip_y - 10)
            ctx.rotate(ang)
            _rrect(ctx, -25, 0, 50, 62, 14)
            _fill_stroke(ctx, pants, INK, 3.4)
            _rrect(ctx, -26, 52, 56, 24, 11)
            _fill_stroke(ctx, shoe, INK, 3.2)
            ctx.restore()

    # Husky Torso (Orange Sweater + White Horizontal Stripe)
    _rrect(ctx, -torso_w * 0.5, torso_top, torso_w, torso_h + 6, 30)
    _fill_stroke(ctx, shirt, INK, 3.6)
    # White stripe across chest
    ctx.rectangle(-torso_w * 0.49, torso_top + 42, torso_w * 0.98, 28)
    _fill_stroke(ctx, stripe, INK, 2.4)
    # Collar curve
    ctx.arc(0, torso_top + 2, 26, 0.1 * math.pi, 0.9 * math.pi)
    _fill_stroke(ctx, skin, INK, 2.6)

    # 2-Joint Articulated Arms
    def _mic_prop(c):
        c.rotate(-0.4)
        _rrect(c, -5, -24, 10, 26, 3); _fill_stroke(c, (0.3, 0.3, 0.35), INK, 2.2)
        c.arc(0, -30, 11, 0, math.tau); _fill_stroke(c, (0.76, 0.78, 0.82), INK, 2.4)

    def _book_prop(c):
        _rrect(c, -8, -28, 36, 44, 5); _fill_stroke(c, _rgb("#5BA882"), INK, 2.8)
        c.set_source_rgb(*INK); c.set_line_width(2.0)
        c.move_to(0, -14); c.line_to(20, -14); c.stroke()
        c.move_to(0, -4); c.line_to(16, -4); c.stroke()

    r_prop = _mic_prop if action == "sing_pipes" else (_book_prop if action == "give_book" else None)

    if action == "carry_box":
        # Draw cardboard box in front of torso first, then arms hugging it!
        _rrect(ctx, -56, torso_top + 28, 112, 82, 6)
        _fill_stroke(ctx, _rgb("#C99455"), INK, 3.2)
        ctx.set_source_rgb(*INK); ctx.set_line_width(2.2)
        ctx.move_to(-56, torso_top + 48); ctx.line_to(56, torso_top + 48); ctx.stroke()
        _draw_2joint_arm(ctx, -torso_w * 0.46, torso_top + 24, 0.25, -1.15, 42, 40, shirt, skin, 26, 14)
        _draw_2joint_arm(ctx, torso_w * 0.46, torso_top + 24, -0.25, 1.15, 42, 40, shirt, skin, 26, 14)
    else:
        _draw_2joint_arm(ctx, -torso_w * 0.46, torso_top + 22, l_a1, l_a2, 44, 42, shirt, skin, 26, 14)
        _draw_2joint_arm(ctx, torso_w * 0.46, torso_top + 22, r_a1, r_a2, 44, 42, shirt, skin, 26, 14, prop_fn=r_prop)

    # Head with subtle natural head tilt
    ctx.save()
    ctx.translate(0, head_cy)
    ctx.rotate(head_tilt)

    # Ears
    ctx.arc(-58, 4, 13, 0, math.tau); _fill_stroke(ctx, skin, INK, 3.0)
    ctx.arc(58, 4, 13, 0, math.tau); _fill_stroke(ctx, skin, INK, 3.0)
    # Broad iconic Gian head (rounded squarish-oval)
    _rrect(ctx, -58, -56, 116, 112, 48)
    _fill_stroke(ctx, skin, INK, 3.6)

    # Iconic buzz-cut jagged hairline
    ctx.arc(0, -10, 58, math.pi * 1.06, math.pi * 1.94)
    for k in range(7):
        px = 52 - k * (104.0 / 6.0)
        py = -32 if k % 2 == 0 else -44
        ctx.line_to(px, py)
    ctx.close_path()
    _fill_stroke(ctx, hair, INK, 3.0)

    # Cheek bruise or white bandage!
    if bruise:
        ctx.set_source_rgba(0.88, 0.30, 0.34, 0.55)
        ctx.arc(28, 18, 13, 0, math.tau); ctx.fill()
    if bandage:
        ctx.save()
        ctx.translate(28, 18); ctx.rotate(-0.18)
        _rrect(ctx, -16, -7, 32, 14, 4)
        _fill_stroke(ctx, (0.98, 0.96, 0.92), INK, 2.2)
        ctx.restore()

    # Eyes with SMOOTH NATURAL EYELID BLINKING!
    eye_y = -6
    for side in (-1, 1):
        ex = side * 20
        if expr == "warm" or blink > 0.78:
            ctx.set_source_rgb(*INK); ctx.set_line_width(3.4)
            ctx.arc(ex, eye_y + 4, 10, math.pi * 1.12, math.pi * 1.88)
            ctx.stroke()
        else:
            # Smooth vertical squash for natural blink
            ey_sc = max(0.12, 1.0 - blink * 0.95)
            ctx.save()
            ctx.translate(ex, eye_y)
            ctx.scale(1.0, ey_sc)
            ctx.arc(0, 0, 12, 0, math.tau)
            _fill_stroke(ctx, (1.0, 1.0, 1.0), INK, 2.6)
            ctx.arc(0, 1, 5.2, 0, math.tau)
            ctx.set_source_rgb(*INK); ctx.fill()
            ctx.arc(-2.5, -3.5, 2.5, 0, math.tau)
            ctx.set_source_rgb(1.0, 1.0, 1.0); ctx.fill()
            ctx.restore()

        # Thick iconic eyebrows
        ctx.set_source_rgb(*INK); ctx.set_line_width(4.8)
        if expr == "angry":
            ctx.move_to(ex - side * 12, eye_y - 22); ctx.line_to(ex + side * 11, eye_y - 14)
        elif expr in ("sad", "worried"):
            ctx.move_to(ex - side * 12, eye_y - 14); ctx.line_to(ex + side * 11, eye_y - 22)
        else:
            ctx.move_to(ex - 11, eye_y - 19); ctx.line_to(ex + 11, eye_y - 19)
        ctx.stroke()

    # Iconic round cartoon Gian nose!
    ctx.arc(0, 8, 9.5, 0, math.tau)
    _fill_stroke(ctx, _rgb("#E6A376"), INK, 2.5)

    # Mouth (animated lip-sync + expressive presets)
    my = 28
    if expr == "sing" or mouth_open > 0.28:
        mh = 11 + 15 * max(mouth_open, 0.72 if expr == "sing" else 0.0)
        ctx.save()
        ctx.translate(0, my)
        ctx.scale(1.25, mh / 14.0)
        ctx.arc(0, 0, 14, 0, math.tau)
        ctx.restore()
        _fill_stroke(ctx, _rgb("#BA3538"), INK, 2.8)
    elif expr == "happy_wide":
        ctx.arc(0, my - 4, 22, 0.05 * math.pi, 0.95 * math.pi)
        ctx.close_path()
        _fill_stroke(ctx, (0.99, 0.99, 0.99), INK, 2.8)
    elif expr in ("happy", "warm"):
        ctx.set_source_rgb(*INK); ctx.set_line_width(3.4)
        ctx.arc(0, my - 8, 16, 0.15 * math.pi, 0.85 * math.pi); ctx.stroke()
    elif expr == "sad":
        ctx.set_source_rgb(*INK); ctx.set_line_width(3.4)
        ctx.arc(0, my + 12, 16, 1.15 * math.pi, 1.85 * math.pi); ctx.stroke()
    elif expr == "angry":
        _rrect(ctx, -18, my - 7, 36, 14, 6)
        _fill_stroke(ctx, (0.99, 0.99, 0.99), INK, 2.6)
    else:
        ctx.arc(0, my, 9, 0, math.tau)
        _fill_stroke(ctx, _rgb("#BA3538"), INK, 2.6)

    # Animated sweat drop
    if sweat:
        sp = (t * 1.6) % 1.0
        ctx.set_source_rgba(0.55, 0.84, 1.0, 1.0 - sp * 0.5)
        ctx.arc(38, -22 + sp * 24, 6.5, 0, math.tau); ctx.fill()

    ctx.restore()
    ctx.restore()


def draw_gian_cutout(ctx, x, y, scale=1.0, t=0.0, action="idle", expr="sad", facing=1, mouth_open=0.0, bruise=False, bandage=False, sweat=False, seed=0.0):
    def _fn(c):
        c.scale(scale * facing, scale)
        _draw_gian_core(c, t, action, expr, mouth_open, bruise, bandage, sweat, seed)
    composite_as_paper_cutout(ctx, _fn, int(440 * scale), int(460 * scale), x, y, 0.5, 0.86, border_px=5)


def _draw_side_kid_core(ctx, role: str, t: float, action: str = "idle", expr: str = "happy", seed: float = 1.0):
    """Crisp articulated Nobita, Jaiko, Shizuka, Suneo, or Sci-Fi Villain with smooth blinking."""
    blink = smooth_blink_amount(t, seed)
    breathe = math.sin(t * 3.1 + seed) * 2.2
    bob_y = math.sin(t * 24.0) * 3.0 if action == "scared" else (math.sin(t * 6.0) * 4.0 if action == "wave" else breathe * 0.5)

    if role == "nobita":
        skin, shirt, shorts, shoe, hair = _rgb("#F6CBA7"), _rgb("#F6D242"), _rgb("#2A528A"), _rgb("#3B78C2"), _rgb("#1E1D22")
        tw, th, hr = 78, 96, 52
    elif role == "jaiko":
        skin, shirt, shorts, shoe, hair = _rgb("#F8D0B2"), _rgb("#F6F3EB"), _rgb("#5BA882"), _rgb("#D44850"), _rgb("#4B3328")
        tw, th, hr = 70, 86, 46
    elif role == "shizuka":
        skin, shirt, shorts, shoe, hair = _rgb("#FAD3B6"), _rgb("#EC8DA5"), _rgb("#EC8DA5"), _rgb("#D64B66"), _rgb("#2A2220")
        tw, th, hr = 68, 92, 46
    elif role == "suneo":
        skin, shirt, shorts, shoe, hair = _rgb("#F2C29B"), _rgb("#48A9B8"), _rgb("#6B4E3B"), _rgb("#3D5A80"), _rgb("#1D1D22")
        tw, th, hr = 72, 92, 48
    else:  # sci-fi villain
        skin, shirt, shorts, shoe, hair = _rgb("#E8C8B0"), _rgb("#483868"), _rgb("#2B233D"), _rgb("#1F1C26"), _rgb("#24242A")
        tw, th, hr = 104, 134, 54

    ctx.save()
    ctx.translate(0, bob_y)
    hip_y = -62.0
    torso_top = hip_y - th
    head_cy = torso_top - hr * 0.88

    # Legs
    for side in (-1, 1):
        _rrect(ctx, side * 18 - 10, hip_y - 4, 20, 54, 8)
        _fill_stroke(ctx, skin if role != "villain" else shorts, INK, 2.8)
        _rrect(ctx, side * 18 - 13, hip_y + 44, 28, 16, 7)
        _fill_stroke(ctx, shoe, INK, 2.8)

    # Torso / Dress
    if role in ("jaiko", "shizuka"):
        ctx.move_to(-tw * 0.42, torso_top); ctx.line_to(tw * 0.42, torso_top)
        ctx.line_to(tw * 0.65, hip_y + 12); ctx.line_to(-tw * 0.65, hip_y + 12); ctx.close_path()
        _fill_stroke(ctx, shirt if role == "shizuka" else shorts, INK, 3.2)
    else:
        _rrect(ctx, -tw * 0.5, torso_top, tw, th, 16)
        _fill_stroke(ctx, shirt, INK, 3.2)
        if role != "villain":
            _rrect(ctx, -tw * 0.48, hip_y - 22, tw * 0.96, 30, 8)
            _fill_stroke(ctx, shorts, INK, 3.0)
        if role == "nobita":
            ctx.move_to(-16, torso_top); ctx.line_to(0, torso_top + 18); ctx.line_to(16, torso_top); ctx.close_path()
            _fill_stroke(ctx, (0.98, 0.98, 0.98), INK, 2.2)
        elif role == "villain":
            # Gold trim coat stripes
            ctx.set_source_rgb(*_rgb("#E8B946")); ctx.set_line_width(4.0)
            ctx.move_to(-14, torso_top + 4); ctx.line_to(-14, hip_y + 6); ctx.stroke()
            ctx.move_to(14, torso_top + 4); ctx.line_to(14, hip_y + 6); ctx.stroke()

    # Arms
    if action == "scared":
        _draw_2joint_arm(ctx, -tw * 0.46, torso_top + 16, 2.45, 0.35, 32, 28, shirt, skin, 18, 10)
        _draw_2joint_arm(ctx, tw * 0.46, torso_top + 16, -2.45, -0.35, 32, 28, shirt, skin, 18, 10)
    elif action == "cover_ears":
        _draw_2joint_arm(ctx, -tw * 0.46, torso_top + 16, 2.15, 0.85, 30, 26, shirt, skin, 18, 10)
        _draw_2joint_arm(ctx, tw * 0.46, torso_top + 16, -2.15, -0.85, 30, 26, shirt, skin, 18, 10)
    elif action == "wave":
        _draw_2joint_arm(ctx, -tw * 0.46, torso_top + 16, 2.30 + math.sin(t * 9.0) * 0.25, 0.15, 32, 28, shirt, skin, 18, 10)
        _draw_2joint_arm(ctx, tw * 0.46, torso_top + 16, -0.25, 0.10, 32, 28, shirt, skin, 18, 10)
    elif action == "point_laser":
        _draw_2joint_arm(ctx, -tw * 0.46, torso_top + 18, 0.25, -0.15, 42, 38, shirt, skin, 22, 12)
        def _laser(c):
            pat = cairo.RadialGradient(18, 0, 2, 18, 0, 34)
            pat.add_color_stop_rgba(0.0, 1.0, 0.92, 0.85, 1.0)
            pat.add_color_stop_rgba(0.35, 1.0, 0.20, 0.15, 0.9)
            pat.add_color_stop_rgba(1.0, 1.0, 0.10, 0.10, 0.0)
            c.set_source(pat); c.arc(18, 0, 34, 0, math.tau); c.fill()
        _draw_2joint_arm(ctx, tw * 0.46, torso_top + 18, -1.55, 0.0, 44, 40, shirt, skin, 22, 12, prop_fn=_laser)
    else:
        _draw_2joint_arm(ctx, -tw * 0.46, torso_top + 16, 0.25, -0.10, 32, 28, shirt, skin, 18, 10)
        _draw_2joint_arm(ctx, tw * 0.46, torso_top + 16, -0.25, 0.10, 32, 28, shirt, skin, 18, 10)

    # Head
    ctx.arc(0, head_cy, hr, 0, math.tau)
    _fill_stroke(ctx, skin, INK, 3.2)

    # Hair / Beret
    if role == "jaiko":
        ctx.save(); ctx.translate(0, head_cy - hr * 0.72); ctx.scale(1.25, 0.52)
        ctx.arc(0, 0, hr * 0.88, 0, math.tau); _fill_stroke(ctx, _rgb("#E87482"), INK, 3.0); ctx.restore()
    elif role == "shizuka":
        ctx.arc(-hr * 1.02, head_cy + 4, 15, 0, math.tau); _fill_stroke(ctx, hair, INK, 2.6)
        ctx.arc(hr * 1.02, head_cy + 4, 15, 0, math.tau); _fill_stroke(ctx, hair, INK, 2.6)
        ctx.arc(0, head_cy - 6, hr * 1.01, math.pi * 1.05, math.pi * 1.95); ctx.close_path(); _fill_stroke(ctx, hair, INK, 2.8)
    elif role == "suneo":
        # Pointy spiky Suneo hair
        ctx.move_to(-hr, head_cy - 10); ctx.line_to(-hr * 0.5, head_cy - hr * 1.25)
        ctx.line_to(0, head_cy - hr * 1.35); ctx.line_to(hr * 0.65, head_cy - hr * 1.15)
        ctx.line_to(hr, head_cy - 10); ctx.close_path(); _fill_stroke(ctx, hair, INK, 3.0)
    else:
        ctx.arc(0, head_cy - 6, hr * 1.01, math.pi * 1.05, math.pi * 1.95); ctx.close_path(); _fill_stroke(ctx, hair, INK, 3.0)

    # Eyes with smooth blinking
    eye_y = head_cy + 2
    for side in (-1, 1):
        ex = side * (hr * 0.35)
        if expr == "warm" or blink > 0.78:
            ctx.set_source_rgb(*INK); ctx.set_line_width(3.0)
            ctx.arc(ex, eye_y + 2, 9, math.pi * 1.12, math.pi * 1.88); ctx.stroke()
        elif expr == "tight_shut":
            ctx.set_source_rgb(*INK); ctx.set_line_width(3.2)
            ctx.move_to(ex - 8, eye_y - 6); ctx.line_to(ex + 6, eye_y); ctx.line_to(ex - 8, eye_y + 6); ctx.stroke()
        else:
            ey_sc = max(0.12, 1.0 - blink * 0.95)
            ctx.save(); ctx.translate(ex, eye_y); ctx.scale(1.0, ey_sc)
            ctx.arc(0, 0, 10, 0, math.tau); _fill_stroke(ctx, (1.0, 1.0, 1.0), INK, 2.4)
            ctx.arc(0, 0.5, 4.5, 0, math.tau); ctx.set_source_rgb(*INK); ctx.fill()
            ctx.restore()

    if role == "nobita":
        ctx.set_source_rgb(*INK); ctx.set_line_width(3.0)
        ctx.arc(-hr * 0.35, eye_y, 16, 0, math.tau); ctx.stroke()
        ctx.arc(hr * 0.35, eye_y, 16, 0, math.tau); ctx.stroke()
        ctx.move_to(-hr * 0.35 + 16, eye_y); ctx.line_to(hr * 0.35 - 16, eye_y); ctx.stroke()

    # Mouth
    my = head_cy + 24
    if expr in ("happy", "warm"):
        ctx.set_source_rgb(*INK); ctx.set_line_width(3.0)
        ctx.arc(0, my - 5, 11, 0.15 * math.pi, 0.85 * math.pi); ctx.stroke()
    elif expr == "shock":
        ctx.arc(0, my, 9, 0, math.tau); _fill_stroke(ctx, _rgb("#B33238"), INK, 2.6)
    else:
        ctx.set_source_rgb(*INK); ctx.set_line_width(3.0)
        ctx.move_to(-10, my); ctx.line_to(10, my); ctx.stroke()

    ctx.restore()


def draw_side_kid_cutout(ctx, role, x, y, scale=1.0, t=0.0, action="idle", expr="happy", facing=1, seed=1.0):
    def _fn(c):
        c.scale(scale * facing, scale)
        _draw_side_kid_core(c, role, t, action, expr, seed)
    composite_as_paper_cutout(ctx, _fn, int(360 * scale), int(380 * scale), x, y, 0.5, 0.86, border_px=5)


def draw_bicycle_gian_cutout(ctx, x, y, scale=1.0, t=0.0):
    """Exact 82396.mp4 (0:25) Gian riding a real spoked delivery bicycle with stacked boxes in rain!"""
    def _fn(c):
        c.scale(scale, scale)
        wheel_ang = t * 9.0
        # Rear & Front spoked wheels
        for wx in (-92, 92):
            c.save(); c.translate(wx, -48)
            c.arc(0, 0, 46, 0, math.tau)
            c.set_source_rgb(*INK); c.set_line_width(9.0); c.stroke()
            c.arc(0, 0, 38, 0, math.tau)
            c.set_source_rgb(0.82, 0.84, 0.86); c.set_line_width(3.0); c.stroke()
            # Spinning spokes
            for k in range(6):
                a = wheel_ang + k * (math.pi / 3.0)
                c.move_to(math.cos(a) * -38, math.sin(a) * -38)
                c.line_to(math.cos(a) * 38, math.sin(a) * 38)
            c.set_source_rgb(0.55, 0.58, 0.62); c.set_line_width(2.0); c.stroke()
            c.restore()

        # Stacked cardboard boxes on rear rack
        for by_o in (-104, -158):
            _rrect(c, -138, by_o - 52, 82, 52, 5)
            _fill_stroke(c, _rgb("#C99455"), INK, 3.0)

        # Bike frame & handlebar + front basket
        c.set_source_rgb(*_rgb("#2C3540")); c.set_line_width(7.0)
        c.move_to(-92, -48); c.line_to(-18, -48); c.line_to(58, -118); c.line_to(-48, -118); c.close_path(); c.stroke()
        c.move_to(92, -48); c.line_to(54, -150); c.line_to(32, -152); c.stroke()
        # Front basket
        _rrect(c, 64, -142, 46, 36, 4); _fill_stroke(c, _rgb("#B0B7C0"), INK, 2.8)

        # Gian pedaling on the seat!
        pedal_y = math.sin(wheel_ang) * 14.0
        c.save(); c.translate(-12, -108 + pedal_y * 0.25)
        _rrect(c, -36, -92, 76, 86, 22); _fill_stroke(c, _rgb("#F09429"), INK, 3.4)
        c.rectangle(-35, -56, 74, 20); _fill_stroke(c, _rgb("#FAF6EC"), INK, 2.2)
        # Pedaling blue leg
        _rrect(c, -14, -12, 34, 56 + pedal_y * 0.5, 12); _fill_stroke(c, _rgb("#2C63AD"), INK, 3.2)
        # Arm reaching handlebar
        _draw_2joint_arm(c, 16, -74, -1.05, 0.25, 42, 38, _rgb("#F09429"), _rgb("#F1BC91"), 22, 12)
        # Head (determined angry expression + blinking)
        c.translate(6, -134)
        _rrect(c, -44, -44, 88, 86, 36); _fill_stroke(c, _rgb("#F1BC91"), INK, 3.4)
        c.arc(0, -10, 44, math.pi * 1.05, math.pi * 1.95); c.close_path(); _fill_stroke(c, _rgb("#1F1C1A"), INK, 3.0)
        blink = smooth_blink_amount(t, 2.1)
        for ex in (4, 24):
            if blink > 0.78:
                c.set_source_rgb(*INK); c.set_line_width(3.0); c.move_to(ex - 6, -4); c.line_to(ex + 6, -4); c.stroke()
            else:
                c.arc(ex, -4, 8, 0, math.tau); _fill_stroke(c, (1, 1, 1), INK, 2.2)
                c.arc(ex + 2, -4, 3.5, 0, math.tau); c.set_source_rgb(*INK); c.fill()
        _rrect(c, 4, 14, 26, 11, 4); _fill_stroke(c, (1, 1, 1), INK, 2.4)
        c.restore()

    composite_as_paper_cutout(ctx, _fn, int(420 * scale), int(400 * scale), x, y, 0.5, 0.88, border_px=5)


def draw_sharp_concrete_pipes_cutout(ctx, x, y, scale=1.0):
    """Sharp foreground 3 concrete pipes with white paper-cutout border (exact 82396.mp4 0:00 look!)."""
    def _fn(c):
        c.scale(scale, scale)
        p_out, p_in, p_body = _rgb("#B6BCC4"), _rgb("#4E5560"), _rgb("#989FA8")
        for dx, dy in [(-74, 46), (74, 46), (0, -64)]:
            _rrect(c, dx - 64, dy - 60, 215, 120, 18)
            _fill_stroke(c, p_body, INK, 3.6)
            c.arc(dx, dy, 60, 0, math.tau); _fill_stroke(c, p_out, INK, 3.6)
            c.arc(dx, dy, 43, 0, math.tau); _fill_stroke(c, p_in, INK, 3.0)
    composite_as_paper_cutout(ctx, _fn, int(520 * scale), int(380 * scale), x, y, 0.45, 0.65, border_px=5)


# =====================================================================
# CINEMATIC DOF-BLURRED BACKGROUNDS (Exact 82396.mp4 Locations!)
# =====================================================================

def build_blurred_park_bg(w: int, h: int, dusk: bool = False) -> cairo.ImageSurface:
    """Pre-rendered DoF-blurred neighborhood park background (houses, big round trees, fence, warm ground)."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)
    pat = cairo.LinearGradient(0, 0, 0, h * 0.58)
    if dusk:
        pat.add_color_stop_rgb(0.0, *_rgb("#4D4264"))
        pat.add_color_stop_rgb(0.65, *_rgb("#B47A70"))
        pat.add_color_stop_rgb(1.0, *_rgb("#E8B98A"))
    else:
        pat.add_color_stop_rgb(0.0, *_rgb("#72B4E0"))
        pat.add_color_stop_rgb(1.0, *_rgb("#D6ECFA"))
    ctx.set_source(pat); ctx.rectangle(0, 0, w, h * 0.60); ctx.fill()

    # Soft clouds
    for cx, cy, cw in [(170, 150, 210), (760, 180, 240), (490, 95, 170)]:
        _rrect(ctx, cx - cw * 0.5, cy, cw, 54, 27)
        ctx.set_source_rgba(1.0, 0.98, 0.95, 0.80); ctx.fill()

    # Houses with glowing warm windows
    hy = h * 0.56
    for hx, hw, hh, rc in [(20, 340, 340, "#C96A50"), (380, 360, 360, "#4B6882"), (760, 320, 350, "#5C6878")]:
        ctx.rectangle(hx, hy - hh + 90, hw, hh - 90)
        _fill_stroke(ctx, _rgb("#EAE1D3"), INK, 4.0)
        ctx.move_to(hx - 20, hy - hh + 90); ctx.line_to(hx + hw * 0.5, hy - hh - 20); ctx.line_to(hx + hw + 20, hy - hh + 90); ctx.close_path()
        _fill_stroke(ctx, _rgb(rc), INK, 4.0)
        w_col = _rgb("#FCE285") if dusk else _rgb("#99C5E0")
        for wx in (hx + 45, hx + hw - 135):
            ctx.rectangle(wx, hy - hh + 125, 90, 82)
            _fill_stroke(ctx, w_col, INK, 3.0)

    # Big iconic rounded park trees behind fence
    for tx, ty, tr, tcol in [(75, 430, 145, "#C78E96"), (520, 370, 210, "#5D9E63")]:
        ctx.set_source_rgb(*_rgb("#7A5942"))
        ctx.rectangle(tx - 24, ty + tr * 0.6, 48, 280); ctx.fill()
        ctx.arc(tx, ty, tr, 0, math.tau)
        _fill_stroke(ctx, _rgb(tcol), INK, 4.0)

    # Fence & Sandy Park Ground
    ctx.rectangle(0, hy - 15, w, 90); _fill_stroke(ctx, _rgb("#B2A79A"), INK, 3.5)
    ctx.rectangle(0, hy + 75, w, 55); _fill_stroke(ctx, _rgb("#6A9E52"), INK, 3.0)
    gpat = cairo.LinearGradient(0, hy + 130, 0, h)
    gpat.add_color_stop_rgb(0.0, *_rgb("#BCA27E"))
    gpat.add_color_stop_rgb(1.0, *_rgb("#8A745A"))
    ctx.set_source(gpat); ctx.rectangle(0, hy + 130, w, h - (hy + 130)); ctx.fill()

    return blur_cairo_surface(surf, radius=5.0)


def build_blurred_goda_store_bg(w: int, h: int) -> cairo.ImageSurface:
    """Exact 82396.mp4 (0:14) Goda Store exterior with green wavy awning & signboard."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)
    ctx.set_source_rgb(*_rgb("#5E4B3C")); ctx.rectangle(0, 0, w, h * 0.72); ctx.fill()
    # Sliding glass doors
    ctx.rectangle(100, 480, w - 200, h * 0.72 - 480); _fill_stroke(ctx, _rgb("#6886A6"), INK, 4.0)
    # Green wavy awning
    for k in range(10):
        ax = k * (w / 10.0)
        ctx.rectangle(ax, 380, w / 10.0, 115)
        _fill_stroke(ctx, _rgb("#5A8C4A") if k % 2 == 0 else _rgb("#6DA35B"), INK, 3.0)
    # Pavement
    ctx.set_source_rgb(*_rgb("#7A746C")); ctx.rectangle(0, h * 0.72, w, h * 0.28); ctx.fill()
    blurred = blur_cairo_surface(surf, radius=3.2)

    # Draw crisp signboard on top so text stays readable!
    bctx = cairo.Context(blurred)
    _rrect(bctx, 130, 190, w - 260, 155, 16)
    _fill_stroke(bctx, _rgb("#F6F1E6"), INK, 6.0)
    bctx.set_source_rgb(*INK)
    bctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    bctx.set_font_size(76)
    bctx.move_to(245, 295)
    bctx.show_text("GODA STORE")
    return blurred


def build_blurred_tatami_bg(w: int, h: int) -> cairo.ImageSurface:
    """Exact 82396.mp4 (0:19) Japanese Tatami Room with fusuma doors, clock, calendar, hanging lamp."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)
    ctx.set_source_rgb(*_rgb("#D9CEB8")); ctx.rectangle(0, 0, w, h * 0.72); ctx.fill()
    # Fusuma sliding closet doors
    ctx.rectangle(290, 260, 500, h * 0.72 - 260); _fill_stroke(ctx, _rgb("#EFECE2"), _rgb("#6E543C"), 8.0)
    ctx.move_to(540, 260); ctx.line_to(540, h * 0.72); ctx.stroke()
    # Wall clock & calendar on right
    ctx.arc(925, 420, 48, 0, math.tau); _fill_stroke(ctx, (0.98, 0.98, 0.96), INK, 4.0)
    ctx.rectangle(885, 510, 95, 110); _fill_stroke(ctx, (0.99, 0.98, 0.96), INK, 3.5)
    ctx.rectangle(885, 510, 95, 32); _fill_stroke(ctx, _rgb("#C93A3A"), INK, 3.0)
    # Tatami floor
    ctx.set_source_rgb(*_rgb("#9FA67B")); ctx.rectangle(0, h * 0.72, w, h * 0.28); ctx.fill()
    ctx.set_source_rgb(*_rgb("#5A6144")); ctx.set_line_width(5.0)
    ctx.move_to(0, h * 0.72); ctx.line_to(w, h * 0.72); ctx.stroke()
    # Hanging ceiling lamp
    ctx.set_source_rgb(*INK); ctx.set_line_width(4.0)
    ctx.move_to(w * 0.5, 0); ctx.line_to(w * 0.5, 160); ctx.stroke()
    ctx.move_to(w * 0.5 - 75, 210); ctx.line_to(w * 0.5, 155); ctx.line_to(w * 0.5 + 75, 210); ctx.close_path()
    _fill_stroke(ctx, _rgb("#F2D98A"), INK, 3.5)
    return blur_cairo_surface(surf, radius=2.8)


def build_blurred_scifi_bg(w: int, h: int) -> cairo.ImageSurface:
    """Exact 82396.mp4 (0:29) Sci-Fi Movie Control Room with glowing glass pods & radar monitor."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)
    ctx.set_source_rgb(*_rgb("#24334A")); ctx.rectangle(0, 0, w, h); ctx.fill()
    # Glowing cyan glass pods left & right
    for px in (40, w - 260):
        _rrect(ctx, px, 280, 220, 720, 14)
        _fill_stroke(ctx, _rgb("#3B6F94"), _rgb("#68A6CC"), 4.0)
    # Center radar screen
    _rrect(ctx, 310, 330, 460, 280, 14)
    _fill_stroke(ctx, _rgb("#33597A"), _rgb("#78B6DE"), 4.0)
    ctx.arc(540, 470, 95, 0, math.tau); ctx.set_source_rgba(0.55, 0.85, 1.0, 0.45); ctx.set_line_width(3.0); ctx.stroke()
    ctx.arc(575, 445, 12, 0, math.tau); ctx.set_source_rgb(0.95, 0.28, 0.25); ctx.fill()
    # Control console & colored buttons
    ctx.rectangle(290, 680, 500, 120); _fill_stroke(ctx, _rgb("#3B4E68"), INK, 4.0)
    for k, col in enumerate(["#E04848", "#E8B842", "#4EB868", "#48A2E0", "#E04848", "#4EB868"]):
        ctx.rectangle(335 + k * 70, 718, 36, 28); ctx.set_source_rgb(*_rgb(col)); ctx.fill()
    # Floor
    ctx.set_source_rgb(*_rgb("#354254")); ctx.rectangle(0, h * 0.72, w, h * 0.28); ctx.fill()
    return blur_cairo_surface(surf, radius=2.5)


def build_blurred_sunset_beach_bg(w: int, h: int) -> cairo.ImageSurface:
    """Exact 82396.mp4 (0:34) Golden Sunset Ocean Beach with palm trees, sailboat & sandy shore."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)
    pat = cairo.LinearGradient(0, 0, 0, h * 0.48)
    pat.add_color_stop_rgb(0.0, *_rgb("#D97A4A"))
    pat.add_color_stop_rgb(0.55, *_rgb("#F2AE64"))
    pat.add_color_stop_rgb(1.0, *_rgb("#FBE096"))
    ctx.set_source(pat); ctx.rectangle(0, 0, w, h * 0.48); ctx.fill()
    # Glowing sun
    ctx.arc(w * 0.5, h * 0.46, 95, 0, math.tau); ctx.set_source_rgba(1.0, 0.96, 0.78, 0.92); ctx.fill()
    # Ocean & shimmer
    ctx.set_source_rgb(*_rgb("#B57C64")); ctx.rectangle(0, h * 0.47, w, h * 0.16); ctx.fill()
    for k in range(6):
        ctx.set_source_rgba(1.0, 0.92, 0.70, 0.7)
        ctx.rectangle(w * 0.5 - (95 - k * 12), h * 0.48 + k * 24, (95 - k * 12) * 2, 8); ctx.fill()
    # Sailboat silhouette
    ctx.set_source_rgb(*_rgb("#4A3638"))
    ctx.move_to(790, h * 0.51); ctx.line_to(825, h * 0.45); ctx.line_to(855, h * 0.51); ctx.close_path(); ctx.fill()
    # Green grassy promenade + sandy beach
    ctx.set_source_rgb(*_rgb("#688A4C")); ctx.rectangle(0, h * 0.62, w, 90); ctx.fill()
    ctx.set_source_rgb(*_rgb("#C9B28B")); ctx.rectangle(0, h * 0.67, w, h * 0.33); ctx.fill()
    return blur_cairo_surface(surf, radius=3.0)
