// Procedural 3D Bionic German Digital Twin Organism-Machine (Three.js)
// Inspired by Festo Bionic Learning Network × Dieter Rams × generative titanium trabecular bone-truss engineering.
// All dimensions come from kin.js (DIM) so every joint, rib, piston, petal, rotor blade, and anchor aligns exactly.
import * as THREE from 'three';
import { DIM, FACTS, clamp, lerp } from './kin.js';

const V3 = THREE.Vector3;
const Q = THREE.Quaternion;
const UP = new V3(0, 1, 0);
const DUMMY = new THREE.Object3D();

// Helper: exact cylinder/tapered bone strut connecting point A to point B
function makeStrut(a, b, rA, rB, mat, segs = 12) {
  const va = a instanceof V3 ? a : new V3(...a);
  const vb = b instanceof V3 ? b : new V3(...b);
  const dir = new V3().subVectors(vb, va);
  const len = dir.length();
  const geo = new THREE.CylinderGeometry(rB, rA, len, segs, 1, false);
  const mesh = new THREE.Mesh(geo, mat);
  mesh.position.copy(va).addScaledVector(dir, 0.5);
  mesh.quaternion.setFromUnitVectors(UP, dir.normalize());
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  return mesh;
}

// Helper: smooth bionic tubular arch along CatmullRom points
function makeCurveTube(pts, r, tubSegs, radSegs, mat) {
  const curve = new THREE.CatmullRomCurve3(pts.map((p) => (p instanceof V3 ? p : new V3(...p))));
  const geo = new THREE.TubeGeometry(curve, tubSegs, r, radSegs, false);
  const mesh = new THREE.Mesh(geo, mat);
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  return mesh;
}

// Helper: procedural crisp IEC 61406 identification QR plate texture
function makeIEC61406Tex() {
  const c = document.createElement('canvas');
  c.width = 256;
  c.height = 256;
  const g = c.getContext('2d');
  g.fillStyle = '#F5F3EE';
  g.fillRect(0, 0, 256, 256);
  g.strokeStyle = '#334155';
  g.lineWidth = 10;
  g.strokeRect(8, 8, 240, 240);

  // Deterministic QR-like finder patterns & matrix (IEC 61406 ID Link aesthetic)
  g.fillStyle = '#1E293B';
  const cell = 12;
  const ox = 36;
  const oy = 28;
  const drawFinder = (cx, cy) => {
    g.fillRect(ox + cx * cell, oy + cy * cell, cell * 5, cell * 5);
    g.fillStyle = '#F5F3EE';
    g.fillRect(ox + (cx + 1) * cell, oy + (cy + 1) * cell, cell * 3, cell * 3);
    g.fillStyle = '#1E293B';
    g.fillRect(ox + (cx + 2) * cell, oy + (cy + 2) * cell, cell, cell);
  };
  drawFinder(0, 0);
  drawFinder(10, 0);
  drawFinder(0, 10);
  for (let r = 0; r < 15; r++) {
    for (let col = 0; col < 15; col++) {
      if ((r < 6 && col < 6) || (r < 6 && col > 8) || (r > 8 && col < 6)) continue;
      if (((r * 13 + col * 29 + r * col * 7) % 11) < 5) {
        g.fillRect(ox + col * cell, oy + r * cell, cell - 1, cell - 1);
      }
    }
  }
  g.fillStyle = '#0F172A';
  g.font = '700 22px "JetBrains Mono", monospace';
  g.textAlign = 'center';
  g.fillText('IEC 61406', 128, 232);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

// Helper: procedural machined plinth top dial texture
function makePlinthDialTex() {
  const c = document.createElement('canvas');
  c.width = 512;
  c.height = 512;
  const g = c.getContext('2d');
  g.fillStyle = '#F3F1EC';
  g.fillRect(0, 0, 512, 512);
  g.translate(256, 256);

  // Subtle concentric lathe rings
  g.strokeStyle = 'rgba(51,65,85,0.22)';
  g.lineWidth = 2;
  for (const r of [140, 185, 224]) {
    g.beginPath();
    g.arc(0, 0, r, 0, Math.PI * 2);
    g.stroke();
  }
  // 72 precision compass index ticks
  for (let i = 0; i < 72; i++) {
    const a = (i / 72) * Math.PI * 2;
    const major = i % 9 === 0;
    const r0 = major ? 198 : 210;
    const r1 = 222;
    g.strokeStyle = major ? 'rgba(30,41,59,0.55)' : 'rgba(71,85,105,0.25)';
    g.lineWidth = major ? 2.5 : 1.2;
    g.beginPath();
    g.moveTo(Math.cos(a) * r0, Math.sin(a) * r0);
    g.lineTo(Math.cos(a) * r1, Math.sin(a) * r1);
    g.stroke();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function buildBionicMachine() {
  const root = new THREE.Group();

  // ------------------------------------------------------------------ Materials
  // Obey teardown rules strictly: roughness >= 0.45 & envMapIntensity ~0.5 on large metallic surfaces,
  // matte ceramic paired with graphite bevels so near-white never blows out, emissiveIntensity < 1.0!
  const mat = {
    titanium: new THREE.MeshStandardMaterial({
      color: '#9FAAB7',
      metalness: 0.72,
      roughness: 0.48,
      envMapIntensity: 0.52,
    }),
    titaniumSatin: new THREE.MeshStandardMaterial({
      color: '#C4CDD7',
      metalness: 0.62,
      roughness: 0.46,
      envMapIntensity: 0.50,
    }),
    graphite: new THREE.MeshStandardMaterial({
      color: '#374151',
      metalness: 0.52,
      roughness: 0.50,
      envMapIntensity: 0.48,
    }),
    ceramic: new THREE.MeshStandardMaterial({
      color: '#F4F2EC',
      metalness: 0.04,
      roughness: 0.72,
      envMapIntensity: 0.44,
    }),
    ceramicDial: new THREE.MeshStandardMaterial({
      map: makePlinthDialTex(),
      metalness: 0.04,
      roughness: 0.70,
      envMapIntensity: 0.44,
    }),
    copper: new THREE.MeshStandardMaterial({
      color: '#C67446',
      metalness: 0.78,
      roughness: 0.46,
      envMapIntensity: 0.54,
    }),
    brass: new THREE.MeshStandardMaterial({
      color: '#C99B3B',
      metalness: 0.76,
      roughness: 0.46,
      envMapIntensity: 0.52,
    }),
    indigoAnodized: new THREE.MeshStandardMaterial({
      color: '#4F5BD5',
      metalness: 0.66,
      roughness: 0.46,
      envMapIntensity: 0.52,
    }),
    coralBronze: new THREE.MeshStandardMaterial({
      color: '#D47B4A',
      metalness: 0.68,
      roughness: 0.46,
      envMapIntensity: 0.52,
    }),
    jadeGlass: new THREE.MeshPhysicalMaterial({
      color: '#10B981',
      metalness: 0.08,
      roughness: 0.16,
      clearcoat: 0.85,
      clearcoatRoughness: 0.14,
      transparent: true,
      opacity: 0.72,
      envMapIntensity: 0.65,
    }),
    // Layer 02 outer frosted optical glass shell (morphs during Glass Cutaway)
    thoraxGlass: new THREE.MeshPhysicalMaterial({
      color: '#DCEBF5',
      metalness: 0.05,
      roughness: 0.18,
      clearcoat: 0.9,
      clearcoatRoughness: 0.12,
      transparent: true,
      opacity: 0.68,
      depthWrite: false,
      side: THREE.DoubleSide,
      envMapIntensity: 0.6,
    }),
    thoraxCeramicCover: new THREE.MeshStandardMaterial({
      color: '#F2F0EA',
      metalness: 0.06,
      roughness: 0.68,
      transparent: true,
      opacity: 1.0,
      envMapIntensity: 0.45,
    }),
    // AAS v3.2 Heart refractive crystal & glowing core
    heartOuter: new THREE.MeshPhysicalMaterial({
      color: '#7DD3FC',
      emissive: '#0284C7',
      emissiveIntensity: 0.25,
      metalness: 0.1,
      roughness: 0.12,
      clearcoat: 1.0,
      transparent: true,
      opacity: 0.64,
      envMapIntensity: 0.72,
    }),
    heartInner: new THREE.MeshStandardMaterial({
      color: '#38BDF8',
      emissive: '#0284C7',
      emissiveIntensity: 0.72,
      metalness: 0.2,
      roughness: 0.3,
    }),
    sapphireDuct: new THREE.MeshPhysicalMaterial({
      color: '#7DD3FC',
      emissive: '#0369A1',
      emissiveIntensity: 0.16,
      metalness: 0.05,
      roughness: 0.16,
      clearcoat: 0.85,
      transparent: true,
      opacity: 0.42,
      depthWrite: false,
      envMapIntensity: 0.6,
    }),
    emeraldHelix: new THREE.MeshPhysicalMaterial({
      color: '#34D399',
      emissive: '#059669',
      emissiveIntensity: 0.28,
      metalness: 0.06,
      roughness: 0.16,
      clearcoat: 0.85,
      transparent: true,
      opacity: 0.56,
      depthWrite: false,
      envMapIntensity: 0.6,
    }),
    membraneGlass: new THREE.MeshPhysicalMaterial({
      color: '#A5E8F5',
      emissive: '#0891B2',
      emissiveIntensity: 0.12,
      metalness: 0.05,
      roughness: 0.18,
      clearcoat: 0.85,
      transparent: true,
      opacity: 0.44,
      depthWrite: false,
      side: THREE.DoubleSide,
      envMapIntensity: 0.58,
    }),
    // Purposeful accents (strictly emissiveIntensity < 0.85)
    accentBlue: new THREE.MeshStandardMaterial({
      color: '#3B82F6',
      emissive: '#2563EB',
      emissiveIntensity: 0.55,
      roughness: 0.35,
      metalness: 0.2,
    }),
    accentCyan: new THREE.MeshStandardMaterial({
      color: '#22D3EE',
      emissive: '#0891B2',
      emissiveIntensity: 0.58,
      roughness: 0.35,
      metalness: 0.2,
    }),
    accentEmerald: new THREE.MeshStandardMaterial({
      color: '#10B981',
      emissive: '#059669',
      emissiveIntensity: 0.68,
      roughness: 0.32,
      metalness: 0.2,
    }),
    accentGold: new THREE.MeshStandardMaterial({
      color: '#F59E0B',
      emissive: '#D97706',
      emissiveIntensity: 0.72,
      roughness: 0.30,
      metalness: 0.35,
    }),
    catenaRing: new THREE.MeshBasicMaterial({
      color: '#10B981',
      transparent: true,
      opacity: 0.75,
      side: THREE.DoubleSide,
      depthWrite: false,
    }),
    qrPlate: new THREE.MeshStandardMaterial({
      map: makeIEC61406Tex(),
      roughness: 0.55,
      metalness: 0.05,
    }),
  };

  // Layer root groups (positioned by pose.layerY[0..4])
  const layers = [0, 1, 2, 3, 4].map(() => {
    const g = new THREE.Group();
    root.add(g);
    return g;
  });

  // =========================================================================
  // LAYER 01 · TRABECULAR ROOT FOUNDATION (Govern — Policy, EU Laws, Standards)
  // =========================================================================
  const L1 = layers[0];
  {
    // Dark anodized slate-titanium architectural foot-ring grounding the plinth to the studio shadow
    const footRing = new THREE.Mesh(
      new THREE.CylinderGeometry(DIM.plinthR + 0.015, DIM.plinthR + 0.035, 0.044, 8),
      mat.graphite,
    );
    footRing.position.y = 0.022;
    footRing.rotation.y = Math.PI / 8;
    footRing.castShadow = true;
    footRing.receiveShadow = true;
    L1.add(footRing);

    // Chamfered pale-ceramic octagonal base plinth with dark graphite bevel trim
    const plinthBase = new THREE.Mesh(
      new THREE.CylinderGeometry(DIM.plinthR - 0.03, DIM.plinthR, DIM.plinthH - 0.035, 8),
      mat.ceramic,
    );
    plinthBase.position.y = 0.044 + (DIM.plinthH - 0.035) * 0.5;
    plinthBase.rotation.y = Math.PI / 8;
    plinthBase.castShadow = true;
    plinthBase.receiveShadow = true;
    L1.add(plinthBase);

    // Top engraved ceramic dial plate (sits cleanly atop plinth)
    const dial = new THREE.Mesh(
      new THREE.CylinderGeometry(DIM.plinthR - 0.08, DIM.plinthR - 0.08, 0.012, 48),
      mat.ceramicDial,
    );
    dial.position.y = DIM.plinthH + 0.004;
    dial.receiveShadow = true;
    L1.add(dial);

    // Graphite-titanium outer octagonal trim bezel (prevents white-on-white washout!)
    const bezel = new THREE.Mesh(
      new THREE.TorusGeometry(DIM.plinthR - 0.035, 0.022, 12, 8),
      mat.graphite,
    );
    bezel.rotation.x = Math.PI / 2;
    bezel.rotation.z = Math.PI / 8;
    bezel.position.y = DIM.plinthH + 0.008;
    bezel.castShadow = true;
    L1.add(bezel);

    // Recessed titanium inner gimbal well collar
    const wellRim = new THREE.Mesh(
      new THREE.TorusGeometry(0.46, 0.024, 14, 48),
      mat.titanium,
    );
    wellRim.rotation.x = Math.PI / 2;
    wellRim.position.y = DIM.plinthH + 0.018;
    L1.add(wellRim);

    // Upper root receiving collar (joins seamlessly with Layer 02 base at Y = 0.90)
    const topCollar = new THREE.Mesh(
      new THREE.TorusGeometry(DIM.rootTopR, 0.034, 16, 48),
      mat.titanium,
    );
    topCollar.rotation.x = Math.PI / 2;
    topCollar.position.y = DIM.rootTopY - 0.02;
    topCollar.castShadow = true;
    L1.add(topCollar);

    const topCollarTrim = new THREE.Mesh(
      new THREE.TorusGeometry(DIM.rootTopR, 0.014, 12, 48),
      mat.accentBlue,
    );
    topCollarTrim.rotation.x = Math.PI / 2;
    topCollarTrim.position.y = DIM.rootTopY - 0.05;
    L1.add(topCollarTrim);

    // 4 Generative Trabecular Bone-Truss Titanium Root Arches (45, 135, 225, 315 deg)
    const rootAz = [Math.PI * 0.25, Math.PI * 0.75, -Math.PI * 0.75, -Math.PI * 0.25];
    for (let i = 0; i < 4; i++) {
      const a = rootAz[i];
      const ca = Math.cos(a);
      const sa = Math.sin(a);
      const tx = -sa;
      const tz = ca;

      // Twin organic curved titanium main bone ribs (slightly spread tangentially like a trabecular arch)
      for (const side of [-1, 1]) {
        const spBase = 0.14 * side;
        const spMid = 0.095 * side;
        const spTop = 0.055 * side;
        const pts = [
          [ca * DIM.rootShoeR + tx * spBase, DIM.plinthH, sa * DIM.rootShoeR + tz * spBase],
          [ca * 1.12 + tx * spMid, 0.44, sa * 1.12 + tz * spMid],
          [ca * 0.84 + tx * spMid * 0.85, 0.72, sa * 0.84 + tz * spMid * 0.85],
          [ca * DIM.rootTopR + tx * spTop, DIM.rootTopY - 0.02, sa * DIM.rootTopR + tz * spTop],
        ];
        L1.add(makeCurveTube(pts, 0.026, 24, 10, mat.titanium));
      }

      // Inner compression chord & trabecular cross-braces
      const innerPts = [
        [ca * (DIM.rootShoeR - 0.22), DIM.plinthH, sa * (DIM.rootShoeR - 0.22)],
        [ca * 0.88, 0.42, sa * 0.88],
        [ca * (DIM.rootTopR - 0.04), DIM.rootTopY - 0.03, sa * (DIM.rootTopR - 0.04)],
      ];
      L1.add(makeCurveTube(innerPts, 0.016, 18, 8, mat.graphite));

      // Diagonal trabecular webbing struts tying outer twin ribs to inner chord
      const webLevels = [
        { pL: [ca * 1.14 + tx * 0.10, 0.36, sa * 1.14 + tz * 0.10], pR: [ca * 1.14 - tx * 0.10, 0.36, sa * 1.14 - tz * 0.10], pIn: [ca * 0.96, 0.28, sa * 0.96] },
        { pL: [ca * 0.95 + tx * 0.085, 0.60, sa * 0.95 + tz * 0.085], pR: [ca * 0.95 - tx * 0.085, 0.60, sa * 0.95 - tz * 0.085], pIn: [ca * 0.78, 0.56, sa * 0.78] },
      ];
      for (const w of webLevels) {
        L1.add(makeStrut(w.pL, w.pR, 0.011, 0.011, mat.titaniumSatin, 8));
        L1.add(makeStrut(w.pL, w.pIn, 0.010, 0.010, mat.titaniumSatin, 8));
        L1.add(makeStrut(w.pR, w.pIn, 0.010, 0.010, mat.titaniumSatin, 8));
      }

      // Sleek Structural Root Node mounted cleanly at the plinth anchor shoe
      const node = new THREE.Group();
      node.position.set(ca * (DIM.rootShoeR - 0.02), DIM.plinthH, sa * (DIM.rootShoeR - 0.02));
      node.rotation.y = -a + Math.PI / 2;

      const shoe = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.06, 0.22), mat.graphite);
      shoe.position.y = 0.03;
      shoe.castShadow = true;
      node.add(shoe);

      const cap = new THREE.Mesh(new THREE.BoxGeometry(0.30, 0.085, 0.17), mat.ceramic);
      cap.position.y = 0.10;
      cap.castShadow = true;
      node.add(cap);

      const strip = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.016, 0.028), i === 1 ? mat.accentCyan : mat.accentBlue);
      strip.position.set(0, 0.148, 0.05);
      node.add(strip);

      // Differentiate the 4 root modules subtly with industrial micro-details
      if (i === 0) {
        // BMWE / BMFTR / BMDS: 3 parallel federal ministry fins
        for (const ox of [-0.08, 0, 0.08]) {
          const fin = new THREE.Mesh(new THREE.BoxGeometry(0.035, 0.055, 0.09), mat.titanium);
          fin.position.set(ox, 0.168, -0.02);
          node.add(fin);
        }
      } else if (i === 1) {
        // EU DPP · Battery Reg: twin battery passport cells
        for (const ox of [-0.055, 0.055]) {
          const cell = new THREE.Mesh(new THREE.CylinderGeometry(0.034, 0.034, 0.065, 16), mat.titaniumSatin);
          cell.position.set(ox, 0.17, -0.02);
          node.add(cell);
        }
      } else if (i === 2) {
        // IEC 63278 · ISO 23247: precision slotted reference gauge
        for (let k = -2; k <= 2; k++) {
          const rib = new THREE.Mesh(new THREE.BoxGeometry(0.018, 0.05, 0.11), mat.titanium);
          rib.position.set(k * 0.045, 0.165, -0.01);
          node.add(rib);
        }
      } else {
        // ECLASS 17.0 · IEC CDD: semantic index cylinder drum
        const drum = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.055, 0.16, 20), mat.titaniumSatin);
        drum.rotation.z = Math.PI / 2;
        drum.position.set(0, 0.175, -0.01);
        node.add(drum);
      }

      L1.add(node);
    }
  }

  // Central Precision 3-Axis RAMI 4.0 Gimbal Cube
  const gimbalBase = new THREE.Group();
  gimbalBase.position.y = DIM.gimbalY;
  L1.add(gimbalBase);

  // Pedestal stem connecting plinth floor cleanly to outer gimbal yoke
  L1.add(makeStrut([0, DIM.plinthH, 0], [0, DIM.gimbalY - DIM.gimbalR[0] - 0.01, 0], 0.055, 0.038, mat.graphite, 16));

  const gimbalOuter = new THREE.Group();
  const gimbalMid = new THREE.Group();
  const gimbalInner = new THREE.Group();
  const ramiCube = new THREE.Group();
  gimbalBase.add(gimbalOuter);
  gimbalOuter.add(gimbalMid);
  gimbalMid.add(gimbalInner);
  gimbalInner.add(ramiCube);

  {
    // Outer ring + vertical pivot pin
    const r0 = new THREE.Mesh(new THREE.TorusGeometry(DIM.gimbalR[0], 0.015, 12, 48), mat.titanium);
    r0.castShadow = true;
    gimbalOuter.add(r0);
    // Horizontal pins into mid ring
    gimbalOuter.add(makeStrut([-DIM.gimbalR[0], 0, 0], [-DIM.gimbalR[1], 0, 0], 0.011, 0.011, mat.graphite, 10));
    gimbalOuter.add(makeStrut([DIM.gimbalR[1], 0, 0], [DIM.gimbalR[0], 0, 0], 0.011, 0.011, mat.graphite, 10));

    // Middle ring
    const r1 = new THREE.Mesh(new THREE.TorusGeometry(DIM.gimbalR[1], 0.013, 12, 44), mat.titaniumSatin);
    r1.rotation.y = Math.PI / 2;
    gimbalMid.add(r1);
    gimbalMid.add(makeStrut([0, -DIM.gimbalR[1], 0], [0, -DIM.gimbalR[2], 0], 0.010, 0.010, mat.graphite, 10));
    gimbalMid.add(makeStrut([0, DIM.gimbalR[2], 0], [0, DIM.gimbalR[1], 0], 0.010, 0.010, mat.graphite, 10));

    // Inner ring
    const r2 = new THREE.Mesh(new THREE.TorusGeometry(DIM.gimbalR[2], 0.011, 12, 40), mat.graphite);
    gimbalInner.add(r2);
    gimbalInner.add(makeStrut([0, 0, -DIM.gimbalR[2]], [0, 0, -DIM.ramiCubeEdge * 0.5], 0.009, 0.009, mat.titanium, 8));
    gimbalInner.add(makeStrut([0, 0, DIM.ramiCubeEdge * 0.5], [0, 0, DIM.gimbalR[2]], 0.009, 0.009, mat.titanium, 8));

    // RAMI 4.0 precision wireframe + translucent sapphire core cube
    const boxGeo = new THREE.BoxGeometry(DIM.ramiCubeEdge, DIM.ramiCubeEdge, DIM.ramiCubeEdge);
    const coreBox = new THREE.Mesh(boxGeo, mat.sapphireDuct);
    ramiCube.add(coreBox);
    const edges = new THREE.LineSegments(
      new THREE.EdgesGeometry(boxGeo),
      new THREE.LineBasicMaterial({ color: '#1D4ED8' }),
    );
    ramiCube.add(edges);
    // 3 orthogonal RAMI axes ticks inside cube
    ramiCube.add(makeStrut([-0.08, 0, 0], [0.08, 0, 0], 0.006, 0.006, mat.accentBlue, 8));
    ramiCube.add(makeStrut([0, -0.08, 0], [0, 0.08, 0], 0.006, 0.006, mat.accentCyan, 8));
    ramiCube.add(makeStrut([0, 0, -0.08], [0, 0, 0.08], 0.006, 0.006, mat.accentEmerald, 8));
  }

  // =========================================================================
  // LAYER 02 · ARTICULATED THORACIC CORE (IDTA · AAS v3.2 · OPC UA Bridge)
  // =========================================================================
  const L2 = layers[1];
  {
    // CNC-milled lower & upper titanium exoskeleton collars
    const lowCollar = new THREE.Mesh(
      new THREE.CylinderGeometry(DIM.coreLowerR, DIM.coreLowerR + 0.03, 0.09, 32, 1, true),
      mat.titanium,
    );
    lowCollar.position.y = DIM.coreBaseY + 0.045;
    lowCollar.castShadow = true;
    L2.add(lowCollar);

    const lowRing = new THREE.Mesh(
      new THREE.TorusGeometry(DIM.coreLowerR + 0.015, 0.032, 16, 48),
      mat.graphite,
    );
    lowRing.rotation.x = Math.PI / 2;
    lowRing.position.y = DIM.coreBaseY + 0.045;
    L2.add(lowRing);

    const upRing = new THREE.Mesh(
      new THREE.TorusGeometry(DIM.coreUpperR, 0.034, 16, 48),
      mat.titanium,
    );
    upRing.rotation.x = Math.PI / 2;
    upRing.position.y = DIM.coreTopY - 0.035;
    upRing.castShadow = true;
    L2.add(upRing);

    const upTrim = new THREE.Mesh(
      new THREE.TorusGeometry(DIM.coreUpperR, 0.012, 12, 48),
      mat.accentCyan,
    );
    upTrim.rotation.x = Math.PI / 2;
    upTrim.position.y = DIM.coreTopY - 0.068;
    L2.add(upTrim);

    // 3 Symmetric Bionic Rib Arches (ZVEI, VDMA, bitkom) at 120 deg intervals
    // Rotated so azimuth 0 deg (+Z front) is open for crystal-clear camera cutaway view into the Heart,
    // and +X (90 deg) cleanly hosts the OPC UA suspension bridge!
    const ribAz = [Math.PI * 0.18, Math.PI * 0.85, -Math.PI * 0.48];
    for (let i = 0; i < 3; i++) {
      const a = ribAz[i];
      const ca = Math.cos(a);
      const sa = Math.sin(a);
      const tx = -sa;
      const tz = ca;

      // Twin sculpted CNC bionic thoracic ribs bowing out to ribMaxR
      for (const side of [-1, 1]) {
        const sp = 0.065 * side;
        const pts = [
          [ca * DIM.coreLowerR + tx * sp * 0.7, DIM.coreBaseY + 0.05, sa * DIM.coreLowerR + tz * sp * 0.7],
          [ca * (DIM.ribMaxR - 0.04) + tx * sp, DIM.coreCenterY - 0.22, sa * (DIM.ribMaxR - 0.04) + tz * sp],
          [ca * DIM.ribMaxR + tx * sp, DIM.coreCenterY + 0.04, sa * DIM.ribMaxR + tz * sp],
          [ca * (DIM.ribMaxR - 0.08) + tx * sp * 0.9, DIM.coreCenterY + 0.28, sa * (DIM.ribMaxR - 0.08) + tz * sp * 0.9],
          [ca * DIM.coreUpperR + tx * sp * 0.65, DIM.coreTopY - 0.04, sa * DIM.coreUpperR + tz * sp * 0.65],
        ];
        L2.add(makeCurveTube(pts, 0.025, 28, 10, mat.titanium));
      }
      // Cross-flanges uniting each twin bionic rib pair
      for (const yy of [DIM.coreCenterY - 0.22, DIM.coreCenterY + 0.04, DIM.coreCenterY + 0.26]) {
        const rr = yy === DIM.coreCenterY + 0.04 ? DIM.ribMaxR : DIM.ribMaxR - 0.06;
        L2.add(
          makeStrut(
            [ca * rr + tx * 0.065, yy, sa * rr + tz * 0.065],
            [ca * rr - tx * 0.065, yy, sa * rr - tz * 0.065],
            0.013,
            0.013,
            mat.graphite,
            8,
          ),
        );
      }
    }

    // Outer Frosted Optical Glass Shell + Ceramic Carapace Hoods (recede cleanly in Glass Cutaway!)
    const glassShellGeo = new THREE.SphereGeometry(DIM.glassShellR, 40, 24, 0, Math.PI * 2, 0.52, Math.PI - 1.04);
    const glassShell = new THREE.Mesh(glassShellGeo, mat.thoraxGlass);
    glassShell.position.y = DIM.coreCenterY;
    L2.add(glassShell);

    // 3 Ceramic exterior thoracic fairings between ribs (fade softly during Cutaway so interior is unobstructed)
    for (let i = 0; i < 3; i++) {
      const a0 = ribAz[i] + 0.22;
      const shellPlate = new THREE.Mesh(
        new THREE.SphereGeometry(DIM.glassShellR + 0.022, 20, 14, a0, 0.95, 0.72, Math.PI - 1.44),
        mat.thoraxCeramicCover,
      );
      shellPlate.position.y = DIM.coreCenterY;
      shellPlate.castShadow = true;
      L2.add(shellPlate);
    }

    // Central Equatorial Hub Ring anchoring the 5 Iris Submodel Petals
    const irisHub = new THREE.Mesh(
      new THREE.TorusGeometry(DIM.irisHubR, 0.022, 14, 40),
      mat.graphite,
    );
    irisHub.rotation.x = Math.PI / 2;
    irisHub.position.y = DIM.coreCenterY - 0.14;
    L2.add(irisHub);
  }

  // Breathing Counter-Rotating Refractive AAS v3.2 Crystal Heart
  const heartGroup = new THREE.Group();
  heartGroup.position.y = DIM.coreCenterY;
  L2.add(heartGroup);

  const heartOuter = new THREE.Mesh(new THREE.IcosahedronGeometry(DIM.heartOuterR, 0), mat.heartOuter);
  const heartCage = new THREE.LineSegments(
    new THREE.EdgesGeometry(new THREE.IcosahedronGeometry(DIM.heartOuterR * 1.02, 0)),
    new THREE.LineBasicMaterial({ color: '#0369A1' }),
  );
  heartOuter.add(heartCage);
  heartGroup.add(heartOuter);

  const heartInner = new THREE.Mesh(new THREE.OctahedronGeometry(DIM.heartInnerR, 0), mat.heartInner);
  heartGroup.add(heartInner);

  // 5 Articulated Bionic Iris Submodel Petals (02006, 02023, 02035, 02099-1, 02027)
  const irisPivots = [];
  const irisBaseDirs = [];
  for (let i = 0; i < DIM.irisCount; i++) {
    const a = (i / DIM.irisCount) * Math.PI * 2 + 0.25;
    const holder = new THREE.Group();
    holder.position.set(Math.sin(a) * DIM.irisHubR, DIM.coreCenterY - 0.14, Math.cos(a) * DIM.irisHubR);
    holder.rotation.y = a;
    L2.add(holder);

    // Machined hinge barrel on hub
    const hinge = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.09, 12), mat.graphite);
    hinge.rotation.z = Math.PI / 2;
    holder.add(hinge);

    // Articulated petal pivot (rotates around local X to unfold outward!)
    const pivot = new THREE.Group();
    holder.add(pivot);

    // Sculpted curved ceramic-and-titanium bionic wing blade (scaled generously so unfolded iris reads unmistakably!)
    const petalShape = new THREE.Shape();
    petalShape.moveTo(-0.075, 0);
    petalShape.quadraticCurveTo(-0.145, 0.22, -0.070, 0.42);
    petalShape.quadraticCurveTo(0, 0.50, 0.070, 0.42);
    petalShape.quadraticCurveTo(0.145, 0.22, 0.075, 0);
    petalShape.closePath();

    const petalGeo = new THREE.ExtrudeGeometry(petalShape, {
      depth: 0.022,
      bevelEnabled: true,
      bevelThickness: 0.007,
      bevelSize: 0.007,
      bevelSegments: 2,
    });
    petalGeo.translate(0, 0, -0.011);

    const petalMesh = new THREE.Mesh(petalGeo, mat.graphite);
    petalMesh.castShadow = true;
    pivot.add(petalMesh);

    // Ceramic exterior plate inset on petal back
    const backPlate = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.36, 0.014), mat.ceramic);
    backPlate.position.set(0, 0.22, 0.012);
    pivot.add(backPlate);

    // Colored anodized submodel facet & micro-accent vein on inner face (each submodel's signature hue!)
    const subCol = FACTS.submodels[i].color;
    const veinMat = new THREE.MeshStandardMaterial({
      color: subCol,
      emissive: subCol,
      emissiveIntensity: 0.62,
      roughness: 0.34,
      metalness: 0.28,
    });
    const vein = new THREE.Mesh(new THREE.BoxGeometry(0.105, 0.32, 0.014), veinMat);
    vein.position.set(0, 0.23, -0.013);
    pivot.add(vein);

    irisPivots.push({ holder, pivot, a });
    irisBaseDirs.push(a);
  }

  // Lateral Tensioned Bionic Cable-Stayed Suspension Bridge -> OPC UA / I4AAS Transceiver (+X)
  const opcRingA = new THREE.Group();
  const opcRingB = new THREE.Group();
  {
    const by = DIM.coreCenterY;
    // Twin cantilevered titanium chord rails from thoracic ring to OPC UA node
    for (const oz of [-0.085, 0.085]) {
      L2.add(makeStrut([DIM.bridgeStartX - 0.05, by, oz], [DIM.bridgeEndX - 0.16, by, oz], 0.018, 0.014, mat.titanium, 10));
      L2.add(makeStrut([DIM.bridgeStartX - 0.05, by - 0.075, oz * 0.7], [DIM.bridgeEndX - 0.20, by - 0.04, oz * 0.7], 0.012, 0.010, mat.graphite, 8));
    }
    // Diagonal bridge truss webs
    for (let k = 0; k < 4; k++) {
      const x0 = lerp(DIM.bridgeStartX + 0.02, DIM.bridgeEndX - 0.24, k / 4);
      const x1 = lerp(DIM.bridgeStartX + 0.02, DIM.bridgeEndX - 0.24, (k + 1) / 4);
      L2.add(makeStrut([x0, by, -0.085], [x0, by, 0.085], 0.009, 0.009, mat.titaniumSatin, 8));
      L2.add(makeStrut([x0, by, 0.085], [x1, by - 0.055, 0.06], 0.008, 0.008, mat.graphite, 8));
      L2.add(makeStrut([x0, by, -0.085], [x1, by - 0.055, -0.06], 0.008, 0.008, mat.graphite, 8));
    }

    // Tapered vertical bionic cable-stay mast + 4 fine tension cables
    const mastTop = new V3(DIM.bridgeMastX, DIM.bridgeMastTopY, 0);
    L2.add(makeStrut([DIM.bridgeMastX, by - 0.06, -0.06], mastTop, 0.018, 0.010, mat.titanium, 10));
    L2.add(makeStrut([DIM.bridgeMastX, by - 0.06, 0.06], mastTop, 0.018, 0.010, mat.titanium, 10));
    // Tension cables back to thoracic upper collar and forward to OPC UA hub
    L2.add(makeStrut(mastTop, [DIM.coreUpperR * 0.98, DIM.coreTopY - 0.04, 0.08], 0.005, 0.005, mat.brass, 6));
    L2.add(makeStrut(mastTop, [DIM.coreUpperR * 0.98, DIM.coreTopY - 0.04, -0.08], 0.005, 0.005, mat.brass, 6));
    L2.add(makeStrut(mastTop, [DIM.bridgeEndX - 0.22, by + 0.02, 0.08], 0.005, 0.005, mat.brass, 6));
    L2.add(makeStrut(mastTop, [DIM.bridgeEndX - 0.22, by + 0.02, -0.08], 0.005, 0.005, mat.brass, 6));

    // Articulated Rotary OPC UA / I4AAS Transceiver Node (OPC 30270)
    const opcHub = new THREE.Group();
    opcHub.position.set(DIM.bridgeEndX, by, 0);
    L2.add(opcHub);

    // Outer brass/gold stator collar
    const opcStator = new THREE.Mesh(new THREE.TorusGeometry(DIM.opcR + 0.04, 0.016, 12, 36), mat.graphite);
    opcStator.rotation.y = Math.PI / 2;
    opcHub.add(opcStator);

    opcRingA.add(new THREE.Mesh(new THREE.TorusGeometry(DIM.opcR, 0.014, 12, 32), mat.brass));
    opcRingB.add(new THREE.Mesh(new THREE.TorusGeometry(DIM.opcR * 0.72, 0.012, 12, 28), mat.titaniumSatin));
    const opcCore = new THREE.Mesh(new THREE.SphereGeometry(0.082, 20, 16), mat.accentGold);
    opcHub.add(opcRingA, opcRingB, opcCore);
  }

  // Instanced Golden Signal Boluses along OPC UA Suspension Bridge
  const bridgeBolusMesh = new THREE.InstancedMesh(
    new THREE.SphereGeometry(0.022, 12, 10),
    mat.accentGold,
    8,
  );
  root.add(bridgeBolusMesh);

  // =========================================================================
  // LAYER 03 · HELICAL VASCULAR SPINE (Build — IEC 62890 + Eclipse Digital Twin)
  // =========================================================================
  const L3 = layers[2];
  {
    const spineH = DIM.spineTopY - DIM.spineBaseY;
    const midY = (DIM.spineBaseY + DIM.spineTopY) * 0.5;

    // Central Sapphire Arterial Duct (IEC 62890: Type -> Batch -> Instance)
    const artery = new THREE.Mesh(
      new THREE.CylinderGeometry(DIM.arteryR, DIM.arteryR, spineH, 28, 1, true),
      mat.sapphireDuct,
    );
    artery.position.y = midY;
    L3.add(artery);

    // Glowing cobalt core filament inside duct
    const filament = new THREE.Mesh(
      new THREE.CylinderGeometry(0.042, 0.042, spineH, 16),
      mat.accentBlue,
    );
    filament.position.y = midY;
    L3.add(filament);

    // 4 Titanium Vertebral Checkpoints (Create -> Validate [pre-deploy!] -> Host -> View)
    const vertebraFracs = [0.14, 0.38, 0.62, 0.86];
    for (let i = 0; i < 4; i++) {
      const vy = DIM.spineBaseY + spineH * vertebraFracs[i];
      const vRing = new THREE.Mesh(new THREE.TorusGeometry(DIM.vertebraR, 0.022, 12, 36), mat.titanium);
      vRing.rotation.x = Math.PI / 2;
      vRing.position.y = vy;
      vRing.castShadow = true;
      L3.add(vRing);

      // Highlight Vertebra #2 (Validate pre-deploy gate!) with crisp emerald-gold precision ring
      const accentRing = new THREE.Mesh(
        new THREE.TorusGeometry(DIM.vertebraR + 0.024, 0.009, 10, 36),
        i === 1 ? mat.accentGold : mat.accentEmerald,
      );
      accentRing.rotation.x = Math.PI / 2;
      accentRing.position.y = vy;
      L3.add(accentRing);

      // Radial tie struts physically anchoring the twin emerald helices to each vertebra
      const u = vertebraFracs[i];
      for (const strand of [0, 1]) {
        const a = u * Math.PI * 2 * DIM.helixTurns + strand * Math.PI;
        L3.add(
          makeStrut(
            [Math.cos(a) * DIM.arteryR, vy, Math.sin(a) * DIM.arteryR],
            [Math.cos(a) * DIM.helixR, vy, Math.sin(a) * DIM.helixR],
            0.011,
            0.011,
            mat.graphite,
            8,
          ),
        );
      }
    }

    // Twin Intertwined Emerald Translucent Vascular Helices
    for (const strand of [0, 1]) {
      const pts = [];
      const steps = 40;
      for (let s = 0; s <= steps; s++) {
        const u = s / steps;
        const a = u * Math.PI * 2 * DIM.helixTurns + strand * Math.PI;
        pts.push([Math.cos(a) * DIM.helixR, DIM.spineBaseY + u * spineH, Math.sin(a) * DIM.helixR]);
      }
      L3.add(makeCurveTube(pts, DIM.helixTubeR, 64, 10, mat.emeraldHelix));
    }

    // End flange collars connecting cleanly to Layer 02 top & Layer 04 bottom
    for (const ey of [DIM.spineBaseY + 0.02, DIM.spineTopY - 0.02]) {
      const fl = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.045, 24), mat.graphite);
      fl.position.y = ey;
      L3.add(fl);
    }
  }

  // 24 Instanced Ascending Emerald Vascular Boluses
  const spineBolusMesh = new THREE.InstancedMesh(
    new THREE.SphereGeometry(0.026, 10, 10),
    mat.accentEmerald,
    DIM.spineBolusCount,
  );
  root.add(spineBolusMesh);

  // =========================================================================
  // LAYER 04 · SOVEREIGN VASCULAR MEMBRANE (Exchange — Manufacturing-X)
  // =========================================================================
  const L4 = layers[3];
  const mY = DIM.membraneDiscY;

  // Frosted Dichroic Cyan-Glass Bionic Diaphragm + Titanium Perimeter Tension Ring
  {
    const disc = new THREE.Mesh(
      new THREE.CylinderGeometry(DIM.membraneR, DIM.membraneR, 0.032, 32),
      mat.membraneGlass,
    );
    disc.position.y = mY;
    L4.add(disc);

    const rim = new THREE.Mesh(new THREE.TorusGeometry(DIM.membraneR + 0.01, 0.028, 14, 64), mat.titanium);
    rim.rotation.x = Math.PI / 2;
    rim.position.y = mY;
    rim.castShadow = true;
    L4.add(rim);

    const rimAccent = new THREE.Mesh(new THREE.TorusGeometry(DIM.membraneR + 0.035, 0.008, 10, 64), mat.accentCyan);
    rimAccent.rotation.x = Math.PI / 2;
    rimAccent.position.y = mY;
    L4.add(rimAccent);

    // Central vascular distribution manifold collar
    const hub = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.27, 0.11, 24), mat.graphite);
    hub.position.y = mY + 0.02;
    hub.castShadow = true;
    L4.add(hub);

    // 4 Primary radial titanium vascular conduits + cantilevered sectoral pads
    for (const key of ['catena', 'factory', 'aero', 'energy']) {
      const az = DIM.padAz[key];
      const sx = Math.sin(az);
      const sz = Math.cos(az);
      const px = sx * DIM.membranePadR;
      const pz = sz * DIM.membranePadR;

      // Twin radial titanium conduit rails
      const tx = sz;
      const tz = -sx;
      for (const s of [-0.032, 0.032]) {
        L4.add(
          makeStrut(
            [sx * 0.23 + tx * s, mY + 0.018, sz * 0.23 + tz * s],
            [px + tx * s, mY + 0.018, pz + tz * s],
            0.012,
            0.012,
            mat.titanium,
            8,
          ),
        );
      }
      // Cantilevered machined ceramic-and-graphite platform pad
      const padBase = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.30, 0.042, 24), mat.graphite);
      padBase.position.set(px, mY + 0.015, pz);
      padBase.castShadow = true;
      L4.add(padBase);

      const padTop = new THREE.Mesh(new THREE.CylinderGeometry(0.25, 0.25, 0.016, 24), mat.ceramic);
      padTop.position.set(px, mY + 0.040, pz);
      padTop.receiveShadow = true;
      L4.add(padTop);
    }

    // 4 Secondary radial stiffening ribs (DSP / DCP / EDC / Gaia-X 3.0)
    for (const extraAz of [0.0, Math.PI * 0.5, Math.PI, -Math.PI * 0.5]) {
      L4.add(
        makeStrut(
          [Math.sin(extraAz) * 0.24, mY - 0.015, Math.cos(extraAz) * 0.24],
          [Math.sin(extraAz) * DIM.membraneR, mY - 0.015, Math.cos(extraAz) * DIM.membraneR],
          0.011,
          0.011,
          mat.titaniumSatin,
          8,
        ),
      );
    }

    // Sleek central titanium spine mast rising up to Layer 05 Canopy hub (Y = 2.99 .. 3.56)
    L4.add(makeStrut([0, mY + 0.05, 0], [0, DIM.canopyMastTopY, 0], 0.085, 0.068, mat.titanium, 16));
  }

  // --- Sectoral Assembly 1: Catena-X (LIVE · 1,069) Bionic Vehicle Chassis + Pulsing Telemetry Ring ---
  const catenaGroup = new THREE.Group();
  catenaGroup.position.set(
    Math.sin(DIM.padAz.catena) * DIM.membranePadR,
    mY + 0.048,
    Math.cos(DIM.padAz.catena) * DIM.membranePadR,
  );
  catenaGroup.rotation.y = DIM.padAz.catena + 0.45;
  L4.add(catenaGroup);

  const catenaPulseRing = new THREE.Mesh(new THREE.RingGeometry(0.18, 0.215, 40), mat.catenaRing);
  catenaPulseRing.rotation.x = -Math.PI / 2;
  catenaPulseRing.position.y = 0.008;
  catenaGroup.add(catenaPulseRing);
  {
    // Minimalist Dieter-Rams bionic EV chassis
    const body = new THREE.Mesh(new THREE.BoxGeometry(0.15, 0.058, 0.30), mat.ceramic);
    body.position.y = 0.055;
    body.castShadow = true;
    catenaGroup.add(body);

    const cabin = new THREE.Mesh(new THREE.BoxGeometry(0.125, 0.048, 0.145), mat.graphite);
    cabin.position.set(0, 0.102, -0.01);
    cabin.castShadow = true;
    catenaGroup.add(cabin);

    const visor = new THREE.Mesh(new THREE.BoxGeometry(0.128, 0.014, 0.03), mat.accentEmerald);
    visor.position.set(0, 0.068, 0.142);
    catenaGroup.add(visor);

    for (const wx of [-0.075, 0.075]) {
      for (const wz of [-0.092, 0.092]) {
        const wheel = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.032, 0.024, 16), mat.graphite);
        wheel.rotation.z = Math.PI / 2;
        wheel.position.set(wx, 0.032, wz);
        catenaGroup.add(wheel);
      }
    }
  }

  // --- Sectoral Assembly 2: Factory-X (True Kinematically Articulated 3-Joint Bionic Robot Arm!) ---
  const factoryBase = new THREE.Group();
  factoryBase.position.set(
    Math.sin(DIM.padAz.factory) * DIM.membranePadR,
    mY + 0.048,
    Math.cos(DIM.padAz.factory) * DIM.membranePadR,
  );
  factoryBase.rotation.y = DIM.padAz.factory + Math.PI * 0.35;
  factoryBase.scale.setScalar(1.22);
  L4.add(factoryBase);

  const factoryTurret = new THREE.Group();
  const factoryShoulder = new THREE.Group();
  const factoryElbow = new THREE.Group();
  const factoryWrist = new THREE.Group();
  const fingerL = new THREE.Mesh(new THREE.BoxGeometry(0.012, 0.048, 0.014), mat.graphite);
  const fingerR = new THREE.Mesh(new THREE.BoxGeometry(0.012, 0.048, 0.014), mat.graphite);
  {
    const ped = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.095, 0.055, 20), mat.graphite);
    ped.position.y = 0.028;
    factoryBase.add(ped);

    // Two machined micro-workpieces on the pad for pick-and-place context
    for (const [wx, wz] of [[0.14, 0.09], [0.14, -0.09]]) {
      const wp = new THREE.Mesh(new THREE.CylinderGeometry(0.028, 0.028, 0.028, 12), mat.copper);
      wp.position.set(wx, 0.014, wz);
      factoryBase.add(wp);
    }

    factoryTurret.position.y = 0.055;
    factoryBase.add(factoryTurret);
    const turretDrum = new THREE.Mesh(new THREE.CylinderGeometry(0.058, 0.064, 0.06, 16), mat.titanium);
    turretDrum.position.y = 0.03;
    factoryTurret.add(turretDrum);

    // Shoulder joint + lower bionic boom (L1)
    factoryShoulder.position.y = 0.06;
    factoryTurret.add(factoryShoulder);
    const shPin = new THREE.Mesh(new THREE.CylinderGeometry(0.028, 0.028, 0.072, 14), mat.graphite);
    shPin.rotation.x = Math.PI / 2;
    factoryShoulder.add(shPin);
    factoryShoulder.add(makeStrut([0, 0, -0.02], [0, DIM.factoryL1, -0.016], 0.020, 0.015, mat.ceramic, 10));
    factoryShoulder.add(makeStrut([0, 0, 0.02], [0, DIM.factoryL1, 0.016], 0.020, 0.015, mat.ceramic, 10));

    // Elbow joint + upper forearm (L2)
    factoryElbow.position.y = DIM.factoryL1;
    factoryShoulder.add(factoryElbow);
    const elPin = new THREE.Mesh(new THREE.CylinderGeometry(0.024, 0.024, 0.062, 14), mat.accentCyan);
    elPin.rotation.x = Math.PI / 2;
    factoryElbow.add(elPin);
    factoryElbow.add(makeStrut([0, 0, 0], [0, DIM.factoryL2, 0], 0.020, 0.014, mat.titanium, 12));

    // Wrist + twin-finger bionic gripper
    factoryWrist.position.y = DIM.factoryL2;
    factoryElbow.add(factoryWrist);
    const wr = new THREE.Mesh(new THREE.SphereGeometry(0.020, 12, 10), mat.graphite);
    factoryWrist.add(wr);
    fingerL.position.set(-0.02, 0.03, 0);
    fingerR.position.set(0.02, 0.03, 0);
    factoryWrist.add(fingerL, fingerR);
  }

  // --- Sectoral Assembly 3: Aerospace-X (Spinning 12-Blade Ducted Turbofan Rotor) ---
  const aeroGroup = new THREE.Group();
  aeroGroup.position.set(
    Math.sin(DIM.padAz.aero) * DIM.membranePadR,
    mY + 0.048,
    Math.cos(DIM.padAz.aero) * DIM.membranePadR,
  );
  aeroGroup.rotation.y = DIM.padAz.aero - Math.PI * 0.72;
  L4.add(aeroGroup);

  const aeroRotor = new THREE.Group();
  {
    // Pylon cradle holding the ducted fan shroud cleanly above the pad
    aeroGroup.add(makeStrut([-0.06, 0, 0], [-0.06, 0.14, 0], 0.022, 0.018, mat.graphite, 10));
    aeroGroup.add(makeStrut([0.06, 0, 0], [0.06, 0.14, 0], 0.022, 0.018, mat.graphite, 10));

    const nacelle = new THREE.Group();
    nacelle.position.y = 0.24;
    nacelle.rotation.x = -0.26; // tilted cleanly toward viewer
    aeroGroup.add(nacelle);

    // Tapered titanium acoustic shroud
    const shroudOuter = new THREE.Mesh(
      new THREE.CylinderGeometry(DIM.aeroShroudR, DIM.aeroShroudR * 0.92, 0.20, 32, 1, true),
      mat.titanium,
    );
    shroudOuter.rotation.x = Math.PI / 2;
    shroudOuter.castShadow = true;
    nacelle.add(shroudOuter);

    const shroudLip = new THREE.Mesh(new THREE.TorusGeometry(DIM.aeroShroudR, 0.016, 12, 36), mat.ceramic);
    shroudLip.position.z = 0.10;
    nacelle.add(shroudLip);

    // Spinning 12-blade pitched airfoil rotor + brushed spinner cone
    aeroRotor.position.z = 0.03;
    nacelle.add(aeroRotor);

    const spinner = new THREE.Mesh(new THREE.ConeGeometry(0.052, 0.11, 20), mat.graphite);
    spinner.rotation.x = Math.PI / 2;
    spinner.position.z = 0.05;
    aeroRotor.add(spinner);

    const bladeGeo = new THREE.BoxGeometry(0.034, DIM.aeroShroudR - 0.052, 0.008);
    for (let i = 0; i < DIM.aeroBlades; i++) {
      const a = (i / DIM.aeroBlades) * Math.PI * 2;
      const bHolder = new THREE.Group();
      bHolder.rotation.z = a;
      const blade = new THREE.Mesh(bladeGeo, mat.titaniumSatin);
      blade.position.y = 0.045 + (DIM.aeroShroudR - 0.052) * 0.5;
      blade.rotation.y = 0.42; // realistic blade pitch angle
      bHolder.add(blade);
      aeroRotor.add(bHolder);
    }
  }

  // --- Sectoral Assembly 4: energy data-X (Bionic Lattice Pylon + Oscillating Induction Halos) ---
  const energyGroup = new THREE.Group();
  energyGroup.position.set(
    Math.sin(DIM.padAz.energy) * DIM.membranePadR,
    mY + 0.048,
    Math.cos(DIM.padAz.energy) * DIM.membranePadR,
  );
  L4.add(energyGroup);

  const energyHaloA = new THREE.Mesh(new THREE.TorusGeometry(0.14, 0.010, 10, 32), mat.accentCyan);
  const energyHaloB = new THREE.Mesh(new THREE.TorusGeometry(0.105, 0.009, 10, 32), mat.accentGold);
  {
    const H = DIM.energyPylonH;
    const baseR = 0.11;
    const topR = 0.025;
    for (let i = 0; i < 4; i++) {
      const a = (i / 4) * Math.PI * 2 + Math.PI * 0.25;
      energyGroup.add(
        makeStrut(
          [Math.cos(a) * baseR, 0, Math.sin(a) * baseR],
          [Math.cos(a) * topR, H, Math.sin(a) * topR],
          0.011,
          0.008,
          mat.titanium,
          8,
        ),
      );
    }
    // Cross-arms
    energyGroup.add(makeStrut([-0.14, H * 0.72, 0], [0.14, H * 0.72, 0], 0.009, 0.009, mat.graphite, 8));
    energyGroup.add(makeStrut([0, H * 0.52, -0.12], [0, H * 0.52, 0.12], 0.009, 0.009, mat.graphite, 8));
    const finial = new THREE.Mesh(new THREE.SphereGeometry(0.026, 14, 12), mat.accentGold);
    finial.position.y = H + 0.015;
    energyGroup.add(finial);

    energyHaloA.rotation.x = Math.PI / 2;
    energyHaloB.rotation.x = Math.PI / 2;
    energyHaloA.position.y = H * 0.62;
    energyHaloB.position.y = H * 0.84;
    energyGroup.add(energyHaloA, energyHaloB);
  }

  // 16 Instanced Radial Membrane Data Pulses
  const membraneBolusMesh = new THREE.InstancedMesh(
    new THREE.SphereGeometry(0.020, 10, 10),
    mat.accentCyan,
    16,
  );
  root.add(membraneBolusMesh);

  // =========================================================================
  // LAYER 05 · BIONIC CANOPY PETALS (Adopt — 81 Verified Ecosystem Actors)
  // =========================================================================
  const L5 = layers[4];
  const canopyPivots = [];
  {
    // Central machined crown hub
    const crownBase = new THREE.Mesh(new THREE.CylinderGeometry(DIM.canopyHubR, DIM.canopyHubR * 0.78, 0.14, 24), mat.graphite);
    crownBase.position.y = DIM.canopyHubY;
    crownBase.castShadow = true;
    L5.add(crownBase);

    const crownCap = new THREE.Mesh(new THREE.SphereGeometry(DIM.canopyHubR * 0.92, 24, 14, 0, Math.PI * 2, 0, Math.PI * 0.52), mat.ceramic);
    crownCap.position.y = DIM.canopyHubY + 0.06;
    L5.add(crownCap);

    const crownHalo = new THREE.Mesh(new THREE.TorusGeometry(DIM.canopyHubR + 0.03, 0.012, 12, 40), mat.accentGold);
    crownHalo.rotation.x = Math.PI / 2;
    crownHalo.position.y = DIM.canopyHubY + 0.04;
    L5.add(crownHalo);

    // 4 Lightweight Generative-Truss Bionic Canopy Petals that bloom outward in Exploded View!
    for (let i = 0; i < 4; i++) {
      const sec = FACTS.canopySectors[i];
      const holder = new THREE.Group();
      holder.position.set(Math.sin(sec.az) * DIM.canopyHubR, DIM.canopyHubY + 0.03, Math.cos(sec.az) * DIM.canopyHubR);
      holder.rotation.y = sec.az;
      L5.add(holder);

      // Hinge knuckle
      const kn = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, 0.10, 12), mat.titanium);
      kn.rotation.z = Math.PI / 2;
      holder.add(kn);

      const pivot = new THREE.Group();
      holder.add(pivot);

      // Twin arched bionic titanium truss ribs framing each dome petal
      for (const side of [-1, 1]) {
        const pts = [
          [side * 0.05, 0.0, 0.0],
          [side * 0.24, 0.22, 0.34],
          [side * 0.28, 0.16, 0.68],
          [side * 0.06, -0.02, DIM.canopyPetalLen],
        ];
        pivot.add(makeCurveTube(pts, 0.018, 22, 8, mat.titanium));
      }
      // Central ridge spine + cross-ribs
      pivot.add(
        makeCurveTube(
          [
            [0, 0.02, 0],
            [0, 0.28, 0.36],
            [0, 0.20, 0.70],
            [0, -0.02, DIM.canopyPetalLen],
          ],
          0.020,
          20,
          8,
          mat.graphite,
        ),
      );
      pivot.add(makeStrut([-0.24, 0.22, 0.34], [0.24, 0.22, 0.34], 0.011, 0.011, mat.titaniumSatin, 8));
      pivot.add(makeStrut([-0.28, 0.16, 0.68], [0.28, 0.16, 0.68], 0.011, 0.011, mat.titaniumSatin, 8));

      // Pale bone-ceramic canopy shell inset cleanly below the dark ribs
      const shell = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.022, 0.56), mat.ceramic);
      shell.position.set(0, 0.21, 0.44);
      shell.rotation.x = 0.16;
      shell.castShadow = true;
      pivot.add(shell);

      // Unique Sector Signature Hardware inside each canopy petal:
      if (sec.id === 'research') {
        // Research (23): Jade optical glass prism array
        for (const ox of [-0.11, 0, 0.11]) {
          const prism = new THREE.Mesh(new THREE.CylinderGeometry(0.038, 0.044, 0.18, 3), mat.jadeGlass);
          prism.position.set(ox, 0.10, 0.46 + Math.abs(ox) * 0.4);
          prism.rotation.x = 0.25;
          pivot.add(prism);
        }
      } else if (sec.id === 'ot') {
        // OT Hardware (36): Brushed copper bionic cooling-fin array + IEC 61406 QR plate!
        for (let f = -3; f <= 3; f++) {
          const fin = new THREE.Mesh(new THREE.BoxGeometry(0.014, 0.10, 0.22), mat.copper);
          fin.position.set(f * 0.048, 0.12, 0.46);
          pivot.add(fin);
        }
        const qr = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.016, 0.18), mat.qrPlate);
        qr.position.set(0, 0.245, 0.50);
        qr.rotation.x = 0.22;
        pivot.add(qr);
      } else if (sec.id === 'it') {
        // IT Enablers (25): Anodized indigo crystal blade array
        for (let b = -2; b <= 2; b++) {
          const blade = new THREE.Mesh(new THREE.BoxGeometry(0.032, 0.15, 0.085), mat.indigoAnodized);
          blade.position.set(b * 0.068, 0.12, 0.45 + Math.abs(b) * 0.03);
          blade.rotation.y = b * 0.18;
          pivot.add(blade);
        }
      } else {
        // Integrators (6): Coral-bronze articulated linkage vane
        const vane = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.028, 0.18), mat.coralBronze);
        vane.position.set(0, 0.12, 0.48);
        vane.rotation.x = -0.24;
        pivot.add(vane);
        pivot.add(makeStrut([-0.10, 0.20, 0.34], [-0.10, 0.12, 0.48], 0.010, 0.010, mat.graphite, 8));
        pivot.add(makeStrut([0.10, 0.20, 0.34], [0.10, 0.12, 0.48], 0.010, 0.010, mat.graphite, 8));
      }

      canopyPivots.push({ holder, pivot, az: sec.az });
    }
  }

  // =========================================================================
  // TELESCOPIC ALIGNMENT PISTONS (revealed cleanly during Exploded View!)
  // =========================================================================
  const pistons = [];
  const pistonPairs = [
    { fromL: 0, toL: 1, y0: DIM.rootTopY - 0.04, y1: DIM.coreBaseY + 0.04, r: 0.42 },
    { fromL: 1, toL: 2, y0: DIM.coreTopY - 0.04, y1: DIM.spineBaseY + 0.02, r: 0.18 },
    { fromL: 2, toL: 3, y0: DIM.spineTopY - 0.02, y1: DIM.membraneDiscY, r: 0.18 },
    { fromL: 3, toL: 4, y0: DIM.canopyMastTopY, y1: DIM.canopyHubY, r: 0.05 },
  ];
  for (const pp of pistonPairs) {
    const rodCount = pp.r > 0.1 ? 3 : 1;
    for (let k = 0; k < rodCount; k++) {
      const a = (k / rodCount) * Math.PI * 2 + 0.4;
      const rx = rodCount === 1 ? 0 : Math.cos(a) * pp.r;
      const rz = rodCount === 1 ? 0 : Math.sin(a) * pp.r;
      const rod = new THREE.Mesh(
        new THREE.CylinderGeometry(0.014, 0.014, 1.0, 10),
        mat.titaniumSatin,
      );
      rod.position.set(rx, 0, rz);
      rod.visible = false;
      root.add(rod);
      pistons.push({ mesh: rod, ...pp, rx, rz });
    }
  }

  // =========================================================================
  // CIRCULAR IEC 62890 GOLDEN FEEDBACK MOTES (Layer 05 -> Layer 01 Return Flow)
  // =========================================================================
  const feedbackMesh = new THREE.InstancedMesh(
    new THREE.SphereGeometry(0.024, 10, 10),
    mat.accentGold,
    DIM.feedbackCount,
  );
  root.add(feedbackMesh);

  // Subtle hairline outer capillary guide arcs (always grounded, crisp architectural feel)
  const guideArcs = [];
  for (let lane = 0; lane < 4; lane++) {
    const az = lane * (Math.PI * 0.5) + Math.PI * 0.25;
    const pts = [];
    for (let s = 0; s <= 24; s++) {
      const u = s / 24;
      const y = lerp(DIM.canopyHubY + 0.10, DIM.plinthH + 0.10, u);
      const r = DIM.feedbackR + Math.sin(u * Math.PI) * 0.26;
      const twist = az + Math.sin(u * Math.PI) * 0.14;
      pts.push(new V3(Math.sin(twist) * r, y, Math.cos(twist) * r));
    }
    const geo = new THREE.BufferGeometry().setFromPoints(pts);
    const line = new THREE.Line(
      geo,
      new THREE.LineBasicMaterial({ color: '#B4843E', transparent: true, opacity: 0.26 }),
    );
    root.add(line);
    guideArcs.push(line);
  }

  // =========================================================================
  // UPDATE(pose) — Pure deterministic pose application
  // =========================================================================
  const update = (pose) => {
    // 1. Vertical Exploded Layer Positions
    for (let i = 0; i < 5; i++) {
      layers[i].position.y = pose.layerY[i];
    }

    // 2. Telescopic Alignment Pistons (visible cleanly whenever explode > 0.02)
    for (const p of pistons) {
      const yStart = p.y0 + pose.layerY[p.fromL];
      const yEnd = p.y1 + pose.layerY[p.toL];
      const span = yEnd - yStart;
      p.mesh.visible = span > 0.03;
      if (p.mesh.visible) {
        p.mesh.position.set(p.rx, (yStart + yEnd) * 0.5, p.rz);
        p.mesh.scale.set(1, span, 1);
      }
    }

    // 3. Layer 01: RAMI 4.0 3-Axis Gimbal
    gimbalOuter.rotation.y = pose.gimbal.outerY;
    gimbalMid.rotation.x = pose.gimbal.midX;
    gimbalInner.rotation.z = pose.gimbal.innerZ;
    ramiCube.rotation.y = pose.gimbal.cubeSpin;

    // 4. Layer 02: Glass Cutaway Carapace + Breathing AAS v3.2 Heart + 5 Unfolding Iris Petals
    mat.thoraxGlass.opacity = lerp(0.50, 0.08, pose.cutaway);
    mat.thoraxCeramicCover.opacity = lerp(0.95, 0.0, pose.cutaway);
    mat.thoraxCeramicCover.visible = pose.cutaway < 0.92;
    mat.thoraxCeramicCover.depthWrite = pose.cutaway < 0.20;

    heartGroup.scale.setScalar(pose.heartBreath);
    heartOuter.rotation.y = pose.heartOuterRotY;
    heartInner.rotation.y = pose.heartInnerRotY;
    heartInner.rotation.x = pose.heartInnerRotX;

    for (const ip of irisPivots) {
      const r = DIM.irisHubR + pose.irisRadial;
      ip.holder.position.set(Math.sin(ip.a) * r, DIM.coreCenterY - 0.14, Math.cos(ip.a) * r);
      ip.pivot.rotation.x = pose.irisTilt;
    }

    // OPC UA Rotary Transceiver + Bridge Boluses
    opcRingA.rotation.x = pose.opcRotA;
    opcRingA.rotation.y = pose.opcRotA * 0.6;
    opcRingB.rotation.z = pose.opcRotB;
    opcRingB.rotation.x = pose.opcRotB * 0.7;

    for (let i = 0; i < pose.bridgeBoluses.length; i++) {
      const b = pose.bridgeBoluses[i];
      DUMMY.position.set(b.x, b.y, b.z);
      DUMMY.scale.setScalar(b.s);
      DUMMY.updateMatrix();
      bridgeBolusMesh.setMatrixAt(i, DUMMY.matrix);
    }
    bridgeBolusMesh.instanceMatrix.needsUpdate = true;

    // 5. Layer 03: Ascending Helical Spine Boluses
    for (let i = 0; i < pose.spineBoluses.length; i++) {
      const b = pose.spineBoluses[i];
      DUMMY.position.set(b.x, b.y, b.z);
      DUMMY.scale.setScalar(b.s);
      DUMMY.updateMatrix();
      spineBolusMesh.setMatrixAt(i, DUMMY.matrix);
    }
    spineBolusMesh.instanceMatrix.needsUpdate = true;

    // 6. Layer 04: 4 Animated Manufacturing-X Assemblies + Radial Pulses
    const cScale = 0.72 + pose.catenaPulse * 0.92;
    catenaPulseRing.scale.setScalar(cScale);
    mat.catenaRing.opacity = clamp((1 - pose.catenaPulse) * 0.85, 0, 0.85);

    factoryTurret.rotation.y = pose.factoryArm.turretY;
    factoryShoulder.rotation.z = pose.factoryArm.shoulderZ;
    factoryElbow.rotation.z = pose.factoryArm.elbowZ;
    factoryWrist.rotation.z = pose.factoryArm.wristZ;
    fingerL.position.x = -pose.factoryArm.grip;
    fingerR.position.x = pose.factoryArm.grip;

    aeroRotor.rotation.z = pose.aeroRotor;

    energyHaloA.position.y = DIM.energyPylonH * 0.62 + pose.energyHaloA;
    energyHaloB.position.y = DIM.energyPylonH * 0.84 + pose.energyHaloB;

    for (let i = 0; i < pose.membraneBoluses.length; i++) {
      const b = pose.membraneBoluses[i];
      DUMMY.position.set(b.x, b.y, b.z);
      DUMMY.scale.setScalar(b.s);
      DUMMY.updateMatrix();
      membraneBolusMesh.setMatrixAt(i, DUMMY.matrix);
    }
    membraneBolusMesh.instanceMatrix.needsUpdate = true;

    // 7. Layer 05: Canopy Petals Bloom Outward Smoothly
    for (const cp of canopyPivots) {
      const r = DIM.canopyHubR + pose.canopyBloomRadial;
      cp.holder.position.set(Math.sin(cp.az) * r, DIM.canopyHubY + 0.03 + pose.canopyFloat, Math.cos(cp.az) * r);
      cp.pivot.rotation.x = -pose.canopyBloomPitch;
    }

    // 8. Circular IEC 62890 Return Motes & Guide Arc Scale
    for (let i = 0; i < pose.feedbackMotes.length; i++) {
      const m = pose.feedbackMotes[i];
      DUMMY.position.set(m.x, m.y, m.z);
      DUMMY.scale.setScalar(m.s);
      DUMMY.updateMatrix();
      feedbackMesh.setMatrixAt(i, DUMMY.matrix);
    }
    feedbackMesh.instanceMatrix.needsUpdate = true;

    const arcScaleY = 1 + pose.explode * 0.52;
    const arcScaleXZ = 1 + pose.explode * 0.09;
    for (const ln of guideArcs) {
      ln.scale.set(arcScaleXZ, arcScaleY, arcScaleXZ);
    }

    // 9. Purposeful Active-Subsystem Accent Illumination (strictly emissiveIntensity < 0.85!)
    const f = pose.focus;
    mat.accentBlue.emissiveIntensity = f === 1 || f === 0 ? 0.65 : 0.25;
    mat.heartInner.emissiveIntensity = f === 2 ? 0.82 : 0.52;
    mat.accentEmerald.emissiveIntensity = f === 3 || f === 4 ? 0.78 : 0.42;
    mat.accentCyan.emissiveIntensity = f === 4 ? 0.76 : 0.36;
    mat.accentGold.emissiveIntensity = f === 2 || f === 5 ? 0.80 : 0.48;
  };

  return { root, layers, mat, update };
}
