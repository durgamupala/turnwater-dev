/* Buttons that change shape with the moment. Three ways were tried on fresh players: one living button with petals (clear, but like every other game), the things
   themselves coming to the thumb (nobody could learn the places) and a small figure of him to touch (new, but the thumb hid it). This joins the best of them:
   every place under the thumb belongs to one part of his body and never moves; what that part can do now gives the button its shape, picture and word; and the
   one whose moment has come grows toward the thumb. The arm that strikes, the open hand, the feet, the body.
   In here is only the look and the touch of them. What a place means is told from outside with show(), so a door, a box or a peg can use the same places. */
import { tr } from '../ui/lang';
export type Place = 'arm' | 'palm' | 'feet' | 'body';
/** the outline: how far it is from the middle in each direction (rad, 0 = right, down is plus), as a part of the radius */
export type Shape = (a: number) => number;
const blob = (w: number, h: number, n: number): Shape => (a) => (Math.abs(Math.cos(a) / w) ** n + Math.abs(Math.sin(a) / h) ** n) ** (-1 / n);
export const SHAPES = {
  round: (() => 1) as Shape, /** a fist */ fist: blob(0.96, 0.93, 4.5), /** a sack to get behind */ sack: blob(1.24, 0.84, 2.7), /** a man getting up */ tall: blob(0.84, 1.16, 2.6),
  /** a boot seen from the side */ boot: ((a) => blob(1, 1, 2.6)(a) * (1 + 0.24 * Math.max(0, Math.cos(a - 0.5)) ** 4)) as Shape, /** a palm against something */ flat: blob(0.9, 1.08, 3.2),
  /** drawn out to a point: that way */ point: (to: number, much = 0.4): Shape => (a) => 1 + much * Math.max(0, Math.cos(a - to)) ** 9,
};
export interface Face { shape: Shape; pic: CanvasImageSource; word: string; /** 0 rests, 1 this is its moment */ now: number; /** 0..1 until it can be used again */ load?: number; /** nothing to do for it now */ off?: boolean; tint?: string; count?: string }
interface Held { r: Float32Array; size: number; pic: CanvasImageSource; old: CanvasImageSource | null; mix: number; word: string; said: number; warm: number }
const N = 72, icon = (draw: (c: CanvasRenderingContext2D) => void) => { const c = document.createElement('canvas'); c.width = c.height = 96; const x = c.getContext('2d')!; x.lineCap = x.lineJoin = 'round'; x.strokeStyle = x.fillStyle = '#fff'; x.translate(48, 48); draw(x); return c; };
const arrow = (c: CanvasRenderingContext2D, way: 1 | -1) => { c.lineWidth = 6; c.beginPath(); c.moveTo(25, -15 * way); c.lineTo(25, 13 * way); c.moveTo(16, 4 * way); c.lineTo(25, 14 * way); c.lineTo(34, 4 * way); c.stroke(); };
const hand = (c: CanvasRenderingContext2D, bent: number) => { c.lineWidth = 7; for (const [x, a, b] of [[-9, -11, -24], [-2, -2, -29], [5, 6, -27], [12, 14, -20]]) { c.beginPath(); c.moveTo(x, -3); if (bent) c.quadraticCurveTo(a, b + 4, a + 9 * bent, b + 11); else c.lineTo(a, b); c.stroke(); } c.beginPath(); c.moveTo(-10, 14); c.lineTo(-23, bent ? -4 : 1); c.stroke(); c.beginPath(); c.roundRect(-13, -7, 29, 29, 10); c.fill(); };
export const FACES = {
  /** a boot that flies */ kick: icon((c) => { c.save(); c.translate(-4, 2); c.rotate(-0.42); c.beginPath(); c.moveTo(-15, -27); c.lineTo(3, -27); c.lineTo(5, -2); c.quadraticCurveTo(25, 1, 27, 14); c.lineTo(27, 18); c.lineTo(-15, 18); c.closePath(); c.fill(); c.fillRect(-15, 21, 42, 4); c.restore(); c.lineWidth = 4.5; for (const [a, b, d, e] of [[30, -20, 38, -29], [34, -8, 44, -11]]) { c.beginPath(); c.moveTo(a, b); c.lineTo(d, e); c.stroke(); } }),
  /** a flat hand that shoves */ push: icon((c) => { c.save(); c.translate(-9, 3); c.scale(0.86, 0.86); hand(c, 0); c.restore(); c.lineWidth = 6; for (const x of [18, 29]) { c.beginPath(); c.moveTo(x, -11); c.lineTo(x + 9, 1); c.lineTo(x, 13); c.stroke(); } }),
  /** a hand that closes round a barrel */ grab: icon((c) => { c.save(); c.strokeStyle = '#aebcc6'; c.lineWidth = 9; c.beginPath(); c.moveTo(-34, 24); c.lineTo(36, -22); c.stroke(); c.restore(); c.save(); c.translate(0, 2); hand(c, 1); c.restore(); }),
  /** one long thing knocks another aside */ parry: icon((c) => { c.lineWidth = 8; c.beginPath(); c.moveTo(-24, 30); c.lineTo(14, -32); c.stroke(); c.strokeStyle = '#aebcc6'; c.beginPath(); c.moveTo(-30, -20); c.lineTo(30, 22); c.stroke(); c.strokeStyle = '#f2f6f8'; c.lineWidth = 4; for (const [a, b, d, e] of [[8, -8, 20, -14], [6, -1, 20, 0], [-12, -14, -16, -25]]) { c.beginPath(); c.moveTo(a, b); c.lineTo(d, e); c.stroke(); } }),
  /** down on one knee behind something */ duck: icon((c) => { c.beginPath(); c.arc(-8, -17, 8.5, 0, 7); c.fill(); c.lineWidth = 11; c.beginPath(); c.moveTo(-9, -3); c.lineTo(-13, 13); c.stroke(); c.lineWidth = 8.5; c.beginPath(); c.moveTo(-13, 13); c.lineTo(3, 10); c.lineTo(5, 27); c.lineTo(12, 27); c.moveTo(-13, 14); c.lineTo(-15, 27); c.lineTo(-29, 27); c.stroke(); arrow(c, 1); }),
  /** round to where he stands open */ flank: icon((c) => { c.beginPath(); c.arc(8, -14, 8, 0, 7); c.fill(); c.lineWidth = 11; c.beginPath(); c.moveTo(8, -1); c.lineTo(8, 8); c.stroke(); c.lineWidth = 6; c.beginPath(); c.arc(4, 2, 27, Math.PI * 0.42, Math.PI * 1.32); c.stroke(); c.beginPath(); c.moveTo(-24, -21); c.lineTo(-10, -24); c.lineTo(-11, -10); c.stroke(); }),
  /** and up again */ rise: icon((c) => { c.beginPath(); c.arc(-8, -29, 8, 0, 7); c.fill(); c.lineWidth = 13; c.beginPath(); c.moveTo(-8, -13); c.lineTo(-8, 5); c.stroke(); c.lineWidth = 8.5; c.beginPath(); c.moveTo(-10, 7); c.lineTo(-14, 31); c.moveTo(-6, 7); c.lineTo(-1, 31); c.stroke(); arrow(c, -1); }),
};
export class Controls {
  private at = new Map<Place, Held>(); private seen = new Map<string, number>();
  /** he used it: after a few times the word under it goes away */ used(p: Place) { const w = this.at.get(p)?.word; if (w) this.seen.set(w, (this.seen.get(w) ?? 0) + 1); }
  show(g: CanvasRenderingContext2D, dt: number, p: Place, x: number, y: number, r: number, f: Face) {
    let h = this.at.get(p); if (!h) { h = { r: new Float32Array(N).map((_, i) => f.shape(i / N * Math.PI * 2)), size: 1, pic: f.pic, old: null, mix: 1, word: f.word, said: 0, warm: 0 }; this.at.set(p, h); }
    if (f.pic !== h.pic) { h.old = h.pic; h.pic = f.pic; h.mix = 0; } if (f.word !== h.word) { h.word = f.word; h.said = 0; } h.said += dt; h.mix = Math.min(1, h.mix + dt / 0.16);
    /* quick enough that a thumb on its way finds the new shape already there */ const k = 1 - Math.exp(-dt * 20); for (let i = 0; i < N; i++) h.r[i] += (f.shape(i / N * Math.PI * 2) - h.r[i]) * k; h.size += ((f.off ? 0.72 : 1 + 0.16 * f.now) - h.size) * (1 - Math.exp(-dt * 14)); h.warm += (f.now - h.warm) * k;
    const R = r * h.size, path = (q: number) => { g.beginPath(); for (let i = 0; i <= N; i++) { const a = i / N * Math.PI * 2, d = h!.r[i % N] * q; g[i ? 'lineTo' : 'moveTo'](x + Math.cos(a) * d, y + Math.sin(a) * d); } g.closePath(); }, load = f.load ?? 1, w = h.warm;
    path(R); g.fillStyle = `rgba(${Math.round(22 + 26 * w)},${Math.round(28 + 30 * w)},${Math.round(36 + 34 * w)},${(0.56 + 0.12 * w).toFixed(2)})`; g.fill(); if (w > 0.05) { g.save(); g.shadowColor = f.tint ?? '#f2f6f8'; g.shadowBlur = 16 * w; g.strokeStyle = f.tint ?? '#f2f6f8'; g.globalAlpha = w; g.lineWidth = 3; path(R - 1); g.stroke(); g.restore(); } g.globalAlpha = f.off ? 0.55 : 1 - w * 0.9; g.strokeStyle = 'rgba(242,246,248,.6)'; g.lineWidth = 1.6; path(R - 1); g.stroke();
    /* one picture shrinks away while the next grows out of it */ const put = (c: CanvasImageSource, a: number, s: number) => { const q = R * 1.85 * s; g.globalAlpha = a * (f.off ? 0.35 : load < 1 ? 0.55 : 0.96); g.drawImage(c, x - q / 2, y - q / 2, q, q); }; if (h.old && h.mix < 1) put(h.old, 1 - h.mix, 1 - 0.45 * h.mix); put(h.pic, h.mix, 0.6 + 0.4 * h.mix); g.globalAlpha = 1;
    if (load < 1) { g.strokeStyle = '#f2f6f8'; g.lineWidth = 3.5; g.beginPath(); const n = Math.max(1, Math.round(N * load)); for (let i = 0; i <= n; i++) { const j = (i + N * 3 / 4) % N, a = j / N * Math.PI * 2, d = h.r[j] * (R - 1); g[i ? 'lineTo' : 'moveTo'](x + Math.cos(a) * d, y + Math.sin(a) * d); } g.stroke(); }
    const text = (en: string, tx: number, ty: number, z: number, c: string) => { const s = tr(en); g.font = `800 ${z}px BC, system-ui, sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round'; g.lineWidth = Math.max(3, z / 6); g.strokeStyle = 'rgba(0,0,0,.6)'; g.strokeText(s, tx, ty); g.fillStyle = c; g.fillText(s, tx, ty); };
    /* its word, until he has used it three times, and always while its moment is there */ const known = this.seen.get(f.word) ?? 0; if (f.word && !f.off && (known < 3 || f.now > 0.5)) { text(f.word, x, y + h.r[N / 4] * R + 10, f.now > 0.5 ? 15 : 13, f.now > 0.5 ? f.tint ?? '#f2f6f8' : '#f2f6f8'); } if (f.count) text(f.count, x + R * 0.72, y - R * 0.72, 16, '#f2f6f8');
  }
}
/** ducking, close fighting, taking a dead man's gun: on for everybody; ?simple = the few buttons of before, to compare */ export const HANDS_ON = !new URLSearchParams(location.search).has('simple');
/** stopping the street to plan a move, and choosing what he holds at night */ export const PLAN_ON = HANDS_ON;
