#!/usr/bin/env python3
"""自动抽帧拼图工具：按每镜黄金时刻抽取 1 帧并拼成 4 列总览图，用于人工或大模型视觉终审。

用法：
    python engine/contact_sheet.py out/compose_v3_pi05.mp4 --durs 4.6,5.2,4.8,5.4,5.0,5.4,5.0,5.0
    python engine/contact_sheet.py out/compose_v3_pi05.mp4 --count 8 --out out/sheet.png
"""
import argparse
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as B  # noqa: E402


def make_sheet(mp4_path: str, out_png: str = None, durs=None, count: int = 8, fps: int = 30, cols: int = 4):
    if not os.path.exists(mp4_path):
        raise SystemExit(f"找不到视频: {mp4_path}")
    out_png = out_png or os.path.splitext(mp4_path)[0] + "_sheet.png"
    os.makedirs(os.path.dirname(os.path.abspath(out_png)), exist_ok=True)

    frames = []
    if durs:
        cur = 0.0
        for d in durs:
            # 取每镜 60% 时刻作为主体定格高光帧（避开入场与末尾铺屏转场）
            t = cur + d * 0.60
            frames.append(max(1, int(round(t * fps))))
            cur += d
    else:
        # 均匀抽取 count 帧
        ff = B.ffmpeg_exe()
        for i in range(count):
            frames.append(max(1, int(round((i + 0.5) * 90))))

    cols = min(cols, len(frames))
    rows = math.ceil(len(frames) / cols)
    expr = "+".join(f"eq(n,{n})" for n in frames)
    vf = f"select='{expr}',scale=640:360,tile={cols}x{rows}:padding=8:margin=8:color=0x111827"

    ff = B.ffmpeg_exe()
    subprocess.run(
        [ff, "-y", "-hide_banner", "-loglevel", "error", "-i", mp4_path,
         "-vf", vf, "-fps_mode", "vfr", "-frames:v", "1", out_png],
        check=True,
    )
    print(f"拼图  {out_png}  ({len(frames)} 帧 / {cols}x{rows})")
    return out_png


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mp4")
    ap.add_argument("--out", default=None)
    ap.add_argument("--durs", default="", help="逗号分隔的每镜时长（秒）")
    ap.add_argument("--count", type=int, default=8)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--cols", type=int, default=4)
    a = ap.parse_args()
    durs = [float(x) for x in a.durs.split(",") if x.strip()] if a.durs else None
    make_sheet(a.mp4, a.out, durs=durs, count=a.count, fps=a.fps, cols=a.cols)


if __name__ == "__main__":
    main()
