---
name: story-motion-studio
description: 一键安装即用的确定性 AI 视频制作技能：输入任意主题、文章、论文、参考视频或网页内容，先由制作人选定模板与分镜方案，自动完成剧本编写、8 帧无头浏览器硬质检、1080p30 渲染（支持单镜 SHA-256 增量快渲）、物理 Foley 配乐，并在交付前执行「3 时刻审片图 + 六维定性自我审片闭环」与「多轮交互打磨（v1→v2→定稿）」，逐帧确定一致。
---

# story-motion-studio · 三门禁·制作人共创 AI 视频制作技能

当用户（制作人）调用本技能并输入想做的视频内容（主题、大纲、文章、论文、参考视频或网页链接）时，严格按 **「预检 → 门禁 1（创意与分镜签字）→ 制片 → 门禁 2（定性自我审片闭环）→ 门禁 3（制作人多轮交互打磨）」** 执行，绝不手写一次性 HTML，也绝不把未经自己审片过的半成品直接丢给制作人。

---

## 第零步：定位技能目录 & 静默体检补齐依赖

1. **确定技能根目录 `<SKILL_DIR>`**：即本 `SKILL.md` 所在目录（常见路径：`~/.agents/skills/story-motion-studio`、`~/.claude/skills/story-motion-studio`、`~/.codex/skills/story-motion-studio` 或当前打开的仓库根目录）。
2. **首次使用自动体检**：运行环境检测脚本：
   ```bash
   python "<SKILL_DIR>/studio/engine/doctor.py"
   ```
   若检测到缺少 `numpy`、`imageio-ffmpeg` 或 `puppeteer-core`，直接执行一次自动补齐：
   ```bash
   python "<SKILL_DIR>/studio/engine/doctor.py" --install
   ```
   > 所有依赖均自动装入 `<SKILL_DIR>/.venv/`（Python `numpy` + 内置 `ffmpeg`）与 `<SKILL_DIR>/studio/runtime/node_modules/`，所有缓存定向收拢在 `<SKILL_DIR>/.cache/`，**不污染全局环境**；卸载时运行 `uninstall.ps1` / `uninstall.sh` 即可 0 残留全清。

---

## 门禁 1：创意对齐与分镜签字（先对方向再动工）

> **快捷通道**：仅当制作人明确说明“不用确认分镜，直接一步出片”时，可跳过本门禁的等待确认步骤直接进入渲染，但仍必须执行后文的**门禁 2 自我审片**。

1. **实证读题与品味测绘（借鉴 `extract-taste` 原则）**：
   - 提炼用户输入资料中的关键数字、核心矛盾、代表案例与结论（禁止凭空编造数字或机构）。
   - 若制作人附带了**参考视频、网站或设计图**，必须先看实拍帧/页面结构，提炼其精确调性（底色体系、信息密度、转场节奏、记忆点形式），严禁不看原画靠脑补套模板。
2. **给出 2–3 套有真实差异的成片方案 + 逐镜分镜草表**：
   参考 `<SKILL_DIR>/studio/engine/brik_v3_recipes.json`（9 套配方）与 `<SKILL_DIR>/studio/engine/registry.json`（88 类模板），呈递清晰对比：
   - **方案 A · 积木物理 V3 完整叙事版（默认主推 · 30–45s / 6–10 镜）**：统一使用 BUCK × Google 明快几何物理撞色世界 + 6 套自动轮换几何转场 + 物理 Foley 配乐（匹配 `paper` / `explainer` / `launch` / `data_report` / `review_pk` / `story_arc` / `tech_arch` / `team_intro` 等配方）。
   - **方案 B · 14 秒高能快闪发布版（`fast_launch` 6 镜配方）**：极简高节奏蓝白电光黄直切（`v3_slash_title` → `v3_odometer` → `v3_sky_collage` → `v3_pill_wall` → `v3_ui_bento` → `v3_avatar_sweep`，顶层设 `"autoWipe": false`）。
   - **方案 C · 3D 视觉升级 / 大师单一流派版**：在中段接入零 Blender 实时 3D（`v3_three`：`robot` / `layers` / `orbit`）或 12 套预烘焙棚拍 3D（`v3_blender`），或整片锁定为瑞士编辑风 `v3_swiss` / 暗夜钛金风 `v3_keynote` / Linear 极光丝绸风 `v3_linear`。
   - 为推荐方案列出 **逐镜分镜草表**（镜序 | 模板 ID | 预计时长 | 拟放核心一句话/数字 | 底色），提示也可先去交互画廊（在线 `https://yangmuye814.github.io/story-motion-studio/` 或本地 `http.server 8341`）试播挑选。
3. **等待制作人拍板**：由制作人选定方案、调整镜序、删减/替换某个镜头或补充素材图后再动工写剧本。

---

## 制片阶段：核对槽位 → 编写剧本 → 校验渲染（`v1`）

1. **严禁凭记忆瞎猜字段名**：写剧本前，先读取所选模板对应的 `<SKILL_DIR>/studio/scenes/<shot>__*.json` 示例文件以及 `<SKILL_DIR>/studio/schema/v3_film.schema.json`，确认精确槽位名和字数预算。
2. 将剧本写入 `<SKILL_DIR>/studio/content/<slug>.json`，遵守红线：
   - **画风锁定单一家族**（不把 `fast-launch` 与 `brik-v3` 或卡通元素与写实摄影生硬混拼）。
   - 默认中文屏幕讲解、**无旁白配音**、16:9（`1920×1080`）、`30fps`、**所有画面文字严禁末尾中文句号（`。`）**。
   - 相邻镜头注意撞色交替（避免连续 3 镜相同底色）。
3. 在 `<SKILL_DIR>/studio` 执行校验与首轮出片（带版本号 `--ver v1`）：
   ```bash
   python engine/validate.py content/<slug>.json
   python engine/compose_v3.py content/<slug>.json --ver v1
   ```
   > 引擎会自动完成：逐镜 `qa.mjs` 8 帧硬质检 → 逐帧 1080p30 渲染（附 SHA-256 增量缓存）→ Foley 配乐封装 → 自动输出 `out/compose_<slug>_sheet.png`、**3 时刻审片图 `out/compose_<slug>_audit.png`** 与 **自动审片单 `out/compose_<slug>_review.md`**。

---

## 门禁 2：成片后定性自我审片闭环（先过自己这关）

> **铁律：绝不把未经看图自审的初版直接交给制作人。**

1. **双文件实证核验**：用工具同时读取：
   - `<SKILL_DIR>/studio/out/compose_<slug>_review.md`（查看 5 项机器一致性：画风统一性、撞色节奏、时长均衡、视觉字数密度、叙事弧 & QA）
   - `<SKILL_DIR>/studio/out/compose_<slug>_audit.png`（`3×N` 每镜 **22% 入场/首幕 · 62% 主体高光 · 88% 收尾/转场前** 实拍拼图）
2. **对照 `<SKILL_DIR>/docs/REVIEW_RUBRIC.md` 六维定性打分**：
   1. **画风前后统一性**（无串画风、无风格割裂、`fast-launch` 已设 `autoWipe: false`）
   2. **叙事弧与记忆点**（钩子开场 + 至少 1–2 个强视觉高潮 + 干净落版）
   3. **版面呼吸感与反 PPT 味**（单镜 ≤ 75 视觉字、留白干净、无文字墙）
   4. **多时刻动态完整性**（`audit.png` 三列无空白帧、无换词叠字残影、无转场穿帮）
   5. **事实忠实与中文排版精度**（数据与原文一致、零 `。`、零孤字折行、零压盖 3D/曲线）
   6. **节奏与视听卡点**（单镜时长张弛有度、撞色节奏爽快）
3. **自修重渲**：若任一维度判定为 **`FAIL`**（或 `review_v3.py` 报 `FAIL`），先**自主修正 `content/<slug>.json`** 并重跑 `python engine/compose_v3.py content/<slug>.json --ver v1`（未改动镜头自动命中 SHA-256 增量缓存秒过，最多自动自修 2 轮），直至 **0 `FAIL`** 且复核新版 `audit.png` 干净后再呈递制作人。

---

## 门禁 3：制作人多轮交互打磨循环（`v1 → v2 → v3 → 定稿`）

1. **呈递当前版本三件套**给制作人审阅：
   - ① **成片与预览图**：给出 MP4 路径与 `sheet.png` / `audit.png` 预览；
   - ② **简明六维自审结论 + 主动指出 1–2 个最值得制作人拍板的主观取舍点**（例如：“第 3 镜目前信息较满但准确，要精简成纯大字冲击还是保留细节？”“整体 36s 节奏偏稳，要不要改 `kinetic` 提速到 28s？”）；
   - ③ **清晰微调选项菜单**（改文案/换数字 · 调某镜快慢节奏 · 替换某个模板 · 改撞色/主色调 · 增删镜头）。
2. **多轮增量打磨（快如秒级）**：
   - 收到制作人的修改批注后，只改动受影响镜头的 JSON 字段，并递增版本号重渲：
     ```bash
     python engine/compose_v3.py content/<slug>.json --ver v2
     ```
   - `compose_v3.py` 会通过 SHA-256 自动跳过所有未修改镜头（`CACHE ...`），只重渲变动镜头、重新合音与拼图；
   - 再次读取新生成的核心 `*_audit.png` 确认未引入新瑕疵，向制作人简要汇报「本轮改了哪几镜、视觉上改善了什么」及 `v2` 文件。
3. **循环定稿交付**：重复上述迭代直到制作人明确确认满意定稿，随后将最终 MP4（`compose_<slug>.mp4`）与最终剧本 JSON 复制到制作人当前工作目录，并保留独立版本文件方便随时回退。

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

### 4. 单镜与审片快捷命令
```bash
cd "<SKILL_DIR>/studio"
python engine/build.py --list
python engine/review_v3.py content/<slug>.json
python engine/contact_sheet.py out/compose_<slug>.mp4 --durs 4.6,5.0,... --audit
python engine/compose_v3.py content/<slug>.json --ver v2     # 增量缓存重渲
python engine/compose_v3.py content/<slug>.json --no-cache   # 强制全量重渲
```
