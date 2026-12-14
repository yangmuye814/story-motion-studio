---
name: story-motion-studio
description: 一键安装即用的确定性 AI 视频制作技能：输入任意主题、文章、论文或网页内容，自动推荐并自由组合适合的模板（主推「积木物理 V3」46 类明快几何物理与快闪模板 + 6 套几何转场 + 9 套题材配方 + 12 套免装 Blender 预烘焙 3D + 69 套多风格与专业图表模板，共 133 实例），自动完成剧本编写、8 帧无头浏览器硬质检、1080p30 渲染与物理 Foley 配乐封装，逐帧确定一致。
---

# story-motion-studio · AI 代码动效视频制作技能

当用户调用本技能并输入想做的视频内容（主题、大纲、文章、论文、产品介绍或网页链接）时，严格按下面 **5 步闭环**执行，无需手写一次性 HTML，也无需 AE/PR，全链路离线确定性出片。

---

## 第一步：定位技能目录 & 静默体检补齐依赖

1. **确定技能根目录 `<SKILL_DIR>`**：即本 `SKILL.md` 所在目录（常见路径：`~/.agents/skills/story-motion-studio`、`~/.claude/skills/story-motion-studio`、`~/.codex/skills/story-motion-studio` 或当前打开的仓库根目录）。
2. **首次使用自动体检**：运行环境检测脚本：
   ```bash
   python "<SKILL_DIR>/studio/engine/doctor.py"
   ```
   若检测到缺少 `numpy`、`imageio-ffmpeg` 或 `puppeteer-core`，直接执行一次自动补齐：
   ```bash
   python "<SKILL_DIR>/studio/engine/doctor.py" --install
   ```
   > 所有依赖均自动装入 `<SKILL_DIR>/.venv/`（Python `numpy` + 内置 `ffmpeg`）与 `<SKILL_DIR>/studio/runtime/node_modules/`，所有缓存定向收拢在 `<SKILL_DIR>/.cache/`，**不污染全局环境**；仓库已自带中文字体、GSAP、Three.js 与 1,503 个离线 3D/摄影素材，无需装 Blender 或手配 ffmpeg。卸载时运行 `uninstall.ps1` / `uninstall.sh` 即可 0 残留全清。

---

## 第二步：解析用户内容 → 给出 2–3 套模板方案供用户选择（核心交互）

> 如果用户已经明确指定了风格和具体模板，可直接跳到第三步；否则**必须先给用户提供清晰、可挑选的模板方案**再开渲。

1. 读取并提炼用户输入的内容（若是网址/本地文件/论文，先抓取提炼关键数据、痛点、亮点与行动号召）。
2. 参考 `<SKILL_DIR>/studio/engine/brik_v3_recipes.json`（9 套成熟配方）与 `<SKILL_DIR>/studio/engine/registry.json`（88 类模板），向用户给出 **2–3 套具体成片方案**让用户选（也可由用户自由替换/增删其中任意镜头）：
   - **方案 A · 积木物理 V3 完整叙事版（默认主推 · 30–45s / 6–10 镜）**：BUCK × Google 明快几何物理撞色风格 + 6 套自动轮换几何转场 + 物理 Foley 配乐。按题材直接套用最匹配配方（论文精读 `paper` / 硬核科普 `explainer` / 产品发布 `launch` / 财经数据复盘 `data_report` / 方案选型 PK `review_pk` / 故事弧 `story_arc` / 系统架构 `tech_arch` / 团队招新 `team_intro`），列出每镜拟用模板与一句话内容。
   - **方案 B · 14 秒高能快闪发布版（`fast_launch` 6 镜配方）**：复刻 Venmo 级极简高节奏蓝白电光黄直切（`v3_slash_title` → `v3_odometer` → `v3_sky_collage` → `v3_pill_wall` → `v3_ui_bento` → `v3_avatar_sweep`，`autoWipe: false`），适合产品宣发、团队招新与社媒短视频，支持替换 `skyImg` / `leftImg` / `rightImg` 为用户自有实拍图。
   - **方案 C · 3D 视觉升级 / 大师多风格版**：在叙事中段加入零 Blender 实时 3D（`v3_three`：`robot` / `layers` / `orbit`）或 12 套预烘焙棚拍 3D（`v3_blender`，如 `b3d_chips` 芯片炸开、`pi05_3d` 机械臂、`b3d_towers` 五阶柱塔、`b3d_orbit_globe` 玻璃地球等），或整片切为瑞士编辑报纸风 `v3_swiss` / 暗夜钛金风 `v3_keynote` / Linear 极光丝绸风 `v3_linear`。
3. **可选可视化挑模板**：若用户想先预览再决定，可提示在线画廊 `https://yangmuye814.github.io/story-motion-studio/`，或直接帮用户起本地交互画廊（133 个可播模板 + V3 自由组合编排台）：
   ```bash
   cd "<SKILL_DIR>/studio"
   python -m http.server 8341 --bind 127.0.0.1
   # 打开 http://127.0.0.1:8341/gallery/index.html
   ```

---

## 第三步：核对模板槽位 → 编写确定性剧本 JSON

1. **严禁凭记忆瞎猜字段名**：写剧本前，先读取所选每个模板对应的 `<SKILL_DIR>/studio/scenes/<shot>__*.json` 示例文件以及 `<SKILL_DIR>/studio/schema/v3_film.schema.json`，确认精确槽位名和字数预算。
2. 将剧本写入 `<SKILL_DIR>/studio/content/<slug>.json`。
3. 编写红线（已写入 `validate.py`）：
   - 默认中文屏幕讲解、**无旁白配音**、16:9（`1920×1080`）、`30fps`。
   - **所有画面文字严禁加末尾中文句号（`。`）**。
   - 善用相邻镜头撞色（如暖云白 `#f8f9fa` / Google 蓝 `#1a73e8` / 黄 `#fbbc04` / 红 `#ea4335` / 绿 `#34a853` / 碳黑 `#202124`），避免连续同色。
   - 节奏控制：快节奏用 `"motion": "kinetic"`（每镜 `3.2–4.2s`，`fast_launch` 可压至 `1.9–2.8s` + `"autoWipe": false`）；讲解节奏用 `"motion": "spring"`（每镜 `4.5–5.5s`）。

---

## 第四步：前置校验 → 8 帧硬质检 → 渲染与 Foley 配乐

在 `<SKILL_DIR>/studio` 目录下执行：

```bash
python engine/validate.py content/<slug>.json
python engine/compose_v3.py content/<slug>.json --dry   # 可选：先看时长、转场色与音效计划
python engine/compose_v3.py content/<slug>.json         # 逐镜 8 帧 QA → 1080p30 渲染 → Foley 配乐 → MP4 + 拼图
```

- 若 `validate.py` 或 `qa.mjs` 报错（文字超长折行、压叠、裁切、末尾句号），**只改 `content/<slug>.json` 文案或字数后重跑**，绝不跳过质检。

---

## 第五步：视觉终审拼图 → 交付成片到用户工作区

1. `compose_v3.py` 会自动生成 `<SKILL_DIR>/studio/out/compose_<slug>_sheet.png`。**交付前必须用图像读取工具打开检查**：确认零孤字折行、零文字压叠、零遮挡 3D 主体、视觉风格前后统一。
2. 将最终成品 `<SKILL_DIR>/studio/out/compose_<slug>.mp4`（以及剧本 `<slug>.json`）复制到用户当前工作目录方便直接播放，并告知用户：**只需修改 JSON 文案再跑 `compose_v3.py`，30 秒即可无损重出新版**。

---

## 附：完整模板能力速查（共 88 类引擎 / 133 个场景预设）

### 1. 主推「积木物理 V3」（Brik V3 · 46 内容积木 + 6 几何转场 + 9 套题材配方）
- **开场与观点（11）**：`v3_slash_title`（光束切字竖幕）、`v3_sky_collage`（写实云层拼贴）、`v3_avatar_sweep`（徽标链扫屏落版）、`v3_hook`（几何弹跳开场）、`v3_question`（悬念发问）、`v3_myth`（误区打破）、`v3_spotlight`（术语精讲）、`v3_dialogue`（双人问答）、`v3_cards`（三大支柱弹牌）、`v3_quote`（金句反转）、`v3_finale`（包豪斯落版）
- **数据与指标（10）**：`v3_odometer`（四列电光黄大数滚轮）、`v3_metric`（巨型大数字爆点）、`v3_counter`（三联翻牌）、`v3_chart`（柱图生长）、`v3_donut`（占比环图）、`v3_squeeze`（上限压缩）、`v3_progress`（四维进度条）、`v3_delta`（跃升箭矢）、`v3_heatmap`（4×4 热力矩阵）、`v3_sparkcards`（四联趋势墙）
- **对比与筛选（7）**：`v3_compare`（撞色双卡对比）、`v3_cull`（逐条划掉淘汰）、`v3_switch`（物理开关翻转）、`v3_vs`（三回合 PK）、`v3_spectrum`（光谱定位）、`v3_before_after`（滑杆前后对比）、`v3_pros_cons`（红绿优势局限）
- **流程与演进（7）**：`v3_steps`（三步接力）、`v3_timeline`（发光弹珠时间轴）、`v3_checklist`（清单逐项打钩）、`v3_loop`（三步闭环飞轮）、`v3_relay`（四阶弹跳接力）、`v3_roadmap`（S 形弯道路线图）、`v3_fork`（一分三路由分流）
- **架构与机理（11）**：`v3_pill_wall`（满屏蓝胶囊矩阵）、`v3_ui_bento`（四角极简微交互 UI）、`v3_bento`（四格亮点）、`v3_code`（代码聚光讲解）、`v3_equation`（积木组合公式）、`v3_layers`（四层积木叠塔）、`v3_hub`（中心放射生态）、`v3_pyramid`（四层金字塔）、`v3_blueprint`（输入引擎输出蓝图）、`v3_three`（零 Blender 实时 Three.js 3D：`robot` / `layers` / `orbit`）
- **6 套几何物理转场（`outWipeType`）**：`pill`、`blinds`、`blocks`、`split`、`star`、`iris`（默认自动按镜轮换；快闪直切可设 `"autoWipe": false`）。

### 2. Blender 5.3 棚拍 3D（12 套预烘焙免装 Blender 资产，`v3_blender`）
`b3d_chips`、`b3d_towers`、`b3d_hub`、`pi05_3d`、`b3d_swiss_geo`、`b3d_titanium_chip`、`b3d_silk_prism`、`b3d_scales`、`b3d_funnel`、`b3d_radar_ring`、`b3d_orbit_globe`、`b3d_monolith`（配套 `hudStyle`: `bright` / `warm` / `dark` / `silk`）。

### 3. 多风格大师库 & 专业全题材扩展（69 实例）
瑞士编辑风 `v3_swiss`、苹果暗夜钛金风 `v3_keynote`、Linear 极光丝绸风 `v3_linear`，以及折线 `v3_line` / 排行 `v3_rank` / 雷达 `v3_radar` / 仪表 `v3_gauge` / 瀑布 `v3_waterfall` / 四象限 `v3_matrix` / 规格表 `v3_table` / 韦恩 `v3_venn` / 梯度榜 `v3_tier` / 漏斗 `v3_funnel` / 对话 `v3_chat` / 终端 `v3_terminal` / 甘特 `v3_calendar` / 代码 Diff `v3_diff` / 公式 `v3_formula` / 浏览器 `v3_browser` / 手机 `v3_mobile` / 全球地图 `v3_map` 等，以及 11 类 V2 4 轴可混搭镜头（`compose.py`）。

### 4. 单镜调试命令
```bash
cd "<SKILL_DIR>/studio"
python engine/build.py --list
python engine/build.py scenes/v3_chart__scaling.json --qa
python engine/build.py scenes/v3_chart__scaling.json --render
```
