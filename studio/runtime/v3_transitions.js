/* ============================================================
   v3_transitions.js — 「积木物理 V3」(Brik V3) 专属几何物理转场引擎
   6 套高热度 BUCK × Google / Apple / Linear / Kurzgesagt 风格确定性转场：
     1. pill   — 超级胶囊弹射横扫（红/黄/蓝先行胶囊 + 下一镜底色主胶囊高速冲屏）
     2. blinds — 四色百叶斜切帘（6 条错峰斜切几何彩条波浪闭合）
     3. blocks — 包豪斯积木矩阵翻面（4×3 圆角积木沿对角线弹性波浪铺满）
     4. split  — 双开舞台推门（左右带亮色镶边推门高速合拢撞击）
     5. star   — 星芒花瓣旋转绽放（旋转 8 瓣几何花瓣 + 核心底色爆发）
     6. iris   — 双环弹性圆球铺屏（Google 互补色外环 + 底色内球蓄力爆发）

   100% 确定性：所有动效直接挂载到调用方 paused GSAP timeline，绝无 rAF/随机数，
   且自动兼容所有既有 v3_* 模板的 SHOT.outWipe + SHOT.outWipeType 字段。
   ============================================================ */
(function (global) {
  'use strict';

  const PAL = ['#4285f4', '#ea4335', '#fbbc04', '#34a853'];
  const TYPES = ['pill', 'blinds', 'blocks', 'split', 'star', 'iris'];

  function el(tag, style, parent) {
    const d = document.createElement(tag);
    if (style) Object.assign(d.style, style);
    if (parent) parent.appendChild(d);
    return d;
  }

  function svgEl(tag, attrs, parent) {
    const n = document.createElementNS('http://www.w3.org/2000/svg', tag);
    if (attrs) for (const k in attrs) n.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(n);
    return n;
  }

  /* 挂载任意一种转场到主时间线 tl（从 t0 开始，在 t0 + dur 时 100% 铺满目标色 color；
     若 reveal=true，则随后自动揭幕露出下方下一镜内容，用于专场展示或双镜衔接） */
  function attach(tl, opts) {
    const o = opts || {};
    const stage = o.stage || document.getElementById('stage');
    if (!stage || !global.gsap) return tl;
    const type = TYPES.includes(o.type) ? o.type : 'pill';
    const color = o.color || '#1a73e8';
    const acc1 = o.acc1 || (color === '#fbbc04' ? '#1a73e8' : '#fbbc04');
    const acc2 = o.acc2 || (color === '#ea4335' ? '#34a853' : '#ea4335');
    const acc3 = o.acc3 || (color === '#1a73e8' ? '#34a853' : '#4285f4');
    const t0 = Number(o.at) || 0;
    const dur = Number(o.dur) || 0.72;
    const reveal = !!o.reveal;
    const hold = Number(o.hold) || 0.06;

    const layer = el('div', {
      position: 'absolute', left: '0', top: '0', width: '1920px', height: '1080px',
      overflow: 'hidden', pointerEvents: 'none', zIndex: String(o.zIndex || 60)
    }, stage);

    if (type === 'pill') {
      // 3 条圆头巨型胶囊从左侧高速弹射横扫（先过 2 条撞色，再由主色大胶囊铺满）
      const rows = [
        { bg: acc3, y: -120, h: 520, d: 0.00 },
        { bg: acc1, y: 260,  h: 540, d: 0.05 },
        { bg: acc2, y: 620,  h: 560, d: 0.10 },
      ];
      rows.forEach(r => {
        const p = el('div', {
          position: 'absolute', left: '-2300px', top: r.y + 'px', width: '2200px', height: r.h + 'px',
          borderRadius: '999px', background: r.bg, opacity: '0'
        }, layer);
        tl.fromTo(p, { x: 0, opacity: 1 }, { x: 4350, duration: dur * 0.92, ease: 'expo.inOut', immediateRender: false }, t0 + r.d);
      });
      const main = el('div', {
        position: 'absolute', left: '-2500px', top: '-120px', width: '2460px', height: '1320px',
        borderRadius: '660px', background: color, opacity: '0'
      }, layer);
      tl.fromTo(main, { x: 0, opacity: 1 }, { x: 2440, duration: dur * 0.86, ease: 'expo.inOut', immediateRender: false }, t0 + 0.10);
      if (reveal) {
        tl.to(main, { x: 4680, duration: dur * 0.76, ease: 'expo.inOut' }, t0 + dur + hold);
      }
    } else if (type === 'blinds') {
      // 6 条错峰斜切百叶窗（先行撞色窄条 + 目标色主宽条）
      const count = 6;
      const bandW = 390;
      const bands = [];
      for (let i = 0; i < count; i++) {
        const pre = el('div', {
          position: 'absolute', left: (i * 340 - 160) + 'px', top: '-260px', width: bandW + 'px', height: '1600px',
          background: PAL[i % 4], transform: 'skewX(-14deg) scaleX(0)', transformOrigin: 'left center', opacity: '0'
        }, layer);
        const main = el('div', {
          position: 'absolute', left: (i * 340 - 160) + 'px', top: '-260px', width: (bandW + 24) + 'px', height: '1600px',
          background: color, transform: 'skewX(-14deg) scaleX(0)', transformOrigin: 'left center', opacity: '0'
        }, layer);
        const st = i * 0.045;
        tl.fromTo(pre, { scaleX: 0, opacity: 1 }, { scaleX: 1.06, duration: dur * 0.45, ease: 'power3.inOut', immediateRender: false }, t0 + st)
          .fromTo(main, { scaleX: 0, opacity: 1 }, { scaleX: 1.08, duration: dur * 0.50, ease: 'expo.inOut', immediateRender: false }, t0 + st + 0.08);
        bands.push({ pre, main, st });
      }
      if (reveal) {
        bands.forEach(b => {
          tl.set([b.pre, b.main], { transformOrigin: 'right center' }, t0 + dur + hold)
            .to(b.main, { scaleX: 0, duration: dur * 0.48, ease: 'expo.inOut' }, t0 + dur + hold + b.st)
            .to(b.pre, { scaleX: 0, duration: dur * 0.40, ease: 'power3.inOut' }, t0 + dur + hold + b.st + 0.05);
        });
      }
    } else if (type === 'blocks') {
      // 4×3 包豪斯圆角积木块沿对角线波浪弹性铺满
      const cols = 4, rows = 3;
      const bw = 1920 / cols, bh = 1080 / rows;
      const tiles = [];
      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          const diag = (r + c) * 0.045;
          const flash = el('div', {
            position: 'absolute', left: (c * bw - 4) + 'px', top: (r * bh - 4) + 'px',
            width: (bw + 8) + 'px', height: (bh + 8) + 'px', borderRadius: '44px',
            background: PAL[(r * 3 + c) % 4], opacity: '0', transform: 'scale(0.1)'
          }, layer);
          const tile = el('div', {
            position: 'absolute', left: (c * bw - 4) + 'px', top: (r * bh - 4) + 'px',
            width: (bw + 8) + 'px', height: (bh + 8) + 'px', borderRadius: '0px',
            background: color, opacity: '0', transform: 'scale(0.05)'
          }, layer);
          tl.fromTo(flash, { scale: 0.1, rotation: -12, opacity: 1 }, { scale: 1.08, rotation: 0, duration: dur * 0.42, ease: 'back.out(1.4)', immediateRender: false }, t0 + diag)
            .fromTo(tile, { scale: 0.05, borderRadius: '54px', opacity: 1 }, { scale: 1.04, borderRadius: '0px', duration: dur * 0.46, ease: 'expo.inOut', immediateRender: false }, t0 + diag + 0.08);
          tiles.push({ flash, tile, diag });
        }
      }
      if (reveal) {
        tiles.forEach(item => {
          tl.to([item.tile, item.flash], { scale: 0, borderRadius: '64px', duration: dur * 0.44, ease: 'expo.in' }, t0 + dur + hold + item.diag);
        });
      }
    } else if (type === 'split') {
      // 双开几何舞台推门（带亮黄/蓝描边镶条，高速合拢微弹）
      const left = el('div', {
        position: 'absolute', left: '-1020px', top: '0', width: '1020px', height: '1080px',
        background: color, borderRight: `22px solid ${acc1}`, opacity: '0'
      }, layer);
      const right = el('div', {
        position: 'absolute', left: '1920px', top: '0', width: '1020px', height: '1080px',
        background: color, borderLeft: `22px solid ${acc2}`, opacity: '0'
      }, layer);
      const seam = el('div', {
        position: 'absolute', left: '954px', top: '0', width: '12px', height: '1080px',
        background: '#ffffff', opacity: '0', transform: 'scaleY(0)'
      }, layer);
      tl.fromTo(left, { x: 0, opacity: 1 }, { x: 1002, duration: dur * 0.72, ease: 'expo.inOut', immediateRender: false }, t0)
        .fromTo(right, { x: 0, opacity: 1 }, { x: -1002, duration: dur * 0.72, ease: 'expo.inOut', immediateRender: false }, t0)
        .fromTo(seam, { scaleY: 0, opacity: 1 }, { scaleY: 1, opacity: 0, duration: dur * 0.42, ease: 'power2.out', immediateRender: false }, t0 + dur * 0.56);
      if (reveal) {
        tl.to(left, { x: 0, duration: dur * 0.72, ease: 'expo.inOut' }, t0 + dur + hold)
          .to(right, { x: 0, duration: dur * 0.72, ease: 'expo.inOut' }, t0 + dur + hold);
      }
    } else if (type === 'star') {
      // 8 瓣几何花瓣/星芒旋转绽放（先过 Google 撞色星芒，再由下一镜底色星芒旋满）
      const svg = svgEl('svg', { viewBox: '0 0 1920 1080', width: '1920', height: '1080' }, layer);
      function starPath(cx, cy, rOut, rIn, pts) {
        let d = '';
        for (let i = 0; i < pts * 2; i++) {
          const r = i % 2 === 0 ? rOut : rIn;
          const a = (i * Math.PI) / pts - Math.PI / 2;
          d += (i === 0 ? 'M ' : ' L ') + (cx + Math.cos(a) * r).toFixed(1) + ' ' + (cy + Math.sin(a) * r).toFixed(1);
        }
        return d + ' Z';
      }
      const g1 = svgEl('g', { opacity: '0' }, svg);
      svgEl('path', { d: starPath(960, 540, 140, 82, 8), fill: acc1 }, g1);
      const g2 = svgEl('g', { opacity: '0' }, svg);
      svgEl('path', { d: starPath(960, 540, 140, 88, 8), fill: acc2 }, g2);
      const g3 = svgEl('g', { opacity: '0' }, svg);
      svgEl('path', { d: starPath(960, 540, 140, 118, 8), fill: color }, g3);
      [g1, g2, g3].forEach(g => { g.style.transformOrigin = '960px 540px'; });

      tl.fromTo(g1, { scale: 0.1, rotation: -65, opacity: 1 }, { scale: 18, rotation: 35, duration: dur * 0.78, ease: 'expo.inOut', immediateRender: false }, t0)
        .fromTo(g2, { scale: 0.08, rotation: -45, opacity: 1 }, { scale: 18, rotation: 50, duration: dur * 0.76, ease: 'expo.inOut', immediateRender: false }, t0 + 0.08)
        .fromTo(g3, { scale: 0.05, rotation: -30, opacity: 1 }, { scale: 19, rotation: 60, duration: dur * 0.76, ease: 'expo.inOut', immediateRender: false }, t0 + 0.16);
      if (reveal) {
        tl.to(g3, { scale: 0, rotation: 150, duration: dur * 0.68, ease: 'expo.in' }, t0 + dur + hold)
          .to(g2, { scale: 0, rotation: 140, duration: dur * 0.64, ease: 'expo.in' }, t0 + dur + hold + 0.04)
          .to(g1, { scale: 0, rotation: 130, duration: dur * 0.60, ease: 'expo.in' }, t0 + dur + hold + 0.08);
      }
    } else {
      // iris — 升级版双环弹性圆球铺屏（外圈撞色环 + 中圈纯白高光 + 内核目标色爆发）
      const mkCircle = bg => el('div', {
        position: 'absolute', left: '960px', top: '540px', width: '140px', height: '140px',
        marginLeft: '-70px', marginTop: '-70px', borderRadius: '50%', background: bg, opacity: '0'
      }, layer);
      const c1 = mkCircle(acc1);
      const c2 = mkCircle(acc3);
      const c3 = mkCircle(color);
      tl.fromTo(c1, { scale: 0.15, opacity: 1 }, { scale: 25, duration: dur * 0.76, ease: 'expo.inOut', immediateRender: false }, t0)
        .fromTo(c2, { scale: 0.12, opacity: 1 }, { scale: 25, duration: dur * 0.76, ease: 'expo.inOut', immediateRender: false }, t0 + 0.08)
        .fromTo(c3, { scale: 0.08, opacity: 1 }, { scale: 26, duration: dur * 0.78, ease: 'expo.inOut', immediateRender: false }, t0 + 0.15);
      if (reveal) {
        tl.to(c3, { scale: 0, duration: dur * 0.65, ease: 'expo.in' }, t0 + dur + hold)
          .to(c2, { scale: 0, duration: dur * 0.62, ease: 'expo.in' }, t0 + dur + hold + 0.04)
          .to(c1, { scale: 0, duration: dur * 0.60, ease: 'expo.in' }, t0 + dur + hold + 0.08);
      }
    }

    return tl;
  }

  /* 自动增强所有既有 v3_* 模板：只要 SHOT.outWipe 与 SHOT.outWipeType 存在，
     就自动隐藏旧版单色 #wipe，并在主时间线末尾挂入对应的高阶几何转场 */
  function autoHook() {
    const shot = global.SHOT || {};
    if (!shot.outWipe || !shot.outWipeType) return;
    if (document.getElementById('stage') && document.getElementById('stage').dataset.compositionId === 'v3_transition') return;
    const tls = global.__timelines || {};
    const keys = Object.keys(tls);
    if (!keys.length) return;
    const tl = tls[keys[0]];
    const oldWipe = document.getElementById('wipe');
    if (oldWipe) oldWipe.style.display = 'none';
    const dur = Number(shot.dur) || tl.duration() || 5.0;
    const at = Math.max(0.8, dur - 0.90);
    attach(tl, { type: shot.outWipeType, color: shot.outWipe, at: at, dur: 0.74, reveal: false });
    tl.time(0, false);
  }

  if (document.readyState === 'complete') setTimeout(autoHook, 0);
  else global.addEventListener('load', autoHook);

  global.V3T = { TYPES: TYPES, attach: attach, autoHook: autoHook };
})(window);
