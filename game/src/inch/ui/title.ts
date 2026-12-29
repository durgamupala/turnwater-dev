import { layer } from './look';
import { NAME } from './words';
/* The end of the letter. Black; the last glowing edge of the paper draws a line across the glass; the name stands over it; then the line burns away from both ends until one inch is left, and that goes out too.
   Runs on the game's clock: step(dt). Footsteps at 9.6 s and 10.7 s are the page's (`steps`). */
export const TITLE = { cross: 3.4, name: 2.7, hold: 6.2, inch: 7.6, out: 8.9, steps: [9.6, 10.7], end: 12 };
/** one inch on this glass: an iPhone has about 153 page points to the inch */ const INCH = 153;
const CSS = `.itt{position:fixed;inset:0;z-index:38;background:#000;display:none;pointer-events:none}.itt.on{display:block}.itt canvas{position:absolute;inset:0;width:100%;height:100%}.itt h1{position:absolute;left:0;right:0;bottom:calc(50% + 22px);margin:0;text-align:center;font-weight:600;font-size:min(64px,15vw);line-height:1;letter-spacing:.05em;opacity:0}`;
const soft = (a: number, b: number, x: number) => { const k = Math.min(1, Math.max(0, (x - a) / (b - a))); return k * k * (3 - 2 * k); }, hash = (i: number) => { const s = Math.sin(i * 127.1) * 43758.5; return s - Math.floor(s); };
export class Title {
  el = layer('itt', CSS); t = -1; private c: HTMLCanvasElement; private h: HTMLElement;
  constructor() { this.el.innerHTML = `<canvas aria-hidden="true"></canvas><h1>${NAME}</h1>`; this.c = this.el.children[0] as HTMLCanvasElement; this.h = this.el.children[1] as HTMLElement; }
  start() { this.t = 0; this.el.classList.add('on'); this.draw(); } stop() { this.t = -1; this.el.classList.remove('on'); }
  get on() { return this.t >= 0; } get over() { return this.t >= TITLE.end; }
  step(dt: number) { if (this.t < 0) return; this.t += dt; this.draw(); }
  private draw() {
    const t = this.t, W = innerWidth, H = innerHeight, q = Math.min(2, devicePixelRatio || 1); if (this.c.width !== Math.round(W * q) || this.c.height !== Math.round(H * q)) { this.c.width = Math.round(W * q); this.c.height = Math.round(H * q); } const g = this.c.getContext('2d')!; g.setTransform(q, 0, 0, q, 0, 0); g.clearRect(0, 0, W, H); this.h.style.opacity = (soft(TITLE.name, TITLE.name + 1.3, t) * (1 - soft(TITLE.out + 0.5, TITLE.out + 1.6, t))).toFixed(3); if (t > TITLE.out + 0.6) return;
    /* the edge runs unevenly, as fire does along paper */ const run = Math.min(1, t / TITLE.cross), head = (run + 0.02 * Math.sin(run * 23) * (1 - run) * run * 4) * (W + 30), y = (x: number) => H / 2 + Math.sin(x * 0.021) * 1.6 + Math.sin(x * 0.083 + 2) * 0.7, shrink = soft(TITLE.hold, TITLE.inch, t), inch = Math.min(INCH, W * 0.6) / 2, half = (W / 2 + 10) + (inch - W / 2 - 10) * shrink, last = 1 - soft(TITLE.out - 0.5, TITLE.out + 0.5, t); g.globalCompositeOperation = 'lighter'; g.lineCap = 'round';
    const n = Math.ceil(W / 3); for (let i = 0; i < n; i++) { const x = i * 3; if (x > head || Math.abs(x - W / 2) > half) continue; const age = (head - x) / (W + 30) * TITLE.cross + Math.max(0, t - TITLE.cross), flick = 0.72 + 0.28 * Math.sin(t * (3 + hash(i) * 5) + hash(i + 9) * 6), edge = shrink > 0 && shrink < 1 ? Math.exp(-(half - Math.abs(x - W / 2)) / 14) : 0, hot = Math.min(1, Math.exp(-age * 1.9) + edge * 0.9), a = (0.34 + 0.66 * hot) * flick * last;
      g.strokeStyle = `rgba(255,${Math.round(96 + 130 * hot)},${Math.round(34 + 130 * hot * hot)},${a.toFixed(3)})`; g.lineWidth = 1.3 + hot * 1.3; g.beginPath(); g.moveTo(x, y(x)); g.lineTo(x + 3, y(x + 3)); g.stroke(); }
    const glow = (x: number, r: number, a: number) => { const G = g.createRadialGradient(x, y(x), 0, x, y(x), r); G.addColorStop(0, `rgba(255,170,80,${a})`); G.addColorStop(1, 'rgba(255,90,20,0)'); g.fillStyle = G; g.fillRect(x - r, y(x) - r, r * 2, r * 2); }; if (run < 1) glow(head, 34, 0.55); if (shrink > 0 && shrink < 1) { glow(W / 2 - half, 18, 0.35); glow(W / 2 + half, 18, 0.35); }
    /* a few sparks go up from the running edge */ for (let i = 0; i < 26; i++) { const born = hash(i + 40) * TITLE.cross, u = t - born, life = 0.5 + hash(i + 70) * 0.8; if (u < 0 || u > life) continue; const x = born / TITLE.cross * (W + 30) + (hash(i + 3) - 0.3) * 26 * u; g.fillStyle = `rgba(255,170,90,${((1 - u / life) * 0.9).toFixed(3)})`; g.beginPath(); g.arc(x, y(x) - u * (16 + hash(i) * 34), 0.9, 0, 7); g.fill(); }
  }
}
