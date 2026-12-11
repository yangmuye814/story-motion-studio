# AGENTS.md — 通用 AI Agent 制作规范（Codex / Cursor / Antigravity / Windsurf / OpenAI Agents）

本仓库是确定性中文代码动效视频引擎。**无论由哪个模型驱动，都必须严格按以下契约执行，确保视觉质量 100% 稳定可复刻。**

## 1. 铁律（禁止偏离）

1. **严禁临场手写一次性 HTML 做正片**：所有新视频一律通过编写 `studio/content/<slug>.json` 调用已质检的 V3 模板，通过 `compose_v3.py` 产出。
2. **先体检、再校验、再渲染、必看总览图**：
   ```bash
   python studio/engine/doctor.py                             # 1. 环境确认（缺依赖加 --install）
   cd studio
   python engine/validate.py content/<slug>.json              # 2. 剧本结构、字数与红线校验
   python engine/compose_v3.py content/<slug>.json            # 3. 逐镜 QA + 渲染 + Foley 配乐 + 8 帧拼图
   ```
3. **闭环视觉自检**：`compose_v3.py` 会自动输出 `studio/out/compose_<slug>_sheet.png`。交付前**必须读取该拼图检查**：
   - 有无孤字换行（尤其是 `v3_compare` 左右大字、标题末字）
   - 有无文字压住 3D 主体或图表曲线
   - 相邻镜头底色是否具备撞色节奏
   发现瑕疵只需微调 JSON 文案并重跑 `compose_v3.py`，直到拼图完全干净。

## 2. 风格与文案硬规范

- 默认中文屏幕讲解、**无旁白配音**、16:9（`1920×1080`）、`30fps`。
- **所有画面文案严禁末尾句号（`。`）**。
- **五色撞色节奏（BUCK × Google Editorial Bright）**：
  - 暖云白 `#f8f9fa`（开场 `v3_hook` / 3D `v3_blender` / 对比 `v3_compare` / 落版 `v3_finale`）
  - Google 红 `#ea4335`（痛点淘汰 `v3_cull`）
  - Google 黄 `#fbbc04`（巨型数字爆点 `v3_metric`）
  - Google 蓝 `#1a73e8`（三步流程 `v3_steps` / 容量挤压 `v3_squeeze`）
  - Google 绿 `#34a853`（规模定律与趋势图 `v3_chart`）
  - 尽量避免连续 3 镜使用同一底色；`compose_v3.py` 会自动把下一镜底色注入当前镜的 `outWipe` 实现无缝铺屏转场。
- **字数预算（严格遵守，已写入 `validate.py`）**：
  - `v3_compare.left.big` / `right.big`：≤ 5.5 视觉字（如 `~85%`、`12 秒`、`换屋失效`）
  - `v3_hook.title` 总长 ≤ 14 字；`v3_blender` 左上标题 ≤ 14 字
  - `v3_cull.items` 3–4 条，每条 ≤ 24 字，恰好 1 条 `keep: true`
  - `v3_steps.steps` 恰好 3 步，标题 ≤ 10 字

## 3. 架构文档入口

- 完整 7 阶段数据流与跨机复刻指南：[docs/DATAFLOW.md](docs/DATAFLOW.md)
- Blender 5.3 明快棚拍 3D 规范卡：[docs/BLENDER_STUDIO_GUIDE.md](docs/BLENDER_STUDIO_GUIDE.md)
- 给任意网页大模型使用的单次提示词：[docs/PROMPT_FOR_ANY_MODEL.md](docs/PROMPT_FOR_ANY_MODEL.md)
- 剧本 JSON Schema：[studio/schema/v3_film.schema.json](studio/schema/v3_film.schema.json)
- 完整模板登记表：[studio/engine/registry.json](studio/engine/registry.json)
