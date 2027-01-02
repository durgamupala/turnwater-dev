import { H } from '../../next/size';
import * as THREE from 'three';
import { OUTDOORS, type Outdoors } from '../../inch/places/light';
import { latch, tidy } from '../around';
import { fewer } from '../fewer';
import { lite } from '../lite';
import { MORNING } from '../m10/sky';
import { DUSK, MORNING as CLEAR } from '../m21/look';
import { Stock } from '../m30/look_make';
import { SKY } from '../m47/look_place';
import type { Mission, Stage } from '../missions';
import { setMood } from '../mood';
import { near } from '../near';
import { plain } from '../plain';
import { CHAT } from './chat';
import { Snowfall } from './look_air';
import { shade } from './look_old';
import { LiveLook } from './look_live';
import { MintLook } from './look_mint';
import { OutLook } from './look_out';
import { BY, MI, SIDE_DOOR, SQ } from './plan';
import { rules } from './rules';
import type { Sky } from './state';
/* Mission 53, The mint. plan.ts the places as numbers, state.ts what all parts share, guard.ts and brawl.ts how others think, day/night/late.ts the twelve parts, look_*.ts the pictures. */
const K = (r: number, g: number, b: number) => new THREE.Color(r, g, b), D = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z).normalize();
const noon: Outdoors = { ...CLEAR, dir: D(-0.42, 0.52, 0.66), sun: { color: K(1, 0.94, 0.84), power: 3.6 }, env: 1.05, eye: 0.98, sky: { ...CLEAR.sky, zenith: K(0.20, 0.30, 0.46), mid: K(0.42, 0.50, 0.60), low: K(0.72, 0.75, 0.78), cover: 0.62, ground: K(0.36, 0.37, 0.39) }, air: { cool: K(0.52, 0.57, 0.64), warm: K(0.72, 0.72, 0.70), haze: 0.0034, from: 24 } }, gold: Outdoors = { ...DUSK, dir: D(-0.62, 0.26, 0.58), sky: { ...DUSK.sky, ground: K(0.28, 0.24, 0.24) } };
const night: Outdoors = { ...SKY.night, dir: D(0.45, 0.66, 0.50), sun: { color: K(0.66, 0.78, 1), power: 1.15 }, env: 0.62, sky: { ...SKY.night.sky, cover: 0.9 }, air: { cool: K(0.060, 0.072, 0.094), warm: K(0.10, 0.10, 0.11), haze: 0.013, from: 10 } }, room: Outdoors = { ...SKY.night, env: 0.2, sun: { color: K(1, 0.74, 0.48), power: 0.01 }, air: { ...SKY.night.air, haze: 0.0008, from: 20 } }, dayroom: Outdoors = { ...noon, sun: { color: K(1, 0.95, 0.88), power: 0.01 }, env: 0.72, air: { ...noon.air, haze: 0.0003, from: 40 } }, white: Outdoors = { ...SKY.night, env: 0.62, sun: { color: K(1, 0.78, 0.52), power: 0.01 }, air: { cool: K(0.05, 0.042, 0.034), warm: K(0.07, 0.056, 0.04), haze: 0.012, from: 14 } };
const SKIES: Record<Sky, Outdoors> = { noon, gold, night, in: room, loud: room, day: dayroom, white, tram: { ...noon, dir: D(-0.72, 0.42, 0.30) }, dawn: { ...SKY.dawn, env: (SKY.dawn.env ?? 1) * 1.8, sun: { ...SKY.dawn.sun, power: (SKY.dawn.sun?.power ?? 1) * 1.3 } } }, TRAM_NIGHT: Outdoors = { ...night, air: { ...night.air, haze: 0.016 } };
export const mission: Mission = { n: 53, name: 'The mint', first: 'p_53_pay', sky: MORNING,
  async make(k) { const { S, world, film, view, scene } = k, { M } = rules(S, k), group = new THREE.Group(), stock = new Stock(); group.name = 'm53'; await stock.load(world.stuff); const mint = new MintLook(M, stock), outside = new OutLook(M, stock, world.stuff); mint.load(); outside.load(); await shade(); const live = new LiveLook(k, M, outside.st, mint.st); live.load(); const flakes = new Snowfall(); group.add(mint.group, outside.group, live.group, flakes.mesh); (window as never as { m53: unknown }).m53 = { M, mint, outside, live };
    const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; set(y: number, p: number): void } }).first, turn = () => { const f = first(); if (f && M.turnTo) { f.set(M.turnTo[0], M.turnTo[1]); M.turnTo = null; } }, start = S.start.bind(S); S.start = (p) => { start(p); if (String(p).startsWith('p_53_')) turn(); };
    const split = await lite(outside.still, { shade: true });
    near(S, 'p_53_', CHAT, ['p_53_beat', 'p_53_work', 'p_53_count', 'p_53_gang', 'p_53_vault', 'p_53_melt', 'p_53_away', 'p_53_pay', 'p_53_in']); tidy(S, 'p_53_', (f) => f.side === 0 && (f.own === 'sat' || f.own === 'rich' || f.own === 'tied'), false); fewer(S, 'p_53_', { own: [] }); plain(S, 53);
    let nth = 0; const shut = ['Bolted from inside.', 'It doesn’t budge. Somebody has thought about you here.', 'Shut, and behind it somebody’s snoring.']; latch(S, 'p_53_', () => (M.here === 'mint' ? [{ x: MI, y: 0, z: 15.6, r: 1.6, s: M.leaves.leaf_front.open ? '' : 'OPEN', go: () => S.say(shut[nth++ % 3]) }, { x: MI - 16, y: 0, z: -15.6, r: 1.3, s: M.leaves.leaf_water.open ? '' : 'OPEN', go: () => S.say('Out there is only the river, and it’s January.') }, { x: MI + 21.6, y: 0, z: 2, r: 1.5, s: M.leaves.leaf_side.open || S.phase === 'p_53_beat' ? '' : 'OPEN', go: () => S.say(shut[nth++ % 3]) }] : M.here === 'square' && S.phase !== 'p_53_in' ? [{ x: SQ + SIDE_DOOR.u + 0.7, y: 0, z: SIDE_DOOR.z, r: 1.4, s: S.phase === 'p_53_look' ? '' : 'OPEN', go: () => S.say(shut[nth++ % 3]) }] : []));
    const light = (s: Sky) => { const g = film.cine.grade, inn = M.here === 'mint' || M.here === 'beyond'; film.sun.castShadow = !inn; view.air = inn ? 0 : s === 'night' ? 0.15 : 0.4; view.lit(null); if (s === 'night' || s === 'tram' && M.snow > 0.9) { film.all.intensity = 0.55; g.bloom = 0.5; g.shafts = 0; } else if (s === 'in' || s === 'loud' || s === 'white') { film.all.intensity = 1.5; g.bloom = 0.45; g.shafts = 0; } else if (inn) { film.all.intensity = 1.7; g.bloom = 0.25; g.shafts = 0; } };
    let sky = '', base: [number, number, number] | null = null; const wind = new THREE.Vector3(); void BY; void scene;
    const stage: Stage = { group, light: () => { sky = ''; }, leave() { live.leave(); M.go(null); view.air = 1; view.lit(null); film.sun.castShadow = true; if (base) [view.crowd.close, view.crowd.budget, view.crowd.plain] = base; },
      update(dt) { const f = first(); if (!f) return; turn(); const c = f.cam, w = dt * S.slow; world.root.visible = false; if (!M.on) return; const dark = M.sky === 'tram' && M.snow > 0.9, key = M.sky + (dark ? 'n' : '') + M.here; if (key !== sky) { sky = key; OUTDOORS.S6 = dark ? TRAM_NIGHT : SKIES[M.sky]; film.set('S6'); setMood(film); light(M.sky); } mint.update(w, c); outside.update(); live.update(w, c); if (M.here === 'square') split.update(c.position);
        const out = (M.here === 'square' || M.here === 'tram') && M.snow > 0; flakes.mesh.visible = out; if (out) { wind.set(0.5, -1.5, 0.25 - (M.here === 'tram' ? M.ride.v : 0)); flakes.update(w, H() * Math.min(2, devicePixelRatio), M.sky === 'dawn' ? 0.7 : 0.42, wind); }
        const C = view.crowd, n = S.foes.length + S.pals.length; if (!base) base = [C.close, C.budget, C.plain]; C.budget = n > 12 ? 90000 : base[1]; C.plain = n > 10 ? 15 : 24; } }; return stage; } };
