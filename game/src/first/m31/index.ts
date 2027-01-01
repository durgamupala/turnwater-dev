import * as THREE from 'three';
import { toSun } from '../../inch/places/light';
import { ready, fewAll } from '../cull';
import { LateLook } from '../late/look_late';
import type { Mission, Stage } from '../missions';
import { DEEP, PlaceLook } from './look_place';
import { ThingLook } from './look_things';
import { BLOCKS, ground, X } from './plan';
import { rules } from './rules';
/* Mission 31, Under Dala. plan.ts is every sewer and cellar as numbers, state.ts what the scenes share (noise, pipes, gates, the watch), down/folk/deep/last.ts the twelve scenes in order, look_*.ts the picture. */
export const mission: Mission = { n: 31, name: 'Under Dala', thanks: 'Movements of the Late: 100STYLE by Ian Mason, Sebastian Starke and Taku Komura, CC BY 4.0', first: 'p_31_mouth', sky: { ...DEEP, dir: toSun(140, 72) },
  async make(k) { const { S, view, world, film } = k, M = rules(S, k.done), L = new PlaceLook(world.stuff, S.solids); await L.load(); const things = new ThingLook(M, L, k); things.load(); L.group.add(things.group); const late = new LateLook(view, M.late); L.group.add(late.group); view.looks.push(late, { update: () => { if (String(S.phase).startsWith('p_31_')) things.worn(); } }); await ready(); fewAll(L.group, { not: /day|rings|lantern|bricks/ });
    /* a new part begins, also by a button: he looks where it wants him to */ const start = S.start.bind(S), eye = (a: number, b: number) => (window as unknown as { first?: { set(a: number, b: number): void } }).first?.set(a, b); M.eye = eye; S.start = (p) => { start(p); if (String(p).startsWith('p_31_')) eye(S.you.yaw, S.you.pitch); };
    /* an upright piano behind two walls, note by note; hooves on the cobbles overhead */ const snd = view.snd; M.note = (n) => { const c = snd.c; if (!c || snd.muted) return; const t = c.currentTime, f = 261.6 * 2 ** (n / 12), out = c.createGain(), lp = c.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 900; out.gain.setValueAtTime(0.0001, t); out.gain.exponentialRampToValueAtTime(0.16, t + 0.008); out.gain.exponentialRampToValueAtTime(0.0001, t + 1.5); for (const [m, a] of [[1, 1], [2.003, 0.45], [3.01, 0.2], [4.02, 0.09]]) { const o = c.createOscillator(), g = c.createGain(); o.type = m === 1 ? 'triangle' : 'sine'; o.frequency.value = f * m; g.gain.value = a; o.connect(g).connect(lp); o.start(t); o.stop(t + 1.6); } lp.connect(out).connect(snd.out); }; M.hoof = (n, p) => { const e = S.eye(); snd.play('hoof', 1, n, { rate: 0.66, dur: 0.11, gap: 0, d: Math.hypot(p.x - e.x, p.z - e.z) }); };
    const cam = view['cam'] as THREE.PerspectiveCamera, stage: Stage = { group: L.group, ground: (x, z) => ground(x, z), light: (f) => { f.sun.castShadow = false; view.air = 0.2; view.lit([0.42, 0.30, 0.18]); }, leave: () => { things.leave(); view.air = 1; view.lit(null); film.sun.castShadow = true; }, update(dt) { const w = dt * (S.dead ? 0.25 : S.slow); L.update(w, M.zone, cam.getWorldPosition(new THREE.Vector3())); things.update(w, cam); } }; Object.assign(window, { m31: { M: Object.assign(M, { blocks: BLOCKS }), L, things, X } }); return stage;
  } };
