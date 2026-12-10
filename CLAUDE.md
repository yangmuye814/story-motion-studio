# CLAUDE.md — Claude Code 工作指令

本项目的完整跨模型制作契约与执行流程定义在 [AGENTS.md](AGENTS.md) 与 [SKILL.md](SKILL.md)。

在生成任何新视频时，请严格遵循以下 4 步闭环：
1. 参考 [studio/content/v3_pi05.json](studio/content/v3_pi05.json) 与 [studio/schema/v3_film.schema.json](studio/schema/v3_film.schema.json) 编写新剧本 `studio/content/<slug>.json`（不要手写新的临时 HTML）。
2. 在 `studio/` 目录运行 `python engine/validate.py content/<slug>.json`，修清所有 `[ERR]`。
3. 运行 `python engine/compose_v3.py content/<slug>.json` 自动完成逐镜 QA、渲染、物理 Foley 配乐与拼图生成。
4. 打开并检查 `studio/out/compose_<slug>_sheet.png`，确认零排版瑕疵后再交付 `studio/out/compose_<slug>.mp4`。
