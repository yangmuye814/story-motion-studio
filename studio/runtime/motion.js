/* ============================================================
   motion.js — 可拆解拼接的「动效配方 + 视觉积木」运行时
   目标：
   1. 动效气质（Motion Preset）与版面模板彻底解耦，4 套配方自由切换：
      - spring    弹性物理活力（默认：蓄力→过冲回弹 back.out，苹果/谷歌发布会感）
      - kinetic   高能节奏卡点（expo.out 凌厉切入、缩放冲击、强光效反馈）
      - playful   轻快科普弹跳（elastic/back 大弹跳 + 微倾入场 + 波浪节奏）
      - editorial 克制编辑部（沉稳 power2.out，纯平面信息图解）
   2. 视觉特效积木（FX Modules）按列表自由开关拼接：
      aurora / glass / grid / particles / sweep / impact
   3. 100% 确定性：所有动效全部挂在调用方主 timeline 上，绝不用独立 rAF 或随机数；
      所有位移动画纯 GPU transform，收尾归位至整数像素，彻底零抖动。
   ============================================================ */
(function (global) {
  'use strict';

  const PRESETS = {
    spring: {
      id: 'spring',
      label: '弹性活力',
      title:  { y: 24, scale: 0.90, rot: 0,    dur: 0.62, stagger: 0.022, ease: 'back.out(1.75)' },
      card:   { y: 34, scale: 0.93, rot: 0,    dur: 0.72, ease: 'back.out(1.55)' },
      pop:    { y: 18, scale: 0.84, rot: 0,    dur: 0.64, ease: 'back.out(1.9)' },
      move:   { ease: 'back.out(1.25)', durMul: 1.0 },
      em:     { scale: 1.08, y: -3, dur: 0.42, ease: 'back.out(2.2)' },
      impact: { scale: 1.05, enabled: true },
      sweep:  { opacity: 0.92, dur: 0.98, enabled: true }
    },
    kinetic: {
      id: 'kinetic',
      label: '高能卡点',
      title:  { y: 32, scale: 0.82, rot: 0,    dur: 0.46, stagger: 0.015, ease: 'expo.out' },
      card:   { y: 46, scale: 0.86, rot: 0,    dur: 0.52, ease: 'expo.out' },
      pop:    { y: 24, scale: 0.74, rot: 0,    dur: 0.48, ease: 'back.out(2.2)' },
      move:   { ease: 'expo.inOut', durMul: 0.78 },
      em:     { scale: 1.14, y: -5, dur: 0.34, ease: 'expo.out' },
      impact: { scale: 1.32, enabled: true },
      sweep:  { opacity: 1.0,  dur: 0.72, enabled: true }
    },
    playful: {
      id: 'playful',
      label: '轻快弹跳',
      title:  { y: 30, scale: 0.76, rot: -5,   dur: 0.76, stagger: 0.028, ease: 'elastic.out(1, 0.58)' },
      card:   { y: 42, scale: 0.88, rot: -2.2, dur: 0.86, ease: 'elastic.out(1, 0.62)' },
      pop:    { y: 24, scale: 0.72, rot: -3.5, dur: 0.84, ease: 'elastic.out(1, 0.54)' },
      move:   { ease: 'back.out(1.65)', durMul: 1.05 },
      em:     { scale: 1.14, y: -6, dur: 0.56, ease: 'elastic.out(1, 0.5)' },
      impact: { scale: 1.15, enabled: true },
      sweep:  { opacity: 0.85, dur: 1.05, enabled: true }
    },
    editorial: {
      id: 'editorial',
      label: '克制编辑',
      title:  { y: 10, scale: 1.0,  rot: 0,    dur: 0.50, stagger: 0.018, ease: 'power2.out' },
      card:   { y: 16, scale: 1.0,  rot: 0,    dur: 0.65, ease: 'power2.out' },
      pop:    { y: 10, scale: 0.98, rot: 0,    dur: 0.50, ease: 'power2.out' },
      move:   { ease: 'power2.inOut', durMul: 1.0 },
      em:     { scale: 1.0,  y: 0,  dur: 0.30, ease: 'power2.out' },
      impact: { scale: 0.75, enabled: false },
      sweep:  { opacity: 0.65, dur: 1.10, enabled: true }
    }
  };

  const ALL_FX = ['aurora', 'glass', 'grid', 'particles', 'sweep', 'impact'];

  function parseQuery() {
    const out = {};
    try {
      const sp = new URLSearchParams(global.location.search || '');
      if (sp.get('motion')) out.motion = sp.get('motion').trim().toLowerCase();
      if (sp.has('fx')) {
        const raw = sp.get('fx').trim();
        out.fx = raw ? raw.split(',').map(s => s.trim().toLowerCase()).filter(Boolean) : [];
      }
    } catch (e) {}
    return out;
  }

  function resolveConfig() {
    const q = parseQuery();
    const injected = global.MOTION_CFG || {};
    const shotCfg = global.SHOT || {};
    const motionId = q.motion || injected.motion || shotCfg.motion || 'spring';
    const preset = PRESETS[motionId] || PRESETS.spring;

    let fxList = q.fx !== undefined ? q.fx
      : (Array.isArray(injected.fx) ? injected.fx
      : (Array.isArray(shotCfg.fx) ? shotCfg.fx : ALL_FX.slice()));
    const fxSet = new Set(fxList.map(s => String(s).toLowerCase()));
    return { motionId: preset.id, preset, fxSet };
  }

  let CFG = resolveConfig();

  function refreshCfg() {
    CFG = resolveConfig();
    MO.id = CFG.motionId;
    MO.preset = CFG.preset;
    applyBodyFlags();
    return CFG;
  }

  function applyBodyFlags() {
    const root = document.documentElement;
    if (!root) return;
    root.dataset.motion = CFG.motionId;
    ALL_FX.forEach(name => {
      root.dataset['fx' + name[0].toUpperCase() + name.slice(1)] = CFG.fxSet.has(name) ? 'on' : 'off';
    });
  }

  const MO = {
    id: CFG.motionId,
    preset: CFG.preset,
    PRESETS: PRESETS,
    ALL_FX: ALL_FX,

    refresh: refreshCfg,

    hasFx(name) {
      return CFG.fxSet.has(String(name).toLowerCase());
    },

    /* 挂载通用 FX 层（撞击环 / 棱镜斜光束），供任意模板按事件点触发 */
    mountFx(stageEl) {
      refreshCfg();
      const host = stageEl || document.getElementById('stage');
      if (global.FX && host) global.FX.mount(host);
      return host;
    },

    /* 标题逐字入场：按动效配方呈现弹性跃升 / 高能切入 / 轻快弹跳 / 克制淡入 */
    titleIn(tl, chars, t, opts) {
      if (!chars || !chars.length) return tl;
      const p = CFG.preset.title;
      const o = opts || {};
      const from = { opacity: 0, y: p.y };
      const to = {
        opacity: 1, y: 0,
        duration: o.dur || p.dur,
        stagger: o.stagger != null ? o.stagger : p.stagger,
        ease: p.ease,
        immediateRender: true,
        force3D: true
      };
      if (p.scale !== 1) { from.scale = p.scale; to.scale = 1; }
      if (p.rot) { from.rotation = p.rot; to.rotation = 0; }
      tl.fromTo(chars, from, to, t);

      /* 标题高亮关键词（em）在收尾瞬间给一次轻盈脉冲，让文字有呼吸和重点感 */
      const ems = document.querySelectorAll('.h1t em, #title em');
      const ep = CFG.preset.em;
      if (ems.length && ep.scale !== 1) {
        const emT = t + Math.min(0.9, chars.length * (to.stagger || 0.02)) + 0.16;
        tl.to(ems, { scale: ep.scale, y: ep.y, duration: ep.dur * 0.48, ease: 'power2.out', force3D: true }, emT)
          .to(ems, { scale: 1, y: 0, duration: ep.dur * 0.72, ease: ep.ease, force3D: true }, emT + ep.dur * 0.48);
      }
      return tl;
    },

    /* 卡片 / 面板入场 */
    cardIn(tl, sel, t, opts) {
      const p = CFG.preset.card;
      const o = opts || {};
      const from = { opacity: 0, y: o.y != null ? o.y : p.y };
      const to = {
        opacity: 1, y: 0,
        duration: o.dur || p.dur,
        ease: o.ease || p.ease,
        immediateRender: false,
        force3D: true
      };
      if (o.stagger != null) to.stagger = o.stagger;
      if (p.scale !== 1) { from.scale = o.scale != null ? o.scale : p.scale; to.scale = 1; }
      if (p.rot) { from.rotation = o.rot != null ? o.rot : p.rot; to.rotation = 0; }
      return tl.fromTo(sel, from, to, t);
    },

    /* 大数字 / 徽章 / 重点结论弹出 */
    pop(tl, sel, t, opts) {
      const p = CFG.preset.pop;
      const o = opts || {};
      const from = { opacity: 0, y: o.y != null ? o.y : p.y };
      const to = {
        opacity: 1, y: 0,
        duration: o.dur || p.dur,
        ease: o.ease || p.ease,
        immediateRender: false,
        force3D: true
      };
      if (o.stagger != null) to.stagger = o.stagger;
      if (p.scale !== 1) { from.scale = o.scale != null ? o.scale : p.scale; to.scale = 1; }
      if (p.rot) { from.rotation = p.rot; to.rotation = 0; }
      return tl.fromTo(sel, from, to, t);
    },

    /* 弹性平移缓动 + 时长倍率（给卡片移位、条目归位用） */
    moveEase() {
      return CFG.preset.move.ease;
    },
    moveDur(base) {
      return Number((base * CFG.preset.move.durMul).toFixed(3));
    },

    /* 事件撞击脉冲环 + 闪光（按 impact 积木开关与动效配方自动调节） */
    impact(tl, t, x, y, opts) {
      if (!MO.hasFx('impact') || !CFG.preset.impact.enabled || !global.FX) return tl;
      const o = Object.assign({ scale: CFG.preset.impact.scale }, opts || {});
      return global.FX.impact(tl, t, x, y, o);
    },

    /* 棱镜斜光扫屏（按 sweep 积木开关自动调节） */
    sweep(tl, t, opts) {
      if (!MO.hasFx('sweep') || !CFG.preset.sweep.enabled || !global.FX) return tl;
      const o = Object.assign({
        opacity: CFG.preset.sweep.opacity,
        dur: CFG.preset.sweep.dur
      }, opts || {});
      return global.FX.sweep(tl, t, o);
    }
  };

  global.MO = MO;
})(window);
