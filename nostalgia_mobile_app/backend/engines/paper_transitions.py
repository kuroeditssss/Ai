#!/usr/bin/env python3
"""
paper_transitions.py — Multi-Directional Torn-Paper Transitions for V9.1
Drop-in transition module ONLY (zero changes to V9 characters, outlines, colors, or lip-sync).
Supported modes:
  - 'lr'    : Left-to-Right torn-paper wipe
  - 'rl'    : Right-to-Left torn-paper wipe
  - 'tb'    : Top-to-Bottom torn-paper push
  - 'bt'    : Bottom-to-Top torn-paper push
  - 'split' : Center Split-Rip (frame tears vertically down the center and pulls apart)
"""

import numpy as np
from PIL import Image


def _ease_in_out_cubic(t):
    t = max(0.0, min(1.0, float(t)))
    return 4.0 * t * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def _jagged_offsets(length, amp=16.0, seed=7):
    rng = np.random.default_rng(seed)
    steps = max(12, length // 22)
    pts = rng.uniform(-amp, amp, steps)
    xs = np.linspace(0, steps - 1, length)
    return np.interp(xs, np.arange(steps), pts)


def _tear_mask_and_edge(H, W, axis, pos, flip=False, seed=7, edge_px=10):
    if axis == "x":
        jag = _jagged_offsets(H, amp=15.0, seed=seed)
        boundary = pos + jag[:, None]
        grid = np.arange(W, dtype=np.float32)[None, :]
    else:
        jag = _jagged_offsets(W, amp=15.0, seed=seed)
        boundary = pos + jag[None, :]
        grid = np.arange(H, dtype=np.float32)[:, None]

    dist = (boundary - grid) if not flip else (grid - boundary)
    mask_b = dist >= 0.0
    rim = (dist >= -edge_px) & (dist < edge_px * 0.55)
    shadow = (dist < -edge_px) & (dist >= -(edge_px + 18))
    return mask_b, rim, shadow


def composite_torn_transition(img_a, img_b, prog, mode="lr", seed=7):
    """Blends PIL RGB frames img_a -> img_b using a crisp white jagged torn-paper edge."""
    p = _ease_in_out_cubic(prog)
    if p <= 0.001:
        return img_a
    if p >= 0.999:
        return img_b

    a = np.asarray(img_a, dtype=np.uint8)
    b = np.asarray(img_b, dtype=np.uint8)
    H, W, _ = a.shape

    if mode == "split":
        out = b.copy()
        jag = _jagged_offsets(H, amp=22.0, seed=seed)
        shift = int(p * (W * 0.56))
        yy = np.arange(H)[:, None]
        xx = np.arange(W)[None, :]
        center = W * 0.5 + jag[:, None]
        yy_full = np.broadcast_to(yy, (H, W))

        left_bound = center - shift
        mask_l = xx < left_bound
        src_xl = np.broadcast_to(np.clip((xx + shift).astype(np.int32), 0, W - 1), (H, W))
        out[mask_l] = a[yy_full[mask_l], src_xl[mask_l]]

        right_bound = center + shift
        mask_r = xx >= right_bound
        src_xr = np.broadcast_to(np.clip((xx - shift).astype(np.int32), 0, W - 1), (H, W))
        out[mask_r] = a[yy_full[mask_r], src_xr[mask_r]]

        rim_l = (xx >= left_bound - 9) & (xx < left_bound + 3)
        rim_r = (xx >= right_bound - 3) & (xx < right_bound + 9)
        sh_l = (xx >= left_bound + 3) & (xx < left_bound + 20)
        sh_r = (xx >= right_bound - 20) & (xx < right_bound - 3)
        out[sh_l | sh_r] = (out[sh_l | sh_r].astype(np.float32) * 0.68).astype(np.uint8)
        out[rim_l | rim_r] = np.array([248, 245, 238], dtype=np.uint8)
        return Image.fromarray(out, mode="RGB")

    out = a.copy()
    if mode == "lr":
        pos = p * (W + 40) - 20
        mask_b, rim, shadow = _tear_mask_and_edge(H, W, "x", pos, flip=False, seed=seed)
    elif mode == "rl":
        pos = (1.0 - p) * (W + 40) - 20
        mask_b, rim, shadow = _tear_mask_and_edge(H, W, "x", pos, flip=True, seed=seed)
    elif mode == "tb":
        pos = p * (H + 40) - 20
        mask_b, rim, shadow = _tear_mask_and_edge(H, W, "y", pos, flip=False, seed=seed)
    else:  # 'bt'
        pos = (1.0 - p) * (H + 40) - 20
        mask_b, rim, shadow = _tear_mask_and_edge(H, W, "y", pos, flip=True, seed=seed)

    out[mask_b] = b[mask_b]
    out[shadow] = (out[shadow].astype(np.float32) * 0.70).astype(np.uint8)
    out[rim] = np.array([248, 245, 238], dtype=np.uint8)
    return Image.fromarray(out, mode="RGB")
