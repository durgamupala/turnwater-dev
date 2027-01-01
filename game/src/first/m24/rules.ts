import { apart } from '../m2/apart';
import { Nav, walkers } from '../m2/nav';
import { Road } from '../m2/state';
import type { Gorge } from '../m2/gorge';
import type { Kit } from '../missions';
import type { Sim } from '../sim';
import { church } from './church';
import { dam } from './dam';
import { mud } from './mud';
import { DAM, EAST, height, RAFT, ray, SIDE, X } from './plan';
import { drag, Village } from './village';
/** everything of mission 24 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) {
  const Q = new Village(S), cast = S.solids.ray.bind(S.solids); S.solids.ray = (o, d, max, thin = 0, all = false) => { const q = cast(o, d, max, thin, all); if (o.x < 1100) return q; const t = ray(o, d, q.t); return t < q.t ? { t, hit: null } : q; };
  const go = S.go.bind(S), nav = new Nav(S.solids, { y: height, steep: () => [0, 0] }, [X - 58, X + 74, -40, 40]); walkers(S, nav); const low = S.go.bind(S); /* on a wall, a roof or the raft there are no ways to look up: straight on, and the floor is what he stands on */ S.go = (f, x, z, dt, slide = false) => { if (S.phase.startsWith('p_24_') && (f.y > height(f.x, f.z) + 0.9 || Q.raft && Math.abs(f.x - RAFT.x) < RAFT.hx + 0.3 && Math.abs(f.z) < RAFT.hz + 0.3)) { const r = go(f, x, z, dt, true); f.y = S.solids.floor(f.x, f.z, f.y + 0.1); return r; } return low(f, x, z, dt, slide); };
  /* what a man stands on: the crest, a roof, the raft, or the mud */ const fl = S.floor.bind(S); S.floor = (f) => (S.phase.startsWith('p_24_') ? S.solids.floor(f.x, f.z, f.y + 0.1) : fl(f));
  const like = Object.create(S, { phase: { get: () => 'p_2_like' }, foes: { get: () => S.foes.filter((f) => !f.late && f.own !== 'boat' && f.own !== 'board' && f.own !== 'tower') } }) as Sim, none = new Road({ mid: () => 0, y: height } as unknown as Gorge); let told = -99, wet = false;
  const step = S.step.bind(S); S.step = (dt, i) => { const on = S.phase.startsWith('p_24_'), y = S.you; let held = false; if (on) { held = Q.moving(dt * S.slow); if (held) { i.mx = i.my = 0; i.jump = false; i.duck = false; i.fire = false; } else { const d = drag(Q); i.mx *= d; i.my *= d; } } const at = { x: y.x, y: y.y, z: y.z }, high = on ? [...S.foes, ...S.pals].filter((f) => f.y > height(f.x, f.z) + 0.9 && !f.mind).map((f) => [f, f.y] as const) : []; step(dt, i); if (!on) return; /* the shared rules put a man who arrives somewhere on the ground: here it may be a wall */ for (const [f, was] of high) if (f.y < was - 0.5 && !f.late && f.st !== 'dead' && f.st !== 'fly' && f.st !== 'climb') { const g = S.solids.floor(f.x, f.z, was + 0.1); if (g > f.y + 0.4) f.y = g; } if (held && Q.mv) { Object.assign(y, at, { vy: 0, air: 0, peak: at.y }); return; } apart(like, none);
    /* water is soft */ const w = Q.W - 1.35 > height(y.x, y.z) && y.y < Q.W + 0.25; if (w) y.peak = Math.min(y.peak, y.y + 0.8); if (w !== wet) { wet = w; if (w) S.ev.push({ k: 'sound', s: 'splash', n: 1 }); }
    /* the edge: firs as thick as a brush on three sides, and behind the dam the gorge with its railing */ const a = y.x - X, lim = SIDE - 13 * (a < -40 ? 1 : 0); if (Math.abs(y.z) > lim || a > EAST || a < DAM.x - DAM.hx + 0.25) { y.z = Math.max(-lim, Math.min(lim, y.z)); y.x = Math.max(X + DAM.x - DAM.hx + 0.25, Math.min(X + EAST, y.x)); y.climb = null; if (S.t - told > 9 || S.t < told) { told = S.t; S.say(a < -55 ? 'Behind the wall it goes straight down into the gorge.' : 'Firs, as thick as a brush. The village is the other way.'); } } };
  Object.assign(S.parts, dam(Q), mud(Q), church(Q, k)); return { Q, nav }; }
