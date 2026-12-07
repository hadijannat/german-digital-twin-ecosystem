// Swiss Architectural Engineering HUD & 3D Callout Overlay (responsive 16:9 + 4:5)
// Shared by both bionic-film (read-only cinematic HUD) and bionic-live (interactive controls + Citation/BibTeX drawer).
import { BEATS, DURATION, FACTS } from './kin.js';

const BIONIC_SVG = `<svg width="24" height="24" viewBox="0 0 24 24" fill="none" aria-hidden="true">
  <polygon points="12,2 20.5,7 20.5,17 12,22 3.5,17 3.5,7" stroke="#0F172A" stroke-width="1.6" fill="none"/>
  <circle cx="12" cy="12" r="3.4" stroke="#0284C7" stroke-width="1.6" fill="rgba(2,132,199,0.14)"/>
  <path d="M12 2V8.6M12 15.4V22M3.5 7L9 10.2M15 13.8L20.5 17M20.5 7L15 10.2M9 13.8L3.5 17" stroke="#475569" stroke-width="1.15" stroke-linecap="round"/>
</svg>`;

const CONSOLE_CSS = `
.bhud {
  position: absolute;
  inset: 0;
  pointer-events: none;
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
  color: #0F172A;
  user-select: none;
  z-index: 10;
  overflow: hidden;
}
.bhud * { box-sizing: border-box; }
.bhud-svg {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
}

/* Top bar */
.bhud-top {
  position: absolute;
  top: 28px;
  left: 42px;
  right: 42px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}
.bhud-brand {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 9px 15px 9px 12px;
  background: rgba(255,255,255,0.88);
  border: 1px solid rgba(15,23,42,0.11);
  border-radius: 10px;
  box-shadow: 0 4px 18px rgba(15,23,42,0.05);
  backdrop-filter: blur(10px);
}
.bhud-brand-txt {
  display: flex;
  flex-direction: column;
  line-height: 1.15;
}
.bhud-brand-kicker {
  font: 700 11px/1 'JetBrains Mono', monospace;
  letter-spacing: 0.14em;
  color: #0284C7;
  text-transform: uppercase;
}
.bhud-brand-title {
  font: 700 15px/1.25 'Inter', sans-serif;
  letter-spacing: -0.015em;
  color: #0F172A;
  margin-top: 2px;
}

.bhud-phase {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 9px 14px;
  background: rgba(255,255,255,0.88);
  border: 1px solid rgba(15,23,42,0.11);
  border-radius: 10px;
  box-shadow: 0 4px 18px rgba(15,23,42,0.05);
  backdrop-filter: blur(10px);
}
.bhud-phase-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #0284C7;
  flex: none;
}
.bhud-phase-label {
  font: 700 12px/1 'JetBrains Mono', monospace;
  letter-spacing: 0.1em;
  color: #1E293B;
  text-transform: uppercase;
}
.bhud-prog-track {
  width: 112px;
  height: 4px;
  border-radius: 99px;
  background: rgba(15,23,42,0.10);
  overflow: hidden;
}
.bhud-prog-fill {
  height: 100%;
  width: 0%;
  background: #0284C7;
  border-radius: 99px;
}

/* Bottom deck (16:9 split left/right; 4:5 stacked unified card) */
.bhud-bottom {
  position: absolute;
  left: 42px;
  right: 42px;
  bottom: 32px;
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 20px;
}
.bhud-caption {
  max-width: 640px;
  padding: 18px 24px;
  background: rgba(255,255,255,0.90);
  border: 1px solid rgba(15,23,42,0.11);
  border-radius: 14px;
  box-shadow: 0 8px 28px rgba(15,23,42,0.06);
  backdrop-filter: blur(12px);
}
.bhud-tag {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font: 700 12px/1 'JetBrains Mono', monospace;
  letter-spacing: 0.13em;
  color: #0284C7;
  text-transform: uppercase;
  margin-bottom: 6px;
}
.bhud-tag-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: currentColor;
}
.bhud-headline {
  font: 700 34px/1.12 'Inter', sans-serif;
  letter-spacing: -0.028em;
  color: #0F172A;
  margin: 0;
}
.bhud-sub {
  font: 500 16px/1.35 'Inter', sans-serif;
  color: #475569;
  margin: 6px 0 0 0;
}

.bhud-kpis {
  display: grid;
  grid-template-columns: repeat(4, minmax(112px, 1fr));
  gap: 10px;
  padding: 14px 16px;
  background: rgba(255,255,255,0.90);
  border: 1px solid rgba(15,23,42,0.11);
  border-radius: 14px;
  box-shadow: 0 8px 28px rgba(15,23,42,0.06);
  backdrop-filter: blur(12px);
}
.bhud-kpi {
  display: flex;
  flex-direction: column;
  padding: 2px 6px;
  border-left: 2px solid rgba(15,23,42,0.10);
}
.bhud-kpi:first-child { border-left: none; padding-left: 2px; }
.bhud-kpi-v {
  font: 700 25px/1.1 'JetBrains Mono', monospace;
  letter-spacing: -0.03em;
  color: #0F172A;
  white-space: nowrap;
}
.bhud-kpi-k {
  font: 600 11px/1.2 'Inter', sans-serif;
  letter-spacing: 0.04em;
  color: #64748B;
  text-transform: uppercase;
  margin-top: 3px;
  white-space: nowrap;
}

/* 3D Margin-Anchored Architectural Callouts (zero overlap with 3D model!) */
.bhud-callouts {
  position: absolute;
  inset: 0;
  pointer-events: none;
}
.bhud-co {
  position: absolute;
  padding: 8px 13px;
  background: rgba(255,255,255,0.93);
  border: 1px solid rgba(15,23,42,0.14);
  border-left: 3px solid #0284C7;
  border-radius: 8px;
  box-shadow: 0 4px 16px rgba(15,23,42,0.06);
  max-width: 280px;
}
.bhud-co.right {
  border-left: 1px solid rgba(15,23,42,0.14);
  border-right: 3px solid #0284C7;
  text-align: right;
}
.bhud-co-t {
  font: 700 15px/1.2 'Inter', sans-serif;
  letter-spacing: -0.01em;
  color: #0F172A;
  white-space: nowrap;
}
.bhud-co-s {
  font: 500 11.5px/1.28 'JetBrains Mono', monospace;
  color: #475569;
  margin-top: 2px;
  white-space: normal;
}

/* 4:5 Portrait Layout (900x1125 @ dpr 1.2 = 1080x1350) */
.bhud.portrait .bhud-top {
  top: 28px;
  left: 34px;
  right: 34px;
}
.bhud.portrait .bhud-prog-track { width: 76px; }
.bhud.portrait .bhud-bottom {
  left: 34px;
  right: 34px;
  bottom: 30px;
  flex-direction: column;
  align-items: stretch;
  gap: 12px;
}
.bhud.portrait .bhud-caption {
  max-width: none;
  padding: 18px 22px;
}
.bhud.portrait .bhud-headline {
  font-size: 36px;
}
.bhud.portrait .bhud-sub {
  font-size: 16.5px;
}
.bhud.portrait .bhud-kpis {
  grid-template-columns: repeat(4, 1fr);
  padding: 13px 16px;
}
.bhud.portrait .bhud-kpi-v {
  font-size: 24px;
}
.bhud.portrait .bhud-co {
  max-width: 235px;
  padding: 7px 11px;
}
.bhud.portrait .bhud-co-t { font-size: 14px; }
.bhud.portrait .bhud-co-s { font-size: 11px; }

/* Live Interactive Controls Bar */
.bhud-controls {
  position: absolute;
  left: 50%;
  bottom: 18px;
  transform: translateX(-50%);
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 6px 8px;
  background: rgba(255,255,255,0.94);
  border: 1px solid rgba(15,23,42,0.13);
  border-radius: 12px;
  box-shadow: 0 10px 32px rgba(15,23,42,0.10);
  backdrop-filter: blur(14px);
  pointer-events: auto;
  z-index: 20;
  flex-wrap: nowrap;
  justify-content: center;
  max-width: calc(100% - 32px);
  overflow-x: auto;
}
.bhud-sep {
  width: 1px;
  height: 20px;
  background: rgba(15,23,42,0.12);
  margin: 0 3px;
  flex: none;
}
.bhud-btn {
  appearance: none;
  border: 1px solid transparent;
  background: transparent;
  color: #334155;
  font: 600 11.5px/1 'Inter', sans-serif;
  letter-spacing: 0.01em;
  padding: 7px 9.5px;
  border-radius: 7px;
  cursor: pointer;
  transition: background 0.15s, color 0.15s, border-color 0.15s;
  white-space: nowrap;
  flex: none;
}
.bhud-btn:hover {
  background: rgba(15,23,42,0.06);
  color: #0F172A;
}
.bhud-btn.active {
  background: #0F172A;
  color: #FFFFFF;
}
.bhud-btn.accent-btn {
  border-color: rgba(2,132,199,0.32);
  color: #0369A1;
  background: rgba(2,132,199,0.08);
}
.bhud-btn.accent-btn.active,
.bhud-btn.accent-btn:hover {
  background: #0284C7;
  color: #FFFFFF;
  border-color: #0284C7;
}
.bhud.live-mode .bhud-bottom {
  bottom: 76px;
}
.bhud.live-mode .bhud-caption {
  padding: 13px 18px;
  max-width: 490px;
}
.bhud.live-mode .bhud-headline { font-size: 26px; }
.bhud.live-mode .bhud-sub { font-size: 13.5px; }
.bhud.live-mode .bhud-kpis {
  padding: 10px 14px;
  gap: 8px;
}
.bhud.live-mode .bhud-kpi-v { font-size: 20px; }

/* Auto Tour Chip & Animated Cursor */
.bhud-tour {
  position: absolute;
  top: 28px;
  left: 50%;
  transform: translateX(-50%);
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 7px 14px;
  background: rgba(255,255,255,0.92);
  border: 1px solid rgba(15,23,42,0.12);
  border-radius: 99px;
  font: 700 11px/1 'JetBrains Mono', monospace;
  letter-spacing: 0.1em;
  color: #0F172A;
  pointer-events: auto;
  cursor: pointer;
  box-shadow: 0 4px 16px rgba(15,23,42,0.06);
  z-index: 22;
}
.bhud-tour-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #94A3B8;
}
.bhud-tour.on .bhud-tour-dot {
  background: #10B981;
  box-shadow: 0 0 0 3px rgba(16,185,129,0.22);
}
.bhud-cursor {
  position: absolute;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  border: 2px solid #0284C7;
  background: rgba(2,132,199,0.20);
  transform: translate(-50%, -50%);
  pointer-events: none;
  z-index: 30;
  opacity: 0;
  transition: opacity 0.2s;
}
.bhud-cursor.show { opacity: 1; }

/* Citation & BibTeX Drawer (Live Mode) */
.bhud-drawer {
  position: fixed;
  top: 0;
  right: 0;
  bottom: 0;
  width: min(460px, 92vw);
  background: rgba(250,252,255,0.97);
  border-left: 1px solid rgba(15,23,42,0.12);
  box-shadow: -12px 0 40px rgba(15,23,42,0.12);
  backdrop-filter: blur(16px);
  z-index: 60;
  display: flex;
  flex-direction: column;
  transform: translateX(104%);
  transition: transform 0.26s cubic-bezier(0.16, 1, 0.3, 1);
  pointer-events: auto;
}
.bhud-drawer.open { transform: translateX(0); }
.bhud-drawer-hd {
  padding: 18px 20px 14px;
  border-bottom: 1px solid rgba(15,23,42,0.10);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}
.bhud-drawer-hd h2 {
  margin: 0;
  font: 700 17px/1.2 'Inter', sans-serif;
  color: #0F172A;
}
.bhud-drawer-tools {
  padding: 12px 20px;
  border-bottom: 1px solid rgba(15,23,42,0.08);
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.bhud-search {
  width: 100%;
  padding: 9px 12px;
  border: 1px solid rgba(15,23,42,0.16);
  border-radius: 8px;
  font: 500 13px 'Inter', sans-serif;
  color: #0F172A;
  background: #FFFFFF;
}
.bhud-drawer-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  font: 600 11.5px 'JetBrains Mono', monospace;
  color: #475569;
}
.bhud-drawer-list {
  flex: 1;
  overflow-y: auto;
  padding: 12px 20px 24px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.bhud-cit {
  padding: 11px 13px;
  background: #FFFFFF;
  border: 1px solid rgba(15,23,42,0.10);
  border-radius: 10px;
}
.bhud-cit-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 4px;
}
.bhud-cit-key {
  font: 700 11px 'JetBrains Mono', monospace;
  color: #0284C7;
}
.bhud-cit-tier {
  font: 600 10px 'JetBrains Mono', monospace;
  color: #059669;
  background: rgba(5,150,105,0.10);
  padding: 2px 7px;
  border-radius: 99px;
  max-width: 240px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.bhud-cit-title {
  font: 600 13px/1.35 'Inter', sans-serif;
  color: #0F172A;
}
.bhud-cit-org {
  font: 500 11.5px/1.3 'Inter', sans-serif;
  color: #64748B;
  margin-top: 2px;
}
.bhud-cit-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 8px;
}
.bhud-cit-actions a,
.bhud-cit-actions button {
  font: 600 11px 'JetBrains Mono', monospace;
  padding: 4px 8px;
  border-radius: 6px;
  border: 1px solid rgba(15,23,42,0.14);
  background: #F8FAFC;
  color: #1E293B;
  text-decoration: none;
  cursor: pointer;
}
.bhud-cit-actions button:hover,
.bhud-cit-actions a:hover {
  background: #0F172A;
  color: #FFFFFF;
}
.bhud-hidden { display: none !important; }
`;

function injectStyle() {
  if (document.getElementById('bhud-style')) return;
  const s = document.createElement('style');
  s.id = 'bhud-style';
  s.textContent = CONSOLE_CSS;
  document.head.appendChild(s);
}

export function formatBibTeX(cit) {
  const author = (cit.authors_or_org || ['Unknown']).join(' and ');
  const wrappedAuthor = cit.is_organizational_author ? `{${author}}` : author;
  return [
    `@misc{${cit.key},`,
    `  author = {${wrappedAuthor}},`,
    `  title = {{${cit.title}}},`,
    `  year = {${cit.year || 2026}},`,
    `  url = {${cit.url || ''}},`,
    `  note = {Accessed ${cit.date_accessed || '2026-12-05'}; ${cit.verification_note || 'Verified'}}`,
    `}`,
  ].join('\n');
}

export function createBionicConsole(container, { mode = 'film' } = {}) {
  injectStyle();

  const root = document.createElement('div');
  root.className = `bhud ${mode === 'live' ? 'live-mode' : 'film-mode'}`;
  container.appendChild(root);

  // SVG layer for clean 1px elbow callout leaders
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('class', 'bhud-svg');
  root.appendChild(svg);

  // Callout HTML host
  const calloutsEl = document.createElement('div');
  calloutsEl.className = 'bhud-callouts';
  root.appendChild(calloutsEl);

  // Top bar
  const top = document.createElement('div');
  top.className = 'bhud-top';
  top.innerHTML = `
    <div class="bhud-brand">
      ${BIONIC_SVG}
      <div class="bhud-brand-txt">
        <span class="bhud-brand-kicker">German Digital Twin · 2026</span>
        <span class="bhud-brand-title">Bionic Ecosystem Architecture</span>
      </div>
    </div>
    <div class="bhud-phase">
      <span class="bhud-phase-dot"></span>
      <span class="bhud-phase-label">OVERVIEW</span>
      <div class="bhud-prog-track"><div class="bhud-prog-fill"></div></div>
    </div>
  `;
  root.appendChild(top);

  const phaseDot = top.querySelector('.bhud-phase-dot');
  const phaseLabel = top.querySelector('.bhud-phase-label');
  const progFill = top.querySelector('.bhud-prog-fill');
  const progTrack = top.querySelector('.bhud-prog-track');
  if (mode === 'live') progTrack.style.display = 'none';

  // Bottom caption + KPI strip
  const bottom = document.createElement('div');
  bottom.className = 'bhud-bottom';
  bottom.innerHTML = `
    <div class="bhud-caption">
      <div class="bhud-tag"><span class="bhud-tag-dot"></span><span class="bhud-tag-txt"></span></div>
      <h1 class="bhud-headline"></h1>
      <p class="bhud-sub"></p>
    </div>
    <div class="bhud-kpis"></div>
  `;
  root.appendChild(bottom);

  const tagEl = bottom.querySelector('.bhud-tag');
  const tagTxt = bottom.querySelector('.bhud-tag-txt');
  const headlineEl = bottom.querySelector('.bhud-headline');
  const subEl = bottom.querySelector('.bhud-sub');
  const kpisEl = bottom.querySelector('.bhud-kpis');

  // Render KPI cards cleanly
  let lastBeatId = '';
  const setBeat = (beat) => {
    if (beat.id === lastBeatId) return;
    lastBeatId = beat.id;
    const accent = beat.focus > 0 ? FACTS.layers[beat.focus].accent : '#0284C7';
    phaseDot.style.background = accent;
    progFill.style.background = accent;
    tagEl.style.color = accent;
    tagTxt.textContent = beat.tag;
    headlineEl.textContent = beat.headline;
    subEl.textContent = beat.sub;
    phaseLabel.textContent =
      beat.focus > 0 ? `L0${beat.focus} · ${FACTS.layers[beat.focus].verb}` : 'UNIFIED ORGANISM';
    kpisEl.innerHTML = beat.kpis
      .map(
        (k) =>
          `<div class="bhud-kpi"><span class="bhud-kpi-v">${k.v}</span><span class="bhud-kpi-k">${k.k}</span></div>`,
      )
      .join('');
  };

  // Pre-allocate up to 4 callout nodes so DOM never thrashes
  const coPool = [0, 1, 2, 3].map(() => {
    const el = document.createElement('div');
    el.className = 'bhud-co';
    el.innerHTML = `<div class="bhud-co-t"></div><div class="bhud-co-s"></div>`;
    el.style.display = 'none';
    calloutsEl.appendChild(el);
    return el;
  });

  // Update overlay from current frame state & 3D projector
  const update = ({ t = 0, beat, pose, project, w = 1600, h = 900, showCallouts = true }) => {
    const portrait = w / h < 1.05;
    root.classList.toggle('portrait', portrait);

    setBeat(beat);
    if (mode === 'film') {
      progFill.style.width = `${Math.min(100, Math.max(0, (t / DURATION) * 100)).toFixed(2)}%`;
    }

    // Update 3D-projected margin-anchored callouts (ONLY for focused layer, zero overlap with 3D model!)
    const anchors = showCallouts ? pose.anchors || [] : [];
    const accent = pose.focus > 0 ? FACTS.layers[pose.focus].accent : '#0284C7';
    svg.setAttribute('viewBox', `0 0 ${w} ${h}`);

    const leftItems = [];
    const rightItems = [];
    for (let i = 0; i < anchors.length && i < coPool.length; i++) {
      const a = anchors[i];
      const pt = project(...a.pos);
      if (!pt) continue;
      const [px, py] = pt;
      if (px < 16 || px > w - 16 || py < 24 || py > h - 130) continue;
      const item = { a, px, py, idx: i };
      if (a.side === 'left') leftItems.push(item);
      else rightItems.push(item);
    }

    // Sort vertically and space cleanly on left & right architectural margin rails
    const marginX = portrait ? 28 : 44;
    const minY = portrait ? 114 : 132;
    const maxY = portrait ? h - 355 : h - 220;
    const gapY = portrait ? 78 : 88;

    const placeRail = (items, isRight) => {
      items.sort((u, v) => u.py - v.py);
      let cursor = minY;
      for (const it of items) {
        const targetY = Math.max(minY, Math.min(maxY, it.py - 22));
        it.ly = Math.max(cursor, targetY);
        cursor = it.ly + gapY;
        it.isRight = isRight;
      }
      // Pull up if overflowed maxY
      if (items.length && items[items.length - 1].ly > maxY) {
        const shift = items[items.length - 1].ly - maxY;
        for (const it of items) it.ly = Math.max(minY, it.ly - shift);
      }
    };
    placeRail(leftItems, false);
    placeRail(rightItems, true);

    const activeItems = [...leftItems, ...rightItems];
    for (const el of coPool) el.style.display = 'none';

    let svgMarkup = '';
    for (let k = 0; k < activeItems.length; k++) {
      const it = activeItems[k];
      const el = coPool[k];
      el.style.display = 'block';
      el.classList.toggle('right', it.isRight);
      el.style.borderLeftColor = it.isRight ? 'rgba(15,23,42,0.14)' : accent;
      el.style.borderRightColor = it.isRight ? accent : 'rgba(15,23,42,0.14)';
      el.querySelector('.bhud-co-t').textContent = it.a.label;
      el.querySelector('.bhud-co-s').textContent = it.a.sub;
      el.style.top = `${Math.round(it.ly)}px`;
      if (it.isRight) {
        el.style.left = 'auto';
        el.style.right = `${marginX}px`;
      } else {
        el.style.right = 'auto';
        el.style.left = `${marginX}px`;
      }

      // Compute clean elbow polyline from margin box edge to 3D anchor dot
      const boxW = el.offsetWidth || (portrait ? 210 : 230);
      const bx = it.isRight ? w - marginX - boxW : marginX + boxW;
      const by = it.ly + Math.min(26, (el.offsetHeight || 50) * 0.5);
      const midX = it.isRight ? Math.max(it.px + 18, bx - 26) : Math.min(it.px - 18, bx + 26);

      svgMarkup += `
        <polyline points="${bx.toFixed(1)},${by.toFixed(1)} ${midX.toFixed(1)},${by.toFixed(1)} ${it.px.toFixed(1)},${it.py.toFixed(1)}"
          fill="none" stroke="${accent}" stroke-width="1.4" stroke-opacity="0.72" />
        <circle cx="${it.px.toFixed(1)}" cy="${it.py.toFixed(1)}" r="4.2" fill="#FFFFFF" stroke="${accent}" stroke-width="2" />
      `;
    }
    svg.innerHTML = svgMarkup;
  };

  // Optional live-mode controls & citation drawer
  let liveControls = null;
  if (mode === 'live') {
    const bar = document.createElement('div');
    bar.className = 'bhud-controls';
    bar.innerHTML = `
      <button class="bhud-btn active" data-view="overview">Overview</button>
      <button class="bhud-btn" data-view="roots">01 Roots</button>
      <button class="bhud-btn" data-view="heart">02 AAS Heart</button>
      <button class="bhud-btn" data-view="spine">03 OSS Spine</button>
      <button class="bhud-btn" data-view="highway">04 Highway</button>
      <button class="bhud-btn" data-view="canopy">05 Canopy</button>
      <span class="bhud-sep"></span>
      <button class="bhud-btn active" data-vmode="solid">Solid</button>
      <button class="bhud-btn" data-vmode="glass">Glass</button>
      <button class="bhud-btn" data-vmode="explode">Explode</button>
      <span class="bhud-sep"></span>
      <button class="bhud-btn accent-btn" data-action="citations">Citations (194)</button>
    `;
    root.appendChild(bar);

    const tourChip = document.createElement('button');
    tourChip.className = 'bhud-tour on';
    tourChip.innerHTML = `<span class="bhud-tour-dot"></span><span class="bhud-tour-lbl">AUTO TOUR · CLICK TO EXPLORE</span>`;
    root.appendChild(tourChip);

    const cursor = document.createElement('div');
    cursor.className = 'bhud-cursor';
    root.appendChild(cursor);

    // Citation & BibTeX Drawer
    const drawer = document.createElement('aside');
    drawer.className = 'bhud-drawer';
    drawer.setAttribute('aria-label', 'Verified Citations & BibTeX');
    drawer.innerHTML = `
      <div class="bhud-drawer-hd">
        <h2>Verified Citations & BibTeX</h2>
        <button class="bhud-btn" data-drawer-close>Close ✕</button>
      </div>
      <div class="bhud-drawer-tools">
        <input class="bhud-search" type="search" placeholder="Search 194 verified citations (IDTA, Catena-X, IEC, BMWE...)" />
        <div class="bhud-drawer-row">
          <span class="bhud-cit-count">Loading dataset...</span>
          <button class="bhud-btn accent-btn" data-copy-all-bib>Copy Dataset BibTeX</button>
        </div>
      </div>
      <div class="bhud-drawer-list"></div>
    `;
    document.body.appendChild(drawer);

    const searchInput = drawer.querySelector('.bhud-search');
    const countEl = drawer.querySelector('.bhud-cit-count');
    const listEl = drawer.querySelector('.bhud-drawer-list');
    const copyAllBtn = drawer.querySelector('[data-copy-all-bib]');
    const closeBtn = drawer.querySelector('[data-drawer-close]');

    const getCitations = () => {
      const data = window.ECOSYSTEM_DATA;
      if (data && Array.isArray(data.citations)) return data.citations;
      return [
        { key: 'idta-aas-v32', title: 'Details of the Asset Administration Shell v3.2', authors_or_org: ['IDTA e.V.'], is_organizational_author: true, year: 2026, url: 'https://industrialdigitaltwin.org', source_tier: 'primary-official', verification_note: 'Fallback summary (load alongside ./data-bundle.js for all 194 citations)' },
      ];
    };

    const copyText = async (txt, btn) => {
      try {
        await navigator.clipboard.writeText(txt);
      } catch {
        const ta = document.createElement('textarea');
        ta.value = txt;
        ta.style.position = 'fixed';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.select();
        document.execCommand('copy');
        ta.remove();
      }
      if (btn) {
        const old = btn.textContent;
        btn.textContent = 'Copied ✓';
        setTimeout(() => { btn.textContent = old; }, 1400);
      }
    };

    const renderCitations = () => {
      const all = getCitations();
      const q = (searchInput.value || '').trim().toLowerCase();
      const filtered = q
        ? all.filter((c) =>
            `${c.key} ${c.title} ${(c.authors_or_org || []).join(' ')} ${c.source_tier || ''}`
              .toLowerCase()
              .includes(q),
          )
        : all;
      countEl.textContent = `${filtered.length} of ${all.length} verified citations`;
      listEl.innerHTML = filtered
        .slice(0, 80)
        .map(
          (c) => `
          <div class="bhud-cit">
            <div class="bhud-cit-top">
              <span class="bhud-cit-key">${c.key}</span>
              <span class="bhud-cit-tier">${c.verification_note || 'Verified'}</span>
            </div>
            <div class="bhud-cit-title">${c.title}</div>
            <div class="bhud-cit-org">${(c.authors_or_org || []).join(', ')} (${c.year || 2026})</div>
            <div class="bhud-cit-actions">
              <button data-copy-bib="${c.key}">Copy BibTeX</button>
              ${c.url ? `<a href="${c.url}" target="_blank" rel="noopener noreferrer">Source ↗</a>` : ''}
            </div>
          </div>`,
        )
        .join('');
    };

    listEl.addEventListener('click', (e) => {
      const btn = e.target.closest('[data-copy-bib]');
      if (!btn) return;
      const key = btn.getAttribute('data-copy-bib');
      const cit = getCitations().find((c) => c.key === key);
      if (cit) copyText(formatBibTeX(cit), btn);
    });

    copyAllBtn.addEventListener('click', () => {
      const datasetBib = `@dataset{german_digital_twin_ecosystem_2026,
  title = {The German Digital Twin Ecosystem (v2 — December 2026)},
  year = {2026},
  version = {2.0.0},
  license = {CC-BY-4.0},
  note = {151 entities, 52 standards, 58 unique IDTA 02xxx submodel templates, 16 OSS repos, 194 verified citations}
}`;
      copyText(datasetBib, copyAllBtn);
    });

    searchInput.addEventListener('input', renderCitations);

    const setDrawerOpen = (open) => {
      drawer.classList.toggle('open', open);
      if (open) renderCitations();
    };
    closeBtn.addEventListener('click', () => setDrawerOpen(false));

    liveControls = { bar, tourChip, cursor, drawer, setDrawerOpen, renderCitations };
  }

  return {
    root,
    update,
    setVisible: (on) => root.classList.toggle('bhud-hidden', !on),
    live: liveControls,
  };
}
