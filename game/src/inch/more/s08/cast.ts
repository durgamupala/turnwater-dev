import * as THREE from 'three';
import type { Game, MakeScene, MakeSceneSlow } from '../../game';
import type { Who } from '../../map';
import { CAST as TOWN } from '../../town/cast';
import { Acts } from '../../town/acts';
import { body, Figure, type Body } from '../../town/figure';
import { BASE, CAST, Folk, bodies, files, kept, type Cast } from '../folk';
/* WHO IS WHO in S8 to S14: the light figures of folk.ts (the General is the same man as in S15 to S20). The bodies are fetched before the scene begins, so a scene can put people on the stage at any moment. */
type RGB4 = [number, number, number, number]; const hair = (r: number, g: number, b: number, k = 0.8): RGB4 => [r, g, b, k];
const MINE: Record<string, Cast> = {
  x_rosa: { body: 'nurse', tall: 1.7, look: { top: [0.2, 0.075, 0.04], low: [0.05, 0.05, 0.058], hair: hair(0.11, 0.05, 0.028, 0.85), skin: [0.92, 0.86, 0.82] } },
  x_guard1: { body: 'young', tall: 1.8, look: { top: [0.045, 0.06, 0.085], low: [0.04, 0.045, 0.055], wool: [0.055, 0.072, 0.1] } }, x_guard2: { body: 'young', tall: 1.76, look: { top: [0.05, 0.062, 0.08], low: [0.045, 0.045, 0.05], wool: [0.06, 0.074, 0.095], hair: hair(0.2, 0.13, 0.07), skin: [0.72, 0.68, 0.66] } },
  leo: { body: 'bram3', tall: 1.74, look: TOWN.leo.look }, lina: { body: 'tove', tall: 1.6, look: TOWN.lina.look }, x_landlady: { body: 'tove', tall: 1.58, look: { top: [0.05, 0.035, 0.055], low: [0.022, 0.02, 0.024], hair: hair(0.62, 0.6, 0.57, 0.7) } },
};
const PLAIN: [string, number, Cast['look']][] = [['bram3', 1.76, { top: [0.1, 0.115, 0.14], low: [0.05, 0.042, 0.034], hair: hair(0.12, 0.07, 0.04) }], ['nurse', 1.64, { top: [0.12, 0.1, 0.07], low: [0.06, 0.055, 0.05], hair: hair(0.2, 0.11, 0.05) }], ['young', 1.79, { top: [0.07, 0.058, 0.04], low: [0.045, 0.045, 0.05], wool: [0.085, 0.07, 0.05], hair: hair(0.28, 0.18, 0.09) }], ['senior', 1.7, { top: [0.062, 0.07, 0.05], low: [0.04, 0.036, 0.03], hair: hair(0.7, 0.69, 0.66, 0.5) }], ['tove', 1.6, { top: [0.06, 0.07, 0.085], low: [0.025, 0.025, 0.03], hair: hair(0.1, 0.07, 0.05), skin: [0.8, 0.74, 0.7] }], ['bram3', 1.72, { top: [0.13, 0.085, 0.05], low: [0.04, 0.045, 0.05], hair: hair(0.05, 0.04, 0.035, 0.85), skin: [0.82, 0.78, 0.76] }], ['nurse', 1.67, { top: [0.06, 0.075, 0.055], low: [0.05, 0.05, 0.042], hair: hair(0.3, 0.28, 0.26, 0.7) }], ['young', 1.75, { top: [0.05, 0.05, 0.055], low: [0.035, 0.035, 0.04], wool: [0.06, 0.06, 0.068], hair: hair(0.1, 0.06, 0.04), skin: [0.75, 0.72, 0.7] }]];
const plain = (i: number): Cast => { const [b, tall, look] = PLAIN[i % PLAIN.length]; return { body: b, tall, look }; }, MEN = [0, 2, 3, 5]; /* four strong ones carry you */
const castOf = (w: string): Cast | null => { const m = /^x_(l|folk|bear)(\d)$/.exec(w); return MINE[w] ?? (m ? plain(m[1] === 'bear' ? MEN[(+m[2] - 1) % 4] : +m[2] - (m[1] === 'l' ? 1 : 0)) : CAST[w] ?? null); };
const have = new Map<string, Body>(), acts = new Map<string, Acts>();
/** a finished figure at once, if its body is there; null = he stays grey */
export function wear(who: Who, at: { x: number; y: number; z: number; yaw: number }): Folk | null { const c = castOf(who), b = c && have.get(c.body), base = c && BASE[c.body], a = base && acts.get(base[0]); if (!c || !b || !base || !a) return null; return new Folk(who, new Figure(b, c.look, who), a, [base[1], base[2]], new THREE.Vector3(at.x, at.y, at.z), at.yaw, c); }
/** the scene's people get their bodies before it begins */
export const worn = (who: string[], load: () => Promise<{ make: MakeScene | MakeSceneSlow }>) => async () => { const m = await load(); return { make: (async (g: Game) => { if (!new URLSearchParams(location.search).has('grey')) await Promise.all([...new Set(who.map((w) => castOf(w)?.body).filter(Boolean) as string[])].map(async (n) => { try { const f = BASE[n][0], [b, a] = await Promise.all([kept(bodies, n, () => body(n, g.gl)), kept(files, f, () => Acts.read(`inch/town/acts/${f}.act`))]); have.set(n, b); acts.set(f, a); } catch (e) { console.warn(n + ' stays grey', e); have.delete(n); } })); return m.make(g); }) as MakeSceneSlow }; };
