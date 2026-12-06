// Interactive real-time 3D WebGL driver for viz/bionic-3d.html.
// Features: Orbit/zoom, subsystem camera buttons (Overview / 01..05), view modes (Solid / Glass / Explode),
// Auto Tour with cursor (hands control over on any click/drag/wheel/key, resumes after 25s quiet),
// adaptive quality tiers, shader warm-up, and live Verified Citations & BibTeX Drawer (./data-bundle.js).
import { warmComposer } from 'teardown-kit/warm.js';
import {
  BEATS,
  cameraForAspect,
  clamp,
  computePose,
  DURATION,
  filmState,
  lerp,
  VIEWS,
} from '../bionic-shared/kin.js';
import { createBionicStage } from '../bionic-shared/stage.js';
import { createBionicConsole } from '../bionic-shared/console.js';

const IDLE_RESUME_SEC = 25;

const VIEW_BEAT_MAP = {
  overview: BEATS[0],
  roots: BEATS[1],
  heart: BEATS[2],
  spine: BEATS[3],
  highway: BEATS[4],
  canopy: BEATS[5],
};

function boot() {
  document.title = 'German Digital Twin Ecosystem — 3D Bionic Architecture (2026)';
  document.documentElement.style.background = '#EAF0F6';
  document.body.style.background = '#EAF0F6';
  document.body.style.overflow = 'hidden';

  const app = document.getElementById('app');
  app.style.position = 'fixed';
  app.style.inset = '0';

  const canvas = document.createElement('canvas');
  canvas.id = 'gl';
  canvas.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;touch-action:none;cursor:grab;';
  app.appendChild(canvas);

  const stage = createBionicStage({ canvas });
  const ui = createBionicConsole(app, { mode: 'live' });
  const { bar, tourChip, cursor, setDrawerOpen } = ui.live;

  // Adaptive quality tiers for smooth 60fps across discrete & integrated GPUs
  const TIERS = [
    { samples: 4, ao: true, shadow: 2048, pr: 1.5 },
    { samples: 2, ao: false, shadow: 1024, pr: 1.25 },
    { samples: 0, ao: false, shadow: 1024, pr: 1.0 },
  ];
  const isSmall = window.matchMedia('(pointer: coarse)').matches || Math.min(window.innerWidth, window.innerHeight) < 700;
  let tier = isSmall ? 2 : 0;

  const resize = () => {
    const w = window.innerWidth;
    const h = window.innerHeight;
    const pr = clamp(window.devicePixelRatio || 1, 0.75, TIERS[tier].pr);
    stage.resize(w, h, pr);
  };
  const applyTier = () => {
    const { pr, ...q } = TIERS[tier];
    stage.setQuality(q);
    resize();
  };
  applyTier();
  window.addEventListener('resize', resize);

  // Interactive state
  let T = 0;
  let simT = 0;
  let paused = false;
  let autoTour = true;
  let tourStartT = 0;
  let lastInputT = 0;
  let hudVisible = true;
  let drawerOpen = false;

  let activeView = 'overview';
  let viewMode = 'solid'; // 'solid' | 'glass' | 'explode'
  let curCutaway = 0;
  let curIris = 0;
  let curExplode = 0;
  const orbitOff = { az: 0, el: 0, dScale: 1 };
  const curCam = { ...VIEWS.overview };

  const syncButtons = () => {
    bar.querySelectorAll('[data-view]').forEach((b) => {
      b.classList.toggle('active', b.dataset.view === activeView);
    });
    bar.querySelectorAll('[data-vmode]').forEach((b) => {
      b.classList.toggle('active', b.dataset.vmode === viewMode);
    });
    tourChip.classList.toggle('on', autoTour);
    tourChip.querySelector('.bhud-tour-lbl').textContent = autoTour
      ? 'AUTO TOUR · DRAG OR CLICK TO EXPLORE'
      : 'MANUAL CONTROL · RESUME TOUR';
  };

  const takeOver = () => {
    lastInputT = T;
    if (!autoTour) return;
    autoTour = false;
    cursor.classList.remove('show');
    syncButtons();
  };

  const startTour = () => {
    autoTour = true;
    tourStartT = T;
    paused = false;
    orbitOff.az = 0;
    orbitOff.el = 0;
    orbitOff.dScale = 1;
    syncButtons();
  };

  // Button wiring
  bar.addEventListener('click', (e) => {
    const vBtn = e.target.closest('[data-view]');
    if (vBtn) {
      takeOver();
      activeView = vBtn.dataset.view;
      orbitOff.az = 0;
      orbitOff.el = 0;
      orbitOff.dScale = 1;
      if (activeView === 'heart' && viewMode === 'solid') viewMode = 'glass';
      if (activeView === 'canopy' && viewMode === 'solid') viewMode = 'explode';
      syncButtons();
      return;
    }
    const mBtn = e.target.closest('[data-vmode]');
    if (mBtn) {
      takeOver();
      viewMode = mBtn.dataset.vmode;
      syncButtons();
      return;
    }
    const aBtn = e.target.closest('[data-action="citations"]');
    if (aBtn) {
      takeOver();
      drawerOpen = !drawerOpen;
      setDrawerOpen(drawerOpen);
      return;
    }
  });

  tourChip.addEventListener('click', (e) => {
    e.stopPropagation();
    lastInputT = T;
    if (autoTour) takeOver();
    else startTour();
  });

  // Pointer orbit & wheel zoom
  let dragging = false;
  let lastX = 0;
  let lastY = 0;
  canvas.addEventListener('pointerdown', (e) => {
    takeOver();
    dragging = true;
    lastX = e.clientX;
    lastY = e.clientY;
    canvas.style.cursor = 'grabbing';
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove', (e) => {
    if (!dragging) return;
    const dx = e.clientX - lastX;
    const dy = e.clientY - lastY;
    lastX = e.clientX;
    lastY = e.clientY;
    orbitOff.az -= dx * 0.0065;
    orbitOff.el = clamp(orbitOff.el + dy * 0.0055, -0.35, 1.05);
    lastInputT = T;
  });
  const endDrag = () => {
    dragging = false;
    canvas.style.cursor = 'grab';
  };
  canvas.addEventListener('pointerup', endDrag);
  canvas.addEventListener('pointercancel', endDrag);

  canvas.addEventListener(
    'wheel',
    (e) => {
      e.preventDefault();
      takeOver();
      orbitOff.dScale = clamp(orbitOff.dScale * Math.exp(e.deltaY * 0.0011), 0.55, 1.75);
    },
    { passive: false },
  );

  // Keyboard shortcuts
  window.addEventListener('keydown', (e) => {
    if (e.target && ['INPUT', 'TEXTAREA'].includes(e.target.tagName)) return;
    if (e.key === '1') { takeOver(); activeView = 'overview'; syncButtons(); }
    else if (e.key === '2') { takeOver(); activeView = 'roots'; syncButtons(); }
    else if (e.key === '3') { takeOver(); activeView = 'heart'; viewMode = 'glass'; syncButtons(); }
    else if (e.key === '4') { takeOver(); activeView = 'spine'; syncButtons(); }
    else if (e.key === '5') { takeOver(); activeView = 'highway'; syncButtons(); }
    else if (e.key === '6') { takeOver(); activeView = 'canopy'; viewMode = 'explode'; syncButtons(); }
    else if (e.key.toLowerCase() === 'g') { takeOver(); viewMode = viewMode === 'glass' ? 'solid' : 'glass'; syncButtons(); }
    else if (e.key.toLowerCase() === 'e') { takeOver(); viewMode = viewMode === 'explode' ? 'solid' : 'explode'; syncButtons(); }
    else if (e.key.toLowerCase() === 'c') { takeOver(); drawerOpen = !drawerOpen; setDrawerOpen(drawerOpen); }
    else if (e.key.toLowerCase() === 'h') { hudVisible = !hudVisible; ui.setVisible(hudVisible); }
    else if (e.key === ' ') { e.preventDefault(); paused = !paused; lastInputT = T; }
    else if (e.key.toLowerCase() === 'r') { startTour(); }
  });

  // Warm shaders in parallel before starting animation loop
  warmComposer(stage.renderer, stage.composer, stage.scene, stage.camera).catch(() => {});

  // Expose live state hook for verification
  window.BIONIC_LIVE = {
    setView: (v) => { takeOver(); activeView = v; syncButtons(); },
    setMode: (m) => { takeOver(); viewMode = m; syncButtons(); },
    openCitations: (on = true) => { takeOver(); drawerOpen = on; setDrawerOpen(on); },
    startTour,
    getState: () => ({ autoTour, activeView, viewMode, drawerOpen }),
  };

  let prevNow = performance.now();
  let slowFrames = 0;

  const tick = (now) => {
    const dt = Math.min(0.05, Math.max(0.001, (now - prevNow) / 1000));
    prevNow = now;
    T += dt;
    if (!paused) simT += dt;

    // Adaptive quality step-down if sustained < 28 fps
    if (dt > 0.036 && tier < TIERS.length - 1) {
      slowFrames++;
      if (slowFrames > 45) {
        tier++;
        slowFrames = 0;
        applyTier();
      }
    } else {
      slowFrames = Math.max(0, slowFrames - 1);
    }

    // Resume Auto Tour after 25s of quiet (unless citation drawer is open)
    if (!autoTour && !drawerOpen && T - lastInputT > IDLE_RESUME_SEC) {
      startTour();
    }

    let beat;
    let pose;
    let targetCam;

    if (autoTour) {
      const tourT = (T - tourStartT) % DURATION;
      const st = filmState(tourT);
      beat = st.beat;
      curCutaway = st.cutaway;
      curIris = st.irisOpen;
      curExplode = st.explode;
      activeView = ['overview', 'roots', 'heart', 'spine', 'highway', 'canopy'][st.focus] || 'overview';
      viewMode = curExplode > 0.35 ? 'explode' : curCutaway > 0.35 ? 'glass' : 'solid';
      syncButtons();

      // Gentle auto-tour virtual cursor hovering near active subsystem button
      const activeBtn = bar.querySelector(`[data-view="${activeView}"]`);
      if (activeBtn) {
        const r = activeBtn.getBoundingClientRect();
        cursor.classList.add('show');
        cursor.style.left = `${(r.left + r.width * 0.5).toFixed(1)}px`;
        cursor.style.top = `${(r.top + r.height * 0.5).toFixed(1)}px`;
      }

      pose = computePose(simT, {
        focus: st.focus,
        cutaway: curCutaway,
        irisOpen: curIris,
        explode: curExplode,
      });
      targetCam = cameraForAspect(st.cam, stage.size.w, stage.size.h);
      Object.assign(curCam, targetCam);
    } else {
      beat = VIEW_BEAT_MAP[activeView] || BEATS[0];
      const wantCut = viewMode === 'glass' ? 1 : 0;
      const wantExp = viewMode === 'explode' ? 1 : 0;
      const wantIris = viewMode === 'glass' ? 1 : viewMode === 'explode' ? 0.72 : 0;
      const k = 1 - Math.exp(-dt * 6.0);
      curCutaway = lerp(curCutaway, wantCut, k);
      curExplode = lerp(curExplode, wantExp, k);
      curIris = lerp(curIris, wantIris, k);

      const baseCam = cameraForAspect(VIEWS[activeView] || VIEWS.overview, stage.size.w, stage.size.h);
      const goalCam = {
        ...baseCam,
        az: baseCam.az + orbitOff.az,
        el: clamp(baseCam.el + orbitOff.el, -0.15, 1.25),
        d: baseCam.d * orbitOff.dScale,
      };
      for (const prop of ['tx', 'ty', 'tz', 'az', 'el', 'd', 'sx', 'sy']) {
        curCam[prop] = lerp(curCam[prop], goalCam[prop], k);
      }

      pose = computePose(simT, {
        focus: beat.focus,
        cutaway: curCutaway,
        irisOpen: curIris,
        explode: curExplode,
      });
    }

    stage.frame(pose, curCam);
    ui.update({
      t: simT,
      beat,
      pose,
      project: stage.project,
      w: stage.size.w,
      h: stage.size.h,
      showCallouts: beat.focus > 0,
    });

    requestAnimationFrame(tick);
  };

  requestAnimationFrame(tick);
}

boot();
