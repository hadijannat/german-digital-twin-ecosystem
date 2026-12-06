// Pale Architectural Laboratory Studio stage for the Bionic Digital Twin organism.
// Pale cyclorama (#EEF2F6 -> #E1E7F0), soft VSM contact shadows with polygonOffset,
// studio PMREM softboxes, GTAO (with floor excluded), and adaptive quality tiers.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { Pass } from 'three/addons/postprocessing/Pass.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { buildBionicMachine } from './machine.js';

const V3 = THREE.Vector3;

export const BG = {
  top: '#F3F6FA',
  mid: '#EAF0F6',
  low: '#DDE5EE',
};

export function createBionicStage({ canvas, look = {} }) {
  const lo = !!look.lo;
  const renderer = new THREE.WebGLRenderer({
    canvas,
    antialias: false,
    preserveDrawingBuffer: true,
    powerPreference: 'high-performance',
  });
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.toneMappingExposure = 1.02;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = lo ? THREE.BasicShadowMap : THREE.VSMShadowMap;
  renderer.localClippingEnabled = true;

  const scene = new THREE.Scene();

  // Architectural daylight laboratory backdrop gradient (#F3F6FA -> #DDE5EE)
  {
    const c = document.createElement('canvas');
    c.width = 4;
    c.height = 512;
    const g = c.getContext('2d');
    const gr = g.createLinearGradient(0, 0, 0, 512);
    gr.addColorStop(0.0, BG.top);
    gr.addColorStop(0.58, BG.mid);
    gr.addColorStop(1.0, BG.low);
    g.fillStyle = gr;
    g.fillRect(0, 0, 4, 512);
    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    scene.background = tex;
  }

  const camera = new THREE.PerspectiveCamera(28, 16 / 9, 0.1, 80);

  const composer = new EffectComposer(
    renderer,
    new THREE.WebGLRenderTarget(4, 4, {
      type: THREE.HalfFloatType,
      samples: lo ? 0 : 8,
    }),
  );
  composer.addPass(new RenderPass(scene, camera));

  const gtao = new GTAOPass(scene, camera, 4, 4);
  gtao.output = GTAOPass.OUTPUT.Default;
  gtao.blendIntensity = look.ao ?? 0.52;
  gtao.updateGtaoMaterial({
    radius: 0.24,
    distanceExponent: 1.4,
    thickness: 0.85,
    scale: 1.0,
    samples: 14,
    distanceFallOff: 1.0,
    screenSpaceRadius: false,
  });
  gtao.updatePdMaterial({
    lumaPhi: 10,
    depthPhi: 2,
    normalPhi: 3,
    radius: 5,
    rings: 2,
    samples: 14,
  });

  class Toggle extends Pass {
    constructor(fn) {
      super();
      this.needsSwap = false;
      this.fn = fn;
    }
    render() {
      this.fn();
    }
  }

  // Keep floor shadow catcher and subtle studio floor markings out of GTAO
  const aoSkip = (on) => {
    shade.visible = on;
    floorRing.visible = on;
  };
  composer.addPass(new Toggle(() => aoSkip(false)));
  composer.addPass(gtao);
  composer.addPass(new Toggle(() => aoSkip(true)));
  if (lo) gtao.enabled = false;
  composer.addPass(new OutputPass());

  // Clean architectural softbox PMREM studio environment (crisp reflections, never streaky)
  if (!lo) {
    const env = new THREE.Scene();
    env.background = new THREE.Color('#DCE3EC');
    const box = (w, h, pos, col, k) => {
      const m = new THREE.Mesh(
        new THREE.PlaneGeometry(w, h),
        new THREE.MeshBasicMaterial({
          color: new THREE.Color(col).multiplyScalar(k),
          side: THREE.DoubleSide,
        }),
      );
      m.position.copy(pos);
      m.lookAt(0, 2, 0);
      env.add(m);
    };
    box(16, 16, new V3(0, 18, 2), '#FFFFFF', 2.1);      // overhead daylight diffuser
    box(4.5, 16, new V3(-14, 7, 8), '#F5F9FF', 2.4);    // cool architectural key strip
    box(4.5, 16, new V3(14, 6, -5), '#FFF9F0', 1.7);    // warm precision rim strip
    box(20, 3, new V3(0, 3.5, 16), '#EEF4FA', 1.35);    // soft front fill
    const ground = new THREE.Mesh(
      new THREE.CircleGeometry(44, 32),
      new THREE.MeshBasicMaterial({ color: '#CBD4DF', side: THREE.DoubleSide }),
    );
    ground.rotation.x = -Math.PI / 2;
    ground.position.y = -1;
    env.add(ground);
    const pm = new THREE.PMREMGenerator(renderer);
    scene.environment = pm.fromScene(env, 0.03).texture;
    scene.environmentIntensity = 0.85;
    pm.dispose();
  }

  // Key directional sun + cool architectural rim + hemisphere bounce
  const sun = new THREE.DirectionalLight('#FFFFFF', 2.05);
  sun.position.set(-4.2, 10.5, 5.8);
  sun.target.position.set(0, 1.8, 0);
  sun.castShadow = true;
  Object.assign(sun.shadow.camera, {
    left: -3.8,
    right: 3.8,
    top: 4.5,
    bottom: -3.2,
    near: 1.5,
    far: 24,
  });
  sun.shadow.mapSize.set(lo ? 1024 : 2048, lo ? 1024 : 2048);
  sun.shadow.radius = lo ? 1 : 9;
  sun.shadow.blurSamples = 18;
  sun.shadow.bias = -0.0005;
  sun.shadow.normalBias = 0.015;
  scene.add(sun, sun.target);

  const rim = new THREE.DirectionalLight('#DCEBFF', 0.85);
  rim.position.set(6.5, 5.2, -5.5);
  scene.add(rim);

  scene.add(new THREE.HemisphereLight('#F8FBFF', '#C4CEDB', lo ? 1.8 : 0.78));

  // Floor contact shadow plane (strictly with polygonOffset to avoid post-pass z-fight)
  const shade = new THREE.Mesh(
    new THREE.PlaneGeometry(24, 24),
    new THREE.ShadowMaterial({
      color: '#475569',
      opacity: 0.26,
      polygonOffset: true,
      polygonOffsetFactor: -4,
      polygonOffsetUnits: -8,
    }),
  );
  shade.rotation.x = -Math.PI / 2;
  shade.position.y = 0.0;
  shade.receiveShadow = true;
  scene.add(shade);

  // Subtle architectural laboratory floor datum ring (calibrated compass ticks, DoubleSide + polygonOffset)
  const floorRing = new THREE.Group();
  {
    const ringMat = new THREE.MeshBasicMaterial({
      color: '#94A3B8',
      transparent: true,
      opacity: 0.28,
      side: THREE.DoubleSide,
      polygonOffset: true,
      polygonOffsetFactor: -2,
      polygonOffsetUnits: -4,
    });
    const r1 = new THREE.Mesh(new THREE.RingGeometry(1.78, 1.805, 96), ringMat);
    r1.rotation.x = -Math.PI / 2;
    r1.position.y = 0.002;
    floorRing.add(r1);
    const r2 = new THREE.Mesh(new THREE.RingGeometry(2.15, 2.165, 96), ringMat.clone());
    r2.material.opacity = 0.16;
    r2.rotation.x = -Math.PI / 2;
    r2.position.y = 0.002;
    floorRing.add(r2);
  }
  scene.add(floorRing);

  const machine = buildBionicMachine();
  scene.add(machine.root);

  const size = { w: 1600, h: 900 };
  const resize = (w, h, pr) => {
    size.w = w;
    size.h = h;
    renderer.setPixelRatio(pr);
    renderer.setSize(w, h, false);
    composer.setPixelRatio(pr);
    composer.setSize(w, h);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  };

  const frame = (pose, cam) => {
    machine.update(pose);
    const { tx, ty, tz, az, el, d } = cam;
    camera.position.set(
      tx + d * Math.cos(el) * Math.sin(az),
      ty + d * Math.sin(el),
      tz + d * Math.cos(el) * Math.cos(az),
    );
    camera.lookAt(tx, ty, tz);
    camera.setViewOffset(size.w, size.h, -(cam.sx ?? 0), -(cam.sy ?? 0), size.w, size.h);
    camera.updateMatrixWorld();
    composer.render();
  };

  const pv = new V3();
  const project = (x, y, z) => {
    pv.set(x, y, z).project(camera);
    if (pv.z > 1) return null;
    return [(pv.x * 0.5 + 0.5) * size.w, (-pv.y * 0.5 + 0.5) * size.h];
  };

  const setQuality = ({ samples, ao, shadow }) => {
    if (samples !== undefined) {
      for (const t of [composer.renderTarget1, composer.renderTarget2]) {
        t.samples = samples;
        t.dispose();
      }
    }
    if (ao !== undefined) gtao.enabled = ao;
    if (shadow !== undefined) {
      sun.shadow.mapSize.set(shadow, shadow);
      sun.shadow.map?.dispose();
      sun.shadow.map = null;
    }
  };

  return {
    renderer,
    scene,
    camera,
    machine,
    composer,
    gtao,
    sun,
    resize,
    frame,
    project,
    size,
    setQuality,
  };
}
