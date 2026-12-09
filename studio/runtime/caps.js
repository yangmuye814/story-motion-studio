/* 字幕：只读时间，不用 tween。
   seek 到任意时刻都得到同一帧，这是长片能批量重渲的前提。 */
window.CAPS = {
  mount(host, lines, opt = {}) {
    if (!host) return { render() {} };
    const fade = opt.fade === undefined ? 0.14 : opt.fade;   // 秒
    host.innerHTML = '';
    const nodes = lines.map(l => {
      const d = document.createElement('div');
      d.className = 'cap';
      d.innerHTML = l.text;
      host.appendChild(d);
      return {
        t0: l.t0,
        t1: l.t1,
        el: d,
        ul: d.querySelector('b'),
        ulDur: l.ulDur === undefined ? 0.45 : l.ulDur
      };
    });

    const clamp01 = v => (v < 0 ? 0 : v > 1 ? 1 : v);

    return {
      render(t) {
        for (const n of nodes) {
          let a = 0;
          if (t >= n.t0 && t <= n.t1) {
            a = Math.min(clamp01((t - n.t0) / fade), clamp01((n.t1 - t) / fade));
          }
          n.el.style.opacity = a.toFixed(3);
          if (n.ul) {
            n.ul.style.setProperty('--ul', clamp01((t - n.t0) / n.ulDur).toFixed(3));
          }
        }
      }
    };
  }
};
