/* ============================================================
   fx.js — 融合特效层的动效接线
   约束（来自 story-motion-studio/motion-quality）：
   · 只操作已存在的时间轴，不新建第二条
   · 不做循环漂浮、循环发光、循环旋转
   · 所有事件特效在事件点触发一次，随后停住
   ============================================================ */
(function (global) {
  'use strict';

  const FX = {};

  /* ---------- 注入装饰节点 ----------
     host：一个 position:absolute;inset:0 的容器（通常 #fx 或 #stage） */
  FX.mount = function (host) {
    if (!host || host.dataset.fxMounted) return host;
    host.dataset.fxMounted = '1';
    const add = (cls, id) => {
      const d = document.createElement('div');
      d.className = cls;
      if (id) d.id = id;
      host.appendChild(d);
      return d;
    };
    add('fx-dot', 'fxDot');
    add('fx-fiber', 'fxFiber');
    add('fx-sheen', 'fxSheen');
    add('fx-beam', 'fxBeam1');
    add('fx-beam narrow', 'fxBeam2');
    const spark = add('fx-spark', 'fxSpark');
    const r1 = add('fx-ring violet', 'fxRing1');
    const r2 = add('fx-ring teal', 'fxRing2');
    const wipe = add('fx-wipe', 'fxWipe');
    return host;
  };

  /* ---------- 落纸：网点与纤维缓慢显影一次 ---------- */
  FX.paper = function (tl, t, o) {
    o = o || {};
    tl.to('#fxDot', { opacity: o.dot != null ? o.dot : .5, duration: o.dur || 1.6, ease: 'power2.out' }, t)
      .to('#fxFiber', { opacity: o.fiber != null ? o.fiber : .8, duration: o.dur || 1.6, ease: 'power2.out' }, t);
    return tl;
  };

  /* ---------- 斜光扫过：从 -600 到屏外，单程，不来回 ---------- */
  FX.sweep = function (tl, t, o) {
    o = o || {};
    const from = o.from != null ? o.from : -700;
    const to = o.to != null ? o.to : 2100;
    const dur = o.dur || 1.1;
    const id = o.narrow ? '#fxBeam2' : '#fxBeam1';
    tl.set(id, { x: from, y: o.y || 0, opacity: 0 }, t)
      .to(id, { opacity: o.opacity != null ? o.opacity : .9, duration: .18, ease: 'power1.out' }, t)
      .to(id, { x: to, duration: dur, ease: 'power2.inOut' }, t)
      .to(id, { opacity: 0, duration: .26, ease: 'power1.in' }, t + dur - .26);
    return tl;
  };

  /* ---------- 撞击：色散双环 + 横向亮闪 ----------
     x/y 是 #stage 坐标系里的像素点 */
  FX.impact = function (tl, t, x, y, o) {
    o = o || {};
    const scale = o.scale || 1;
    tl.set(['#fxRing1', '#fxRing2', '#fxSpark'], { x: x, y: y, opacity: 0 }, t)
      .fromTo('#fxRing1', { scale: .5 * scale, opacity: .95 },
        { scale: 1.9 * scale, opacity: 0, duration: .62, immediateRender: false, ease: 'power2.out' }, t)
      .fromTo('#fxRing2', { scale: .42 * scale, opacity: .8 },
        { scale: 1.62 * scale, opacity: 0, duration: .7, immediateRender: false, ease: 'power2.out' }, t + .05)
      .fromTo('#fxSpark', { scaleX: .2, opacity: 0 },
        { scaleX: 1, opacity: 1, duration: .1, immediateRender: false, ease: 'power1.out' }, t)
      .to('#fxSpark', { scaleX: 1.7, opacity: 0, duration: .34, ease: 'power2.out' }, t + .1);
    return tl;
  };

  /* ---------- 镜间擦除：斜切盖过再退出 ----------
     只做「盖住」这一步，下一镜接自己的入场 */
  FX.wipeOut = function (tl, t, o) {
    o = o || {};
    tl.set('#fxWipe', { xPercent: -105, opacity: 1 }, t)
      .to('#fxWipe', { xPercent: 8, duration: o.dur || .46, ease: 'power2.in' }, t);
    return tl;
  };

  /* ---------- 玻璃卡：批量补 .fx-edge 棱线 ---------- */
  FX.glaze = function (sel) {
    document.querySelectorAll(sel || '.fx-glass').forEach(function (el) {
      if (el.querySelector('.fx-edge')) return;
      const e = document.createElement('div');
      e.className = 'fx-edge';
      el.insertBefore(e, el.firstChild);
    });
  };

  global.FX = FX;
})(window);
