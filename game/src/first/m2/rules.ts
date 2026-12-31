import type { Kit } from '../missions';
import type { Part } from '../part';
import type { Sim } from '../sim';
import { apart } from './apart';
import { camp } from './camp';
import { count } from './count';
import { Gorge, hook } from './gorge';
import { hold } from './hold';
import { home } from './home';
import { Nav, walkers } from './nav';
import { stand } from './places';
import { posts, Watchers } from './posts';
import { ride } from './ride';
import { rim } from './rim';
import { Road } from './state';
/** everything of mission 2 that needs no picture: a program can play it (lab/first/m2/play.ts) */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { const g = new Gorge(), M = new Road(g), W = new Watchers(); hook(S.solids, g, (p) => (p as unknown) === S.you && M.fixed); stand(S.solids, g); const nav = new Nav(S.solids, g); walkers(S, nav); const step = S.step.bind(S); const danger = S.danger.bind(S); S.danger = () => danger() ?? ours(S); S.step = (dt, i) => { if (M.fixed) i.jump = false; step(dt, i); edge(S); apart(S, M); rumble(S); }; Object.assign(S.parts, ride(M), posts(M, W, nav), camp(M), count(M), hold(M), rim(M), home(M, k as Kit)) as Record<string, Part>; return { g, M, W, nav }; }

/** barrels and stones that a part lets burst by itself are called out like every shell (warn.ts) */
function ours(S: Sim) { if (!S.phase.startsWith('p_2_') || S.shots.some((s) => s.held)) return null; const s = S.shots.filter((q) => q.r === 0 && !q.sent && q.t > 0).sort((a, b) => (a.T - a.t) - (b.T - b.t))[0]; return s ? { s, eta: s.T - s.t } : null; }
let heard: object | null = null; function rumble(S: Sim) { const s = S.phase.startsWith('p_2_') ? S.shots.find((q) => q.kind && !q.sent && !q.held) : null; if (s && heard !== s) { heard = s; S.ev.push({ k: 'sound', s: 'rumble', n: 1 }); } }
/** he can climb now: what shuts the valley he could climb over, so somebody holds him back there */
const ENDS: [RegExp, number, number, string][] = [[/posts/, 2119, 2441, 'Behind that the whole camp lies. First the posts.'], [/stream|storm|folk|count|hold|rim/, 1937, 2115.6, 'Not alone, and not that way. The others need you here.']]; let told = -99;
function edge(S: Sim) { const e = ENDS.find((q) => q[0].test(S.phase)), y = S.you; if (!e || y.x < 1100) return; const lo = y.y > 3 && e[1] > 2100 ? 2086 : e[1]; /* the ledge lies above and beyond their barricade */ const c = y.climb; if (c && (c.b.x < lo || c.b.x > e[2])) { y.climb = null; y.vy = 0; } const x = Math.max(lo, Math.min(e[2], y.x)); if (x === y.x && !(c && !y.climb)) return; y.x = x; if (S.t - told > 9 || S.t < told) { told = S.t; S.say(e[3]); } }
