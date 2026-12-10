---
name: story-motion-studio-engine
description: story-motion-studio 核心确定性视频引擎规范：20 类 QA 全过模板（9 V3 + 11 V2）、compose_v3.py 无缝接力编排、score_v3.py 物理 Foley 配乐与 gallery.py 实时画廊。
---

# studio/ 核心引擎规范

本目录为完全自包含的确定性代码动效视频引擎：**只改 JSON 内容即可稳定出片**。

## 一、目录职责

| 目录/文件 | 职责 |
| :--- | :--- |
| `engine/build.py` | 将 `scenes/*.json` 或剧本 beat 注入 `shots/*.html` 的 `window.SHOT`，应用主题与动效配置 |
| `engine/compose_v3.py` | **V3 主力编排器**：自动按下一镜底色注入 `outWipe` 无缝铺屏转场，逐镜 QA + 渲染 + 调 `score_v3.py` 封装 MP4 |
| `engine/compose.py` | **V2 编排器**：按 `pick.py` 关系路由自动选型，逐镜 QA + 渲染 + 调 `score.py` 封装 MP4 |
| `engine/qa.mjs` | 无头 Chrome 8 时点着墨采样质检（防出画、被裁、文字重叠、撞字幕带） |
| `engine/score_v3.py` | V3 物理 Foley + 112 BPM 暖木琴确定性音轨合成器（`boing`/`pop`/`strike`/`ding`/`whoosh`/`tick`） |
| `engine/gallery.py` | 生成 `gallery/data.json` 与 `gallery/preview/*.html`（自动改写 `../runtime/` 为 `../../runtime/`） |
| `engine/blender_pi05.py` | 可选 Blender 5.3 明快棚拍 3D 渲染脚本（AgX 柔光箱 + 2-Link 解析 IK 机械臂 + Flow Matching 弧线） |
| `engine/registry.json` | 全部 20 类镜头、4 类分组、4 套动效、6 个特效芯片与 2 套皮肤的唯一登记表 |
| `shots/*.html` | 20 个参数化单镜模板（只读 `window.SHOT`） |
| `runtime/` | `gsap.min.js`、`motion.js`、`fx-pack.css`、`board.js`、`render_cdp.mjs`、`fonts/NotoSansSC-VF.ttf` |
| `assets/pi05_3d/` | 预烘焙 150 帧 1080p 棚拍 3D 机械臂序列帧（跨机无 Blender 可直接渲染与预览） |

## 二、新增模板硬约束

1. 模板头部必须声明 `<div id="stage" data-composition-id="<type>" data-width="1920" data-height="1080" data-duration="...">`。
2. 必须包含注入锚点注释 `/* ================= 槽位（build.py 会在这一行前注入 window.SHOT） ================= */`。
3. 动画全部挂载到暂停的 `window.__timelines['<type>'] = tl; tl.time(0, false);`。
4. SVG 元素切勿同时写 `transform="translate(...)"` 与 GSAP `x/y`，统一由 GSAP 接管变换。
5. 新增后在 `engine/registry.json` 登记，补充至少 1 份 `scenes/<type>__*.json`，并跑通 `python engine/build.py scenes/<file>.json --qa` 与 `python engine/gallery.py`。

扩展、质检与选型细则见 `references/extending.md`、`references/quality.md` 与 `references/routing.md`。
