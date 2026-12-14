# 完整确定性制片数据流与仓库维护指南

本文档拆解本仓库从「一篇论文 / 选题资料」到「1080p 30fps 成片 MP4 + 三时刻审片图 + 六维自我审片单 + 多轮增量打磨」的 **8 阶段完整数据流**，确保：
1. **任意新电脑**克隆后可 100% 复刻完全一致的成片（包括逐帧一致的动画、配乐与 3D 序列帧）；
2. **任意大模型**（Claude / GPT / Codex / DeepSeek / Qwen / Gemini）接入后都能稳定产出同等视觉品质；
3. 长期迭代维护仓库时，视觉质感只升不降、不引入退化。

---

## 一、8 阶段确定性数据流全景

```mermaid
flowchart LR
  S0["0. 选题/资料 + 分镜签字"] --> S1["1. 结构化剧本<br/>content/*.json"]
  S1 --> S2["2. 剧本校验<br/>validate.py + Schema"]
  S2 --> S3["3. 参数化装配<br/>build.py + shots/*.html"]
  S3 --> S4["4. 8 帧硬质检<br/>qa.mjs (Headless Chrome)"]
  S4 --> S5["5. SHA-256 增量渲染<br/>render_cdp.mjs (30fps)"]
  S5 --> S6["6. Foley 配乐与无损拼接<br/>score_v3.py + ffmpeg"]
  S6 --> S7["7. 拼图与三时刻审片图<br/>contact_sheet.py → _sheet & _audit"]
  S7 --> S8["8. 定性自审 + 多轮打磨<br/>review_v3.py + REVIEW_RUBRIC"]
  S8 -. "制作人批注改单镜" .-> S1
  B3D["可选: blender_pi05.py<br/>或内置 12 套预烘焙 3D"] -.-> S3
```

| 阶段 | 输入 | 执行器 | 输出 | 确定性保障 |
| :--- | :--- | :--- | :--- | :--- |
| `1. 编剧` | 原始资料 + 门禁 1 签字方案 | 人类或任意 LLM | `studio/content/<slug>.json` | 遵守 [v3_film.schema.json](../studio/schema/v3_film.schema.json) |
| `2. 前检` | `content/<slug>.json` | `engine/validate.py` | Pass / 精确报错行 | 拦截未知字段、超长孤字换行、末尾句号、缺失 3D 帧 |
| `3. 装配` | JSON + `shots/*.html` + `themes/` + `motion.js` | `engine/build.py` | `build/_gen_<slug>_NN.html` | 纯数据注入 `window.SHOT`，自动注入下镜 `outWipe` |
| `4. 质检` | `build/_gen_*.html` | `engine/qa.mjs` | 8 时刻着墨检测结果 | 实测字形着墨边界，防出画/裁切/重叠/撞字幕 |
| `5. 增量渲染` | 通过质检的 HTML + SHA-256 | `compose_v3.py` + `render_cdp.mjs` | `out/_gen_<slug>_NN.mp4` | 单镜 SHA-256 命中即跳过重渲；未命中按 `tl.time(t)` 逐帧截屏 |
| `6. 音画封装` | 各镜 MP4 + 音效事件表 | `score_v3.py` + `ffmpeg` | `out/compose_<slug>.mp4` | 固定 RNG 种子合成木琴+Foley，`-c:v copy` 无损拼接 |
| `7. 双图抽帧` | 成品 MP4 + 每镜时长 | `engine/contact_sheet.py` | `_sheet.png` + `3×N` `_audit.png` | 黄金帧总览 + 每镜 `22%/62%/88%` 三时刻全周期图 |
| `8. 自我审片` | 剧本 + QA JSON + `_audit.png` | `engine/review_v3.py` + Agent | `out/compose_<slug>_review.md` | 对照 [REVIEW_RUBRIC.md](REVIEW_RUBRIC.md) 六维自检，0 FAIL 才呈递制作人打磨 |

---

## 二、在另一台新电脑上 100% 复刻（零坑步骤）

```bash
# 1. 克隆仓库
git clone https://github.com/yangmuye814/story-motion-studio.git
cd story-motion-studio

# 2. 一键安装 Python/Node 依赖并体检（Windows / macOS / Linux 通用）
python studio/engine/doctor.py --install

# 3. 复刻《π0.5》40.4s 完整成片（不装 Blender 也能跑通！）
cd studio
python engine/compose_v3.py content/v3_pi05.json
# 产出：
#   studio/out/compose_v3_pi05.mp4
#   studio/out/compose_v3_pi05_sheet.png

# 4. 启动本地交互画廊（预览全部 25 个实例）
python engine/gallery.py
python -m http.server 8341 --bind 127.0.0.1
```

> **仅当你需要改造 3D 机械臂模型/运镜时**才需要安装 Blender 5.3+，运行：
> `blender --background --python studio/engine/blender_pi05.py -- --out studio/assets/pi05_3d`

---

## 三、如何让「其他模型」生成同等视觉水准

不同大模型之所以画质参差，本质原因是让模型“自由写 HTML/CSS”。本仓库通过 **4 层护栏**彻底解耦模型能力与视觉上限：

1. **只让模型写数据，不让模型写版式**：所有美学（字号比例、弹性曲线、阴影、5 色撞色、转场半径）都锁死在 `studio/shots/v3_*.html` 中，任何模型只需输出约 80 行 JSON。
2. **多 Agent 自动发现规范**：仓库根目录同时提供 [AGENTS.md](../AGENTS.md)、[CLAUDE.md](../CLAUDE.md) 与 [SKILL.md](../SKILL.md)，主流 AI 编程工具打开仓库就会自动遵守规则。
3. **网页大模型即贴即用**：非编程 Agent 用户可直接复制 [docs/PROMPT_FOR_ANY_MODEL.md](PROMPT_FOR_ANY_MODEL.md) 给 ChatGPT / DeepSeek / Claude / Kimi 生成 JSON。
4. **机器双保险门禁**：`validate.py`（语义与字数预算校验）+ `qa.mjs`（无头浏览器着墨像素校验）+ `contact_sheet.py`（自动拼图终审），任何模型生成的超长词或错位都会被立刻拦下并给出精确修改提示。

---

## 四、仓库长期维护 SOP

| 维护场景 | 标准做法 | 禁止事项 |
| :--- | :--- | :--- |
| **新增一条新视频** | 只在 `studio/content/` 新增 `<slug>.json`，跑 `validate.py` → `compose_v3.py` → 看 `*_sheet.png` | 不要复制一份 `shots/*.html` 魔改文案 |
| **新增一种 V3 模板** | ① 按 `studio/SKILL.md` 写 `shots/v3_<new>.html`；② 登记进 `engine/registry.json` 与 `schema/v3_film.schema.json`；③ 在 `validate.py` 补字数预算；④ 加 `scenes/v3_<new>__*.json` 并跑通 `--qa` 与 `gallery.py` | 禁止使用 `overflow: hidden` 裁切文字动画（改用 `clip-path`）；禁止 `Math.random()`；禁止 `fromTo` 忘加 `immediateRender: false` |
| **修改已有模板/引擎** | 本地跑全量验证，提交后由 GitHub Actions `ci.yml` 自动在无头 Chromium 跑回归质检 | 禁止把 `studio/build/`、`studio/out/`、`node_modules/` 或个人绝对路径提交进仓库 |
| **更新在线画廊** | 修改模板或 `scenes/` 后务必执行 `python studio/engine/gallery.py` 再提交，push 后 `pages.yml` 自动更新 GitHub Pages | 避免把几十 MB 的临时中间 MP4 提交到 `showcase/`（`showcase/` 仅保留 1~2 条代表性精品） |
