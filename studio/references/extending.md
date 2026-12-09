# 加一种镜头 / 加一套风格

## 加风格（半小时，风险低）

风格只是令牌，不动版式：

1. 复制 `themes/paper-violet.json`，改 `id`、`label`、`c` 里的色值、`fx` 里的质感参数。
2. 登记到 `engine/registry.json` 的 `themes`。
3. 跑一遍全部场景看质检：

```bash
for f in scenes/*.json; do STUDIO_THEME=<新id> python engine/build.py $f --qa; done
```

四条要求：

- `ink` 与 `panel` 的对比度要够（正文 ≥ 7:1，次级文字 ≥ 4:1），否则暗色主题会糊；
- `edge` 是结构线（虚线框、分隔线），`hair` 是更浅的细线；两者别混，混了要么线看不见，要么脏；
- `fx.sweepMul` 控制斜光强度，暗底要降到 0.4–0.6，否则像开了手电；
- `onAcc` 是压在强调色上的字色，深色主题要用深色字，不能用白。

## 加镜头类型（一天，风险高）

一个类型 = 一个机制，不是一个版式。**先想清楚它凭什么让人看懂，再排版。**

### 1. 模板 `shots/<type>.html`

必须遵守的骨架：

```html
<script>
const SHOT = Object.assign({ /* 默认内容，能直接跑 */ }, window.SHOT || {});
(function applyShot(){
  document.getElementById('stage').setAttribute('data-duration', SHOT.dur);  // 时长归页面
  /* 建 DOM、填文字；所有坐标从内容算 */
})();
const tl = gsap.timeline({ paused: true });   // 唯一时间线
window.__timelines = window.__timelines || {};
window.__timelines['s0'] = tl;
tl.time(0, false);
</script>
```

- 只读 `window.SHOT` 和 `window.THEME`，不读别的全局；
- 颜色只用 `var(--acc-55)` 这类令牌，字色只用 `--ink / --ink-2 / --muted / --faint` 阶梯；
- 需要 JS 里上色（GSAP tween 颜色）时用 `T('acc')`，别写 hex；
- 不要 `Date.now()`、不要随机数、不要第二条时间线——seek 到任何时刻必须得到同一帧。

### 2. 登记 `engine/registry.json`

```json
{
  "type": "newtype", "title": "中文名", "file": "shots/newtype.html",
  "dur": 14, "status": "ready",
  "mechanism": "一句话说清它怎么让人看懂",
  "slots": { "字段": "含义与取值范围" },
  "relations": ["对应的关系词"],
  "best_for": [], "bad_for": [],
  "examples": ["scenes/newtype__a.json"],
  "caps_slots": [字幕起播点…]
}
```

`status` 只有 `ready` 才会被选型选中；没做完就写 `planned`。

### 3. 加检测函数 `engine/pick.py`

```python
def detect_newtype(b):
    if not b.get("需要的字段"): return 0, "没有 X"
    if not (下限 <= 数量 <= 上限): return 0, f"数量 {n}，模板只支持 下限–上限"
    return 84, f"……"
```

要求：

- **不返回 0 的时候必须有理由串**，理由会直接打给用户看；
- 形状约束要硬（条目数、严格递减、末端值），因为版面是按那几个数量写死的；
- 和已有类型有重叠时，用分数区分优先级，不要靠 `RULES` 顺序。

### 4. 验收

```bash
python engine/build.py scenes/newtype__a.json --qa          # 一个正常场景
python engine/build.py scenes/newtype__stress.json --qa     # 边界最大量
node engine/probe.mjs build/_gen_newtype__a.html 9.0 '[["#sel1","#sel2"]]'   # 量真实框
```

三件事必须做到：

1. **压测边界**：条目数取上限、文字最长、断行最多，仍不出画不裁切；
2. **两种主题都过**：亮暗各跑一遍，暗色下不能有看不见的线；
3. **1:1 看帧**：`node engine/qa.mjs --in … --samples 9.0 --dump out/x`，
   <4px 的动效在 1080p 等于没做，缩略图看不出来。

### 常见翻车点

| 现象 | 根因 | 改法 |
|---|---|---|
| 牌子里空一大块 | `BD.fit` 传的 `w` 小于元素自身宽度，永远判不过，字号一路降到下限 | 块级子元素不传 `w`，要限宽先 `max-width` |
| 右对齐元素飞出去 | CSS `transform:translateX(-100%)` 被 GSAP 的 `x` 吃掉 | 用 `right` 定位 |
| 前半屏右侧全空 | "边跑边搭"，物体边跑边生 | 先立骨架（2–3 秒摆好全部轮廓），再点亮 |
| 中文空格塌掉 | 逐字拆成 `inline-block` 后空格宽度为 0 | `ch === ' ' ? '\u00A0' : ch` |
| 动效看不见 | 2×1.5px 的线，1080p 下等于没画 | 断线加到 20px 以上并错位 |
