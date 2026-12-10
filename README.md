# story-motion-studio · 确定性代码动效视频工坊（V3）

写一份结构化 JSON 剧本，自动完成 **参数化装配 → 视觉硬质检 → 无缝几何转场 → 物理 Foley 配乐 → 1080p 30fps MP4 成片**。
同一份输入重复运行，逐帧完全一致，零抖动、零裁切、不靠临场手调。

- **在线交互动效画廊（25 个实时可调预览）**：[打开在线画廊](https://yangmuye814.github.io/story-motion-studio/)
- **示范成片下载/观看**：[《$\pi_{0.5}$ 开放世界泛化》40.4s 完整成片](showcase/compose_v3_pi05.mp4)
- **AI Agent 技能入口**：[SKILL.md](SKILL.md) · [studio/SKILL.md](studio/SKILL.md)

---

## 视觉效果一览（BUCK × Google 明快几何物理风 · V3）

> 实战样例：Physical Intelligence 论文《$\pi_{0.5}$: Open-World Generalization》八镜无缝连贯可视化（暖云白 / Google 红 / 黄 / 蓝 / 绿五色世界 + 几何铺屏转场 + 36 处物理 Foley 音效）。

![π0.5 八镜无缝连贯成片总览](showcase/pi05_8beat_sheet.png)

### Blender 5.3 明快棚拍 3D 机械臂特效（内置预烘焙帧，不装 Blender 也能直接出片）

![Blender 5.3 明快棚拍 3D 机械臂特写](showcase/pi05_blender_3d.png)

---

## 30 秒上手

### 1. 环境准备（一次性）

需要 **Python 3.10+**、**Node.js 18+**、**ffmpeg** 与本地 **Chrome / Edge**（全自动定位，亦可用 `MG_CHROME` / `MG_FFMPEG` 指定）。

```bash
cd studio/runtime
npm install
```

### 2. 打开本地实时混音画廊

在浏览器中预览全部 **20 类模板 / 25 个实例**，实时切换「场景分类 × 动效手感 × 特效芯片 × 皮肤」：

```bash
cd studio
python engine/gallery.py
python -m http.server 8341 --bind 127.0.0.1
# 浏览器打开 http://127.0.0.1:8341/gallery/index.html
```

### 3. 一键编译多镜无缝 V3 正式成片

```bash
cd studio
python engine/compose_v3.py content/v3_pi05.json --dry   # 仅查看编排、底色转场与音效计划
python engine/compose_v3.py content/v3_pi05.json         # 全自动 QA + 渲染 + Foley 配乐 → out/compose_v3_pi05.mp4
```

### 4. 单镜调试与硬质检

```bash
cd studio
python engine/build.py --list                            # 查看全部 20 类模板
python engine/build.py scenes/v3_chart__scaling.json --qa
python engine/build.py scenes/v3_chart__scaling.json --render
```

---

## 完整模板矩阵（20 类 QA 全过模板）

### 一、谷歌明快几何物理风 V3（9 类 · 推荐主力）

| 模板 | 默认世界色 | 视觉机制与适用场景 |
| :--- | :--- | :--- |
| `v3_hook` | 暖云白 `#f8f9fa` | 4 枚 Google 几何角色落弹挤压 + 遮罩大字开场，末尾聚合成圆球铺满全屏转场 |
| `v3_cull` | Google 红 `#ea4335` | 4 条卡片滑入，鲜红粗线逐条划掉淘汰项，唯一正解绿框弹升 |
| `v3_metric` | Google 黄 `#fbbc04` | 巨型数字弹性计数爆点 + 礼花炸开 + 底部 3 枚解释胶囊 |
| `v3_steps` | Google 蓝 `#1a73e8` | 三张圆角大白卡依次弹性弹出，粗箭头接力串联系统架构/三阶段流程 |
| `v3_blender` | 棚拍白 `#f8f9fa` | 帧级同步 Blender 5.3 明快棚拍 3D 序列帧 + 编辑风大字与右侧标注卡 |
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
4. **不装 Blender 也能跨电脑出片**：仓库已内置 150 帧预烘焙 3D 机械臂序列帧（`studio/assets/pi05_3d/`），另一台电脑改文案、换标注、改转场与重渲整片均无需安装 Blender；如需重塑新 3D 模型与运镜，可运行 `blender --background --python studio/engine/blender_pi05.py`。

---

## 仓库目录

```text
story-motion-studio/
├── README.md                  # 项目总览与快速开始
├── SKILL.md                   # AI Agent 顶层技能说明
├── NOTICE.md                  # 第三方字体与运行时归属说明
├── index.html                 # GitHub Pages 入口（直达交互画廊）
├── showcase/                  # 示范预览图与 π0.5 完整成片 MP4
└── studio/                    # 确定性代码动效核心引擎
    ├── SKILL.md               # 引擎规范与开发细则
    ├── engine/                # build / compose / compose_v3 / gallery / pick / qa / score_v3 / blender_pi05 / registry.json
    ├── shots/                 # 20 个参数化 HTML 模板（9 V3 + 11 V2）
    ├── scenes/                # 25 个开箱即用单镜 JSON 实例
    ├── content/               # 完整多镜剧本（含 v3_pi05.json / v3_showcase.json）
    ├── themes/                # 谷歌浅色与深色令牌
    ├── runtime/               # GSAP、motion.js、fx-pack.css、NotoSansSC-VF.ttf 与 CDP 渲染器
    ├── assets/pi05_3d/        # 预烘焙 150 帧 Blender 5.3 明快棚拍 3D 序列帧
    ├── gallery/               # 静态交互画廊（可直接本地或 GitHub Pages 访问）
    └── references/            # 模板扩展、质检标准与路由规则
```
