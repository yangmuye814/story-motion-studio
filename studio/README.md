# story-motion-studio（引擎版）

输入内容，出片。不是"这次调得好看"，是**每次都是同一条片**。

- 六类镜头机制：预算挤压 / 管道损耗 / 原文拆分 / 删减筛选 / 双值对比 / 断言排版
- 两套视觉风格：紫白纸感、暗色精细二维
- 一条命令：内容 → 选型 → 装配 → 质检 → 渲染 → 拼接 → 配乐

```bash
python engine/compose.py content/studio_dark.json
# → out/compose_studio_dark.mp4
```

## 它凭什么稳定

| 环节 | 做法 | 反例 |
|---|---|---|
| 选型 | `pick.py` 打分表，同样的输入同样的结论 | 让模型"看着办" |
| 版面 | 坐标由条目数、字数、画幅推导 | 模板里写 960 / 1382 / 691 |
| 时长 | 模板自己设 `data-duration`，编排器渲完实测 | 手写 `--to 26` |
| 校验 | `qa.mjs` 在 8 个时间点量**文字着墨范围** | 人眼看缩略图 |
| 拼接 | 0.7s 叠化，把每镜"从纸色长出来"的空画溶掉 | 硬切，接缝各一秒空屏 |

## 两种风格，同一套版式

风格是令牌层（`themes/*.json`），镜头模板只认 `--acc` / `--ink` / `--edge` / `--panel`。
换主题不需要改任何模板：

```bash
STUDIO_THEME=dark-2d python engine/compose.py content/studio_dark.json
```

## 和原版的区别

原版是"七个来源协同 + HyperFrames 工作台"，风格多、动作词表全（24 项），
但版式靠临场排，换内容容易崩，也没有出片前的量化校验。

这一版把前面那套引擎接进来：

- **保留**：24 项语义动作词表 —— 但只认领六类镜头真能表达的 15 项，其余明确拒绝；
- **替换**：模板层换成内容驱动的六类机制，坐标零硬编码；
- **新增**：主题令牌层、质检门、确定性编排；
- **去掉**：HyperFrames 运行时依赖（改用 CDP 直驱 Chrome 逐帧截图 + ffmpeg 编码）。

## 目录

```
engine/   选型、装配、编排、质检、配乐
shots/    六类镜头模板（只读 window.SHOT / window.THEME）
themes/   配色与质感令牌
runtime/  gsap、fx、字体、渲染器、依赖解析
scenes/   单镜场景
content/  整片内容
build/    装配产物      out/  成片与截帧
```

细节见 `SKILL.md` 与 `references/`。
