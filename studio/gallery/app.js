/* 动效目录的交互层：选条目、切皮肤、控制播放头。
   与预览页之间只走 postMessage，因此跨源、file:// 打开都不会失效。 */
(function () {
  var S = {
    data: null, items: [], genre: 'all', cat: 'all', q: '',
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

  /* ---------- 侧栏 ---------- */
  // 计数按"搜索命中的全集"算，不受分类影响；否则选中某类后其它类会全变 0
  function qMatch(it) {
    if (S.genre !== 'all' && it.genre !== S.genre) return false;
    var q = S.q.trim().toLowerCase();
    if (!q) return true;
    return (it.title + ' ' + it.typeName + ' ' + it.type + ' ' + it.id + ' ' + (it.genre || '')).toLowerCase().indexOf(q) >= 0;
  }
  function counts() {
    var m = {}, all = 0;
    S.items.filter(qMatch).forEach(function (it) { m[it.type] = (m[it.type] || 0) + 1; all++; });
    return { m: m, all: all };
  }

  function renderGenres() {
    var gs = (S.data && S.data.genres) || [];
    var html = '<button data-g="all" class="' + (S.genre === 'all' ? 'on' : '') + '">全部</button>';
    gs.forEach(function (g) {
      html += '<button data-g="' + g.id + '" class="' + (S.genre === g.id ? 'on' : '') + '">' + esc(g.label) + '</button>';
    });
    $('genres').innerHTML = html;
    Array.prototype.forEach.call($('genres').children, function (b) {
      b.onclick = function () {
        if (b.dataset.g === S.genre) return;
        S.genre = b.dataset.g;
        S.cat = 'all';
        renderGenres(); renderList();
      };
    });
  }

  function renderCats() {
    var c = counts(), html = '';
    html += '<div class="cat-item' + (S.cat === 'all' ? ' on' : '') + '" data-cat="all">'
      + '<span class="k"></span>全部实例<span class="n">' + c.all + '</span></div>';
    S.data.types.forEach(function (t) {
      if (!c.m[t.type]) return;
      html += '<div class="cat-item' + (S.cat === t.type ? ' on' : '') + '" data-cat="' + t.type + '">'
        + '<span class="k"></span>' + t.name + '<span class="n">' + c.m[t.type] + '</span></div>';
    });
    $('cats').innerHTML = html;
    Array.prototype.forEach.call($('cats').children, function (el) {
      el.onclick = function () { S.cat = el.dataset.cat; renderCats(); renderList(); };
    });
  }

  function filtered() {
    return S.items.filter(function (it) {
      return qMatch(it) && (S.cat === 'all' || it.type === S.cat);
    });
  }

  function renderList() {
    var list = filtered();
    if (!list.length) { renderCats(); renderItems(); return; }
    renderCats();
    if (!S.cur || list.indexOf(S.cur) < 0) load(list[0]);
    else renderItems();
  }

  // 同类下往往有多个实例（budget 有 film / opex），必须能逐个点
  function renderItems() {
    var list = filtered();
    $('hItems').textContent = '本类实例 · ' + list.length;
    $('items').innerHTML = list.map(function (it) {
      // 只写变体名会出现两个 film（budget/card 各一个），所以带上类型
      var v = it.id.replace('__', '/');
      return '<div class="item' + (it === S.cur ? ' on' : '') + '" data-id="' + it.id + '">'
        + '<span class="v">' + esc(v) + '</span>'
        + '<span class="n">' + String(S.items.indexOf(it) + 1).padStart(2, '0') + '</span></div>';
    }).join('');
    Array.prototype.forEach.call($('items').children, function (el) {
      el.onclick = function () {
        var it = S.items.filter(function (x) { return x.id === el.dataset.id; })[0];
        if (it) load(it);
      };
    });
  }

  function previewUrl(item) {
    var base = item.variants[S.theme] || Object.values(item.variants)[0];
    var qs = '?motion=' + encodeURIComponent(S.motion) + '&fx=' + encodeURIComponent(S.fx.join(','));
    return base + qs;
  }

  function updateRecipe() {
    var el = $('recipe');
    if (el) el.textContent = 'motion=' + S.motion + ' · fx=' + (S.fx.length ? S.fx.join(',') : 'none');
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
    $('cat').textContent = item.typeName;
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
        if (b.dataset.id === S.theme) return;
        S.theme = b.dataset.id;
        renderSkin();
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
        if (b.dataset.id === S.motion) return;
        S.motion = b.dataset.id;
        renderMotion();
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
        var id = b.dataset.id, i = S.fx.indexOf(id);
        if (i >= 0) S.fx.splice(i, 1);
        else S.fx.push(id);
        renderFx();
        reloadPreview();
      };
    });
  }

  $('q').addEventListener('input', function (e) { S.q = e.target.value; renderList(); });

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
  fetch('data.json').then(function (r) { return r.json(); }).then(function (d) {
    S.data = d; S.items = d.items;
    $('sTypes').textContent = d.types.filter(function (t) { return t.status === 'ready'; }).length;
    $('sItems').textContent = d.items.length;
    $('topCount').textContent = String(d.items.length).padStart(2, '0');
    renderGenres(); renderCats(); renderSkin(); renderMotion(); renderFx(); fit();
    var first = S.items.filter(function (x) { return x.type === 'showcase'; })[0] || S.items[0];
    load(first);
  }).catch(function (err) {
    $('title').textContent = '读不到 data.json';
    $('m1').textContent = '先跑 python engine/gallery.py 生成目录，再用 http 打开本页（file:// 下 fetch 会被拦）。';
  });
})();
