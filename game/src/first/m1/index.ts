import type * as THREE from 'three';
import type { Film } from '../../inch/film';
import type { Sim } from '../sim';
import type { View } from '../view';
import type { World } from '../world';
import { Town } from '../town';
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
/* Mission 1, part by part. Rules (wall.ts, town.ts, luz.ts ...) know nothing of pictures; look_*.ts draws what they say. */
export interface M1 { luz: Luz; iron: Iron; duel: Duel; siege: Siege; under: Under; town: Town | null }
export function rules(S: Sim): M1 { const m: M1 = { luz: new Luz(), iron: new Iron(), duel: new Duel(), siege: new Siege(), under: new Under(), town: null }; Object.assign(S.parts, luz(m.luz), iron(m.iron), duel(m.duel, m.iron), { wall: wall(m.siege), p_under: under(m.under) }); return m; }
export async function looks(m: M1, S: Sim, view: View, world: World, film: Film, scene: THREE.Scene) {  ends(world, S.beyond); const t = (m.town = new Town(S)); S.hooks.push((s, dt) => t.step(s, dt)); const w = new WallLook(S, m.siege, view, world, scene), o = new TownLook(S, t, view, world, scene), u = new UnderLook(S, m.under, view, world, film, scene), l = S.beyond ? new LuzLook(S, m.luz, view, world, film, scene) : null; if (l) { await l.load(); view.looks.push(l); const r = new IronLook(S, m.iron, view, world, film, scene); r.load(); view.looks.push(r); const b = new BolatLook(S, m.duel, view, world); b.load(); view.looks.push(b); } view.looks.push(w, o, u); return { under: u, luz: l, wall: w, town: o }; }
