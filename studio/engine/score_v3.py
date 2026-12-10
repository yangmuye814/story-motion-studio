# -*- coding: utf-8 -*-
"""V3 明快物理 Foley + Marimba 配乐合成器（BUCK × Google 质感）

特点：
- 明亮现代的 C 大调 / Fmaj7 / G6 / Am9 暖木琴（Marimba/Kalimba）轻快律动（112 BPM）
- 精准卡点物理 Foley 音效库（pop / boing / whoosh / ding / strike / tick）
- 纯 NumPy 确定性合成（固定随机种子，重复跑逐样本完全一致）

用法：
    python engine/score_v3.py --dur 40.2 --out out/_pi05_score.wav --events "boing@0.6,pop@1.5,whoosh@4.2,ding@12.8"
"""
import argparse
import os
import wave
import numpy as np

SR = 44100

# Bright uplifting major progression: Cmaj7 -> Am9 -> Fmaj7 -> G6
CHORDS = [
    (130.81, [261.63, 329.63, 392.00, 493.88]),  # Cmaj7
    (110.00, [220.00, 261.63, 329.63, 493.88]),  # Am9
    (87.31,  [174.61, 220.00, 261.63, 329.63]),  # Fmaj7
    (98.00,  [196.00, 246.94, 293.66, 329.63]),  # G6
]


def env_ad(n, a_sec, d_sec):
    t = np.arange(n) / SR
    na = max(1, int(a_sec * SR))
    e = np.exp(-t / max(0.005, d_sec))
    if na < n:
        e[:na] *= np.linspace(0.0, 1.0, na)
    return e


def sfx_marimba(freq, dur=0.32):
    n = int(dur * SR)
    t = np.arange(n) / SR
    # Warm fundamental + woody 4th overtone decaying fast
    sig = (np.sin(2 * np.pi * freq * t) * env_ad(n, 0.004, 0.14)
           + 0.24 * np.sin(2 * np.pi * (freq * 3.98) * t) * env_ad(n, 0.002, 0.028)
           + 0.12 * np.sin(2 * np.pi * (freq * 2.0) * t) * env_ad(n, 0.003, 0.06))
    return sig * 0.22


def sfx_pop(seed=1):
    """清脆气泡弹出音效"""
    n = int(0.085 * SR)
    t = np.arange(n) / SR
    f = 280.0 + 620.0 * (1.0 - np.exp(-t * 36.0))
    phase = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(phase) * env_ad(n, 0.003, 0.024)
    rng = np.random.default_rng(seed)
    click = rng.standard_normal(n) * np.exp(-t * 220.0) * 0.12
    return (body + click) * 0.34


def sfx_boing(seed=2):
    """弹性橡胶物理回弹音效"""
    n = int(0.22 * SR)
    t = np.arange(n) / SR
    f = 195.0 + 185.0 * (1.0 - np.exp(-t * 18.0)) + 28.0 * np.sin(2 * np.pi * 24.0 * t) * np.exp(-t * 10.0)
    phase = 2 * np.pi * np.cumsum(f) / SR
    sig = (np.sin(phase) + 0.22 * np.sin(2 * phase)) * env_ad(n, 0.005, 0.085)
    return sig * 0.32


def sfx_whoosh(seed=3):
    """平滑几何铺屏风声转场"""
    n = int(0.46 * SR)
    t = np.arange(n) / SR
    rng = np.random.default_rng(seed)
    noise = rng.standard_normal(n)
    # Moving-average lowpass approximation for airy silky swoosh
    k = 18
    smooth = np.convolve(noise, np.ones(k) / k, mode="same")
    # Bell-shaped envelope peaking at 58%
    peak = 0.26
    env = np.exp(-((t - peak) / 0.11) ** 2)
    # Add gentle pitched sweep underneath
    f = 140.0 + 360.0 * (t / 0.46) ** 1.6
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.14
    return (smooth * 0.65 + tone) * env * 0.36


def sfx_ding(seed=4):
    """清脆达成/高潮钟声"""
    n = int(0.62 * SR)
    t = np.arange(n) / SR
    sig = (np.sin(2 * np.pi * 1046.50 * t) * env_ad(n, 0.003, 0.24)
           + 0.48 * np.sin(2 * np.pi * 1567.98 * t) * env_ad(n, 0.002, 0.18)
           + 0.22 * np.sin(2 * np.pi * 2637.02 * t) * env_ad(n, 0.002, 0.09))
    return sig * 0.28


def sfx_strike(seed=5):
    """紧凑木块划掉音效"""
    n = int(0.11 * SR)
    t = np.arange(n) / SR
    f = 520.0 * np.exp(-t * 18.0) + 180.0
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_ad(n, 0.002, 0.028)
    rng = np.random.default_rng(seed)
    snap = rng.standard_normal(n) * np.exp(-t * 140.0) * 0.25
    return (tone + snap) * 0.30


def sfx_tick(seed=6):
    """轻盈机械/卡片微触声"""
    n = int(0.045 * SR)
    t = np.arange(n) / SR
    sig = np.sin(2 * np.pi * 880.0 * t) * np.exp(-t * 120.0)
    return sig * 0.22


SFX_MAP = {
    "pop": sfx_pop,
    "boing": sfx_boing,
    "whoosh": sfx_whoosh,
    "ding": sfx_ding,
    "strike": sfx_strike,
    "tick": sfx_tick,
}


def build(path, dur, events=(), fade_in=0.22, fade_out=0.85):
    n = int(dur * SR)
    L = np.zeros(n)
    R = np.zeros(n)

    def place(sig, at, gain=1.0, pan=0.0):
        i = int(at * SR)
        if i < 0 or i >= n:
            return
        m = min(len(sig), n - i)
        L[i:i + m] += sig[:m] * gain * (1.0 - max(0.0, pan))
        R[i:i + m] += sig[:m] * gain * (1.0 + min(0.0, pan))

    # 112 BPM groove: beat = 0.5357s, bar = 4 beats = 2.1428s
    BEAT = 60.0 / 112.0
    BAR = BEAT * 4.0
    bars = int(dur / BAR) + 1

    # Soft uplifting marimba arpeggio + warm sub bass + light shaker tick
    arp_pattern = [0, 2, 1, 3, 2, 3, 1, 2]
    for b in range(bars):
        t0 = b * BAR
        root, notes = CHORDS[b % len(CHORDS)]

        # Warm airy pad bed (very subtle, keeps bright editorial feel)
        nn = int(SR * min(BAR + 0.3, max(0.0, dur - t0)))
        if nn <= 0:
            break
        tt = np.arange(nn) / SR
        pad = np.zeros(nn)
        for f in notes[:3]:
            pad += np.sin(2 * np.pi * f * tt) * 0.25
        env_p = np.ones(nn)
        na = min(int(SR * 0.35), nn // 2)
        nr = min(int(SR * 0.50), nn - na)
        if na:
            env_p[:na] = np.linspace(0, 1, na)
        if nr:
            env_p[-nr:] *= np.linspace(1, 0, nr)
        place(pad * env_p * 0.055, t0, 1.0, 0.0)

        # Warm bouncy bass pluck on beat 1 & beat 3
        for bi in (0, 2):
            bt = t0 + bi * BEAT
            nb = int(SR * 0.42)
            tb = np.arange(nb) / SR
            bs = np.sin(2 * np.pi * root * tb) * env_ad(nb, 0.008, 0.22) * 0.14
            place(bs, bt, 1.0, -0.10)

        # Marimba 8th-note bright arpeggio
        for step, ni in enumerate(arp_pattern):
            st_t = t0 + step * (BEAT * 0.5)
            if st_t >= dur:
                break
            freq = notes[ni % len(notes)] * (2.0 if step in (3, 7) else 1.0)
            pan = -0.28 if step % 2 == 0 else 0.28
            gain = 0.52 if step % 2 == 0 else 0.34
            place(sfx_marimba(freq, 0.30), st_t, gain, pan)

        # Soft brushed rim/shaker on off-beats (beat 2 & 4)
        for bi in (1, 3):
            ht = t0 + bi * BEAT
            if ht >= dur:
                break
            nh = int(SR * 0.05)
            th = np.arange(nh) / SR
            rng = np.random.default_rng(b * 17 + bi)
            sh = rng.standard_normal(nh) * np.exp(-th * 110.0) * 0.045
            place(sh, ht, 1.0, 0.22 if bi == 1 else -0.22)

    # Physical Foley events
    for idx, (kind, at, gain) in enumerate(events):
        fn = SFX_MAP.get(kind, sfx_pop)
        pan = ((idx % 3) - 1) * 0.18 if kind in ("pop", "tick", "strike") else 0.0
        place(fn(seed=100 + idx), at, gain, pan)

    # Smooth fade in / out
    fi, fo = min(int(SR * fade_in), n // 4), min(int(SR * fade_out), n // 3)
    for arr in (L, R):
        if fi:
            arr[:fi] *= np.linspace(0, 1, fi)
        if fo:
            arr[-fo:] *= np.linspace(1, 0, fo) ** 1.3

    st = np.stack([L, R], axis=1)
    peak = float(np.abs(st).max()) or 1.0
    st = st / peak * 0.52
    pcm = (np.clip(st, -1, 1) * 32767).astype("<i2")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print("V3 Foley 配乐 %s  %.1fs  (%d 处物理音效)" % (os.path.basename(path), len(st) / SR, len(events)))
    return path


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dur", type=float, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--events", default="", help="音效列表，如 boing@0.6,pop@1.5,whoosh@4.2,ding@7.8")
    a = ap.parse_args()
    ev = []
    for item in a.events.split(","):
        item = item.strip()
        if not item or "@" not in item:
            continue
        k, t = item.split("@", 1)
        ev.append((k.strip(), float(t.strip()), 1.0))
    build(a.out, a.dur, ev)
