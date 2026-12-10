// 量元素框：node engine/probe.mjs build/_gen_x.html 0.5,3.2 '[["#cdA","#cdB"]]'
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadPuppeteer, launchOptions } from '../runtime/deps.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..');
const puppeteer = loadPuppeteer();

const [file, sample, sels] = process.argv.slice(2);
if (!file || !sample || !sels) {
  console.error('用法: node engine/probe.mjs build/_gen_x.html 0.5,3.2 \'[["#id"]]\'');
  process.exit(1);
}
const target = path.resolve(ROOT, file);
const PAGE = '/' + path.relative(ROOT, target).split(path.sep).join('/');
const MIME = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css',
  '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg',
  '.ttf': 'font/ttf', '.wav': 'audio/wav',
};
const server = http.createServer((req, res) => {
  const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) {
    res.writeHead(404); return res.end('nf');
  }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(p).toLowerCase()] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const browser = await puppeteer.launch(launchOptions(1920, 1080));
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
        top: Math.min(...rs.map(x => x.top)), bottom: Math.max(...rs.map(x => x.bottom)),
      } : null;
      return [s, {
        box: [Math.round(r.left), Math.round(r.top), Math.round(r.right), Math.round(r.bottom)],
        h: Math.round(r.height), w: Math.round(r.width),
        ink: ink ? [Math.round(ink.top), Math.round(ink.bottom)] : null,
      }];
    });
  }, t, list);
  console.log('t=' + t);
  for (const [s, v] of rows) console.log('  ' + s.padEnd(10) + JSON.stringify(v));
}
await browser.close();
server.close();
