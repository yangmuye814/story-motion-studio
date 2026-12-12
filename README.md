# story-motion-studio · 积木物理 V3（Brik V3）确定性视频工坊

**本仓库主推引擎：「积木物理 V3」（Brik V3）**——46 类明快几何物理与快闪发布模板 + 6 套高热度几何物理转场 + 9 套全题材自由组合配方，像拼乐高一样按视频功能自由组合，写一份 JSON 剧本即可自动完成 **参数化装配 → 8 帧视觉硬质检 → 无缝几何转场 → 物理 Foley 配乐 → 1080p 30fps MP4 成片**。
同一份输入重复运行，逐帧完全一致，零抖动、零裁切、不靠临场手调。

- **在线交互画廊 & V3 自由组合编排台（133 个实时实例，默认首屏展示主推「积木物理 V3」52 项）**：[打开在线画廊](https://yangmuye814.github.io/story-motion-studio/)
- **示范成片下载/观看**：[《南京大学 ISCL 团队 21.4s 快闪发布短片》](showcase/compose_v3_iscl_launch.mp4) · [《$\pi_{0.5}$ 开放世界泛化》40.4s 论文精读](showcase/compose_v3_pi05.mp4)
- **任意大模型零门槛出片**：[通用提示词模板](docs/PROMPT_FOR_ANY_MODEL.md) · [AGENTS.md](AGENTS.md) · [CLAUDE.md](CLAUDE.md) · [SKILL.md](SKILL.md)
- **积木物理 V3 模块清单与 9 大题材配方**：[brik_v3_module.json](studio/engine/brik_v3_module.json) · [brik_v3_recipes.json](studio/engine/brik_v3_recipes.json) · [docs/DATAFLOW.md](docs/DATAFLOW.md)

### 主推模块：积木物理 V3（46 内容积木 × 6 几何转场 × 自由组合）

| 叙事功能 | 积木物理 V3 原生模板（均可自由混搭、无限组合） |
| :--- | :--- |
| **开场与观点（11）** | `v3_slash_title`（光束切字竖幕）、`v3_sky_collage`（蓝天云层拼贴）、`v3_avatar_sweep`（徽标瀑布落版）、`v3_hook`（几何开场）、`v3_question`（悬念发问）、`v3_myth`（误区打破）、`v3_spotlight`（术语精讲）、`v3_dialogue`（双人问答）、`v3_cards`（三大支柱弹牌）、`v3_quote`（金句反转）、`v3_finale`（包豪斯落版） |
| **数据与指标（10）** | `v3_odometer`（四列大数滚轮）、`v3_metric`（大数字爆点）、`v3_counter`（三联翻牌）、`v3_chart`（柱图生长）、`v3_donut`（占比环图）、`v3_squeeze`（上限压缩）、`v3_progress`（四维进度条）、`v3_delta`（跃升箭矢）、`v3_heatmap`（4×4 热力矩阵）、`v3_sparkcards`（四联趋势墙） |
| **对比与筛选（7）** | `v3_compare`（撞色对比）、`v3_cull`（逐条消去）、`v3_switch`（物理开关翻转）、`v3_vs`（三回合 PK）、`v3_spectrum`（光谱定位）、`v3_before_after`（滑杆前后对比）、`v3_pros_cons`（红绿优势局限） |
| **流程与演进（7）** | `v3_steps`（三步接力）、`v3_timeline`（弹珠时间轴）、`v3_checklist`（清单打钩）、`v3_loop`（三步闭环）、`v3_relay`（四阶弹跳接力）、`v3_roadmap`（S 形弯道路线图）、`v3_fork`（一分三路由分流） |
| **架构与机理（11）** | `v3_pill_wall`（斜角胶囊矩阵）、`v3_ui_bento`（四角微交互 UI）、`v3_bento`（四格亮点）、`v3_code`（代码聚光）、`v3_equation`（积木组合公式）、`v3_layers`（四层积木叠塔）、`v3_hub`（中心放射生态）、`v3_pyramid`（四层金字塔）、`v3_blueprint`（输入引擎输出蓝图）、`v3_three`（零 Blender 实时 Three.js 3D：机械臂/四层架构） |
| **6 套几何转场（`outWipeType`）** | `pill`（超级胶囊横扫）、`blinds`（四色百叶斜切）、`blocks`（积木矩阵翻面）、`split`（双开舞台推门）、`star`（星芒花瓣绽放）、`iris`（三环弹性圆球）— `compose_v3.py` 自动按镜轮换 |

> 除主推「积木物理 V3（52 项）」外，画廊同时内置 **12 套 Blender 5.3 棚拍 3D 场景**与 **69 套多风格/图表/UI/V2 通用模板**（共 133 项），可在画廊顶栏一键按模块或功能切换，并直接用「V3 自由组合编排台」导出可执行剧本 JSON。

---

## 视觉效果一览

### 1. 爆款快闪发布风（复刻 Venmo 级高节奏蓝白电光黄 · 6 镜配方 `fast_launch`）

> 实战样例：南京大学智能感知与通信实验室（ISCL）软硬协同高性能 AI 算法团队 21.4s 快闪发布短片（`studio/content/v3_iscl_launch.json` → `showcase/compose_v3_iscl_launch.mp4`）。

![ISCL 算法团队 6 镜快闪发布短片总览](showcase/v3_iscl_launch_sheet.png)

### 2. 学术科普与论文精读风（BUCK × Google 明快几何物理风 · V3）

> 实战样例：Physical Intelligence 论文《$\pi_{0.5}$: Open-World Generalization》八镜无缝连贯可视化（暖云白 / Google 红 / 黄 / 蓝 / 绿五色世界 + 几何铺屏转场 + 36 处物理 Foley 音效）。

![π0.5 八镜无缝连贯成片总览](showcase/pi05_8beat_sheet.png)

### Blender 5.3 明快棚拍 3D 机械臂特效（内置预烘焙帧，不装 Blender 也能直接出片）

![Blender 5.3 明快棚拍 3D 机械臂特写](showcase/pi05_blender_3d.png)

---

## 30 秒在新电脑直接上手（Windows / macOS / Linux）

### 1. 一键安装依赖与环境体检

需要 **Python 3.10+**、**Node.js 18+** 与本地 **Chrome / Edge**（`ffmpeg` 会随 `requirements.txt` 中的 `imageio-ffmpeg` 自动补齐，无需手动配环境变量）：

```bash
git clone https://github.com/yangmuye814/story-motion-studio.git
cd story-motion-studio
python studio/engine/doctor.py --install   # 自动安装 Python + Node 依赖并做全项体检
```

### 2. 打开本地实时混音画廊

在浏览器中预览全部 **133 个实例**（默认主推「积木物理 V3」52 项，支持 9 套题材配方自由组合并导出 JSON）：

```bash
cd studio
python engine/gallery.py
python -m http.server 8341 --bind 127.0.0.1
# 浏览器打开 http://127.0.0.1:8341/gallery/index.html
```

### 3. 一键复刻或生成自己的多镜无缝 V3 正式成片

```bash
cd studio
python engine/validate.py content/v3_pi05.json           # 1. 严格校验结构、字数与红线
python engine/compose_v3.py content/v3_pi05.json --dry   # 2. 预览编排、转场色与音效计划
python engine/compose_v3.py content/v3_pi05.json         # 3. 逐镜 QA + 渲染 + Foley 配乐 + 自动抽帧拼图
# 产出：
#   studio/out/compose_v3_pi05.mp4       （1080p 30fps 成片）
#   studio/out/compose_v3_pi05_sheet.png （每镜高光拼图，用于人或 AI 闭环终审）
```

### 4. 用任意其他大模型出同款高品质视频

- **本地代码 Agent（Claude Code / Codex / Cursor / Antigravity / Windsurf）**：直接打开本仓库即可自动读取 [AGENTS.md](AGENTS.md) / [CLAUDE.md](CLAUDE.md) / [SKILL.md](SKILL.md)，严格走「写 JSON → `validate.py` → `compose_v3.py` → 看 `*_sheet.png`」闭环。
- **网页版大模型（ChatGPT / DeepSeek / Claude / Gemini / Kimi）**：复制 [docs/PROMPT_FOR_ANY_MODEL.md](docs/PROMPT_FOR_ANY_MODEL.md) 连同你的资料发给模型，把输出的 JSON 存为 `studio/content/my_topic.json`，跑 `compose_v3.py` 即可得到完全同水准的成片。

### 5. 单镜调试与硬质检

```bash
cd studio
python engine/build.py --list                            # 查看全部 20 类模板
python engine/build.py scenes/v3_chart__scaling.json --qa
python engine/build.py scenes/v3_chart__scaling.json --render
```

---

## 完整模板矩阵（29 类 QA 全过模板 · 四大视觉流派）

### 一、多风格大师库（3 大全新流派 × 配套 Blender 3D）

| 视觉流派 | HTML/GSAP 模板 | 配套 Blender 3D 资产（预烘焙 150 帧） | 适用场景 |
| :--- | :--- | :--- | :--- |
| **瑞士编辑报纸风** | `v3_swiss`（象牙暖纸 + 墨黑粗线 + 朱砂红双栏） | `b3d_swiss_geo`（石膏/胡桃木/朱砂红/黄铜动态平衡杠杆，`hudStyle: "warm"`） | 深度科普、财经复盘、论文精读、杂志评论 |
| **苹果暗夜钛金风** | `v3_keynote`（石墨黑 + 金属渐变大字 + 暗玻璃卡） | `b3d_titanium_chip`（锋利轮廓光 + 拉丝钛金芯片 + 微扫描光，`hudStyle: "dark"`） | 旗舰模型发布、芯片硬件算力、基准突破 |
| **Linear 极光丝绸风** | `v3_linear`（冷灰白漫反射极光 + 浮层工作流板） | `b3d_silk_prism`（靛蓝流体三叶结 + 湖青玻璃环 + 兰紫珠链，`hudStyle: "silk"`） | AI Agent 流水线、SaaS 产品、开发者工具 |

### 二、谷歌明快几何物理风 V3（15 类 · 推荐主力）

| 模板 | 默认世界色 | 视觉机制与适用场景 |
| :--- | :--- | :--- |
| `v3_hook` | 暖云白 `#f8f9fa` | 4 枚 Google 几何角色落弹挤压 + 遮罩大字开场，末尾聚合成圆球铺满全屏转场 |
| `v3_cull` | Google 红 `#ea4335` | 4 条卡片滑入，鲜红粗线逐条划掉淘汰项，唯一正解绿框弹升 |
| `v3_quote` ★ | Google 绿 `#34a853` | 巨型包豪斯引号砸落 + 双行观点反转大字 + 荧光高光胶囊与出处徽章 |
| `v3_timeline` ★ | 暖云白 `#f8f9fa` | 发光弹珠沿粗轨道依次点亮 3–4 个四色里程碑节点，上下错峰弹出版本卡片 |
| `v3_donut` ★ | 暖云白 `#f8f9fa` | 左侧厚实四色分段圆环动态扫出 + 中央巨数滚动 + 右侧占比图例卡 |
| `v3_metric` | Google 黄 `#fbbc04` | 巨型数字弹性计数爆点 + 礼花炸开 + 底部 3 枚解释胶囊 |
| `v3_steps` | Google 蓝 `#1a73e8` | 三张圆角大白卡依次弹性弹出，粗箭头接力串联系统架构/三阶段流程 |
| `v3_bento` ★ | Google 蓝 `#1a73e8` | 4 格大圆角 Bento 亮点网格（含炭黑金字主卡）四向弹性挤入 + 动态图标与 KPI |
| `v3_code` ★ | 深炭黑 `#202124` | 极净代码窗逐行浮现核心算法/伪代码，Google 黄聚光条锁行 + 右侧大白解释卡 |
| `v3_three` ★ | 棚拍白 `#eef2f6` | **零 Blender 依赖 Three.js 实时 3D**：内置 `robot`（机械臂流轨迹）/ `layers`（四层立体炸开）/ `orbit`（多节点三维轨道），纯 JSON 即可跨电脑实时出 3D |
| `v3_blender` | 棚拍白 `#f8f9fa` | 帧级同步 Blender 5.3 明快棚拍 3D 序列帧 + 编辑风大字与右侧标注卡（规范见 [docs/BLENDER_STUDIO_GUIDE.md](docs/BLENDER_STUDIO_GUIDE.md)） |
| `v3_chart` | Google 绿 `#34a853` | 圆润柱图弹性生长 + 平滑趋势线 + 红色参考上限虚线 |
| `v3_squeeze` | Google 蓝 `#1a73e8` | 超限胶囊块蓄力后弹簧压缩精确贴合 `100%` 虚线框 + 绿勾撒花 |
| `v3_compare` | 暖云白 `#f8f9fa` | 双大块正反撞色对比 + 中央 Google 黄差值徽章 + 底部黄底高光落锤 |
| `v3_finale` | 暖云白 `#f8f9fa` | 包豪斯四象限几何旋入 + 主结论大字与特性标签定格收尾 |

### 二、精细二维 & 立体动态模板 V2（11 类 · 支持 4 轴自由混搭）

| 类别 | 模板 | 说明 |
| :--- | :--- | :--- |
| 产品与立体演示 | `showcase`、`exploded`、`isometric`、`branch`、`morph` | 3D 玻璃分层炸开、2.5D 等距流程、脉冲决策树、几何形变演进、发布会大卡 |
| 经典图解与数据 | `budget`、`pipe`、`card`、`cull`、`compare`、`statement` | 预算挤压、递减管道、原文拆卡、列表筛选、同构对比、全屏观点 |

所有 V2 模板与部分 V3 参数支持 **4 轴自由组合**：
- **动效手感（`runtime/motion.js`）**：`spring`（弹性活力） / `kinetic`（高能卡点） / `playful`（轻快弹跳） / `editorial`（克制编辑）
- **视觉特效芯片（`runtime/fx-pack.css`）**：`aurora` / `glass` / `grid` / `particles` / `sweep` / `impact`
- **双色皮肤（`themes/`）**：`paper-violet`（谷歌浅色） / `dark-2d`（谷歌深色）

---

## 核心工程特性

1. **零抖动确定性渲染**：所有动画注册到暂停的 `window.__timelines`，由无头 Chrome 通过 `render_cdp.mjs` 按精确时刻 `tl.time(t)` 逐帧截屏，全链路 GPU `transform` 驱动，彻底消除微抖动。
2. **出片前自动硬质检（`engine/qa.mjs`）**：自动在 8 个关键时刻采样检测文字着墨边界，拦截出画、裁切、文字重叠、字幕区冲突与空白页。
3. **物理 Foley 音效引擎（`engine/score_v3.py`）**：纯 NumPy 确定性合成 112 BPM 暖木琴律动 + 6 种物理 Foley 音效（`boing` / `pop` / `strike` / `ding` / `whoosh` / `tick`），自动与每镜关键动作和几何转场精准卡点。
4. **不装 Blender 也能跨电脑自由出 3D**：除了内置 150 帧预烘焙机械臂序列帧（`v3_blender`）外，还内置纯浏览器 WebGL 模板 `v3_three`（`robot` / `layers` / `orbit` 三套棚拍 3D 预设，改 JSON 即可换物体、换配色、实时渲染）；如需用 Blender 定制全新 3D 模型，遵循 [docs/BLENDER_STUDIO_GUIDE.md](docs/BLENDER_STUDIO_GUIDE.md)。

---

## 仓库目录

```text
story-motion-studio/
├── README.md                  # 项目总览与 30 秒跨机上手指南
├── AGENTS.md / CLAUDE.md      # 跨模型统一制片铁律（Codex / Cursor / Claude Code / Antigravity）
├── SKILL.md                   # AI Agent 顶层技能说明
├── requirements.txt           # Python 依赖（numpy + imageio-ffmpeg）
├── NOTICE.md                  # 第三方字体与运行时归属说明
├── index.html                 # GitHub Pages 入口（直达交互画廊）
├── docs/
│   ├── DATAFLOW.md            # 7 阶段完整确定性数据流、跨机复刻与维护 SOP
│   └── PROMPT_FOR_ANY_MODEL.md # 给任意网页大模型即贴即用的单次制片提示词
├── showcase/                  # 示范预览图与 π0.5 完整成片 MP4
└── studio/                    # 确定性代码动效核心引擎
    ├── SKILL.md               # 引擎规范与开发细则
    ├── schema/                # v3_film.schema.json 严格剧本契约
    ├── engine/                # doctor / validate / build / compose_v3 / contact_sheet / gallery / qa / score_v3 / blender_pi05
    ├── shots/                 # 20 个参数化 HTML 模板（9 V3 + 11 V2）
    ├── scenes/                # 25 个开箱即用单镜 JSON 实例
    ├── content/               # 完整多镜剧本（含 v3_pi05.json / v3_showcase.json）
    ├── themes/                # 谷歌浅色与深色令牌
    ├── runtime/               # GSAP、motion.js、fx-pack.css、NotoSansSC-VF.ttf 与跨平台 CDP 渲染器
    ├── assets/pi05_3d/        # 预烘焙 150 帧 Blender 5.3 明快棚拍 3D 序列帧
    ├── gallery/               # 静态交互画廊（可直接本地或 GitHub Pages 访问）
    └── references/            # 模板扩展、质检标准与路由规则
```
