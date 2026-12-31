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
export function rules(S: Sim, k: Pick<Kit, 'done'>) { const g = new Gorge(), M = new Road(g), W = new Watchers(); hook(S.solids, g, (p) => (p as unknown) === S.you && M.fixed); stand(S.solids, g); const nav = new Nav(S.solids, g); walkers(S, nav); const step = S.step.bind(S); S.step = (dt, i) => { step(dt, i); apart(S, M); }; Object.assign(S.parts, ride(M), posts(M, W, nav), camp(M), hold(M), home(M, k as Kit)) as Record<string, Part>; return { g, M, W, nav }; }
