// 运行时依赖解析 —— ffmpeg / Chrome / puppeteer-core。
//
// 这个文件是"换一台机器还能跑"的唯一入口：所有路径都按
// 环境变量 → 技能自带 bin/ → 本机常见安装位置 → PATH 的顺序找，
// 不写死某台机器的绝对路径。
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

export const HERE = path.dirname(fileURLToPath(import.meta.url));
const IS_WIN = process.platform === 'win32';

export function firstExisting(list) {
  for (const p of list) {
    try { if (p && fs.existsSync(p)) return p; } catch { /* ignore */ }
  }
  return null;
}

const BIN = path.join(HERE, 'bin');
const EXE = IS_WIN ? '.exe' : '';

/* Python 的 imageio-ffmpeg 附带一份 ffmpeg，本机多半已装（pip 装过绘图/视频库就有）。
   这里顺手找一下，省掉用户配环境变量。 */
function imageioFFmpeg() {
  const home = process.env.USERPROFILE || process.env.HOME || '';
  const roots = [
    path.join(HERE, '..', '..', '.venv', 'Lib'),
    path.join(HERE, '..', '..', '.venv', 'lib'),
    process.env.VIRTUAL_ENV ? path.join(process.env.VIRTUAL_ENV, 'Lib') : '',
    process.env.VIRTUAL_ENV ? path.join(process.env.VIRTUAL_ENV, 'lib') : '',
    process.env.CONDA_PREFIX ? path.join(process.env.CONDA_PREFIX, 'Lib') : '',
    process.env.CONDA_PREFIX ? path.join(process.env.CONDA_PREFIX, 'lib') : '',
    (process.env.APPDATA || '') + '/Python',
    (process.env.LOCALAPPDATA || '') + '/Programs/Python',
    home + '/AppData/Roaming/Python',
    home + '/Library/Python',
    home + '/.local/lib',
    '/opt/homebrew/lib',
    '/usr/local/lib', '/usr/lib/python3/dist-packages',
  ].filter(Boolean);
  for (const r of roots) {
    const direct = path.join(r, 'site-packages/imageio_ffmpeg/binaries');
    for (const dir of [direct]) {
      try {
        const hit = fs.readdirSync(dir).find(f => f.startsWith('ffmpeg') && (IS_WIN ? f.endsWith('.exe') : true));
        if (hit) return path.join(dir, hit);
      } catch { /* next */ }
    }
    let subs = [];
    try { subs = fs.readdirSync(r); } catch { continue; }
    for (const s of subs) {
      const dir = path.join(r, s, 'site-packages/imageio_ffmpeg/binaries');
      let files = [];
      try { files = fs.readdirSync(dir); } catch { continue; }
      const hit = files.find(f => f.startsWith('ffmpeg') && (IS_WIN ? f.endsWith('.exe') : true));
      if (hit) return path.join(dir, hit);
    }
  }
  return null;
}

export const FF = process.env.MG_FFMPEG || firstExisting([
  path.join(BIN, 'ffmpeg' + EXE),
  IS_WIN ? 'C:/Program Files/ffmpeg/bin/ffmpeg.exe' : '/opt/homebrew/bin/ffmpeg',
  IS_WIN ? null : '/usr/local/bin/ffmpeg',
  IS_WIN ? null : '/usr/bin/ffmpeg',
]) || imageioFFmpeg() || 'ffmpeg';

export const FFPROBE = process.env.MG_FFPROBE || firstExisting([
  path.join(BIN, 'ffprobe' + EXE),
  path.dirname(FF) + path.sep + 'ffprobe' + EXE,
]) || 'ffprobe';

/* 优先用 headless-shell：与之前出片的渲染器一致，字体栅格化不会变 */
function headlessShell() {
  const base = (process.env.USERPROFILE || '') + '/.cache/hyperframes/chrome/chrome-headless-shell';
  let subs = [];
  try { subs = fs.readdirSync(base); } catch { return null; }
  for (const v of subs) {
    const p = path.join(base, v, 'chrome-headless-shell-' + (IS_WIN ? 'win64' : 'linux64'),
                         'chrome-headless-shell' + EXE);
    try { if (fs.existsSync(p)) return p; } catch { /* next */ }
  }
  return null;
}

export const CHROME = process.env.MG_CHROME || headlessShell() || firstExisting([
  path.join(BIN, 'chrome-headless-shell' + EXE),
  path.join(BIN, 'chrome' + EXE),
  IS_WIN ? 'C:/Program Files/Google/Chrome/Application/chrome.exe' : null,
  IS_WIN ? 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe' : null,
  IS_WIN ? (process.env.LOCALAPPDATA || '') + '/Google/Chrome/Application/chrome.exe' : null,
  IS_WIN ? 'C:/Program Files/Microsoft/Edge/Application/msedge.exe' : null,
  IS_WIN ? 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe' : null,
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
  '/Applications/Chromium.app/Contents/MacOS/Chromium',
  '/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium', '/usr/bin/chromium-browser',
]) || 'chrome';

/* puppeteer-core 装在 runtime/node_modules；按顺序兜底，允许外置安装 */
export function loadPuppeteer() {
  const roots = [HERE, path.join(HERE, '..'), process.cwd()];
  for (const r of roots) {
    try { return createRequire(path.join(r, 'noop.js'))('puppeteer-core'); } catch { /* next */ }
  }
  throw new Error('缺 puppeteer-core：在 runtime/ 下执行 npm install，或设置 NODE_PATH');
}

export function launchOptions(W, H) {
  return {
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
  };
}
