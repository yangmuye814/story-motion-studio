// 量元素框：node kit/probe.mjs _gen_x.html 0.5,3.2 '[["#cdA","#cdB","#eq","#track","#dnote","#fix"]]'
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const HF = path.resolve(HERE, '../hf');
const require = createRequire(path.join(HF, 'package.json'));
const puppeteer = require('puppeteer-core');
const CHROME = process.env.MG_CHROME ||
  'C:/Users/11735/.cache/hyperframes/chrome/chrome-headless-shell/win64-158.0.8127.88/chrome-headless-shell-win64/chrome-headless-shell.exe';

const [file, sample, sels] = process.argv.slice(2);
const PAGE = '/' + path.basename(file);
const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css',
  '.json': 'application/json', '.png': 'image/png', '.ttf': 'font/ttf', '.wav': 'audio/wav' };
const server = http.createServer((req, res) => {
  const p = path.join(HF, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(HF) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end('nf'); }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(p).toLowerCase()] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const browser = await puppeteer.launch({ executablePath: CHROME, headless: true,
  args: ['--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=1'],
  defaultViewport: { width: 1920, height: 1080, deviceScaleFactor: 1 } });
const page = await browser.newPage();
await page.goto(`http://127.0.0.1:${server.address().port}${PAGE}`, { waitUntil: 'networkidle0' });
await page.evaluate(() => document.fonts.ready);

const list = JSON.parse(sels).flat();
for (const t of String(sample).split(',').map(Number)) {
  const rows = await page.evaluate((t, list) => {
    for (const k in window.__timelines) { const x = window.__timelines[k]; x.pause(); x.time(t, false); }
    return list.map(s => {
      const e = document.querySelector(s);
      if (!e) return [s, 'missing'];
      const r = e.getBoundingClientRect();
      const rg = document.createRange(); rg.selectNodeContents(e);
      const rs = [...rg.getClientRects()].filter(x => x.width > .5);
      const ink = rs.length ? {
        top: Math.min(...rs.map(x => x.top)), bottom: Math.max(...rs.map(x => x.bottom))
      } : null;
      return [s, {
        box: [Math.round(r.left), Math.round(r.top), Math.round(r.right), Math.round(r.bottom)],
        h: Math.round(r.height), w: Math.round(r.width),
        ink: ink ? [Math.round(ink.top), Math.round(ink.bottom)] : null
      }];
    });
  }, t, list);
  console.log('t=' + t);
  for (const [s, v] of rows) console.log('  ' + s.padEnd(10) + JSON.stringify(v));
}
await browser.close();
server.close();
