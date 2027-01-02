import type * as THREE from 'three';
import type { Film } from '../../inch/film';
import type { Sim } from '../sim';
import type { View } from '../view';
import type { World } from '../world';
import { Town } from '../town';
import { homes } from './calm';
import { TownLook } from '../town_look';
import { Siege, wall } from '../wall';
import { WallLook } from '../look_wall';
import { Luz, luz } from './luz';
import { Under, under } from './under';
import { UnderLook } from './look_under';
import { LuzLook } from './look_luz';
import { Iron, iron } from './iron';
import { ends } from '../ends';
import { IronLook } from './look_iron';
import { Duel, duel } from './bolat';
import { BolatLook } from './look_bolat';
import { Cart, cart } from './cart';
import { CartLook } from './look_cart';
import { Houses, houses } from './houses';
import { Mend, mend } from './mend';
import { MendLook } from './look_mend';
import { things } from './things';
import { how } from './how';
import { jobs } from './jobs';
import { turf } from '../turf';
/* Mission 1, part by part. Rules (wall.ts, town.ts, luz.ts ...) know nothing of pictures; look_*.ts draws what they say. */
export interface M1 { luz: Luz; iron: Iron; duel: Duel; mend: Mend; houses: Houses; cart: Cart; siege: Siege; under: Under; town: Town | null; /** everything as on the first morning */ fresh(S: Sim): void }
export function rules(S: Sim): M1 { const home = homes(() => m.town); S.hooks.push((s) => home.step(s)); const m: M1 = { luz: new Luz(), iron: new Iron(), duel: new Duel(), mend: new Mend(), houses: new Houses(), cart: new Cart(), siege: new Siege(), under: new Under(), town: null, fresh(S) { Object.assign(m.iron, new Iron()); Object.assign(m.duel, new Duel()); Object.assign(m.cart, new Cart()); Object.assign(m.luz, new Luz()); m.mend.late?.clear(); m.mend.reset(); S.tale = {}; for (const q of [...S.solids.list]) if (/^(ruin|mend_)/.test(q.id ?? '')) S.solids.remove(q); } }; Object.assign(S.parts, luz(m.luz), iron(m.iron, (x, z) => home.at(x, z)), duel(m.duel, m.iron), mend(m.mend), cart(m.cart), houses(m.houses, () => m.town, m.cart), { wall: wall(m.siege), p_under: under(m.under) }); return m; }
export async function looks(m: M1, S: Sim, view: View, world: World, film: Film, scene: THREE.Scene) {  ends(world, S.beyond); let late: MendLook | null = null, hurt: CartLook | null = null; const t = (m.town = new Town(S)); S.hooks.push((s, dt) => t.step(s, dt)); things(S); jobs(S, () => m.mend); how(S); const w = new WallLook(S, m.siege, view, world, scene), o = new TownLook(S, t, view, world, scene), u = new UnderLook(S, m.under, view, world, film, scene), l = S.beyond ? new LuzLook(S, m.luz, view, world, film, scene) : null; if (l) { await l.load(); view.looks.push(l); const r = new IronLook(S, m.iron, view, world, film, scene); r.load(); view.looks.push(r); const b = new BolatLook(S, m.duel, view, world); b.load(); view.looks.push(b); const n = new MendLook(S, m.mend, view, world, film); n.load(); view.looks.push(n); late = n; const c = new CartLook(S, m.cart, view, world, scene); c.load(); hurt = c; } view.looks.push(w, o, u); if (hurt) view.looks.push(hurt); const grass = await turf(world, [[-72, 52, 9], [-84, 62, 9], [-78, -50, 9], [-96, -58, 9], [-118, -14, 9], [-122, 24, 9]]); S.hooks.push((s) => { grass.visible = s.you.x < 14 && s.you.y > -1; }); return { under: u, luz: l, wall: w, town: o, mend: late as MendLook | null }; }
