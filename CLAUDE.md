# CLAUDE.md — Claude Code 工作指令

本项目的完整技能流程与跨模型制片规范定义在 [SKILL.md](SKILL.md) 与 [AGENTS.md](AGENTS.md)。

当用户输入想做的视频内容时，严格遵循以下 5 步闭环：
1. **体检依赖**：首次运行 `python studio/engine/doctor.py`（若缺依赖则加 `--install` 自动补齐）。
2. **推荐并选模板**：根据用户内容，从 `studio/engine/brik_v3_recipes.json`（9 套配方）与 `studio/engine/registry.json`（88 类模板）给出 2–3 套风格/模板方案让用户确认（若用户已指定模板则直接进入下一步）。
3. **写确定性剧本**：核对 `studio/scenes/<shot>__*.json` 槽位与 `studio/schema/v3_film.schema.json`，编写 `studio/content/<slug>.json`（不要手写一次性 HTML）。
4. **校验并渲染**：在 `studio/` 目录下执行 `python engine/validate.py content/<slug>.json` 与 `python engine/compose_v3.py content/<slug>.json`。
5. **视觉终审交付**：打开检查 `studio/out/compose_<slug>_sheet.png`，确认零排版瑕疵后再将 `studio/out/compose_<slug>.mp4` 交付用户。
