import * as THREE from 'three';
import type { Cine } from '../next/cine';
import type { Crowd } from '../next/crowd';
/* As many pictures a second as the phone can give, before anything else. Two things decide how much is drawn:
   1. Before he plays, try() draws the wall at every step and waits until the chip has really finished: that is the phone's own time, whatever its screen does.
   2. While he plays, frame() counts pictures. Under 27 a second for 0.8 s and it goes a step down, under 18 two at once. It goes up again only when the chip proves it has room, and never back to a step that was too heavy.
   Raju's iPhone, 1 Jan 2027, saving power, in a call, recording: 13 pictures a second at step 0. The pause menu shows all of it (text()). ?light=0..6 fixes a step.
   SHARP ENOUGH, always (Raju, 1 Jan 2027: "first mission after some time Not clear"): no step goes under 1.2 dots for each of the page's; grass, far people, shadows and haze go first. And whoever can't hold sixty gets a steady thirty instead of something between: it looks calmer, the phone stays cool, and there's twice the time for a sharp picture. */
/** what scenes ask for: how much of the grass stands there, 0..1 */ export const ease = { grass: 1 };
interface Step { dpr: number; /** the finished picture's canvas */ crisp: number; samples: number; touch: boolean; soft: boolean; shafts: boolean; map: number; /** the shadow is drawn every n pictures */ every: number; men: number; far: number }
export const STEPS: Step[] = [
  { dpr: 1.6, crisp: 2.5, samples: 4, touch: true, soft: true, shafts: true, map: 1792, every: 1, men: 1, far: 1 },
  { dpr: 1.5, crisp: 2, samples: 4, touch: true, soft: true, shafts: true, map: 1792, every: 2, men: 0.75, far: 0.8 },
  { dpr: 1.45, crisp: 1.8, samples: 0, touch: true, soft: true, shafts: true, map: 1536, every: 2, men: 0.55, far: 0.65 },
  { dpr: 1.35, crisp: 2, samples: 0, touch: true, soft: false, shafts: true, map: 1024, every: 2, men: 0.4, far: 0.66 },
  { dpr: 1.3, crisp: 2, samples: 0, touch: false, soft: false, shafts: false, map: 1024, every: 3, men: 0.3, far: 0.6 },
  { dpr: 1.25, crisp: 2, samples: 0, touch: false, soft: false, shafts: false, map: 1024, every: 4, men: 0.22, far: 0.5 },
  { dpr: 1.2, crisp: 1.8, samples: 0, touch: false, soft: false, shafts: false, map: 768, every: 5, men: 0.16, far: 0.42 }];
export class Speed {
  /** every second picture of the screen is left out */ half = false; private torn = 0;
  /** true: this turn of the screen nothing is drawn */ wait(ms: number) { return this.half && ms < 29; }
  level = 0; /** pictures a second, the last second */ fps = 0; /** the chip's own time for one picture, ms */ chip = 0; private tried: string[] = []; private fixed = false; private n = 0; private sum = 0; private num = 0; private skip = 0; private calm = 0; private since = 0; private floor = 0; private soft = 0; private touch: number; private shadowFar = 0; private px = new Uint8Array(4); private cine: Cine;
  constructor(private film: { cine: Cine; sun: THREE.DirectionalLight }, private crowd: () => Crowd | null | undefined, fix: string | null, private dpr = film.cine.dpr, private crisp = film.cine.crisp) { this.cine = film.cine; this.touch = this.cine.touch.x; if (fix !== null) { this.fixed = true; this.apply(+fix || 0); } }
  /** the scene changed its light: it has set softness and shafts anew */ private shafts = 0;
  apply(level: number) {
    this.level = Math.max(0, Math.min(STEPS.length - 1, level)); const s = STEPS[this.level], c = this.cine, { sun } = this.film, r = c.renderer, dpr = Math.min(this.dpr, s.dpr), crisp = Math.min(this.crisp, s.crisp), map = Math.min(1792, s.map); this.skip = 1; if (s.soft && !c.far.z && this.soft) { c.far.z = this.soft; this.soft = 0; } if (s.shafts && !c.grade.shafts && this.shafts) { c.grade.shafts = this.shafts; this.shafts = 0; }
    if (c.rt.samples !== s.samples) { c.rt.samples = s.samples; c.rt.dispose(); } if (c.dpr !== dpr || c.crisp !== crisp) { c.dpr = dpr; c.crisp = crisp; c.fit(); } if (sun.shadow.mapSize.x !== map) { sun.shadow.mapSize.setScalar(map); sun.shadow.map?.dispose(); sun.shadow.map = null; }
    r.shadowMap.autoUpdate = s.every === 1; r.shadowMap.needsUpdate = true; const q = this.crowd(); ease.grass = [1, 0.85, 0.7, 0.55, 0.38, 0.24, 0.14][this.level]; if (q) { this.shadowFar ||= q.shadowFar; q.ease = s.men; q.shadowFar = this.shadowFar * s.far; }
  }
  /** just before a picture is drawn: what the scene's light has set is held to this step */
  before() { const s = STEPS[this.level], c = this.cine; if (!s.soft && c.far.z > 0) { this.soft = c.far.z; c.far.z = 0; } if (!s.shafts && c.grade.shafts > 0) { this.shafts = c.grade.shafts; c.grade.shafts = 0; } c.touch.x = s.touch ? this.touch : 0; if (s.every > 1 && ++this.n % s.every === 0) c.renderer.shadowMap.needsUpdate = true; }
  private done() { const g = this.cine.renderer.getContext(); this.cine.renderer.setRenderTarget(null); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, this.px); }
  /** one picture, waited for */ private time(draw: () => void, n = 3) { this.before(); draw(); this.done(); const t = performance.now(); for (let i = 0; i < n; i++) { this.before(); draw(); } this.done(); return (performance.now() - t) / n; }
  /** before play: which step draws in 20 ms? A third of a second must be left for nobody: thirty pictures a second need 33 ms, and the phone grows warm */
  async try(draw: () => void) {
    if (this.fixed) return; const t0 = performance.now(), rest = () => new Promise((y) => setTimeout(y, 0)); let pick = -1; for (let l = 0; l < STEPS.length; l++) { this.apply(l); const ms = this.time(draw, l ? 3 : 4); this.tried.push(ms.toFixed(0)); await rest(); if (ms <= 24) { pick = l; this.chip = ms; this.half = ms > 15; break; } if (performance.now() - t0 > 2500) { pick = Math.min(STEPS.length - 1, l + (ms > 60 ? 3 : ms > 33 ? 2 : 1)); break; } }
    this.apply(pick < 0 ? STEPS.length - 1 : pick); this.since = performance.now();
  }
  /** once a picture while he plays; ms = since the last one */
  frame(ms: number) {
    if (ms <= 0 || ms > 700 || document.hidden) return; this.sum += ms; this.num++; if (this.sum < 800) return; this.fps = 1000 * this.num / this.sum; const f = this.fps; this.sum = this.num = 0; if (this.skip > 0) { this.skip = 0; return; } if (this.fixed) return;
    if (f < 27.5 && this.level < STEPS.length - 1) { this.floor = Math.max(this.floor, this.level + 1); this.apply(this.level + (f < 18 ? 2 : 1)); this.calm = 0; return; }
    /* between thirty and sixty: uneven, and warm */ if (!this.half) { this.torn = f > 31.5 && f < 54 ? this.torn + 1 : 0; if (this.torn >= 3) { this.half = true; this.torn = 0; this.calm = 0; return; } }
    /* thirty steady ones are a phone saving power, sixty are all there is: both are fine */ this.calm = f > 57 || f > 28.5 && f < 31.5 ? this.calm + 1 : 0;
  }
  /** room for a better picture? Measured now and then while it runs smoothly; `draw` draws this picture */
  draw(draw: () => void) { this.before(); if (this.fixed || this.calm < 12 || this.level <= this.floor || performance.now() - this.since < 15000) { draw(); return; } this.since = performance.now(); this.calm = 0; this.done(); const t = performance.now(); draw(); this.done(); this.chip = performance.now() - t; if (this.chip < (this.half ? 21 : 11)) this.apply(this.level - 1); }
  text() { return `${Math.round(this.fps)} pictures a second${this.half ? ' (held at 30)' : ''} · step ${this.level} of ${STEPS.length - 1} · ${this.cine.rt.width} x ${this.cine.rt.height}${this.tried.length ? ' · at the start ' + this.tried.join(', ') + ' ms' : ''}`; }
}
