// Pure frame-accurate film driver for the 3D Bionic German Digital Twin Organism-Machine.
// Supports both 16:9 (1600x900 @ dpr 1.2 = 1920x1080) and 4:5 (900x1125 @ dpr 1.2 = 1080x1350) cleanly.
import { runSim } from 'teardown-kit/runtime.js';
import { cameraForAspect, computePose, DURATION, filmState, FPS } from '../bionic-shared/kin.js';
import { createBionicStage } from '../bionic-shared/stage.js';
import { createBionicConsole } from '../bionic-shared/console.js';

const DEFAULTS = {
  duration: DURATION,
  fps: FPS,
  theme: 'light',
  accent: '#0284C7',
  hud: { enabled: false, title: 'German Digital Twin', subtitle: 'Bionic Architecture' },
  director: { enabled: false },
};

runSim(DEFAULTS, async ({ canvas }) => {
  document.documentElement.style.background = '#EAF0F6';
  document.body.style.background = '#EAF0F6';

  const app = document.getElementById('app');
  const stage = createBionicStage({ canvas });
  const ui = createBionicConsole(app, { mode: 'film' });

  const resize = () => {
    const w = window.innerWidth;
    const h = window.innerHeight;
    stage.resize(w, h, Math.min(window.devicePixelRatio || 1, 2));
  };
  resize();

  return {
    resize,
    render(t) {
      const st = filmState(t);
      const pose = computePose(st.t, {
        focus: st.focus,
        cutaway: st.cutaway,
        irisOpen: st.irisOpen,
        explode: st.explode,
      });
      const cam = cameraForAspect(st.cam, stage.size.w, stage.size.h);
      stage.frame(pose, cam);
      ui.update({
        t: st.t,
        beat: st.beat,
        pose,
        project: stage.project,
        w: stage.size.w,
        h: stage.size.h,
        showCallouts: st.focus > 0,
      });
      return {};
    },
  };
});
