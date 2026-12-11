# 第三方组件与归属说明

维护者：yangmuye814

本仓库包含以下第三方运行时组件与字体，均保留原项目归属与许可条款：

- **GSAP**（`studio/runtime/gsap.min.js`）：GreenSock Animation Platform，遵循 GSAP 标准许可条款。
- **Three.js**（`studio/runtime/three.min.js`，v0.147.0）：MIT License，用于零 Blender 依赖的浏览器实时 3D 棚拍模板 `v3_three.html`。
- **Noto Sans SC Variable Font**（`studio/runtime/fonts/NotoSansSC-VF.ttf`）：Google Fonts 思源黑体可变字体，遵循 SIL Open Font License (OFL) 1.1。
- **Puppeteer Core**（通过 `studio/runtime/package.json` 本地安装）：Apache-2.0 License。
- **Blender 脚本**（`studio/engine/blender_pi05.py`）：可选本地 3D 渲染脚本，仅调用用户本机安装的 Blender Python API (`bpy`)。

示范成片《$\pi_{0.5}$ 开放世界泛化》（`showcase/compose_v3_pi05.mp4`）为基于公开论文信息制作的独立可视化科普演示，配乐由仓库内置 `score_v3.py` 纯数学合成，不含第三方版权音轨。
