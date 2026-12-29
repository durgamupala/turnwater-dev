import type { MakeScene } from '../game';
import { bed, inBed } from './hill';
import { beats, Grip, play, Stage, TONE as C, V, type Script } from './stage';
/* The hut. Her mother comes home. The General has only one hand free; you give him the other */
export const make: MakeScene = (g) => {
  const st = new Stage(g), B = beats(g, st); st.wall('hut_floor', -3, 3, -3, 3, -0.2, 0, C.floor); st.wall('hut_back', -3, 3, 3, 3.15, 0, 2.5, C.wood); st.wall('hut_right', -3.15, -3, -3, 3, 0, 2.5, C.wood); st.wall('hut_left', 3, 3.15, -3, 3, 0, 2.5, C.wood); st.wall('hut_front1', -3, -0.6, -3.15, -3, 0, 2.5, C.wood); st.wall('hut_front2', 0.6, 3, -3.15, -3, 0, 2.5, C.wood); st.wall('hut_over', -0.6, 0.6, -3.15, -3, 2.1, 2.5, C.wood, { soft: true }); st.wall('hut_roof', -3.2, 3.2, -3.2, 3.2, 2.5, 2.6, C.roof, { soft: true }); st.box('stove', 2.5, 2.3, 0.6, 0.8, 0.6, C.iron); st.box('night_table', -0.75, 2.6, 0.4, 0.55, 0.4, C.wood); st.box('oil_lamp', -0.75, 2.6, 0.1, 0.24, 0.1, C.lamp, { y: 0.55, soft: true, glow: 1.4, round: true }); st.lamp(V(-0.7, 1.2, 2.3), 7, 7); st.lamp(V(2.2, 1, 2), 3, 5, 0xffa65c);
  const b = bed(st, 'nora_bed', 0, 1.9, { long: 1.45, wide: 0.75 }); inBed(st, 'x_nora', b.o); const chest = V(0, 0.95, 2.0); st.who('x_general', -1.05, 1.5, Math.PI / 2); const doc = st.who('x_doctor', 0.35, -2.5, 0); st.put('you', 0.9, -2.9, 0); g.dark = 1; const nora = { pos: chest }; void nora; let grip: Grip | null = null;
  function* script(): Script {
    st.eyes(V(0.35, 1.6, -2), 'x_general'); yield B.light(1); g.talk('S29c.x_general.1');
    yield { goal: null, until: () => g.quiet, tick: (dt) => { st.go('x_doctor', -0.5, 0.35, 1.1, dt); }, robot: () => undefined }; yield { until: () => st.go('x_doctor', -0.5, 0.35, 1.2, 1 / 60), robot: () => undefined }; yield B.wait(0.8, (dt) => st.face('x_doctor', st.p('x_general').pos, dt)); doc.move('give'); yield B.say('S29c.x_doctor.2'); yield B.wait(1); doc.move('stand');
    g.talk('S29c.x_nora.1', 'S29c.x_doctor.3'); yield { until: () => g.quiet, tick: (dt) => st.face('x_doctor', V(0, 0, 2.3), dt), robot: () => undefined }; doc.look(V(0, 0.8, 2.2)); yield B.wait(1.6); g.talk('S29c.x_doctor.4');
    yield B.walk('Go to the bed', 0.95, 1.35, 0.6); grip = new Grip(g, 'splinter', 'right', () => ({ x: chest.x, y: chest.y, z: chest.z - 0.1 })); g.noSend = true; let held = 0;
    yield { goal: 'Take the splinter from him: press and stay down', until: () => held > 3.2, tick: (dt) => { grip!.step(dt); held = grip!.held ? held + dt : 0; if (held > 0.4) g.talk('S29c.you.1'); g.pull = 0.6; if (held > 1.6) st.p('x_general').move('sit'); }, robot: (r) => { if (!g.h.hand.right.has) r.press('right'); } }; g.pull = 0; yield B.dark(1.2);
  }
  return play(g, st, script());
};
