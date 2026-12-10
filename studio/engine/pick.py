#!/usr/bin/env python3
"""选型引擎：给定一条内容 beat，判断它该用哪个镜头类型。

这里是打分表，不是感觉。同样的输入永远得到同样的类型、同样的分数、同样的理由。
想让机器换一种判断，改这里的阈值，不要靠临场发挥。

    from pick import pick
    t, score, reason = pick({"items": [["房租", 2.4]], "cap": 9})
"""
import sys


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def detect_budget(b):
    it, cap = b.get("items"), _f(b.get("cap"))
    if not it or not cap:
        return 0, "没有 items + cap"
    if not (4 <= len(it) <= 9):
        return 0, f"条目 {len(it)} 条，budget 模板只支持 4–9 条"
    tot = sum(_f(v) or 0 for _, v in it)
    if tot <= 0:
        return 0, "条目数值全为 0"
    r = tot / cap
    if r < 1.12:
        return 0, f"总量只超上限 {(r - 1) * 100:.0f}%，压不出量感"
    if r > 2.4:
        return 0, f"总量是上限的 {r:.1f} 倍，压缩后每段会窄到读不出"
    bonus = 2 if 1.3 <= r <= 1.8 else 0
    return 90 + bonus, f"{len(it)} 个条目合计 {tot:g}，是上限 {cap:g} 的 {r:.2f} 倍"


def detect_pipe(b):
    st, cnt = b.get("stages"), b.get("counts")
    if not st or not cnt:
        return 0, "没有 stages + counts"
    if len(st) != 4:
        return 0, f"工序 {len(st)} 道，pipe 模板固定 4 道"
    if len(cnt) != 5:
        return 0, "counts 需要 5 个数（入口 + 每道剩余）"
    if any(cnt[i] <= cnt[i + 1] for i in range(4)):
        return 0, "线束根数必须严格递减"
    if cnt[-1] != 1:
        return 0, "末端必须只剩 1 根，否则接不上成品"
    return 88, f"4 道工序，线束 {'→'.join(map(str, cnt))} 逐道递减"


def detect_card(b):
    src, cand = b.get("source"), b.get("candidates")
    if not src or not cand:
        return 0, "没有 source + candidates"
    if not (2 <= len(cand) <= 4):
        return 0, f"候选 {len(cand)} 个，card 模板只支持 2–4 个"
    return 86, f"一条原文 + {len(cand)} 个候选，最后只留一个"


def detect_compare(b):
    a, c = b.get("a"), b.get("b")
    if not isinstance(a, dict) or not isinstance(c, dict):
        return 0, "没有 a / b 两个值"
    if not a.get("val") or not c.get("val"):
        return 0, "a / b 缺 val"
    na, nb = _f(a.get("num")), _f(c.get("num"))
    if na is not None and nb is not None:
        if na == nb:
            return 0, "两个读数完全相同，没有差可比"
        pct = abs(na - nb) / max(abs(na), 1e-9) * 100
        if pct < 0.05:
            return 0, f"只差 {pct:.3f}%，差条短到读不出"
        return 84, f"两个读数 {a['num']} / {c['num']}，相差 {pct:.2f}%"
    return 80, "两个值并置，但没有可以算的读数"


def detect_cull(b):
    it = b.get("items")
    if not it:
        return 0, "没有 items"
    if b.get("cap"):
        return 0, "带 cap 的是 budget（总量 vs 上限），不是筛选"
    if not (5 <= len(it) <= 9):
        return 0, f"条目 {len(it)} 条，cull 模板只支持 5–9 条"
    k = sum(1 for x in it if x[1])
    m = len(it) - k
    if k == 0 or m == 0:
        return 0, f"留 {k} 删 {m}，没有取舍可讲"
    if k > 6:
        return 0, f"留下 {k} 条，面板最多放 6 条"
    if m > 3:
        return 0, f"删掉 {m} 条，面板最多放 3 条"
    return 85, f"{len(it)} 个条目，留 {k} 删 {m}"


def detect_showcase(b):
    if b.get("hero") and (b.get("trend") or b.get("meter") or b.get("tags")):
        return 89, "包含 Bento 主环 + 趋势/指标/标签模块，适合产品发布展板"
    return 0, "缺少 hero + Bento 模块槽位"


def detect_exploded(b):
    layers = b.get("layers")
    if isinstance(layers, list) and 3 <= len(layers) <= 4:
        return 90, f"{len(layers)} 层立体架构，适合 3D 分层炸开模板"
    return 0, "缺少 3–4 层 layers 结构"


def detect_isometric(b):
    sts = b.get("stations")
    if isinstance(sts, list) and len(sts) == 3:
        return 88, "3 座输入→加工→输出立体工位，适合 2.5D 等轴测流水线"
    return 0, "缺少 3 座 stations 结构"


def detect_branch(b):
    if b.get("root") and b.get("gates") and b.get("leaves"):
        return 91, "包含根节点 + 判断网关 + 叶节点，适合脉冲决策树"
    return 0, "缺少 root / gates / leaves 树形结构"


def detect_morph(b):
    st = b.get("stages")
    if isinstance(st, list) and len(st) == 4 and isinstance(st[0], dict):
        return 87, "4 个连续演进形态阶段，适合 SVG 几何变形模板"
    return 0, "缺少 4 阶段演进 stages 字典数组"


def detect_statement(b):
    single = b.get("single") or b.get("claim")
    if not single:
        return 0, "没有 single / claim"
    if b.get("items") or b.get("stages") or b.get("candidates") or b.get("a") or b.get("b"):
        return 0, "带有可量化结构，不该退化成纯排版"
    n = len(single)
    if n > 26:
        return 0, f"断言 {n} 字，超过一行能承载的 26 字"
    return 70, f"一句话断言（{n} 字），没有可比量"


# ------------------------------------------------------------------ 语义关系
# 24 项动作词表（原仓库 assets/motion-actions-v1/catalog.json）里，
# 六类镜头真正能表达的关系只有这些。其余关系不是"换个模板"就能糊过去的，
# 直接说不支持，比硬套一个卡片入场诚实。
RELATION = {
    "selection": "cull",          # 什么被保留、什么被排除
    "filter": "cull",
    "consolidation": "cull",      # 相关片段归到同一处
    "classification": "cull",     # 按属性分桶
    "decomposition": "card",      # 一份输入拆成多个处理单元
    "provenance": "pipe",         # 一条数据经过哪些环节
    "stage-transition": "pipe",
    "handoff": "pipe",
    "magnitude": "budget",        # 几组明确数值的大小
    "waiting": "budget",          # 容量被占满、排队
    "alternatives": "compare",    # 两种形态比较
    "difference": "compare",      # 前后差异
    "same-position": "compare",   # 同一位置对比
    "assertion": "statement",     # 没有可比量的断言
    "claim": "statement",
    "launch-showcase": "showcase",# 产品发布多维亮点展示
    "parallel": "showcase",       # 多维并行特性展示
    "hierarchy": "exploded",      # 3D 分层架构展开
    "detail-scale": "exploded",   # 立体层级钻取
    "correspondence": "isometric",# 端到端映射转化
    "recovery": "isometric",      # 工业级闭环处理
    "conditional": "branch",      # 条件分支路由
    "layout-change": "morph",     # 几何集合变形
    "ordered-series": "morph",    # 连续演进序列
    "history": "morph",           # 版本阶段演进
}

# 词表里有、但当前模板还表达不了的关系。写清楚缺什么，别假装能做。
UNSUPPORTED = {
    "frequency": "需要分布直方图模板",
    "ranking": "需要排序重排模板",
    "reversal": "需要撤销回滚模板",
    "targeted-change": "需要局部更新高亮模板",
}


def relation_of(beat):
    rel = (beat.get("relation") or "").strip().lower()
    return RELATION.get(rel), UNSUPPORTED.get(rel), rel


RULES = [
    ("budget", detect_budget),
    ("pipe", detect_pipe),
    ("card", detect_card),
    ("cull", detect_cull),
    ("compare", detect_compare),
    ("showcase", detect_showcase),
    ("exploded", detect_exploded),
    ("isometric", detect_isometric),
    ("branch", detect_branch),
    ("morph", detect_morph),
    ("statement", detect_statement),
]


def pick(beat):
    """返回 (type, score, reason)。没有任何规则命中时 type 为 None。

    beat 里可以带 relation（词表见 RELATION）。声明了关系就按关系加权；
    声明了当前做不到的关系，直接拒，不退回成"随便来一张"。
    """
    want, missing, rel = relation_of(beat)
    if missing:
        return None, 0, (f"relation={rel} 缺模板（{missing}）；"
                         f"现有六类镜头表达不了，先补模板或改讲法")
    best, bs, br, tried = None, 0, "", []
    for name, fn in RULES:
        s, r = fn(beat)
        tried.append((name, s, r))
        if s > bs:
            best, bs, br = name, s, r

    if want and best and want != best:
        # 关系指明的类型不是最高分：以关系为准，但把分数的分歧说出来
        rs = dict((n, s) for n, s, _ in tried).get(want, 0)
        if rs > 0:
            br = (f"内容声明 relation={rel}，按关系取 {want}（{rs} 分）"
                  f"；{best} 的 {bs} 分是形状分的巧合")
            best, bs = want, rs
        else:
            br = (f"内容声明 relation={rel}，但 {want} 模板的前提不满足，"
                  f"退回 {best}")
    elif want and best == want:
        bs += 4
        br = f"relation={rel} → {want}：" + br

    if best is None:
        return None, 0, "没有镜头类型能承载这条内容：" + "；".join(
            f"{n}: {r}" for n, s, r in tried if s == 0)

    rivals = [(n, r) for n, s, r in tried if n != best and s > 0]
    if rivals:
        br += "（另有 " + "、".join(n for n, _ in rivals) + " 也能接，按分数取高）"
    return best, bs, br


if __name__ == "__main__":
    import json
    doc = json.load(open(sys.argv[1], encoding="utf-8"))
    for i, b in enumerate(doc["beats"]):
        t, s, r = pick(b)
        print(f"{i + 1:02d}  {str(t):10s} {s:3d}  {r}")
