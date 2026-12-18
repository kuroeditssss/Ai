#!/usr/bin/env python3
"""
cutout_engine.py — V3.0 Core 2D Paper-Cutout Nostalgia Cinema Engine (@iamnamang style)
========================================================================================
PyCairo + Pillow 1080p 30fps engine powering V3.0 Hybrid AI-Illustrated Cutout Cinema:
  - Camera2D with smooth Ken Burns zoom/pan (world-space vs screen-space safe!)
  - Warm watercolor / craft-paper grain overlay
  - Torn-paper vertical page-swipe transition between scenes
  - Tilted yellow masking-tape hook banner + dark sub-tag + red starburst PART badge
  - Snappy 2-to-4 word torn-paper white subtitle strip with crimson-red (#D92B2B) keyword
  - Warm acoustic lo-fi nostalgia BGM synthesizer + silky low-pass gentle rain foley
  - Fast 30fps FFmpeg MP4 streaming encoder (YUV420p, AAC 192k)
"""
import math
import os
import random
import subprocess
import wave
from typing import Callable, Dict, List, Optional, Tuple

import cairo
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

_FONT_PATHS_LATIN = [
    "/usr/share/fonts/truetype/remy-style-packs/Montserrat-Bold.ttf",
    "/usr/share/fonts/truetype/remy-style-packs/Anton-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
_FONT_PATHS_IMPACT = [
    "/usr/share/fonts/truetype/remy-style-packs/Anton-Regular.ttf",
    "/usr/share/fonts/truetype/remy-style-packs/Montserrat-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
]
_FONT_PATHS_DEV = [
    "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSerifDevanagari-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
]

_FONT_CACHE: Dict[Tuple[str, int], ImageFont.FreeTypeFont] = {}
_GRAIN_CACHE: Dict[Tuple[int, int], cairo.ImageSurface] = {}


def load_font(size: int, style: str = "latin") -> ImageFont.FreeTypeFont:
    key = (style, int(size))
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    paths = (
        _FONT_PATHS_DEV
        if style == "dev"
        else _FONT_PATHS_IMPACT
        if style == "impact"
        else _FONT_PATHS_LATIN
    )
    for p in paths:
        if os.path.exists(p):
            f = ImageFont.truetype(p, int(size))
            _FONT_CACHE[key] = f
            return f
    f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f


def has_devanagari(text: str) -> bool:
    return any("\u0900" <= ch <= "\u097F" for ch in text)


def get_canvas_size(aspect: str = "9:16") -> Tuple[int, int]:
    norm = str(aspect or "9:16").strip().lower()
    if norm in ("16:9", "landscape", "long", "horizontal"):
        return 1920, 1080
    return 1080, 1920


def hex_rgb(h: str) -> Tuple[float, float, float]:
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * max(0.0, min(1.0, t))


def ease_in_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def ease_out_back(t: float) -> float:
    t = max(0.0, min(1.0, t))
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


def pil_to_cairo_surface(pil_img: Image.Image) -> cairo.ImageSurface:
    rgba = pil_img.convert("RGBA")
    arr = np.array(rgba, dtype=np.uint8)
    a = arr[:, :, 3:4].astype(np.float32) / 255.0
    bgra = np.empty_like(arr)
    bgra[:, :, 0] = np.clip(arr[:, :, 2] * a[:, :, 0], 0, 255).astype(np.uint8)
    bgra[:, :, 1] = np.clip(arr[:, :, 1] * a[:, :, 0], 0, 255).astype(np.uint8)
    bgra[:, :, 2] = np.clip(arr[:, :, 0] * a[:, :, 0], 0, 255).astype(np.uint8)
    bgra[:, :, 3] = arr[:, :, 3]
    h, w = bgra.shape[:2]
    data = bytearray(bgra.tobytes())
    return cairo.ImageSurface.create_for_data(data, cairo.FORMAT_ARGB32, w, h, w * 4)


def cairo_surface_to_pil(surf: cairo.ImageSurface) -> Image.Image:
    w, h = surf.get_width(), surf.get_height()
    buf = np.frombuffer(surf.get_data(), dtype=np.uint8).reshape((h, w, 4)).copy()
    rgba = np.empty_like(buf)
    rgba[:, :, 0] = buf[:, :, 2]
    rgba[:, :, 1] = buf[:, :, 1]
    rgba[:, :, 2] = buf[:, :, 0]
    rgba[:, :, 3] = buf[:, :, 3]
    return Image.fromarray(rgba, mode="RGBA")


def composite_pil_onto_cairo(
    ctx: cairo.Context,
    pil_img: Image.Image,
    x: float = 0,
    y: float = 0,
    screen_space: bool = True,
):
    """
    Composite a PIL image onto Cairo context.
    screen_space=True resets matrix (for UI banners/subtitles).
    screen_space=False respects active Camera2D zoom/pan (for world-space props/text!).
    """
    surf = pil_to_cairo_surface(pil_img)
    ctx.save()
    if screen_space:
        ctx.identity_matrix()
    ctx.set_source_surface(surf, x, y)
    ctx.paint()
    ctx.restore()


def get_paper_grain_surface(w: int, h: int, strength: float = 0.075) -> cairo.ImageSurface:
    key = (w, h)
    if key in _GRAIN_CACHE:
        return _GRAIN_CACHE[key]
    rng = np.random.default_rng(42)
    sw, sh = max(64, w // 2), max(64, h // 2)
    noise = rng.normal(128, 34, (sh, sw)).clip(0, 255).astype(np.uint8)
    weave_x = (np.sin(np.linspace(0, sw * 0.55, sw))[None, :] * 9).astype(np.int16)
    weave_y = (np.sin(np.linspace(0, sh * 0.55, sh))[:, None] * 9).astype(np.int16)
    grain = np.clip(noise.astype(np.int16) + weave_x + weave_y, 0, 255).astype(np.uint8)
    rgba = np.zeros((sh, sw, 4), dtype=np.uint8)
    rgba[:, :, 0] = np.clip(grain * 1.02, 0, 255).astype(np.uint8)
    rgba[:, :, 1] = np.clip(grain * 0.99, 0, 255).astype(np.uint8)
    rgba[:, :, 2] = np.clip(grain * 0.92, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = int(255 * strength)
    pil_g = Image.fromarray(rgba, mode="RGBA").resize((w, h), Image.BILINEAR)
    surf = pil_to_cairo_surface(pil_g)
    _GRAIN_CACHE[key] = surf
    return surf


def apply_paper_grain(ctx: cairo.Context, w: int, h: int, strength: float = 0.075):
    grain = get_paper_grain_surface(w, h, strength=strength)
    ctx.save()
    ctx.identity_matrix()
    ctx.set_source_surface(grain, 0, 0)
    ctx.paint()
    ctx.restore()


class Camera2D:
    def __init__(self, w: int, h: int, zoom: float = 1.0, pan_x: float = 0.0, pan_y: float = 0.0):
        self.w = w
        self.h = h
        self.zoom = zoom
        self.pan_x = pan_x
        self.pan_y = pan_y

    def apply(self, ctx: cairo.Context):
        ctx.translate(self.w * 0.5 + self.pan_x, self.h * 0.5 + self.pan_y)
        ctx.scale(self.zoom, self.zoom)
        ctx.translate(-self.w * 0.5, -self.h * 0.5)

    @classmethod
    def ken_burns(
        cls,
        w: int,
        h: int,
        progress: float,
        z0: float = 1.0,
        z1: float = 1.10,
        px0: float = 0.0,
        px1: float = 0.0,
        py0: float = 0.0,
        py1: float = 0.0,
    ):
        p = ease_in_out(progress)
        return cls(w, h, zoom=lerp(z0, z1, p), pan_x=lerp(px0, px1, p), pan_y=lerp(py0, py1, p))


def composite_torn_paper_transition(
    surf_prev: cairo.ImageSurface,
    surf_next: cairo.ImageSurface,
    progress: float,
    direction: str = "left",
    seed: int = 7,
) -> cairo.ImageSurface:
    w, h = surf_prev.get_width(), surf_prev.get_height()
    p = ease_in_out(progress)
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(out)
    ctx.set_source_surface(surf_prev, 0, 0)
    ctx.paint()
    if p <= 0.001:
        return out
    if p >= 0.999:
        ctx.set_source_surface(surf_next, 0, 0)
        ctx.paint()
        return out

    rng = random.Random(seed)
    steps = 48
    edge_x = lerp(w + 40, -40, p) if direction == "left" else lerp(-40, w + 40, p)
    jag_pts = [(edge_x + rng.uniform(-16.0, 16.0), (i / float(steps)) * h) for i in range(steps + 1)]

    ctx.save()
    ctx.new_path()
    if direction == "left":
        ctx.move_to(w + 60, 0)
        for px, py in jag_pts:
            ctx.line_to(px, py)
        ctx.line_to(w + 60, h)
    else:
        ctx.move_to(-60, 0)
        for px, py in jag_pts:
            ctx.line_to(px, py)
        ctx.line_to(-60, h)
    ctx.close_path()
    ctx.clip()
    ctx.set_source_surface(surf_next, 0, 0)
    ctx.paint()
    ctx.restore()

    ctx.save()
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.new_path()
    for idx, (px, py) in enumerate(jag_pts):
        off = -7 if direction == "left" else 7
        ctx.move_to(px + off, py) if idx == 0 else ctx.line_to(px + off, py)
    ctx.set_source_rgba(0, 0, 0, 0.25)
    ctx.set_line_width(14)
    ctx.stroke()

    ctx.new_path()
    for idx, (px, py) in enumerate(jag_pts):
        ctx.move_to(px, py) if idx == 0 else ctx.line_to(px, py)
    ctx.set_source_rgba(0.98, 0.97, 0.94, 0.98)
    ctx.set_line_width(12)
    ctx.stroke()
    ctx.restore()
    return out


def draw_top_title_banner(
    ctx: cairo.Context,
    w: int,
    h: int,
    main_title: str,
    sub_tag: str = "",
    part_badge: str = "",
    alpha: float = 1.0,
    t: float = 0.0,
):
    if alpha <= 0.01 or not main_title:
        return
    is_vert = h > w
    cy = int(h * (0.145 if is_vert else 0.11))
    scale_in = ease_out_back(min(1.0, t / 0.35)) if t < 0.35 else 1.0

    is_dev = has_devanagari(main_title)
    f_size = int(w * (0.052 if is_vert else 0.032))
    font = load_font(f_size, style="dev" if is_dev else "impact")
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bbox = dummy.textbbox((0, 0), main_title, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]

    pad_x = int(w * 0.055)
    pad_y = int(th * 0.42)
    bw = min(int(w * 0.84), tw + pad_x * 2)
    bh = th + pad_y * 2

    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    layer = Image.new("RGBA", (bw + 80, bh + 120), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ox, oy = 40, 56

    rng = random.Random(101)
    pts = [(ox, oy), (ox + bw, oy)]
    for i in range(1, 8):
        pts.append((ox + bw + rng.randint(-9, 6), oy + int(bh * i / 8)))
    pts.extend([(ox + bw, oy + bh), (ox, oy + bh)])
    for i in range(7, 0, -1):
        pts.append((ox + rng.randint(-6, 9), oy + int(bh * i / 8)))

    ld.polygon([(px + 4, py + 7) for px, py in pts], fill=(0, 0, 0, int(65 * alpha)))
    ld.polygon(pts, fill=(246, 208, 63, int(245 * alpha)))
    ld.rectangle([ox + 8, oy + 4, ox + bw - 8, oy + 10], fill=(255, 236, 140, int(120 * alpha)))

    tx = ox + (bw - tw) // 2 - bbox[0]
    ty = oy + (bh - th) // 2 - bbox[1]
    ld.text((tx, ty), main_title, font=font, fill=(24, 24, 28, int(255 * alpha)))

    if sub_tag:
        sf_size = int(f_size * 0.52)
        sfont = load_font(sf_size, style="dev" if has_devanagari(sub_tag) else "latin")
        sb = dummy.textbbox((0, 0), sub_tag, font=sfont)
        stw, sth = sb[2] - sb[0], sb[3] - sb[1]
        sp_x, sp_y = 20, 8
        sbw, sbh = stw + sp_x * 2, sth + sp_y * 2
        sx = ox + (bw - sbw) // 2
        sy = oy - sbh + 4
        ld.rounded_rectangle([sx, sy, sx + sbw, sy + sbh], radius=6, fill=(28, 32, 42, int(245 * alpha)))
        ld.text((sx + sp_x - sb[0], sy + sp_y - sb[1]), sub_tag, font=sfont, fill=(250, 248, 240, int(255 * alpha)))

    rotated = layer.rotate(2.2, resample=Image.BICUBIC, expand=True)
    if scale_in != 1.0:
        rotated = rotated.resize((max(10, int(rotated.width * scale_in)), max(10, int(rotated.height * scale_in))), Image.BILINEAR)

    px = (w - rotated.width) // 2
    py = cy - rotated.height // 2
    canvas.alpha_composite(rotated, dest=(px, py))

    if part_badge:
        bx = min(w - 115, px + rotated.width - 55)
        by = max(95, py + 24)
        star_pts = [
            (bx + math.cos((i / 28.0) * math.tau) * (56 if i % 2 == 0 else 42),
             by + math.sin((i / 28.0) * math.tau) * (56 if i % 2 == 0 else 42))
            for i in range(28)
        ]
        cd = ImageDraw.Draw(canvas)
        cd.polygon([(x + 3, y + 5) for x, y in star_pts], fill=(0, 0, 0, int(70 * alpha)))
        cd.polygon(star_pts, fill=(224, 48, 42, int(250 * alpha)))
        pf = load_font(int(f_size * 0.46), style="impact")
        pb = dummy.textbbox((0, 0), part_badge, font=pf)
        cd.text((bx - (pb[2] - pb[0]) // 2 - pb[0], by - (pb[3] - pb[1]) // 2 - pb[1]), part_badge, font=pf, fill=(255, 244, 150, int(255 * alpha)))

    composite_pil_onto_cairo(ctx, canvas, screen_space=True)


def draw_torn_paper_subtitle(
    ctx: cairo.Context,
    w: int,
    h: int,
    text: str,
    highlight_word: str = "",
    watermark: str = "",
    y_ratio: Optional[float] = None,
):
    if not text or not text.strip():
        return
    is_vert = h > w
    cy = int(h * (y_ratio if y_ratio is not None else (0.815 if is_vert else 0.875)))
    is_dev = has_devanagari(text)
    f_size = int(w * (0.044 if is_vert else 0.028))
    font = load_font(f_size, style="dev" if is_dev else "latin")
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))

    max_text_w = int(w * (0.76 if is_vert else 0.72))
    words = text.strip().split()
    lines: List[List[str]] = []
    cur: List[str] = []
    for wd in words:
        tb = dummy.textbbox((0, 0), " ".join(cur + [wd]), font=font)
        if cur and (tb[2] - tb[0]) > max_text_w:
            lines.append(cur)
            cur = [wd]
        else:
            cur.append(wd)
    if cur:
        lines.append(cur)
    lines = lines[:2]

    line_metrics = []
    max_lw, total_th = 0, 0
    line_gap = int(f_size * 0.24)
    for ln in lines:
        b = dummy.textbbox((0, 0), " ".join(ln), font=font)
        lw, lh = b[2] - b[0], b[3] - b[1]
        line_metrics.append((ln, lw, lh, b[1]))
        max_lw = max(max_lw, lw)
        total_th += lh
    total_th += line_gap * max(0, len(lines) - 1)

    pad_x = int(w * (0.055 if is_vert else 0.032))
    pad_y = int(f_size * 0.42)
    box_w = min(int(w * 0.88), max_lw + pad_x * 2)
    box_h = total_th + pad_y * 2
    x0 = (w - box_w) // 2
    y0 = cy - box_h // 2

    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    rng = random.Random(hash(text) & 0xFFFF)
    pts = []
    for i in range(25):
        pts.append((x0 + (box_w * i / 24.0), y0 + rng.uniform(-3.0, 3.0)))
    for i in range(1, 6):
        pts.append((x0 + box_w + rng.uniform(-7.0, 5.0), y0 + (box_h * i / 6.0)))
    for i in range(24, -1, -1):
        pts.append((x0 + (box_w * i / 24.0), y0 + box_h + rng.uniform(-3.0, 3.0)))
    for i in range(5, 0, -1):
        pts.append((x0 + rng.uniform(-5.0, 7.0), y0 + (box_h * i / 6.0)))

    d.polygon([(px + 3, py + 7) for px, py in pts], fill=(0, 0, 0, 72))
    d.polygon(pts, fill=(249, 247, 241, 250))

    if watermark:
        wf = load_font(int(f_size * 0.46), style="latin")
        wb = dummy.textbbox((0, 0), watermark, font=wf)
        d.text(((w - (wb[2] - wb[0])) // 2, y0 - int(f_size * 0.72)), watermark, font=wf, fill=(255, 255, 255, 165))

    hl_tokens = [tok.strip(".,!?…\"'—-").lower() for tok in (highlight_word or "").split() if tok.strip()]
    cur_y = y0 + pad_y
    sp_w = dummy.textbbox((0, 0), " ", font=font)[2]
    for ln, lw, lh, y_off in line_metrics:
        cur_x = (w - lw) // 2
        for wd in ln:
            is_hl = bool(hl_tokens) and (wd.strip(".,!?…\"'—-").lower() in hl_tokens)
            col = (217, 40, 40, 255) if is_hl else (28, 30, 36, 255)
            wb = dummy.textbbox((0, 0), wd, font=font)
            d.text((cur_x - wb[0], cur_y - y_off), wd, font=font, fill=col)
            cur_x += (wb[2] - wb[0]) + sp_w
        cur_y += lh + line_gap

    composite_pil_onto_cairo(ctx, canvas, screen_space=True)


def generate_warm_nostalgia_bgm(out_wav: str, duration_sec: float, sr: int = 44100):
    n = int(round(duration_sec * sr))
    t = np.linspace(0, duration_sec, n, endpoint=False, dtype=np.float32)
    chords = [
        [261.63, 329.63, 392.00, 493.88],
        [220.00, 261.63, 329.63, 392.00],
        [174.61, 220.00, 261.63, 329.63],
        [196.00, 246.94, 293.66, 392.00],
    ]
    bar_sec = 4.0
    sig = np.zeros(n, dtype=np.float32)
    for b_idx in range(int(math.ceil(duration_sec / bar_sec))):
        t0 = b_idx * bar_sec
        t1 = min(duration_sec, (b_idx + 1) * bar_sec)
        i0, i1 = int(t0 * sr), int(t1 * sr)
        if i1 <= i0:
            continue
        lt = t[i0:i1] - t0
        notes = chords[b_idx % len(chords)]
        pad_env = np.minimum(1.0, lt / 0.35) * np.exp(-lt * 0.28)
        bar_sig = np.zeros(i1 - i0, dtype=np.float32)
        for ni, freq in enumerate(notes):
            bar_sig += (0.55 * np.sin(2 * np.pi * freq * lt) + 0.14 * np.sin(2 * np.pi * freq * 2.0 * lt)) * pad_env
            arp_t0 = ni * 0.75
            arp_mask = lt >= arp_t0
            if np.any(arp_mask):
                at = lt[arp_mask] - arp_t0
                a_env = np.minimum(1.0, at / 0.025) * np.exp(-at * 1.45)
                bar_sig[arp_mask] += 0.32 * np.sin(2 * np.pi * freq * 2.0 * at) * a_env
        sig[i0:i1] += bar_sig

    fi, fo = min(n, int(1.2 * sr)), min(n, int(1.5 * sr))
    sig[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    sig[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)
    peak = float(np.max(np.abs(sig))) + 1e-6
    sig = (sig / peak * 0.28 * 32767.0).astype(np.int16)
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes(sig.tobytes())


def mix_voiceover_and_nostalgia_audio(
    vo_wav: str,
    out_wav: str,
    bgm_wav: Optional[str] = None,
    bgm_volume: float = 0.20,
    transition_times: Optional[List[float]] = None,
    rain_windows: Optional[List[Tuple[float, float]]] = None,
):
    vo_clean = out_wav + ".vo_clean.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-i", vo_wav, "-ac", "1", "-ar", "44100", "-sample_fmt", "s16", vo_clean],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    with wave.open(vo_clean, "rb") as wf:
        sr = wf.getframerate()
        vo = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    dur = len(vo) / float(sr)

    if not bgm_wav or not os.path.exists(bgm_wav):
        bgm_wav = out_wav + ".bgm_auto.wav"
        generate_warm_nostalgia_bgm(bgm_wav, dur + 0.5, sr=sr)
        bgm_clean = bgm_wav
    else:
        bgm_clean = out_wav + ".bgm_clean.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-stream_loop", "-1", "-i", bgm_wav, "-t", f"{dur:.3f}", "-ac", "1", "-ar", "44100", "-sample_fmt", "s16", bgm_clean],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )

    with wave.open(bgm_clean, "rb") as wf:
        bgm = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    bgm = np.pad(bgm, (0, len(vo) - len(bgm))) if len(bgm) < len(vo) else bgm[: len(vo)]
    mix = vo * 0.96 + bgm * bgm_volume

    rng = np.random.default_rng(77)
    if transition_times:
        for tt in transition_times:
            i0 = int(max(0, tt - 0.08) * sr)
            i1 = min(len(mix), i0 + int(0.20 * sr))
            if i1 > i0 + 10:
                seg_n = i1 - i0
                noise = np.convolve(rng.normal(0, 1, seg_n).astype(np.float32), np.ones(16, dtype=np.float32) / 16.0, mode="same")
                env = np.maximum(0.0, np.sin(np.linspace(0, np.pi, seg_n, dtype=np.float32))) ** 1.6
                mix[i0:i1] += noise * env * 0.065

    if rain_windows:
        kernel = np.hanning(64).astype(np.float32)
        kernel /= np.sum(kernel)
        for r0, r1 in rain_windows:
            i0, i1 = max(0, int(r0 * sr)), min(len(mix), int(r1 * sr))
            if i1 > i0 + 100:
                seg_n = i1 - i0
                rain = np.convolve(rng.normal(0, 1, seg_n).astype(np.float32), kernel, mode="same")
                fade = min(seg_n // 4, int(0.5 * sr))
                env = np.ones(seg_n, dtype=np.float32)
                if fade > 0:
                    env[:fade] = np.linspace(0, 1, fade, dtype=np.float32)
                    env[-fade:] = np.linspace(1, 0, fade, dtype=np.float32)
                mix[i0:i1] += rain * env * 0.011

    mix = np.clip(np.nan_to_num(mix, nan=0.0), -0.98, 0.98)
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((mix * 32767.0).astype(np.int16).tobytes())

    for tmp in (vo_clean, out_wav + ".bgm_auto.wav", out_wav + ".bgm_clean.wav"):
        if os.path.exists(tmp):
            os.remove(tmp)


class VideoWriter30FPS:
    def __init__(self, out_mp4: str, w: int, h: int, audio_wav: str, fps: int = 30):
        self.w, self.h, self.fps = w, h, fps
        cmd = [
            "ffmpeg", "-y",
            "-f", "rawvideo", "-pix_fmt", "bgra",
            "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
            "-i", audio_wav,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest", "-movflags", "+faststart",
            out_mp4,
        ]
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def write_surface(self, surf: cairo.ImageSurface):
        self.proc.stdin.write(surf.get_data())

    def close(self):
        if self.proc.stdin:
            self.proc.stdin.close()
        self.proc.wait()
        if self.proc.returncode != 0:
            raise RuntimeError(f"FFmpeg exited with code {self.proc.returncode}")


def build_namang_caption_surface(w: int, text: str, highlight: str = "", watermark: str = "@MANISHTHETECH", seed: int = 101):
    """Exact @iamnamang single-line jagged torn-paper caption strip with auto-fit font (zero clipping)."""
    font_cap = "/usr/share/fonts/truetype/remy-style-packs/Anton-Regular.ttf"
    font_wm = "/usr/share/fonts/truetype/remy-style-packs/Montserrat-Bold.ttf"
    if not os.path.exists(font_cap):
        font_cap = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    if not os.path.exists(font_wm):
        font_wm = font_cap

    max_text_w = w - 210
    font_size = 64
    while font_size >= 38:
        fnt = ImageFont.truetype(font_cap, font_size)
        dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
        bbox = dummy.textbbox((0, 0), text, font=fnt)
        if (bbox[2] - bbox[0]) <= max_text_w:
            break
        font_size -= 3

    fnt = ImageFont.truetype(font_cap, font_size)
    wm_font = ImageFont.truetype(font_wm, 26)
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bbox = dummy.textbbox((0, 0), text, font=fnt)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]

    pad_x, pad_y = 42, 24
    box_w, box_h = tw + pad_x * 2, th + pad_y * 2
    strip_h = box_h + 90
    img = Image.new("RGBA", (w, strip_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    cx = w // 2
    x0, x1 = cx - box_w // 2, cx + box_w // 2
    y0, y1 = 46, 46 + box_h

    if watermark:
        wbb = draw.textbbox((0, 0), watermark, font=wm_font)
        ww = wbb[2] - wbb[0]
        draw.text((cx - ww // 2 + 1, y0 - 38 + 1), watermark, font=wm_font, fill=(0, 0, 0, 95))
        draw.text((cx - ww // 2, y0 - 38), watermark, font=wm_font, fill=(255, 255, 255, 195))

    rng = np.random.default_rng(seed)
    pts = []
    steps_x = max(14, box_w // 28)
    for i in range(steps_x + 1):
        pts.append((x0 + (x1 - x0) * (i / steps_x), y0 + float(rng.uniform(-4.5, 4.5))))
    for i in range(1, 5):
        pts.append((x1 + float(rng.uniform(-5.5, 5.5)), y0 + (y1 - y0) * (i / 5.0)))
    for i in range(steps_x, -1, -1):
        pts.append((x0 + (x1 - x0) * (i / steps_x), y1 + float(rng.uniform(-4.5, 4.5))))
    for i in range(4, 0, -1):
        pts.append((x0 + float(rng.uniform(-5.5, 5.5)), y0 + (y1 - y0) * (i / 5.0)))

    draw.polygon([(pt[0] + 5, pt[1] + 7) for pt in pts], fill=(18, 14, 12, 115))
    draw.polygon(pts, fill=(252, 249, 242, 252))

    tx = cx - tw // 2
    ty = y0 + (box_h - th) // 2 - bbox[1]
    if highlight and highlight in text:
        idx = text.find(highlight)
        cur_x = tx
        for part, col in [(text[:idx], (24, 22, 26, 255)), (text[idx:idx+len(highlight)], (214, 28, 36, 255)), (text[idx+len(highlight):], (24, 22, 26, 255))]:
            if part:
                draw.text((cur_x, ty), part, font=fnt, fill=col)
                cur_x += draw.textlength(part, font=fnt)
    else:
        draw.text((tx, ty), text, font=fnt, fill=(24, 22, 26, 255))

    return pil_to_cairo_surface(img), strip_h
