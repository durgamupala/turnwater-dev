// The way up: before the Wall you stand over your own town at dusk, with their city on the hill behind it. On the tap the eye
// climbs over the roofs and the hill crest and goes in to the lit gate, which is the gate of the fight itself: the picture's gate
// grows until it stands exactly on the real one, and the picture melts into the live battle. Pictures: tools/game/square/way.py.
const W = 1360, H = 1540, GATE = { x: .5806, y: .4965, w: .0362 }, CREST = [[.665, .546, 1], [.74, .527, .7], [.5, .515, .6], [.86, .52, .8]];
/** the picture as it first stands, also while the battle still loads (and in lab/preview/town_shell.html, which hands over to it) */
function first() { const w = innerWidth, h = innerHeight, wide = w > h, s = Math.max(w / W, h / H) * (wide ? 1 : 1.2), pw = W * s, ph = H * s; return { pw, ph, x: Math.min(0, Math.max(w - pw, w * (wide ? .60 : .62) - GATE.x * pw)), y: Math.min(0, Math.max(h - ph, h * (wide ? .40 : .36) - GATE.y * ph)) }; }
export function still(box: HTMLElement) { const { pw, ph, x, y } = first(); for (const q of ['.far', '.near']) { const e = box.querySelector<HTMLElement>(q)!; e.style.width = pw + 'px'; e.style.height = ph + 'px'; e.style.transform = `translate(${x}px,${y}px)`; } }
export type Spot = { x: number; y: number; w: number };
export class Way {
  k = 0; t = 0; on = true; private far: HTMLElement; private near: HTMLElement; private fire: HTMLElement[] = []; private next = .8;
  /** the first day: on foot up the hill (hill.ts), so the eye goes to the crest and not to the gate */ hill = false;
  constructor(private box: HTMLElement, private gate: () => Spot) {
    this.far = box.querySelector('.far')!; this.near = box.querySelector('.near')!;
    for (const [x, y, s] of CREST) { const d = document.createElement('i'); d.style.cssText = `left:${x * 100}%;top:${y * 100}%;width:${s * 13}%;opacity:0`; this.far.append(d); this.fire.push(d); }
    this.draw();
  }
  /** the picture covers the screen; upright the gate stands a little right of the middle and high, clear of the words */
  private draw() {
    if (this.hill && this.k > 0) return this.climb();
    const h = innerHeight, { pw, ph, x, y } = first();
    const g = { x: x + GATE.x * pw, y: y + GATE.y * ph }, to = this.gate(), k = this.k * this.k * (3 - 2 * this.k), idle = .035 * (1 - Math.exp(-this.t / 9)), z = Math.exp(Math.log(to.w / (GATE.w * pw)) * k) * (1 + idle * (1 - k)), n = z * (1 + 1.1 * k) * (1 + idle * .5 * (1 - k));
    const cx = g.x + (to.x - g.x) * k, cy = g.y + (to.y - g.y) * k, set = (e: HTMLElement, q: number, dy: number) => { e.style.width = pw + 'px'; e.style.height = ph + 'px'; e.style.transform = `translate(${cx - GATE.x * pw * q}px,${cy + dy - GATE.y * ph * q}px) scale(${q})`; };
    set(this.far, z, 0); set(this.near, n, h * .5 * k * k); const f = Math.max(0, (this.k - .62) / .38); this.box.style.opacity = String(1 - f * f * (3 - 2 * f));
  }
  /** in to the dark hill where the path goes over it; it melts into the film of that path */
  private climb() { const w = innerWidth, h = innerHeight, k = this.k * this.k * (3 - 2 * this.k), z = 1.035 + 1.9 * k * k + .5 * k, { pw, ph, x, y } = first(); const a = { x: x + .60 * pw, y: y + .60 * ph }, to = { x: a.x + (w * .5 - a.x) * k, y: a.y + (h * .5 - a.y) * k };
    /* the roofs are below the picture before it begins to melt, or a house stands on the battlefield */ const sink = h * .62 * Math.min(1, k / .5) ** 1.6;
    for (const [e, q] of [[this.far, 1 + (z - 1) * .8], [this.near, z]] as const) { e.style.width = pw + 'px'; e.style.height = ph + 'px'; e.style.transform = `translate(${to.x - .60 * pw * q}px,${to.y + (e === this.near ? sink : 0) - .60 * ph * q}px) scale(${q})`; } const f = Math.max(0, (this.k - .5) / .5); this.box.style.opacity = String(1 - f * f * (3 - 2 * f)); }
  /** their guns along the crest, and the slow push in; after the tap 1.5 s to the gate. True once it is over. */
  step(real: number, go: boolean) {
    if (!this.on) return true; this.t += real; this.next -= real; if (this.next <= 0) { this.next = .5 + Math.random() * 1.3; const e = this.fire[Math.floor(Math.random() * this.fire.length)]; e.style.transition = 'none'; e.style.opacity = '1'; void e.offsetWidth; e.style.transition = 'opacity .5s'; e.style.opacity = '0'; }
    if (go) this.k = Math.min(1, this.k + real / (this.hill ? 1.15 : 1.5)); this.draw(); if (this.k >= 1) { this.on = false; this.box.remove(); } return !this.on;
  }
}
