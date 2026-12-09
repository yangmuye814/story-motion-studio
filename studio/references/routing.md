# 内容关系 → 镜头类型

选型不靠标题关键词，靠**这一镜要证明的关系**。beat 里写 `"relation": "<关系>"`，
`pick.py` 就按关系加权；关系的词表来自语义动作库（24 项），但六类镜头只认领其中 15 项。

## 能接的关系

| 关系 | 含义 | 落到哪 | 前提 |
|---|---|---|---|
| `magnitude` | 几组明确数值的大小 | `budget` | 4–9 条、各有数值、合计是上限的 1.12–2.4 倍 |
| `waiting` | 容量被占满、排队 | `budget` | 同上（把"上限"当成处理槽） |
| `provenance` | 一条数据经过哪些环节 | `pipe` | 严格 4 道，根数逐道递减，末端为 1 |
| `stage-transition` | 顺着同一个对象进入下一步 | `pipe` | 同上 |
| `handoff` | 交接：同一对象换手 | `pipe` | 同上 |
| `decomposition` | 一份输入拆成多个处理单元 | `card` | 一段原文 + 2–4 个候选 |
| `selection` | 什么被保留、什么被排除 | `cull` | 5–9 条，留 1–6、删 1–3 |
| `filter` | 过滤前后 | `cull` | 同上 |
| `consolidation` | 相关片段归到同一处 | `cull` | 同上 |
| `classification` | 按属性分桶 | `cull` | 同上（两栏就是两个桶） |
| `alternatives` | 两种形态比较 | `compare` | 两个值并置 |
| `difference` | 前后差异 | `compare` | 两个读数，差异 > 0.05% |
| `same-position` | 同一位置对比 | `compare` | 同上 |
| `assertion` | 没有可比量的一句话 | `statement` | ≤ 26 字，且不带可量化结构 |
| `claim` | 结论落点 | `statement` | 同上 |

## 接不了的关系（会被明确拒绝）

`ordered-series`（折线）、`frequency`（分布）、`ranking`（排序重排）、
`history`（版本演进）、`reversal`（撤销回滚）、`targeted-change`（局部更新）、
`conditional`（分支）、`recovery`（失败重试）、`parallel`（并行汇合）、
`correspondence`（字段映射）、`detail-scale`（缩放钻取）、`layout-change`（集合变形）、
`hierarchy`（层级展开）。

拒绝的返回长这样：

```
relation=ordered-series 缺模板（需要折线/时间轴模板）；现有六类镜头表达不了，先补模板或改讲法
```

**不要**为了凑画面把这些改写成 `card`。卡片入场表达不了"时间序列"，观众看完也不知道趋势。

## 不写 relation 会怎样

走纯形状打分（条目数、是否有 cap、是否严格递减、候选数……），
六条规则里谁分高谁上，同分按登记表顺序。历史内容都是这么出的，
不写 relation 也能跑，只是少了"内容关系"这一层约束。

## 关系与形状打架时

以关系为准，并在原因里写清楚分歧：

```
内容声明 relation=selection，按关系取 cull（89 分）；budget 的 92 分是形状分的巧合
```

这种情况通常说明内容本身写歪了（既有 cap 又有留/删判定），先看内容再看选型。
