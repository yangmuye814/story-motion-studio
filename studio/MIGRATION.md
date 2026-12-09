# 怎么并进 story-motion-studio 仓库

结论先说：**渲染层整体替换，词表与文档保留。** 两套渲染后端（HyperFrames 与 CDP 直驱）
不能并存，否则同一个仓库里有两套"什么算对的片子"的标准，必然打架。

## 一、放进去

```
story-motion-studio/
  SKILL.md          ← 换成 studio/SKILL.md（frontmatter 的 name/description 保留原触发词）
  README.md         ← 换成 studio/README.md，或把"引擎版"一节并进去
  engine/           ← 新增
  shots/            ← 新增
  themes/           ← 新增
  runtime/          ← 新增（含 node_modules，用 .gitignore 排除后由 npm i 还原）
  scenes/ content/  ← 新增
  references/
    routing.md quality.md extending.md   ← 新增
    action-routing.md                    ← 保留，但开头加一段：24 项里只有 15 项有模板
    approved-styles.md                   ← 保留，改为"风格 = themes/*.json 的令牌映射"
  assets/           ← 保留素材与参考片，不再作为模板来源
```

删掉或标注弃用：`assets/templates/engineering-2d-v1`（渲染层已由 `shots/` 取代）、
`install_hyperframes.py` 与 `hyperframes.lock.json`（不再需要 HyperFrames 运行时）。

## 二、要改的三处文档

1. **SKILL.md 的执行流程**：原来第 2–7 步是"建 HyperFrames 工程 → 接 MotionActions →
   audit → release"。换成"写 content.json → `compose.py --dry` 看选型 →
   `compose.py` 出片 → 看 `out/qa/*.json`"。步骤少了四步，但每步都有产物。
2. **action-routing.md**：保留 24 项表（那是有价值的语汇），加一列"落到哪个镜头类型"，
   没有模板的 13 项明确写"缺模板"。别让下一任以为 24 项都能用。
3. **approved-styles.md**：原来的"七种风格"收敛成"两套已实现 + 其余为方向"。
   风格不是重做一版版式，而是换一层令牌。

## 三、install.py 的依赖检查

原来检查 Node/HyperFrames/Chrome/FFprobe。改成：

| 依赖 | 检查 | 缺失时 |
|---|---|---|
| Python 3.10+ | `sys.version_info` | 提示装 Python |
| Node 18+ | `node -v` | 提示装 Node |
| ffmpeg | `runtime/deps.mjs` 的解析顺序 | 放 `runtime/bin/` 或设 `MG_FFMPEG` |
| Chrome/Edge | 同上 | 设 `MG_CHROME` 或装 Chrome |
| puppeteer-core | `runtime/node_modules` | `cd runtime && npm i puppeteer-core` |

`node runtime/deps.mjs` 可以直接打印三个路径，装机自检就用它，别自己再写一套探测逻辑。

## 四、先跑通再提交

```bash
cd story-motion-studio
python engine/build.py --list                          # 六类 ready
python engine/compose.py content/studio_dark.json --dry # 选型
python engine/compose.py content/studio_dark.json       # 约 46 秒片，6–8 分钟
```

出片后看三样东西：`out/compose_studio_dark.mp4`、`out/qa/*.json`（有没有 error）、
`out/dump_*`（1:1 截帧）。三样都过再提交。

## 五、别做的事

- 别把 `shots/*.html` 和 `assets/templates/` 同时留着当"两套模板"，选型会不知道该用哪个；
- 别在模板里加"这次内容刚好需要"的像素常量——那是下一次崩的种子；
- 别为了让 24 项都能跑而硬塞动作，六类机制 × N 套风格已经能覆盖大部分讲解内容；
- 别把 `QA` 的 error 改成 warn 来"通过"，那是把质检关掉。
