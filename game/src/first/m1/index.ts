import type * as THREE from 'three';
import type { Film } from '../../inch/film';
import { AIR } from '../../next/cine';
import type { Sim } from '../sim';
import type { View } from '../view';
import type { World } from '../world';
import { Luz, luz } from './luz';
import { LuzLook } from './look_luz';
/* The second half of mission 1, part by part. Rules (luz.ts ...) know nothing of pictures; look_*.ts draws what they say. */
export interface M1 { luz: Luz }
export function rules(S: Sim): M1 { const m: M1 = { luz: new Luz() }; Object.assign(S.parts, luz(m.luz)); return m; }
export async function looks(m: M1, S: Sim, view: View, world: World, film: Film, scene: THREE.Scene) { const l = new LuzLook(S, m.luz, view, world, film, scene); await l.load(AIR); view.looks.push(l); return { luz: l }; }
