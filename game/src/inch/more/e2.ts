import type { MakeScene } from '../game';
import { high, hill, ROOF, TOP } from './hill';
import { beats, Grip, play, Stage, TONE as C, V, type Script } from './stage';
import { F, HEART, ward, YOU } from './ward';
/* If you hold on. A small piece of iron falls into a dish. Then you go up. You don't have to hurry. Nothing of her is shown */
export const make: MakeScene = (g) => {
  const st = new Stage(g), B = beats(g, st), H = hill(st, { ward: true }); H.gate(true); const y0 = high(TOP), roof = y0 + ROOF.h; ward(st); st.who('adam', 2.2, 105.75, Math.PI - 0.5, 'hold2'); st.box('mirror', 1.9, 105.3, 0.34, 0.26, 0.012, 0xcfdbe0, { y: F + 1.35, soft: true, turn: -0.4, kind: 'loose' }); st.show('roof_edge1', false); for (let i = 0; i < 6; i++) st.box('roof_break' + i, ROOF.x + 2.3 + (i % 3) * 0.4, ROOF.z - 1.8 + i * 0.6, 0.4 + (i % 2) * 0.2, 0.14 + (i % 3) * 0.08, 0.36, C.stone, { y: roof, turn: i, step: undefined }); st.box('crutch', -5.4, 94.2, 0.03, 0.03, 1.0, C.wood, { y: roof, soft: true, turn: 0.7, kind: 'loose' }); st.who('jonas', -2.2, 97.6, -1.2); st.box('spade', -2.55, 97.9, 0.16, 1.15, 0.05, C.wood, { soft: true, kind: 'loose' });
  st.put('you', YOU.x, YOU.z, YOU.yaw); g.own = 1; g.still = true; g.dark = 1; g.noSend = true; g.eye.pitch = YOU.pitch;
  function* script(): Script {
    /* you go up. Jonas stands at the foot of the stairs: he shows the way without a word */ st.put('jonas', -12.95, 96.4, 1.3); st.box('stair_fence', -13.7, 97.4, 0.08, 0.95, 5, C.wood); g.eye.pitch = -0.05; st.put('you', 2.6, 99.0, -2.2); g.own = 0; g.still = false; g.pace = 1.4; yield B.light(1.4); const W: [number, number][] = [[-3, 98.4], [-12.2, 98.3], [-11.4, 96.15], [-5, 96.15], [-4.9, 94.6]]; yield B.walk('Go up to the roof', -5.2, 94.0, 1.0, undefined, W); g.goal = null; yield B.act(null, 'crutch', 'LIFT', V(-5.4, roof + 0.4, 94.2), () => undefined, 2.4); yield B.dark(1.6); st.put('jonas', -2.2, 97.6, -1.2); g.sound.keep('bell', 0.2); yield B.wait(3);
    st.put('you', -4.4, 98.6, 1.2); g.you.move('stand'); st.eyes(V(-4.4, y0 + 1.6, 98.6), 'jonas'); yield B.light(1.6); yield B.wait(1.2); yield B.say('E2.jonas.1'); yield B.act(null, 'spade', 'TAKE', V(-2.55, y0 + 0.8, 97.9), () => undefined, 9); g.sound.keep('bell', 0); yield B.dark(2.2);
  }
  return play(g, st, script(), { free: () => { g.sound.world(1); g.sound.keep('bell', 0); } });
};
