# AGENTS.md — 通用 AI Agent 制作规范（Codex / Cursor / Antigravity / Windsurf / OpenCode）

本仓库是完全自包含的确定性中文代码动效视频引擎与 Agent 技能。**无论由哪个模型驱动，都必须严格按以下契约执行，确保视觉质量 100% 稳定可复刻。**

## 1. 标准交互工作流（用户输入内容 → 选模板 → 出成片）

1. **先静默体检**：进入本仓库或技能目录后先跑 `python studio/engine/doctor.py`；首次缺依赖（`numpy` / `imageio-ffmpeg` / `puppeteer-core`）时自动执行 `python studio/engine/doctor.py --install`。
2. **先荐模板再开渲**：拿到用户输入的主题/文案/论文/网页后，结合 `studio/engine/brik_v3_recipes.json`（9 套配方）与 `studio/engine/registry.json`（88 类模板）给出 **2–3 套风格与模板组合**（如积木物理 V3 叙事版 / 14 秒 `fast_launch` 快闪版 / 含 3D 混剪版），由用户选定后再写剧本（用户已明确指定模板时直接执行）。
3. **严禁临场手写一次性 HTML 做正片**：所有新视频一律通过核对 `studio/scenes/<shot>__*.json` 槽位后编写 `studio/content/<slug>.json`，交由 `compose_v3.py` 产出。
4. **校验 → 质检 → 渲染 → 必看总览图**：
   ```bash
   cd studio
   python engine/validate.py content/<slug>.json              # 1. 结构、字数与红线校验
   python engine/compose_v3.py content/<slug>.json            # 2. 逐镜 8 帧 QA + 渲染 + Foley 配乐 + 接触表
   ```
5. **闭环视觉自检**：`compose_v3.py` 会自动输出 `studio/out/compose_<slug>_sheet.png`。交付前**必须读取该拼图检查**：
   - 有无孤字换行、文字压叠或边缘裁切
   - 相邻镜头底色是否具备撞色节奏、前后风格是否统一
   - 发现瑕疵只改 JSON 文案并重跑 `compose_v3.py`，直到拼图完全干净再交付 MP4。

## 2. 风格与文案硬规范

- 默认中文屏幕讲解、**无旁白配音**、16:9（`1920×1080`）、`30fps`。
- **所有画面文案严禁末尾中文句号（`。`）**。
- **主推「积木物理 V3」（46 内容积木 + 6 几何转场 + 9 配方）**：
  - 暖云白 `#f8f9fa`、Google 蓝 `#1a73e8`、Google 黄 `#fbbc04`、Google 红 `#ea4335`、Google 绿 `#34a853`、深炭黑 `#202124` 交替撞色；`compose_v3.py` 自动按镜轮换几何转场（快闪配方 `fast_launch` 可设 `"autoWipe": false` 走极简直切）。
- **字数预算（已写入 `validate.py`）**：
  - `v3_compare.left.big` / `right.big`：≤ 5.5 视觉字
  - `v3_hook.title` / `v3_blender` 左上标题：≤ 14 字
  - `v3_cull.items`：3–4 条，每条 ≤ 24 字，恰好 1 条 `keep: true`
  - `v3_steps.steps`：恰好 3 步，标题 ≤ 10 字

## 3. 完整资产与文档入口

- 交互式 Agent 技能说明：[SKILL.md](SKILL.md)
- 一键安装脚本：[install.ps1](install.ps1)（Windows） · [install.sh](install.sh)（macOS / Linux）
- 7 阶段数据流与跨机复刻：[docs/DATAFLOW.md](docs/DATAFLOW.md)
- Blender 5.3 明快棚拍 3D 规范：[docs/BLENDER_STUDIO_GUIDE.md](docs/BLENDER_STUDIO_GUIDE.md)
- 网页大模型单次制片提示词：[docs/PROMPT_FOR_ANY_MODEL.md](docs/PROMPT_FOR_ANY_MODEL.md)
- 剧本 Schema 与模板表：[studio/schema/v3_film.schema.json](studio/schema/v3_film.schema.json) · [studio/engine/registry.json](studio/engine/registry.json)
