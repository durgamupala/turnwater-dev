import type { Kit } from '../missions';
import type { Part } from '../part';
import type { Sim } from '../sim';
import { apart } from './apart';
import { camp } from './camp';
import { Gorge, hook } from './gorge';
import { hold } from './hold';
import { home } from './home';
import { Nav, walkers } from './nav';
import { stand } from './places';
import { posts, Watchers } from './posts';
import { ride } from './ride';
import { Road } from './state';
/** everything of mission 2 that needs no picture: a program can play it (lab/first/m2/play.ts) */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { const g = new Gorge(), M = new Road(g), W = new Watchers(); hook(S.solids, g, (p) => (p as unknown) === S.you && M.fixed); stand(S.solids, g); const nav = new Nav(S.solids, g); walkers(S, nav); const step = S.step.bind(S); S.step = (dt, i) => { step(dt, i); apart(S, M); warn(S); }; Object.assign(S.parts, ride(M), posts(M, W, nav), camp(M), hold(M), home(M, k as Kit)) as Record<string, Part>; return { g, M, W, nav }; }

const NAME: Record<string, string> = { barrel: 'BARREL', log: 'LOG', rock: 'STONE', boulder: 'THE BIG STONE' };
/** whatever comes flying is called out, heard, and the mark at the top points to it until your hand has it */
let heard: object | null = null;
function warn(S: Sim) { if (!S.phase.startsWith('p_2_') || S.dead) return; if (S.shots.some((s) => s.held)) return; const s = S.shots.filter((q) => !q.sent && q.t > 0).sort((a, b) => (a.T - a.t) - (b.T - b.t))[0]; if (!s) { return; } S.hint = `${NAME[s.kind ?? ''] ?? 'SHELL'}! HOLD the hand`; S.goal = { s: `${NAME[s.kind ?? ''] ?? 'Shell'} coming: look here`.replace(/^THE BIG STONE/, 'The big stone').replace(/^([A-Z])([A-Z]+)/, (_, a: string, b: string) => a + b.toLowerCase()), at: { x: s.p.x, y: s.p.y, z: s.p.z } }; if (heard !== s) { heard = s; S.ev.push({ k: 'sound', s: s.kind ? 'rumble' : 'incoming', n: 1 }); } }
