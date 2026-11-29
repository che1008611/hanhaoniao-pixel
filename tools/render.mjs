// 无依赖渲染工具：
//   node tools/render.mjs still  --times 1,2.5 --out out/x.png [--nosub] [--nopost]
//   node tools/render.mjs video  --frames 0-10883 --out out/part0.mp4 [--fps 30] [--nosub] [--nopost]
// 视频模式下多进程各渲各段（互不共享临时目录），最后 ffmpeg concat + mux。
import http from 'node:http';
import { readFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright-core';

const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.woff2': 'font/woff2', '.png': 'image/png', '.m4a': 'audio/mp4', '.wav': 'audio/wav', '.json': 'application/json' };

function serve() {
  return new Promise((res) => {
    const srv = http.createServer(async (req, rsp) => {
      try {
        const p = path.join(ROOT, decodeURIComponent(new URL(req.url, 'http://x').pathname));
        if (!p.startsWith(ROOT) || !existsSync(p)) { rsp.writeHead(404); rsp.end('nf'); return; }
        rsp.writeHead(200, { 'content-type': MIME[path.extname(p)] || 'application/octet-stream', 'cache-control': 'no-store' });
        rsp.end(await readFile(p));
      } catch { rsp.writeHead(500); rsp.end(); }
    });
    srv.listen(0, '127.0.0.1', () => res(srv));
  });
}

const args = process.argv.slice(2);
const mode = args[0];
const get = (k, d) => { const i = args.indexOf('--' + k); return i >= 0 ? args[i + 1] : d; };
const has = (k) => args.includes('--' + k);
const opts = { noSub: has('nosub'), noPost: has('nopost') };

const srv = await serve();
const port = srv.address().port;
const browser = await chromium.launch({ executablePath: CHROME, headless: true });
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
page.on('console', (m) => { if (m.type() === 'error') console.error('[page]', m.text()); });
page.on('pageerror', (e) => console.error('[pageerror]', e.message));
await page.goto(`http://127.0.0.1:${port}/index.html?capture=1`);
await page.waitForFunction('window.ready === true', { timeout: 30000 });

async function renderFrame(t) {
  await page.evaluate((tt, o) => { window.renderAt(tt, o); }, t, opts);
  return page.screenshot({ type: 'png', optimizeForSpeed: true });
}

if (mode === 'still') {
  const times = get('times', '0').split(',').map(Number);
  const out = get('out', 'out/still.png');
  const { writeFile } = await import('node:fs/promises');
  let i = 0;
  for (const t of times) {
    const png = await renderFrame(t);
    const fp = out.replace(/\.png$/, `_${String(++i).padStart(2, '0')}_t${t.toFixed(2)}.png`);
    await writeFile(path.resolve(ROOT, fp), png);
    console.log('wrote', fp, (png.length / 1024).toFixed(0) + 'KB');
  }
} else if (mode === 'video') {
  const [a, b] = get('frames', '0-10883').split('-').map(Number);
  const out = path.resolve(ROOT, get('out', 'out/part.mp4'));
  const fps = Number(get('fps', '30'));
  const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-',
    '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let f = a; f <= b; f++) {
    const png = await renderFrame(f / fps);
    await new Promise((res) => ff.stdin.write(png, res));
    if ((f - a) % 200 === 0) console.log(`frame ${f}/${b}`);
  }
  ff.stdin.end();
  await new Promise((res) => ff.on('close', res));
  console.log('wrote', out);
} else {
  console.error('usage: render.mjs still|video ...');
  process.exit(1);
}

await browser.close();
srv.close();
