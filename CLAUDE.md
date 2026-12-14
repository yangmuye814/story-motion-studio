# CLAUDE.md — Claude Code 工作指令

本项目的完整三门禁共创流程与跨模型制片规范定义在 [SKILL.md](SKILL.md)、[AGENTS.md](AGENTS.md) 与 [docs/REVIEW_RUBRIC.md](docs/REVIEW_RUBRIC.md)。

当用户输入想做的视频内容时，严格遵循以下闭环：
1. **体检依赖**：首次运行 `python studio/engine/doctor.py`（若缺依赖则加 `--install` 自动补齐到隔离 `.venv`）。
2. **门禁 1 · 选模板与定分镜**：根据用户内容（若有参考视频/网站先看实拍帧测绘调性），从 `studio/engine/brik_v3_recipes.json`（9 套配方）与 `studio/engine/registry.json`（88 类模板）给出 2–3 套统一画风的模板方案 + 分镜草表，由制作人确认后动工。
3. **写确定性剧本并出片**：核对 `studio/scenes/<shot>__*.json` 槽位与 `studio/schema/v3_film.schema.json`，编写 `studio/content/<slug>.json`，在 `studio/` 目录下执行：
   `python engine/validate.py content/<slug>.json`
   `python engine/compose_v3.py content/<slug>.json --ver v1`
4. **门禁 2 · 定性自我审片闭环**：同时打开阅读 `studio/out/compose_<slug>_review.md` 与 **`studio/out/compose_<slug>_audit.png`（每镜 22%/62%/88% 三时刻）**，对照 [docs/REVIEW_RUBRIC.md](docs/REVIEW_RUBRIC.md) 六维打分；存在任意 `FAIL` 必须先修改 JSON 重渲自修，0 `FAIL` 才呈递。
5. **门禁 3 · 制作人多轮交互打磨**：交付 `v1` 三件套并主动给出 1–2 个主观取舍点；按批注修改受影响镜头 JSON 后运行 `python engine/compose_v3.py content/<slug>.json --ver v2`（自动命中单镜 SHA-256 增量缓存秒级出新片），复核新版 `audit.png` 后循环打磨直至定稿。
