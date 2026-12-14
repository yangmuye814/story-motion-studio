#!/usr/bin/env python3
"""自动定性 + 定量自我审片引擎：
检查画风家族统一性、撞色节奏、单镜时长均衡、单镜视觉字数密度、叙事弧完整性及 QA 报告，
输出结构化审片单 `studio/out/compose_<slug>_review.md`，辅助 Agent 在交付制作人前先过一遍质量门禁。

用法：
    python engine/review_v3.py content/v3_pi05.json
    python engine/review_v3.py content/v3_pi05.json --mp4 out/compose_v3_pi05.mp4
"""
import argparse
import datetime
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import build as B  # noqa: E402
import validate as V  # noqa: E402

# 视觉家族映射：同一成片除可兼容混入 studio-3d 外，其余核心家族不应无故混搭
SHOT_FAMILY = {
    "v3_slash_title": "fast-launch",
    "v3_odometer": "fast-launch",
    "v3_sky_collage": "fast-launch",
    "v3_pill_wall": "fast-launch",
    "v3_ui_bento": "fast-launch",
    "v3_avatar_sweep": "fast-launch",
    "v3_swiss": "editorial-swiss",
    "v3_headline": "editorial-swiss",
    "v3_profile": "editorial-swiss",
    "v3_keynote": "dark-keynote",
    "v3_linear": "silk-linear",
    "v3_blender": "studio-3d",
    "v3_three": "studio-3d",
}

HOOK_SHOTS = {"v3_hook", "v3_question", "v3_myth", "v3_slash_title", "v3_kinetictype", "v3_chapter", "v3_swiss", "v3_keynote", "v3_headline"}
FINALE_SHOTS = {"v3_finale", "v3_cta", "v3_avatar_sweep", "v3_quote"}

IGNORE_KEYS = {
    "slug", "shot", "bg", "bgTo", "curtainBg", "pillBg", "ink", "outWipe", "outWipeType",
    "framesDir", "color", "tagBg", "tagFg", "pillBg", "pillFg", "theme", "motion",
    "hudStyle", "preset", "fps", "frameCount", "dur", "decimals", "unit", "skyImg",
    "leftImg", "rightImg", "watermark", "monogram",
}


def shot_family(stype: str) -> str:
    return SHOT_FAMILY.get(stype, "brik-v3")


def count_copy_vlen(beat: dict) -> tuple[float, list[str]]:
    """估算单镜所有画面可读文案总视觉字数，并收集末尾带中文句号的字段。"""
    total = 0.0
    period_hits = []

    def walk(obj, p=""):
        nonlocal total
        if isinstance(obj, str):
            s = obj.strip()
            if not s or re.match(r"^#[0-9a-fA-F]{6}$", s):
                return
            total += V.visual_len(s)
            if s.endswith("。"):
                period_hits.append(f"{p}={s!r}")
        elif isinstance(obj, list):
            for idx, item in enumerate(obj):
                walk(item, f"{p}[{idx}]")
        elif isinstance(obj, dict):
            for k, v in obj.items():
                if k in IGNORE_KEYS:
                    continue
                walk(v, f"{p}.{k}" if p else k)

    walk(beat)
    return round(total, 1), period_hits


def read_qa_status(slug: str, idx: int) -> tuple[str, str]:
    qa_path = os.path.join(ROOT, "out", "qa", f"{slug}_{idx:02d}.json")
    if not os.path.exists(qa_path):
        return "SKIP", "未跑 QA"
    try:
        with open(qa_path, encoding="utf-8") as f:
            q = json.load(f)
        issues = q.get("issues") or []
        if not issues:
            return "PASS", "0 缺陷"
        errs = [it for it in issues if it.get("sev") in ("ERR", "FAIL") or str(it.get("kind", "")).upper() in ("OOB", "CLIP", "OVERLAP", "SUBTITLE")]
        if errs:
            return "FAIL", "; ".join(f"{it.get('kind', 'ERR')}" for it in errs[:3])
        return "WARN", "; ".join(f"{it.get('kind', 'WARN')}" for it in issues[:3])
    except Exception as e:
        return "WARN", f"QA JSON 读取异常: {e}"


def analyze_script(doc: dict, slug: str, root: str = ROOT) -> dict:
    beats = doc.get("beats") or []
    motion = doc.get("motion") or "spring"
    auto_wipe = doc.get("autoWipe", True)

    beat_rows = []
    core_families = []
    bgs = []
    durs = []
    period_all = []
    qa_fails = []
    dense_beats = []

    for i, b in enumerate(beats):
        stype = b.get("shot", "")
        fam = shot_family(stype)
        if fam != "studio-3d":
            core_families.append(fam)
        dur = float(b.get("dur") or (B.BY_TYPE.get(stype, {}).get("dur") or 5.0))
        bg = (b.get("bg") or V.DEFAULT_BG.get(stype, "#f8f9fa")).lower()
        vlen, periods = count_copy_vlen(b)
        qa_st, qa_msg = read_qa_status(slug, i + 1)

        bgs.append(bg)
        durs.append(dur)
        if periods:
            period_all.append((i + 1, periods))
        if qa_st == "FAIL":
            qa_fails.append((i + 1, stype, qa_msg))
        if vlen > 80:
            dense_beats.append((i + 1, stype, vlen))

        beat_rows.append({
            "idx": i + 1,
            "shot": stype,
            "family": fam,
            "dur": dur,
            "bg": bg,
            "vlen": vlen,
            "qa_status": qa_st,
            "qa_msg": qa_msg,
        })

    # 1. 画风统一性
    uniq_fams = sorted(set(core_families))
    if len(uniq_fams) >= 2:
        if "fast-launch" in uniq_fams or len(uniq_fams) >= 3:
            style_chk = ("FAIL", f"核心画风家族混杂（{', '.join(uniq_fams)}），建议全片统一到单一家族")
        else:
            style_chk = ("WARN", f"跨家族混搭（{', '.join(uniq_fams)}），确认是否有意切换风格")
    elif uniq_fams == ["fast-launch"] and auto_wipe:
        style_chk = ("WARN", "全片为 fast-launch 快闪风，建议在 JSON 顶层设 \"autoWipe\": false 保持极简直切")
    else:
        style_chk = ("PASS", f"全片统一在 {uniq_fams[0] if uniq_fams else 'studio-3d'} 家族（含兼容 3D）")

    # 2. 色彩撞色节奏
    adj_same = sum(1 for i in range(len(bgs) - 1) if bgs[i] == bgs[i + 1])
    tri_same = [i + 1 for i in range(len(bgs) - 2) if bgs[i] == bgs[i + 1] == bgs[i + 2]]
    if tri_same:
        color_chk = ("FAIL", f"第 {tri_same} 镜起连续 3 镜使用相同底色，易视觉疲劳")
    elif adj_same > 0:
        color_chk = ("WARN", f"存在 {adj_same} 处相邻镜头底色相同，可适当穿插红/黄/蓝/绿撞色")
    else:
        color_chk = ("PASS", "相邻镜头底色 100% 交替撞色")

    # 3. 节奏与时长均衡
    total_dur = round(sum(durs), 2)
    avg_dur = round(total_dur / max(1, len(durs)), 2)
    min_d, max_d = (min(durs), max(durs)) if durs else (0, 0)
    big_jumps = []
    for i in range(len(durs) - 1):
        ratio = max(durs[i], durs[i + 1]) / max(0.1, min(durs[i], durs[i + 1]))
        if ratio > 2.2:
            big_jumps.append(f"[{i+1:02d}->{i+2:02d}] {durs[i]}s/{durs[i+1]}s")
    if big_jumps:
        pace_chk = ("WARN", f"总长 {total_dur}s（均值 {avg_dur}s），相邻时长差偏大: {', '.join(big_jumps)}")
    else:
        pace_chk = ("PASS", f"总长 {total_dur}s / {len(durs)} 镜（单镜 {min_d}s–{max_d}s，均值 {avg_dur}s，motion={motion}）")

    # 4. 信息密度与文案规范
    if period_all:
        copy_chk = ("FAIL", f"发现画面文案末尾中文句号 '。'：{period_all}")
    elif dense_beats:
        detail = ", ".join(f"[{idx:02d}]{st}({vl}字)" for idx, st, vl in dense_beats)
        copy_chk = ("WARN", f"以下镜头视觉字数 > 80，建议精简防 PPT 味：{detail}")
    else:
        max_vl = max((r["vlen"] for r in beat_rows), default=0)
        copy_chk = ("PASS", f"全片单镜最高 {max_vl} 视觉字（≤ 80 安全线），零末尾句号")

    # 5. 叙事弧完整性与 QA
    first_shot = beats[0].get("shot", "") if beats else ""
    last_shot = beats[-1].get("shot", "") if beats else ""
    if qa_fails:
        arc_chk = ("FAIL", f"QA 硬质检未过：{qa_fails}")
    elif len(beats) < 3:
        arc_chk = ("WARN", f"仅 {len(beats)} 镜，叙事弧偏短（建议 ≥ 4 镜）")
    else:
        arc_notes = []
        if first_shot not in HOOK_SHOTS:
            arc_notes.append(f"开场为 {first_shot}（非典型钩子镜）")
        if last_shot not in FINALE_SHOTS:
            arc_notes.append(f"结尾为 {last_shot}（建议用 v3_finale/v3_cta/v3_avatar_sweep 收束）")
        if arc_notes:
            arc_chk = ("WARN", "；".join(arc_notes))
        else:
            arc_chk = ("PASS", f"开场 {first_shot} → 收尾 {last_shot} 闭环完整，QA 无报错")

    checks = [
        ("1. 画风统一性 (Style Unity)", style_chk[0], style_chk[1]),
        ("2. 撞色节奏 (Color Rhythm)", color_chk[0], color_chk[1]),
        ("3. 时长与律动 (Pacing)", pace_chk[0], pace_chk[1]),
        ("4. 信息密度与标点 (Copy Density)", copy_chk[0], copy_chk[1]),
        ("5. 叙事弧与硬质检 (Arc & QA)", arc_chk[0], arc_chk[1]),
    ]
    fail_count = sum(1 for _, st, _ in checks if st == "FAIL")
    warn_count = sum(1 for _, st, _ in checks if st == "WARN")
    return {
        "slug": slug,
        "title": doc.get("title", slug),
        "motion": motion,
        "theme": doc.get("theme", "paper-violet"),
        "total_dur": total_dur,
        "beat_count": len(beats),
        "core_families": uniq_fams,
        "checks": checks,
        "beat_rows": beat_rows,
        "fail_count": fail_count,
        "warn_count": warn_count,
    }


def render_markdown(res: dict, out_mp4: str = None, sheet_png: str = None, audit_png: str = None, ver: str = None) -> str:
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ver_tag = ver or "draft"
    lines = [
        f"# 成片自我审片单 · {res['title']}（`{res['slug']}` / {ver_tag}）",
        "",
        f"- **生成时间**：{now}",
        f"- **成片规模**：{res['beat_count']} 镜 · {res['total_dur']}s · `motion={res['motion']}` · 核心画风：`{', '.join(res['core_families']) or 'studio-3d'}`",
    ]
    if out_mp4:
        lines.append(f"- **成片 MP4**：`{out_mp4}`")
    if audit_png:
        lines.append(f"- **三时刻审片图（必看 22% / 62% / 88%）**：`{audit_png}`")
    if sheet_png:
        lines.append(f"- **黄金帧总览图**：`{sheet_png}`")

    lines += [
        "",
        "## 一、机器一致性与定量体检结果",
        "",
        "| 检查项 | 状态 | 诊断详情 |",
        "| :--- | :---: | :--- |",
    ]
    for name, st, msg in res["checks"]:
        lines.append(f"| {name} | **{st}** | {msg} |")

    lines += [
        "",
        "## 二、逐镜节奏、字数与硬质检明细",
        "",
        "| 镜序 | 模板 | 画风族 | 时长 | 底色 | 视觉字数 | 硬质检 (QA) |",
        "| :---: | :--- | :--- | :---: | :---: | :---: | :--- |",
    ]
    for r in res["beat_rows"]:
        lines.append(
            f"| {r['idx']:02d} | `{r['shot']}` | `{r['family']}` | {r['dur']:.1f}s | `{r['bg']}` | {r['vlen']} | {r['qa_status']}（{r['qa_msg']}） |"
        )

    lines += [
        "",
        "## 三、Agent 看图定性自审评分表（对照 `docs/REVIEW_RUBRIC.md` + `*_audit.png` 填写）",
        "",
        "> 交付门禁：必须打开上方的 `*_audit.png` 逐行目验后完成下表；任意一项为 `FAIL` 时先修改 JSON 增量重渲，0 `FAIL` 才可呈递制作人。",
        "",
        "| 审片维度 | 判定 (`PASS/WARN/FAIL`) | 目验结论（含对应镜号） |",
        "| :--- | :---: | :--- |",
        "| 1. 画风前后统一性 | 待看图复核 | _核对各镜配色、字体气质与转场是否同属一个视觉世界_ |",
        "| 2. 叙事弧与记忆点 | 待看图复核 | _确认开场钩子、核心视觉爆点与收尾落版是否成立_ |",
        "| 3. 版面呼吸感与反 PPT 味 | 待看图复核 | _检查是否留白充足、无多余装饰框与文字墙_ |",
        "| 4. 多时刻动态完整性 (22%/62%/88%) | 待看图复核 | _确认 `audit.png` 三列无空帧、无换词残影、无转场穿帮_ |",
        "| 5. 事实忠实与中文排版精度 | 待看图复核 | _核对数字术语准确、无孤字折行、无压盖 3D/曲线_ |",
        "| 6. 节奏与视听卡点 | 待看图复核 | _确认单镜快慢张弛合理、相邻底色撞色爽快_ |",
        "",
        "## 四、制作人交互打磨记录（多轮迭代）",
        "",
        f"- **当前版本**：`{ver_tag}`",
        "- **建议制作人优先拍板的 1–2 个主观取舍点**：",
        "  1. _（例如：第 X 镜信息偏密，要保留完整细节还是再砍一半字？）_",
        "  2. _（例如：中段是否保持当前节奏，还是切一个 3D/数字爆点加强记忆点？）_",
        "- **制作人本轮批注与下轮改动**：_等待制作人反馈；修改后运行 `python engine/compose_v3.py content/<slug>.json --ver v2` 秒级增量重渲_",
        "",
    ]
    return "\n".join(lines)


def generate_review(script_path: str, out_mp4: str = None, sheet_png: str = None,
                    audit_png: str = None, out_md: str = None, ver: str = None) -> tuple[str, dict]:
    if not os.path.exists(script_path):
        alt = os.path.join(ROOT, script_path)
        if os.path.exists(alt):
            script_path = alt
        else:
            raise SystemExit(f"找不到剧本文件: {script_path}")

    with open(script_path, encoding="utf-8") as f:
        doc = json.load(f)

    slug = doc.get("slug") or os.path.splitext(os.path.basename(script_path))[0]
    res = analyze_script(doc, slug, ROOT)

    out_dir = os.path.join(ROOT, "out")
    os.makedirs(out_dir, exist_ok=True)
    out_md = out_md or os.path.join(out_dir, f"compose_{slug}_review.md")

    md = render_markdown(res, out_mp4=out_mp4, sheet_png=sheet_png, audit_png=audit_png, ver=ver)
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(md)

    print(f"审片单 {out_md}  (FAIL={res['fail_count']}, WARN={res['warn_count']})")
    return out_md, res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script", help="剧本 JSON 路径，如 content/v3_pi05.json")
    ap.add_argument("--mp4", default=None)
    ap.add_argument("--sheet", default=None)
    ap.add_argument("--audit", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--ver", default=None)
    a = ap.parse_args()
    _, res = generate_review(a.script, out_mp4=a.mp4, sheet_png=a.sheet, audit_png=a.audit, out_md=a.out, ver=a.ver)
    sys.exit(1 if res["fail_count"] > 0 else 0)


if __name__ == "__main__":
    main()
