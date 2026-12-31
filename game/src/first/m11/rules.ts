import type { Foe, Sim } from '../sim';
import { Nav, walkers } from '../m2/nav';
import { Shops } from '../shop';
import { among } from './among';
import { cellar } from './cellar';
import { inn } from './inn';
import { road } from './road';
import { roofs } from './roofs';
import { Bread, hyp, TRUCK, V } from './state';
import { AT, Dala } from './town';
/** how high she sits */ const SEAT_Y = 0.42;
/** everything of mission 11 that needs no picture: a program can play it (lab/first/m11/play.ts) */
export function rules(S: Sim, k: { done(t: string, w: string): void }) {
  const D = new Dala(S.solids), M = new Bread(D); M.nav = new Nav(S.solids, { y: () => 0, steep: () => [0, 0] }, [AT - 59, AT + 115, -82, 98]); /* the town and the inn each have their own ways round things */ M.nav2 = new Nav(S.solids, { y: () => 0, steep: () => [0, 0] }, [AT - 42, AT + 44, TRUCK.z - 42, TRUCK.z + 44]); { const go = S.go; walkers(S, M.nav); const a = S.go; S.go = go; walkers(S, M.nav2); const b = S.go; S.go = (f, x, z, dt, s) => (f.z > 300 ? b : a)(f, x, z, dt, s); }
  /** the stalls that sell to him: pies and lemonade, and what the tool seller has under the counter */ const shops = new Shops([{ id: 'pies', name: 'Pies', at: V(AT + 23.9, 0, -3), on: V(AT + 25.4, 0.88, -3), goods: ['lemon', 'tea'], open: () => M.shopOK }, { id: 'tools', name: 'Tools, and so on', at: V(AT + 16, 0, 8.3), on: V(AT + 16, 0.88, 9.9), goods: ['boots', 'plate', 'mag'], open: () => M.shopOK }]);
  /* a truck that stands there is as solid as one that drives */ const box = S.solids.add({ x: AT, z: -300, turn: 0, hx: 1.1, hz: 3.4, y0: 0, y1: 2.0, id: 'parked_gate', off: true }); let had = '';
  const truck = () => { const t = M.truckAt, key = t ? `${t.u.toFixed(1)},${t.v.toFixed(1)}` : ''; if (t && Math.abs(S.you.x - AT - t.u) < 3.8 && Math.abs(S.you.z - t.v) < 3.8 && S.you.y < 1.9) S.solids.move(S.you, 0.3, 0, 0); if (key === had) return; had = key; S.solids.remove(box); if (t) { const across = Math.abs(Math.sin(t.yaw)) > 0.7; Object.assign(box, { x: AT + t.u, z: t.v, hx: across ? 3.4 : 1.1, hz: across ? 1.1 : 3.4, off: false }); } else Object.assign(box, { off: true }); S.solids.add(box); };
  /** Consuelo, wherever the truck is: at the wheel, or beside you when you drive */ let she: Foe | null = null; const consuelo = () => { const t = M.truckAt, r = M.road.on && (M.part === 'truck' || M.part === 'plain'); if (!t && !r) { if (she) { S.pals = S.pals.filter((f) => f !== she); she = null; } return; } if (!she || !S.pals.includes(she)) { she = M.walker(S, 0, -300, { own: 'consuelo', dress: { kin: 2, coat: 0x7a6a4c, scale: 0.98 } }); she.mind = () => true; } const f = she, a = r ? 0 : t!.yaw, u = M.road.drive ? -0.46 : 0.4, w = 2.42, x = r ? 0 : t!.u, z = r ? TRUCK.z : t!.v; f.x = AT + x + u * Math.cos(a) + w * Math.sin(a); f.z = z - u * Math.sin(a) + w * Math.cos(a); f.y = SEAT_Y; f.yaw = a; f.st = 'aim'; f.clip = 'Ride'; f.clipT = 0; if (M.inn.on && r) { /* she stands at the radiator and holds the funnel */ f.x = AT + 0.2; f.z = TRUCK.z + 5.75; f.y = 0; f.yaw = Math.PI; f.clip = 'Stand'; f.clipT = undefined; } };
  const step = S.step.bind(S); S.step = (dt, i) => { const on = S.phase.startsWith('p_11_'); if (on && M.part === 'yard' && M.under(S)) i.duck = true; if (on && (M.road.on && M.part === 'truck' || M.part === 'plain')) i.jump = i.jump && M.inn.on; step(dt, i); if (!on) return; M.ease(dt * S.slow); truck(); consuelo(); if (S.phase === 'p_11_market' && M.hands === 'basket' && M.pot.st !== 'stands' && M.pot.st !== 'falls' && M.pot.st !== 'held') shops.step(S, dt, true); if (S.offers.length && S.offer?.k !== 'part' && (!S.offer || S.offer.k !== 'hit')) S.offer = { k: 'part', s: S.offers[0].s }; };
  Object.assign(S.parts, among(M), roofs(M), road(M), inn(M), cellar(M, k)); void hyp; void TRUCK; return { D, M, shops };
}
