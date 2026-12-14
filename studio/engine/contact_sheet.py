#!/usr/bin/env python3
"""自动抽帧拼图与三时刻审片图工具：
1. 默认拼图：按每镜 60% 黄金时刻抽取 1 帧，自动平衡列数，生成 *_sheet.png
2. 审片图（--audit）：按每镜 22% / 62% / 88% 三时刻抽帧拼成 3×N 竖向表，用于定性自我审片与排查动画切幕/残影

用法：
    python engine/contact_sheet.py out/compose_v3_pi05.mp4 --durs 4.6,5.2,4.8,5.4,5.0,5.4,5.0,5.0
    python engine/contact_sheet.py out/compose_v3_pi05.mp4 --durs 4.6,5.2,... --audit
"""
import argparse
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as B  # noqa: E402


def choose_cols(n: int, requested: int = 0) -> int:
    """按镜头数自动选取最均衡的列数，尽量避免多余黑格；若显式传入正整数则尊重之。"""
    n = max(1, int(n))
    if requested and requested > 0:
        return min(int(requested), n)
    if n <= 3:
        return n
    if n == 4:
        return 2
    if n in (5, 6):
        return 3
    if n in (7, 8):
        return 4
    if n == 9:
        return 3
    if n == 10:
        return 5
    return 4


def _probe_duration_seconds(ff: str, mp4_path: str) -> float:
    """免依赖 ffprobe，直接从 ffmpeg -i 输出解析视频总时长（秒）。"""
    try:
        r = subprocess.run([ff, "-hide_banner", "-i", mp4_path], capture_output=True, text=True, timeout=15)
        m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", r.stderr or "")
        if m:
            return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    except Exception:
        pass
    return 0.0


def _dedup_monotonic(frames, max_f: int):
    out = []
    for n in frames:
        n = max(1, min(max_f, int(n)))
        if out and n <= out[-1]:
            n = min(max_f, out[-1] + 1)
        out.append(n)
    return out


def make_sheet(mp4_path: str, out_png: str = None, durs=None, count: int = 8, fps: int = 30, cols: int = 0):
    if not os.path.exists(mp4_path):
        raise SystemExit(f"找不到视频: {mp4_path}")
    out_png = out_png or os.path.splitext(mp4_path)[0] + "_sheet.png"
    os.makedirs(os.path.dirname(os.path.abspath(out_png)), exist_ok=True)
    ff = B.ffmpeg_exe()
    dur_total = _probe_duration_seconds(ff, mp4_path) or (sum(durs) if durs else 0.0)
    max_f = max(4, int(round(dur_total * fps)) - 2) if dur_total > 0 else 999999

    frames = []
    if durs:
        cur = 0.0
        for d in durs:
            # 取每镜 60% 时刻作为主体定格高光帧（避开入场与末尾铺屏转场）
            t = cur + d * 0.60
            frames.append(max(1, int(round(t * fps))))
            cur += d
    else:
        step = (dur_total / max(1, count)) if dur_total > 0 else 3.0
        for i in range(count):
            frames.append(max(1, int(round((i + 0.5) * step * fps))))

    frames = _dedup_monotonic(frames, max_f)
    cols = choose_cols(len(frames), cols)
    rows = math.ceil(len(frames) / cols)
    expr = "+".join(f"eq(n,{n})" for n in frames)
    vf = f"select='{expr}',scale=640:360,tile={cols}x{rows}:padding=8:margin=8:color=0x111827"

    subprocess.run(
        [ff, "-y", "-hide_banner", "-loglevel", "error", "-i", mp4_path,
         "-vf", vf, "-fps_mode", "vfr", "-frames:v", "1", out_png],
        check=True,
    )
    print(f"拼图  {out_png}  ({len(frames)} 帧 / {cols}x{rows})")
    return out_png


def make_audit_sheet(mp4_path: str, out_png: str = None, durs=None, fps: int = 30):
    """生成 3×N 多时刻审片图（每镜一行：22% 入场/首幕 · 62% 主体高光 · 88% 收尾/转场前）。"""
    if not os.path.exists(mp4_path):
        raise SystemExit(f"找不到视频: {mp4_path}")
    stem = os.path.splitext(mp4_path)[0]
    if stem.endswith("_sheet"):
        stem = stem[:-6]
    out_png = out_png or (stem + "_audit.png")
    os.makedirs(os.path.dirname(os.path.abspath(out_png)), exist_ok=True)

    ff = B.ffmpeg_exe()
    dur_total = _probe_duration_seconds(ff, mp4_path) or (sum(durs) if durs else 12.0)
    if not durs:
        n_seg = max(2, min(8, int(round(dur_total / 3.0)) or 4))
        durs = [dur_total / n_seg] * n_seg

    max_f = max(len(durs) * 3 + 2, int(round((sum(durs) if durs else dur_total) * fps)) - 2)
    frames = []
    cur = 0.0
    for d in durs:
        for t in (cur + d * 0.22, cur + d * 0.62, cur + max(0.2, d * 0.88)):
            frames.append(max(1, int(round(t * fps))))
        cur += d

    frames = _dedup_monotonic(frames, max_f)
    cols = 3
    rows = len(durs)
    expr = "+".join(f"eq(n,{n})" for n in frames)
    vf = f"select='{expr}',scale=560:315,tile={cols}x{rows}:padding=6:margin=8:color=0x0f172a"

    subprocess.run(
        [ff, "-y", "-hide_banner", "-loglevel", "error", "-i", mp4_path,
         "-vf", vf, "-fps_mode", "vfr", "-frames:v", "1", out_png],
        check=True,
    )
    print(f"审片  {out_png}  ({rows} 镜 × 3 时刻 = {len(frames)} 帧 / 3x{rows})")
    return out_png


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mp4")
    ap.add_argument("--out", default=None)
    ap.add_argument("--durs", default="", help="逗号分隔的每镜时长（秒）")
    ap.add_argument("--count", type=int, default=8)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--cols", type=int, default=0, help="列数（默认 0=按镜数自动平衡）")
    ap.add_argument("--audit", action="store_true", help="输出 3×N 多时刻审片图（22%/62%/88%）")
    a = ap.parse_args()
    durs = [float(x) for x in a.durs.split(",") if x.strip()] if a.durs else None
    if a.audit:
        make_audit_sheet(a.mp4, a.out, durs=durs, fps=a.fps)
    else:
        make_sheet(a.mp4, a.out, durs=durs, count=a.count, fps=a.fps, cols=a.cols)


if __name__ == "__main__":
    main()
