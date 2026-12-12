/* 动效目录的交互层：选条目、切皮肤、控制播放头。
   与预览页之间只走 postMessage，因此跨源、file:// 打开都不会失效。 */
(function () {
  var S = {
    data: null, items: [], engine: 'brik-v3', genre: 'all', q: '',
    theme: 'dark-2d', motion: 'spring',
    fx: ['aurora', 'glass', 'grid', 'particles', 'sweep', 'impact'],
    cur: null, dur: 0, t: 0, playing: true, speed: 1,
    storyboard: []
  };
  var WIPES = ['pill', 'blinds', 'blocks', 'split', 'star', 'iris'];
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
      { id: 'brik-v3', label: '积木物理 V3', n: nBrik, cls: 'is-v3' },
      { id: 'all', label: '全部', n: nAll, cls: '' },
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

  /* ---------- V3 自由组合编排台 ---------- */
  function findItem(id) {
    for (var i = 0; i < S.items.length; i++) if (S.items[i].id === id) return S.items[i];
    return null;
  }

  function buildExportScript() {
    var beats = S.storyboard.map(function (b, idx) {
      var it = findItem(b.id);
      var obj = { shot: it ? it.type : b.id.split('__')[0], dur: it ? it.dur : 5.0 };
      if (idx < S.storyboard.length - 1 && b.wipe) obj.outWipeType = b.wipe;
      obj._example = it ? it.source : ('scenes/' + b.id + '.json');
      return obj;
    });
    return {
      slug: 'my_brik_v3_film',
      title: '我的积木物理 V3 自由组合视频',
      theme: 'paper-violet',
      motion: S.motion || 'spring',
      beats: beats
    };
  }

  function renderComposer() {
    var strip = $('compStrip'), stat = $('compStat');
    if (!strip) return;
    var totalDur = 0;
    S.storyboard.forEach(function (b) { var it = findItem(b.id); totalDur += it ? Number(it.dur || 5) : 5; });
    if (stat) stat.textContent = S.storyboard.length + ' 镜 · ' + totalDur.toFixed(1) + 's';
    if (!S.storyboard.length) {
      strip.innerHTML = '<span class="comp-empty">点击上方「+ 加入组合」或从下拉框选一套题材配方，自由增删顺序与切换转场</span>';
      return;
    }
    strip.innerHTML = S.storyboard.map(function (b, i) {
      var it = findItem(b.id);
      var lbl = it ? (it.label || it.typeName) : b.id;
      var wipeHtml = i < S.storyboard.length - 1
        ? '<button class="comp-wipe" data-i="' + i + '" title="点击轮换出口几何转场">' + esc(b.wipe || 'pill') + ' →</button>'
        : '';
      return '<div class="comp-chip' + (it && it === S.cur ? ' on' : '') + '">'
        + '<span class="cc-n">' + (i + 1) + '</span>'
        + '<button class="cc-lbl" data-id="' + esc(b.id) + '">' + esc(lbl) + '</button>'
        + '<button class="cc-x" data-i="' + i + '" title="移除">×</button>'
        + '</div>' + wipeHtml;
    }).join('');
    Array.prototype.forEach.call(strip.querySelectorAll('.cc-lbl'), function (el) {
      el.onclick = function () { var it = findItem(el.dataset.id); if (it) load(it); };
    });
    Array.prototype.forEach.call(strip.querySelectorAll('.cc-x'), function (el) {
      el.onclick = function () { S.storyboard.splice(Number(el.dataset.i), 1); renderComposer(); };
    });
    Array.prototype.forEach.call(strip.querySelectorAll('.comp-wipe'), function (el) {
      el.onclick = function () {
        var idx = Number(el.dataset.i);
        var curW = S.storyboard[idx].wipe || 'pill';
        S.storyboard[idx].wipe = WIPES[(WIPES.indexOf(curW) + 1) % WIPES.length];
        renderComposer();
      };
    });
  }

  function initComposer(recipes) {
    var sel = $('recipePick');
    if (sel && recipes && recipes.length) {
      sel.innerHTML = '<option value="">⚡ 一键载入题材配方 (' + recipes.length + ' 套)...</option>'
        + recipes.map(function (r) { return '<option value="' + esc(r.id) + '">' + esc(r.name) + '（' + esc(r.desc) + '）</option>'; }).join('');
      sel.onchange = function () {
        var rid = sel.value;
        if (!rid) return;
        for (var i = 0; i < recipes.length; i++) {
          if (recipes[i].id === rid) {
            S.storyboard = recipes[i].beats.map(function (b) { return { id: b.id, wipe: b.wipe || '' }; });
            renderComposer();
            var first = findItem(S.storyboard[0].id);
            if (first) load(first);
            break;
          }
        }
      };
      // 默认预载一套论文/科普配方，让用户一眼看到自由组合能力
      S.storyboard = recipes[0].beats.map(function (b) { return { id: b.id, wipe: b.wipe || '' }; });
    }
    if ($('addBeat')) {
      $('addBeat').onclick = function () {
        if (!S.cur) return;
        if (S.storyboard.length && !S.storyboard[S.storyboard.length - 1].wipe) {
          S.storyboard[S.storyboard.length - 1].wipe = WIPES[(S.storyboard.length - 1) % WIPES.length];
        }
        S.storyboard.push({ id: S.cur.id, wipe: '' });
        renderComposer();
      };
    }
    if ($('compClear')) $('compClear').onclick = function () { S.storyboard = []; if (sel) sel.value = ''; renderComposer(); };
    if ($('compCopy')) {
      $('compCopy').onclick = function () {
        var txt = JSON.stringify(buildExportScript(), null, 2);
        if (navigator.clipboard) navigator.clipboard.writeText(txt);
        var b = $('compCopy'); b.textContent = '已复制 ✓'; setTimeout(function () { b.textContent = '复制剧本 JSON'; }, 1400);
      };
    }
    if ($('compDl')) {
      $('compDl').onclick = function () {
        var blob = new Blob([JSON.stringify(buildExportScript(), null, 2)], { type: 'application/json' });
        var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'my_brik_v3_film.json'; a.click();
      };
    }
    renderComposer();
  }

  /* ---------- 启动 ---------- */
  fetch('data.json?v=9', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (d) {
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
    initComposer(d.recipes || []);
    renderSidebar(false);
    var first = S.items.filter(function (x) { return x.id === 'v3_hook__brand'; })[0] || S.items[0];
    load(first);
  }).catch(function (err) {
    $('title').textContent = '读不到 data.json';
    $('m1').textContent = '先跑 python engine/gallery.py 生成目录，再用 http 打开本页（file:// 下 fetch 会被拦）。';
  });
})();
