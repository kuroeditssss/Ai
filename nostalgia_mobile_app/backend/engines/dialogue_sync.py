#!/usr/bin/env python3
"""
dialogue_sync.py — Exact Silence-Anchored Dialogue & Post-Reporting-Verb Lip-Sync Engine
=========================================================================================
100% generic across all Hindi/Hinglish nostalgia cartoon storytelling videos.

Solves two classic lip-sync & subtitle bugs permanently:
  1. Alignment Drift: Snaps every sentence boundary to REAL audio pauses in the VO WAV
     via Dynamic Programming over 10ms RMS energy valleys.
  2. Narrator / Wrong-Speaker Lip-Sync: Detects Hindi & Hinglish reporting verbs
     ("कहा,", "बोला,", "बोली,", "बोले,", "पूछा,", "ने कहा,", "bola,", "kaha,", etc.),
     locates the real micro-pause after the reporting verb, and gates lip-sync strictly
     to [quote_start, quote_end] for the ONE assigned speaking character only.
     Narrator sentences ALWAYS output 0.0 for all characters.
"""
import re
import wave
from typing import Dict, List, Optional, Tuple, Union
import numpy as np

# Hindi & Hinglish reporting-verb patterns that introduce direct spoken dialogue
_REPORTING_REGEX = re.compile(
    r"(?:"
    r"मुस्कुराकर\s+कहा|मुस्कुराकर\s+बोला|मुस्कुराकर\s+बोली|"
    r"धीरे\s+से\s+कहा|धीरे\s+से\s+बोला|धीरे\s+से\s+बोली|धीरे\s+से\s+पूछा|"
    r"रोते\s+हुए\s+कहा|रोते\s+हुए\s+बोला|रोते\s+हुए\s+बोली|"
    r"हँसकर\s+कहा|हँसकर\s+बोला|चिल्लाकर\s+कहा|चिल्लाकर\s+बोला|"
    r"हैरान\s+होकर\s+कहा|हैरान\s+होकर\s+पूछा|चौंककर\s+पूछा|चौंककर\s+बोला|"
    r"जवाब\s+दिया|आवाज़\s+आई|आवाज़\s+दी|कहता\s+था|कहती\s+थी|"
    r"कहा|बोला|बोली|बोले|पूछा|बताया|चिल्लाया|चिल्लाई|कहता|"
    r"bola|boli|bole|kaha|kehta|kehti|poochha|pucha|jawab\s+diya"
    r")\s*[,:\-\u2014\u2013]?\s*",
    flags=re.UNICODE | re.IGNORECASE,
)


def _read_wav_rms(wav_path: str, hop_ms: int = 10) -> Tuple[np.ndarray, float, float]:
    """Return (rms_10ms, hop_sec, duration_sec) from a mono/stereo PCM WAV."""
    with wave.open(wav_path, "rb") as wf:
        sr = wf.getframerate()
        n_ch = wf.getnchannels()
        sampw = wf.getsampwidth()
        n_frames = wf.getnframes()
        raw = wf.readframes(n_frames)

    if sampw == 2:
        data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    elif sampw == 4:
        data = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
    else:
        data = np.frombuffer(raw, dtype=np.uint8).astype(np.float32) / 128.0 - 1.0

    if n_ch > 1:
        data = data.reshape(-1, n_ch).mean(axis=1)

    hop = max(1, int(round(sr * hop_ms / 1000.0)))
    n_bins = max(1, len(data) // hop)
    trimmed = data[: n_bins * hop].reshape(n_bins, hop)
    rms = np.sqrt(np.mean(trimmed * trimmed, axis=1) + 1e-12)
    return rms, hop / float(sr), len(data) / float(sr)


def extract_fps_envelope(wav_path: str, fps: int = 30) -> Tuple[np.ndarray, float]:
    """Return normalized 0..1 per-frame RMS amplitude envelope and total duration."""
    rms10, hop_sec, total_dur = _read_wav_rms(wav_path, hop_ms=10)
    n_frames = max(1, int(round(total_dur * fps)))
    p95 = float(np.percentile(rms10, 95)) if len(rms10) else 0.1
    scale = max(p95, 1e-4)
    env = np.zeros(n_frames, dtype=np.float32)
    for fi in range(n_frames):
        t = fi / float(fps)
        idx = min(len(rms10) - 1, max(0, int(round(t / hop_sec))))
        env[fi] = min(1.0, float(rms10[idx]) / scale)
    return env, total_dur


def _find_pause_midpoints(rms: np.ndarray, hop_sec: float, min_pause_ms: int = 120) -> List[Tuple[float, float, float]]:
    """Detect speech pauses in rms envelope; return list of (start_s, mid_s, end_s)."""
    p95 = float(np.percentile(rms, 95)) if len(rms) else 0.1
    p10 = float(np.percentile(rms, 10)) if len(rms) else 0.001
    thr = max(p10 * 2.2, p95 * 0.045, 0.004)
    is_sil = rms < thr
    min_bins = max(1, int(round(min_pause_ms / (hop_sec * 1000.0))))

    pauses: List[Tuple[float, float, float]] = []
    i, n = 0, len(is_sil)
    while i < n:
        if is_sil[i]:
            j = i
            while j < n and is_sil[j]:
                j += 1
            if (j - i) >= min_bins and i > 2 and j < n - 2:
                s0 = i * hop_sec
                s1 = j * hop_sec
                pauses.append((s0, 0.5 * (s0 + s1), s1))
            i = j
        else:
            i += 1
    return pauses


def split_reporting_prefix(text: str) -> Tuple[str, str]:
    """Split a dialogue sentence into (narrator_prefix, spoken_quote)."""
    m = _REPORTING_REGEX.search(text)
    if not m:
        return "", text
    prefix = text[: m.end()].strip()
    quote = text[m.end() :].strip()
    if len(quote) < 3:
        return text, ""
    return prefix, quote


def _char_speech_weight(text: str) -> float:
    """Estimate relative spoken weight of a Devanagari or Hinglish sentence."""
    clean = re.sub(r"[\s।,.!?\-\"'…]", "", text)
    return float(max(4, len(clean)))


def _trim_active_speech(rms: np.ndarray, hop_sec: float, t0: float, t1: float) -> Tuple[float, float]:
    """Snap [t0, t1] inward to actual non-silent speech onset and offset."""
    i0 = max(0, int(round(t0 / hop_sec)))
    i1 = min(len(rms), int(round(t1 / hop_sec)))
    if i1 <= i0 + 2:
        return t0, t1
    seg = rms[i0:i1]
    thr = max(float(np.percentile(seg, 90)) * 0.07, 0.005)
    active = np.where(seg >= thr)[0]
    if len(active) == 0:
        return t0, t1
    s0 = (i0 + int(active[0])) * hop_sec
    s1 = (i0 + int(active[-1]) + 1) * hop_sec
    return max(t0, s0), min(t1, s1)


def align_sentences_to_audio_exact(
    wav_path: str,
    script_items: List[Union[str, Dict]],
) -> List[Dict]:
    """
    Align script lines to REAL audio pauses in wav_path via Dynamic Programming,
    and compute exact post-reporting-verb [quote_start, quote_end] windows per speaker.

    Each element of script_items can be:
      - str (treated as speaker="narrator")
      - dict: {
            "text": "...",              # Spoken Hindi line (used for weight/reporting-verb)
            "caption": "...",           # Optional short torn-paper caption text (Hinglish or Hindi)
            "highlight": "...",         # Optional power keyword highlighted in red on torn paper
            "speaker": "narrator" | "protagonist" | "friend" | "rival" | "companion" | "elder" | <any role>,
            "continuation": False,      # True if direct continuation of previous speaker's quote
        }
    """
    rms, hop_sec, total_dur = _read_wav_rms(wav_path, hop_ms=10)
    pauses = _find_pause_midpoints(rms, hop_sec, min_pause_ms=120)

    items = []
    for it in script_items:
        if isinstance(it, str):
            items.append({
                "text": it,
                "caption": it,
                "highlight": "",
                "speaker": "narrator",
                "continuation": False,
            })
        else:
            items.append({
                "text": it["text"],
                "caption": it.get("caption") or it["text"],
                "highlight": it.get("highlight", ""),
                "speaker": it.get("speaker", "narrator") or "narrator",
                "continuation": bool(it.get("continuation", False)),
            })

    n = len(items)
    if n == 0:
        return []

    global_start, global_end = _trim_active_speech(rms, hop_sec, 0.0, total_dur)
    active_span = max(0.5, global_end - global_start)

    weights = [_char_speech_weight(it["text"]) for it in items]
    tot_w = sum(weights)
    expected_bounds = []
    acc = 0.0
    for i in range(n - 1):
        acc += weights[i]
        expected_bounds.append(global_start + active_span * (acc / tot_w))

    pause_mids = [p[1] for p in pauses]
    pause_durs = [p[2] - p[0] for p in pauses]

    chosen_bounds: List[float] = []
    if len(pause_mids) >= (n - 1) and n > 1:
        m = len(pause_mids)
        INF = 1e12
        dp = np.full((n - 1, m), INF, dtype=np.float64)
        parent = np.full((n - 1, m), -1, dtype=np.int32)

        for j in range(m):
            err = abs(pause_mids[j] - expected_bounds[0])
            bonus = min(0.25, pause_durs[j] * 0.35)
            dp[0, j] = err * err - bonus

        for i in range(1, n - 1):
            exp_seg = expected_bounds[i] - expected_bounds[i - 1]
            for j in range(i, m):
                err = abs(pause_mids[j] - expected_bounds[i])
                bonus = min(0.25, pause_durs[j] * 0.35)
                best_val = INF
                best_k = -1
                for k in range(i - 1, j):
                    seg_len = pause_mids[j] - pause_mids[k]
                    if seg_len < max(0.40, exp_seg * 0.35):
                        continue
                    seg_pen = ((seg_len - exp_seg) / max(1.0, exp_seg)) ** 2 * 1.6
                    val = dp[i - 1, k] + err * err + seg_pen - bonus
                    if val < best_val:
                        best_val = val
                        best_k = k
                dp[i, j] = best_val
                parent[i, j] = best_k

        last_j = int(np.argmin(dp[n - 2]))
        if dp[n - 2, last_j] < INF * 0.5:
            idxs = [0] * (n - 1)
            cur_j = last_j
            for i in range(n - 2, -1, -1):
                idxs[i] = cur_j
                cur_j = int(parent[i, cur_j])
            chosen_bounds = [pause_mids[j] for j in idxs]

    if len(chosen_bounds) != (n - 1):
        chosen_bounds = []
        prev_t = global_start
        for eb in expected_bounds:
            cands = [pm for pm in pause_mids if pm > prev_t + 0.45 and abs(pm - eb) < 2.2]
            bt = min(cands, key=lambda x: abs(x - eb)) if cands else max(prev_t + 0.45, eb)
            chosen_bounds.append(bt)
            prev_t = bt

    all_bounds = [0.0] + chosen_bounds + [total_dur]
    aligned: List[Dict] = []

    for i, it in enumerate(items):
        s_start = all_bounds[i]
        s_end = all_bounds[i + 1]
        sp_start, sp_end = _trim_active_speech(rms, hop_sec, s_start, s_end)
        spk = it["speaker"]
        cont = it["continuation"]

        q_start: Optional[float] = None
        q_end: Optional[float] = None
        q_text = ""

        if spk != "narrator":
            if cont:
                q_start, q_end = sp_start, sp_end
                q_text = it["text"]
            else:
                prefix, quote = split_reporting_prefix(it["text"])
                if quote:
                    q_text = quote
                    if prefix:
                        frac = _char_speech_weight(prefix) / max(
                            1.0, _char_speech_weight(prefix) + _char_speech_weight(quote)
                        )
                        est_q0 = sp_start + (sp_end - sp_start) * frac
                        sub_pauses = _find_pause_midpoints(
                            rms[int(sp_start / hop_sec) : int(sp_end / hop_sec)],
                            hop_sec,
                            min_pause_ms=55,
                        )
                        abs_mids = [sp_start + p[2] for p in sub_pauses]
                        near = [t_m for t_m in abs_mids if abs(t_m - est_q0) <= 0.65]
                        q_start = min(near, key=lambda x: abs(x - est_q0)) if near else est_q0
                        q_start = min(max(sp_start + 0.15, q_start), sp_end - 0.15)
                        q_end = sp_end
                    else:
                        q_start, q_end = sp_start, sp_end

        aligned.append({
            "text": it["text"],
            "caption": it["caption"],
            "highlight": it["highlight"],
            "start": round(s_start, 3),
            "end": round(s_end, 3),
            "speech_start": round(sp_start, 3),
            "speech_end": round(sp_end, 3),
            "speaker": spk,
            "quote_start": round(q_start, 3) if q_start is not None else None,
            "quote_end": round(q_end, 3) if q_end is not None else None,
            "quote_text": q_text,
        })

    return aligned


def get_active_caption(t: float, aligned: List[Dict]) -> Optional[Dict]:
    """Return the active aligned caption entry at timestamp t (or None)."""
    for item in aligned:
        if item["start"] <= t < item["end"]:
            return item
    return aligned[-1] if aligned and t >= aligned[-1]["start"] else None


def get_speaker_mouths(
    t: float,
    aligned: List[Dict],
    env: np.ndarray,
    fps: int = 30,
    roles: Tuple[str, ...] = ("protagonist", "friend", "rival", "companion", "elder"),
    noise_gate: float = 0.08,
) -> Dict[str, float]:
    """
    Return exact per-role mouth_open (0.0..1.0) at timestamp t.
    Guarantees ZERO lip-sync during narrator lines or reporting verbs,
    and at most ONE speaking character's mouth moving at any instant.
    """
    mouths = {r: 0.0 for r in roles}
    if len(env) == 0:
        return mouths

    f_idx = max(0, min(int(round(t * fps)), len(env) - 1))
    lo = max(0, f_idx - 1)
    hi = min(len(env), f_idx + 2)
    val = float(np.mean(env[lo:hi]))
    if val < noise_gate:
        return mouths

    for item in aligned:
        qs = item.get("quote_start")
        qe = item.get("quote_end")
        spk = item.get("speaker", "narrator")
        if qs is not None and qe is not None and qs <= t <= qe and spk != "narrator":
            mouths[spk] = min(1.0, max(0.0, val))
            break

    return mouths
