// Animated light layer for the v3 poster (viz/v3-live.html).
// The plate and every label stay as Antigravity built them; this file only adds light.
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
  const THREAD_LOW = plate([[688, 657], [688, 575], [688, 483], [688, 432]]);
  const CUBE_EDGE = plate([[650, 406], [687, 385], [725, 406], [725, 450]]);
  const THREAD_DECK = plate([[688, 430], [688, 322]]);
  const PIPES = [ // Catena-X, Factory-X, Aerospace-X, Energy Data-X (same order as .dome-label)
    plate([[686, 320], [627, 323], [530, 359], [463, 386], [443, 391], [420, 387], [343, 361], [332, 356]]),
    plate([[686, 320], [627, 323], [547, 350], [523, 330], [513, 325]]),
    plate([[690, 322], [743, 328], [818, 355], [843, 332]]),
    plate([[690, 322], [743, 328], [840, 363], [913, 390], [940, 395], [963, 390], [1040, 365], [1055, 360]]),
  ];
  const DOMES = [[320, 334, 30], [510, 297, 30], [854, 297, 29], [1067, 338, 29]]
    .map(([x, y, r]) => ({ c: P([x, y]), rx: r * K, ry: r * K }));
  const CITY_TUBES = [
    { p: plate([[686, 318], [672, 300], [655, 285], [640, 273], [613, 253], [590, 246], [560, 250], [520, 252], [480, 247], [450, 238], [425, 232]]), c: GREEN },
    { p: plate([[688, 322], [688, 250]]), c: AMBER },
    { p: plate([[690, 318], [703, 313], [713, 290], [740, 260], [783, 245], [830, 250], [867, 252], [913, 247], [953, 232]]), c: VIOLET },
  ];
  const LEADERS = [ // one representative per district; points copied from the poster's SVG leaders
    { label: 'Fraunhofer IOSB', p: path([[444, 238], [542, 238], [575, 294]]), c: GREEN },
    { label: 'Bosch', p: path([[945, 252], [945, 326]]), c: AMBER },
    { label: 'SAP', p: path([[1442, 244], [1348, 244], [1320, 292]]), c: VIOLET },
  ];
  const NODE = { c: P([688, 657]), rx: 36 * K, ry: 13 * K };
  const HUB = { c: P([688, 483]), rx: 72 * K, ry: 22 * K };
  const AAS = P([688, 430]);

  // ---------- timing helpers ----------
  const smooth = x => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x));
  // 0 -> 1 over `rise`, hold, 1 -> 0 over `fall`
  const env = (u, t0, rise, hold, fall) =>
    smooth((u - t0) / rise) * (1 - smooth((u - t0 - rise - hold) / fall));
  // Stage boundaries inside the loop; the intro plays the same stages faster.
  const S = [0, 1.2, 2.6, 4.4, 6.3]; // every stage's light has faded by its end
  const INTRO_KEYS = [0, 0.8, 1.6, 2.7, 4.0];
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
  const LAYERS = [[24, 0.16], [9, 0.42], [3, 1.0]];

  function comet(ctx, p, head, tail, c, alpha = 1) {
    const a = Math.max(0, head - tail), b = Math.min(head, p.len);
    if (b <= a || alpha <= 0) return;
    const n = Math.max(2, Math.ceil((b - a) / 4));
    const pts = [];
    for (let k = 0; k <= n; k++) pts.push(at(p, a + (b - a) * k / n));
    ctx.lineCap = 'butt';
    LAYERS.forEach(([w, al], li) => {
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
    if (head <= p.len) sprite(ctx, pts[n], 26, c, alpha);
  }

  function sprite(ctx, [x, y], r, c, alpha) {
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
  function travel(ctx, p, u, start, speed, tail, c, alpha = 1) {
    const head = (u - start) * speed;
    if (head > 0 && head - tail < p.len) comet(ctx, p, head, tail, c, alpha);
    return start + p.len / speed;
  }

  function ellipse(ctx, e, c, a) {
    if (a <= 0.002) return;
    LAYERS.forEach(([w, al], li) => {
      ctx.lineWidth = w * 0.8;
      ctx.strokeStyle = rgba(li === 2 ? ICE : c, al * a);
      ctx.beginPath();
      ctx.ellipse(e.c[0], e.c[1], e.rx, e.ry, 0, 0, Math.PI * 2);
      ctx.stroke();
    });
  }

  function arcComet(ctx, cx, cy, r, ang, span, c, alpha) {
    const n = 24;
    LAYERS.forEach(([w, al], li) => {
      ctx.lineWidth = w * 0.7;
      for (let k = 0; k < n; k++) {
        const f = (k + 1) / n;
        ctx.strokeStyle = rgba(li === 2 ? ICE : c, al * alpha * f * f);
        ctx.beginPath();
        ctx.arc(cx, cy, r, ang - span + span * k / n, ang - span + span * (k + 1) / n);
        ctx.stroke();
      }
    });
    sprite(ctx, [cx + r * Math.cos(ang), cy + r * Math.sin(ang)], 16, c, alpha);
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
  const [cvUnder, under] = mkCanvas(); // below labels: plaques mask the light for free
  const [cvOver, over] = mkCanvas();   // above everything: panel A arrows and the panel C ring only
  cvOver.style.zIndex = 60;
  root.insertBefore(cvUnder, document.querySelector('.header'));
  root.appendChild(cvOver);

  const caption = document.createElement('div');
  caption.style.cssText = 'position:absolute;left:30px;top:150px;width:270px;z-index:40;opacity:0;pointer-events:none;';
  caption.innerHTML =
    '<div style="font-weight:700;font-size:15px;line-height:1;letter-spacing:.18em;color:#7DD3FC;text-transform:uppercase"></div>' +
    '<div style="margin-top:8px;font-weight:800;font-size:46px;line-height:1.02;letter-spacing:-.02em;color:#F8FAFC"></div>';
  root.appendChild(caption);
  const [capKicker, capMain] = caption.children;
  const CAPTIONS = [['Stage 1 of 4', 'Bedrock'], ['Stage 2 of 4', 'AAS core'], ['Stage 3 of 4', 'Dataspace highway'], ['Stage 4 of 4', 'Ecosystem city']];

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

  // ---------- one frame ----------
  function draw(t) {
    const intro = t < INTRO;
    const u = intro ? warp(t) : (t - INTRO) % LOOP;
    under.clearRect(0, 0, W, H);
    over.clearRect(0, 0, W, H);

    // Ambient: the AAS core breathes once per 4 s (divides the 8 s loop; zero at t = 0, 4, 8, 12).
    const br = 0.5 - 0.5 * Math.cos(2 * Math.PI * t / 4);
    if (br > 0.002) {
      const g = under.createRadialGradient(AAS[0], AAS[1], 0, AAS[0], AAS[1], 80);
      g.addColorStop(0, rgba(CYAN, 0.16 * br));
      g.addColorStop(1, rgba(CYAN, 0));
      under.fillStyle = g;
      under.fillRect(AAS[0] - 80, AAS[1] - 80, 160, 160);
    }

    // Title: a single underline sweep at the very start.
    if (intro && t < 1.2) {
      const e = 1 - Math.pow(1 - Math.min(1, t / 0.75), 2); // power2.out
      comet(under, TITLE_LINE, e * (TITLE_LINE.len + 260), 260, CYAN, 0.9); // under the header: no light on letters
    }

    // Step badges glow while their stage runs.
    badgeOrder.forEach((el, i) => glowEl(el, CORAL, env(u, S[i], 0.2, S[i + 1] - S[i] - 0.55, 0.35), 22));

    // 1 · Bedrock
    travel(under, STEP1_ARROW, u, 0.05, 260, 60, CORAL);
    travel(under, RAMI_EDGE, u, 0.35, 420, 50, CYAN);
    ellipse(under, NODE, CYAN, env(u, 0.8, 0.12, 0.08, 0.3));

    // 2 · Core & governance: up the thread into the AAS cube.
    const cubeAt = travel(under, THREAD_LOW, u, 1.25, 300, 110, CYAN);
    THREAD_PLAQUES.forEach(q => glowEl(q.el, CYAN, env(u, 1.25 + (THREAD_LOW.pts[0][1] - q.cy) / 300 - 0.1, 0.1, 0.1, 0.35), 16));
    travel(under, CUBE_EDGE, u, cubeAt - 0.05, 520, 40, CYAN);
    ellipse(under, HUB, CYAN, env(u, cubeAt - 0.1, 0.12, 0.1, 0.35));
    glowEl(aasBox, CYAN, env(u, cubeAt, 0.15, 0.25, 0.3), 16);
    smIcons.forEach((el, i) => glowEl(el, CYAN, env(u, cubeAt + 0.12 + 0.14 * i, 0.08, 0.05, 0.18), 12));

    // 3 · Dataspace highway: one dash per pipeline, constant speed, 150 ms apart.
    const deckAt = travel(under, THREAD_DECK, u, S[2], 420, 80, CYAN);
    glowEl(THREAD_PILL.el, CYAN, env(u, S[2] + (THREAD_DECK.pts[0][1] - THREAD_PILL.cy) / 420 - 0.1, 0.1, 0.1, 0.35), 16);
    PIPES.forEach((p, i) => {
      const arr = travel(under, p, u, deckAt - 0.05 + 0.15 * i, 380, 90, CYAN);
      ellipse(under, DOMES[i], CYAN, env(u, arr - 0.04, 0.06, 0.06, 0.14));
      glowEl(domeLabels[i], CYAN, env(u, arr - 0.04, 0.06, 0.06, 0.3), 16);
    });

    // 4 · Ecosystem city: up the tubes, then one leader + label per district (green -> amber -> violet).
    CITY_TUBES.forEach(({ p, c }) => travel(under, p, u, S[3], 520, 90, c));
    LEADERS.forEach(({ p, c }, i) => {
      const arr = travel(under, p, u, 5.0 + 0.18 * i, 420, 60, c);
      glowEl(leaderLabels[i], c, env(u, arr - 0.08, 0.1, 0.15, 0.3), 18);
    });

    // Panel A: highlight runs down Create -> Host -> Connect -> View.
    tkCards.forEach((el, i) => glowEl(el, CYAN, env(u, 6.3 + 0.25 * i, 0.1, 0.12, 0.3), 16));
    tkArrows.forEach((p, i) => travel(over, p, u, 6.42 + 0.25 * i, 140, 14, CYAN));

    // Panel C: one lap of the lifecycle ring.
    const lap = (u - 7.1) / 0.6; // ends by 7.8, leaving a short rest before the seam
    if (lap > 0 && lap < 1.15) {
      const ang = Math.PI * (190 / 180) + 2 * Math.PI * Math.min(lap, 1);
      arcComet(over, RING.cx, RING.cy, RING.r, ang, 1.4, CYAN, 1 - smooth((lap - 1) / 0.15));
    }

    // Feed-size caption: one stage name, dips to 0 at each stage boundary to swap text.
    const st = u < S[1] ? 0 : u < S[2] ? 1 : u < S[3] ? 2 : u < S[4] ? 3 : -1;
    if (st < 0) {
      caption.style.opacity = 0;
    } else {
      const edge = Math.min(u - S[st], S[st + 1] - u);
      caption.style.opacity = smooth(edge / 0.18).toFixed(3);
      capKicker.textContent = CAPTIONS[st][0];
      capMain.textContent = CAPTIONS[st][1];
    }
  }

  window.setTime = draw;
  window.__ready = true;

  if (CAPTURE) { draw(+(qs.get('t') || 0)); return; }
  // Live page: fit the 1920x1080 poster to the window and run the clock. Space pauses.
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
    cvUnder.remove(); cvOver.remove(); caption.remove();
    return;
  }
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
})();
