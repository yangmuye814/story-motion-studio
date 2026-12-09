#!/usr/bin/env node
// 版面自动质检：在任意时刻 seek 到指定时间点，检查越界/裁切/重叠/字幕带冲突/字号/空带。
// 这是"每次输出都稳定"的执行者：不靠人眼看帧，规则固定，同样的片子永远同样的结论。
//
//   node qa.mjs --in _gen_x.html --to 26
//   node qa.mjs --in _gen_x.html --to 26 --json out/qa_x.json --dump out/qa_x
//
// 退出码 0 = 只有 warn 或全清；1 = 有 error。

import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { FF, CHROME, loadPuppeteer } from '../runtime/deps.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const HF = path.resolve(HERE, '../build');   // 产物目录
const SRV = path.resolve(HERE, '..');        // 静态服务根：studio/，这样 ../runtime 的样式字体才取得到
const puppeteer = loadPuppeteer();

function argv(a) {
  const o = {};
  for (let i = 0; i < a.length; i++) {
    if (!a[i].startsWith('--')) continue;
    const k = a[i].slice(2), v = a[i + 1];
    if (v === undefined || v.startsWith('--')) o[k] = true; else { o[k] = v; i++; }
  }
  return o;
}
const A = argv(process.argv.slice(2));
const W = Number(A.w || 1920), H = Number(A.h || 1080);
const IN = path.resolve(HF, A.in || 'index.html');
const PAGE = '/' + path.relative(SRV, IN).split(path.sep).join('/');

const MIME = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css',
  '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg',
  '.svg': 'image/svg+xml', '.ttf': 'font/ttf', '.woff2': 'font/woff2', '.wav': 'audio/wav',
};

const server = http.createServer((req, res) => {
  const url = decodeURIComponent(req.url.split('?')[0]);
  if (url === '/favicon.ico') { res.writeHead(204); return res.end(); }
  const p = path.join(SRV, url);
  if (!p.startsWith(SRV) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) {
    res.writeHead(404); return res.end('nf');
  }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(p).toLowerCase()] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const PORT = server.address().port;

const browser = await puppeteer.launch({
  executablePath: CHROME, headless: true,
  args: ['--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--mute-audio',
    '--force-device-scale-factor=1', '--disable-lcd-text', '--font-render-hinting=none',
    `--window-size=${W},${H}`],
  defaultViewport: { width: W, height: H, deviceScaleFactor: 1 },
});
const page = await browser.newPage();
const pageErrs = [];
page.on('pageerror', e => pageErrs.push('pageerror: ' + e.message));
page.on('console', m => { if (m.type() === 'error') pageErrs.push('console: ' + m.text()); });

await page.goto(`http://127.0.0.1:${PORT}${PAGE}`, { waitUntil: 'networkidle0', timeout: 60000 });
await page.evaluate(() => document.fonts.ready);

const meta = await page.evaluate(() => {
  const el = document.querySelector('[data-composition-id]');
  return { duration: el ? Number(el.getAttribute('data-duration')) : 0 };
});
const DUR = Number(A.to || meta.duration || 10);
await page.evaluate(() => {
  window.__seek = t => {
    for (const k in window.__timelines) {
      const x = window.__timelines[k]; x.pause(); x.time(t, false);
    }
    return true;
  };
});

// ---------------------------------------------------------------- 版面规则
// 全部在页面内一次算完，避免逐元素跨进程往返。
function audit() {
  const W = innerWidth, H = innerHeight;
  const EPS = 1.5;

  const cs = el => getComputedStyle(el);
  const rect = el => el.getBoundingClientRect();
  const path = el => {
    const out = [];
    let p = el;
    while (p && p.nodeType === 1 && out.length < 4) {
      out.unshift(p.tagName.toLowerCase() + (p.id ? '#' + p.id
        : (p.className && typeof p.className === 'string'
          ? '.' + p.className.trim().split(/\s+/).slice(0, 2).join('.') : '')));
      p = p.parentElement;
    }
    return out.join('>');
  };
  // 累计可见度：任一层 opacity≈0 就是不可见，不必参与重叠判断
  const visible = el => {
    let p = el;
    while (p && p.nodeType === 1) {
      const s = cs(p);
      if (s.display === 'none' || s.visibility === 'hidden') return false;
      if (parseFloat(s.opacity) < 0.12) return false;
      p = p.parentElement;
    }
    return true;
  };
  const hasDirectText = el =>
    Array.from(el.childNodes).some(n => n.nodeType === 3 && n.textContent.trim().length);

  // 量"字"而不是"盒"：块级元素的盒常常是整行宽，用它判断重叠会把
  // 左标题和右注释这种正常排版判成事故。Range 给出文字真实的着墨范围。
  const ink = el => {
    const rg = document.createRange();
    rg.selectNodeContents(el);
    const rs = [...rg.getClientRects()].filter(x => x.width > 0.5 && x.height > 0.5);
    if (!rs.length) return rect(el);
    const l = Math.min(...rs.map(x => x.left)), t = Math.min(...rs.map(x => x.top));
    const r = Math.max(...rs.map(x => x.right)), b = Math.max(...rs.map(x => x.bottom));
    return { left: l, top: t, right: r, bottom: b, width: r - l, height: b - t };
  };

  // 只取"直接含文字"的元素；纯容器不算，否则卡片和里面的字会被判成重叠
  const texts = [];
  for (const el of document.querySelectorAll('body *')) {
    if (!hasDirectText(el)) continue;
    if (/^(script|style|title)$/i.test(el.tagName)) continue;
    if (!visible(el)) continue;
    const r = ink(el);
    if (r.width < 1 || r.height < 1) continue;
    texts.push({ el, r, fs: parseFloat(cs(el).fontSize), tag: el.tagName.toLowerCase() });
  }

  const issues = [];
  const add = (sev, code, msg) => issues.push({ sev, code, msg });

  // 1) 出画
  for (const t of texts) {
    const r = t.r;
    if (r.left < -EPS || r.top < -EPS || r.right > W + EPS || r.bottom > H + EPS) {
      // 横向滚动容器里的内容不算（本工程没有，保留判断以示区分）
      add('error', 'OFF_CANVAS', `${path(t.el)} 出画 ` +
        `x[${r.left.toFixed(0)},${r.right.toFixed(0)}] y[${r.top.toFixed(0)},${r.bottom.toFixed(0)}]`);
    }
  }

  // 2) 被祖先裁切（版面上最不容易被发现的错：字被切掉一半）
  for (const t of texts) {
    let p = t.el.parentElement;
    while (p && p !== document.body) {
      const s = cs(p);
      if (s.overflow !== 'visible' && s.overflow !== '') {
        const pr = rect(p);
        const r = t.r;
        if (r.left < pr.left - EPS || r.right > pr.right + EPS ||
            r.top < pr.top - EPS || r.bottom > pr.bottom + EPS) {
          add('error', 'CLIPPED', `${path(t.el)} 被 ${path(p)} 裁切（overflow:${s.overflow}）`);
          break;
        }
      }
      p = p.parentElement;
    }
  }

  // 3) 文字互相压住：不同分支、都可见、交集超过小者 38%
  for (let i = 0; i < texts.length; i++) {
    for (let j = i + 1; j < texts.length; j++) {
      const a = texts[i], b = texts[j];
      if (a.el.contains(b.el) || b.el.contains(a.el)) continue;
      if (a.fs < 14 && b.fs < 14) continue;      // 极小字多为装饰，先不判
      const w = Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left);
      const h = Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top);
      if (w <= 0 || h <= 0) continue;
      const inter = w * h;
      const small = Math.min(a.r.width * a.r.height, b.r.width * b.r.height);
      if (small <= 0) continue;
      if (inter / small > 0.38) {
        add('error', 'OVERLAP', `${path(a.el)} × ${path(b.el)} 重叠 ${(inter / small * 100).toFixed(0)}%`);
      }
    }
  }

  // 4) 撞字幕带：字幕可见时，非字幕元素不得进入 y 880–980
  const capsHost = document.getElementById('caps');
  if (capsHost) {
    const capOn = Array.from(capsHost.querySelectorAll('.cap'))
      .some(c => parseFloat(cs(c).opacity) > 0.12);
    if (capOn) {
      const box = { top: 880, bottom: 980, left: 140, right: W - 200 };
      for (const t of texts) {
        if (capsHost.contains(t.el)) continue;
        const r = t.r;
        const yOver = Math.min(r.bottom, box.bottom) - Math.max(r.top, box.top);
        const xOver = Math.min(r.right, box.right) - Math.max(r.left, box.left);
        if (yOver > 6 && xOver > 6) {
          add('error', 'CAP_COLLIDE',
            `${path(t.el)} 进入字幕带 y[${Math.max(r.top, box.top).toFixed(0)},` +
            `${Math.min(r.bottom, box.bottom).toFixed(0)}]`);
        }
      }
    }
  }

  // 5) 字号：1080p 下小于 13px 属于读不出
  const seen = new Set();
  for (const t of texts) {
    if (t.fs >= 13) continue;
    const p = path(t.el);
    if (seen.has(p)) continue;
    seen.add(p);
    add('warn', 'TINY', `${p} 字号 ${t.fs.toFixed(1)}px`);
  }

  return { issues, textCount: texts.length };
}

// ---------------------------------------------------------------- 像素统计
function grayStats(buf) {
  const n = W * H;
  /* 墨量 = 局部细节占比，不是"深色像素占比"。
     做法：按 12px 分块取块内均值，块内偏离均值 >20 级的像素算着墨。
     这样暗色主题的深底、浅色主题的纸纹渐变都不会被当成内容，
     而文字和细线无论深浅都照算 —— 一套阈值同时适用于亮暗两套主题。 */
  const B = 12, DEV = 20;
  const row = new Int32Array(H);
  let ink = 0;
  for (let by = 0; by < H; by += B) {
    for (let bx = 0; bx < W; bx += B) {
      const y1 = Math.min(by + B, H), x1 = Math.min(bx + B, W);
      let sum = 0, cnt = 0;
      for (let y = by; y < y1; y++) for (let x = bx; x < x1; x++) { sum += buf[y * W + x]; cnt++; }
      const m = sum / cnt;
      for (let y = by; y < y1; y++) {
        for (let x = bx; x < x1; x++) {
          if (Math.abs(buf[y * W + x] - m) > DEV) { ink++; row[y]++; }
        }
      }
    }
  }
  // 最长"内部"空带：只统计两端都落在画布内的断裂，
  // 上下边距（贴着 0 或 H）是版式留白，不算缺陷
  let bestLen = 0, bestAt = 0, cur = 0, curAt = 0;
  for (let y = 0; y <= H; y++) {
    const empty = y < H && row[y] < 2;
    if (empty) { if (!cur) curAt = y; cur++; continue; }
    if (cur > bestLen && curAt > 90 && y < H - 90) { bestLen = cur; bestAt = curAt; }
    cur = 0;
  }
  return { ink: ink / n, blankLen: bestLen, blankAt: bestAt };
}

function decode(png) {
  return new Promise((res, rej) => {
    const ff = spawn(FF, ['-v', 'error', '-f', 'image2pipe', '-c:v', 'png', '-i', '-',
      '-vf', 'format=gray', '-f', 'rawvideo', '-'], { stdio: ['pipe', 'pipe', 'pipe'] });
    const chunks = [];
    ff.stdout.on('data', c => chunks.push(c));
    ff.stderr.on('data', () => {});
    ff.on('close', c => c === 0 ? res(Buffer.concat(chunks)) : rej(new Error('ff ' + c)));
    ff.stdin.end(png);
  });
}

// ---------------------------------------------------------------- 采样
const FR = (A.samples ? String(A.samples).split(',').map(Number) : null)
  || [0.06, 0.18, 0.30, 0.42, 0.54, 0.66, 0.78, 0.90].map(f => +(f * DUR).toFixed(2));

const dumpDir = A.dump ? path.resolve(HERE, '..', A.dump) : null;
if (dumpDir) fs.mkdirSync(dumpDir, { recursive: true });

// 入场测量：镜头都是从纸色长出来的，拼片时要把这段空白切掉，
// 否则两个镜头的接缝处会出现近一秒的空画。
async function inkAt(t) {
  await page.evaluate(tt => window.__seek(tt), t);
  await page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
  const png = await page.screenshot({ type: 'png', optimizeForSpeed: true,
    clip: { x: 0, y: 0, width: W, height: H } });
  return grayStats(await decode(png));
}

// 纯排版镜头整幅墨量只有 3%，绝对阈值测不出来。
// 取本镜稳定期的墨量当基准，达到三成就算"已经见到画面"。
async function measureIntro() {
  const ref = (await inkAt(DUR * 0.6)).ink;
  const thr = Math.max(0.006, ref * 0.32);
  for (let t = 0.15; t <= 2.05; t += 0.15) {
    if ((await inkAt(t)).ink >= thr) return +t.toFixed(2);
  }
  return 0;
}
const introAt = A.noIntro ? 0 : await measureIntro();

const results = [];
for (const t of FR) {
  if (t >= DUR) continue;
  await page.evaluate(tt => window.__seek(tt), t);
  await page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
  const lay = await page.evaluate(audit);
  const png = await page.screenshot({ type: 'png', optimizeForSpeed: true,
    clip: { x: 0, y: 0, width: W, height: H } });
  const st = grayStats(await decode(png));
  if (dumpDir) fs.writeFileSync(path.join(dumpDir, `t${String(t).replace('.', '_')}.png`), png);

  // 入场阶段（<1.4s）画面本来就是从纸色长出来的，只判硬缺陷，不判墨量
  const intro = t < 1.4;
  const issues = lay.issues.slice();
  if (!intro && st.ink < 0.004) issues.push({ sev: 'warn', code: 'EMPTY', msg: `墨点 ${(st.ink * 100).toFixed(2)}%，几乎空白` });
  if (!intro && st.ink > 0.62) issues.push({ sev: 'warn', code: 'DENSE', msg: `墨点 ${(st.ink * 100).toFixed(1)}%，过密` });
  if (!intro && st.blankLen > 380) issues.push({ sev: 'note', code: 'BLANK_BAND', msg: `空带 ${st.blankLen}px @y${st.blankAt}` });

  results.push({ t, ink: +(st.ink * 100).toFixed(2), blank: st.blankLen, issues });
}

await browser.close();
server.close();

// ---------------------------------------------------------------- 报告
const grab = sev => results.flatMap(r =>
  r.issues.filter(i => i.sev === sev).map(i => ({ ...i, t: r.t })));
const errs = grab('error'), warns = grab('warn'), notes = grab('note');
// 同一问题在多个时刻重复出现只报一次，记次数
const dedupe = list => {
  const m = new Map();
  for (const i of list) {
    const k = i.code + '|' + i.msg;
    if (!m.has(k)) m.set(k, { ...i, n: 1, ts: [i.t] });
    else { const o = m.get(k); o.n++; o.ts.push(i.t); }
  }
  return [...m.values()];
};
const E = dedupe(errs), Wn = dedupe(warns), Nt = dedupe(notes);

const tag = path.basename(IN);
console.log(`\n质检 ${tag}  ${DUR}s  ${results.length} 帧  入场 ${introAt}s 后才见画面`);
console.log('  时刻  ' + results.map(r => r.t + 's/' + r.ink + '%').join('  '));
if (!E.length && !Wn.length) console.log('  ✓ 硬指标全过');
for (const i of E) console.log(`  ✗ ${i.code} @${i.ts.join(',')}  ${i.msg}${i.n > 1 ? `  ×${i.n}` : ''}`);
for (const i of Wn) console.log(`  ! ${i.code} @${i.ts.join(',')}  ${i.msg}${i.n > 1 ? `  ×${i.n}` : ''}`);
if (Nt.length) console.log('  · 提示  ' + Nt.map(i => `${i.code} ${i.msg} ×${i.n}`).join('；'));

const report = {
  shot: tag, dur: DUR, introAt, frames: results,
  errors: E.map(({ el, ...r }) => r), warns: Wn.map(({ el, ...r }) => r),
  notes: Nt.map(({ el, ...r }) => r),
  pageErrors: [...new Set(pageErrs.filter(e => !/favicon/i.test(e)))],
};
if (A.json) {
  const p = path.resolve(HERE, '..', A.json);
  fs.mkdirSync(path.dirname(p), { recursive: true });
  fs.writeFileSync(p, JSON.stringify(report, null, 2));
}
if (report.pageErrors.length) {
  console.log('  页面错误：\n   ' + report.pageErrors.slice(0, 5).join('\n   '));
}
process.exit(E.length || report.pageErrors.length ? 1 : 0);
