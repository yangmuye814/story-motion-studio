#!/usr/bin/env python3
"""V3 无缝几何接力编排器（校验 → 装配 → 增量缓存/质检 → 渲染 → Foley 配乐 → 封装 → 拼图/三时刻审片/自动审片单）

用法：
    python engine/compose_v3.py content/v3_pi05.json
    python engine/compose_v3.py content/v3_pi05.json --dry
    python engine/compose_v3.py content/v3_pi05.json --ver v2
    python engine/compose_v3.py content/v3_pi05.json --no-cache
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import build as B  # noqa: E402
import contact_sheet as CS  # noqa: E402
import review_v3 as RV  # noqa: E402
import validate as V  # noqa: E402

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
    "v3_three": "#eef2f6",
    "v3_timeline": "#f8f9fa",
    "v3_bento": "#1a73e8",
    "v3_code": "#202124",
    "v3_quote": "#34a853",
    "v3_donut": "#f8f9fa",
    "v3_swiss": "#f5f1e8",
    "v3_keynote": "#090a0d",
    "v3_linear": "#f6f8fc",
    "v3_cards": "#1a73e8",
    "v3_counter": "#34a853",
    "v3_switch": "#f8f9fa",
    "v3_checklist": "#fbbc04",
    "v3_equation": "#f8f9fa",
    "v3_question": "#ea4335",
    "v3_myth": "#f8f9fa",
    "v3_progress": "#1a73e8",
    "v3_delta": "#f8f9fa",
    "v3_vs": "#202124",
    "v3_spectrum": "#f8f9fa",
    "v3_loop": "#34a853",
    "v3_relay": "#f8f9fa",
    "v3_layers": "#f8f9fa",
    "v3_hub": "#1a73e8",
    "v3_before_after": "#f8f9fa",
    "v3_pyramid": "#f8f9fa",
    "v3_dialogue": "#f8f9fa",
    "v3_spotlight": "#fbbc04",
    "v3_heatmap": "#f8f9fa",
    "v3_sparkcards": "#1a73e8",
    "v3_pros_cons": "#f8f9fa",
    "v3_roadmap": "#f8f9fa",
    "v3_fork": "#f8f9fa",
    "v3_blueprint": "#202124",
    "v3_slash_title": "#ffffff",
    "v3_odometer": "#f6ff1f",
    "v3_sky_collage": "#2fa4ef",
    "v3_pill_wall": "#ffffff",
    "v3_ui_bento": "#008cff",
    "v3_avatar_sweep": "#ffffff",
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
    elif stype in ("v3_blender", "v3_three"):
        ev += [("pop", t0 + 0.25), ("tick", t0 + 0.72), ("tick", t0 + 1.00), ("tick", t0 + 1.28), ("ding", t0 + 2.60)]
    elif stype == "v3_chart":
        ev += [("tick", t0 + 0.92), ("tick", t0 + 1.08), ("tick", t0 + 1.24), ("tick", t0 + 1.40), ("ding", t0 + 1.56)]
    elif stype == "v3_squeeze":
        ev += [("pop", t0 + 0.58), ("boing", t0 + 2.15), ("ding", t0 + 2.68)]
    elif stype == "v3_compare":
        ev += [("boing", t0 + 0.65), ("ding", t0 + 1.35)]
    elif stype == "v3_timeline":
        ev += [("pop", t0 + 0.62), ("pop", t0 + 1.30), ("pop", t0 + 1.98), ("ding", t0 + 2.66)]
    elif stype == "v3_bento":
        ev += [("pop", t0 + 0.56), ("pop", t0 + 0.78), ("pop", t0 + 1.00), ("pop", t0 + 1.22), ("ding", t0 + 1.92)]
    elif stype == "v3_code":
        ev += [("tick", t0 + 0.72), ("tick", t0 + 0.96), ("tick", t0 + 1.20), ("ding", t0 + 1.70), ("pop", t0 + 2.08)]
    elif stype == "v3_quote":
        ev += [("boing", t0 + 0.14), ("pop", t0 + 0.68), ("ding", t0 + 1.18)]
    elif stype == "v3_donut":
        ev += [("tick", t0 + 0.54), ("tick", t0 + 0.80), ("tick", t0 + 1.06), ("ding", t0 + 1.32)]
    elif stype == "v3_swiss":
        ev += [("tick", t0 + 0.24), ("pop", t0 + 0.78), ("pop", t0 + 1.06), ("ding", t0 + 1.34)]
    elif stype == "v3_keynote":
        ev += [("boing", t0 + 0.28), ("pop", t0 + 0.88), ("pop", t0 + 1.10), ("ding", t0 + 1.32)]
    elif stype == "v3_linear":
        ev += [("tick", t0 + 0.80), ("tick", t0 + 1.14), ("tick", t0 + 1.48), ("ding", t0 + 2.10)]
    elif stype == "v3_slash_title":
        ev += [("pop", t0 + 0.14), ("whoosh", t0 + 0.56), ("boing", t0 + 1.46), ("ding", t0 + 2.02)]
    elif stype == "v3_odometer":
        ev += [("tick", t0 + 0.18), ("tick", t0 + 0.36), ("tick", t0 + 0.54), ("tick", t0 + 0.72), ("ding", t0 + 1.28)]
    elif stype == "v3_sky_collage":
        ev += [("pop", t0 + 0.28), ("pop", t0 + 0.44), ("boing", t0 + 1.88), ("ding", t0 + 2.20)]
    elif stype == "v3_pill_wall":
        ev += [("pop", t0 + 0.18), ("pop", t0 + 0.34), ("pop", t0 + 0.50), ("ding", t0 + 0.88)]
    elif stype == "v3_ui_bento":
        ev += [("pop", t0 + 0.26), ("pop", t0 + 0.42), ("tick", t0 + 0.66), ("tick", t0 + 0.90), ("ding", t0 + 1.38)]
    elif stype == "v3_avatar_sweep":
        ev += [("tick", t0 + 0.16), ("tick", t0 + 0.36), ("whoosh", t0 + 0.72), ("boing", t0 + 1.56), ("ding", t0 + 2.04)]
    elif stype == "v3_finale":
        ev += [("boing", t0 + 0.45), ("ding", t0 + 1.35)]
    else:
        ev += [("pop", t0 + 0.45), ("tick", t0 + 1.05), ("tick", t0 + 1.55), ("ding", t0 + 2.25)]
    if has_wipe:
        ev.append(("whoosh", t0 + max(0.5, dur - 0.85)))
    return ev


def _beat_hash(html_rel: str, dur: float, fps: int = 30, crf: int = 17) -> str:
    html_abs = os.path.join(ROOT, html_rel)
    h = hashlib.sha256()
    with open(html_abs, "rb") as f:
        h.update(f.read())
    h.update(f"|fps={fps}|crf={crf}|dur={dur:.3f}".encode("utf-8"))
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description="V3 无缝几何接力编排器")
    ap.add_argument("script", help="剧本 JSON 路径，如 content/v3_pi05.json")
    ap.add_argument("--dry", action="store_true", help="仅预演时间线、转场与音效计划")
    ap.add_argument("--skip-validate", action="store_true", help="跳过 validate.py 前置校验")
    ap.add_argument("--no-cache", action="store_true", help="禁用单镜 SHA-256 增量缓存，强制全量重渲")
    ap.add_argument("--ver", default=None, help="版本快照后缀，如 v1 / v2（同步导出 *_<ver>.mp4 与 *_<ver>_sheet.png）")
    ap.add_argument("--no-review", action="store_true", help="跳过自动生成三时刻审片图与审片报告")
    a = ap.parse_args()

    dry = a.dry
    skip_val = a.skip_validate
    use_cache = not a.no_cache
    ver = a.ver.strip() if a.ver else None
    src = a.script
    if not os.path.exists(src):
        src = os.path.join(ROOT, src)

    # 1. 前置严格剧本校验（拦截非法字段、超长孤字换行、末尾句号、缺失 3D 帧）
    if not skip_val:
        errs, warns = V.validate_file(src)
        for w in warns:
            print(f"  [WARN] {w}")
        if errs:
            for e in errs:
                print(f"  [ERR ] {e}")
            raise SystemExit("剧本校验未过，已拦下渲染（请修正 JSON 后重试，或加 --skip-validate）")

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
    durs = []
    cur_t = 0.0

    for i, b in enumerate(beats):
        stype = b.get("shot")
        if stype not in B.BY_TYPE:
            raise SystemExit(f"未知 V3 镜头类型: {stype}")
        payload = {k: v for k, v in b.items() if k != "shot"}
        # 自动根据下一镜底色注入无缝几何转场色与多风格转场形态（最后一镜或显式 none/autoWipe=false 时直切）
        WIPE_CYCLE = ["pill", "blinds", "blocks", "split", "star", "iris"]
        auto_wipe = doc.get("autoWipe", True)
        if i < len(beats) - 1:
            if not auto_wipe or payload.get("outWipeType") == "none":
                payload["outWipe"] = ""
                payload["outWipeType"] = "none"
            else:
                nxt = beats[i + 1]
                next_bg = nxt.get("bg") or DEFAULT_BG.get(nxt.get("shot"), "#f8f9fa")
                if not payload.get("outWipe"):
                    payload["outWipe"] = next_bg
                if not payload.get("outWipeType"):
                    payload["outWipeType"] = WIPE_CYCLE[i % len(WIPE_CYCLE)]
        dur = float(payload.get("dur") or B.BY_TYPE[stype]["dur"])
        this_bg = payload.get("bg") or DEFAULT_BG.get(stype, "#f8f9fa")
        print(f"  [{i+1:02d}] {stype:<11s} {dur:4.1f}s  bg={this_bg}  wipe→{payload.get('outWipe') or 'none'}")
        foley.extend(beat_foley_events(stype, cur_t, dur, bool(payload.get("outWipe"))))
        plan.append((stype, payload, f"{slug}_{i+1:02d}", dur))
        durs.append(dur)
        cur_t += dur

    if dry:
        print(f"总时长 {cur_t:.1f}s / {len(foley)} 处物理音效（--dry 结束）")
        return

    out_dir = os.path.join(ROOT, "out")
    os.makedirs(out_dir, exist_ok=True)
    mp4s = []
    for stype, payload, name, dur in plan:
        rel, nm, d = B.build_from_payload(stype, payload, name, theme_name=theme, motion_name=motion)
        sha_path = os.path.join(out_dir, f"_gen_{nm}.sha256")
        mp4_path = os.path.join(out_dir, f"_gen_{nm}.mp4")
        cur_sha = _beat_hash(rel, d, fps=30, crf=17)
        cached_sha = open(sha_path, encoding="utf-8").read().strip() if os.path.exists(sha_path) else ""
        if use_cache and cached_sha == cur_sha and os.path.exists(mp4_path):
            print(f"CACHE out/_gen_{nm}.mp4  (未变化，跳过重渲)")
            mp4s.append(mp4_path)
            continue
        if not B.qa(rel, d, nm, quiet=False):
            raise SystemExit(f"质检未过: {nm}，已拦下出片")
        mp4 = B.render(rel, nm, d, quiet=True)
        with open(sha_path, "w", encoding="utf-8") as sf:
            sf.write(cur_sha)
        mp4s.append(mp4)

    ff = B.ffmpeg_exe()
    concat_txt = os.path.join(out_dir, f"_{slug}_concat.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for p in mp4s:
            f.write("file '%s'\n" % p.replace("\\", "/"))

    wav = os.path.join(out_dir, f"_{slug}_score.wav")
    ev_str = ",".join(f"{k}@{t:.2f}" for k, t in sorted(foley, key=lambda x: x[1]))
    subprocess.run(
        [B.skill_python(), os.path.join(HERE, "score_v3.py"), "--dur", f"{cur_t:.2f}", "--out", wav, "--events", ev_str],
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

    # 自动生成平衡列数拼图、三时刻审片图与定性审片报告
    sheet_png = os.path.join(out_dir, f"compose_{slug}_sheet.png")
    CS.make_sheet(out_mp4, sheet_png, durs=durs, fps=30, cols=0)

    audit_png = None
    review_md = None
    if not a.no_review:
        audit_png = os.path.join(out_dir, f"compose_{slug}_audit.png")
        CS.make_audit_sheet(out_mp4, audit_png, durs=durs, fps=30)
        review_md, _ = RV.generate_review(src, out_mp4=out_mp4, sheet_png=sheet_png, audit_png=audit_png, ver=ver)

    if ver:
        ver_mp4 = os.path.join(out_dir, f"compose_{slug}_{ver}.mp4")
        ver_sheet = os.path.join(out_dir, f"compose_{slug}_{ver}_sheet.png")
        shutil.copy2(out_mp4, ver_mp4)
        shutil.copy2(sheet_png, ver_sheet)
        print(f"VER   {ver_mp4}")

    print(f"DONE  {out_mp4}  ({cur_t:.1f}s)")
    print(f"SHEET {sheet_png}")
    if audit_png:
        print(f"AUDIT {audit_png}")
    if review_md:
        print(f"REVIEW {review_md}")


if __name__ == "__main__":
    main()
