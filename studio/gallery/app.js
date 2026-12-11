/* 动效目录的交互层：选条目、切皮肤、控制播放头。
   与预览页之间只走 postMessage，因此跨源、file:// 打开都不会失效。 */
(function () {
  var S = {
    data: null, items: [], engine: 'all', genre: 'all', q: '',
    theme: 'dark-2d', motion: 'spring',
    fx: ['aurora', 'glass', 'grid', 'particles', 'sweep', 'impact'],
    cur: null, dur: 0, t: 0, playing: true, speed: 1
  };
  var $ = function (id) { return document.getElementById(id); };
  var ifr = $('ifr'), frame = $('frame'), veil = $('veil');

  var ICON_PAUSE = '<path d="M5 3.5v9M11 3.5v9" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>';
  var ICON_PLAY = '<path d="M5 3.5 12 8 5 12.5z" fill="currentColor" stroke="none"/>';

  function post(m) {
    m.__sm = 'gallery';
    if (ifr.contentWindow) ifr.contentWindow.postMessage(m, '*');
  }

  /* ---------- 缩放：iframe 固定 1920×1080，按容器宽度等比缩 ---------- */
  function fit() {
    var k = frame.clientWidth / 1920;
    ifr.style.transform = 'scale(' + k + ')';
  }
  if (window.ResizeObserver) new ResizeObserver(fit).observe(frame);
  window.addEventListener('resize', fit);

  /* ---------- 侧栏：大类（非 Blender / Blender 3D）× 功能分类 ---------- */
  function textMatch(it) {
    var q = S.q.trim().toLowerCase();
    if (!q) return true;
    var hay = [it.label, it.title, it.typeName, it.type, it.id, it.genre, it.engine, it.module, it.tag,
      it.module === 'brik-v3' ? '积木物理 v3 brik google buck' : '',
      it.engine === 'blender' ? 'blender 3d 棚拍' : '非blender html gsap'].join(' ').toLowerCase();
    return hay.indexOf(q) >= 0;
  }

  function engineMatch(it, eng) {
    if (eng === 'all') return true;
    if (eng === 'brik-v3') return it.module === 'brik-v3';
    return it.engine === eng;
  }

  function genreLabel(id) {
    var gs = (S.data && S.data.genres) || [];
    for (var i = 0; i < gs.length; i++) if (gs[i].id === id) return gs[i].label;
    return id || '—';
  }

  function filtered() {
    return S.items.filter(function (it) {
      if (!textMatch(it)) return false;
      if (!engineMatch(it, S.engine)) return false;
      if (S.genre !== 'all' && it.genre !== S.genre) return false;
      return true;
    });
  }

  function renderEngines() {
    var base = S.items.filter(textMatch);
    var nAll = base.length;
    var nBrik = base.filter(function (x) { return x.module === 'brik-v3'; }).length;
    var nNon = base.filter(function (x) { return x.engine === 'non-blender'; }).length;
    var nBld = base.filter(function (x) { return x.engine === 'blender'; }).length;
    var opts = [
      { id: 'all', label: '全部', n: nAll, cls: '' },
      { id: 'brik-v3', label: '积木物理 V3', n: nBrik, cls: 'is-v3' },
      { id: 'non-blender', label: '非 Blender', n: nNon, cls: '' },
      { id: 'blender', label: 'Blender 3D', n: nBld, cls: 'is-b' }
    ];
    $('engines').innerHTML = opts.map(function (o) {
      return '<button data-e="' + o.id + '" class="eng-btn ' + (o.cls ? o.cls + ' ' : '') + (S.engine === o.id ? 'on' : '') + '">'
        + '<span>' + o.label + '</span><b>' + o.n + '</b></button>';
    }).join('');
    Array.prototype.forEach.call($('engines').children, function (b) {
      b.onclick = function () {
        if (b.dataset.e === S.engine) return;
        S.engine = b.dataset.e;
        if (S.genre !== 'all') {
          var has = S.items.some(function (x) {
            return textMatch(x) && engineMatch(x, S.engine) && x.genre === S.genre;
          });
          if (!has) S.genre = 'all';
        }
        renderSidebar(true);
      };
    });
  }

  function renderGenres() {
    var gs = (S.data && S.data.genres) || [];
    var pool = S.items.filter(function (it) {
      return textMatch(it) && engineMatch(it, S.engine);
    });
    var cnt = {};
    pool.forEach(function (it) { cnt[it.genre] = (cnt[it.genre] || 0) + 1; });

    var html = '<button data-g="all" class="' + (S.genre === 'all' ? 'on' : '') + '">'
      + '<span>全部功能</span><em>' + pool.length + '</em></button>';
    gs.forEach(function (g) {
      var n = cnt[g.id] || 0;
      html += '<button data-g="' + g.id + '" class="' + (S.genre === g.id ? 'on' : '') + (n === 0 ? ' zero' : '') + '"'
        + (n === 0 ? ' disabled' : '') + '><span>' + esc(g.label) + '</span><em>' + n + '</em></button>';
    });
    $('genres').innerHTML = html;
    Array.prototype.forEach.call($('genres').children, function (b) {
      b.onclick = function () {
        if (b.disabled || b.dataset.g === S.genre) return;
        S.genre = b.dataset.g;
        renderSidebar(true);
      };
    });
  }

  function renderItems() {
    var list = filtered();
    var engName = S.engine === 'brik-v3' ? '积木物理 V3' : (S.engine === 'blender' ? 'Blender 3D' : (S.engine === 'non-blender' ? '非 Blender' : '全部'));
    $('hItems').textContent = engName + ' · ' + list.length + ' 项';

    if (!list.length) {
      $('items').innerHTML = '<div class="empty">没有匹配的模板</div>';
      return;
    }

    var gs = (S.data && S.data.genres) || [];
    var showGroups = (S.genre === 'all');
    var html = '';

    function itemRow(it) {
      var isB = it.engine === 'blender';
      var is3 = it.type === 'v3_three';
      var caps = it.caps || { skin: false, motion: false, fx: false };
      var customizable = caps.skin || caps.fx;
      var pillCls = isB ? 'pill-b' : (is3 ? 'pill-3d' : (customizable ? 'pill-mix' : 'pill-v3'));
      var pillTxt = isB ? (S.engine === 'blender' ? (it.tag || 'Blender') : 'Blender') : (customizable ? '可调' : (it.tag || '固定'));
      var capTip = (caps.skin ? '支持浅/深换肤' : '固定配色') + ' · ' + (caps.motion ? '支持切动效' : '固化动效') + ' · ' + (caps.fx ? '支持视觉积木' : '无视觉积木');
      return '<div class="item' + (it === S.cur ? ' on' : '') + (isB ? ' is-b' : '') + '" data-id="' + it.id + '" title="' + esc(capTip) + '">'
        + '<span class="k"></span>'
        + '<span class="v">' + esc(it.label || it.typeName) + '</span>'
        + '<span class="pill ' + pillCls + '">' + esc(pillTxt) + '</span>'
        + '</div>';
    }

    if (showGroups) {
      gs.forEach(function (g) {
        var sub = list.filter(function (x) { return x.genre === g.id; });
        if (!sub.length) return;
        html += '<div class="grp-h"><span>' + esc(g.label) + '</span><i>' + sub.length + '</i></div>';
        html += sub.map(itemRow).join('');
      });
    } else {
      html = list.map(itemRow).join('');
    }

    $('items').innerHTML = html;
    Array.prototype.forEach.call($('items').querySelectorAll('.item'), function (el) {
      el.onclick = function () {
        var it = S.items.filter(function (x) { return x.id === el.dataset.id; })[0];
        if (it) load(it);
      };
    });
  }

  function renderSidebar(autoLoad) {
    renderEngines();
    renderGenres();
    var list = filtered();
    if (autoLoad && list.length && (!S.cur || list.indexOf(S.cur) < 0)) {
      load(list[0]);
    } else {
      renderItems();
    }
  }

  function previewUrl(item) {
    var base = item.variants[S.theme] || Object.values(item.variants)[0];
    var qs = '?motion=' + encodeURIComponent(S.motion) + '&fx=' + encodeURIComponent(S.fx.join(','));
    return base + qs;
  }

  function curCaps() {
    return (S.cur && S.cur.caps) || { skin: false, motion: false, fx: false };
  }

  function applyCapsUI() {
    var c = curCaps();
    // 皮肤开关
    var skinEl = $('skin'), skinLock = $('skinLock');
    if (skinEl) {
      skinEl.classList.toggle('is-disabled', !c.skin);
      Array.prototype.forEach.call(skinEl.children, function (b) { b.disabled = !c.skin; });
    }
    if (skinLock) skinLock.style.display = c.skin ? 'none' : 'inline-flex';

    // 动效气质
    var mg = $('motionGroup'), mb = $('motionBar'), ml = $('motionLock');
    if (mg) mg.classList.toggle('is-disabled', !c.motion);
    if (mb) Array.prototype.forEach.call(mb.children, function (b) { b.disabled = !c.motion; });
    if (ml) ml.style.display = c.motion ? 'none' : 'inline-flex';

    // 视觉积木
    var fg = $('fxGroup'), fb = $('fxBar'), fl = $('fxLock');
    if (fg) fg.classList.toggle('is-disabled', !c.fx);
    if (fb) Array.prototype.forEach.call(fb.children, function (b) { b.disabled = !c.fx; });
    if (fl) fl.style.display = c.fx ? 'none' : 'inline-flex';
  }

  function updateRecipe() {
    var el = $('recipe');
    if (!el) return;
    var c = curCaps();
    var parts = [];
    parts.push(c.skin ? ('skin=' + S.theme) : 'skin=固定配色');
    parts.push(c.motion ? ('motion=' + S.motion) : 'motion=固化');
    parts.push(c.fx ? ('fx=' + (S.fx.length ? S.fx.join(',') : 'none')) : 'fx=不适用');
    el.textContent = parts.join(' · ');
  }

  function reloadPreview() {
    updateRecipe();
    if (!S.cur) return;
    S.t = 0; paint();
    veil.classList.remove('hide');
    ifr.src = previewUrl(S.cur);
  }

  /* ---------- 载入一个条目 ---------- */
  function load(item) {
    S.cur = item; S.t = 0; S.dur = item.dur;
    veil.classList.remove('hide');
    $('idx').textContent = String(S.items.indexOf(item) + 1).padStart(2, '0');
    var ep = $('engPill');
    if (ep) {
      var isB = item.engine === 'blender';
      var isBrik = item.module === 'brik-v3';
      ep.textContent = isB ? 'Blender 3D' : (isBrik ? '积木物理 V3' : '非 Blender');
      ep.className = 'eng-pill ' + (isB ? 'is-b' : (isBrik ? 'is-v3' : 'is-non'));
    }
    $('cat').textContent = genreLabel(item.genre) + ' · ' + (item.label || item.typeName);
    var tc = $('typeCode');
    if (tc) tc.textContent = item.type + (item.tag ? ' · ' + item.tag : '');
    $('title').innerHTML = item.titleParts.map(function (p, i) {
      return i === 1 ? '<em style="font-style:normal;color:var(--accL)">' + esc(p) + '</em>' : esc(p);
    }).join('');
    $('m1').textContent = item.mechanism || '—';
    $('m2').innerHTML = (item.bestFor.length ? item.bestFor : ['—']).map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('');
    $('m3').innerHTML = (item.badFor.length ? item.badFor : ['—']).map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('');
    $('src').textContent = item.source;
    $('rel').textContent = item.relations.length ? item.relations.slice(0, 3).join(' / ') : '—';
    $('dur').textContent = item.dur + 's';
    paint();
    renderItems();
    applyCapsUI();
    updateRecipe();
    ifr.src = previewUrl(item);
  }

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }

  /* ---------- 进度 ---------- */
  function paint() {
    var p = S.dur ? Math.min(1, S.t / S.dur) : 0;
    $('fill').style.width = (p * 100) + '%';
    $('knob').style.left = (p * 100) + '%';
    $('time').textContent = S.t.toFixed(1) + ' / ' + S.dur.toFixed(1);
  }

  function setPlaying(on) {
    S.playing = on;
    $('play').innerHTML = '<svg viewBox="0 0 16 16" aria-hidden="true">' + (on ? ICON_PAUSE : ICON_PLAY) + '</svg>' + (on ? '暂停' : '继续');
  }

  /* ---------- 事件 ---------- */
  window.addEventListener('message', function (e) {
    var d = e.data || {};
    if (d.__sm !== 'gallery') return;
    if (d.cmd === 'ready') {
      S.dur = d.dur || S.dur;
      setTimeout(function () {
        veil.classList.add('hide');
        post({ cmd: 'speed', v: S.speed });
        post({ cmd: 'play' });
        setPlaying(true);
      }, 80);
    } else if (d.cmd === 'tick') {
      S.t = d.t;
      paint();
      if (d.paused && S.playing) setPlaying(false);
    }
  });

  $('play').onclick = function () {
    if (S.playing) { post({ cmd: 'pause' }); setPlaying(false); }
    else { post({ cmd: 'play' }); setPlaying(true); }
  };
  $('replay').onclick = function () {
    post({ cmd: 'reset' });
    setTimeout(function () { post({ cmd: 'play' }); setPlaying(true); }, 40);
  };

  var track = $('track');
  function seekAt(ev) {
    var r = track.getBoundingClientRect();
    var p = Math.max(0, Math.min(1, (ev.clientX - r.left) / r.width));
    S.t = p * S.dur; paint();
    post({ cmd: 'seek', t: S.t });
    setPlaying(false);
  }
  track.addEventListener('pointerdown', function (ev) {
    seekAt(ev);
    track.setPointerCapture(ev.pointerId);
    var move = function (e2) { seekAt(e2); };
    var up = function () {
      track.removeEventListener('pointermove', move);
      track.removeEventListener('pointerup', up);
      post({ cmd: 'play' }); setPlaying(true);
    };
    track.addEventListener('pointermove', move);
    track.addEventListener('pointerup', up);
  });

  // 速度
  var SPEEDS = [1, 1.5, 2];
  $('speed').innerHTML = SPEEDS.map(function (v) {
    return '<button data-v="' + v + '" class="' + (v === 1 ? 'on' : '') + '">' + v + '×</button>';
  }).join('');
  Array.prototype.forEach.call($('speed').children, function (b) {
    b.onclick = function () {
      S.speed = Number(b.dataset.v);
      Array.prototype.forEach.call($('speed').children, function (x) { x.classList.toggle('on', x === b); });
      post({ cmd: 'speed', v: S.speed });
    };
  });

  // 皮肤
  function renderSkin() {
    $('skin').innerHTML = S.data.themes.map(function (t) {
      return '<button data-id="' + t.id + '" class="' + (t.id === S.theme ? 'on' : '') + '">' + t.label + '</button>';
    }).join('');
    Array.prototype.forEach.call($('skin').children, function (b) {
      b.onclick = function () {
        if (b.disabled || !curCaps().skin || b.dataset.id === S.theme) return;
        S.theme = b.dataset.id;
        renderSkin();
        applyCapsUI();
        reloadPreview();
      };
    });
  }

  // 动效配方
  function renderMotion() {
    var list = (S.data && S.data.motions) || [
      { id: 'spring', label: '弹性活力' },
      { id: 'kinetic', label: '高能卡点' },
      { id: 'playful', label: '轻快弹跳' },
      { id: 'editorial', label: '克制编辑' }
    ];
    $('motionBar').innerHTML = list.map(function (m) {
      return '<button data-id="' + m.id + '" title="' + esc(m.note || '') + '" class="' + (m.id === S.motion ? 'on' : '') + '">' + esc(m.label) + '</button>';
    }).join('');
    Array.prototype.forEach.call($('motionBar').children, function (b) {
      b.onclick = function () {
        if (b.disabled || !curCaps().motion || b.dataset.id === S.motion) return;
        S.motion = b.dataset.id;
        renderMotion();
        applyCapsUI();
        reloadPreview();
      };
    });
  }

  // 视觉积木开关
  function renderFx() {
    var mods = (S.data && S.data.fxModules) || [
      { id: 'aurora', label: '极光光场' },
      { id: 'glass', label: '液态玻璃' },
      { id: 'grid', label: '参考网格' },
      { id: 'particles', label: '彩色微尘' },
      { id: 'sweep', label: '棱镜扫光' },
      { id: 'impact', label: '撞击波纹' }
    ];
    $('fxBar').innerHTML = mods.map(function (f) {
      var on = S.fx.indexOf(f.id) >= 0;
      return '<button data-id="' + f.id + '" class="fx-chip' + (on ? ' on' : '') + '"><i></i>' + esc(f.label) + '</button>';
    }).join('');
    Array.prototype.forEach.call($('fxBar').children, function (b) {
      b.onclick = function () {
        if (b.disabled || !curCaps().fx) return;
        var id = b.dataset.id, i = S.fx.indexOf(id);
        if (i >= 0) S.fx.splice(i, 1);
        else S.fx.push(id);
        renderFx();
        applyCapsUI();
        reloadPreview();
      };
    });
  }

  $('q').addEventListener('input', function (e) { S.q = e.target.value; renderSidebar(true); });

  function toggleZen() {
    var on = document.body.classList.toggle('zen');
    $('zen').textContent = on ? '还原' : '放大';
    setTimeout(fit, 0);
  }
  $('zen').onclick = toggleZen;

  document.addEventListener('keydown', function (e) {
    if (e.target.tagName === 'INPUT') return;
    if (e.code === 'Space') { e.preventDefault(); $('play').click(); }
    if (e.code === 'KeyR') $('replay').click();
    if (e.code === 'KeyF') toggleZen();
    if (e.code === 'ArrowRight' || e.code === 'ArrowLeft') {
      var list = filtered();
      var i = list.indexOf(S.cur);
      var n = i + (e.code === 'ArrowRight' ? 1 : -1);
      if (list[n]) { e.preventDefault(); load(list[n]); }
    }
  });

  /* ---------- 启动 ---------- */
  fetch('data.json?v=5', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (d) {
    S.data = d; S.items = d.items;
    var nBld = d.items.filter(function (x) { return x.engine === 'blender'; }).length;
    var nBrik = d.items.filter(function (x) { return x.module === 'brik-v3'; }).length;
    var nNon = d.items.length - nBld;
    if ($('sItems')) $('sItems').textContent = d.items.length;
    if ($('sBrik')) $('sBrik').textContent = nBrik;
    if ($('sNonBlender')) $('sNonBlender').textContent = nNon;
    if ($('sBlender')) $('sBlender').textContent = nBld;
    $('topCount').textContent = String(d.items.length).padStart(2, '0');
    renderSkin(); renderMotion(); renderFx(); fit();
    renderSidebar(false);
    var first = S.items.filter(function (x) { return x.id === 'v3_hook__brand'; })[0] || S.items[0];
    load(first);
  }).catch(function (err) {
    $('title').textContent = '读不到 data.json';
    $('m1').textContent = '先跑 python engine/gallery.py 生成目录，再用 http 打开本页（file:// 下 fetch 会被拦）。';
  });
})();
