#!/usr/bin/env python3
"""V3 剧本严格校验器：把视觉质量红线前移到渲染前，保证任何大模型生成的 JSON 都同品质出片。

用法：
    python engine/validate.py content/v3_pi05.json
    python engine/validate.py content/v3_*.json
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

VALID_SHOTS = {
    "v3_hook", "v3_cull", "v3_metric", "v3_steps",
    "v3_blender", "v3_three", "v3_chart", "v3_squeeze", "v3_compare", "v3_finale",
    "v3_timeline", "v3_bento", "v3_code", "v3_quote", "v3_donut",
    "v3_swiss", "v3_keynote", "v3_linear",
    "v3_chapter", "v3_kinetictype", "v3_headline", "v3_profile", "v3_cta",
    "v3_line", "v3_rank", "v3_radar", "v3_gauge", "v3_waterfall",
    "v3_matrix", "v3_table", "v3_venn", "v3_procon", "v3_tier",
    "v3_funnel", "v3_cycle", "v3_chat", "v3_terminal", "v3_calendar",
    "v3_diff", "v3_formula", "v3_browser", "v3_mobile", "v3_map",
    "v3_cards", "v3_counter", "v3_switch", "v3_checklist", "v3_equation",
    "v3_question", "v3_myth", "v3_progress", "v3_delta", "v3_vs",
    "v3_spectrum", "v3_loop", "v3_relay", "v3_layers", "v3_hub", "v3_transition",
    "v3_before_after", "v3_pyramid", "v3_dialogue", "v3_spotlight", "v3_heatmap", "v3_sparkcards", "v3_pros_cons", "v3_roadmap", "v3_fork", "v3_blueprint",
    "v3_slash_title", "v3_odometer", "v3_sky_collage", "v3_pill_wall", "v3_ui_bento", "v3_avatar_sweep",
}
DEFAULT_BG = {
    "v3_hook": "#f8f9fa", "v3_squeeze": "#1a73e8", "v3_compare": "#f8f9fa",
    "v3_finale": "#f8f9fa", "v3_chart": "#34a853", "v3_steps": "#1a73e8",
    "v3_metric": "#fbbc04", "v3_cull": "#ea4335", "v3_blender": "#f8f9fa", "v3_three": "#eef2f6",
    "v3_timeline": "#f8f9fa", "v3_bento": "#1a73e8", "v3_code": "#202124",
    "v3_quote": "#34a853", "v3_donut": "#f8f9fa",
    "v3_swiss": "#f5f1e8", "v3_keynote": "#090a0d", "v3_linear": "#f6f8fc",
    "v3_cards": "#1a73e8", "v3_counter": "#34a853", "v3_switch": "#f8f9fa",
    "v3_checklist": "#fbbc04", "v3_equation": "#f8f9fa",
    "v3_question": "#ea4335", "v3_myth": "#f8f9fa", "v3_progress": "#1a73e8", "v3_delta": "#f8f9fa", "v3_vs": "#202124", "v3_spectrum": "#f8f9fa", "v3_loop": "#34a853", "v3_relay": "#f8f9fa", "v3_layers": "#f8f9fa", "v3_hub": "#1a73e8",
    "v3_before_after": "#f8f9fa", "v3_pyramid": "#f8f9fa", "v3_dialogue": "#f8f9fa", "v3_spotlight": "#fbbc04", "v3_heatmap": "#f8f9fa", "v3_sparkcards": "#1a73e8", "v3_pros_cons": "#f8f9fa", "v3_roadmap": "#f8f9fa", "v3_fork": "#f8f9fa", "v3_blueprint": "#202124",
    "v3_slash_title": "#ffffff", "v3_odometer": "#f6ff1f", "v3_sky_collage": "#2fa4ef", "v3_pill_wall": "#ffffff", "v3_ui_bento": "#008cff", "v3_avatar_sweep": "#ffffff",
}
HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def visual_len(s: str) -> float:
    """估算视觉字符宽度：汉字计 1.0，ASCII 字母数字计 0.55，精准防孤字换行。"""
    clean = re.sub(r"<[^>]+>", "", str(s or ""))
    w = 0.0
    for ch in clean:
        w += 0.55 if ord(ch) < 128 else 1.0
    return w


def walk_strings(obj, path=""):
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk_strings(v, f"{path}[{i}]")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("slug", "shot", "bg", "outWipe", "framesDir", "color", "theme", "motion"):
                continue
            yield from walk_strings(v, f"{path}.{k}" if path else k)


def validate_file(path: str):
    errors = []
    warnings = []

    if not os.path.exists(path):
        alt = os.path.join(ROOT, path)
        if os.path.exists(alt):
            path = alt
        else:
            return [f"找不到剧本文件: {path}"], []

    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except Exception as e:
        return [f"JSON 解析失败: {e}"], []

    if not isinstance(doc, dict):
        return ["顶层必须是 JSON 对象"], []

    slug = doc.get("slug")
    if not slug or not re.match(r"^[a-zA-Z0-9_-]+$", str(slug)):
        errors.append("缺少合法 slug（仅允许字母/数字/下划线/短横线）")

    beats = doc.get("beats")
    if not isinstance(beats, list) or len(beats) < 2:
        errors.append("beats 必须是至少包含 2 个镜头的数组")
        return errors, warnings

    # 1. Check trailing Chinese periods across all on-screen copy
    for p, val in walk_strings(doc):
        if val.strip().endswith("。"):
            errors.append(f"{p}: 画面文案禁止末尾句号 '。' → {val!r}")

    bgs = []
    for idx, b in enumerate(beats):
        tag = f"beat[{idx+1:02d}]"
        if not isinstance(b, dict):
            errors.append(f"{tag}: 必须是对象")
            continue
        stype = b.get("shot")
        if stype not in VALID_SHOTS:
            errors.append(f"{tag}: 未知 V3 镜头类型 {stype!r}，可选: {sorted(VALID_SHOTS)}")
            continue

        bg = (b.get("bg") or DEFAULT_BG[stype]).lower()
        if not HEX_RE.match(bg):
            errors.append(f"{tag} ({stype}): bg 必须是 6 位十六进制色值，收到 {bg!r}")
        bgs.append(bg)

        dur = b.get("dur")
        if dur is not None and (not isinstance(dur, (int, float)) or dur < 1.5 or dur > 12.0):
            errors.append(f"{tag} ({stype}): dur 建议在 1.5~12.0 秒，收到 {dur!r}")

        # Per-shot strict slot & typography overflow checks
        if stype == "v3_hook":
            t = b.get("title")
            if not isinstance(t, list) or len(t) < 2:
                errors.append(f"{tag} (v3_hook): 缺少 title 数组 [前缀, 高亮, 后缀]")
            elif visual_len("".join(t)) > 14:
                warnings.append(f"{tag} (v3_hook): 主标题偏长（建议 ≤14 字，防双行折断）")

        elif stype == "v3_cull":
            items = b.get("items")
            if not isinstance(items, list) or not (3 <= len(items) <= 4):
                errors.append(f"{tag} (v3_cull): items 必须为 3~4 条")
            else:
                keepers = [it for it in items if isinstance(it, dict) and it.get("keep")]
                if len(keepers) != 1:
                    warnings.append(f"{tag} (v3_cull): 建议恰好保留 1 条 keep=true，当前 {len(keepers)} 条")
                for j, it in enumerate(items):
                    if isinstance(it, dict) and visual_len(it.get("text", "")) > 24:
                        errors.append(f"{tag} (v3_cull): items[{j}].text 过长（>{24} 字），会挤压右侧标签")

        elif stype == "v3_metric":
            if b.get("value") is None:
                errors.append(f"{tag} (v3_metric): 缺少数字 value")
            if not b.get("headline"):
                errors.append(f"{tag} (v3_metric): 缺少 headline")
            elif visual_len(b["headline"]) > 20:
                warnings.append(f"{tag} (v3_metric): headline 偏长（建议 ≤20 字）")

        elif stype == "v3_steps":
            steps = b.get("steps")
            if not isinstance(steps, list) or len(steps) != 3:
                errors.append(f"{tag} (v3_steps): steps 必须恰好 3 步")
            else:
                for j, st in enumerate(steps):
                    if not isinstance(st, dict) or not st.get("title") or not st.get("desc"):
                        errors.append(f"{tag} (v3_steps): steps[{j}] 缺少 title 或 desc")
                    elif visual_len(st["title"]) > 10:
                        warnings.append(f"{tag} (v3_steps): steps[{j}].title 超过 10 字易换行")

        elif stype == "v3_chart":
            bars = b.get("bars")
            if not isinstance(bars, list) or not (3 <= len(bars) <= 7):
                errors.append(f"{tag} (v3_chart): bars 必须为 3~7 根柱子")

        elif stype == "v3_squeeze":
            items = b.get("items")
            if not isinstance(items, list) or not (3 <= len(items) <= 6):
                errors.append(f"{tag} (v3_squeeze): items 必须为 3~6 条")
            if not b.get("cap"):
                errors.append(f"{tag} (v3_squeeze): 缺少 cap 上限")

        elif stype == "v3_compare":
            for side in ("left", "right"):
                obj = b.get(side)
                if not isinstance(obj, dict) or not obj.get("big"):
                    errors.append(f"{tag} (v3_compare): 缺少 {side}.big")
                elif visual_len(obj["big"]) > 5.5:
                    errors.append(
                        f"{tag} (v3_compare): {side}.big={obj['big']!r} 超过单行安全宽度（≤5.5 视觉字），"
                        "易产生孤字换行，请精简如 '~85%' / '12 秒' / '换屋失效'"
                    )
            mid = b.get("mid")
            if not isinstance(mid, dict) or not mid.get("value"):
                errors.append(f"{tag} (v3_compare): 缺少 mid.value")

        elif stype == "v3_blender":
            fdir = b.get("framesDir")
            if not fdir:
                errors.append(f"{tag} (v3_blender): 缺少 framesDir")
            else:
                full = os.path.join(ROOT, "assets", fdir, "f_0001.jpg")
                if not os.path.exists(full):
                    errors.append(f"{tag} (v3_blender): 找不到预烘焙帧 {full}")
            title_full = str(b.get("titleA", "")) + str(b.get("titleB", ""))
            if visual_len(title_full) > 14:
                warnings.append(f"{tag} (v3_blender): 左上标题超过 14 字，可能贴近 3D 主体")

        elif stype == "v3_three":
            preset = (b.get("preset") or "robot").lower()
            if preset not in ("robot", "layers", "orbit"):
                errors.append(f"{tag} (v3_three): preset 必须是 robot / layers / orbit，收到 {preset!r}")
            title_full = str(b.get("titleA", "")) + str(b.get("titleB", ""))
            if visual_len(title_full) > 14:
                warnings.append(f"{tag} (v3_three): 左上标题超过 14 字，可能贴近 3D 主体")

        elif stype == "v3_timeline":
            ms = b.get("milestones")
            if not isinstance(ms, list) or not (3 <= len(ms) <= 4):
                errors.append(f"{tag} (v3_timeline): milestones 必须为 3~4 个节点")

        elif stype == "v3_bento":
            cards = b.get("cards")
            if not isinstance(cards, list) or len(cards) != 4:
                errors.append(f"{tag} (v3_bento): cards 必须恰好 4 张")
            else:
                for j, c in enumerate(cards):
                    if isinstance(c, dict) and visual_len(c.get("kpi", "")) > 6:
                        warnings.append(f"{tag} (v3_bento): cards[{j}].kpi 偏长（建议 ≤6 视觉字）")

        elif stype == "v3_code":
            lines = b.get("lines")
            if not isinstance(lines, list) or not (3 <= len(lines) <= 8):
                errors.append(f"{tag} (v3_code): lines 必须为 3~8 行")

        elif stype == "v3_quote":
            if not b.get("line1") or not b.get("line2Hi"):
                errors.append(f"{tag} (v3_quote): 缺少 line1 或 line2Hi")
            elif visual_len(b["line1"]) > 16 or visual_len(b.get("line2Pre", "") + b["line2Hi"] + b.get("line2Post", "")) > 18:
                warnings.append(f"{tag} (v3_quote): 单行大字偏长，建议 ≤16 字以防折行")

        elif stype == "v3_donut":
            sl = b.get("slices")
            if not isinstance(sl, list) or not (3 <= len(sl) <= 4):
                errors.append(f"{tag} (v3_donut): slices 必须为 3~4 项")

        elif stype == "v3_swiss":
            facts = b.get("facts")
            if not isinstance(facts, list) or not (2 <= len(facts) <= 3):
                errors.append(f"{tag} (v3_swiss): facts 必须为 2~3 条")

        elif stype == "v3_keynote":
            specs = b.get("specs")
            if not isinstance(specs, list) or len(specs) != 3:
                errors.append(f"{tag} (v3_keynote): specs 必须恰好 3 张")

        elif stype == "v3_linear":
            tasks = b.get("tasks")
            if not isinstance(tasks, list) or len(tasks) != 3:
                errors.append(f"{tag} (v3_linear): tasks 必须恰好 3 条")

        elif stype == "v3_finale":
            t = b.get("title")
            if not isinstance(t, list) or len(t) < 2:
                errors.append(f"{tag} (v3_finale): 缺少 title 数组 [第一行, 第二行]")

    # Rhythm check: warn if 3+ consecutive beats have identical bg color
    for i in range(len(bgs) - 2):
        if bgs[i] == bgs[i + 1] == bgs[i + 2]:
            warnings.append(f"beat[{i+1:02d}]~[{i+3:02d}] 连续 3 镜使用相同底色 {bgs[i]}，建议穿插 Google 红/黄/蓝/绿撞色")

    return errors, warnings


def main():
    args = sys.argv[1:]
    if not args:
        raise SystemExit("用法: python engine/validate.py content/v3_pi05.json")
    files = []
    for a in args:
        expanded = glob.glob(a) or glob.glob(os.path.join(ROOT, a))
        files.extend(expanded if expanded else [a])

    failed = False
    for f in files:
        errs, warns = validate_file(f)
        rel = os.path.relpath(f, ROOT) if os.path.isabs(f) else f
        if errs:
            failed = True
            print(f"✗ 校验未过  {rel}")
            for e in errs:
                print(f"    [ERR ] {e}")
        else:
            print(f"✓ 校验通过  {rel}")
        for w in warns:
            print(f"    [WARN] {w}")

    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
