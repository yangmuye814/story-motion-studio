/* 全片共享的小工具：尘埃、逐字、页码。都不参与时间轴，靠 CSS 变量控制。 */
window.BD = {
  dust(host, n = 34, seed = 20261207) {
    if (!host) return;
    const rnd = () => (seed = (seed * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff;
    const pal = ['var(--acc)', 'var(--acc-l)', 'var(--sec)', 'var(--warn)', 'var(--err)'];
    for (let i = 0; i < n; i++) {
      const d = document.createElement('div');
      const sz = 2.0 + rnd() * 3.4, depth = rnd();
      const col = pal[i % pal.length];
      d.style.cssText = 'position:absolute;border-radius:50%;'
        + 'width:' + sz.toFixed(1) + 'px;height:' + sz.toFixed(1) + 'px;'
        + 'left:' + (rnd() * 1920).toFixed(1) + 'px;top:' + (rnd() * 1080).toFixed(1) + 'px;'
        + 'background:color-mix(in srgb,' + col + ' ' + Math.round(32 + depth * 40) + '%,transparent);'
        + 'box-shadow:0 0 ' + (4 + depth * 10).toFixed(1) + 'px color-mix(in srgb,' + col + ' '
        + Math.round(24 + depth * 32) + '%,transparent);opacity:0;';
      host.appendChild(d);
      const dur = 9 + rnd() * 3;
      gsap.to(d, { opacity: 0.24 + depth * 0.42, duration: 1.4, delay: rnd() * 1.8 }, 0);
      gsap.to(d, { y: -(32 + depth * 82), x: (rnd() - 0.5) * 28, duration: dur, ease: 'none' }, 0);
    }
  },

  /* 把文字压进给定的框里：从 max 一路降到 min，直到不再溢出。
     模板里凡是长度不可预知的文字（条目名、标题、标签）都必须过一遍。
     宁可小，不可被裁——被裁的字在成片里等于没写。 */
  fit(el, opts) {
    if (!el) return 0;
    const o = Object.assign({ max: 28, min: 9, h: null, w: null, lineHeight: 1 }, opts || {});
    const host = el.parentElement || el;
    const availH = o.h != null ? o.h : host.clientHeight;
    const availW = o.w != null ? o.w : host.clientWidth;
    el.style.lineHeight = String(o.lineHeight);
    el.style.whiteSpace = 'normal';
    el.style.wordBreak = 'break-all';
    let size = o.max;
    for (; size > o.min; size -= 0.5) {
      el.style.fontSize = size + 'px';
      const r = el.getBoundingClientRect();
      if (r.height <= availH + 0.5 && el.scrollWidth <= availW + 1) break;
    }
    el.style.fontSize = Math.max(o.min, size) + 'px';
    el.dataset.fit = Math.max(o.min, size);
    return Math.max(o.min, size);
  },

  /* 逐字拆开，返回字符节点，供 stagger */
  splitChars(root) {
    const out = [];
    [...root.childNodes].forEach(n => {
      if (n.nodeType === 3) {
        const frag = document.createDocumentFragment();
        for (const ch of n.textContent) {
          if (ch === ' ') { frag.appendChild(document.createTextNode(' ')); continue; }
          const s = document.createElement('span');
          s.className = 'ch'; s.textContent = ch;
          out.push(s); frag.appendChild(s);
        }
        root.replaceChild(frag, n);
      } else if (n.nodeType === 1) out.push(...this.splitChars(n));
    });
    return out;
  }
};
