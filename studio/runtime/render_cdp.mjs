#!/usr/bin/env node
// Deterministic HTML -> MP4 renderer, no HyperFrames CLI.
// HyperFrames' CLI calls reg.exe (machine-id for its process lock) which the
// sandbox program blacklist blocks. Rendering itself doesn't need it, so this
// script drives chrome-headless-shell directly over CDP + puppeteer-core.
//
// Usage:
//   node render_cdp.mjs [--in index_fancy.html] [--out ../out/x.mp4]
//        [--fps 30] [--w 1920] [--h 1080] [--from 0] [--to 10]
//        [--crf 16] [--audio path.wav] [--scale 1]

import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { FF, CHROME, loadPuppeteer } from './deps.mjs';
const puppeteer = loadPuppeteer();
const HERE = path.dirname(fileURLToPath(import.meta.url));

function args(argv) {
  const a = {};
  for (let i = 0; i < argv.length; i++) {
    if (!argv[i].startsWith('--')) continue;
    const k = argv[i].slice(2);
    const v = argv[i + 1];
    if (v === undefined || v.startsWith('--')) a[k] = true;
    else { a[k] = v; i++; }
  }
  return a;
}
const A = args(process.argv.slice(2));
const FPS = Number(A.fps || 30);
const W = Number(A.w || 1920);
const H = Number(A.h || 1080);
/* 路径一律相对当前工作目录解析，静态服务以工作目录为根 ——
   这样 HTML 放在 build/、样式字体在 runtime/、成片在 out/ 时，../ 引用仍然成立。 */
const IN = path.resolve(process.cwd(), A.in || 'index.html');
const OUT = path.resolve(process.cwd(), A.out || 'out/cdp_out.mp4');
const CRF = String(A.crf || 16);
const ROOT = fs.existsSync(path.join(path.dirname(IN), 'runtime'))
  ? path.dirname(IN) : process.cwd();
const PAGE = '/' + path.relative(ROOT, IN).split(path.sep).join('/');

const MIME = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript',
  '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.ttf': 'font/ttf',
  '.otf': 'font/otf', '.woff': 'font/woff', '.woff2': 'font/woff2', '.mp4': 'video/mp4',
  '.wav': 'audio/wav', '.wasm': 'application/wasm',
};

// --- static server (file:// breaks font + fetch, so serve over http)
const server = http.createServer((req, res) => {
  const url = decodeURIComponent(req.url.split('?')[0]);
  if (url === '/favicon.ico') { res.writeHead(204); return res.end(); }
  const p = path.join(ROOT, url);
  if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) {
    res.writeHead(404); return res.end('nf');
  }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(p).toLowerCase()] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const PORT = server.address().port;

// --- headless chrome
const browser = await puppeteer.launch({
  executablePath: CHROME,
  headless: true,
  args: [
    '--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
    '--enable-webgl', '--ignore-gpu-blocklist', '--hide-scrollbars', '--mute-audio',
    '--force-device-scale-factor=1', '--disable-lcd-text', '--font-render-hinting=none',
    '--disable-features=CalculateNativeWinOcclusion', '--run-all-compositor-stages-before-draw',
    `--window-size=${W},${H}`,
  ],
  defaultViewport: { width: W, height: H, deviceScaleFactor: 1 },
  protocolTimeout: 120000,     // 单帧超时兜底：宁可报错重试，不要无限等
});
const page = await browser.newPage();
const errs = [];
page.on('pageerror', e => errs.push('pageerror: ' + e.message));
page.on('console', m => { if (m.type() === 'error') errs.push('console: ' + m.text()); });

await page.goto(`http://127.0.0.1:${PORT}${PAGE}`, { waitUntil: 'networkidle0', timeout: 60000 });
await page.evaluate(() => document.fonts.ready);

// discover composition duration + timeline key
const meta = await page.evaluate(() => {
  const el = document.querySelector('[data-composition-id]');
  return {
    id: el && el.getAttribute('data-composition-id'),
    duration: el ? Number(el.getAttribute('data-duration')) : 0,
    keys: Object.keys(window.__timelines || {}),
  };
});
if (!meta.keys.length) throw new Error('no window.__timelines registered');
const TKEY = meta.id && meta.keys.includes(meta.id) ? meta.id : meta.keys[0];
const DUR = Number(A.to || meta.duration || 10);
const FROM = Number(A.from || 0);

// freeze everything that is not timeline-driven too
await page.evaluate(() => {
  window.__seek = (t) => {
    const tl = window.__timelines[Object.keys(window.__timelines)[0]];
    for (const k in window.__timelines) {
      const x = window.__timelines[k];
      x.pause();
      x.time(t, false);
    }
    return !!tl;
  };
});

const frames = Math.round((DUR - FROM) * FPS);
const outDir = path.dirname(OUT);
fs.mkdirSync(outDir, { recursive: true });
const audio = A.audio ? path.resolve(process.cwd(), A.audio) : null;

const ffArgs = ['-y', '-hide_banner', '-loglevel', 'error',
  '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'png', '-i', '-'];
if (audio) ffArgs.push('-i', audio);
ffArgs.push('-c:v', 'libx264', '-preset', 'slow', '-crf', CRF, '-pix_fmt', 'yuv420p',
  '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2,setsar=1',
  '-movflags', '+faststart');
if (audio) ffArgs.push('-c:a', 'aac', '-b:a', '192k', '-shortest');
ffArgs.push(OUT);

const ff = spawn(FF, ffArgs, { stdio: ['pipe', 'inherit', 'inherit'] });
ff.on('error', e => {
  console.error(`\n  ffmpeg 启动失败（${FF}）：${e.message}\n  设 MG_FFMPEG 或把 ffmpeg 放进 runtime/bin/。`);
  process.exit(1);
});
const ffDone = new Promise((res, rej) => ff.on('close', c => c === 0 ? res() : rej(new Error('ffmpeg exit ' + c))));

const t0 = Date.now();
for (let i = 0; i < frames; i++) {
  const t = FROM + i / FPS;
  await page.evaluate(tt => window.__seek(tt), t);
  await page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
  const shot = () => page.screenshot({ type: 'png', optimizeForSpeed: true,
    clip: { x: 0, y: 0, width: W, height: H } });
  let png;
  try { png = await shot(); }
  catch (e) { await new Promise(r => setTimeout(r, 800)); png = await shot(); }
  if (!ff.stdin.write(png)) await new Promise(r => ff.stdin.once('drain', r));
  if (i % 30 === 0) {
    const s = (Date.now() - t0) / 1000;
    process.stdout.write(`\r  frame ${i}/${frames}  ${(i / Math.max(s, .001)).toFixed(1)} fps  ${s.toFixed(0)}s   `);
  }
}
ff.stdin.end();
await ffDone;
await browser.close();
server.close();

const errShown = errs.filter(e => !/favicon/i.test(e));
if (errShown.length) console.log('\n  page errors:\n   ' + [...new Set(errShown)].slice(0, 6).join('\n   '));
const mb = (fs.statSync(OUT).size / 1048576).toFixed(2);
console.log(`\n  ${path.basename(OUT)}  ${frames} frames  ${((Date.now() - t0) / 1000).toFixed(1)}s  ${mb}MB`);
