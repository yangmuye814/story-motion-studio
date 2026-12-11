---
name: story-motion-studio
description: 确定性中文代码动效视频引擎（V3）。写 JSON 剧本即出 1080p30 MP4：支持 4 大策展视觉风格（BUCK × Google 明快几何 / 瑞士编辑报纸 / 苹果暗夜钛金 / Linear 极光丝绸，18 类 V3 模板 + 7 套 Blender 棚拍 3D 资产 + 零 Blender Three.js 3D + 物理 Foley 配乐）与 11 个可自由混搭的 V2 动效模板，内置硬质检门禁，同输入逐帧一致。
---

# story-motion-studio · 代码动效视频工坊（V3）

所有新片统一走 `studio/` 确定性渲染引擎。只写内容 JSON，不手调坐标像素；同一份剧本重复渲染永远逐帧一致。

## 一、常用命令（在 `studio/` 目录下执行）

```bash
# 1. V3 多镜无缝连贯出片（推荐主力：自动匹配下一镜底色转场 + 物理 Foley 音效）
python engine/compose_v3.py content/v3_pi05.json --dry
python engine/compose_v3.py content/v3_pi05.json

# 2. V2 自动选型多镜出片
python engine/compose.py content/mix6.json --dry
python engine/compose.py content/mix6.json

# 3. 单镜装配、硬质检与单独渲染
python engine/build.py --list
python engine/build.py scenes/v3_chart__scaling.json --qa
python engine/build.py scenes/v3_chart__scaling.json --render

# 4. 重建交互动效画廊（41 实例 × 2 皮肤）
python engine/gallery.py
python -m http.server 8341 --bind 127.0.0.1
```

首次在新机器运行需安装一次 `puppeteer-core`：`cd studio/runtime && npm install`。

## 二、V3 镜头库（18 类 · 4 大策展视觉风格）

### 1. BUCK × Google 明快几何物理风（15 类）

| 模板 | 默认世界色 | 作用 |
| :--- | :--- | :--- |
| `v3_hook` | `#f8f9fa` | 4 枚几何角色弹跳开场 + 遮罩大字 + 圆球铺屏转场 |
| `v3_cull` | `#ea4335` | 痛点列表逐条划掉淘汰，保留唯一正解 |
| `v3_quote` | `#34a853` | 巨型引号 + 双行金句观点反转与章节过渡 |
| `v3_timeline` | `#f8f9fa` | 发光弹珠沿轨道点亮 3–4 个四色演进里程碑 |
| `v3_donut` | `#f8f9fa` | 左侧动态分段圆环 + 中央滚数 + 右侧占比构成图例 |
| `v3_metric` | `#fbbc04` | 巨型数字弹性计数爆点 + 礼花 + 解释胶囊 |
| `v3_steps` | `#1a73e8` | 三张大白卡 + 粗箭头接力串联三阶段架构 |
| `v3_bento` | `#1a73e8` | 四格大圆角亮点 Bento 矩阵 + 动态图标与 KPI |
| `v3_code` | `#202124` | 极净代码窗逐行浮现 + 黄色聚光锁行 + 右侧双解释卡 |
| `v3_three` | `#eef2f6` | **零 Blender 依赖 Three.js 棚拍 3D**（`robot` / `layers` / `orbit` 三套参数化预设，纯 JSON 定制） |
| `v3_blender` | `#f8f9fa` | 逐帧同步 Blender 棚拍 3D 序列帧 + 多风格 HUD（`hudStyle`: `bright` / `warm` / `dark` / `silk`；内置 7 套预烘焙资产：`b3d_chips`、`b3d_towers`、`b3d_hub`、`pi05_3d`、`b3d_swiss_geo`、`b3d_titanium_chip`、`b3d_silk_prism`） |
| `v3_chart` | `#34a853` | 柱图弹性生长 + 趋势曲线 + 红色参考上限虚线 |
| `v3_squeeze` | `#1a73e8` | 超限条目弹簧压缩精确贴合 `100%` 上限 + 绿勾撒花 |
| `v3_compare` | `#f8f9fa` | 双大块正反对比 + 中央黄底差值徽章 |
| `v3_finale` | `#f8f9fa` | 包豪斯四象限几何旋入 + 主结论与标签落版 |

### 2. 多风格大师库（3 套全新高审美风格，可独立成片或与对应 Blender 3D 混剪）

| 模板 | 风格与底色 | 配套 Blender 3D (`hudStyle`) | 作用 |
| :--- | :--- | :--- | :--- |
| `v3_swiss` | 瑞士编辑报纸风（暖米纸 `#f4efe6` + 墨黑 + 朱红 `#d9381e`） | `b3d_swiss_geo` (`warm`) | 12 栏网格细线逐格绘出 + 报刊大标题 + 左评右双栏数据索引 |
| `v3_keynote` | 苹果暗夜钛金风（深黑 `#07080b` + 拉丝钛灰 + 冰蓝 `#64a2ff`） | `b3d_titanium_chip` (`dark`) | 顶部微光聚光灯 + 苹果大标题 + 3 枚暗夜拉丝玻璃规格卡 |
| `v3_linear` | Linear / Stripe 极光丝绸风（冷白 `#f6f7fb` + 靛蓝/青/紫丝绸光晕） | `b3d_silk_prism` (`silk`) | 柔和流体极光背景 + 顶部标题 + 3 节点毛玻璃流水线工作流 |

`compose_v3.py` 会自动根据下一镜 `bg` 注入无缝几何转场色 `outWipe`，并调用 `score_v3.py` 合成 112 BPM 暖木琴 + 物理 Foley 卡点音轨。

## 三、V2 镜头库（11 类 · 4 轴自由混搭）

- **产品/立体**：`showcase`、`exploded`、`isometric`、`branch`、`morph`
- **图解/数据**：`budget`、`pipe`、`card`、`cull`、`compare`、`statement`
- 支持 `?motion=spring|kinetic|playful|editorial` 与 `?fx=aurora,glass,grid,particles,sweep,impact` 自由拆解拼接。

## 四、硬性工程与风格红线

1. **中文屏幕讲解默认约定**：无旁白配音、16:9（`1920×1080`）、`30fps`、**画面文字不加末尾句号（`。`）**。
2. **100% 确定性时间线**：所有动画注册到暂停的 `window.__timelines`，严禁 `Math.random()` 或依赖真实时钟的循环；`fromTo` 转场/礼花必须带 `immediateRender: false`。
3. **遮罩与防抖动规范**：文字遮罩显隐用 `clip-path: inset(...)` + `opacity`（避免 `overflow: hidden` 触发 `qa.mjs` 裁切误报）；禁止静态画面微缩放抖动与文字 `filter: blur()` 弹窗。
4. **质检不过不出片**：`qa.mjs` 检出出画、裁切、文字压叠或异常空白时必须修正版式后再渲 MP4。
5. **跨机 3D 策略**：优先使用零外部依赖的 `v3_three`（`preset`: `robot` / `layers` / `orbit`）或直接复用 7 套预烘焙 Blender 资产（`b3d_chips` / `b3d_towers` / `b3d_hub` / `pi05_3d` / `b3d_swiss_geo` / `b3d_titanium_chip` / `b3d_silk_prism`）；仅当需要专属定制 3D 模型时，严格按 `docs/BLENDER_STUDIO_GUIDE.md`（`AgX` 棚拍布光 + 先 3 帧预览）编写 Blender 脚本。

详细架构与扩展规范见 [studio/SKILL.md](studio/SKILL.md) 与 `studio/references/`。
