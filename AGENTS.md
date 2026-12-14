# AGENTS.md — 通用 AI Agent 制作规范（Codex / Cursor / Antigravity / Windsurf / OpenCode）

本仓库是完全自包含的确定性中文代码动效视频引擎与 Agent 技能。**无论由哪个模型驱动，都必须严格按以下「三门禁 · 制作人共创闭环」执行，确保输出质量稳健、前后画风统一、越打磨越精致。**

## 1. 三门禁标准工作流

1. **先静默体检**：进入本仓库或技能目录后先跑 `python studio/engine/doctor.py`；首次缺依赖（`numpy` / `imageio-ffmpeg` / `puppeteer-core`）时自动执行 `python studio/engine/doctor.py --install`。
2. **门禁 1 · 创意对齐与分镜签字（先对方向再动工）**：
   - 解析用户资料（若有参考视频/网站/图片，先实测原画关键帧与配色/密度特征，禁止盲猜）。
   - 结合 `studio/engine/brik_v3_recipes.json` 与 `studio/engine/registry.json` 给出 **2–3 套有真实差异的模板方案**（锁定单一画风族 + 逐镜分镜草表），由制作人确认或增删后再开写剧本（仅当用户明确要求“直接一步出片”时可跳过等待确认）。
3. **严禁临场手写一次性 HTML 做正片**：所有新视频一律核对 `studio/scenes/<shot>__*.json` 槽位后编写 `studio/content/<slug>.json`，交由 `compose_v3.py` 产出。
4. **校验 → 渲染（支持单镜增量缓存与版本快照）**：
   ```bash
   cd studio
   python engine/validate.py content/<slug>.json                  # 1. 结构、字数与红线校验
   python engine/compose_v3.py content/<slug>.json --ver v1       # 2. 8帧QA + 增量渲染 + Foley配乐 + 三时刻审片图 + 自动审片单
   ```
5. **门禁 2 · 定性自我审片闭环（先过自己这关，0 FAIL 才交付）**：
   - 必须同时读取 `studio/out/compose_<slug>_review.md` 与 **`studio/out/compose_<slug>_audit.png`（每镜 `22% / 62% / 88%` 三时刻拼图）**，严格对照 [docs/REVIEW_RUBRIC.md](docs/REVIEW_RUBRIC.md) 六维定性标准打分（画风统一性、叙事弧与记忆点、反 PPT 味呼吸感、多时刻动态完整性、事实与中文排版精度、节奏与卡点）。
   - 若存在任意 `FAIL`，**必须先自主修正 JSON 并重跑 `compose_v3.py`**（最多自动 2 轮），直到 0 `FAIL`。
6. **门禁 3 · 制作人多轮交互打磨（`v1 → v2 → v3 → 定稿`）**：
   - 呈递 MP4 / 接触表 + 简明 6 维自审结论 + **1–2 处主观取舍建议**给制作人；
   - 根据制作人反馈只改对应镜头 JSON，运行 `python engine/compose_v3.py content/<slug>.json --ver v2`（SHA-256 增量缓存自动跳过未改动镜头），复核新版 `*_audit.png` 后继续确认，直到制作人明确拍板定稿。

## 2. 风格与文案硬规范

- 默认中文屏幕讲解、**无旁白配音**、16:9（`1920×1080`）、`30fps`。
- **所有画面文案严禁末尾中文句号（`。`）**。
- **画风统一**：全片锁定单一核心家族（`brik-v3` / `fast-launch` / `editorial-swiss` / `dark-keynote` / `silk-linear`，仅可兼容混入同调 `studio-3d`）；`fast-launch` 快闪直切统一设置 `"autoWipe": false`。
- **字数预算（已写入 `validate.py` 与 `review_v3.py`）**：
  - `v3_compare.left.big` / `right.big`：≤ 5.5 视觉字
  - `v3_hook.title` / `v3_blender` 左上标题：≤ 14 字
  - `v3_cull.items`：3–4 条，每条 ≤ 24 字，恰好 1 条 `keep: true`
  - `v3_steps.steps`：恰好 3 步，标题 ≤ 10 字
  - 单镜总可读文字建议 ≤ 75–80 视觉字，防 PPT 文字墙。

## 3. 完整资产与文档入口

- 交互式 Agent 技能说明：[SKILL.md](SKILL.md)
- 成片定性审片六维标准与自修指南：[docs/REVIEW_RUBRIC.md](docs/REVIEW_RUBRIC.md)
- 一键安装与彻底卸载：[install.ps1](install.ps1) / [install.sh](install.sh) · [uninstall.ps1](uninstall.ps1) / [uninstall.sh](uninstall.sh)
- 7 阶段数据流与跨机复刻：[docs/DATAFLOW.md](docs/DATAFLOW.md)
- Blender 5.3 明快棚拍 3D 规范：[docs/BLENDER_STUDIO_GUIDE.md](docs/BLENDER_STUDIO_GUIDE.md)
- 网页大模型单次制片提示词：[docs/PROMPT_FOR_ANY_MODEL.md](docs/PROMPT_FOR_ANY_MODEL.md)
- 剧本 Schema 与模板表：[studio/schema/v3_film.schema.json](studio/schema/v3_film.schema.json) · [studio/engine/registry.json](studio/engine/registry.json)
