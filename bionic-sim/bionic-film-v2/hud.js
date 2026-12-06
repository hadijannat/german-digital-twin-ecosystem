// Overlay for the v2 films: 4:5 (900 x 1125 CSS px) and 16:9 (1600 x 900), both captured at dpr 1.2.
// No cards: type sits on the stage. A segmented timeline on top, one headline and three figures below,
// and up to four leader-line labels. Every style is a pure function of t, so capture can seek anywhere.
import { BEATS, DURATION, clamp, lerp } from '../bionic-shared/kin.js';

const easeOut = (x) => 1 - Math.pow(1 - clamp(x), 3);

const CSS = `
.h2 { position:absolute; inset:0; pointer-events:none; overflow:hidden; z-index:10;
  font-family:'Inter',-apple-system,sans-serif; color:var(--ink); -webkit-font-smoothing:antialiased; }
.h2 * { box-sizing:border-box; }
.h2-scrim { position:absolute; left:0; right:0; bottom:0; height:500px;
  background:linear-gradient(to top, var(--page) 0%, var(--page) 50%, transparent 100%); }
.h2-scrim.t { top:0; bottom:auto; height:190px;
  background:linear-gradient(to bottom, var(--page) 0%, var(--page) 34%, transparent 100%); }
.h2-svg, .h2-cos { position:absolute; inset:0; width:100%; height:100%; }
.h2-top { position:absolute; top:30px; left:38px; right:38px; }
.h2-segs { display:flex; gap:6px; }
.h2-seg { height:4px; border-radius:99px; background:var(--line); overflow:hidden; }
.h2-seg i { display:block; height:100%; width:0; border-radius:99px; background:var(--ink); }
.h2-bar { display:flex; justify-content:space-between; align-items:baseline; margin-top:14px;
  font:700 16px/1 'JetBrains Mono',monospace; letter-spacing:.13em; text-transform:uppercase; }
.h2-mark { color:var(--dim); }
.h2-idx b { font-weight:700; }
.h2-idx span { color:var(--dim); }
.h2-bot { position:absolute; left:38px; right:38px; bottom:46px; }
.h2-kick { font:700 19px/1 'JetBrains Mono',monospace; letter-spacing:.17em; text-transform:uppercase; }
.h2-head { margin:13px 0 0; font:760 54px/1.03 'Inter',sans-serif; letter-spacing:-.036em; }
.h2-kpis { display:flex; gap:34px; margin-top:22px; padding-top:17px; border-top:1px solid var(--line); }
.h2-kpi-v { font:720 38px/1 'Inter',sans-serif; letter-spacing:-.03em; font-variant-numeric:tabular-nums; white-space:nowrap; }
.h2-kpi-v small { font-size:.62em; font-weight:600; color:var(--dim); letter-spacing:-.01em; }
.h2-kpi-k { margin-top:7px; font:600 17px/1.15 'Inter',sans-serif; letter-spacing:.04em; text-transform:uppercase; color:var(--dim); white-space:nowrap; }
.h2-co { position:absolute; padding:9px 14px 10px; border-radius:10px; background:var(--chip);
  backdrop-filter:blur(10px); border-left:3px solid var(--accent); white-space:nowrap; }
.h2-co.r { border-left:0; border-right:3px solid var(--accent); text-align:right; }
.h2-co-t { font:700 26px/1.12 'Inter',sans-serif; letter-spacing:-.018em; }
.h2-co-s { margin-top:3px; font:500 19px/1.2 'Inter',sans-serif; color:var(--ink); opacity:.82; }
/* 16:9: the text is a left column, the machine sits right of it. */
.h2.w .h2-scrim { top:0; right:auto; width:900px; height:auto;
  background:linear-gradient(to right, var(--page) 0%, var(--page) 64%, transparent 100%); }
.h2.w .h2-scrim.t { right:0; bottom:auto; width:auto; height:150px;
  background:linear-gradient(to bottom, var(--page) 0%, var(--page) 34%, transparent 100%); }
.h2.w .h2-top { left:48px; right:48px; }
.h2.w .h2-bot { left:48px; right:auto; width:710px; bottom:84px; }
.h2.w .h2-kick { font-size:22px; }
.h2.w .h2-head { font-size:70px; margin-top:16px; }
.h2.w .h2-kpis { margin-top:28px; padding-top:20px; }
.h2.w .h2-kpi-v { font-size:46px; }
.h2.w .h2-bar { font-size:17px; }
`;

export function createHud(app, L, COPY) {
  const style = document.createElement('style');
  style.textContent = CSS;
  document.head.appendChild(style);

  const root = document.createElement('div');
  // Fixed per film: 16:9 (1600 x 900) or 4:5 (900 x 1125).
  const wide = window.innerWidth / window.innerHeight > 1.05;
  root.className = wide ? 'h2 w' : 'h2';
  for (const k of ['ink', 'dim', 'line', 'chip', 'page']) root.style.setProperty(`--${k}`, L[k]);
  root.innerHTML = `
    <div class="h2-scrim"></div><div class="h2-scrim t"></div>
    <svg class="h2-svg"></svg>
    <div class="h2-cos">${'<div class="h2-co"><div class="h2-co-t"></div><div class="h2-co-s"></div></div>'.repeat(4)}</div>
    <div class="h2-top">
      <div class="h2-segs">${BEATS.map((b, i) => {
        const len = (BEATS[i + 1]?.at ?? DURATION) - b.at;
        return `<div class="h2-seg" style="flex:${len}"><i></i></div>`;
      }).join('')}</div>
      <div class="h2-bar"><span class="h2-mark">The German Digital Twin Ecosystem</span><span class="h2-idx"></span></div>
    </div>
    <div class="h2-bot">
      <div class="h2-kick"></div>
      <h1 class="h2-head"></h1>
      <div class="h2-kpis"></div>
    </div>`;
  app.appendChild(root);

  const $ = (s) => root.querySelector(s);
  const svg = $('.h2-svg');
  const fills = [...root.querySelectorAll('.h2-seg i')];
  const cos = [...root.querySelectorAll('.h2-co')];
  const idx = $('.h2-idx');
  const kick = $('.h2-kick');
  const head = $('.h2-head');
  const kpis = $('.h2-kpis');
  let shown = '';
  let kpiEls = [];

  // Label rails: in 16:9 the left rail starts right of the text column.
  const ML = wide ? 760 : 34;
  const MR = wide ? 48 : 34;

  const update = ({ t, beat, pose, project, w, h }) => {
    const i = BEATS.indexOf(beat);
    const c = COPY[beat.id];
    const len = (BEATS[i + 1]?.at ?? DURATION) - beat.at;
    const u = t - beat.at;
    const last = i === BEATS.length - 1;
    // Frame 0 is the thumbnail, so the first beat is already fully in.
    const inAt = (delay) => (i === 0 ? 1 : easeOut((u - delay) / 0.45));
    const out = last ? 1 : 1 - clamp((u - (len - 0.2)) / 0.2);

    root.style.setProperty('--accent', c.accent);
    if (shown !== beat.id) {
      shown = beat.id;
      kick.textContent = c.kicker;
      kick.style.color = c.accent;
      head.innerHTML = c.headline;
      idx.innerHTML = beat.focus ? `<b>0${beat.focus}</b><span> / 05</span>` : '';
      kpis.innerHTML = c.kpis
        .map(() => '<div class="h2-kpi"><div class="h2-kpi-v"></div><div class="h2-kpi-k"></div></div>')
        .join('');
      kpiEls = [...kpis.children];
      c.kpis.forEach((k, j) => (kpiEls[j].lastChild.textContent = k.k));
    }

    fills.forEach((f, j) => {
      const b0 = BEATS[j].at;
      const b1 = BEATS[j + 1]?.at ?? DURATION;
      f.style.width = `${(clamp((t - b0) / (b1 - b0)) * 100).toFixed(2)}%`;
      f.style.background = j === i ? c.accent : '';
    });

    const rise = (el, k) => {
      el.style.opacity = (k * out).toFixed(3);
      el.style.transform = `translateY(${((1 - k) * 22).toFixed(2)}px)`;
    };
    rise(kick, inAt(0));
    rise(head, inAt(0.06));
    kpis.style.opacity = (inAt(0.14) * out).toFixed(3);
    c.kpis.forEach((k, j) => {
      const a = inAt(0.18 + 0.09 * j);
      rise(kpiEls[j], a);
      // Only a figure with a real starting value counts (Catena-X 182 -> 1,069). Everything else is shown
      // at its true value from the first visible frame, so no paused frame ever shows a wrong number.
      const v = typeof k.v === 'number'
        ? Math.round(k.from === undefined ? k.v : lerp(k.from, k.v, easeOut((u - 0.5) / 1.3))).toLocaleString('en-US')
        : k.v;
      kpiEls[j].firstChild.innerHTML = v + (k.unit ? `<small> ${k.unit}</small>` : '');
    });

    // Leader-line labels on two margin rails, sorted by height so leaders never cross.
    const rails = { left: [], right: [] };
    for (const a of pose.anchors) {
      const text = c.labels?.[a.id];
      const p = text && project(...a.pos);
      if (!p || p[0] < (wide ? ML : 20) || p[0] > w - 20 || p[1] < 90 || p[1] > h - (wide ? 40 : 330)) continue;
      rails[a.side].push({ text, px: p[0], py: p[1] });
    }
    const minY = 104;
    const maxY = h - (wide ? 110 : 400);
    const GAP = 16;
    let n = 0;
    let lines = '';
    for (const side of ['left', 'right']) {
      const right = side === 'right';
      const M = right ? MR : ML;
      const items = rails[side].sort((a, b) => a.py - b.py);
      // Pass 1: fill and measure each label, then decide where it wants to sit.
      let cursor = minY;
      for (const it of items) {
        const el = (it.el = cos[n + items.indexOf(it)]);
        el.className = right ? 'h2-co r' : 'h2-co';
        el.firstChild.textContent = it.text[0];
        el.lastChild.textContent = it.text[1];
        el.style.display = 'block';
        el.style.transform = 'none';
        it.bw = el.offsetWidth;
        it.bh = el.offsetHeight;
        it.bx = right ? w - M - it.bw : M + it.bw;
        // A part that sits under its own label would hide the dot: lift the label clear and drop the leader down.
        it.under = right ? it.px > it.bx - 26 : it.px < it.bx + 26;
        const want = it.under ? it.py - it.bh - 46 : it.py - it.bh / 2 - (it.text[2] ?? 0);
        it.y = Math.max(cursor, Math.min(maxY, want));
        // Pushed down onto its own part by the label above: sit below the part instead, leader going up.
        if (it.under && it.y + it.bh > it.py - 12) it.y = Math.max(cursor, it.py + 40);
        cursor = it.y + it.bh + GAP;
      }
      const over = items.length ? items[items.length - 1].y - maxY : 0;
      for (const it of items) {
        if (over > 0) it.y = Math.max(minY, it.y - over);
        const el = it.el;
        const a = easeOut((u - 0.55 - 0.2 * n) / 0.4) * out;
        n++;
        el.style.top = `${it.y.toFixed(1)}px`;
        el.style.left = right ? 'auto' : `${M}px`;
        el.style.right = right ? `${M}px` : 'auto';
        el.style.opacity = a.toFixed(3);
        el.style.transform = `translateX(${((1 - a) * (right ? 14 : -14)).toFixed(2)}px)`;
        let pts;
        let L1;
        if (it.under) {
          const x0 = Math.min(Math.max(it.px, right ? it.bx + 18 : M + 18), right ? w - M - 18 : it.bx - 18);
          const y0 = it.py < it.y ? it.y : it.y + it.bh;
          pts = `${x0.toFixed(1)},${y0.toFixed(1)} ${it.px.toFixed(1)},${it.py.toFixed(1)}`;
          L1 = Math.hypot(it.px - x0, it.py - y0);
        } else {
          const by = it.y + it.bh / 2;
          const mx = right ? Math.max(it.px + 16, it.bx - 22) : Math.min(it.px - 16, it.bx + 22);
          // The leader draws from the label out to the part, then the dot lands.
          pts = `${it.bx.toFixed(1)},${by.toFixed(1)} ${mx.toFixed(1)},${by.toFixed(1)} ${it.px.toFixed(1)},${it.py.toFixed(1)}`;
          L1 = Math.abs(mx - it.bx) + Math.hypot(it.px - mx, it.py - by);
        }
        lines += `<polyline points="${pts}" fill="none" stroke="${c.accent}" stroke-width="1.6" stroke-linejoin="round"
            stroke-dasharray="${L1.toFixed(1)}" stroke-dashoffset="${(L1 * (1 - a)).toFixed(1)}" opacity="${(0.9 * out).toFixed(3)}"/>
          <circle cx="${it.px.toFixed(1)}" cy="${it.py.toFixed(1)}" r="${(5 * a).toFixed(2)}" fill="${c.accent}" opacity="${a.toFixed(3)}"/>
          <circle cx="${it.px.toFixed(1)}" cy="${it.py.toFixed(1)}" r="${(10 * a).toFixed(2)}" fill="none" stroke="${c.accent}" stroke-width="1.2" opacity="${(0.45 * a).toFixed(3)}"/>`;
      }
    }
    for (; n < cos.length; n++) cos[n].style.display = 'none';
    svg.setAttribute('viewBox', `0 0 ${w} ${h}`);
    svg.innerHTML = lines;
  };

  return { update };
}
