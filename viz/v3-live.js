// Animated light layer for the v3 poster (viz/v3-live.html).
// The plate and every label stay as Antigravity built them. This file adds light, and inside three
// dome icons it erases the moving part and redraws it (pieces in viz/v3-icons.js).
// One deterministic clock: window.setTime(t) draws the frame at t seconds.
//   t 0-4  : intro, a quick guided pass through stages 1-4 plus the title sweep
//   t 4-12 : seamless 8 s loop (stages 1-4, then panel A, then panel C, then rest)
// ?capture=1 disables the live clock so scripts/render_v3_live.py can step frames.
(() => {
  'use strict';
  const W = 1920, H = 1080, INTRO = 4, LOOP = 8;
  const qs = new URLSearchParams(location.search);
  const CAPTURE = qs.has('capture');

  const CYAN = [56, 189, 248], ICE = [224, 247, 255], CORAL = [251, 113, 133];
  const GREEN = [74, 222, 128], AMBER = [251, 191, 36], VIOLET = [192, 132, 252];
  const rgba = (c, a) => `rgba(${c[0]},${c[1]},${c[2]},${Math.max(0, Math.min(1, a)).toFixed(3)})`;

  // Plate pixels (base-v3-plate.png, 1376x768) -> page pixels (.monument-wrap: 225,232 1440x804).
  const K = 1440 / 1376;
  const P = ([x, y]) => [225 + x * K, 232 + y * 804 / 768];

  // ---------- paths ----------
  function path(pts) {
    const L = [0];
    for (let i = 1; i < pts.length; i++) {
      L.push(L[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
    }
    return { pts, L, len: L[L.length - 1] };
  }
  const plate = pts => path(pts.map(P));
  function at(p, s) {
    s = Math.max(0, Math.min(p.len, s));
    let i = 1;
    while (i < p.L.length - 1 && p.L[i] < s) i++;
    const seg = p.L[i] - p.L[i - 1] || 1, f = (s - p.L[i - 1]) / seg;
    const a = p.pts[i - 1], b = p.pts[i];
    return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f];
  }

  // Traced on the plate. Junction where the deck pipes leave the thread: (688, 322).
  const STEP1_ARROW = path([[424, 948], [468, 948], [494, 926]]); // the poster's step-1 connector
  const RAMI_EDGE = plate([[343, 602], [383, 580], [422, 602], [422, 650]]);
  const THREAD_LOW = plate([[688, 657], [688, 575], [688, 476]]); // stops at the glow pool, under the cube
  const CUBE_EDGE = [[650, 406], [687, 385], [725, 406], [725, 450]]; // plate; the cube floats, see heart()
  const THREAD_DECK = plate([[688, 430], [688, 322]]);
  const PIPES = [ // Catena-X, Factory-X, Aerospace-X, Energy Data-X (same order as .dome-label)
    plate([[686, 320], [627, 323], [530, 359], [463, 386], [443, 391], [420, 387], [343, 361], [332, 356]]),
    plate([[686, 320], [627, 323], [547, 350], [523, 330], [513, 325]]),
    plate([[690, 322], [743, 328], [818, 355], [843, 332]]),
    plate([[690, 322], [743, 328], [840, 363], [913, 390], [940, 395], [963, 390], [1040, 365], [1055, 360]]),
  ];
  const DOME_P = [[320, 334, 30], [510, 297, 30], [854, 297, 29], [1067, 338, 29]]; // plate x, y, r
  const DOMES = DOME_P.map(([x, y, r]) => ({ c: P([x, y]), rx: r * K, ry: r * K }));
  const CITY_TUBES = [
    { p: plate([[686, 318], [672, 300], [655, 285], [640, 273], [613, 253], [590, 246], [560, 250], [520, 252], [480, 247], [450, 238], [425, 232]]), c: GREEN },
    { p: plate([[688, 322], [688, 250]]), c: AMBER },
    { p: plate([[690, 318], [703, 313], [713, 290], [740, 260], [783, 245], [830, 250], [867, 252], [913, 247], [953, 232]]), c: VIOLET },
  ];
  const LEADERS = [ // three per district (green, amber, violet); points copied from the poster's SVG leaders
    { label: 'Fraunhofer IOSB', p: path([[444, 238], [542, 238], [575, 294]]), c: GREEN },
    { label: 'Fraunhofer IESE', p: path([[416, 278], [484, 278], [510, 328]]), c: GREEN },
    { label: 'ARENA2036', p: path([[682, 238], [656, 238], [636, 336]]), c: GREEN },
    { label: 'Bosch', p: path([[945, 252], [945, 326]]), c: AMBER },
    { label: 'Siemens', p: path([[846, 262], [878, 296], [892, 334]]), c: AMBER },
    { label: 'Festo', p: path([[1044, 262], [1012, 296], [998, 334]]), c: AMBER },
    { label: 'SAP', p: path([[1442, 244], [1348, 244], [1320, 292]]), c: VIOLET },
    { label: 'Microsoft', p: path([[1220, 248], [1244, 248], [1254, 322]]), c: VIOLET },
    { label: 'Cumulocity', p: path([[1458, 288], [1394, 288], [1370, 328]]), c: VIOLET },
  ];
  // Stage 4: each city's slab lights up both front rims from its front corner as its tube lands.
  const CITY_RIMS = [[[341, 273], [178, 216]], [[341, 273], [501, 218]], [[688, 261], [533, 196]],
    [[688, 261], [839, 197]], [[1035, 273], [871, 217]], [[1035, 273], [1197, 217]]].map(plate);
  // Right flank: the bridge to the OPC pad, and the dashed relations Energy Data-X -> panel B -> panel C.
  const BRIDGE = plate([[988, 488], [1193, 500]]), BRIDGE_BACK = plate([[1193, 500], [988, 488]]);
  const OPC = { c: P([1249, 498]), rx: 36 * K, ry: 14 * K };
  const DASH_EB = path([[1468, 592], [1636, 592]]), DASH_BC = path([[1761, 670], [1761, 764]]);
  const NODE = { c: P([688, 657]), rx: 36 * K, ry: 13 * K };
  const HUB = { c: P([688, 483]), rx: 72 * K, ry: 26.5 * K }; // the platform's outer groove
  const BEAT = THREAD_LOW.len / 300; // the heartbeat pulse reaches the pool (s after u = 0 and 4)
  const CUBE_AT = 1.25 + THREAD_LOW.len / 300; // stage 2: the thread light reaches the cube

  // ---------- timing helpers ----------
  const smooth = x => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x));
  // 0 -> 1 over `rise`, hold, 1 -> 0 over `fall`
  const env = (u, t0, rise, hold, fall) =>
    smooth((u - t0) / rise) * (1 - smooth((u - t0 - rise - hold) / fall));
  // Stage boundaries inside the loop; the intro plays the same stages faster.
  const S = [0, 1.2, 2.6, 4.4, 6.3]; // every stage's light has faded by its end
  const INTRO_KEYS = [0, 0.8, 1.6, 2.7, 4.0];
  // Stage 3: when the pipe light reaches each dome (u); the icons time their big move to it.
  const DECK_AT = S[2] + THREAD_DECK.len / 420;
  const DOME_ARRIVE = PIPES.map((p, i) => DECK_AT - 0.05 + 0.15 * i + p.len / 380);
  function warp(t) {
    for (let i = 1; i < INTRO_KEYS.length; i++) {
      if (t <= INTRO_KEYS[i]) {
        const f = (t - INTRO_KEYS[i - 1]) / (INTRO_KEYS[i] - INTRO_KEYS[i - 1]);
        return S[i - 1] + f * (S[i] - S[i - 1]);
      }
    }
    return S[4];
  }

  // ---------- drawing (additive) ----------
  // 3-layer light: wide faint halo, mid glow, thin bright core.
  const LAYERS = [[24, 0.16], [9, 0.42], [3, 1.0]]; // the main thread and the pipes
  const THIN = [[14, 0.14], [5, 0.4], [1.8, 0.95]];  // secondary paths, rings and leaders
  const HAIR = [[5, 0.1], [2, 0.28], [1, 0.5]];      // the title's sheen

  function comet(ctx, p, head, tail, c, alpha = 1, layers = LAYERS, headR = 26) {
    const a = Math.max(0, head - tail), b = Math.min(head, p.len);
    if (b <= a || alpha <= 0) return;
    const n = Math.max(2, Math.ceil((b - a) / 4));
    const pts = [];
    for (let k = 0; k <= n; k++) pts.push(at(p, a + (b - a) * k / n));
    ctx.lineCap = 'butt';
    layers.forEach(([w, al], li) => {
      ctx.lineWidth = w;
      for (let k = 0; k < n; k++) {
        const f = (k + 1) / n; // brighter toward the head
        ctx.strokeStyle = rgba(li === 2 ? ICE : c, al * alpha * f * f);
        ctx.beginPath();
        ctx.moveTo(pts[k][0], pts[k][1]);
        ctx.lineTo(pts[k + 1][0], pts[k + 1][1]);
        ctx.stroke();
      }
    });
    if (head <= p.len) sprite(ctx, pts[n], headR, c, alpha);
  }

  function sprite(ctx, [x, y], r, c, alpha) {
    if (alpha <= 0.003) return;
    const g = ctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, rgba(ICE, 0.95 * alpha));
    g.addColorStop(0.18, rgba(c, 0.75 * alpha));
    g.addColorStop(0.45, rgba(c, 0.22 * alpha));
    g.addColorStop(1, rgba(c, 0));
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fill();
  }

  // Constant-speed travel; returns the arrival time at the path's end.
  function travel(ctx, p, u, start, speed, tail, c, alpha = 1, layers = LAYERS, headR = 26) {
    const head = (u - start) * speed;
    if (head > 0 && head - tail < p.len) comet(ctx, p, head, tail, c, alpha, layers, headR);
    return start + p.len / speed;
  }

  function ellipse(ctx, e, c, a, layers = LAYERS) {
    if (a <= 0.002) return;
    layers.forEach(([w, al], li) => {
      ctx.lineWidth = w * 0.8;
      ctx.strokeStyle = rgba(li === 2 ? ICE : c, al * a);
      ctx.beginPath();
      ctx.ellipse(e.c[0], e.c[1], e.rx, e.ry, 0, 0, Math.PI * 2);
      ctx.stroke();
    });
  }

  function arcComet(ctx, cx, cy, r, ang, span, c, alpha) {
    const n = 24;
    THIN.forEach(([w, al], li) => {
      ctx.lineWidth = w * 0.7;
      for (let k = 0; k < n; k++) {
        const f = (k + 1) / n;
        ctx.strokeStyle = rgba(li === 2 ? ICE : c, al * alpha * f * f);
        ctx.beginPath();
        ctx.arc(cx, cy, r, ang - span + span * k / n, ang - span + span * (k + 1) / n);
        ctx.stroke();
      }
    });
    sprite(ctx, [cx + r * Math.cos(ang), cy + r * Math.sin(ang)], 12, c, alpha);
  }

  function shockwave(ctx, c, rx, ry, a) { // a thin bright ring with a soft halo; its back half passes behind the cube
    if (a <= 0.003) return;
    hubArcs(ctx, rx, ry, [0], 2 * Math.PI, [[7, 0.18 * a, CYAN], [2.2, 0.55 * a, CYAN], [1, 0.95 * a, ICE]], c);
  }

  // The AAS cube floats (heart() sets cubeDy, plate px). Rings round the hub pass behind it: their back halves
  // (sin < 0) are clipped to everything outside the cube's outer frame.
  const CUBE_HEX = [[688, 381], [727, 405], [727, 453], [688, 476], [649, 453], [649, 405]]; // = build_v3_icons CUBE
  let cubeDy = 0;
  function hexPath(ctx, dy = cubeDy) {
    CUBE_HEX.forEach(([x, y], k) => { const p = P([x, y + dy]); k ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]); });
    ctx.closePath();
  }
  function outsideCube(ctx) { // page space
    ctx.beginPath();
    ctx.rect(0, 0, W, H);
    hexPath(ctx);
    ctx.clip('evenodd');
  }
  // Arcs of an ellipse round c (page px), each `span` long from the given start angles; strokes [[w, a, col]].
  function hubArcs(ctx, rx, ry, starts, span, strokes, c = HUB.c) {
    if (strokes.every(st => st[1] <= 0.003)) return;
    const back = new Path2D(), front = new Path2D();
    starts.forEach(a0 => {
      for (let a = a0; a < a0 + span - 1e-6;) {
        const b = Math.min(a0 + span, (Math.floor(a / Math.PI + 1e-9) + 1) * Math.PI);
        const pth = Math.sin((a + b) / 2) < 0 ? back : front;
        pth.moveTo(c[0] + rx * Math.cos(a), c[1] + ry * Math.sin(a));
        pth.ellipse(c[0], c[1], rx, ry, 0, a, b);
        a = b;
      }
    });
    [[back, true], [front, false]].forEach(([pth, clip]) => {
      ctx.save();
      ctx.lineCap = 'butt'; // halves abut at the split; round caps would double up there
      if (clip) outsideCube(ctx);
      strokes.forEach(([w, al, col]) => {
        if (al <= 0.003) return;
        ctx.lineWidth = w;
        ctx.strokeStyle = rgba(col, al);
        ctx.stroke(pth);
      });
      ctx.restore();
    });
  }

  function pips(p, u, start, speed = 380) { // three small lights, 60 ms apart, walking a short path
    for (let j = 0; j < 3; j++) {
      const s = (u - start - 0.06 * j) * speed;
      if (s > 0 && s < p.len) sprite(under, at(p, s), 6, CYAN, 0.9 * Math.min(1, s / 12, (p.len - s) / 12));
    }
  }

  // Edge light on DOM boxes: outer glow plus a 1 px rim, never on the letters.
  // At a = 0 the inline style is cleared, so the settled poster is exactly Antigravity's.
  const baseShadow = new Map();
  function glowEl(el, c, a, spread = 18) {
    if (!el) return;
    if (!baseShadow.has(el)) baseShadow.set(el, getComputedStyle(el).boxShadow);
    if (a <= 0.003) { el.style.boxShadow = ''; return; }
    const base = baseShadow.get(el);
    el.style.boxShadow = `0 0 ${(spread * a).toFixed(1)}px ${rgba(c, 0.55 * a)}, 0 0 0 1px ${rgba(c, 0.9 * a)}` +
      (base && base !== 'none' ? `, ${base}` : '');
  }

  // ---------- setup ----------
  const root = document.querySelector('.canvas');
  const mkCanvas = () => {
    const cv = document.createElement('canvas');
    const dpr = window.devicePixelRatio || 1;
    cv.width = W * dpr; cv.height = H * dpr;
    cv.style.cssText = `position:absolute;left:0;top:0;width:${W}px;height:${H}px;pointer-events:none;mix-blend-mode:plus-lighter;`;
    const ctx = cv.getContext('2d');
    ctx.scale(dpr, dpr);
    ctx.globalCompositeOperation = 'lighter';
    return [cv, ctx];
  };
  // Mid layer (normal blend, the plate's own CSS filter): erases the moving parts of the dome icons
  // and redraws them. Additive light cannot hide a baked icon, so this one layer is not 'lighter'.
  const [cvMid, mid] = mkCanvas();
  cvMid.style.mixBlendMode = 'normal';
  mid.globalCompositeOperation = 'source-over';
  cvMid.style.filter = getComputedStyle(document.querySelector('.monument-img')).filter;
  const [cvUnder, under] = mkCanvas(); // below labels: plaques mask the light for free
  const [cvOver, over] = mkCanvas();   // above everything: panel A arrows and the panel C ring only
  cvOver.style.zIndex = 60;
  root.insertBefore(cvMid, document.querySelector('.header'));
  root.insertBefore(cvUnder, document.querySelector('.header'));
  root.appendChild(cvOver);

  // Feed caption: a slim glass pill, five stage dots and the stage name on one line.
  const caption = document.createElement('div');
  caption.style.cssText = 'position:absolute;left:30px;top:150px;z-index:40;opacity:0;pointer-events:none;display:flex;' +
    'align-items:center;gap:14px;padding:9px 20px 10px 16px;border-radius:999px;white-space:nowrap;' +
    'background:rgba(8,15,26,.78);border:1px solid rgba(125,211,252,.38);backdrop-filter:blur(6px);';
  caption.innerHTML = '<div style="display:flex;gap:6px">' +
    '<i style="width:8px;height:8px;border-radius:50%"></i>'.repeat(5) + '</div>' +
    '<div style="font-weight:800;font-size:28px;line-height:1;letter-spacing:-.01em;color:#F8FAFC"></div>';
  root.appendChild(caption);
  const capDots = [...caption.children[0].children], capMain = caption.children[1];
  const CAPTIONS = ['Bedrock', 'AAS core', 'Dataspace highway', 'Ecosystem city', 'Toolkit & sync'];
  const CAP_AT = [...S, 7.8]; // the fifth card covers panels A and C

  const rect = el => {
    const r = el.getBoundingClientRect();
    return { x: r.left, y: r.top, w: r.width, h: r.height };
  };
  const all = s => [...document.querySelectorAll(s)];
  const badgeOrder = all('.story-step .step-num').sort((a, b) => rect(b).y - rect(a).y); // step 1 is lowest
  const domeLabels = all('.dome-label').sort((a, b) => rect(a).x - rect(b).x);
  const leaderLabels = LEADERS.map(l => all('.bldg-label').find(e => e.textContent.trim() === l.label));
  const tkCards = all('.tk-card');
  const tkArrows = all('.tk-arrow').map(el => {
    const r = rect(el);
    return path([[r.x + r.w / 2, r.y], [r.x + r.w / 2, r.y + r.h]]);
  });
  const aasBox = document.querySelector('.aas-box');
  // Plaques that sit on the thread hide the pulse; their rims light as it passes behind them.
  const plaque = sel => { const el = document.querySelector(sel), r = rect(el); return { el, cy: r.y + r.h / 2 }; };
  const THREAD_PLAQUES = [plaque('.oss-spine-badge'), plaque('.idta-plaque')];
  const THREAD_PILL = plaque('.digital-thread-pill');
  const smIcons = all('.sm-icon');
  const ringBox = rect(document.querySelector('.lc-ring'));
  const RING = { cx: ringBox.x + 58, cy: ringBox.y + 46, r: 35 }; // centre/radius of the ring's own SVG arcs
  const titleText = document.createRange(); // the h1 is full width; measure the glyphs, not the box
  titleText.selectNodeContents(document.querySelector('.title'));
  const tr = rect(titleText);
  console.assert(badgeOrder.length === 4 && domeLabels.length === 4 && tkCards.length === 4 &&
    leaderLabels.every(Boolean), 'v3-live: poster markup changed; some glows will be missing');
  const TITLE_LINE = path([[tr.x + 40, tr.y + tr.h + 4], [tr.x + tr.w - 40, tr.y + tr.h + 4]]);

  // ---------- living icons and city lamps (pieces from viz/v3-icons.js, plate px) ----------
  // Idle motion runs on raw t with periods that divide 8 s, so t = 4 and t = 12 match; it fades in
  // over the first 1.5 s so t = 0 is the settled poster (the baked wheels and fan crossfade to drawn ones).
  const DPR = window.devicePixelRatio || 1, KY = 804 / 768, DEG = Math.PI / 180;
  const TEAL = [46, 230, 214]; // Catena-X and Factory-X domes; Aerospace-X and Energy Data-X are CYAN
  const DATA = window.V3_ICONS || { icons: {}, banks: [], beacons: {} };
  if (!window.V3_ICONS) console.error('v3-live: viz/v3-icons.js missing; dome icons stay still');
  const loadImg = src => new Promise(res => {
    const im = new Image();
    im.onload = () => res(im);
    im.onerror = () => { console.error('v3-live: icon image failed to load'); res(null); };
    im.src = src;
  });
  const PIECE = {};
  const BANKS = DATA.banks.map(b => ({ ...b, img: null }));
  const LATTICE = DATA.lattice ? { ...DATA.lattice, img: null } : null;
  const loaded = Promise.all([
    LATTICE && loadImg(LATTICE.src).then(im => { LATTICE.img = im; }),
    ...Object.entries(DATA.icons).map(([k, v]) => loadImg(v.src).then(im => { PIECE[k] = im && { im, x: v.x, y: v.y }; })),
    ...BANKS.map(b => loadImg(b.src).then(im => { b.img = im; })),
    loadImg('../assets/logos/idta-logo-sprite.png'), // CSS background of .idta-logo; waited for so captures have it
  ]);
  // IDTA's own logo animation (assets/logos/idta-logo.png): 110 moving frames at 20 fps, then still on frame 0.
  // It plays from the start of each 8 s loop at its original speed, so t = 4 and t = 12 both show frame 0.
  const IDTA_LOGO = document.querySelector('.idta-logo'), IDTA_FRAMES = 110, IDTA_FPS = 20, IDTA_H = 26;
  const plateSpace = ctx => ctx.setTransform(DPR * K, 0, 0, DPR * KY, DPR * 225, DPR * 232);
  const pageSpace = ctx => ctx.setTransform(DPR, 0, 0, DPR, 0, 0);

  // Radar sweep: a band (sharp leading edge, 40 px tail) masked by the deck's wireframe matte, added to `under`.
  // q 0 -> 1 moves the band across; centreOut sends two upright bands out from the thread instead of one slanted.
  let sweepCv = null, sweep = null;
  function radar(a, q, centreOut) {
    if (a <= 0.003 || !LATTICE || !LATTICE.img) return;
    const { img, x, y } = LATTICE, w = img.width, h = img.height, k = centreOut ? 0 : 0.35;
    if (!sweepCv) {
      sweepCv = document.createElement('canvas');
      sweepCv.width = w; sweepCv.height = h;
      sweep = sweepCv.getContext('2d');
    }
    sweep.setTransform(1, 0, 0, 1, 0, 0);
    sweep.globalCompositeOperation = 'source-over';
    sweep.clearRect(0, 0, w, h);
    sweep.setTransform(1, 0, k, 1, 0, 0); // slant: x shifts by k * y
    const band = (x0, dir) => {
      const g = sweep.createLinearGradient(x0 - 40 * dir, 0, x0 + 3 * dir, 0);
      g.addColorStop(0, 'rgba(0,0,0,0)');
      g.addColorStop(0.93, 'rgba(0,0,0,1)');
      g.addColorStop(1, 'rgba(0,0,0,0)');
      sweep.fillStyle = g;
      sweep.fillRect(Math.min(x0 - 40 * dir, x0 + 3 * dir), 0, 43, h);
    };
    if (centreOut) {
      const cx = 688 - x, reach = Math.max(cx, w - cx) + 40;
      band(cx + q * reach, 1);
      band(cx - q * reach, -1);
    } else {
      band(-k * h - 3 + q * (w + 43 + k * h), 1);
    }
    sweep.setTransform(1, 0, 0, 1, 0, 0);
    sweep.globalCompositeOperation = 'source-in'; // the matte's colour, where the band is
    sweep.drawImage(img, 0, 0);
    plateSpace(under);
    under.globalAlpha = a;
    under.drawImage(sweepCv, x, y);
    under.globalAlpha = 1;
    pageSpace(under);
  }
  const blit = (ctx, p, dy = 0) => { if (p) ctx.drawImage(p.im, p.x, p.y + dy); };
  const lite = c => c.map((v, i) => Math.round((v + ICE[i]) / 2));
  const MINI = [[6, 0.22], [2.6, 0.5], [1.1, 1.0]]; // LAYERS at icon scale

  function glowLine(ctx, pts, c, w, a, close = false) { // plate px; ctx in 'lighter' mode
    if (a <= 0.003) return;
    [[w * 2.6, 0.22], [w, 0.95]].forEach(([lw, al], i) => {
      ctx.lineWidth = lw;
      ctx.strokeStyle = rgba(i ? lite(c) : c, al * a);
      ctx.beginPath();
      pts.forEach(([x, y], k) => (k ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
      if (close) ctx.closePath();
      ctx.stroke();
    });
  }
  function fadeIn(ctx, R, baked, glow) { // baked icon part out, drawn glow in (inside a domeLayer)
    if (R < 1) { ctx.globalAlpha = 1 - R; baked(); }
    ctx.globalAlpha = R;
    ctx.globalCompositeOperation = 'lighter';
    glow();
  }
  function domeLayer(i, pieces, fn) { // erase-and-redraw inside one dome, clipped inside its glass rim
    if (!pieces.every(k => PIECE[k])) return; // never draw moving parts over an icon that was not erased
    const [cx, cy, r] = DOME_P[i];
    mid.save();
    plateSpace(mid);
    mid.beginPath();
    mid.arc(cx, cy, r - 1, 0, Math.PI * 2);
    mid.clip();
    fn(mid);
    mid.restore();
  }

  // Catena-X: the car body floats; its three wheels spin (270 deg/s: 18 deg per 15 fps frame, a quarter of the
  // 72 deg spoke pitch, so they never seem to turn backwards).
  const WHEELS = [[298.8, 332.8, 3.9, 5.6, 12, 1], [322.5, 344.0, 4.4, 5.6, 12, 1], [329.6, 341.0, 3.2, 4.2, 12, 0.5]];
  function wheel(ctx, [cx, cy, rx, ry, tilt, vis], dy, spin) {
    const ca = Math.cos(tilt * DEG), sa = Math.sin(tilt * DEG);
    const pt = (r, f) => {
      const x = rx * r * Math.cos(f), y = ry * r * Math.sin(f);
      return [cx + x * ca - y * sa, cy + dy + x * sa + y * ca];
    };
    const ring = r => Array.from({ length: 25 }, (_, k) => pt(r, 2 * Math.PI * k / 24));
    glowLine(ctx, ring(0.92), TEAL, 0.9, vis);
    glowLine(ctx, ring(0.22), TEAL, 0.7, vis);
    for (let k = 0; k < 5; k++) {
      const f = spin + 2 * Math.PI * k / 5;
      glowLine(ctx, [pt(0.22, f), pt(0.86, f)], TEAL, k ? 0.55 : 0.85, (k ? 0.6 : 1) * vis);
    }
  }

  // Factory-X: the baked arm itself, cut into four parts (viz/v3-icons.js), swung about its shoulder, elbow
  // and wrist. Every 4 s it reaches in (never out: the elbow block sits on the glass), closes its jaws during
  // a short dwell and returns. Positive angles turn clockwise on screen.
  const SHOULDER = [507.5, 302.5], ELBOW = [496.5, 282.5], WRIST = [522.5, 285.5];
  const JAW_TIPS = [[525, 299], [528.5, 294.5]];
  const turn = (p, c, a) => [c[0] + (p[0] - c[0]) * Math.cos(a) - (p[1] - c[1]) * Math.sin(a),
    c[1] + (p[0] - c[0]) * Math.sin(a) + (p[1] - c[1]) * Math.cos(a)];
  const ARM_PARTS = ['armUpper', 'armFingA', 'armFingB', 'armFore']; // draw order: the forearm caps both joints
  function arm(ctx, t, R) {
    const cyc = x => ((x % 4) + 4) % 4;
    const reach = x => env(cyc(x), 0, 1.5, 0.5, 1.5); // 1.5 s down, 0.5 s dwell, 1.5 s up, 0.5 s rest
    const ds = R * 10 * DEG * reach(t), de = R * 17 * DEG * reach(t - 0.2);
    const pinch = env(cyc(t), 1.45, 0.15, 1.9, 0.3); // jaws open on the way down, snap shut in the dwell
    const jaw = R * 5 * DEG * reach(t - 0.35) * (1 - pinch), wrist = -0.6 * de; // gripper keeps pointing down
    const chain = { armUpper: [], armFore: [[ELBOW, de]], armFingA: [[ELBOW, de], [WRIST, wrist + jaw]],
      armFingB: [[ELBOW, de], [WRIST, wrist - jaw]] };
    ARM_PARTS.forEach(k => {
      ctx.save();
      [[SHOULDER, ds], ...chain[k]].forEach(([p, a]) => {
        ctx.translate(p[0], p[1]);
        ctx.rotate(a);
        ctx.translate(-p[0], -p[1]);
      });
      blit(ctx, PIECE[k]);
      ctx.restore();
    });
    const tips = JAW_TIPS.map(p => turn(turn(turn(p, WRIST, wrist), ELBOW, de), SHOULDER, ds));
    return { tip: [(tips[0][0] + tips[1][0]) / 2, (tips[0][1] + tips[1][1]) / 2], pinch: R * env(cyc(t), 1.5, 0.08, 0.05, 0.3) };
  }

  // Aerospace-X: the casing floats; 8 swept blades turn at 225 deg/s (15 deg per GIF frame, never backwards).
  const FAN = [841.5, 301.5, 6.6, 10.2];
  function fan(ctx, dy, spin) {
    const [fx, fy, rx, ry] = FAN;
    const pt = (r, f) => [fx + rx * r * Math.cos(f), fy + dy + ry * r * Math.sin(f)];
    ctx.beginPath();
    ctx.ellipse(fx, fy + dy, rx * 0.95, ry * 0.95, 0, 0, Math.PI * 2);
    ctx.fillStyle = rgba(CYAN, 0.08);
    ctx.fill();
    for (let k = 0; k < 8; k++) {
      const f = spin + k * Math.PI / 4;
      glowLine(ctx, [pt(0.24, f), pt(0.6, f + 0.28), pt(0.93, f + 0.5)], CYAN, k ? 0.6 : 0.9, k ? 0.6 : 1);
    }
    glowLine(ctx, Array.from({ length: 17 }, (_, k) => pt(0.2, 2 * Math.PI * k / 16)), CYAN, 0.8, 1);
  }

  // Energy Data-X: the baked pylon stays; every 2 s a surge climbs the left leg, the right one 0.12 s later,
  // lights the insulators it passes and flashes at the tip.
  const PYLON_LEGS = [plate([[1056, 353], [1063, 300], [1068, 281]]), plate([[1080, 351], [1072, 300], [1068, 281]])];
  const INSULATORS = [[1052, 303], [1084, 303], [1050, 320], [1086, 320]].map(p => [P(p), p[0] < 1068 ? 0 : 1]);
  const PYLON_TIP = P([1068, 281]);
  const SURGE = 0.65, LEG_LAG = 0.12; // s from base to tip; right leg behind the left
  const crossAt = y => (P([0, 353])[1] - y) / (P([0, 353])[1] - PYLON_TIP[1]) * SURGE; // when the surge reaches page y

  const LAMP_COLOR = { research: GREEN, adopters: AMBER, enablers: VIOLET };
  // When a district's tube light lands (stage 4), its windows light up bottom to top once.
  const CITY_ARRIVE = Object.fromEntries(['research', 'adopters', 'enablers'].map((d, i) => [d, S[3] + CITY_TUBES[i].p.len / 520]));
  const BEACONS = Object.entries(DATA.beacons).flatMap(([d, pts]) => pts.map(p => ({ p: P(p), c: LAMP_COLOR[d] })));

  function livingIcons(t, u) { // t: idle clock; u: story clock (stage 4 arrival wave)
    const R = t < INTRO ? smooth(t / 1.5) : 1;
    const bob = phase => 2.2 * R * Math.sin(2 * Math.PI * t / 4 + phase); // plate px, 4 s
    const beat = i => env(u, DOME_ARRIVE[i], 0.06, 0.25, 0.6); // the stage-3 light reaches dome i
    const carDy = bob(0) - 2.5 * env(u, DOME_ARRIVE[0], 0.12, 0.05, 0.35), turbDy = bob(Math.PI); // the car hops
    pageSpace(mid);
    mid.clearRect(0, 0, W, H);

    domeLayer(0, ['carPatch', 'carBody', 'carWheels'], ctx => {
      blit(ctx, PIECE.carPatch);
      blit(ctx, PIECE.carBody, carDy);
      const wheels = () => WHEELS.forEach(w => wheel(ctx, w, carDy, 1.5 * Math.PI * t));
      fadeIn(ctx, R, () => blit(ctx, PIECE.carWheels, carDy), wheels);
      if (beat(0) > 0.003) { ctx.globalAlpha = beat(0); wheels(); } // wheels flare as the light lands
    });
    let jaw = null;
    domeLayer(1, ['robotPatch', ...ARM_PARTS], ctx => {
      blit(ctx, PIECE.robotPatch);
      jaw = arm(ctx, t - DOME_ARRIVE[1] + 1.5, R); // its 4 s cycle reaches and pinches as the light lands
    });
    domeLayer(2, ['turbinePatch', 'turbineCasing', 'turbineFace'], ctx => {
      blit(ctx, PIECE.turbinePatch);
      blit(ctx, PIECE.turbineCasing, turbDy);
      const blades = () => fan(ctx, turbDy, 2 * Math.PI * t / 1.6);
      fadeIn(ctx, R, () => blit(ctx, PIECE.turbineFace, turbDy), blades);
      if (beat(2) > 0.003) { ctx.globalAlpha = beat(2); blades(); } // the fan flares
    });

    // Additive light, page px: pylon surge, sparkles, lamps and beacons.
    const tm = ((t - DOME_ARRIVE[3]) % 2 + 2) % 2; // a surge leaves the base as the stage-3 light lands
    PYLON_LEGS.forEach((p, i) => comet(under, p, (tm - LEG_LAG * i) / SURGE * p.len, 16, CYAN, 0.85 * R, MINI, 6));
    INSULATORS.forEach(([q, i]) => sprite(under, q, 6, CYAN, R * env(tm, LEG_LAG * i + crossAt(q[1]) - 0.04, 0.05, 0.05, 0.3)));
    sprite(under, PYLON_TIP, 8, CYAN, R * env(tm, SURGE + LEG_LAG - 0.04, 0.04, 0.03, 0.25));
    sprite(under, PYLON_TIP, 18, ICE, 0.8 * env(u, DOME_ARRIVE[3] + SURGE + LEG_LAG - 0.04, 0.04, 0.08, 0.5)); // hero flash
    // Three faint motes rise in each dome (the star glint is kept for the stage-3 arrival).
    DOMES.forEach((d, i) => {
      for (let k = 0; k < 3; k++) {
        const tau = (t / 4 + k / 3 + i * 0.13) % 1, a = 0.35 * R * Math.sin(Math.PI * tau);
        const x = d.c[0] + [-0.5, -0.05, 0.45][k] * d.rx + 1.5 * Math.sin(2 * Math.PI * (tau + k * 0.3));
        sprite(under, [x, d.c[1] + 0.55 * d.ry - 16 * tau], 3.2, i < 2 ? TEAL : CYAN, a);
      }
    });
    plateSpace(under);
    BANKS.forEach(b => {
      if (!b.img) return;
      const own = Math.max(Math.min(b.lo, 0.12), env(((t - b.s) % LOOP + LOOP) % LOOP, 0, 0.45, b.hold, 0.65));
      const a = Math.min(1, R * own + 0.6 * env(u, CITY_ARRIVE[b.d] + 0.45 * (1 - b.v), 0.12, 0.2, 0.55));
      if (a <= 0.003) return;
      under.globalAlpha = a;
      under.drawImage(b.img, b.x, b.y);
    });
    under.globalAlpha = 1;
    pageSpace(under);
    BEACONS.forEach(({ p, c }, k) => {
      const tau = ((t / 2 + k * 0.37) % 1) * 2;
      sprite(under, p, 9, c, R * env(tau, 0, 0.08, 0.06, 0.45));
    });
    if (jaw) sprite(under, P(jaw.tip), 5, TEAL, 0.7 * jaw.pinch); // glint as the jaws close
    return { carDy, turbDy, jaw: jaw && P(jaw.tip) };
  }

  // The moment the stage-3 pipe light reaches each dome, its icon answers once.
  function arrival(i, a, st) {
    if (a <= 0.003) return;
    const d = DOMES[i], q = [d.c[0] + 0.42 * d.rx, d.c[1] - 0.42 * d.ry], c = i < 2 ? TEAL : CYAN;
    [[1, 0], [0, 1]].forEach(([dx, dy]) => glowLine(under, [[q[0] - 7 * dx, q[1] - 7 * dy], [q[0] + 7 * dx, q[1] + 7 * dy]], c, 0.8, a));
    sprite(under, q, 4, c, a);
    if (i === 0) [[344, 335], [340, 340]].forEach(p => sprite(under, P([p[0], p[1] + st.carDy]), 7, TEAL, a));
    if (i === 1 && st.jaw) sprite(under, st.jaw, 8, TEAL, a);
    if (i === 2) sprite(under, P([FAN[0], FAN[1] + st.turbDy]), 10, CYAN, a);
    if (i === 3) sprite(under, P([1068, 352]), 11, CYAN, a); // at the base: the surge then climbs to the tip
  }

  // ---------- the heart: the AAS cube on its platform ----------
  // Idle (raw t, periods 2, 4 and 8 s, x R): the cube floats over its glow pool, two sparks chase round its
  // frame, arcs turn in the platform's grooves, droplets orbit it, wisps rise in the side rays and a small
  // wireframe turns inside the glass. Story (u): a lub-dub as each heartbeat pulse reaches the pool, the
  // stage-2 hit, the four domes' colours as the stage-3 light lands on them, the three cities' on stage 4.
  const CUBE_MID = [688, 429]; // where the three faces meet; the AAS label sits on it
  const FACES = [ // the faces in their cities' colours: left research, top adopters, right enablers
    [[[649, 405], [688, 429], [688, 476], [649, 453]], GREEN], [[[688, 381], [727, 405], [688, 429], [649, 405]], AMBER],
    [[[688, 429], [727, 405], [727, 453], [688, 476]], VIOLET]];
  const GROOVES = [[29, 11], [43, 16], [57, 20], [72, 26.5]]; // the platform's rings round (688, 483), plate rx, ry
  const ORBITS = [[4, 11, 46, 14, 0], [4, 11, 46, 14, Math.PI], [8, -12, 54, 17, Math.PI / 2], [8, -12, 54, 17, 1.5 * Math.PI]];
  const WISPS = [631, 636, 641, 646, 730, 735, 740, 744];
  const mix = (a, b, f) => a.map((v, i) => Math.round(v + (b[i] - v) * f));
  const tag = document.querySelector('.aas-cube-tag');
  console.assert(tag, 'v3-live: .aas-cube-tag missing; the cube label will not float');
  let cubeCv = null, cubeCtx = null;
  const pts = (poly, dy = cubeDy) => poly.map(([x, y]) => P([x, y + dy]));
  const poly = (ctx, ps) => { ps.forEach((p, k) => (k ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.closePath(); };

  function heart(t, u, R) {
    const beat = [0, 4].reduce((m, k) => Math.max(m, env(u, k + BEAT, 0.05, 0.03, 0.3) + 0.55 * env(u, k + BEAT + 0.28, 0.05, 0.03, 0.35)), 0);
    const hit = env(u, CUBE_AT, 0.08, 0.15, 0.5); // stage 2
    const lift = Math.sin(2 * Math.PI * t / 4);
    const has = PIECE.cubePatch && PIECE.cube; // no pieces: the baked cube stays, so nothing may float
    cubeDy = has ? -2.2 * R * lift + 0.8 * R * beat + 1.0 * env(u, CUBE_AT, 0.08, 0.06, 0.45) : 0; // plate px; down is +
    const c = P([CUBE_MID[0], CUBE_MID[1] + cubeDy]), k = K;

    // The floating cube: patch, then the cube's own pixels, composed off screen on the device-pixel grid and
    // laid on the mid layer at opacity R (the canvas resamples hard edges a little unlike the plate image, so
    // at t = 0 nothing is drawn and the frame is the plate). Its label rides along.
    if (has && R > 0.003) {
      const [x0, y0] = P([636, 366]), [x1, y1] = P([742, 492]);
      const ox = Math.floor(x0 * DPR), oy = Math.floor(y0 * DPR);
      if (!cubeCv) {
        cubeCv = document.createElement('canvas');
        cubeCv.width = Math.ceil(x1 * DPR) - ox; cubeCv.height = Math.ceil(y1 * DPR) - oy;
        cubeCtx = cubeCv.getContext('2d');
      }
      cubeCtx.setTransform(1, 0, 0, 1, 0, 0);
      cubeCtx.clearRect(0, 0, cubeCv.width, cubeCv.height);
      cubeCtx.setTransform(DPR * K, 0, 0, DPR * KY, DPR * 225 - ox, DPR * 232 - oy); // plateSpace, shifted
      blit(cubeCtx, PIECE.cubePatch);
      blit(cubeCtx, PIECE.cube, cubeDy);
      mid.save();
      mid.setTransform(1, 0, 0, 1, 0, 0);
      mid.globalAlpha = R;
      mid.drawImage(cubeCv, ox, oy);
      mid.restore();
    }
    if (tag) tag.style.transform = Math.abs(cubeDy) < 1e-3 ? '' : `translate(-50%, calc(-50% + ${(cubeDy * KY).toFixed(2)}px))`;

    // Glow pool under the cube: brighter as the cube sinks, and on each beat.
    const pool = R * (0.08 + 0.1 * (0.5 - 0.5 * lift) + 0.45 * beat) + 0.4 * hit;
    if (pool > 0.003) {
      const pc = P([688, 480]), r = 34 * k * (1 + 0.12 * (0.5 + 0.5 * lift));
      under.save();
      under.translate(pc[0], pc[1]);
      under.scale(1, 0.36);
      const g = under.createRadialGradient(0, 0, 0, 0, 0, r);
      g.addColorStop(0, rgba(ICE, Math.min(1, 0.6 * pool)));
      g.addColorStop(0.4, rgba(CYAN, 0.35 * pool));
      g.addColorStop(1, rgba(CYAN, 0));
      under.fillStyle = g;
      under.fillRect(-r, -r, 2 * r, 2 * r);
      under.restore();
    }
    // Lub-dub halo: a ring of light just outside the AAS letters, peaking on the cube's faces.
    const halo = 0.9 * R * beat + 0.8 * hit;
    if (halo > 0.003) {
      const g = under.createRadialGradient(c[0], c[1], 0, c[0], c[1], 84 * k);
      g.addColorStop(0, rgba(CYAN, 0.04 * halo));
      g.addColorStop(38 / 84, rgba(CYAN, 0.26 * halo));
      g.addColorStop(1, rgba(CYAN, 0));
      under.fillStyle = g;
      under.fillRect(c[0] - 84 * k, c[1] - 84 * k, 168 * k, 168 * k);
    }

    // Stage 4: the cube's faces tint in their cities' colours. A tint, not light: added light only turns the
    // bright cyan glass whiter, so this goes on the mid layer (normal blend), letters kept clear.
    const glass = ctx => { ctx.beginPath(); hexPath(ctx); ctx.moveTo(c[0] + 22 * k, c[1]); ctx.ellipse(c[0], c[1], 22 * k, 10 * k, 0, 0, 2 * Math.PI); ctx.clip('evenodd'); };
    if (u > S[3] && u < S[3] + 1) {
    mid.save();
    glass(mid);
    FACES.forEach(([f, col], i) => {
      const a = 0.32 * env(u, S[3] + 0.1 * i, 0.08, 0.15, 0.45);
      if (a <= 0.003) return;
      mid.fillStyle = rgba(col, a);
      mid.beginPath();
      poly(mid, pts(f));
      mid.fill();
    });
    mid.restore();
    }

    // Inside the glass: a sheen and the small turning wireframe.
    under.save();
    glass(under);
    const sh = Math.min(1, Math.max(0, (u - (u >= 6.6 ? 6.6 : 2.6)) / 0.75)); // u 2.6-3.35 and 6.6-7.35
    const shA = R * 0.22 * Math.sin(Math.PI * sh);
    if (shA > 0.003) {
      const x = 640 + 96 * sh, a0 = P([x - 10, 440 + cubeDy]), a1 = P([x + 10, 420 + cubeDy]);
      const g = under.createLinearGradient(a0[0], a0[1], a1[0], a1[1]);
      g.addColorStop(0, rgba(ICE, 0));
      g.addColorStop(0.5, rgba(ICE, shA));
      g.addColorStop(1, rgba(ICE, 0));
      under.fillStyle = g;
      const b0 = P([645, 377 + cubeDy]), b1 = P([731, 480 + cubeDy]);
      under.fillRect(b0[0], b0[1], b1[0] - b0[0], b1[1] - b0[1]);
    }
    if (R > 0.003) { // 1 turn per 8 s, isometric view; 4-fold symmetric, so it repeats every 2 s
      const th = 2 * Math.PI * t / 8, ph = 35.26 * DEG, hs = 14;
      const V = [-1, 1].flatMap(x => [-1, 1].flatMap(y => [-1, 1].map(z => [x * hs, y * hs, z * hs]))).map(([x, y, z]) => {
        const x1 = x * Math.cos(th) + z * Math.sin(th), z1 = -x * Math.sin(th) + z * Math.cos(th);
        return [P([CUBE_MID[0] + x1, CUBE_MID[1] + cubeDy - (y * Math.cos(ph) - z1 * Math.sin(ph))]), y * Math.sin(ph) + z1 * Math.cos(ph)];
      });
      for (let i = 0; i < 8; i++) for (let j = i + 1; j < 8; j++) {
        if ([1, 2, 4].indexOf(i ^ j) < 0) continue; // the 12 edges: vertices differing in one coordinate
        const f = smooth(0.5 + (V[i][1] + V[j][1]) / (4 * hs)); // 0 at the back, 1 in front
        glowLine(under, [V[i][0], V[j][0]], CYAN, 0.9, R * (0.28 + 0.34 * f));
      }
    }
    under.restore();

    // The frame: two sparks chase round it (4 s); it lights on the stage-2 hit and in each dome's colour as
    // the stage-3 light lands on that dome.
    const hex = path([...pts(CUBE_HEX), ...pts(CUBE_HEX), pts(CUBE_HEX)[0]]), lap = hex.len / 2;
    [0, 0.5].forEach(o => comet(under, hex, lap * (1 + ((t / 4 + o) % 1)), 24 * k, CYAN, 0.75 * R, MINI, 5));
    DOME_ARRIVE.forEach((at, i) => glowLine(under, pts(CUBE_HEX), mix(i < 2 ? TEAL : CYAN, ICE, 0.6), 1.2,
      0.22 * env(u, at, 0.05, 0.05, 0.35), true));
    glowLine(under, [P([CUBE_MID[0], CUBE_MID[1] + cubeDy]), ...pts([[649, 405]])], ICE, 1, 0.7 * hit); // inner Y-ribs
    glowLine(under, [P([CUBE_MID[0], CUBE_MID[1] + cubeDy]), ...pts([[727, 405]])], ICE, 1, 0.7 * hit);
    glowLine(under, [P([CUBE_MID[0], CUBE_MID[1] + cubeDy]), ...pts([[688, 476]])], ICE, 1, 0.7 * hit);

    // Platform: two arcs turn clockwise in the second groove (4 s), three anticlockwise in the third (8 s);
    // on each beat a ripple runs out through all four grooves.
    const ring = (i, starts, span, a) => hubArcs(under, GROOVES[i][0] * k, GROOVES[i][1] * KY, starts, span,
      [[4, 0.16 * a, CYAN], [1.2, 0.9 * a, ICE]]);
    const flare = Math.max(beat, hit);
    const idle = R * (0.35 + 0.5 * flare);
    ring(1, [0, Math.PI].map(a => a + 2 * Math.PI * t / 4), 55 * DEG, idle);
    ring(2, [0, 1, 2].map(j => -2 * Math.PI * t / 8 + j * 2 * Math.PI / 3), 30 * DEG, idle);
    [0, 4].forEach(kk => GROOVES.forEach((_, i) =>
      ring(i, [0], 2 * Math.PI, 0.5 * R * env(u, kk + BEAT + 0.055 * i, 0.04, 0.03, 0.3))));

    // Droplets orbit on two tilted tracks (4 s and 8 s); behind the cube they dim and hide.
    ORBITS.forEach(([per, tilt, rx, ry, o]) => {
      const ca = Math.cos(tilt * DEG), sa = Math.sin(tilt * DEG), cen = [688, 434 + cubeDy];
      const at = th => { const x = rx * Math.cos(th), y = ry * Math.sin(th); return P([cen[0] + x * ca - y * sa, cen[1] + x * sa + y * ca]); };
      const th = 2 * Math.PI * t / per + o, back = Math.sin(th) < 0, a = R * (0.725 + 0.275 * Math.max(-1, Math.min(1, 4 * Math.sin(th))));
      if (a <= 0.003) return;
      under.save();
      if (back) outsideCube(under);
      const tr = path(Array.from({ length: 7 }, (_, j) => at(th - 18 * DEG * (1 - j / 6))));
      comet(under, tr, tr.len, tr.len, CYAN, 0.7 * a, MINI, 4);
      sprite(under, at(th), 4, ICE, a);
      under.restore();
    });

    // Wisps rise in the side rays (2 s), and two sparks climb the thread above the cube.
    WISPS.forEach((x, i) => {
      const f = (t / 2 + i * 0.37) % 1, y = 478 - 103 * f, a = 0.4 * R * Math.sin(Math.PI * f);
      if (a <= 0.003) return;
      const p0 = P([x, y]), p1 = P([x, y - 14]);
      const g = under.createLinearGradient(p0[0], p0[1], p1[0], p1[1]);
      g.addColorStop(0, rgba(CYAN, 0));
      g.addColorStop(1, rgba(ICE, a));
      under.strokeStyle = g;
      under.lineWidth = 1;
      under.beginPath();
      under.moveTo(p0[0], p0[1]);
      under.lineTo(p1[0], p1[1]);
      under.stroke();
    });
    [0, 0.5].forEach(o => {
      const f = (t / 2 + o) % 1;
      sprite(under, P([688, 378 - 50 * f]), 5, CYAN, 0.6 * R * Math.sin(Math.PI * f));
    });
  }

  // ---------- one frame ----------
  function draw(t) {
    const intro = t < INTRO;
    const u = intro ? warp(t) : (t - INTRO) % LOOP;
    const R = intro ? smooth(t / 1.5) : 1; // idle and ambient light fade in, so t = 0 is the still poster
    under.clearRect(0, 0, W, H);
    over.clearRect(0, 0, W, H);
    const icons = livingIcons(t, u);
    if (IDTA_LOGO) {
      const f = intro ? 0 : Math.floor(u * IDTA_FPS + 1e-6);
      IDTA_LOGO.style.backgroundPositionY = `${-(f < IDTA_FRAMES ? f : 0) * IDTA_H}px`;
    }
    heart(t, u, R);

    // Heartbeat (u = 0 and 4): a faint pulse climbs the thread; where it meets the hub a thin ring spreads
    // across the platform. The loop opens on it, so something moves at the centre in the first second.
    [0, 4].forEach(k => {
      const hb = u - k;
      if (hb <= 0 || hb > 1.6) return;
      travel(under, THREAD_LOW, hb, 0, 300, 70, CYAN, 0.5 * R, THIN, 12);
      const q = (hb - BEAT) / 0.85;
      if (q > 0 && q < 1) shockwave(under, HUB.c, 38 * K + q * 127 * K, 12 * K + q * 40 * K, R * Math.pow(1 - q, 1.5));
    });

    // Radar: a band of light runs through the highway's own wireframe, left to right with the opening
    // stage, then outward from the centre as the stage-3 pipe light leaves the deck.
    radar(R * 0.55 * env(u, 0.35, 0.1, 1.0, 0.1), (u - 0.35) / 1.2, false);
    radar(R * 0.9 * env(u, 2.75, 0.1, 1.0, 0.1), (u - 2.75) / 1.2, true);

    // Right flank: a packet over the bridge rings the OPC pad (a fainter ping returns later); pips walk the
    // dashed relations into panel B and on to panel C, which then runs its lifecycle lap.
    travel(under, BRIDGE, u, 1.85, 430, 40, CYAN, 0.9, THIN, 12);
    travel(under, BRIDGE_BACK, u, 5.7, 430, 40, CYAN, 0.45, THIN, 10);
    const opcAt = 1.85 + BRIDGE.len / 430;
    [0, 0.18].forEach(dl => {
      const q = (u - opcAt - dl) / 0.6;
      if (q > 0 && q < 1) ellipse(under, { c: OPC.c, rx: OPC.rx * (1 + 0.6 * q), ry: OPC.ry * (1 + 0.6 * q) }, CYAN, 0.7 * (1 - q), THIN);
    });
    pips(DASH_EB, u, 4.0);
    pips(DASH_BC, u, 6.8);

    // Title: a single underline sweep at the very start.
    if (intro && t < 1.2) {
      const e = 1 - Math.pow(1 - Math.min(1, t / 0.75), 2); // power2.out
      comet(under, TITLE_LINE, e * (TITLE_LINE.len + 260), 260, CYAN, 0.8, HAIR, 6); // a hairline sheen, under the letters
    }

    // Step badges glow while their stage runs.
    badgeOrder.forEach((el, i) => glowEl(el, CORAL, env(u, S[i], 0.2, S[i + 1] - S[i] - 0.55, 0.35), 22));

    // 1 · Bedrock
    travel(under, STEP1_ARROW, u, 0.05, 260, 60, CORAL, 1, THIN, 14);
    travel(under, RAMI_EDGE, u, 0.35, 420, 50, CYAN, 1, THIN, 14);
    ellipse(under, NODE, CYAN, env(u, 0.8, 0.12, 0.08, 0.3));

    // 2 · Core & governance: up the thread into the AAS cube.
    const cubeAt = travel(under, THREAD_LOW, u, 1.25, 300, 110, CYAN);
    THREAD_PLAQUES.forEach(q => glowEl(q.el, CYAN, env(u, 1.25 + (THREAD_LOW.pts[0][1] - q.cy) / 300 - 0.1, 0.1, 0.1, 0.35), 16));
    travel(under, path(CUBE_EDGE.map(([x, y]) => P([x, y + cubeDy]))), u, cubeAt - 0.05, 520, 40, CYAN, 1, THIN, 14);
    const hubA = env(u, cubeAt - 0.1, 0.12, 0.1, 0.35); // the platform's outer groove, behind the cube at the back
    hubArcs(under, HUB.rx, HUB.ry, [0], 2 * Math.PI, LAYERS.map(([w, al], i) => [w * 0.8, al * hubA, i === 2 ? ICE : CYAN]));
    glowEl(aasBox, CYAN, env(u, cubeAt, 0.15, 0.25, 0.3), 16);
    smIcons.forEach((el, i) => glowEl(el, CYAN, env(u, cubeAt + 0.12 + 0.14 * i, 0.08, 0.05, 0.18), 12));

    // 3 · Dataspace highway: one dash per pipeline, constant speed, 150 ms apart.
    const deckAt = travel(under, THREAD_DECK, u, S[2], 420, 80, CYAN);
    glowEl(THREAD_PILL.el, CYAN, env(u, S[2] + (THREAD_DECK.pts[0][1] - THREAD_PILL.cy) / 420 - 0.1, 0.1, 0.1, 0.35), 16);
    PIPES.forEach((p, i) => {
      const arr = travel(under, p, u, deckAt - 0.05 + 0.15 * i, 380, 90, CYAN);
      ellipse(under, DOMES[i], CYAN, env(u, arr - 0.04, 0.06, 0.06, 0.14), THIN);
      arrival(i, env(u, arr, 0.05, 0.12, 0.45), icons);
      glowEl(domeLabels[i], CYAN, env(u, arr - 0.04, 0.06, 0.06, 0.3), 16);
    });

    // 4 · Ecosystem city: up the tubes, then one leader + label per district (green -> amber -> violet).
    CITY_TUBES.forEach(({ p, c }) => travel(under, p, u, S[3], 520, 90, c));
    CITY_RIMS.forEach((p, i) => { // a quick V of light up the slab's two front rims
      const d = ['research', 'adopters', 'enablers'][i >> 1];
      travel(under, p, u, CITY_ARRIVE[d] - 0.05, 300, 40, LAMP_COLOR[d], 0.9, MINI, 8);
    });
    LEADERS.forEach(({ p, c }, i) => { // districts 0.18 s apart, their three leaders 90 ms apart
      const arr = travel(under, p, u, 5.0 + 0.18 * Math.floor(i / 3) + 0.09 * (i % 3), 420, 60, c, 1, THIN, 14);
      glowEl(leaderLabels[i], c, env(u, arr - 0.08, 0.1, 0.15, 0.3), 18);
    });

    // Panel A: highlight runs down Create -> Validate -> Host -> View.
    tkCards.forEach((el, i) => glowEl(el, CYAN, env(u, 6.3 + 0.25 * i, 0.1, 0.12, 0.3), 16));
    tkArrows.forEach((p, i) => travel(over, p, u, 6.42 + 0.25 * i, 140, 14, CYAN, 1, THIN, 10));

    // Panel C: one lap of the lifecycle ring.
    const lap = (u - 7.1) / 0.6; // ends by 7.8, leaving a short rest before the seam
    if (lap > 0 && lap < 1.15) {
      const ang = Math.PI * (190 / 180) + 2 * Math.PI * Math.min(lap, 1);
      arcComet(over, RING.cx, RING.cy, RING.r, ang, 1.4, CYAN, 1 - smooth((lap - 1) / 0.15));
    }

    // Feed caption: one stage name, dips to 0 at each boundary to swap text; the dots show the stage.
    const st = CAP_AT.findIndex((x, i) => i < CAPTIONS.length && u >= x && u < CAP_AT[i + 1]);
    if (st < 0) {
      caption.style.opacity = 0;
    } else {
      const edge = Math.min(u - CAP_AT[st], CAP_AT[st + 1] - u);
      caption.style.opacity = smooth(edge / 0.18).toFixed(3);
      capMain.textContent = CAPTIONS[st];
      capDots.forEach((el, i) => { el.style.background = i <= st ? '#7DD3FC' : 'rgba(125,211,252,.22)'; });
    }
  }

  window.setTime = draw;
  if (CAPTURE) {
    loaded.then(() => { window.__ready = true; draw(+(qs.get('t') || 0)); });
    return;
  }
  // Live page: fit the 1920x1080 poster to the window now; the clock starts once the icons decode.
  document.documentElement.style.cssText = 'width:100%;height:100%;';
  document.body.style.cssText = 'width:100%;height:100%;overflow:hidden;';
  root.style.cssText += 'position:fixed;left:0;top:0;transform-origin:0 0;';
  const fit = () => {
    const s = Math.min(innerWidth / W, innerHeight / H);
    root.style.transform = `translate(${(innerWidth - W * s) / 2}px,${(innerHeight - H * s) / 2}px) scale(${s})`;
  };
  fit();
  addEventListener('resize', fit);
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) { // settled poster, exactly as built
    cvMid.remove(); cvUnder.remove(); cvOver.remove(); caption.remove();
    window.__ready = true;
    return;
  }
  loaded.then(start);

  function start() { // Space pauses.
    window.__ready = true;
    let t0 = null, paused = false, tNow = 0;
    addEventListener('keydown', e => {
      if (e.code === 'Space') { paused = !paused; e.preventDefault(); }
    });
    const tick = now => {
      if (t0 === null) t0 = now;
      if (paused) {
        t0 = now - tNow * 1000;
      } else {
        tNow = (now - t0) / 1000;
        if (tNow >= INTRO + LOOP) { tNow = INTRO + ((tNow - INTRO) % LOOP); t0 = now - tNow * 1000; }
        draw(tNow);
      }
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }
})();
