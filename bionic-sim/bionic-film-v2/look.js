// Stage looks for the v2 portrait film. Applied from outside so bionic-shared/stage.js and machine.js
// stay exactly as the 16:9 film and viz/bionic-3d.html use them.
import * as THREE from 'three';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';

export const LOOKS = {
  // Dark studio: pale ceramic machine lit against deep navy.
  noir: {
    dark: true,
    bg: ['#22344F', '#0D1626', '#060A12'],
    page: '#060A12',
    ink: '#F4F7FB',
    dim: 'rgba(226,234,245,0.72)',
    line: 'rgba(226,234,245,0.22)',
    chip: 'rgba(8,13,24,0.72)',
    exposure: 1.0,
    envBg: '#0A0F1A',
    envK: 1.0,
    envIntensity: 0.55,
    sun: 2.6,
    rim: ['#7FB6FF', 2.4],
    hemi: ['#5E7BA6', '#05070C', 0.42],
    shadow: ['#000000', 0.0],
    floor: '#0E1728',
    ring: ['#7C93B8', 0.32],
    bloom: [0.3, 0.55, 0.86],
    mat: {
      ceramic: { color: '#E6EAF0' },
      thoraxCeramicCover: { color: '#E6EAF0' },
      graphite: { color: '#3A4660' },
    },
  },
  // Pale studio, dark instrument: navy machine with a strong silhouette on a light ground.
  ink: {
    dark: false,
    bg: ['#F6F8FB', '#E3E9F0', '#C5CFDC'],
    page: '#C5CFDC',
    ink: '#0B1220',
    dim: 'rgba(11,18,32,0.68)',
    line: 'rgba(11,18,32,0.20)',
    chip: 'rgba(246,248,251,0.82)',
    exposure: 1.0,
    envBg: '#DCE3EC',
    envK: 1.0,
    envIntensity: 0.95,
    sun: 2.3,
    rim: ['#DCEBFF', 1.3],
    hemi: ['#F8FBFF', '#C4CEDB', 0.8],
    shadow: ['#1E293B', 0.34],
    floor: null,
    ring: ['#64748B', 0.36],
    bloom: null,
    mat: {
      ceramic: { color: '#1C2840', roughness: 0.5, metalness: 0.3, envMapIntensity: 0.7 },
      thoraxCeramicCover: { color: '#1C2840', roughness: 0.5, metalness: 0.3, envMapIntensity: 0.7 },
      ceramicDial: { color: '#42506C' },
      graphite: { color: '#0E1524' },
      titanium: { color: '#B5C0CD' },
      titaniumSatin: { color: '#D3DAE3' },
    },
  },
};

// Screen-space radial backdrop: lightest behind the machine, falling off to the corners.
function backdrop([c0, c1, c2]) {
  const c = document.createElement('canvas');
  c.width = 1080;
  c.height = 1350;
  const g = c.getContext('2d');
  const gr = g.createRadialGradient(540, 527, 42, 540, 633, 1097);
  gr.addColorStop(0, c0);
  gr.addColorStop(0.55, c1);
  gr.addColorStop(1, c2);
  g.fillStyle = gr;
  g.fillRect(0, 0, 1080, 1350);
  // Fixed-seed +/-2 level dither: a smooth dark gradient bands in 8-bit H.264 without it.
  const img = g.getImageData(0, 0, 1080, 1350);
  let seed = 746337560;
  for (let i = 0; i < img.data.length; i += 4) {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    const n = (seed >>> 29) - 3.5;
    for (let k = 0; k < 3; k++) img.data[i + k] += n * 0.6;
  }
  g.putImageData(img, 0, 0);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function applyLook(stage, name) {
  const L = LOOKS[name];
  const { scene, renderer, composer, machine, sun } = stage;

  scene.background = backdrop(L.bg);
  renderer.toneMappingExposure = L.exposure;
  scene.environmentIntensity = L.envIntensity;

  if (L.dark) {
    // Dark room with three strip softboxes: crisp edge highlights, no grey wash on the ceramic.
    const env = new THREE.Scene();
    env.background = new THREE.Color(L.envBg);
    const strip = (w, h, x, y, z, col, k) => {
      const m = new THREE.Mesh(
        new THREE.PlaneGeometry(w, h),
        new THREE.MeshBasicMaterial({ color: new THREE.Color(col).multiplyScalar(k * L.envK), side: THREE.DoubleSide }),
      );
      m.position.set(x, y, z);
      m.lookAt(0, 2, 0);
      env.add(m);
    };
    strip(10, 10, 0, 18, 3, '#FFFFFF', 2.6);
    strip(3, 16, -14, 7, 8, '#EAF2FF', 3.0);
    strip(3, 16, 14, 6, -6, '#8FC0FF', 2.6);
    const pm = new THREE.PMREMGenerator(renderer);
    scene.environment = pm.fromScene(env, 0.03).texture;
    pm.dispose();
  }

  sun.intensity = L.sun;
  for (const o of scene.children) {
    if (o.isDirectionalLight && o !== sun) {
      o.color.set(L.rim[0]);
      o.intensity = L.rim[1];
    } else if (o.isHemisphereLight) {
      o.color.set(L.hemi[0]);
      o.groundColor.set(L.hemi[1]);
      o.intensity = L.hemi[2];
    } else if (o.isMesh && o.material.isShadowMaterial) {
      o.material.color.set(L.shadow[0]);
      o.material.opacity = L.shadow[1];
    } else if (o.isGroup && o !== machine.root) {
      o.traverse((m) => {
        if (m.material) {
          m.material.color.set(L.ring[0]);
          m.material.opacity *= L.ring[1] / 0.28;
        }
      });
    }
  }

  if (L.floor) {
    // A lit pool of floor under the machine that fades to the backdrop (a ShadowMaterial shows nothing on dark).
    const c = document.createElement('canvas');
    c.width = c.height = 256;
    const g = c.getContext('2d');
    const gr = g.createRadialGradient(128, 128, 20, 128, 128, 128);
    gr.addColorStop(0, '#FFFFFF');
    gr.addColorStop(0.45, '#8A8A8A');
    gr.addColorStop(1, '#000000');
    g.fillStyle = gr;
    g.fillRect(0, 0, 256, 256);
    const floor = new THREE.Mesh(
      new THREE.CircleGeometry(7, 64),
      new THREE.MeshStandardMaterial({
        color: L.floor,
        roughness: 0.62,
        metalness: 0.25,
        alphaMap: new THREE.CanvasTexture(c),
        transparent: true,
        polygonOffset: true,
        polygonOffsetFactor: -1,
        polygonOffsetUnits: -2,
      }),
    );
    floor.rotation.x = -Math.PI / 2;
    floor.position.y = -0.001;
    floor.receiveShadow = true;
    scene.add(floor);
  }

  for (const [key, props] of Object.entries(L.mat)) {
    const m = machine.mat[key];
    for (const [p, v] of Object.entries(props)) {
      if (p === 'color') m.color.set(v);
      else m[p] = v;
    }
  }

  if (L.bloom) {
    const [strength, radius, threshold] = L.bloom;
    composer.insertPass(
      new UnrealBloomPass(new THREE.Vector2(4, 4), strength, radius, threshold),
      composer.passes.length - 1,
    );
  }
  return L;
}
