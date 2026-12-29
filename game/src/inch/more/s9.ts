import * as THREE from 'three';
import type { MakeScene, Scene } from '../game';
import type { Use } from '../contract';
import { Chat, type Step } from './s08/chat';
import { EndLine } from './s08/glass';
import { Fight } from './s08/mount';
import { Stage, TONE, V } from './s08/stage';
import { keep, story } from './story';
/* THREE PLACES. In the workshop, before the wall with Adam's drawing of the town. You choose where to stand, you hold it (or not), and each time one piece of a riddle is pinned beside the others: what does he want? */
type Where = 'mill' | 'station' | 'bridge'; const ALL: Where[] = ['mill', 'station', 'bridge'], B = { mill: 'B2', station: 'B3', bridge: 'B4' } as const, NAME: Record<Where, string> = { mill: 'The mill', station: 'The station', bridge: 'The bridge, at night' };
export const make: MakeScene = (g) => {
  const s = new Stage(g, 'x_workshop'), chat = new Chat(g), last = new EndLine(), ad = g.people.get('adam')!, n = story().held?.length ?? 0, left = ALL.filter((w) => !story().held?.includes(w)); if (n >= 3) { keep({ held: [], evening: 0 }); left.splice(0, 9, ...ALL); }
  s.ground(-3, 3, -3, 3.4, TONE.wood); s.wall('ws_n', -3.2, 3.2, 3.4, 3.6, 0, 3, 0x9a8f7d); s.wall('ws_s', -3.2, 3.2, -3.2, -3, 0, 3, 0x9a8f7d); s.wall('ws_w', -3.2, -3, -3, 3.4, 0, 3, 0x9a8f7d); s.wall('ws_e', 3, 3.2, -3, 3.4, 0, 3, 0x9a8f7d); s.wall('ws_top', -3.2, 3.2, -3.2, 3.6, 3, 3.1, 0x4a3b2c); s.box('ws_bench', 0, 3.0, 0, [3.6, 0.86, 0.7], TONE.wood); s.box('ws_shavings', -2.3, 1.2, 0, [0.6, 0.5, 0.6], TONE.straw, { round: true });
  const lamp = new THREE.PointLight(0xffd7a0, 6, 9, 1.4); lamp.position.set(0.4, 2.2, 0.4); s.root.add(lamp); s.root.add(new THREE.HemisphereLight(0xcdd6e0, 0x5a4a3a, 0.7));
  /* the drawing: road, river, ring of streets, your house; and places for three papers */
  const paper = (w: number, h: number, x: number, y: number, c = 0xe9e0c8) => { const m = s.mesh(new THREE.BoxGeometry(w, h, 0.006), c); m.position.set(x, y, 3.392); return m; }; { const d = paper(1.5, 1.05, 0.55, 1.72); d.name = 'town_drawing'; s.flat(d); } const ink = (w: number, h: number, x: number, y: number, r = 0, c = 0x3a342c) => { const m = s.mesh(new THREE.BoxGeometry(w, h, 0.004), c); m.position.set(x, y, 3.386); m.rotation.z = r; return m; };
  ink(1.3, 0.05, 0.55, 2.05, 0.05, 0x5b7583); ink(0.02, 0.8, 0.55, 1.72); ink(0.9, 0.02, 0.55, 1.6); const spot: Record<Where, [number, number]> = { mill: [0.25, 1.75], station: [0.8, 1.8], bridge: [0.55, 2.02] }, marks = Object.fromEntries(ALL.map((w) => [w, ink(0.09, 0.09, ...spot[w], Math.PI / 4, story().held?.includes(w) && n < 3 ? 0x2f6b3a : 0xa33a2a)])) as Record<Where, THREE.Mesh>;
  const ring = (some: number) => { for (let i = 0; i < some; i++) { const a = i / 9 * Math.PI * 2; ink(0.12, 0.05, 0.55 + Math.cos(a) * 0.3, 1.6 + Math.sin(a) * 0.24, a + Math.PI / 2, 0x1d1713); } ink(0.06, 0.06, 0.55, 1.6, 0, 0xd8a640); };
  const pieces: Partial<Record<Where, THREE.Object3D>> = {}, pin = (w: Where) => { const i = ALL.indexOf(w), m = paper(0.3, 0.38, -0.55 - i * 0.38, 1.72 + (i % 2) * 0.08, w === 'mill' ? 0xc9bfa2 : 0xe9e0c8); m.name = 'piece_' + w; m.rotation.z = (i - 1) * 0.06; pieces[w] = m; for (let k = 0; k < 4; k++) { const q = s.mesh(new THREE.BoxGeometry(0.2 - (k % 2) * 0.05, 0.008, 0.002), 0x3a342c, m); q.position.set(0.01, 0.1 - k * 0.06, -0.004); } g.sound.play('paper', m.position); if (w === 'bridge') ring(9); }; if (n < 3) for (const w of story().held ?? []) pin(w);
  s.put('adam', -1.05, 2.05, -0.5, 0); ad.look(V(0.4, 1.6, 3.3)); const jo = g.people.get('jonas')!; jo.root.visible = false; g.room('jonas', -9); jo.look(V(0.35, 1.5, 0.9)); g.pace = 1.4; const L = (...x: string[]) => x.map((q) => 'S9.' + q); let at = 0, where: Where = left[0], fight: Fight | null = null, black = 0;
  chat.begin([...(n % 3 === 0 ? L('adam.1', 'you.1') : L(n === 1 ? 'adam.2' : 'adam.3')), { ask: left.map((w) => NAME[w]), then: (i) => { where = left[i]; return L('adam.go_' + where); } }]);
  const said: Record<Where, Step[]> = { mill: L('adam.mill1', 'adam.mill2', 'you.mill'), station: [...L('jonas.1', 'jonas.2', 'jonas.3', 'adam.station'), { wait: 1.6 }], bridge: L('adam.bridge1', 'you.bridge', 'adam.bridge2') };
  const S: Scene & { phase: string } = { over: false, phase: 'choose', next: 'S10',
    step: (dt) => { at += dt; const go = (p: string) => { S.phase = p; at = 0; }; if (S.phase !== 'fight') chat.step(dt); { const p = g.you.pos; p.x = Math.max(-2.6, Math.min(2.6, p.x)); }
      if (S.phase === 'choose') { /* no walking hint under the three choices */ g.still = chat.waiting; g.goal = 'Choose where to stand'; for (const w of left) marks[w].scale.setScalar(1 + 0.25 * Math.sin(at * 4)); if (chat.done) { go('out'); g.still = true; g.goal = null; } }
      else if (S.phase === 'out') { g.dark = Math.min(1, at / 0.8); if (at > 0.9) { fight = new Fight(g, B[where], story().lostBattles ?? 0); go('fight'); } }
      else if (S.phase === 'fight') { fight!.step(dt); if (fight!.won !== null) { const won = fight!.won; fight!.free(); fight = null; keep({ held: [...(story().held ?? []), where], lostBattles: won ? 0 : (story().lostBattles ?? 0) + 1, burnt: ((story().burnt as number) ?? 0) + (won ? 0 : 1) }); marks[where].material = s.mat(won ? 0x2f6b3a : 0x1d1713); pin(where); const all = (story().held?.length ?? 0) >= 3; if (where === 'station') { jo.root.visible = true; g.room('jonas', 0.24); } g.eye.yaw = where === 'station' ? 0.62 : 0; g.eye.pitch = -0.02; chat.begin([{ wait: 0.8 }, ...(won ? [] : L('adam.lost')), ...said[where], ...(all ? [...L('you.last'), { wait: 1.6 }] : [])]); go('piece'); } }
      else if (S.phase === 'piece') { s.face('adam', where === 'station' ? { x: 0.8, z: 1.6 } : g.you.pos, dt); ad.look(V(g.you.pos.x, 1.6, g.you.pos.z)); g.dark = Math.max(0, 1 - at / 0.8); if (at > 0.8) g.still = false; if (chat.done && at > 3) go('black'); }
      else { black += dt; g.still = true; g.dark = Math.min(1, black / 1.2); if (black > 2) last.show('What does he want?'); if (black > 4.5) S.over = true; } },
    uses: (): Use[] => chat.uses, things: () => s.list, robot: () => { if (S.phase === 'fight') fight?.robot(); else chat.robot(); },
    free: () => { fight?.free(); chat.free(); last.free(); s.free(); } };
  return S;
};
