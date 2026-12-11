# Blender 5.3 明快棚拍 3D 规范卡（BUCK × Google Editorial Bright）

当内置的纯浏览器 `v3_three`（`robot` / `layers` / `orbit`）满足不了你的专属 3D 题材（例如芯片封装、火箭箭体、生物分子、精密机械结构），需要由本机 Blender 5.3 定制新 3D 镜头时，**任何 Agent 都必须严格遵守本规范卡**，避免做出暗黑廉价发光风。

参考标准实现：
- 通用 3 合 1 明快棚拍生成器：[studio/engine/blender_studio.py](../studio/engine/blender_studio.py)（`chips` / `towers` / `hub`）
- 多风格大师 3 合 1 生成器：[studio/engine/blender_styles.py](../studio/engine/blender_styles.py)（`swiss_geo` 瑞士美术馆 / `titanium_chip` 苹果暗夜钛金 / `silk_prism` 极光流体环结）
- 机械臂解析 IK 专项生成器：[studio/engine/blender_pi05.py](../studio/engine/blender_pi05.py)（`pi05_3d`）

仓库已预烘焙以下 **7 套** 开箱即用的 150 帧 1080p Blender 3D 资产（改 JSON 文案套用无需装 Blender）：

| `framesDir` | 视觉风格与特效主题 | 推荐 `hudStyle` | 典型适用场景 |
| :--- | :--- | :--- | :--- |
| `b3d_swiss_geo` | 瑞士美术馆暖纸雕塑：胡桃木杠杆 + 朱砂红球 + 黄铜平衡 | `warm` | 经济权衡、机制分析、杂志深度科普 |
| `b3d_titanium_chip` | 苹果暗夜钛金：石墨暗棚锋利轮廓光 + 拉丝钛金硅晶圆核心 | `dark` | 旗舰芯片、算力架构、硬核技术发布 |
| `b3d_silk_prism` | Linear/Stripe 极光丝绸：靛蓝三叶结 + 湖青玻璃环与珠链 | `silk` | AI 平台品牌、现代 SaaS 产品发布 |
| `b3d_chips` | 谷歌明快棚拍：四层芯片浮空炸开 + 垂直光柱 + 螺旋粒子 | 默认 | AI 模型架构、硬件芯片、全栈拆解 |
| `b3d_towers` | 谷歌明快棚拍：五座 3D 柱塔弹性拔起 + 趋势线 + 金色皇冠 | 默认 | 算力增长、评测跑分、规模定律 |
| `b3d_hub` | 谷歌明快棚拍：3D 脉冲核心 + 双环 + 六路贝塞尔光纤穿梭 | 默认 | Multi-Agent 协同、知识图谱、生态 |
| `pi05_3d` | 谷歌明快棚拍：6 轴工业机械臂解析 IK 抓放 + 流匹配轨迹 | 默认 | 具身智能论文、工业自动化演示 |

---

## 一、5 条视觉铁律（决定质感 90%）

1. **必须用明快棚拍底，禁用暗黑霓虹发光风**：
   - 世界背景 `Color = #f6f8fa`（sRGB 转 Linear），`Strength = 0.96`。
   - 地面放一块极大哑光浅灰白平面（`#eef1f5`, `Roughness = 0.78`, `Coat = 0.0`）承接柔和接触阴影，让地平线自然融入暖云白。
2. **色彩管理锁死 `AgX`**：
   - `view_transform = "AgX"`
   - `look = "AgX - Medium High Contrast"`
   - `exposure = 0.62`（**严禁**在 `Standard` 下叠加 >400W 面积光，会把白色物体过曝成纯白纸片）。
3. **三点柔光箱布光配比（EEVEE Next, `taa_render_samples = 32`, `use_gtao = True`, `use_raytracing = True`）**：
   - 主光 `KeySoftbox`：左前上方 `(-3.2, -3.4, 4.4)`，能量 `155`，面积 `2.2×1.8`，色温微暖 `#fffbf5`（负责清晰塑形与柔和投影）
   - 补光 `FillSoftbox`：右前侧 `(3.8, -2.0, 2.5)`，能量 `55`，面积 `3.6×2.6`，微冷 `#eef5ff`
   - 轮廓光 `RimSoftbox`：正后上方 `(0.6, 4.0, 3.0)`，能量 `90`，面积 `3.2×1.4`，纯白 `#ffffff`（勾出倒角高光）
4. **Google 工业设计 PBR 材质表（必加 `Bevel` 倒角修饰器 + 平滑着色）**：

| 材质角色 | 色值 | Roughness | Metallic | Coat Weight |
| :--- | :--- | :--- | :--- | :--- |
| 哑光缎面机身 | `#d8dee6` | `0.28` | `0.18` | `0.35` |
| 阳极氧化铝件 | `#9aa4b2` | `0.24` | `0.48` | `0.25` |
| 深灰机械槽/夹爪 | `#202124` | `0.36` | `0.15` | `0.20` |
| Google 四色强调件 | `#1a73e8` / `#ea4335` / `#fbbc04` / `#34a853` | `0.26–0.28` | `0.0` | `0.35–0.38` |
| 桌面/底座 | `#dce3ec` | `0.42` | `0.0` | `0.14` |
| 3D 数据轨迹管 | `#4285f4` | `0.18` | `0.0` | `0.50`（`Emission Strength = 0.35` 轻度自发光，绝不刺眼） |

5. **给 HTML 叠加排版留出安全区**：
   - 3D 主体构图放在画面**中下偏左/正中**（相机 `lens = 48mm`，目标略偏右抬高），顶部左上角（`0..680px × 0..240px`）与右上角（`1440..1860px × 80..420px`）保持干净棚拍留白，绝不让 3D 主体顶到标题或标注卡。

---

## 二、先 3 帧预览、再全量烘帧的工作流（必走）

```bash
# 1. 先渲 3 帧关键帧（约 8 秒），用多模态看图检查曝光、倒角、穿模与留白
blender --background --python studio/engine/blender_my_scene.py -- --out studio/assets/my_3d --preview

# 2. 确认 3 帧无瑕疵后，再全量渲染 150 帧（5.0s @ 30fps，约 2 分钟）
blender --background --python studio/engine/blender_my_scene.py -- --out studio/assets/my_3d
```

渲染完毕后，在 `studio/content/<slug>.json` 中放一镜 `"shot": "v3_blender", "framesDir": "my_3d"` 即可零无缝接入 `compose_v3.py` 整片渲染与画廊预览。
