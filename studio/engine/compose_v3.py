#!/usr/bin/env python3
"""V3 无缝几何接力编排器（BUCK × Google 明快几何物理风 + 多色撞色世界 + Foley 音效 + Blender 3D 支持）

用法：
    python engine/compose_v3.py content/v3_pi05.json
    python engine/compose_v3.py content/v3_pi05.json --dry
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import build as B  # noqa: E402

DEFAULT_BG = {
    "v3_hook": "#f8f9fa",
    "v3_squeeze": "#1a73e8",
    "v3_compare": "#f8f9fa",
    "v3_finale": "#f8f9fa",
    "v3_chart": "#34a853",
    "v3_steps": "#1a73e8",
    "v3_metric": "#fbbc04",
    "v3_cull": "#ea4335",
    "v3_blender": "#f8f9fa",
}


def beat_foley_events(stype, t0, dur, has_wipe):
    """为每个 V3 镜头自动编排精准卡点的物理 Foley 音效"""
    ev = []
    if stype == "v3_hook":
        ev += [("boing", t0 + 0.55), ("pop", t0 + 1.05), ("pop", t0 + 1.52)]
    elif stype == "v3_cull":
        ev += [("pop", t0 + 0.52), ("strike", t0 + 1.48), ("strike", t0 + 1.90), ("strike", t0 + 2.32), ("ding", t0 + 2.82)]
    elif stype == "v3_metric":
        ev += [("boing", t0 + 0.28), ("ding", t0 + 1.32), ("pop", t0 + 1.85)]
    elif stype == "v3_steps":
        ev += [("pop", t0 + 0.62), ("pop", t0 + 1.38), ("pop", t0 + 2.15), ("ding", t0 + 2.95)]
    elif stype == "v3_blender":
        ev += [("pop", t0 + 0.25), ("tick", t0 + 0.72), ("tick", t0 + 1.00), ("tick", t0 + 1.28), ("ding", t0 + 2.60)]
    elif stype == "v3_chart":
        ev += [("tick", t0 + 0.92), ("tick", t0 + 1.08), ("tick", t0 + 1.24), ("tick", t0 + 1.40), ("ding", t0 + 1.56)]
    elif stype == "v3_squeeze":
        ev += [("pop", t0 + 0.58), ("boing", t0 + 2.15), ("ding", t0 + 2.68)]
    elif stype == "v3_compare":
        ev += [("boing", t0 + 0.65), ("ding", t0 + 1.35)]
    elif stype == "v3_finale":
        ev += [("boing", t0 + 0.45), ("ding", t0 + 1.35)]
    if has_wipe:
        ev.append(("whoosh", t0 + max(0.5, dur - 0.85)))
    return ev


def main():
    args = sys.argv[1:]
    if not args:
        raise SystemExit("用法: python engine/compose_v3.py content/v3_pi05.json [--dry]")
    dry = "--dry" in args
    src = [a for a in args if not a.startswith("-")][0]
    if not os.path.exists(src):
        src = os.path.join(ROOT, src)

    with open(src, encoding="utf-8") as f:
        doc = json.load(f)

    slug = doc.get("slug") or os.path.splitext(os.path.basename(src))[0]
    theme = doc.get("theme") or "paper-violet"
    motion = doc.get("motion") or "spring"
    beats = doc.get("beats") or []
    if not beats:
        raise SystemExit("beats 为空")

    print(f"V3 编排  {doc.get('title', slug)}  ({len(beats)} 镜 / motion={motion})")
    plan = []
    foley = []
    cur_t = 0.0

    for i, b in enumerate(beats):
        stype = b.get("shot")
        if stype not in B.BY_TYPE:
            raise SystemExit(f"未知 V3 镜头类型: {stype}")
        payload = {k: v for k, v in b.items() if k != "shot"}
        # 自动根据下一镜底色（优先读下一镜自定义 bg，其次默认底色）注入无缝几何转场色
        if i < len(beats) - 1 and not payload.get("outWipe"):
            nxt = beats[i + 1]
            next_bg = nxt.get("bg") or DEFAULT_BG.get(nxt.get("shot"), "#f8f9fa")
            payload["outWipe"] = next_bg
        dur = float(payload.get("dur") or B.BY_TYPE[stype]["dur"])
        this_bg = payload.get("bg") or DEFAULT_BG.get(stype, "#f8f9fa")
        print(f"  [{i+1:02d}] {stype:<11s} {dur:4.1f}s  bg={this_bg}  wipe→{payload.get('outWipe') or 'none'}")
        foley.extend(beat_foley_events(stype, cur_t, dur, bool(payload.get("outWipe"))))
        plan.append((stype, payload, f"{slug}_{i+1:02d}", dur))
        cur_t += dur

    if dry:
        print(f"总时长 {cur_t:.1f}s / {len(foley)} 处物理音效（--dry 结束）")
        return

    mp4s = []
    for stype, payload, name, dur in plan:
        rel, nm, d = B.build_from_payload(stype, payload, name, theme_name=theme, motion_name=motion)
        if not B.qa(rel, d, nm, quiet=False):
            raise SystemExit(f"质检未过: {nm}，已拦下出片")
        mp4 = B.render(rel, nm, d, quiet=True)
        mp4s.append(mp4)

    ff = B.ffmpeg_exe()
    out_dir = os.path.join(ROOT, "out")
    os.makedirs(out_dir, exist_ok=True)
    concat_txt = os.path.join(out_dir, f"_{slug}_concat.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for p in mp4s:
            f.write("file '%s'\n" % p.replace("\\", "/"))

    wav = os.path.join(out_dir, f"_{slug}_score.wav")
    ev_str = ",".join(f"{k}@{t:.2f}" for k, t in sorted(foley, key=lambda x: x[1]))
    subprocess.run(
        [sys.executable, os.path.join(HERE, "score_v3.py"), "--dur", f"{cur_t:.2f}", "--out", wav, "--events", ev_str],
        check=True,
    )

    out_mp4 = os.path.join(out_dir, f"compose_{slug}.mp4")
    cmd = [
        ff, "-y",
        "-f", "concat", "-safe", "0", "-i", concat_txt,
        "-i", wav,
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
        out_mp4,
    ]
    print("成片封装 ", out_mp4)
    subprocess.run(cmd, check=True)
    print(f"DONE  {out_mp4}  ({cur_t:.1f}s)")


if __name__ == "__main__":
    main()
