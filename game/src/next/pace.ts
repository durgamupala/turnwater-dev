import * as THREE from 'three';
import type { Cine } from './cine';
import type { Crowd } from './crowd';
/* A phone that cannot keep up gets a lighter picture, one step at a time, until it can. What goes first is what the eye
   misses least: far shadows, far men's detail, then pixels. The men and the ground in front of the camera keep their look.
   ?light=0..4 fixes a step (0 = everything), ?fps shows what it measures. */
interface Step { dpr: number; shadow: number; /** shadows drawn every n frames */ every: number; men: number; heroes: number; far: number; grass: number; shafts: boolean; trees: boolean }
export const STEPS: Step[] = [
  { dpr: 9, shadow: 2048, every: 1, men: 1, heroes: 1, far: 1, grass: 1, shafts: true, trees: true },
  { dpr: 1.35, shadow: 2048, every: 2, men: 0.7, heroes: 0.45, far: 0.7, grass: 1, shafts: true, trees: true },
  { dpr: 1.15, shadow: 1024, every: 2, men: 0.5, heroes: 0.3, far: 0.5, grass: 0.7, shafts: true, trees: false },
  { dpr: 1, shadow: 1024, every: 2, men: 0.4, heroes: 0.15, far: 0.35, grass: 0.5, shafts: false, trees: false },
  { dpr: 0.8, shadow: 1024, every: 3, men: 0.3, heroes: 0, far: 0.25, grass: 0.35, shafts: false, trees: false },
];
const KEY = 'next.light', SLOW = 21, WINDOW = 40;
export interface Parts { cine: Cine; sun: THREE.DirectionalLight; crowd: () => Crowd | null | undefined; /** small plants that can be thinned */ grass?: THREE.InstancedMesh[]; /** things whose shadow falls far from the action */ far?: () => THREE.Object3D[] }
export class Pace {
  level = 0; private n = 0; private seen: number[] = []; private skip = 45; private first = 0; private from = 0; private sum = 0; private good = 0; private climbed = false; private fixed = false; private full: { dpr: number; shadow: number; shafts: number; grass: number[] }; private men: { of: Crowd; heroes: number; far: number } | null = null; private shaded = new Set<THREE.Object3D>();
  constructor(private p: Parts, /** where it remembers its step: every game its own */ private key = KEY) {
    this.full = { dpr: p.cine.dpr, shadow: p.sun.shadow.mapSize.x, shafts: p.cine.grade.shafts, grass: (p.grass ?? []).map((g) => g.count) };
    const q = new URLSearchParams(location.search), l = q.get('light'); if (l !== null) { this.fixed = true; this.apply(Number(l) || 0); return; } if (q.has('shot')) { this.fixed = true; return; }
    // what this phone needed in the last part of the day, so the next one does not start over
    try { const [l, at, cap] = JSON.parse(localStorage.getItem(this.key) ?? '[0,0,0]') as number[], age = (Date.now() - at) / 3.6e6; if (age < (cap ? 1 : 24)) { this.from = l; this.fixed = !!cap; this.apply(l); } } catch { /* private */ }
  }
  apply(level: number) {
    this.level = Math.max(0, Math.min(STEPS.length - 1, Math.round(level))); const s = STEPS[this.level], { cine, sun } = this.p, f = this.full, dpr = Math.min(f.dpr, s.dpr), map = Math.min(f.shadow, s.shadow);
    if (cine.dpr !== dpr) { cine.dpr = dpr; cine.fit(); } if (sun.shadow.mapSize.x !== map) { sun.shadow.mapSize.setScalar(map); sun.shadow.map?.dispose(); sun.shadow.map = null; }
    cine.light = this.level; cine.grade.shafts = s.shafts ? f.shafts : 0; cine.renderer.shadowMap.autoUpdate = s.every === 1; cine.renderer.shadowMap.needsUpdate = true; this.p.grass?.forEach((g, i) => { g.count = Math.round(f.grass[i] * s.grass); }); if (this.men) this.thin(); this.shade();
  }
  private thin() { const m = this.men!, s = STEPS[this.level]; m.of.ease = s.men; m.of.heroes = Math.round(m.heroes * s.heroes); m.of.shadowFar = m.far * s.far; }
  private shade() { const on = STEPS[this.level].trees; if (on) { for (const o of this.shaded) o.castShadow = true; this.shaded.clear(); } else for (const o of this.p.far?.() ?? []) if (o.castShadow) { o.castShadow = false; this.shaded.add(o); } }
  /** a new scene brought its own light: this step holds there too, and its first pictures do not count */ anew() { this.full.shafts = this.p.cine.grade.shafts; this.skip = 45; this.seen = []; this.sum = 0; this.first = 0; this.apply(this.level); }
  /** once a frame, before drawing. ms = since the last one */
  frame(ms: number) {
    const c = this.p.crowd(); if (c && this.men?.of !== c) { this.men = { of: c, heroes: c.heroes, far: c.shadowFar }; this.thin(); this.shade(); }
    const e = STEPS[this.level].every; this.n++; if (e > 1 && this.n % e === 0) this.p.cine.renderer.shadowMap.needsUpdate = true;
    if (this.fixed || document.hidden || ms <= 0 || ms > 400) { if (ms > 400) this.skip = Math.max(this.skip, 10); return; } if (this.skip > 0) { this.skip--; return; }
    this.seen.push(ms); this.sum += ms; if (this.seen.length < WINDOW && (this.sum < 1300 || this.seen.length < 12)) return; const mid = this.seen.sort((a, b) => a - b)[this.seen.length >> 1]; this.seen = []; this.sum = 0;
    if (mid <= SLOW) { this.first = 0; /* steady for a good while: it may only have been the loading. Try one step back up, once */ this.good = mid < 17.5 ? this.good + 1 : 0; if (this.good > 14 && this.level > 0 && !this.climbed) { this.climbed = true; this.good = 0; this.skip = 12; this.apply(this.level - 1); this.save(this.level); } return; } this.good = 0; if (!this.first) this.first = mid;
    if (this.level < STEPS.length - 1) { this.apply(this.level + (mid > 45 ? 2 : 1)); this.skip = 8; this.save(this.level); }
    else { /* if nothing helped, it was never the drawing (a phone saving power shows 30 pictures a second whatever we do): give the look back */ this.fixed = true; if (this.from < 2 && mid > this.first * 0.88) { this.apply(1); this.save(1, 1); } }
  }
  private save(l: number, cap = 0) { try { localStorage.setItem(this.key, JSON.stringify([l, Date.now(), cap])); } catch { /* private */ } }
}
