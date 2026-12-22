// PROTOTYPE (ideas thread, 22 Dec): AGE THE GROUND. Tap AGE and a thousand years pass in one patch of ground 3.2 m in
// front of you: it cracks (0.55 s, you can see where) and falls in. Whatever stands on it when it goes:
//   heavy (brute, champion)  sinks to the thighs for SUNK_S: it cannot swing, and its armour is cracked (any axe blow bites)
//   light (runner, thrower, snatcher)  stumbles for STUMBLE_S
//   you                      are stuck for STUCK_S (age your own ground and you pay for it)
// The pit stays open PIT_S, and a heavy that walks into it sinks too. It is a prediction verb: a brute walks 2.3 m/s,
// so you age the ground where it WILL be. One AGE every AGE_CD seconds.
// No fight.ts change: the ground drops through Arena.ground, the hold is a unit brain, the cracked armour is Arena.struck.
import * as THREE from 'three';
import { kick } from '../juice';
import type { Terrain } from '../world/terrain';
import { valleyArena, type Arena } from './arena';
import { fx, type FightChapter, type Unit } from './fight';
import { pickWaves, type Waves } from './proto_return';

export const AGE_CD = 5, CRACK_S = 0.55, PIT_S = 5, PIT_R = 1.7, PIT_D = 0.55, AHEAD = 3.2, SUNK_S = 3.5, STUMBLE_S = 1.0, STUCK_S = 1.2;
const HEAVY = (u: Unit) => u.kind === 'brute' || u.kind === 'alpha';
type Pit = { x: number; z: number; t: number; m: THREE.Mesh; took: WeakSet<Unit>; fell: boolean };
export type SinkArena = Arena & { age(f: FightChapter): boolean; cd: number; ages: number; sunk: number; stumbled: number; selfStuck: number; crackKills: number };

export function sinkArena(terrain: Terrain, o: { waves?: Waves } = {}): SinkArena {
  const V = valleyArena(terrain); const pits: Pit[] = []; const held = new Map<Unit, number>(); let stuck = 0; const at = new THREE.Vector2(); let wired: FightChapter | null = null;
  const depth = (x: number, z: number, now: number) => { let d = 0; for (const p of pits) { const age = now - p.t; if (age < CRACK_S) continue; const k = age < CRACK_S + 0.25 ? (age - CRACK_S) / 0.25 : age > CRACK_S + PIT_S ? Math.max(0, 1 - (age - CRACK_S - PIT_S) / 0.5) : 1;
    const r = Math.hypot(x - p.x, z - p.z); if (r < PIT_R) d = Math.max(d, PIT_D * k * (1 - (r / PIT_R) ** 2)); } return d; };
  let F: FightChapter | null = null;
  const hold = (u: Unit, s: number) => { held.set(u, Math.max(held.get(u) ?? 0, s)); if (u.state === 'windup' || u.state === 'recover') { u.state = 'chase'; u.st = 0; } u.brain = () => false; };
  const A: SinkArena = { ...V, id: 'p_sink', waves: pickWaves(o.waves, V.waves), cd: 0, ages: 0, sunk: 0, stumbled: 0, selfStuck: 0, crackKills: 0,
    ground: (x, z) => V.ground(x, z) - (F ? depth(x, z, F.t) : 0),
    lines: { ...V.lines, open: 'THE HOLLOW ARE COMING FOR THE FIRE\nAGE THE GROUND WHERE THE BRUTE WILL STAND' },
    clamp(p, from) { if (from && stuck > 0) { p.x = at.x; p.z = at.y; } },
    age(f) { if (A.cd > 0 || f.done || f.dying >= 0) return false; A.cd = AGE_CD; A.ages++;
      const x = f.pos.x - Math.sin(f.ctl.yaw) * AHEAD, z = f.pos.z - Math.cos(f.ctl.yaw) * AHEAD;
      const m = new THREE.Mesh(new THREE.CircleGeometry(PIT_R, 28), new THREE.MeshBasicMaterial({ color: new THREE.Color(2.2, 0.9, 0.3), transparent: true, opacity: 0.55, depthWrite: false }));
      m.rotation.x = -Math.PI / 2; m.position.set(x, V.ground(x, z) + 0.04, z); f.group.add(m); pits.push({ x, z, t: f.t, m, took: new WeakSet(), fell: false }); fx('f_windup', m.position); return true; },
    waveStart(f) { if (wired !== f) wire(f); for (const p of pits) f.group.remove(p.m); pits.length = 0; held.clear(); stuck = 0; },
    update(f, _dt, dtReal) { if (wired !== f) wire(f); A.cd = Math.max(0, A.cd - dtReal); stuck = Math.max(0, stuck - dtReal);
      for (const [u, s] of held) { const n = s - dtReal; if (n <= 0 || u.state === 'dead' || u.state === 'dying') { held.delete(u); delete u.brain; } else held.set(u, n); }
      for (let i = pits.length - 1; i >= 0; i--) { const p = pits[i], age = f.t - p.t, mat = p.m.material as THREE.MeshBasicMaterial;
        if (age < CRACK_S) { mat.opacity = 0.35 + 0.4 * Math.abs(Math.sin(age * 30)); continue; }
        if (!p.fell) { p.fell = true; mat.color.setRGB(0.02, 0.015, 0.01); mat.opacity = 0.85; kick(0.45); fx('f_shatter', p.m.position);
          // the moment it falls in: everyone on it
          if (Math.hypot(f.pos.x - p.x, f.pos.z - p.z) < PIT_R * 0.9) { stuck = STUCK_S; at.set(f.pos.x, f.pos.z); A.selfStuck++; f.say('YOU AGED YOUR OWN GROUND', 1); }
          for (const u of f.units) { if (u.state === 'dead' || u.state === 'dying' || u.state === 'spawn') continue; if (Math.hypot(u.root.position.x - p.x, u.root.position.z - p.z) > PIT_R) continue;
            p.took.add(u); if (HEAVY(u)) { hold(u, SUNK_S); A.sunk++; f.say('IT SANK. ITS ARMOUR CRACKED: HIT IT', 1.2); } else { hold(u, STUMBLE_S); A.stumbled++; } } }
        else if (age < CRACK_S + PIT_S) for (const u of f.units) { if (!HEAVY(u) || p.took.has(u) || u.state === 'dead' || u.state === 'dying') continue;
          if (Math.hypot(u.root.position.x - p.x, u.root.position.z - p.z) < PIT_R * 0.8) { p.took.add(u); hold(u, SUNK_S * 0.7); A.sunk++; } }
        mat.opacity = age > CRACK_S + PIT_S ? Math.max(0, 0.85 * (1 - (age - CRACK_S - PIT_S) / 0.5)) : mat.opacity; p.m.position.y = V.ground(p.x, p.z) + 0.04 - depth(p.x, p.z, f.t) * 0.9;
        if (age > CRACK_S + PIT_S + 0.5) { f.group.remove(p.m); pits.splice(i, 1); } }
      const b = f.el.age; if (b) { const k = A.cd / AGE_CD; b.style.opacity = k > 0 ? '0.55' : '1'; b.style.background = k > 0 ? `conic-gradient(rgba(10,20,28,.75) ${k * 360}deg, rgba(150,90,40,.6) 0)` : 'rgba(150,90,40,.6)'; } },
    // cracked armour: a sunk heavy takes the axe (a frozen one already takes it through fight.ts)
    struck(f, x, z, yaw, byEcho) { let n = 0; const fx_ = -Math.sin(yaw), fz_ = -Math.cos(yaw);
      for (const u of f.units) { if (!HEAVY(u) || !held.has(u) || u.frozen > 0 || u.state === 'dead' || u.state === 'dying') continue;
        const dx = u.root.position.x - x, dz = u.root.position.z - z, L = Math.hypot(dx, dz); if (L > 2.5 * u.root.scale.x || (dx * fx_ + dz * fz_) / Math.max(L, 1e-3) < Math.cos(0.9)) continue;
        u.hp -= 2; n++; if (u.hp <= 0) { held.delete(u); delete u.brain; f.kill(u, false, byEcho); A.crackKills++; } }
      return n; },
  };
  function wire(f: FightChapter) { wired = f; F = f;
    if (!f.el.age && typeof document !== 'undefined') { const b = document.createElement('button'); b.textContent = 'AGE';
      Object.assign(b.style, { position: 'fixed', right: 'calc(env(safe-area-inset-right, 0px) + 214px)', bottom: 'calc(env(safe-area-inset-bottom, 0px) + 40px)', width: '66px', height: '66px', borderRadius: '50%', border: '2px solid rgba(255,170,90,.9)', background: 'rgba(150,90,40,.6)', color: '#fff', font: '700 12px system-ui', zIndex: '6', touchAction: 'none' });
      b.addEventListener('pointerdown', (e) => { e.stopPropagation(); e.preventDefault(); A.age(f); }); addEventListener('keydown', (e) => { if (!e.repeat && (e.code === 'KeyT' || e.code === 'KeyH')) A.age(f); });
      document.body.append(b); f.el.age = b; } }
  return A;
}
