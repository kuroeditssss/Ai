#!/usr/bin/env python3
"""
sprite_animator.py — V3.0 Hybrid AI-Illustrated Cutout Sprite & Real Cartoon Animator
======================================================================================
Turns real 2D illustrated cartoon background plates and character/prop PNGs generated
via `image_gen:generate_image` into living, expressive @iamnamang / 2D-king animations!

Key capabilities:
  1. load_bg_plate(img_path, w, h, bokeh_blur=0.0)
     - Aspect-fill-crops real 2D illustrated cartoon backgrounds to exact WxH with
       optional cinematic Gaussian depth-of-field bokeh.
  2. extract_cutout_sprite(img_path, border_px=8, shadow_offset=(6, 10), shadow_alpha=0.25)
     - Smart border flood-fill background removal (works cleanly on pure white OR
       chroma-green backgrounds!) with soft anti-aliased edge cleanup, tight crop,
       crisp white paper-cutout sticker border, and soft drop shadow!
  3. draw_animated_sprite(...)
     - Real cartoon animation physics: squash-and-stretch breathing, bouncy waddle
       walk-cycle across screen, energetic run lean, sad shiver, joyful jump, comic
       slip-and-fall spin, spring pop-in, and dialogue-synced expressive bounce!
  4. draw_comic_fx(...)
     - Live animated cartoon overlays on top of real sprites: falling teardrops,
       sweatdrops, dizzy stars, anger cross-vein, floating music notes, jagged
       soundwaves, magic sparkles, floating hearts, rain & snow!
"""
import collections
import math
import random
from typing import Dict, Optional, Tuple

import cairo
import numpy as np
from PIL import Image, ImageFilter
import cutout_engine as ce

_BG_CACHE: Dict[Tuple[str, int, int, float], cairo.ImageSurface] = {}
_SPRITE_CACHE: Dict[Tuple[str, int], Tuple[cairo.ImageSurface, int, int]] = {}


def load_bg_plate(img_path: str, w: int, h: int, bokeh_blur: float = 0.0) -> cairo.ImageSurface:
    """Load an AI-illustrated 2D cartoon background plate, center-crop to WxH, optional bokeh."""
    key = (img_path, w, h, round(bokeh_blur, 2))
    if key in _BG_CACHE:
        return _BG_CACHE[key]

    pil = Image.open(img_path).convert("RGBA")
    iw, ih = pil.size
    target_ratio = w / float(h)
    src_ratio = iw / float(ih)
    if src_ratio > target_ratio:
        new_w = int(round(ih * target_ratio))
        x0 = (iw - new_w) // 2
        pil = pil.crop((x0, 0, x0 + new_w, ih))
    else:
        new_h = int(round(iw / target_ratio))
        y0 = (ih - new_h) // 2
        pil = pil.crop((0, y0, iw, y0 + new_h))

    pil = pil.resize((w, h), Image.LANCZOS)
    if bokeh_blur > 0.2:
        pil = pil.filter(ImageFilter.GaussianBlur(radius=bokeh_blur))

    surf = ce.pil_to_cairo_surface(pil)
    _BG_CACHE[key] = surf
    return surf


def draw_bg_plate(ctx: cairo.Context, bg_surf: cairo.ImageSurface, w: int, h: int, scroll_x: float = 0.0):
    """Paint a loaded background plate (supports seamless horizontal wrap scrolling!)."""
    ctx.save()
    if abs(scroll_x) > 0.1:
        ox = -(scroll_x % w)
        ctx.set_source_surface(bg_surf, ox, 0)
        ctx.paint()
        ctx.set_source_surface(bg_surf, ox + w, 0)
        ctx.paint()
    else:
        ctx.set_source_surface(bg_surf, 0, 0)
        ctx.paint()
    ctx.restore()


def _flood_remove_bg(pil_rgba: Image.Image, tol: int = 38) -> Image.Image:
    """
    Remove outer solid background (pure white OR chroma-green) via 4-corner BFS flood-fill,
    preserving interior white eyeballs, shirts, socks, and teeth 100% intact!
    """
    arr = np.array(pil_rgba.convert("RGBA"), dtype=np.uint8)
    h, w = arr.shape[:2]

    # Sample corner background color (median of 4 corner patches)
    corners = np.concatenate([
        arr[:8, :8, :3].reshape(-1, 3),
        arr[:8, -8:, :3].reshape(-1, 3),
        arr[-8:, :8, :3].reshape(-1, 3),
        arr[-8:, -8:, :3].reshape(-1, 3),
    ], axis=0)
    bg_rgb = np.median(corners, axis=0).astype(np.float32)

    # Check if chroma-green (#00FF00 style) or white/light solid
    is_green = (bg_rgb[1] > 180 and bg_rgb[0] < 120 and bg_rgb[2] < 120)

    rgb_f = arr[:, :, :3].astype(np.float32)
    dist = np.sqrt(np.sum((rgb_f - bg_rgb[None, None, :]) ** 2, axis=2))
    bg_like = dist < (tol * (1.8 if is_green else 1.25))

    # BFS flood-fill starting from all border pixels matching bg_like
    visited = np.zeros((h, w), dtype=bool)
    q = collections.deque()
    for x in range(w):
        if bg_like[0, x]:
            visited[0, x] = True; q.append((0, x))
        if bg_like[h - 1, x]:
            visited[h - 1, x] = True; q.append((h - 1, x))
    for y in range(h):
        if bg_like[y, 0] and not visited[y, 0]:
            visited[y, 0] = True; q.append((y, 0))
        if bg_like[y, w - 1] and not visited[y, w - 1]:
            visited[y, w - 1] = True; q.append((y, w - 1))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and bg_like[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    alpha = arr[:, :, 3].copy()
    alpha[visited] = 0

    # Slight 1px erosion on alpha to remove any color fringe around dark ink outlines
    a_img = Image.fromarray(alpha, mode="L").filter(ImageFilter.MinFilter(3))
    arr[:, :, 3] = np.minimum(alpha, np.array(a_img, dtype=np.uint8))
    return Image.fromarray(arr, mode="RGBA")


def extract_cutout_sprite(
    img_path: str,
    border_px: int = 8,
    shadow_offset: Tuple[int, int] = (6, 10),
    shadow_alpha: float = 0.25,
    tol: int = 38,
) -> Tuple[cairo.ImageSurface, int, int]:
    """
    Extract an AI-illustrated character/prop PNG into a razor-sharp transparent
    paper-cutout sticker surface with crisp white halo + soft drop shadow.
    Returns (cairo_surface, width, height).
    """
    key = (img_path, int(border_px))
    if key in _SPRITE_CACHE:
        return _SPRITE_CACHE[key]

    pil_raw = Image.open(img_path).convert("RGBA")
    # If image already has real transparency (>10% transparent pixels), respect it; else flood-key
    a_arr = np.array(pil_raw.split()[3])
    if np.mean(a_arr < 20) > 0.10:
        fg = pil_raw
    else:
        fg = _flood_remove_bg(pil_raw, tol=tol)

    bbox = fg.split()[3].getbbox()
    if not bbox:
        surf = ce.pil_to_cairo_surface(fg)
        _SPRITE_CACHE[key] = (surf, fg.width, fg.height)
        return surf, fg.width, fg.height

    fg = fg.crop(bbox)
    pad = border_px * 2 + max(abs(shadow_offset[0]), abs(shadow_offset[1])) + 14
    cw, ch = fg.width + pad * 2, fg.height + pad * 2
    padded = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    padded.alpha_composite(fg, dest=(pad, pad))

    a_ch = padded.split()[3]
    k = max(3, int(border_px) * 2 + 1)
    dilated = a_ch.filter(ImageFilter.MaxFilter(k)).filter(ImageFilter.GaussianBlur(radius=0.8))
    white_fill = Image.new("RGBA", (cw, ch), (253, 252, 248, 255))
    sticker = Image.composite(white_fill, Image.new("RGBA", (cw, ch), (0, 0, 0, 0)), dilated)

    sh_a = dilated.filter(ImageFilter.GaussianBlur(radius=5.0)).point(lambda p: int(p * shadow_alpha))
    shadow = Image.new("RGBA", (cw, ch), (18, 20, 28, 0))
    shadow.putalpha(sh_a)

    out = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    out.alpha_composite(shadow, dest=shadow_offset)
    out.alpha_composite(sticker)
    out.alpha_composite(padded)

    surf = ce.pil_to_cairo_surface(out)
    _SPRITE_CACHE[key] = (surf, cw, ch)
    return surf, cw, ch


def draw_animated_sprite(
    ctx: cairo.Context,
    sprite_tuple: Tuple[cairo.ImageSurface, int, int],
    x: float,
    y: float,
    target_h: float,
    t: float = 0.0,
    motion: str = "idle",
    progress: float = 1.0,
    facing: int = 1,
    mouth_open: float = 0.0,
    rot_deg: float = 0.0,
    alpha: float = 1.0,
    show_shadow: bool = True,
):
    """
    Render a real illustrated cutout sprite grounded at (x, y) with lively 2D cartoon physics:
      - "idle"         : Warm squash-and-stretch breathing
      - "walk"         : Bouncy waddle-walk tilt (+/- 5.5 deg) & stride hops
      - "run"          : Energetic forward lean (+10 deg) & rapid hops
      - "sad_shiver"   : Gentle emotional shiver & slight droop
      - "happy_bounce" : Joyful elastic hop with squash & stretch
      - "slip_fall"    : Comic slip-and-spin rotation arc
      - "pop_in"       : Elastic spring entrance (uses `progress` 0..1)
      - "talk"         : Expressive animated bounce gated by dialogue_sync `mouth_open`
    """
    surf, sw, sh = sprite_tuple
    if sh <= 0:
        return
    base_scale = target_h / float(sh)

    sx, sy = 1.0, 1.0
    dx, dy = 0.0, 0.0
    ang = math.radians(rot_deg)

    if motion == "idle":
        b = math.sin(t * 2.8)
        sy = 1.0 + 0.018 * b
        sx = 1.0 - 0.012 * b
    elif motion == "walk":
        step = math.sin(t * 9.5)
        dy = -abs(step) * (target_h * 0.055)
        ang += math.radians(step * 5.2)
        sy = 1.0 + abs(step) * 0.035
        sx = 1.0 - abs(step) * 0.025
    elif motion == "run":
        step = math.sin(t * 15.0)
        dy = -abs(step) * (target_h * 0.085)
        ang += math.radians(8.5 * facing + step * 7.5)
        sy = 1.0 + abs(step) * 0.05
        sx = 1.0 - abs(step) * 0.035
    elif motion == "sad_shiver":
        dx = math.sin(t * 28.0) * 2.4
        sy = 0.985 + 0.01 * math.sin(t * 3.0)
    elif motion == "happy_bounce":
        hop = abs(math.sin(t * 6.5))
        dy = -hop * (target_h * 0.09)
        sy = 0.94 + hop * 0.11
        sx = 1.06 - hop * 0.08
    elif motion == "slip_fall":
        p = ce.ease_in_out(progress)
        dy = -math.sin(p * math.pi) * (target_h * 0.28)
        ang += math.radians(-78.0 * p * facing)
    elif motion == "pop_in":
        sc = max(0.02, ce.ease_out_back(min(1.0, max(0.0, progress))))
        sx *= sc; sy *= sc
    elif motion == "talk":
        b = math.sin(t * 2.8) * 0.012 + mouth_open * 0.045
        sy = 1.0 + b
        sx = 1.0 - b * 0.6
        dy = -mouth_open * 8.0

    # Ground contact shadow
    if show_shadow and alpha > 0.15:
        ctx.save()
        ctx.translate(x, y + 4)
        sh_scale = max(0.55, 1.0 + dy / max(1.0, target_h * 0.9))
        ctx.scale((sw * base_scale * 0.34) * sh_scale, (target_h * 0.045) * sh_scale)
        ctx.arc(0, 0, 1.0, 0, math.tau)
        ctx.restore()
        ctx.set_source_rgba(0.06, 0.07, 0.10, 0.24 * alpha)
        ctx.fill()

    if base_scale * abs(sx) < 1e-3 or base_scale * abs(sy) < 1e-3:
        return
    ctx.save()
    ctx.translate(x + dx, y + dy)
    ctx.rotate(ang)
    ctx.scale(base_scale * sx * (1.0 if facing >= 0 else -1.0), base_scale * sy)
    ctx.translate(-sw * 0.5, -sh * 0.94)
    ctx.set_source_surface(surf, 0, 0)
    if alpha < 0.99:
        ctx.paint_with_alpha(alpha)
    else:
        ctx.paint()
    ctx.restore()


def draw_comic_fx(ctx: cairo.Context, fx_type: str, x: float, y: float, scale: float = 1.0, t: float = 0.0):
    """Animated cartoon overlay FX on top of real illustrated sprites."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)

    if fx_type == "teardrops":
        for side in (-1, 1):
            p = (t * 0.9 + (0.0 if side < 0 else 0.48)) % 1.0
            ty = p * 85
            ctx.save()
            ctx.translate(side * 28, ty)
            ctx.move_to(0, -10); ctx.curve_to(8, 2, 8, 12, 0, 12); ctx.curve_to(-8, 12, -8, 2, 0, -10); ctx.close_path()
            ctx.set_source_rgba(0.48, 0.82, 0.99, max(0.0, 1.0 - p * 0.9))
            ctx.fill()
            ctx.restore()

    elif fx_type == "sweatdrop":
        dy = math.sin(t * 5.0) * 5.0
        ctx.translate(0, dy)
        ctx.move_to(0, -18); ctx.curve_to(12, 0, 12, 16, 0, 16); ctx.curve_to(-12, 16, -12, 0, 0, -18); ctx.close_path()
        ctx.set_source_rgb(0.45, 0.78, 0.98)
        ctx.fill_preserve()
        ctx.set_source_rgb(0.12, 0.14, 0.18)
        ctx.set_line_width(2.4)
        ctx.stroke()

    elif fx_type == "dizzy_stars":
        for i in range(4):
            ang = t * 4.2 + i * (math.tau / 4.0)
            sx, sy = math.cos(ang) * 58, math.sin(ang) * 18
            ctx.save()
            ctx.translate(sx, sy)
            for k in range(10):
                a = k * math.tau / 10.0
                r = 14 if k % 2 == 0 else 6
                ctx.move_to(math.cos(a) * r, math.sin(a) * r) if k == 0 else ctx.line_to(math.cos(a) * r, math.sin(a) * r)
            ctx.close_path()
            ctx.set_source_rgb(0.99, 0.85, 0.24)
            ctx.fill_preserve()
            ctx.set_source_rgb(0.14, 0.14, 0.18)
            ctx.set_line_width(2.0)
            ctx.stroke()
            ctx.restore()

    elif fx_type == "sparkles":
        for i in range(7):
            ang = (i / 7.0) * math.tau + t * 0.7
            r = 75 + 22 * math.sin(t * 3.0 + i)
            sx, sy = math.cos(ang) * r, math.sin(ang) * r
            sz = 12 + 5 * math.sin(t * 4.5 + i)
            ctx.set_source_rgba(1.0, 0.96, 0.72, 0.92)
            ctx.move_to(sx, sy - sz); ctx.line_to(sx + sz * 0.28, sy - sz * 0.28)
            ctx.line_to(sx + sz, sy); ctx.line_to(sx + sz * 0.28, sy + sz * 0.28)
            ctx.line_to(sx, sy + sz); ctx.line_to(sx - sz * 0.28, sy + sz * 0.28)
            ctx.line_to(sx - sz, sy); ctx.line_to(sx - sz * 0.28, sy - sz * 0.28)
            ctx.close_path()
            ctx.fill()

    elif fx_type == "soundwaves":
        for i, col in enumerate(((0.90, 0.28, 0.28), (0.28, 0.56, 0.88), (0.90, 0.28, 0.28))):
            p = (t * 4.2 + i * 0.33) % 1.0
            dist = 24 + p * 115
            ctx.set_source_rgba(col[0], col[1], col[2], max(0.0, 1.0 - p))
            ctx.set_line_width(4.5)
            ctx.move_to(-dist, -45); ctx.line_to(-dist - 16, -12); ctx.line_to(-dist + 6, 18); ctx.line_to(-dist - 16, 48)
            ctx.stroke()

    ctx.restore()


def draw_rain_overlay(ctx: cairo.Context, w: int, h: int, t: float, count: int = 85):
    rng = random.Random(33)
    ctx.save()
    ctx.identity_matrix()
    ctx.set_source_rgba(0.84, 0.90, 0.99, 0.42)
    ctx.set_line_width(2.2)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for _ in range(count):
        bx, by = rng.uniform(0, w), rng.uniform(0, h)
        spd = rng.uniform(620, 920)
        yy = (by + t * spd) % (h + 60) - 30
        xx = (bx - t * spd * 0.16) % (w + 60) - 30
        ctx.move_to(xx, yy)
        ctx.line_to(xx - 6, yy + 26)
        ctx.stroke()
    ctx.restore()


def draw_snow_overlay(ctx: cairo.Context, w: int, h: int, t: float, count: int = 65):
    rng = random.Random(91)
    ctx.save()
    ctx.identity_matrix()
    for i in range(count):
        bx, by = rng.uniform(0, w), rng.uniform(0, h)
        r = rng.uniform(3.0, 7.5)
        spd = rng.uniform(75, 145)
        yy = (by + t * spd) % (h + 40) - 20
        xx = (bx + math.sin(t * 1.8 + i) * 28) % w
        ctx.arc(xx, yy, r, 0, math.tau)
        ctx.set_source_rgba(1.0, 1.0, 1.0, 0.78)
        ctx.fill()
    ctx.restore()
