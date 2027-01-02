import * as THREE from 'three';
import { Stock, Pile } from '../m30/look_make';
import { MORNING } from '../m10/sky';
import type { Mission, Stage } from '../missions';
import { fewer } from '../fewer';
import { near } from '../near';
import { plain } from '../plain';
import { tidy } from '../around';
import { CHAT } from './chat';
import { LOTS } from './plan';
import { rules } from './rules';
export const mission: Mission = { n: 61, name: 'The fort in the clouds', first: 'p_61_below', sky: MORNING,
  async make(k) { const { S, world } = k, { M } = rules(S, k), group = new THREE.Group(), stock = new Stock(); await stock.load(world.stuff); for (const l of Object.values(LOTS)) { const p = new Pile(); for (const b of l.boxes) p.box(b.m, l.X + b.u, (b.y0 + b.y1) / 2, b.z, b.hu * 2, b.y1 - b.y0, b.hz * 2, b.c, 1, [0, 0, 0], false); group.add(p.group(stock, l.name)); } (window as never as { m61: unknown }).m61 = { M };
    near(S, 'p_61_', CHAT, ['p_61_voice']); tidy(S, 'p_61_', (f) => f.side === 0, false); fewer(S, 'p_61_', { own: [] }); plain(S, 61);
    const first = () => (window as never as { first?: { cam: THREE.PerspectiveCamera; set(y: number, p: number): void } }).first;
    const stage: Stage = { group, light() {}, leave() { M.go(null); }, update() { const f = first(); if (f && M.turnTo) { f.set(M.turnTo[0], M.turnTo[1]); M.turnTo = null; } world.root.visible = false; } }; return stage; } };
