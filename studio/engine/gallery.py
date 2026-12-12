#!/usr/bin/env python3
"""动效目录生成器：把 scenes/ 里的每个实例按两套皮肤各装配一份，
连同元数据一起吐到 gallery/，供 gallery/index.html 直接播放。

    python engine/gallery.py

产物：
    gallery/preview/<场景>__<皮肤>.html   可独立打开的整页（相对路径已改写）
    gallery/data.json                      目录元数据

为什么另存一份而不是直接 iframe build/：
build/ 里的产物引用 ../runtime/，而 gallery/preview/ 深了一层，
不改写路径字体和 GSAP 都会 404。
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as B  # noqa: E402

ROOT = B.ROOT
SCENES = os.path.join(ROOT, "scenes")
GAL = os.path.join(ROOT, "gallery")
PREV = os.path.join(GAL, "preview")
THEME_IDS = [t["id"] for t in B.REG.get("themes", [])] or ["paper-violet", "dark-2d"]

# 注入到每个预览页末尾。作用只有一个：让外面的目录页能控制播放头。
# 关键点是**不能**用 gsap.globalTimeline——模板把时间线注册进 window.__timelines
# 并全程 pause，靠 render_cdp.mjs 逐帧 tl.time(t) 驱动。预览也必须照这个方式走，
# 否则页面停在第 0 帧（元素全 opacity:0），看起来就是一张白纸。
BRIDGE = """
<script>
(function () {
  var host = window.parent, solo = host === window;
  var DUR = __DUR__, t = 0, playing = true, speed = 1, last = 0, TLS = null;

  function send(m) {
    if (solo) return;
    m.__sm = 'gallery';
    try { host.postMessage(m, '*'); } catch (e) {}
  }
  function seek(x) { for (var k in TLS) { var tl = TLS[k]; tl.pause(); tl.time(x, false); } }

  function loop(now) {
    if (playing) {
      if (!last) last = now;
      t += Math.min(0.25, (now - last) / 1000) * speed;
      if (t >= DUR) { t = DUR; playing = false; send({ cmd: 'end' }); }
      seek(t);
    }
    last = now;
    requestAnimationFrame(loop);
  }

  function boot(n) {
    TLS = window.__timelines;
    if (!TLS || !Object.keys(TLS).length) {
      if ((n || 0) < 60) return setTimeout(function () { boot((n || 0) + 1); }, 50);
      return;
    }
    seek(0);
    send({ cmd: 'ready', dur: DUR });
    requestAnimationFrame(loop);
    setInterval(function () {
      send({ cmd: 'tick', t: t, paused: !playing, dur: DUR });
    }, 100);
  }

  window.addEventListener('message', function (e) {
    var d = e.data || {};
    if (d.__sm !== 'gallery' || !d.cmd) return;
    if (d.cmd === 'pause') playing = false;
    else if (d.cmd === 'play') { if (t >= DUR - 0.05) t = 0; playing = true; last = 0; }
    else if (d.cmd === 'seek') { playing = false; t = Math.max(0, Math.min(DUR, d.t || 0)); seek(t); }
    else if (d.cmd === 'speed') speed = d.v || 1;
    else if (d.cmd === 'reset') { t = 0; seek(0); }
  });

  if (document.readyState === 'complete') boot(0);
  else window.addEventListener('load', function () { boot(0); });
})();
</script>
"""



# 每个实例的功能分类覆写、清晰中文短名、风格标签与排序权重
# （特别是 v3_blender 下 7 套 3D 场景分属不同功能，在这里精准分流）
SCENE_META = {
    # --- Blender 3D 类 (7) ---
    "v3_blender__swiss":    {"genre": "opening", "label": "瑞士黄铜天平 3D",   "tag": "瑞士风",  "order": 15},
    "v3_blender__silk":     {"genre": "opening", "label": "极光流体环结 3D",   "tag": "丝绸风",  "order": 16},
    "v3_blender__towers":   {"genre": "data",    "label": "五阶实体柱塔 3D",   "tag": "明快棚拍", "order": 15},
    "v3_blender__chips":    {"genre": "arch",    "label": "四层芯片炸开 3D",   "tag": "明快棚拍", "order": 12},
    "v3_blender__titanium": {"genre": "arch",    "label": "暗夜钛金芯片 3D",   "tag": "钛金风",  "order": 13},
    "v3_blender__hub":      {"genre": "arch",    "label": "脉冲网络核心 3D",   "tag": "明快棚拍", "order": 14},
    "v3_blender__pi05":     {"genre": "arch",    "label": "机械臂流轨迹 3D",   "tag": "明快棚拍", "order": 15},
    "v3_blender__scales":   {"genre": "compare", "label": "双盘杠杆天平 3D",   "tag": "明快棚拍", "order": 15},
    "v3_blender__funnel":   {"genre": "process", "label": "三层光学漏斗 3D",   "tag": "丝绸风",  "order": 15},
    "v3_blender__radar_ring":{"genre": "data",   "label": "暗夜三维雷达 3D",   "tag": "钛金风",  "order": 16},
    "v3_blender__orbit_globe":{"genre": "arch",  "label": "悬浮玻璃地球 3D",   "tag": "明快棚拍", "order": 16},
    "v3_blender__monolith": {"genre": "opening", "label": "瑞士建筑碑阵 3D",   "tag": "瑞士风",  "order": 17},
    # --- 非 Blender · 开场与观点 (8) ---
    "v3_hook__brand":       {"genre": "opening", "label": "几何弹跳开场",      "tag": "V3",     "order": 1},
    "v3_quote__insight":    {"genre": "opening", "label": "金句观点反转",      "tag": "V3",     "order": 2},
    "v3_finale__stable":    {"genre": "opening", "label": "包豪斯收尾落版",    "tag": "V3",     "order": 3},
    "v3_swiss__editorial":  {"genre": "opening", "label": "瑞士编辑报纸版面",  "tag": "瑞士风",  "order": 4},
    "v3_keynote__titanium": {"genre": "opening", "label": "暗夜钛金旗舰发布",  "tag": "钛金风",  "order": 5},
    "showcase__launch":     {"genre": "opening", "label": "液态玻璃发布展板",  "tag": "V2",     "order": 21},
    "statement__open":      {"genre": "opening", "label": "极简断言开场",      "tag": "V2",     "order": 22},
    "statement__chapter2":  {"genre": "opening", "label": "章节过渡断言",      "tag": "V2",     "order": 23},
    # --- 非 Blender · 数据与指标 (6) ---
    "v3_metric__cotrain":   {"genre": "data",    "label": "巨型大数字爆点",    "tag": "V3",     "order": 1},
    "v3_chart__scaling":    {"genre": "data",    "label": "弹性柱图与趋势线",  "tag": "V3",     "order": 2},
    "v3_donut__mix":        {"genre": "data",    "label": "构成占比圆环图",    "tag": "V3",     "order": 3},
    "v3_squeeze__budget":   {"genre": "data",    "label": "蓝底上限压缩",      "tag": "V3",     "order": 4},
    "budget__film":         {"genre": "data",    "label": "预算挤压 · 时长",   "tag": "V2",     "order": 21},
    "budget__opex":         {"genre": "data",    "label": "预算挤压 · 成本",   "tag": "V2",     "order": 22},
    # --- 非 Blender · 对比与筛选 (9) ---
    "v3_compare__speed":    {"genre": "compare", "label": "撞色双卡倍率对比",  "tag": "V3",     "order": 1},
    "v3_cull__paradigm":    {"genre": "compare", "label": "痛点逐条划掉淘汰",  "tag": "V3",     "order": 2},
    "compare__ratio":       {"genre": "compare", "label": "双值对比 · 比例",   "tag": "V2",     "order": 21},
    "compare__spend":       {"genre": "compare", "label": "双值对比 · 支出",   "tag": "V2",     "order": 22},
    "cull__actions":        {"genre": "compare", "label": "横排筛选 · 动作",   "tag": "V2",     "order": 23},
    "cull__shots":          {"genre": "compare", "label": "横排筛选 · 镜头",   "tag": "V2",     "order": 24},
    "card__film":           {"genre": "compare", "label": "占位择优 · 剧本",   "tag": "V2",     "order": 25},
    "card__metric":         {"genre": "compare", "label": "占位择优 · 指标",   "tag": "V2",     "order": 26},
    "branch__routing":      {"genre": "compare", "label": "脉冲决策树路由",    "tag": "V2",     "order": 27},
    # --- 非 Blender · 流程与演进 (6) ---
    "v3_steps__vla":        {"genre": "process", "label": "三步接力架构流",    "tag": "V3",     "order": 1},
    "v3_timeline__roadmap": {"genre": "process", "label": "发光弹珠里程碑轴",  "tag": "V3",     "order": 2},
    "v3_linear__workflow":  {"genre": "process", "label": "极光丝绸工作流",    "tag": "丝绸风",  "order": 3},
    "pipe__talk":           {"genre": "process", "label": "递减漏斗管道",      "tag": "V2",     "order": 21},
    "isometric__pipeline":  {"genre": "process", "label": "2.5D 立体流水线",   "tag": "V2",     "order": 22},
    "morph__evolution":     {"genre": "process", "label": "64 顶点几何演进",   "tag": "V2",     "order": 23},
    # --- 非 Blender · 架构与机理 (5) ---
    "v3_bento__features":   {"genre": "arch",    "label": "四格亮点 Bento",    "tag": "V3",     "order": 1},
    "v3_code__mechanism":   {"genre": "arch",    "label": "代码逐行聚光讲解",  "tag": "V3",     "order": 2},
    "v3_three__layers":     {"genre": "arch",    "label": "实时 3D 四层架构",  "tag": "Three.js", "order": 4},
    "v3_three__robot":      {"genre": "arch",    "label": "实时 3D 机械臂",    "tag": "Three.js", "order": 5},
    "exploded__arch":       {"genre": "arch",    "label": "CSS 3D 玻璃炸开",   "tag": "V2",     "order": 21},
    # --- 新增 50 个非 Blender 全类型模板 (25 引擎 × 2 风格场景) ---
    # 开场与观点 (+10)
    "v3_chapter__part1":      {"genre": "opening", "label": "章节大牌 · 亮黄撞色",   "tag": "明快风", "order": 6},
    "v3_chapter__dark":       {"genre": "opening", "label": "章节大牌 · 暗夜纪录片", "tag": "暗夜风", "order": 7},
    "v3_kinetictype__launch": {"genre": "opening", "label": "高能撞字 · 黑红宣言",   "tag": "高能风", "order": 8},
    "v3_kinetictype__google": {"genre": "opening", "label": "高能撞字 · 蓝黄钩子",   "tag": "明快风", "order": 9},
    "v3_headline__paper":     {"genre": "opening", "label": "报刊头版 · 论文剪报",   "tag": "瑞士风", "order": 10},
    "v3_headline__finance":   {"genre": "opening", "label": "报刊头版 · 财经快讯",   "tag": "财经暗", "order": 11},
    "v3_profile__founder":    {"genre": "opening", "label": "人物档案 · 科技先锋",   "tag": "瑞士风", "order": 12},
    "v3_profile__case":       {"genre": "opening", "label": "案例档案 · 产品剖析",   "tag": "丝绸风", "order": 13},
    "v3_cta__video":          {"genre": "opening", "label": "片尾引导 · 知识区三连", "tag": "明快风", "order": 14},
    "v3_cta__repo":           {"genre": "opening", "label": "片尾引导 · 开源仓库",   "tag": "极客暗", "order": 15},
    # 数据与指标 (+10)
    "v3_line__growth":        {"genre": "data",    "label": "折线面积 · 算力成本降", "tag": "丝绸风", "order": 5},
    "v3_line__macro":         {"genre": "data",    "label": "折线面积 · 宏观资本开支","tag": "瑞士风", "order": 6},
    "v3_rank__bench":         {"genre": "data",    "label": "动态排行 · 大模型跑分", "tag": "明快风", "order": 7},
    "v3_rank__dark":          {"genre": "data",    "label": "动态排行 · 全球云营收", "tag": "钛金风", "order": 8},
    "v3_radar__model":        {"genre": "data",    "label": "六维雷达 · 双模型对比", "tag": "明快风", "order": 9},
    "v3_radar__dark":         {"genre": "data",    "label": "六维雷达 · 芯片实测",   "tag": "暗夜风", "order": 10},
    "v3_gauge__health":       {"genre": "data",    "label": "半圆仪表 · 服务健康度", "tag": "明快风", "order": 11},
    "v3_gauge__dark":         {"genre": "data",    "label": "半圆仪表 · GPU 遥测",   "tag": "暗夜风", "order": 12},
    "v3_waterfall__profit":   {"genre": "data",    "label": "瀑布拆解 · 营收利润",   "tag": "财经白", "order": 13},
    "v3_waterfall__latency":  {"genre": "data",    "label": "瀑布拆解 · 延迟优化",   "tag": "极客暗", "order": 14},
    # 对比与筛选 (+10)
    "v3_matrix__quadrant":    {"genre": "compare", "label": "四象限矩阵 · 架构定位", "tag": "明快风", "order": 3},
    "v3_matrix__swiss":       {"genre": "compare", "label": "四象限矩阵 · 商业战略", "tag": "瑞士风", "order": 4},
    "v3_table__specs":        {"genre": "compare", "label": "规格横评表 · 工具对比", "tag": "丝绸风", "order": 5},
    "v3_table__dark":         {"genre": "compare", "label": "规格横评表 · 硬件档位", "tag": "钛金风", "order": 6},
    "v3_venn__sweetspot":     {"genre": "compare", "label": "交集韦恩 · 黄金甜蜜点", "tag": "明快风", "order": 7},
    "v3_venn__dark":          {"genre": "compare", "label": "交集韦恩 · 三域融合",   "tag": "暗夜风", "order": 8},
    "v3_procon__eval":        {"genre": "compare", "label": "正反利弊 · 开源 vs API","tag": "明快风", "order": 9},
    "v3_procon__warm":        {"genre": "compare", "label": "正反利弊 · 趋势辩论",   "tag": "瑞士风", "order": 10},
    "v3_tier__tools":         {"genre": "compare", "label": "梯度榜单 · AI 工具链",  "tag": "暗夜风", "order": 11},
    "v3_tier__light":         {"genre": "compare", "label": "梯度榜单 · 增长 ROI",   "tag": "明快风", "order": 12},
    # 流程与演进 (+10)
    "v3_funnel__growth":      {"genre": "process", "label": "转化漏斗 · 增长激活",   "tag": "明快风", "order": 4},
    "v3_funnel__filter":      {"genre": "process", "label": "转化漏斗 · 语料清洗",   "tag": "暗夜风", "order": 5},
    "v3_cycle__flywheel":     {"genre": "process", "label": "闭环飞轮 · 数据自循环", "tag": "明快风", "order": 6},
    "v3_cycle__dark":         {"genre": "process", "label": "闭环飞轮 · Agent 循环", "tag": "暗夜风", "order": 7},
    "v3_chat__agent":         {"genre": "process", "label": "AI 对话流 · 工具推理",  "tag": "丝绸风", "order": 8},
    "v3_chat__dark":          {"genre": "process", "label": "AI 对话流 · Prompt 优化","tag": "暗夜风", "order": 9},
    "v3_terminal__cli":       {"genre": "process", "label": "CLI 终端 · 一键出片流", "tag": "极客暗", "order": 10},
    "v3_terminal__retro":     {"genre": "process", "label": "CLI 终端 · 评测跑分",   "tag": "琥珀暗", "order": 11},
    "v3_calendar__gantt":     {"genre": "process", "label": "多泳道甘特 · 季度路线", "tag": "明快风", "order": 12},
    "v3_calendar__history":   {"genre": "process", "label": "多泳道甘特 · 科技史轴", "tag": "瑞士风", "order": 13},
    # 架构与机理 (+10)
    "v3_diff__refactor":      {"genre": "arch",    "label": "代码 Diff · 算法提速",  "tag": "极客暗", "order": 6},
    "v3_diff__prompt":        {"genre": "arch",    "label": "代码 Diff · 配置重构",  "tag": "丝绸风", "order": 7},
    "v3_formula__bayes":      {"genre": "arch",    "label": "公式拆解 · 贝叶斯定理", "tag": "黑板暗", "order": 8},
    "v3_formula__paper":      {"genre": "arch",    "label": "公式拆解 · 规模定律",   "tag": "瑞士风", "order": 9},
    "v3_browser__saas":       {"genre": "arch",    "label": "Web 工作台 · SaaS 亮白","tag": "丝绸风", "order": 10},
    "v3_browser__dark":       {"genre": "arch",    "label": "Web 工作台 · 监控大屏", "tag": "暗夜风", "order": 11},
    "v3_mobile__app":         {"genre": "arch",    "label": "手机 App · 亮彩发布",   "tag": "明快风", "order": 12},
    "v3_mobile__dark":        {"genre": "arch",    "label": "手机 App · 暗夜旗舰",   "tag": "钛金风", "order": 13},
    "v3_map__global":         {"genre": "arch",    "label": "全球地图 · 算力边缘网", "tag": "深海暗", "order": 14},
    "v3_map__light":          {"genre": "arch",    "label": "全球地图 · 供应链枢纽", "tag": "瑞士风", "order": 15},
    # 积木物理 V3（Brik V3）新增 5 大核心模板（每大功能各补 1 个）
    "v3_cards__pillars":      {"genre": "opening", "label": "三大支柱弹牌",        "tag": "积木V3", "order": 2},
    "v3_counter__triple":     {"genre": "data",    "label": "三联大数翻牌",        "tag": "积木V3", "order": 2},
    "v3_switch__paradigm":    {"genre": "compare", "label": "物理开关翻转",        "tag": "积木V3", "order": 2},
    "v3_checklist__delivery": {"genre": "process", "label": "清单逐项打钩",        "tag": "积木V3", "order": 2},
    "v3_equation__combo":     {"genre": "arch",    "label": "积木组合公式",        "tag": "积木V3", "order": 2},
    "v3_question__hook": {"genre": "opening", "label": "悬念发问开场", "tag": "积木V3", "order": 3},
    "v3_myth__reality": {"genre": "opening", "label": "误区反转打破", "tag": "积木V3", "order": 3},
    "v3_progress__bars": {"genre": "data", "label": "四维胶囊进度条", "tag": "积木V3", "order": 3},
    "v3_delta__leap": {"genre": "data", "label": "跃升倍率箭矢", "tag": "积木V3", "order": 3},
    "v3_vs__pk": {"genre": "compare", "label": "三回合硬核 PK", "tag": "积木V3", "order": 3},
    "v3_spectrum__scale": {"genre": "compare", "label": "光谱滑块定位", "tag": "积木V3", "order": 3},
    "v3_loop__flywheel": {"genre": "process", "label": "三步闭环循环", "tag": "积木V3", "order": 3},
    "v3_relay__stages": {"genre": "process", "label": "四阶弹跳接力", "tag": "积木V3", "order": 3},
    "v3_layers__stack": {"genre": "arch", "label": "四层积木叠塔", "tag": "积木V3", "order": 3},
    "v3_hub__ecosystem": {"genre": "arch", "label": "中心放射生态", "tag": "积木V3", "order": 3},
    "v3_transition__pill":   {"genre": "process", "label": "转场 · 超级胶囊横扫", "tag": "V3转场", "order": 1},
    "v3_transition__blinds": {"genre": "process", "label": "转场 · 四色百叶斜切", "tag": "V3转场", "order": 1},
    "v3_transition__blocks": {"genre": "process", "label": "转场 · 积木矩阵翻面", "tag": "V3转场", "order": 1},
    "v3_transition__split":  {"genre": "process", "label": "转场 · 双开舞台推门", "tag": "V3转场", "order": 1},
    "v3_transition__star":   {"genre": "process", "label": "转场 · 星芒花瓣绽放", "tag": "V3转场", "order": 1},
    "v3_transition__iris":   {"genre": "process", "label": "转场 · 三环弹性圆球", "tag": "V3转场", "order": 1},
    "v3_before_after__wipe": {"genre": "compare", "label": "滑杆前后对比", "tag": "积木V3", "order": 4},
    "v3_pyramid__layers": {"genre": "arch", "label": "四层金字塔层级", "tag": "积木V3", "order": 4},
    "v3_dialogue__qa": {"genre": "opening", "label": "双人问答气泡", "tag": "积木V3", "order": 4},
    "v3_spotlight__concept": {"genre": "opening", "label": "概念术语精讲", "tag": "积木V3", "order": 4},
    "v3_heatmap__ablation": {"genre": "data", "label": "四乘四热力矩阵", "tag": "积木V3", "order": 4},
    "v3_sparkcards__kpi": {"genre": "data", "label": "四联趋势卡片墙", "tag": "积木V3", "order": 4},
    "v3_pros_cons__verdict": {"genre": "compare", "label": "红绿优势局限卡", "tag": "积木V3", "order": 4},
    "v3_roadmap__scurve": {"genre": "process", "label": "S形弯道路线图", "tag": "积木V3", "order": 4},
    "v3_fork__routing": {"genre": "process", "label": "一分三路由分流", "tag": "积木V3", "order": 4},
    "v3_blueprint__io": {"genre": "arch", "label": "输入引擎输出蓝图", "tag": "积木V3", "order": 4},
    "v3_slash_title__launch": {"genre": "opening", "label": "光束切字竖幕", "tag": "快闪V3", "order": 1},
    "v3_odometer__digits": {"genre": "data", "label": "四列大数滚轮", "tag": "快闪V3", "order": 1},
    "v3_sky_collage__clouds": {"genre": "opening", "label": "蓝天云层拼贴", "tag": "快闪V3", "order": 1},
    "v3_pill_wall__matrix": {"genre": "arch", "label": "斜角胶囊矩阵", "tag": "快闪V3", "order": 1},
    "v3_ui_bento__micro": {"genre": "arch", "label": "四角微交互 UI", "tag": "快闪V3", "order": 1},
    "v3_avatar_sweep__lockup": {"genre": "opening", "label": "徽标瀑布落版", "tag": "快闪V3", "order": 1},
}

# 独立模块定义：积木物理 V3（BUCK × Google 明快几何物理风）
BRIK_V3_TYPES = {
    "v3_hook", "v3_cards", "v3_quote", "v3_finale",
    "v3_metric", "v3_counter", "v3_chart", "v3_donut", "v3_squeeze",
    "v3_compare", "v3_cull", "v3_switch",
    "v3_steps", "v3_timeline", "v3_checklist",
    "v3_bento", "v3_code", "v3_equation", "v3_three",
    "v3_question", "v3_myth", "v3_progress", "v3_delta", "v3_vs",
    "v3_spectrum", "v3_loop", "v3_relay", "v3_layers", "v3_hub", "v3_transition",
    "v3_before_after", "v3_pyramid", "v3_dialogue", "v3_spotlight", "v3_heatmap", "v3_sparkcards", "v3_pros_cons", "v3_roadmap", "v3_fork", "v3_blueprint",
    "v3_slash_title", "v3_odometer", "v3_sky_collage", "v3_pill_wall", "v3_ui_bento", "v3_avatar_sweep",
}


def extract_title_parts(payload, fallback=""):
    t = payload.get("title")
    if isinstance(t, list) and any(str(x).strip() for x in t):
        return (list(t) + ["", "", ""])[:3]
    if isinstance(t, str) and t.strip():
        return [t.strip(), "", ""]
    if isinstance(payload.get("from"), dict) and payload["from"].get("titleA"):
        return [str(payload["from"].get("titleA") or ""), str(payload["from"].get("titleB") or ""), ""]
    ta = str(payload.get("titleA") or "").strip()
    tb = str(payload.get("titleB") or "").strip()
    if ta or tb:
        return [ta, tb, ""]
    hl = str(payload.get("headline") or "").strip()
    if hl:
        val = payload.get("value")
        unit = payload.get("unit") or ""
        if val is not None:
            return ["", f"{val}{unit}", f" · {hl}"]
        return [hl, "", ""]
    l1 = str(payload.get("line1") or "").strip()
    l2 = str(payload.get("line2Hi") or "").strip()
    if l1 or l2:
        return [l1, l2, ""]
    return [fallback, "", ""]


def detect_caps(stype):
    """自动扫描 shots/<type>.html 源码，真实判定该模板是否支持换肤、动效气质、视觉积木。"""
    spec = B.BY_TYPE.get(stype) or {}
    rel = spec.get("file")
    if not rel:
        return {"skin": False, "motion": False, "fx": False}
    tpl = os.path.join(ROOT, rel)
    if not os.path.exists(tpl):
        return {"skin": False, "motion": False, "fx": False}
    with open(tpl, encoding="utf-8") as f:
        c = f.read()
    # 真正支持浅/深换肤的模板通过 var(--paper) 读取 build.py 注入的主题底色令牌
    skin = (not stype.startswith("v3_")) and bool(re.search(r"var\(--(paper|panel|acc)\b", c))
    motion = bool(re.search(r"\bMO\.(id|titleIn|cardIn|pop|moveEase|moveDur|preset)", c))
    fx = bool(re.search(r"\b(FX\.(paper|sweep|impact|glaze)|MO\.(impact|sweep|hasFx))|fx-aurora|fx-grid|fx-glass|fx-particles", c))
    return {"skin": skin, "motion": motion, "fx": fx}


def scene_files():
    return sorted(f for f in os.listdir(SCENES) if f.endswith(".json"))


def main():
    os.makedirs(PREV, exist_ok=True)
    items, skipped = [], []

    for fn in scene_files():
        path = os.path.join(SCENES, fn)
        with open(path, encoding="utf-8") as f:
            scene = json.load(f)
        stype = scene.get("shot")
        spec = B.BY_TYPE.get(stype)
        if not spec or spec.get("status") == "planned" or "file" not in spec:
            skipped.append((fn, stype))
            continue

        stem = os.path.splitext(fn)[0]
        payload = {k: v for k, v in scene.items() if k != "shot"}
        variants = {}
        dur = None

        for theme in THEME_IDS:
            rel, name, d = B.build_from_payload(stype, payload, "%s" % stem, theme_name=theme)
            dur = d
            src = os.path.join(ROOT, rel)
            with open(src, encoding="utf-8") as f:
                html = f.read()
            # preview 深一层，所有 ../runtime/ 与 ../assets/ 补一层
            html = html.replace('"../runtime/', '"../../runtime/').replace(
                "'../runtime/", "'../../runtime/").replace(
                '"../assets/', '"../../assets/').replace(
                "'../assets/", "'../../assets/")
            if "</body>" in html:
                html = html.replace("</body>", (BRIDGE.replace("__DUR__", "%.2f" % dur)) + "</body>")
            else:
                html += BRIDGE.replace("__DUR__", "%.2f" % dur)
            out = os.path.join(PREV, "%s__%s.html" % (stem, theme))
            with open(out, "w", encoding="utf-8") as f:
                f.write(html)
            variants[theme] = "preview/%s__%s.html" % (stem, theme)

        meta = SCENE_META.get(stem, {})
        engine = "blender" if stype == "v3_blender" else "non-blender"
        genre = meta.get("genre") or spec.get("genre") or "opening"
        label = meta.get("label") or (spec.get("title") or stype)
        tag = meta.get("tag") or ("Blender" if engine == "blender" else ("Three.js" if stype == "v3_three" else ("V3" if stype.startswith("v3_") else "V2")))
        parts = extract_title_parts(payload, fallback=label)

        caps = detect_caps(stype)
        module = "brik-v3" if stype in BRIK_V3_TYPES else ("blender-3d" if engine == "blender" else "general")
        # 固定配色模板两套 theme 完全一样，但仍保留 variants 映射兼容旧链接
        items.append({
            "id": stem,
            "type": stype,
            "engine": engine,
            "module": module,
            "genre": genre,
            "label": label,
            "tag": tag,
            "order": meta.get("order", 50),
            "caps": caps,
            "typeName": spec.get("title") or stype,
            "title": "".join(parts).strip() or label,
            "titleParts": parts,
            "mechanism": spec.get("mechanism", ""),
            "bestFor": spec.get("best_for", []),
            "badFor": spec.get("bad_for", []),
            "relations": spec.get("relations", []),
            "dur": round(float(dur or spec.get("dur") or 0), 2),
            "source": "scenes/" + fn,
            "variants": variants,
        })

    genre_order = {g["id"]: i for i, g in enumerate(B.REG.get("genres", []))}
    items.sort(key=lambda x: (genre_order.get(x["genre"], 99), x["order"], x["id"]))

    data = {
        "generated": __import__("datetime").date.today().isoformat(),
        "canvas": B.REG.get("canvas", {"width": 1920, "height": 1080, "fps": 30}),
        "engines": B.REG.get("engines", [
            {"id": "non-blender", "label": "非 Blender"},
            {"id": "blender", "label": "Blender 3D"},
        ]),
        "genres": B.REG.get("genres", []),
        "motions": B.REG.get("motions", []),
        "fxModules": B.REG.get("fx_modules", []),
        "themes": B.REG.get("themes", []),
        "recipes": json.load(open(os.path.join(HERE, "brik_v3_recipes.json"), encoding="utf-8")),
        "types": [{"type": s["type"], "genre": s.get("genre") or "opening",
                   "engine": s.get("engine") or ("blender" if s["type"] == "v3_blender" else "non-blender"),
                   "name": s.get("title") or s["type"],
                   "status": s.get("status"), "dur": s.get("dur")}
                  for s in B.REG["shots"]],
        "items": items,
    }
    with open(os.path.join(GAL, "data.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)

    print("目录 %d 个实例 / %d 套皮肤 → gallery/" % (len(items), len(THEME_IDS)))
    if skipped:
        print("跳过 %d 个（类型未就绪）: %s" % (
            len(skipped), ", ".join("%s(%s)" % s for s in skipped)))


if __name__ == "__main__":
    main()
