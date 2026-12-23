/**
 * 用 CDP 按真实手机视口截图（Chrome headless 的 window-size 最小只有 500，390 会被裁）。
 * 用法：node test/shoot.mjs <url> <宽> <高> <输出png> [--full]
 *   --full  整页高度截图（默认按给定高度截一屏）
 */
import { spawn } from 'node:child_process';
import { writeFileSync } from 'node:fs';

const [url, W = '390', H = '844', out = '/tmp/shot.png', ...rest] = process.argv.slice(2);
const FULL = rest.includes('--full');
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const PORT = 9333 + Math.floor(Math.random() * 200);

const chrome = spawn(CHROME, [
  '--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--allow-file-access-from-files',
  `--user-data-dir=/tmp/cdp-${PORT}`, `--remote-debugging-port=${PORT}`, 'about:blank',
], { stdio: 'ignore' });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function targetUrl() {
  for (let i = 0; i < 40; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${PORT}/json`);
      const list = await r.json();
      const page = list.find((t) => t.type === 'page');
      if (page) return page.webSocketDebuggerUrl;
    } catch (e) { }
    await sleep(150);
  }
  throw new Error('CDP 没起来');
}

const ws = new WebSocket(await targetUrl());
let id = 0;
const waiting = new Map();
ws.addEventListener('message', (ev) => {
  const m = JSON.parse(ev.data);
  if (m.id && waiting.has(m.id)) { waiting.get(m.id)(m); waiting.delete(m.id); }
});
await new Promise((r) => ws.addEventListener('open', r));

function send(method, params = {}) {
  const mid = ++id;
  return new Promise((resolve) => { waiting.set(mid, resolve); ws.send(JSON.stringify({ id: mid, method, params })); });
}

await send('Page.enable');
await send('Emulation.setDeviceMetricsOverride', {
  width: Number(W), height: Number(H), deviceScaleFactor: 2, mobile: true,
  screenWidth: Number(W), screenHeight: Number(H),
});
await send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 });
await send('Page.navigate', { url });
await sleep(2600);   // 等字体、图片、iframe 自适应
const metrics = await send('Page.getLayoutMetrics');
const css = metrics.result.cssContentSize;
const height = FULL ? Math.min(Math.ceil(css.height), 20000) : Number(H);
const shot = await send('Page.captureScreenshot', {
  format: 'png', captureBeyondViewport: FULL,
  clip: { x: 0, y: 0, width: Number(W), height, scale: 1 },
});
writeFileSync(out, Buffer.from(shot.result.data, 'base64'));
console.log(`${out}  ${W}x${height}（视口 ${W}，页面高 ${Math.round(css.height)}）`);
ws.close();
chrome.kill();
process.exit(0);
