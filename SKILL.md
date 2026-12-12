---
name: story-motion-studio
description: 主推「积木物理 V3」（Brik V3）的确定性中文代码动效视频引擎：46 类明快几何物理与快闪发布模板 + 6 套高热度几何转场 + 9 套全题材自由组合配方 + 12 套 Blender 5.3 棚拍 3D + 69 套多风格/通用模板（共 133 实例），写 JSON 剧本即出 1080p30 MP4，内置硬质检门禁，同输入逐帧一致。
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

# 4. 重建交互动效画廊（133 实例，默认首屏主推「积木物理 V3」+ 自由组合编排台）
python engine/gallery.py
python -m http.server 8341 --bind 127.0.0.1
```

首次在新机器运行需安装一次 `puppeteer-core`：`cd studio/runtime && npm install`。

## 二、主推模块：积木物理 V3（Brik V3 · 46 内容积木 + 6 套几何转场 + 9 套自由组合配方）

**新建视频默认优先使用「积木物理 V3」模块**，按题材自由挑选 6–8 镜组合（完整清单见 `studio/engine/brik_v3_module.json` 与 `studio/engine/brik_v3_recipes.json`）：

- **开场与观点（11）**：`v3_slash_title`、`v3_sky_collage`、`v3_avatar_sweep`、`v3_hook`、`v3_question`、`v3_myth`、`v3_spotlight`、`v3_dialogue`、`v3_cards`、`v3_quote`、`v3_finale`
- **数据与指标（10）**：`v3_odometer`、`v3_metric`、`v3_counter`、`v3_chart`、`v3_donut`、`v3_squeeze`、`v3_progress`、`v3_delta`、`v3_heatmap`、`v3_sparkcards`
- **对比与筛选（7）**：`v3_compare`、`v3_cull`、`v3_switch`、`v3_vs`、`v3_spectrum`、`v3_before_after`、`v3_pros_cons`
- **流程与演进（7）**：`v3_steps`、`v3_timeline`、`v3_checklist`、`v3_loop`、`v3_relay`、`v3_roadmap`、`v3_fork`
- **架构与机理（11）**：`v3_pill_wall`、`v3_ui_bento`、`v3_bento`、`v3_code`、`v3_equation`、`v3_layers`、`v3_hub`、`v3_pyramid`、`v3_blueprint`、`v3_three`（零 Blender 实时 3D：`robot` / `layers`）
- **6 套几何物理转场（`outWipeType`）**：`pill`（超级胶囊）、`blinds`（四色百叶斜切）、`blocks`（积木矩阵翻面）、`split`（双开舞台推门）、`star`（星芒花瓣）、`iris`（三环弹性圆球）— `compose_v3.py` 自动按镜轮换并同步生成 112 BPM 物理 Foley 配乐。

### 补充模块（按需选用）
- **Blender 5.3 棚拍 3D（12 套预烘焙资产，`v3_blender`）**：`b3d_chips`、`b3d_towers`、`b3d_hub`、`pi05_3d`、`b3d_swiss_geo`、`b3d_titanium_chip`、`b3d_silk_prism`、`b3d_scales`、`b3d_funnel`、`b3d_radar_ring`、`b3d_orbit_globe`、`b3d_monolith`（全覆盖五大功能，`hudStyle`: `bright`/`warm`/`dark`/`silk`）。
- **多风格大师库与全题材扩展（69 实例）**：瑞士编辑风 `v3_swiss`、苹果暗夜钛金风 `v3_keynote`、Linear 极光丝绸风 `v3_linear`，以及折线/排行/雷达/仪表/瀑布/矩阵/规格表/韦恩/梯度榜/漏斗/对话/终端/甘特/Diff/公式/浏览器/手机/地图等 25 套专业引擎。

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
