# -*- coding: utf-8 -*-
"""整片配乐：80BPM / Am-F-C-G / pad+bass+click，与 1.4、1.5 两镜同一套音色。

一条片子配一条乐，不按镜头分别生成——分别生成会在拼接口处断续。
镜头起点当作重音，各推一次极轻的低频，听感上就是"翻页"。

    python kit/score.py --dur 43 --out out/_score_talk.wav --accents 8.5,34.5
    python kit/score.py --dur 26 --out out/_score_L15.wav --accents 9.2,19
"""
import argparse
import os
import wave

import numpy as np

SR = 44100
CH = [("Am", 110.00, [220.00, 261.63, 329.63]),
      ("F",   87.31, [174.61, 220.00, 261.63]),
      ("C",  130.81, [196.00, 261.63, 329.63]),
      ("G",   98.00, [196.00, 246.94, 293.66])]


def envamp(n, a, r):
    e = np.ones(n)
    na = min(int(SR * a), n // 2)
    nr = min(int(SR * r), n - na)
    if na:
        e[:na] = np.linspace(0, 1, na) ** 1.4
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr) ** 1.3
    return e


def build(path, dur, accents=(), fade_in=0.35, fade_out=0.9):
    n = int(dur * SR)
    L = np.zeros(n)
    R = np.zeros(n)
    BAR = 3.0
    bars = int(dur / BAR) + 1

    def place(sig, at, gain=1.0, pan=0.0):
        i = int(at * SR)
        if i >= n:
            return
        m = min(len(sig), n - i)
        L[i:i + m] += sig[:m] * gain * (0.5 - pan * 0.5) * 2
        R[i:i + m] += sig[:m] * gain * (0.5 + pan * 0.5) * 2

    for b in range(bars):
        t0 = b * BAR
        _, root, ch = CH[b % 4]
        nn = int(SR * min(BAR + 0.5, dur - t0))
        if nn <= 0:
            break
        tt = np.arange(nn) / SR
        pad = np.zeros(nn)
        for f in ch:
            det = 1.0 + 0.0016 * np.sin(2 * np.pi * 0.13 * tt + f)
            pad += np.sin(2 * np.pi * f * det * tt) * 0.33
        pad *= envamp(nn, 0.55, 0.9) * 0.10
        place(pad, t0, 1.0, 0.0)

        nb = int(SR * 1.5)
        tb = np.arange(nb) / SR
        bs = np.sin(2 * np.pi * root * tb) * envamp(nb, 0.02, 1.1) * 0.12
        place(bs, t0, 1.0, -0.15)

        for k in (0, 2):
            nc = int(SR * 0.06)
            tc = np.arange(nc) / SR
            rng = np.random.default_rng(int(t0 * 10) + k)
            cl = rng.standard_normal(nc) * np.exp(-tc * 90) * 0.035
            place(cl, t0 + k * 1.5, 1.0, 0.25 if k == 0 else -0.25)

    # 重音：只推低频，不加鼓点
    for at, gain in accents:
        ns = int(SR * 2.4)
        ts = np.arange(ns) / SR
        swell = (np.sin(2 * np.pi * 55.0 * ts) * 0.7
                 + np.sin(2 * np.pi * 82.5 * ts) * 0.3)
        swell *= envamp(ns, 0.5, 1.4) * gain
        place(swell, at, 1.0, 0.0)

    bed = np.random.default_rng(7).standard_normal(n) * 0.0022
    L += bed
    R += bed

    fi, fo = int(SR * fade_in), int(SR * fade_out)
    for arr in (L, R):
        arr[:fi] *= np.linspace(0, 1, fi)
        arr[-fo:] *= np.linspace(1, 0, fo) ** 1.2

    st = np.stack([L, R], axis=1)
    st = st / np.abs(st).max() * 0.40
    pcm = (np.clip(st, -1, 1) * 32767).astype("<i2")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print("配乐 %s  %.1fs" % (os.path.basename(path), len(st) / SR))
    return path


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dur", type=float, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--accents", default="", help="重音时刻，逗号分隔，如 8.5,34.5")
    a = ap.parse_args()
    acc = [(float(x), 0.050) for x in a.accents.split(",") if x.strip()]
    build(a.out, a.dur, acc)
