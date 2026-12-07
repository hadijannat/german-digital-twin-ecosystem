// Pure deterministic kinematics & telemetry for the 3D Bionic German Digital Twin Organism-Machine.
// Zero Three.js imports: one source of truth for dimensions, poses, animations, callout anchors,
// verified dataset facts, and camera keyframes across both film and interactive live modes.

export const DURATION = 24.0;
export const FPS = 60;

// Verified German Digital Twin Ecosystem v2.2.0 facts (data/*.json, 2026-12-07)
export const FACTS = {
  entities: 168,
  standards: 59,
  submodelIds: 58,
  submodelDirs: 56,
  ossRepos: 17,
  citations: 218,
  idtaMembers: 142,
  catenaOrgsFrom: 182,
  catenaOrgsTo: 1069,
  jtc24Ens: 'EN 18216, 18219–23',
  layers: {
    1: { id: 'roots', code: '01', verb: 'GOVERN', title: 'Trabecular Root Foundation', subtitle: 'Policy, EU Laws & Standards', count: 22, accent: '#2563EB' },
    2: { id: 'heart', code: '02', verb: 'STANDARDIZE', title: 'Articulated Thoracic Core', subtitle: 'IDTA · AAS v3.2 · OPC UA Bridge', count: 15, accent: '#0284C7' },
    3: { id: 'spine', code: '03', verb: 'BUILD', title: 'Helical Vascular Spine', subtitle: 'IEC 62890 · Eclipse Digital Twin', count: 17, accent: '#059669' },
    4: { id: 'highway', code: '04', verb: 'EXCHANGE', title: 'Sovereign Vascular Membrane', subtitle: 'Manufacturing-X · DSP · Gaia-X 3.0', count: 40, accent: '#0891B2' },
    5: { id: 'canopy', code: '05', verb: 'ADOPT', title: 'Bionic Canopy Petals', subtitle: '90 Verified Ecosystem Actors', count: 90, accent: '#D97706' },
  },
  submodels: [
    { id: '02006', name: 'Nameplate', color: '#0284C7' },
    { id: '02023', name: 'Carbon Footprint', short: 'PCF', color: '#059669' },
    { id: '02035', name: 'Battery Passport', short: 'Battery', color: '#D97706' },
    { id: '02099-1', name: 'EU DPP Core', short: 'DPP', color: '#2563EB' },
    { id: '02027', name: 'Asset Interfaces', short: 'AIMC', color: '#7C3AED' },
  ],
  canopySectors: [
    { id: 'research', label: 'Research & Testbeds', count: 23, detail: '19 Academia · 4 Testbeds', color: '#059669', az: Math.PI * 0.25 },
    { id: 'ot', label: 'OT Hardware', count: 36, detail: 'HARTING · TRUMPF · IEC 61406', color: '#C26D3A', az: -Math.PI * 0.25 },
    { id: 'it', label: 'IT Enablers', count: 25, detail: 'Cumulocity MBO · SAP · Cloud', color: '#4F46E5', az: Math.PI * 0.75 },
    { id: 'integrators', label: 'Integrators', count: 6, detail: 'C-05 System Integrators', color: '#D97706', az: -Math.PI * 0.75 },
  ],
};

// Master dimensional parameter block (metres, floor Y = 0.0)
// Every touching part shares these exact coordinates so nothing floats or collides.
export const DIM = {
  // Layer 01: Trabecular Root Foundation
  plinthR: 1.54,
  plinthInnerR: 0.92,
  plinthH: 0.145,
  trimH: 0.032,
  rootShoeR: 1.30,
  rootTopY: 0.90,
  rootTopR: 0.58,
  gimbalY: 0.50,
  gimbalR: [0.35, 0.285, 0.225],
  ramiCubeEdge: 0.175,

  // Layer 02: Articulated Thoracic Core
  coreBaseY: 0.90,
  coreCenterY: 1.44,
  coreTopY: 1.98,
  coreLowerR: 0.60,
  coreUpperR: 0.56,
  ribMaxR: 0.94,
  glassShellR: 0.83,
  heartOuterR: 0.27,
  heartInnerR: 0.175,
  irisHubR: 0.34,
  irisPetalLen: 0.38,
  irisCount: 5,
  // OPC UA / I4AAS Suspension Bridge (+X direction)
  bridgeStartX: 0.80,
  bridgeEndX: 1.86,
  bridgeMastX: 1.18,
  bridgeMastTopY: 1.96,
  opcR: 0.21,

  // Layer 03: Helical Vascular Spine
  spineBaseY: 1.98,
  spineTopY: 2.94,
  arteryR: 0.135,
  vertebraR: 0.22,
  helixR: 0.285,
  helixTubeR: 0.028,
  helixTurns: 1.75,
  spineBolusCount: 24,

  // Layer 04: Sovereign Vascular Membrane
  membraneBaseY: 2.94,
  membraneDiscY: 2.99,
  membraneR: 1.24,
  membranePadR: 0.98,
  // 4 sectoral pads arranged cleanly for 3/4 visibility without mutual occlusion
  padAz: {
    catena: 0.48,     // +27.5 deg (front-right)
    factory: -0.92,   // -52.7 deg (front-left)
    aero: 2.04,       // +117 deg (rear-right)
    energy: -2.42,    // -138.6 deg (rear-left)
  },
  factoryL1: 0.26,
  factoryL2: 0.22,
  aeroShroudR: 0.215,
  aeroBlades: 12,
  energyPylonH: 0.42,

  // Layer 05: Bionic Canopy Petals
  canopyMastTopY: 3.56,
  canopyHubY: 3.64,
  canopyHubR: 0.29,
  canopyPetalLen: 0.86,

  // Exploded vertical displacements (metres at explode = 1.0)
  explodeY: [0.0, 0.34, 0.72, 1.14, 1.56],

  // Circular IEC 62890 feedback loop
  feedbackR: 1.62,
  feedbackCount: 24,
};

// Pure math helpers
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, k) => a + (b - a) * k;
export const easeInOut = (x) => {
  const u = clamp(x, 0, 1);
  return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
};
export const easeOut = (x) => 1 - Math.pow(1 - clamp(x, 0, 1), 3);
export const smoother = (x) => {
  const u = clamp(x, 0, 1);
  return u * u * u * (u * (u * 6 - 15) + 10);
};
export const stepSmooth = (a, b, t) => smoother((t - a) / (b - a));

// Timeline beats matching bionic-film/timeline.json exactly
export const BEATS = [
  {
    id: 'hero_intro',
    at: 0.0,
    focus: 0,
    tag: 'LIVING ECOSYSTEM · 2026',
    headline: 'German Digital Twin',
    sub: '5 articulated bionic layers · 168 verified entities',
    kpis: [
      { v: '168', k: 'Entities' },
      { v: '59', k: 'Standards' },
      { v: '58', k: 'IDTA Templates' },
      { v: '218', k: 'Citations' },
    ],
  },
  {
    id: 'roots_govern',
    at: 2.5,
    focus: 1,
    tag: '01 · GOVERN · BEDROCK',
    headline: 'Trabecular Root Foundation',
    sub: 'BMWE · BMFTR · BMDS · EU DPP · IEC 63278-4',
    kpis: [
      { v: '22', k: 'Bedrock Entities' },
      { v: '6 ENs', k: 'JTC 24 DPP' },
      { v: 'Feb 2027', k: 'Battery Reg' },
      { v: '17.0', k: 'ECLASS' },
    ],
  },
  {
    id: 'heart_cutaway',
    at: 6.0,
    focus: 2,
    tag: '02 · STANDARDIZE · CUTAWAY',
    headline: 'AAS v3.2 Core & OPC UA Bridge',
    sub: '5 submodel iris petals unfold · OPC 30270 I4AAS',
    kpis: [
      { v: '142', k: 'IDTA Members' },
      { v: 'v3.2', k: 'AAS + Batch' },
      { v: '58 IDs', k: '56 Dirs' },
      { v: '02027', k: 'AIMC Bridge' },
    ],
  },
  {
    id: 'oss_spine',
    at: 10.5,
    focus: 3,
    tag: '03 · BUILD · DIGITAL THREAD',
    headline: 'Helical Open-Source Spine',
    sub: 'Create → Validate → Host → View · Eclipse Digital Twin',
    kpis: [
      { v: '17', k: 'OSS Repos' },
      { v: 'IEC 62890', k: 'Type→Inst.' },
      { v: 'Pre-Host', k: 'Validate Gate' },
      { v: '6', k: 'Lifecycle Stages' },
    ],
  },
  {
    id: 'highway_exchange',
    at: 14.0,
    focus: 4,
    tag: '04 · EXCHANGE · MANUFACTURING-X',
    headline: 'Sovereign Vascular Membrane',
    sub: 'Catena-X LIVE · Factory-X · Aerospace-X · energy data-X',
    kpis: [
      { v: '1,069', k: 'Catena-X Orgs' },
      { v: '40', k: 'Dataspace Nodes' },
      { v: 'DIS 26450', k: 'DSP Protocol' },
      { v: '3.0', k: 'Gaia-X Trust' },
    ],
  },
  {
    id: 'canopy_explode',
    at: 18.0,
    focus: 5,
    tag: '05 · ADOPT · EXPLODED BLOOM',
    headline: 'Bionic Canopy & Return Flow',
    sub: 'Research 23 · OT 36 · IT 25 · Integrators 6',
    kpis: [
      { v: '90', k: 'Adopter Actors' },
      { v: '36', k: 'OT Hardware' },
      { v: '25', k: 'IT Enablers' },
      { v: '6', k: 'Integrators' },
    ],
  },
  {
    id: 'reassemble_finale',
    at: 21.5,
    focus: 0,
    tag: 'OPEN ARCHITECTURE · CC-BY-4.0',
    headline: 'One Sovereign Industrial Organism',
    sub: '168 Entities · 59 Standards · 58 Templates · 218 Verified Citations',
    kpis: [
      { v: '168', k: 'Entities' },
      { v: '59', k: 'Standards' },
      { v: '58', k: 'Templates' },
      { v: '218', k: 'Citations' },
    ],
  },
];

// Camera preset viewpoints (azimuth rad from +Z toward +X, elevation rad, distance m, target [tx,ty,tz])
// Tuned so the full mechanism sits cleanly between top and bottom Swiss HUD cards with >= 60px breathing room.
export const VIEWS = {
  overview: { tx: 0.22, ty: 1.98, tz: 0.0, az: 0.44, el: 0.22, d: 11.20, sx: -52, sy: -36 },
  roots:    { tx: 0.00, ty: 0.46, tz: 0.0, az: 0.64, el: 0.36, d: 4.95,  sx: -20, sy: -26 },
  heart:    { tx: 0.58, ty: 1.44, tz: 0.0, az: 0.28, el: 0.16, d: 5.75,  sx: -12, sy: -22 },
  spine:    { tx: 0.00, ty: 2.44, tz: 0.0, az: -0.38, el: 0.14, d: 3.35, sx: -16, sy: -16 },
  highway:  { tx: 0.00, ty: 3.04, tz: 0.0, az: 0.26, el: 0.52, d: 5.05,  sx: -18, sy: -26 },
  canopy:   { tx: 0.14, ty: 2.94, tz: 0.0, az: 0.48, el: 0.20, d: 15.20, sx: -32, sy: -26 },
  finale:   { tx: 0.22, ty: 1.98, tz: 0.0, az: 0.50, el: 0.22, d: 11.20, sx: -52, sy: -36 },
};

export function beatAt(t) {
  let cur = BEATS[0];
  for (const b of BEATS) {
    if (t >= b.at - 1e-6) cur = b;
  }
  return cur;
}

// Pure film script state as a function of time t in [0, 24]
export function filmState(t) {
  const ct = clamp(t, 0, DURATION);
  const beat = beatAt(ct);

  // Glass cutaway engages crisply into heart_cutaway (5.85..6.45), eases back before oss_spine
  const cutaway =
    stepSmooth(5.85, 6.45, ct) * (1 - stepSmooth(10.15, 10.75, ct)) +
    0.30 * stepSmooth(17.95, 18.85, ct) * (1 - stepSmooth(21.15, 21.85, ct));

  // 5 AAS v3.2 iris petals physically unfold open right as cutaway reveals the heart
  const irisOpen =
    stepSmooth(5.90, 6.65, ct) * (1 - stepSmooth(10.10, 10.70, ct)) +
    0.70 * stepSmooth(18.00, 18.90, ct) * (1 - stepSmooth(21.15, 21.85, ct));

  // Exploded bloom: rises dramatically at 17.85..18.85, holds, snaps back crisply at 21.15..21.95
  const explode = stepSmooth(17.85, 18.85, ct) * (1 - stepSmooth(21.15, 21.95, ct));

  // Keyframed camera choreography aligned tightly to the 7 beats so every +0.3s beat tile is cleanly framed
  const keys = [
    [0.0,  { ...VIEWS.overview, az: 0.40 }],
    [2.10, { ...VIEWS.overview, az: 0.52 }],
    [2.78, { ...VIEWS.roots,    az: 0.54 }],
    [5.65, { ...VIEWS.roots,    az: 0.90 }],
    [6.28, { ...VIEWS.heart,    az: 0.24 }],
    [10.05,{ ...VIEWS.heart,    az: 0.42, d: 5.55 }],
    [10.75,{ ...VIEWS.spine,    az: -0.46 }],
    [13.60,{ ...VIEWS.spine,    az: -0.06, ty: 2.52 }],
    [14.28,{ ...VIEWS.highway,  az: 0.18, el: 0.50 }],
    [17.55,{ ...VIEWS.highway,  az: 0.58, el: 0.54 }],
    [18.35,{ ...VIEWS.canopy,   az: 0.42, ty: 2.94, d: 15.20 }],
    [21.05,{ ...VIEWS.canopy,   az: 0.66, ty: 2.98, d: 15.30 }],
    [21.88,{ ...VIEWS.finale,   az: 0.44, d: 11.20 }],
    [24.0, { ...VIEWS.finale,   az: 0.54, d: 11.10 }],
  ];

  let cam = keys[0][1];
  for (let i = 0; i < keys.length - 1; i++) {
    const [t0, a] = keys[i];
    const [t1, b] = keys[i + 1];
    if (ct <= t1 || i === keys.length - 2) {
      const k = smoother((ct - t0) / Math.max(1e-4, t1 - t0));
      cam = {
        tx: lerp(a.tx, b.tx, k),
        ty: lerp(a.ty, b.ty, k),
        tz: lerp(a.tz, b.tz, k),
        az: lerp(a.az, b.az, k),
        el: lerp(a.el, b.el, k),
        d:  lerp(a.d,  b.d,  k),
        sx: lerp(a.sx, b.sx, k),
        sy: lerp(a.sy, b.sy, k),
      };
      break;
    }
  }

  return {
    t: ct,
    beat,
    focus: beat.focus,
    cutaway: clamp(cutaway, 0, 1),
    irisOpen: clamp(irisOpen, 0, 1),
    explode: clamp(explode, 0, 1),
    cam,
  };
}

// Adjusts camera distance and screen shift cleanly for 16:9 vs 4:5 portrait viewports
export function cameraForAspect(cam, w, h) {
  const aspect = w / h;
  const portrait = aspect < 1.05;
  if (!portrait) return cam;
  // On 4:5 portrait (900x1125), pull distance so full width + OPC UA bridge fit comfortably inside margins,
  // center horizontally (sx=0), and shift view upward (sy < 0 moves camera window down -> subject sits higher above bottom HUD!).
  const kDist = Math.max(1.0, (1.42 / aspect) * 0.80);
  return {
    ...cam,
    d: cam.d * kDist,
    sx: 0,
    sy: -102,
  };
}

// Compute complete deterministic pose of every mechanism component from (t, controls)
export function computePose(t, opts = {}) {
  const explode = clamp(opts.explode ?? 0, 0, 1);
  const cutaway = clamp(opts.cutaway ?? 0, 0, 1);
  const irisOpen = clamp(opts.irisOpen ?? Math.max(cutaway, explode * 0.7), 0, 1);
  const focus = opts.focus ?? 0;

  // Vertical offsets for the 5 structural layers
  const layerY = DIM.explodeY.map((dy) => dy * explode);

  // Layer 01: RAMI 4.0 precision 3-axis gimbal
  const gimbal = {
    outerY: t * 0.42,
    midX: Math.sin(t * 0.65) * 0.48,
    innerZ: Math.cos(t * 0.85) * 0.52,
    cubeSpin: t * 0.55,
  };

  // Layer 02: Thoracic Core + AAS v3.2 Crystal Heart + 5 Iris Petals + OPC UA Bridge
  const heartBreath = 1.0 + 0.036 * Math.sin(t * 2.3);
  const heartOuterRotY = t * 0.55;
  const heartInnerRotY = -t * 0.92;
  const heartInnerRotX = Math.sin(t * 0.7) * 0.25;

  // Iris petals swing smoothly outward from closed cup (0.20 rad) to open flower (1.16 rad)
  const irisTilt = lerp(0.20, 1.16, easeInOut(irisOpen));
  const irisRadial = lerp(0.0, 0.14, easeInOut(irisOpen));

  // OPC UA / I4AAS rotary transceiver + 8 golden signal boluses crossing the suspension bridge
  const opcRotA = t * 1.35;
  const opcRotB = -t * 0.95;
  const bridgeBoluses = [];
  for (let i = 0; i < 8; i++) {
    const dir = i % 2 === 0 ? 1 : -1;
    const phase = (t * 0.48 + i * 0.125) % 1;
    const u = dir > 0 ? phase : 1 - phase;
    const x = lerp(DIM.bridgeStartX + 0.05, DIM.bridgeEndX - 0.18, u);
    const z = (dir > 0 ? 0.048 : -0.048);
    const y = DIM.coreCenterY + layerY[1] + Math.sin(u * Math.PI) * 0.035;
    const pulse = 0.78 + 0.28 * Math.sin(u * Math.PI);
    bridgeBoluses.push({ x, y, z, s: pulse });
  }

  // Layer 03: Helical Vascular Spine (24 ascending instanced boluses along twin emerald helices)
  const spineBoluses = [];
  const spineH = DIM.spineTopY - DIM.spineBaseY;
  for (let i = 0; i < DIM.spineBolusCount; i++) {
    const strand = i % 2;
    const u = (t * 0.24 + i / DIM.spineBolusCount) % 1;
    const angle = u * Math.PI * 2 * DIM.helixTurns + strand * Math.PI;
    const y = DIM.spineBaseY + layerY[2] + u * spineH;
    const x = Math.cos(angle) * DIM.helixR;
    const z = Math.sin(angle) * DIM.helixR;
    const fade = Math.sin(u * Math.PI);
    spineBoluses.push({ x, y, z, s: 0.45 + 0.75 * fade });
  }

  // Layer 04: Sovereign Vascular Membrane + 4 Animated Sectoral Assemblies
  const mY = DIM.membraneDiscY + layerY[3];
  const catenaPulse = (t * 0.72) % 1;

  // Factory-X 3-joint articulated bionic robot arm executing smooth pick-and-place
  const armPhase = t * 1.15;
  const factoryArm = {
    turretY: Math.sin(armPhase * 0.5) * 0.65,
    shoulderZ: 0.42 + 0.28 * Math.sin(armPhase),
    elbowZ: -0.95 - 0.34 * Math.cos(armPhase),
    wristZ: -0.35 + 0.22 * Math.sin(armPhase + 0.8),
    grip: 0.012 + 0.016 * (0.5 + 0.5 * Math.sin(armPhase * 2.0)),
  };

  // Aerospace-X 12-blade ducted turbofan rotor
  const aeroRotor = t * 8.4;

  // energy data-X harmonic induction halos
  const energyHaloA = Math.sin(t * 2.2) * 0.045;
  const energyHaloB = Math.cos(t * 2.2) * 0.045;

  // Radial membrane boluses (16 pulses along the 4 sectoral conduits)
  const membraneBoluses = [];
  const padKeys = ['catena', 'factory', 'aero', 'energy'];
  for (let i = 0; i < 16; i++) {
    const pIdx = i % 4;
    const az = DIM.padAz[padKeys[pIdx]];
    const dir = Math.floor(i / 4) % 2 === 0 ? 1 : -1;
    const raw = (t * 0.42 + i * 0.19) % 1;
    const u = dir > 0 ? raw : 1 - raw;
    const r = lerp(0.24, DIM.membranePadR - 0.14, u);
    membraneBoluses.push({
      x: Math.sin(az) * r,
      y: mY + 0.025,
      z: Math.cos(az) * r,
      s: 0.55 + 0.55 * Math.sin(u * Math.PI),
    });
  }

  // Layer 05: Bionic Canopy Petals bloom outward smoothly with explode
  const canopyBloomPitch = lerp(0.0, 0.50, easeInOut(explode));
  const canopyBloomRadial = lerp(0.0, 0.28, easeInOut(explode));
  const canopyFloat = Math.sin(t * 1.4) * 0.014;

  // Circular IEC 62890 descending golden feedback motes (Layer 05 -> Layer 01)
  const feedbackMotes = [];
  const topReturnY = DIM.canopyHubY + layerY[4] + 0.10;
  const botReturnY = DIM.plinthH + 0.10;
  for (let i = 0; i < DIM.feedbackCount; i++) {
    const lane = i % 4;
    const az = lane * (Math.PI * 0.5) + Math.PI * 0.25;
    const u = (t * 0.14 + i / DIM.feedbackCount) % 1; // 0 at top, 1 at bottom
    const y = lerp(topReturnY, botReturnY, u);
    const bulge = Math.sin(u * Math.PI) * 0.26;
    const r = DIM.feedbackR + bulge + explode * 0.18;
    const twist = az + Math.sin(u * Math.PI) * 0.14;
    feedbackMotes.push({
      x: Math.sin(twist) * r,
      y,
      z: Math.cos(twist) * r,
      s: 0.4 + 0.7 * Math.sin(u * Math.PI),
    });
  }

  // Exact 3D anchor coordinates for focused layer HUD callouts (always synced with geometry!)
  const padPos = (key, dy = 0.18) => {
    const az = DIM.padAz[key];
    return [Math.sin(az) * DIM.membranePadR, mY + dy, Math.cos(az) * DIM.membranePadR];
  };

  const anchors = {
    1: [
      { id: 'rami',   label: 'RAMI 4.0',         sub: '3-Axis Gimbal',           pos: [0, DIM.gimbalY + layerY[0] + 0.16, 0], side: 'left' },
      { id: 'min',    label: 'BMWE · BMFTR · BMDS', sub: 'Federal Policy (May 2025)', pos: [DIM.rootShoeR * 0.71, 0.28, DIM.rootShoeR * 0.71], side: 'right' },
      { id: 'dpp',    label: 'EU DPP · Battery Reg', sub: '6 JTC 24 ENs · Feb 2027', pos: [-DIM.rootShoeR * 0.71, 0.28, DIM.rootShoeR * 0.71], side: 'left' },
      { id: 'std',    label: 'IEC 63278 · ECLASS 17', sub: 'ISO 23247-5/-6:2026',   pos: [DIM.rootShoeR * 0.71, 0.28, -DIM.rootShoeR * 0.71], side: 'right' },
    ],
    2: [
      { id: 'aas',    label: 'AAS v3.2 Heart',   sub: 'Role + Batch · IDTA 142', pos: [0, DIM.coreCenterY + layerY[1] + 0.10, 0], side: 'left' },
      { id: 'iris',   label: '5 Submodel Petals', sub: '02006 · 02023 · 02035 · 02099 · 02027', pos: [-0.46, DIM.coreCenterY + layerY[1] - 0.14, 0.40], side: 'left' },
      { id: 'opc',    label: 'OPC UA · I4AAS',   sub: 'OPC 30270 Suspension Bridge', pos: [DIM.bridgeEndX, DIM.coreCenterY + layerY[1] + 0.48, 0], side: 'right' },
    ],
    3: [
      { id: 'artery', label: 'IEC 62890 Thread', sub: 'Type → Batch → Instance', pos: [0, DIM.spineBaseY + layerY[2] + 0.72, 0], side: 'left' },
      { id: 'gate',   label: 'Validate Gate',    sub: 'Pre-Deploy Conformance',  pos: [0.30, DIM.spineBaseY + layerY[2] + 0.44, 0.12], side: 'right' },
      { id: 'oss',    label: 'Eclipse Digital Twin', sub: '17 OSS Repos · BaSyx', pos: [-0.28, DIM.spineBaseY + layerY[2] + 0.20, 0.18], side: 'left' },
    ],
    4: [
      { id: 'catena', label: 'Catena-X',         sub: '● LIVE · 1,069 Orgs',     pos: padPos('catena', 0.20), side: 'right' },
      { id: 'factory',label: 'Factory-X',        sub: 'Articulated OT Cell',     pos: padPos('factory', 0.34), side: 'left' },
      { id: 'aero',   label: 'Aerospace-X',      sub: '12-Blade Turbofan',       pos: padPos('aero', 0.26), side: 'right' },
      { id: 'energy', label: 'energy data-X',    sub: 'Grid Telemetry Pylon',    pos: padPos('energy', 0.36), side: 'left' },
    ],
    5: [
      { id: 'res',    label: 'Research (23)',    sub: '19 Academia · 4 Testbeds', pos: [0.85, DIM.canopyHubY + layerY[4] + 0.35, 0.85], side: 'right' },
      { id: 'ot',     label: 'OT Hardware (36)', sub: 'HARTING · TRUMPF · IEC 61406', pos: [-0.85, DIM.canopyHubY + layerY[4] + 0.35, 0.85], side: 'left' },
      { id: 'it',     label: 'IT Enablers (25)', sub: 'Cumulocity MBO · SAP',    pos: [0.85, DIM.canopyHubY + layerY[4] + 0.30, -0.85], side: 'right' },
      { id: 'int',    label: 'Integrators (6)',  sub: 'C-05 System Integrators', pos: [-0.85, DIM.canopyHubY + layerY[4] + 0.30, -0.85], side: 'left' },
    ],
  };

  return {
    t,
    focus,
    explode,
    cutaway,
    irisOpen,
    layerY,
    gimbal,
    heartBreath,
    heartOuterRotY,
    heartInnerRotY,
    heartInnerRotX,
    irisTilt,
    irisRadial,
    opcRotA,
    opcRotB,
    bridgeBoluses,
    spineBoluses,
    catenaPulse,
    factoryArm,
    aeroRotor,
    energyHaloA,
    energyHaloB,
    membraneBoluses,
    canopyBloomPitch,
    canopyBloomRadial,
    canopyFloat,
    feedbackMotes,
    anchors: anchors[focus] || [],
  };
}
