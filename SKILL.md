---
name: story-motion-studio
description: 输入内容即出片的动效视频引擎。内容 → 自动选型 → 装配 → 版面质检 → 成片；六类镜头 × 两套视觉风格，坐标与时长全部由内容推导，同样输入永远出同样的片子。
---

# 故事动效工坊 · 引擎版

**新片一律走 `studio/`。** 这条路径不需要挑模板、不需要调版式，只写内容。

旧 HyperFrames 流程（v7）已停用，见文末「旧流程」一节。

## 一、跑起来

```bash
cd studio
python engine/build.py --list                   # 有哪些镜头类型
python engine/compose.py content/x.json --dry    # 只看选型结果，不出片
python engine/compose.py content/x.json          # 出片 → out/compose_x.mp4
STUDIO_THEME=dark-2d python engine/compose.py content/x.json   # 换风格
```

单镜调试：

```bash
python engine/build.py scenes/budget__opex.json --qa      # 装配 + 质检
python engine/build.py scenes/budget__opex.json --render  # 再渲成 mp4
```

依赖：Python 3.10+、Node 18+、ffmpeg、一个 Chrome / Edge。
四样都自动找：`runtime/bin/` → 常见安装位置 → `MG_FFMPEG` / `MG_CHROME` 环境变量 → PATH。
`puppeteer-core` 需要装一次：`cd studio/runtime && npm install`。

## 二、内容长什么样

`content/*.json` 里一条 beat 就是一段要讲的事，**只写内容，不写坐标、不写像素**：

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

`relation` 可选，写这条内容的关系（词表见 `studio/references/routing.md`）。
写了就按关系选型；写了引擎做不到的关系，**它直接拒绝并说明缺哪块模板**，不硬套。

## 三、六类镜头

| 类型 | 机制 | 认什么内容 |
|---|---|---|
| `budget` | 条目逐条长出、累计超上限，再全部收窄精确压回上限线 | 总量 vs 配额、超时、超支、容量溢出 |
| `pipe` | 一束线穿四道工序，每道断几根落到台上，最后 1 根接成品 | 流程损耗、漏斗、信息衰减 |
| `card` | 一段原文 → 拆一次 → 若干候选，最后只留一个 | 抽象词落地、方案选择、模板填充 |
| `cull` | N 条逐个判定，留下的归入一栏、删掉的打斜纹留痕 | 名单筛选、取舍、合规剔除 |
| `compare` | 两个值并置成同构的牌，差值当场算出来并标尺 | 两个规格、两个方案、误差量级 |
| `statement` | 一句话占满一屏，靠排版不靠插图 | 章节开场、落点、单独结论 |

`source`（原文满屏）与 `stack`（清单堆叠）在登记表里是 `planned`，没有模板，选型不会选中。

## 四、两套风格

风格是一层令牌（`studio/themes/*.json`），镜头模板只认 `--acc / --ink / --edge / --panel`
这些名字，不认具体色值。所以同一套版式换主题不会崩：

| id | 观感 | 适合 |
|---|---|---|
| `paper-violet` | 白纸、紫为主、青绿第二强调，纸纹与斜光极轻 | 通用、讲解、汇报 |
| `dark-2d` | 近黑纸、亮字、紫青光晕 + 细网格 | 流程与系统解释、技术内容 |

一镜可单独指定主题（beat 里写 `"theme": "dark-2d"`），但一条片里别超过一种，除非是刻意的章节切换。

## 五、四条硬规矩

1. **时长归页面所有**：模板在 `applyShot` 里设 `data-duration`，编排器渲完实测，不传 `--to`。
2. **所有位置从内容推导**：模板里出现"恰好等于当前内容"的常量，就是换内容必崩的信号。
3. **质检不过不出片**：`qa.mjs` 采样量的是**文字着墨范围**不是元素盒子，出画、被裁、文字压叠 >38%、撞字幕带都拦渲染。
4. **宁可小，不可裁**：标题、条目名、标签一律过 `BD.fit` 自适应字号。

细则见 `studio/SKILL.md`，加模板清单见 `studio/references/extending.md`，质检规则见 `studio/references/quality.md`。

## 六、用户偏好（先于其余约定）

- 默认中文屏幕讲解、无旁白、16:9 横屏、1080p、30fps；画面文字不加句号
- 优先精细二维图解、文字、图表与独立对象；不新造人物或环境场景，不追求三维材质
- 本地免费工具；涉及收费服务先说明
- 只做分析、文稿或局部修改时完成指定范围，不自动重做整片、不自动发布或上传
- 未请求时不更新 GitHub

## 七、旧流程（已停用，仅作历史参考）

此前版本基于 HyperFrames 运行时 + 七个来源技能协同 + `assets/templates/engineering-2d-v1`
暗色模板，流程见 `references/hyperframes.md` 与 `references/shared-production.md`。

停用原因就一条：**它没有确定性版面**。视觉由现场排版生成，同一个主题两次出片版式不同，
也没有出片前的量化校验，所以"效果不稳定"不是配色问题，是缺少版面机制。

旧目录（`assets/`、`examples/`、`scripts/`、`install_hyperframes.py`、`docs/chinese-workbench.md`）
保留可查、可回滚，但**新片不再经过它们**。两套渲染后端不并存，避免出现两套"什么算对的片子"。
