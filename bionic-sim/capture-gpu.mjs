#!/usr/bin/env node
// Frame-accurate Metal-GPU capture wrapper for bionic-sim (same contract as teardown/sims/capture.mjs,
// adding macOS ANGLE Metal flags so Apple Silicon uses real hardware WebGL2 instead of SwiftShader).
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const SKILL_DIR = '/Users/aeroshariati/.agents/skills/teardown';
const { CHROMIUM, CHROMIUM_ARGS, DIST, FFMPEG, OUT, playwright } = await import(
  pathToFileURL(path.join(SKILL_DIR, 'paths.mjs')).href
);

const { chromium } = playwright();
const argv = process.argv.slice(2);
const name = argv[0];
const opt = (k, d) => {
  const i = argv.indexOf(`--${k}`);
  return i === -1 ? d : argv[i + 1];
};
if (!name) {
  console.error('usage: node bionic-sim/capture-gpu.mjs <name|file.html> [options]');
  process.exit(1);
}

const SEEK = name.endsWith('.html');
const html = SEEK ? path.resolve(name) : path.join(DIST, `${name}.html`);
if (!fs.existsSync(html)) {
  console.error(`missing ${html}`);
  process.exit(1);
}

const [W, H] = opt('size', '1600x900').split('x').map(Number);
const dpr = Number(opt('dpr', 1.2));
const still = opt('still');
const stills = opt('stills');
const out = path.resolve(opt('out', path.join(OUT, still ? 'still.png' : 'out.mp4')));
fs.mkdirSync(path.dirname(out), { recursive: true });

const gpuArgs =
  process.platform === 'darwin'
    ? ['--use-gl=angle', '--use-angle=metal', ...CHROMIUM_ARGS]
    : CHROMIUM_ARGS;

const browser = await chromium.launch({
  executablePath: CHROMIUM,
  args: gpuArgs,
});
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: dpr });
page.on('console', (m) => m.type() === 'error' && console.error('[page]', m.text()));
page.on('pageerror', (e) => console.error('[page error]', e.message));
await page.addInitScript(() => {
  window.__CAPTURE = true;
  window.__SIM_CONFIG = {};
});
await page.goto(pathToFileURL(html).href);
await page.waitForFunction(() => window.SIM && window.SIM.ready, { timeout: 60000 });
await page.evaluate(() => document.fonts.ready);

const info = await page.evaluate(() => {
  const gl = document.createElement('canvas').getContext('webgl2');
  const ext = gl && gl.getExtension('WEBGL_debug_renderer_info');
  return {
    duration: window.SIM.duration,
    fps: window.SIM.fps,
    gpu: ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : 'unknown',
  };
});
console.log(`gpu: ${info.gpu}`);

const draw = (t) => page.evaluate((x) => window.SIM.render(x), t);
const end = Number(opt('to', info.duration));

const stillTimes = (arg) => {
  if (arg === 'beats') {
    const file = path.resolve(opt('timeline'));
    const tl = JSON.parse(fs.readFileSync(file, 'utf8'));
    const ts = [];
    const walk = (v, key) => {
      if (key === 'fps' || key === 'duration') return;
      if (typeof v === 'number') ts.push(v + 0.3);
      else if (Array.isArray(v)) v.forEach((x) => walk(x));
      else if (v && typeof v === 'object') Object.entries(v).forEach(([k, x]) => walk(x, k));
    };
    walk(tl);
    return [0, ...ts];
  }
  if (arg.startsWith('every:')) {
    const step = Number(arg.slice(6));
    const ts = [];
    for (let t = Number(opt('from', 0)); t <= end + 1e-6; t += step) ts.push(t);
    return ts;
  }
  return arg.split(',').map(Number);
};

if (stills) {
  const ts = [...new Set(stillTimes(stills).map((t) => Math.min(Math.max(t, 0), end - 1 / 120).toFixed(2)))]
    .map(Number)
    .sort((a, b) => a - b);
  const dir = out.replace(/\.(png|mp4)$/, '') + '-frames';
  fs.mkdirSync(dir, { recursive: true });
  for (const [i, t] of ts.entries()) {
    await draw(t);
    await page.evaluate((txt) => {
      const el = document.createElement('div');
      el.id = '__t';
      el.textContent = txt;
      el.style.cssText =
        'position:fixed;right:12px;top:12px;z-index:2147483647;font:600 28px monospace;color:#fff;background:rgba(0,0,0,.65);padding:4px 10px;border-radius:4px';
      document.body.appendChild(el);
    }, `t=${t.toFixed(2)}`);
    await page.screenshot({ path: path.join(dir, `${String(i).padStart(3, '0')}.png`) });
    await page.evaluate(() => document.getElementById('__t')?.remove());
  }
  await browser.close();
  const cols = Math.min(ts.length, Number(opt('cols', 4)));
  const sheet = out.endsWith('.png') ? out : out.replace(/\.mp4$/, '') + '-sheet.png';
  const tw = Math.round(W * 0.45);
  const th = Math.round(H * 0.45);
  await new Promise((r) =>
    spawn(
      FFMPEG,
      [
        '-loglevel', 'error', '-y', '-framerate', '1', '-i', path.join(dir, '%03d.png'),
        '-vf', `scale=${tw}:${th},tile=${cols}x${Math.ceil(ts.length / cols)}:padding=4:color=0x333333`,
        '-frames:v', '1', sheet,
      ],
      { stdio: 'inherit' },
    ).on('close', r),
  );
  console.log(`→ ${sheet}  (full frames in ${dir})`);
  process.exit(0);
}

if (still !== undefined) {
  await draw(Number(still));
  await page.screenshot({ path: out });
  await browser.close();
  console.log(`→ ${out}`);
  process.exit(0);
}

const fps = Number(opt('fps', 60));
const from = Number(opt('from', 0));
const frames = Math.round((end - from) * fps);
const ff = spawn(
  FFMPEG,
  [
    '-loglevel', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-',
    '-c:v', 'libx264', '-preset', 'slow', '-crf', String(opt('crf', 16)),
    '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out,
  ],
  { stdio: ['pipe', 'inherit', 'inherit'] },
);

const t0 = Date.now();
for (let i = 0; i < frames; i++) {
  await draw(from + i / fps);
  const buf = await page.screenshot({ type: 'jpeg', quality: 97 });
  if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
  if (i % fps === 0) process.stdout.write(`\r${i}/${frames} frames  ${((Date.now() - t0) / 1000).toFixed(0)} s`);
}
ff.stdin.end();
await new Promise((r) => ff.on('close', r));
await browser.close();
console.log(`\r${frames}/${frames} frames  ${((Date.now() - t0) / 1000).toFixed(0)} s → ${out}`);
