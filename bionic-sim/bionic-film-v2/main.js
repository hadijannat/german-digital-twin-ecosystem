// v2 film of the bionic German Digital Twin machine: 4:5 (900 x 1125 CSS) or 16:9 (1600 x 900), at dpr 1.2.
// Same machine, pose maths and beat times as bionic-film (so out/bionic-score.wav stays in sync);
// new stage look, camera path, wording and overlay. The capture size picks the format.
import { runSim } from 'teardown-kit/runtime.js';
import { computePose, DURATION, FACTS, filmState, FPS, lerp, smoother, stepSmooth } from '../bionic-shared/kin.js';
import { createBionicStage } from '../bionic-shared/stage.js';
import { applyLook } from './look.js';
import { createHud } from './hud.js';

const LOOK = globalThis.__LOOK || 'noir';

// Wording, by beat id from kin.js BEATS. Every figure comes from FACTS or repeats one the v1 film already showed.
// `labels` are keyed by the anchor ids computePose() returns for the focused layer: [title, sub, lift in CSS px so a label clears its part].
const F = FACTS;
const copy = (dark) => {
  const A = dark
    ? ['#7DD3FC', '#60A5FA', '#38BDF8', '#34D399', '#22D3EE', '#FBBF24']
    : ['#0369A1', '#1D4ED8', '#0369A1', '#047857', '#0E7490', '#B45309'];
  return {
    hero_intro: {
      accent: A[0],
      kicker: 'Germany · December 2026',
      headline: 'No central cloud.<br>A federated stack.',
      kpis: [
        { v: F.entities, k: 'Entities' },
        { v: F.standards, k: 'Standards & laws' },
        { v: F.citations, k: 'Verified sources' },
      ],
    },
    roots_govern: {
      accent: A[1],
      kicker: 'Layer 01 · Govern',
      headline: 'Law and standards<br>set the ground.',
      kpis: [
        { v: F.layers[1].count, k: 'Foundation entities' },
        { v: 6, k: 'DPP standards · JTC 24' },
        { v: 'Feb 2027', k: 'Battery passport' },
      ],
      labels: {
        rami: ['RAMI 4.0', 'Reference architecture'],
        min: ['BMWE · BMFTR · BMDS', 'Federal ministries'],
        dpp: ['EU DPP · Battery Reg.', 'Product passports'],
        std: ['IEC 63278 · ECLASS 17.0', 'Standards · semantics'],
      },
    },
    heart_cutaway: {
      accent: A[2],
      kicker: 'Layer 02 · Standardize',
      headline: 'One shell<br>for every asset.',
      kpis: [
        { v: 'v3.2', k: 'AAS specification' },
        { v: F.submodelIds, k: 'IDTA templates' },
        { v: F.idtaMembers, k: 'IDTA members' },
      ],
      labels: {
        aas: ['AAS v3.2', 'Asset Administration Shell'],
        iris: ['Submodels', 'Nameplate · PCF · Battery · DPP'],
        opc: ['OPC UA', 'I4AAS · OPC 30270'],
      },
    },
    oss_spine: {
      accent: A[3],
      kicker: 'Layer 03 · Build',
      headline: 'Open source<br>carries it.',
      kpis: [
        { v: F.ossRepos, k: 'Open-source repos' },
        { v: 6, k: 'Lifecycle stages' },
        { v: 'IEC 62890', k: 'Type → instance' },
      ],
      labels: {
        artery: ['IEC 62890', 'Type → batch → instance'],
        gate: ['Validate', 'Before hosting'],
        oss: ['Eclipse Digital Twin', `${F.ossRepos} repos · BaSyx`],
      },
    },
    highway_exchange: {
      accent: A[4],
      kicker: 'Layer 04 · Exchange',
      headline: 'Data spaces,<br>not data silos.',
      kpis: [
        { v: F.catenaOrgsTo, from: F.catenaOrgsFrom, k: `Catena-X orgs · up from ${F.catenaOrgsFrom}` },
        { v: F.layers[4].count, k: 'Data-space nodes' },
        { v: '3.0', k: 'Gaia-X trust' },
      ],
      labels: {
        catena: ['Catena-X', `Live · ${F.catenaOrgsTo.toLocaleString('en-US')} orgs`],
        factory: ['Factory-X', 'Discrete manufacturing', 70],
        aero: ['Aerospace-X', 'Aviation supply chain', 105],
        energy: ['energy data-X', 'Energy and power grid', 70],
      },
    },
    canopy_explode: {
      accent: A[5],
      kicker: 'Layer 05 · Adopt',
      headline: `${F.layers[5].count} adopters<br>build on it.`,
      kpis: F.canopySectors.map((s) => ({ v: s.count, k: s.label.replace(' & Testbeds', '') })),
      labels: {
        res: ['Research', 'Academia · testbeds'],
        ot: ['OT hardware', 'HARTING · TRUMPF'],
        it: ['IT enablers', 'SAP · Cumulocity'],
        int: ['Integrators', 'Bridging IT and OT', WIDE ? 34 : 0], // 16:9: keep its leader off the OT hardware dot
      },
    },
    reassemble_finale: {
      accent: A[0],
      kicker: 'Open dataset · CC BY 4.0',
      headline: 'Five layers.<br>One open stack.',
      kpis: [
        { v: F.entities, k: 'Entities' },
        { v: F.standards, k: 'Standards & laws' },
        { v: F.citations, k: 'Verified sources' },
      ],
    },
  };
};

// Camera path. Two keys per beat (arrive, leave) so the camera never rests: each beat is a slow
// push-in with an orbit, and the 0.7 s between beats is the move to the next layer.
// 16:9 (1600 x 900): same angles, nearer, and the machine shifted right of the text column.
const WIDE = window.innerWidth / window.innerHeight > 1.05;
// `wide` overrides a key for 16:9, where height is the limit instead of width.
const K = (tx, ty, az, el, d, wide) =>
  WIDE ? { tx, ty, tz: 0, az, el, d: d * 0.8, sx: 370, sy: 30, ...wide } : { tx, ty, tz: 0, az, el, d, sx: 0, sy: -96 };
const KEYS = [
  [0.0, K(0.15, 1.84, 0.16, 0.2, 15.6)],
  [2.15, K(0.15, 1.84, 0.5, 0.22, 14.2)],
  [2.85, K(0.0, 0.42, 0.56, 0.44, 9.0, { d: 10.6, ty: 0.55 })],
  [5.6, K(0.0, 0.42, 1.0, 0.4, 8.2, { d: 9.9, ty: 0.55 })],
  [6.3, K(0.34, 1.46, 0.5, 0.16, 8.8, { d: 7.8 })],
  [10.1, K(0.26, 1.46, 0.92, 0.18, 7.9, { d: 7.1 })],
  [10.8, K(0.0, 2.4, -0.5, 0.12, 6.2)],
  [13.6, K(0.0, 2.44, -0.04, 0.16, 5.5)],
  [14.3, K(0.0, 3.2, 0.06, 0.3, 8.6)],
  [17.5, K(0.0, 3.2, 0.5, 0.26, 8.0)],
  [18.4, K(0.1, 4.1, 0.4, 0.2, 15.4, { d: 17.6, ty: 3.0 })],
  [21.0, K(0.1, 4.1, 0.8, 0.22, 14.6, { d: 17.2, ty: 3.0 })],
  [21.95, K(0.15, 1.84, 0.36, 0.22, 14.8)],
  [24.0, K(0.15, 1.84, 0.62, 0.22, 13.9)],
];

function cameraAt(t) {
  let i = 0;
  while (i < KEYS.length - 2 && t > KEYS[i + 1][0]) i++;
  const [t0, a] = KEYS[i];
  const [t1, b] = KEYS[i + 1];
  // Inside a beat the drift is linear (continuous motion); between beats it eases.
  const inBeat = i % 2 === 0;
  const x = Math.min(1, Math.max(0, (t - t0) / (t1 - t0)));
  const k = inBeat ? x : smoother(x);
  const cam = {};
  for (const key of Object.keys(a)) cam[key] = lerp(a[key], b[key], k);
  return cam;
}

runSim({ duration: DURATION, fps: FPS, theme: 'light', hud: { enabled: false }, director: { enabled: false } }, async ({ canvas }) => {
  const stage = createBionicStage({ canvas });
  const L = applyLook(stage, LOOK);
  document.documentElement.style.background = document.body.style.background = L.page;
  const hud = createHud(document.getElementById('app'), L, copy(L.dark));

  const resize = () => stage.resize(window.innerWidth, window.innerHeight, Math.min(window.devicePixelRatio || 1, 2));
  resize();

  return {
    resize,
    render(t) {
      const st = filmState(t);
      // The machine settles together over the first 1.4 s: motion in the opening second, whole by the hook.
      const settle = 0.2 * (1 - stepSmooth(0.15, 1.4, st.t));
      const pose = computePose(st.t, {
        focus: st.focus,
        cutaway: st.cutaway,
        irisOpen: st.irisOpen,
        explode: Math.max(st.explode, settle),
      });
      // kin.js anchors the OPC UA label 0.48 m above the transceiver ring; point at the ring itself.
      pose.anchors = pose.anchors.map((an) => (an.id === 'opc' ? { ...an, pos: [an.pos[0], an.pos[1] - 0.48, an.pos[2]] } : an));
      stage.frame(pose, cameraAt(st.t));
      hud.update({ t: st.t, beat: st.beat, pose, project: stage.project, w: stage.size.w, h: stage.size.h });
      return {};
    },
  };
});
