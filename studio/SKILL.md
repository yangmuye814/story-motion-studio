---
name: story-motion-studio
description: 输入内容即出片的动效视频引擎：内容 → 自动选型 → 装配 → 版面质检 → 成片。六类镜头 × 两套视觉风格，坐标和时长全部由内容推导，同样的输入永远出同样的片子。
---

# 故事动效工坊 · 引擎版

这套东西只做一件事：**你写内容，它出片**。选型、版面、时序、质检都由规则决定，
不靠临场审美，也不靠"这次手气好"。同样的 content.json 跑两遍，得到逐帧相同的 MP4。

## 一、跑起来

```bash
python engine/build.py --list                  # 有哪些镜头类型
python engine/compose.py content/x.json --dry   # 只看选型结果，不出片
python engine/compose.py content/x.json         # 出片 → out/compose_x.mp4
STUDIO_THEME=dark-2d python engine/compose.py content/x.json   # 换风格
```

单镜调试：

```bash
python engine/build.py scenes/budget__opex.json --qa        # 装配 + 质检
python engine/build.py scenes/budget__opex.json --render    # 再渲成 mp4
```

依赖：Python 3.10+、Node 18+、ffmpeg、一个 Chrome/Edge。
三者都会自动找：`runtime/bin/` → 常见安装位置 → 环境变量 `MG_FFMPEG` / `MG_CHROME`。
`runtime/node_modules` 需要 `puppeteer-core`（仓库内已带，重装时 `cd runtime && npm i puppeteer-core`）。

## 二、内容长什么样

`content/*.json` 一条 beat 就是一段要讲的事，**只写内容，不写坐标、不写像素**：

```json
{
  "title": "把 24 分钟的演讲压到 18 分钟",
  "theme": "paper-violet",
  "beats": [
    { "say": "先看一个数字。", "single": "上一版 24 分钟，观众在第 9 分钟开始看手机", "dur": 8 },
    { "relation": "magnitude", "cap": 18,
      "items": [["开场", 3.2], ["背景", 4.0], ["案例一", 5.1], ["案例二", 3.4], ["演示", 4.6], ["答疑", 3.7]],
      "say": "六段加起来 24 分钟，超了 6 分钟。", "dur": 26 },
    { "single": "删掉的不是内容，是没有画面的那 6 分钟", "dur": 8 }
  ]
}
```

`relation` 可选，写的是这条内容的关系（见 `references/routing.md`）。
写了就按关系选型；写了引擎做不到的关系，**它会直接拒绝并说明缺哪块模板**，不会硬套。

## 三、六类镜头

| 类型 | 机制（一句话） | 认什么内容 |
|---|---|---|
| `budget` | 条目逐条长出、累计超上限，再全部收窄精确压回上限线 | 总量 vs 配额、超时、超支、容量溢出 |
| `pipe` | 一束线穿四道工序，每道断几根落到台上，最后 1 根接成品 | 流程损耗、漏斗、信息衰减 |
| `card` | 一段原文 → 拆一次 → 若干候选，最后只留一个 | 抽象词落地、方案选择、模板填充 |
| `cull` | N 条逐个判定，留下的归入一栏、删掉的打斜纹留痕 | 名单筛选、取舍、合规剔除 |
| `compare` | 两个值并置成同构的牌，差值当场算出来并标尺 | 两个规格、两个方案、误差量级 |
| `statement` | 一句话占满一屏，靠排版不靠插图 | 章节开场、落点、单独结论 |

`source`（原文满屏）和 `stack`（清单堆叠）在登记表里是 `planned`，没有模板文件，
选型不会选中它们。

## 四、两套风格

风格是一层令牌（`themes/*.json`），镜头模板只认 `--acc / --ink / --edge / --panel` 这些名字，
不认具体色值。所以同一套版式换主题不会崩：

| id | 观感 | 适合 |
|---|---|---|
| `paper-violet` | 白纸、紫为主、青绿第二强调，纸纹与斜光极轻 | 通用、讲解、汇报 |
| `dark-2d` | 近黑纸、亮字、紫青光晕 + 细网格 | 流程与系统解释、技术内容 |

一镜也可以单独指定主题（beat 里写 `"theme": "dark-2d"`），但**一条片里别超过一种**，
除非是刻意的章节切换。

## 五、四条硬规矩

1. **时长归页面所有**。模板在 `applyShot` 里设 `data-duration`，编排器渲完再实测，
   不传 `--to`。手写时长迟早和页面里的动画长度对不上。
2. **所有位置从内容推导**。模板里出现"恰好等于当前内容"的常量，就是换内容必崩的信号。
   数值、行距、面板高度、字号，全部由条目数、字数、画幅算出来。
3. **质检不过不出片**。`qa.mjs` 在 8 个时间点采样，量的是**文字着墨范围**不是元素盒子：
   出画、被裁、文字压叠 >38%、撞字幕带，任何一条都拦渲染。
4. **宁可小，不可裁**。内容长度不可预知，所以标题、条目名、标签一律过 `BD.fit`
   自适应字号，从上限往下降，降到底仍溢出才算内容有问题。

## 六、改东西的位置

| 想改什么 | 改哪里 | 不要动 |
|---|---|---|
| 换内容、调节奏 | `content/*.json` | 模板 |
| 换配色、明暗 | `themes/*.json` | 模板与版式 |
| 加一种镜头 | `shots/<new>.html` + `registry.json` + `pick.py` 的检测函数 | 已有模板 |
| 改版式细节 | 对应 `shots/*.html` | 别引入与内容无关的常量 |

详细的加模板清单见 `references/extending.md`，质检规则见 `references/quality.md`。

## 七、目录

```
studio/
  SKILL.md
  engine/    build.py（装配）compose.py（编排）pick.py（选型）qa.mjs（质检）score.py（配乐）registry.json
  shots/     六类镜头模板，只读 window.SHOT
  themes/    配色与质感令牌
  runtime/   gsap / fx / 字体 / 渲染器 / 依赖
  scenes/    单镜场景数据（调版式用）
  content/   整片内容（多镜 + 旁白）
  build/     装配出来的 HTML
  out/       MP4、质检 JSON、截帧
```
