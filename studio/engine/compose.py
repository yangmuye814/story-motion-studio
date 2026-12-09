#!/usr/bin/env python3
"""编排器：一份内容 → 自动选型 → 逐镜装配 → 渲染 → 拼成整片。

    python engine/compose.py content/demo.json --dry      只看选型结果
    python engine/compose.py content/demo.json            出片
    STUDIO_THEME=dark-2d python engine/compose.py content/demo.json

选型由 pick.py 的打分表决定，不由人临场决定；同样的内容永远出同一条片。
内容里每一条 beat 只需要写"要说什么"和"可用的事实"，形状由类型自己认领。
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import build as B          # noqa: E402
import pick as P           # noqa: E402

REG_FPS = B.REG["canvas"]["fps"]

FF = B.ffmpeg_exe()


# ---------------------------------------------------------------- 字幕
def _split_sent(s):
    parts = [x.strip() for x in re.split(r'(?<=[。！？])', s) if x.strip()]
    if len(parts) < 2:
        parts = [x.strip() for x in re.split(r'(?<=[，；])', s) if x.strip()]
    return parts or [s]


def _fit(parts, n):
    """把句子数量收拾到 n 句：多的合并最短的相邻两句，少的拆最长的一句。"""
    while len(parts) > n and len(parts) > 1:
        i = min(range(len(parts) - 1), key=lambda k: len(parts[k]) + len(parts[k + 1]))
        parts[i] = parts[i] + parts.pop(i + 1)
    while len(parts) < n:
        i = max(range(len(parts)), key=lambda k: len(parts[k]))
        if '，' not in parts[i]:
            break
        a, b = parts[i].split('，', 1)
        parts[i] = a + '，'
        parts.insert(i + 1, b)
    while len(parts) < n:
        parts.append(parts[-1])
    return parts


def auto_caps(say, slots, dur):
    """把一句旁白切到镜头的字幕槽上。

    句子比槽位少时不能靠"复制最后一句"凑数——那会在画面上同一句话说两遍。
    句少就按时间均分：首句仍落在镜头既定的起播点，其余均匀铺到结尾。
    """
    n = len(slots)
    raw = _split_sent(say)
    if len(raw) >= n:
        parts = _fit(raw, n)
        out = []
        for i, t in enumerate(slots):
            t1 = (slots[i + 1] - 0.2) if i + 1 < n else dur - 1.5
            out.append({"t0": t, "t1": round(t1, 2), "text": parts[i]})
        return out

    m = len(raw)
    t0, t_end = slots[0], dur - 1.5
    step = (t_end - t0) / m
    return [{"t0": round(t0 + i * step, 2),
             "t1": round(t0 + (i + 1) * step - 0.2, 2),
             "text": raw[i]} for i in range(m)]


# ---------------------------------------------------------------- 兜底
def norm(beat, idx, total, spec):
    p = {k: v for k, v in beat.items() if k not in ("say", "single", "id")}
    p.setdefault("page", "%02d / %02d" % (idx + 1, total))

    # labels 深合并：场景只写改动的几项
    if spec.get("labels_default"):
        lab = dict(spec["labels_default"])
        lab_in = beat.get("labels") or {}
        if not isinstance(lab_in, dict):
            raise SystemExit("labels 必须是对象（键是文案槽名），不是一整句话")
        lab.update(lab_in)
        p["labels"] = lab

    # statement 用 single 当标题正文
    if spec["type"] == "statement":
        p.setdefault("single", beat.get("claim", ""))
        p.setdefault("title", [beat.get("single", ""), "", ""])
        p.setdefault("sub", "")
        p.setdefault("facts", [])
        p.setdefault("foot", ["", p["page"]])
        p.setdefault("kicker", "")

    # 字幕：内容没给就按模板的起播点自动切
    if "caps" not in p and spec.get("caps_slots") and beat.get("say"):
        dur = float(p.get("dur") or spec["dur"])
        p["caps"] = auto_caps(beat["say"], spec["caps_slots"], dur)

    return p


def plan(doc):
    beats = doc["beats"]
    rows = []
    for i, b in enumerate(beats):
        t, s, r = P.pick(b)
        if t is None:
            raise SystemExit(f"第 {i + 1} 条没有可用的镜头类型：{r}")
        spec = B.BY_TYPE[t]
        if spec.get("status") != "ready":
            raise SystemExit(f"第 {i + 1} 条选中 {t}，但该类型还不是 ready 状态")
        rows.append({"i": i + 1, "type": t, "score": s, "reason": r, "spec": spec})
    return rows


def render_shot(rel_html, name, dur, start=0.0):
    """start：跳过开头的空白入场。镜头都是"从纸色长出来"的，
    直接首尾相接会在每个接缝处留近一秒空画，所以要切到第一处有内容的位置。"""
    mp4 = "_gen_%s.mp4" % name
    cmd = ["node", "runtime/render_cdp.mjs", "--in", rel_html.replace(os.sep, "/"),
           "--out", "out/" + mp4, "--fps", "30", "--from", str(start),
           "--crf", "17"]
    subprocess.run(cmd, cwd=ROOT, check=True,
                   stdout=subprocess.DEVNULL)
    return os.path.join(ROOT, "out", mp4)


def probe_dur(path):
    """实测片段时长。模板会按内容算自己的长度（card 随候选数变），
    不能用场景里写的数字去推叠化位置。"""
    r = subprocess.run([FF, "-hide_banner", "-i", path], stderr=subprocess.PIPE,
                       stdout=subprocess.DEVNULL)
    txt = r.stderr.decode("utf-8", "replace")
    m = None
    for tok in txt.split("Duration:")[1:]:
        head = tok.split(",")[0].strip()
        if head and head[0].isdigit():
            hh, mm, ss = head.split(":")
            m = (hh, mm, ss)
            break
    if m is None:
        raise SystemExit("量不到时长: " + path)
    return int(m[0]) * 3600 + int(m[1]) * 60 + float(m[2])


def concat(paths, out, dur_list, xfade=0.7):
    """叠化拼接。

    每个镜头都是"从纸色长出来"的，直接首尾相接会在接缝处留近一秒空画。
    白纸上的叠化几乎看不出来，正好把这层空画溶进上一镜的尾。
    """
    n = len(paths)
    if n == 1:
        return paths[0]
    inputs = []
    for p in paths:
        inputs += ["-i", p]
    parts = ["[%d:v]settb=AVTB,fps=%d[v%d]" % (i, REG_FPS, i) for i in range(n)]
    cur = "v0"
    total = dur_list[0]
    for i in range(1, n):
        off = total - xfade
        lab = "x%d" % i
        parts.append("[%s][v%d]xfade=transition=fade:duration=%.3f:offset=%.3f[%s]"
                     % (cur, i, xfade, off, lab))
        cur = lab
        total = total + dur_list[i] - xfade
    silent = out.replace(".mp4", "_v.mp4")
    cmd = [FF, "-y", "-hide_banner", "-loglevel", "error"] + inputs + [
        "-filter_complex", ";".join(parts), "-map", "[" + cur + "]",
        "-c:v", "libx264", "-preset", "slow", "-crf", "17",
        "-pix_fmt", "yuv420p", "-r", str(REG_FPS), silent]
    subprocess.run(cmd, check=True)
    return silent, total


def score_and_mux(video, out, dur, accents):
    wav = out.replace(".mp4", "_score.wav")
    subprocess.run([sys.executable, os.path.join(HERE, "score.py"),
                    "--dur", "%.3f" % dur, "--out", wav,
                    "--accents", ",".join("%.2f" % a for a in accents)], check=True)
    subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error",
                    "-i", video, "-i", wav, "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-shortest", out], check=True)


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    doc = json.load(open(args[0], encoding="utf-8"))
    rows = plan(doc)

    theme = doc.get("theme") or os.environ.get("STUDIO_THEME") or B.DEFAULT_THEME
    print("内容：%s  ·  %d 条  ·  风格 %s" % (doc.get("title", "(无标题)"), len(rows), theme))
    print("%-4s %-10s %-5s %s" % ("镜", "类型", "分", "为什么是它"))
    total = 0.0
    for r in rows:
        spec = r["spec"]
        dur = float(doc["beats"][r["i"] - 1].get("dur") or spec["dur"])
        r["dur"] = dur
        total += dur
        print("%-4s %-10s %-5s %s" % ("%02d" % r["i"], r["type"], r["score"], r["reason"]))
    print("合计 %.1f 秒" % total)

    if "--dry" in args:
        return

    slug = doc.get("slug") or os.path.splitext(os.path.basename(args[0]))[0]
    beats = doc["beats"]

    # 先把每一镜装配出来，再统一质检；有任何硬缺陷就停在渲染之前，
    # 免得花二十分钟渲完才发现某一镜文字被裁。
    jobs = []
    for r in rows:
        p = norm(beats[r["i"] - 1], r["i"] - 1, len(beats), r["spec"])
        p["theme"] = doc["beats"][r["i"] - 1].get("theme") or theme
        rel, name, dur = B.build_from_payload(r["type"], p, "%s_%02d" % (slug, r["i"]),
                                              theme_name=p["theme"])
        jobs.append((r, rel, name, dur))

    print("\n质检：")
    bad = []
    intro = {}
    for r, rel, name, dur in jobs:
        ok = B.qa(rel, dur, name, quiet=True)
        qj = os.path.join(ROOT, "out", "qa", "%s.json" % name)
        try:
            i = float(json.load(open(qj, encoding="utf-8")).get("introAt") or 0)
        except Exception:
            i = 0.0
        intro[name] = min(i, 1.30) if "--trim-intro" in args else 0.0
        print("  %s %s  入场 %.2fs 切掉" % ("✓" if ok else "✗", name, intro[name]))
        if not ok:
            bad.append(name)
    if bad and "--force" not in args:
        print("\n以下镜头有硬缺陷，已停在渲染前：%s" % ", ".join(bad))
        print("跑 python engine/build.py scenes/<对应场景>.json --qa 看细节。")
        raise SystemExit(1)

    clips = []
    for r, rel, name, dur in jobs:
        st = intro.get(name, 0.0)
        print("  → 渲染 %s（从 %.2fs 起）" % (name, st))
        clips.append(render_shot(rel, name, dur, st))
    real = [probe_dur(c) for c in clips]
    print("  实测：" + "  ".join("%.2fs" % d for d in real))

    out = os.path.join(ROOT, "out", "compose_%s.mp4" % slug)
    durs = [d - intro.get(nm, 0.0) for d, (_, _, nm, _) in zip(real, jobs)]
    silent, total = concat(clips, out, durs)

    # 镜头起点当重音：听感上是一次翻页
    accents, acc = [], 0.0
    for k, d in enumerate(durs):
        if acc > 0:
            accents.append(acc)
        acc += d - (0.7 if k < len(durs) - 1 else 0.0)
    score_and_mux(silent, out, total, accents)
    os.remove(silent)

    size = os.path.getsize(out) / 1e6
    print("成片 %s  %.2fs  (%.1f MB)" % (os.path.relpath(out, ROOT), total, size))


if __name__ == "__main__":
    main()
