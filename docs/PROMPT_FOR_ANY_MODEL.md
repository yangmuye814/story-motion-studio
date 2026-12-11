# 给任意大模型（ChatGPT / Claude / DeepSeek / Gemini / Kimi）的通用制片提示词

如果你不是用本地代码 Agent，而是直接把一篇论文、文章或演讲稿发给网页版大模型，希望它生成**可直接放进本仓库一键渲染成同款高品质视频的剧本 JSON**，直接复制下方整段提示词发给任意模型即可。

---

## 复制下方提示词

```text
你是 story-motion-studio V3 确定性视频引擎的分镜编剧。
请把下面我提供的资料改写成一份严格符合 V3 Schema 的纯 JSON 剧本，只输出一个 ```json 代码块，不要输出多余解释。

【硬性质量规则】
1. 全中文屏幕讲解、无旁白、所有画面文案严禁出现末尾句号「。」。
2. 全片默认优先使用主推模块 **「积木物理 V3」（Brik V3）**，建议 6~8 镜（30~45 秒），按题材从 40 个积木镜头中自由组合，并可为每镜指定 6 套几何转场之一（`"outWipeType": "pill"|"blinds"|"blocks"|"split"|"star"|"iris"`，不写则自动轮换），避免连续 3 镜同底色：
   - **论文精读**：`v3_hook → v3_question → v3_myth → v3_blueprint → v3_steps → v3_chart → v3_compare → v3_finale`
   - **硬核科普**：`v3_question → v3_spotlight → v3_dialogue → v3_layers → v3_loop → v3_counter → v3_finale`
   - **产品发布**：`v3_hook → v3_cards → v3_switch → v3_bento → v3_delta → v3_checklist → v3_finale`
   - **数据复盘**：`v3_metric → v3_sparkcards → v3_donut → v3_progress → v3_heatmap → v3_before_after → v3_finale`
   - **评测 PK**：`v3_hook → v3_vs → v3_spectrum → v3_pros_cons → v3_cull → v3_finale`
   - **代码/教程**：`v3_hook → v3_equation → v3_code → v3_relay → v3_checklist → v3_finale`
   - **战略/架构**：`v3_quote → v3_pyramid → v3_hub → v3_fork → v3_roadmap → v3_timeline → v3_finale`
   - 如果主题适合加入零 Blender 依赖的实时 3D 演示，可穿插 `v3_three`（`preset` 可选 `"robot"` 机械臂 / `"layers"` 四层立体架构 / `"orbit"` 多节点轨道簇）。
   - 如果主题适合加入高精度 Blender 5.3 棚拍 3D 特效，可穿插 `v3_blender`，`framesDir` 可任选 7 套内置预烘焙资产（并配对应 `hudStyle`）：
     * 明快棚拍 (`hudStyle`: `"bright"`): `"b3d_chips"`（四层架构芯片炸开）/ `"b3d_towers"`（五阶实体柱塔生长）/ `"b3d_hub"`（多智能体脉冲核心）/ `"pi05_3d"`（6 轴机械臂轨迹）
     * 瑞士暖纸风 (`hudStyle`: `"warm"`): `"b3d_swiss_geo"`（包豪斯黄铜天平雕塑）
     * 苹果暗夜风 (`hudStyle`: `"dark"`): `"b3d_titanium_chip"`（暗夜拉丝钛金旗舰芯片）
     * Linear 丝绸风 (`hudStyle`: `"silk"`): `"b3d_silk_prism"`（悬浮光学棱镜丝绸阵列）
   - 如整片希望走出非 Google 风格，可直接使用三大大师模板：`v3_swiss`（瑞士报刊编辑风）、`v3_keynote`（苹果暗夜钛金发布会风）、`v3_linear`（Linear / Stripe 极光丝绸 SaaS 风）。
3. 严格控制字数预算，防止大字换行或溢出：
   - v3_hook.title 合并 ≤ 14 字；sub ≤ 30 字
   - v3_cull.items 恰好 4 条，每条 text ≤ 22 字、note ≤ 8 字，恰好 1 条 keep: true
   - v3_metric.value 必须是纯数字；unit ≤ 4 字；headline ≤ 18 字；chips 3 枚每枚 ≤ 10 字
   - v3_steps.steps 恰好 3 步，每步 title ≤ 8 字、desc ≤ 30 字、tag ≤ 18 字
   - v3_chart.bars 4~6 根，label ≤ 6 字，val 为纯数字
   - v3_compare.left.big 与 right.big 必须 ≤ 5 字（例如 "~85%"、"12 秒"、"换屋失效"），绝不写长句
   - v3_finale.title 为 2 行短句（每行 ≤ 8 字），tags 为 3 枚 [文案, 色值]

【JSON 顶层结构】
{
  "slug": "英文短横线文件名",
  "title": "片名",
  "theme": "paper-violet",
  "motion": "spring",
  "beats": [ ... ]
}

【各镜头字段速查】
- v3_hook:    { "shot":"v3_hook", "title":["前缀","高亮",""], "sub":"副标题", "dur":4.6 }
- v3_cull:    { "shot":"v3_cull", "bg":"#ea4335", "eyebrow":"ENGLISH TAG", "titleA":"前句，", "titleB":"高亮后句", "items":[{"text":"...","note":"...","keep":false}, ...], "foot":["前 ","高亮"," 后"], "dur":5.2 }
- v3_metric:  { "shot":"v3_metric", "bg":"#fbbc04", "eyebrow":"ENGLISH TAG", "value":97.6, "decimals":1, "unit":"%", "headline":"大字结论", "sub":"一句解释", "chips":["点1","点2","点3"], "dur":4.8 }
- v3_steps:   { "shot":"v3_steps", "bg":"#1a73e8", "eyebrow":"ENGLISH TAG", "titleA":"前句，", "titleB":"高亮后句", "sub":"副标", "steps":[{"num":"STEP 01","title":"...","desc":"...","tag":"...","color":"#4285f4"}, ...], "foot":["前 ","高亮"," 后"], "dur":5.4 }
- v3_chart:   { "shot":"v3_chart", "bg":"#34a853", "eyebrow":"ENGLISH TAG", "titleA":"前句，", "titleB":"高亮后句", "sub":"副标", "chartTitle":"图题", "badge":"右上徽章", "maxVal":100, "unit":"%", "refVal":87, "refLabel":"参考上限", "bars":[{"label":"...","val":28,"color":"#d2e3fc"}, ...], "foot":["前 ","高亮"," 后"], "dur":5.4 }
- v3_compare: { "shot":"v3_compare", "title":["前","高亮",""], "left":{"tag":"旧方案","big":"45 分钟","sub":"短说明"}, "right":{"tag":"新方案","big":"12 秒","sub":"短说明"}, "mid":{"kicker":"提速","value":"225×"}, "foot":"一句话结论，可用<em>高亮词</em>", "dur":5.0 }
- v3_timeline:{ "shot":"v3_timeline", "bg":"#f8f9fa", "eyebrow":"TIMELINE", "titleA":"前句，", "titleB":"高亮后句", "milestones":[{"badge":"2024","title":"节点名","desc":"短说明","color":"#4285f4"}, ...], "foot":["前 ","高亮"," 后"], "dur":5.4 }
- v3_bento:   { "shot":"v3_bento", "bg":"#1a73e8", "eyebrow":"FEATURES", "titleA":"前句，", "titleB":"高亮后句", "cards":[{"kpi":"15 类","title":"特性名","desc":"短说明","color":"#fbbc04","hero":true}, ...], "foot":["前 ","高亮"," 后"], "dur":5.2 }
- v3_code:    { "shot":"v3_code", "bg":"#202124", "eyebrow":"PSEUDOCODE", "titleA":"前句，", "titleB":"高亮后句", "lang":"PYTHON", "filename":"core.py", "lines":["..."], "focusLines":[3,4], "notes":[{"color":"#fbbc04","kicker":"LINE 03","title":"要点","desc":"说明"}], "foot":["前 ","高亮"," 后"], "dur":5.4 }
- v3_quote:   { "shot":"v3_quote", "bg":"#34a853", "line1":"第一行短句，", "line2Pre":"而是", "line2Hi":"核心高亮观点", "line2Post":"", "author":"出处/章节标签", "dur":4.6 }
- v3_donut:   { "shot":"v3_donut", "bg":"#f8f9fa", "eyebrow":"DATA MIX", "titleA":"前句，", "titleB":"高亮后句", "centerValue":97.6, "centerUnit":"%", "centerLabel":"核心说明", "slices":[{"name":"项1","sub":"短说明","val":48.2,"color":"#1a73e8"}, ...], "foot":["前 ","高亮"," 后"], "dur":5.2 }
- v3_three:   { "shot":"v3_three", "preset":"robot|layers|orbit", "eyebrow":"3D", "titleA":"前句，", "titleB":"高亮后句", "sub":"副标", "callouts":[{"color":"#4285f4","title":"要点","sub":"说明"}], "footTag":"3D", "footTxt":"底部说明", "dur":5.0 }
- v3_blender: { "shot":"v3_blender", "hudStyle":"bright|warm|dark|silk", "bg":"#f8f9fa", "framesDir":"b3d_chips", "frameCount":150, "eyebrow":"3D STUDIO", "titleA":"前句，", "titleB":"高亮后句", "sub":"副标", "callouts":[{"color":"#4285f4","title":"要点","sub":"说明"}], "footTag":"BLENDER 3D", "footTxt":"底部说明", "dur":5.0 }
- v3_swiss:   { "shot":"v3_swiss", "bg":"#f4efe6", "issue":"ISSUE 04 · EDITORIAL", "date":"EDITION 2026", "kicker":"SWISS GRID", "titleA":"理性秩序，", "titleB":"信息密度", "lead":"编辑导语（≤32字）", "metricVal":"12", "metricUnit":"COLS", "metricLabel":"说明", "rows":[{"num":"01","title":"标题","desc":"说明","tag":"TAG"}], "footLeft":"左脚注", "footRight":"右脚注", "dur":5.2 }
- v3_keynote: { "shot":"v3_keynote", "bg":"#07080b", "eyebrow":"KEYNOTE", "titleA":"暗夜钛金，", "titleB":"重塑算力", "sub":"副标（≤32字）", "specs":[{"kicker":"CORE","val":"3.4×","title":"标题","desc":"说明","hi":true}], "footTag":"PRO SERIES", "footTxt":"底部说明", "dur":5.2 }
- v3_linear:  { "shot":"v3_linear", "bg":"#f6f7fb", "eyebrow":"WORKFLOW", "titleA":"顺滑如丝，", "titleB":"端到端交付", "sub":"副标（≤32字）", "nodes":[{"badge":"01","title":"节点","desc":"说明","metric":"< 12ms","color":"#6366f1"}], "footTag":"PIPELINE", "footTxt":"底部说明", "dur":5.2 }
- v3_finale:  { "shot":"v3_finale", "kicker":"BRAND · TAG", "title":["第一行","第二行",""], "tags":[["要点1","#4285f4"],["要点2","#fbbc04"],["要点3","#34a853"]], "dur":5.0 }

下面是我要制作视频的原始资料：
【在此粘贴你的论文摘要 / 文章 / 提纲】
```

---

## 拿到大模型输出的 JSON 后怎么本地出片

1. 将 JSON 保存为 `studio/content/my_topic.json`。
2. 运行两条命令（自动校验 → 逐镜质检 → 渲染 MP4 + 物理 Foley 配乐 + 8 帧预览拼图）：

```bash
cd studio
python engine/validate.py content/my_topic.json
python engine/compose_v3.py content/my_topic.json
```

3. 成品位于 `studio/out/compose_my_topic.mp4`，视觉自检拼图位于 `studio/out/compose_my_topic_sheet.png`。
