/* Two thumbs on the glass. Knows nothing of the game: fingers in, wishes out. The left half of the glass is the left hand, the right half the right hand.
   No page, no clock of its own, so that robots and tests can use exactly the same thumbs. */
export type Side = 'left' | 'right';
export interface Tap { side: Side; id: number; kind: 'press' | 'lift' | 'flick'; /** short and still: what opens a hand with "Hold with one tap" */ short: boolean }
interface Finger { id: number; side: Side; x0: number; y0: number; x: number; y: number; t0: number; far: number; trail: [t: number, x: number, y: number][]; /** the last 0.35 s: where a flick began */ log: [t: number, x: number, y: number][] }
export const STICK = 58;
export class Thumbs {
  fingers: Finger[] = []; taps: Tap[] = []; w = 390; h = 844; private lx = 0; private ly = 0; /** seconds since the view was turned by hand */ idle = 9;
  /** where the stick was put down, for drawing it */ get stick() { const f = this.fingers.find((q) => q.side === 'left'); return f ? { x: f.x0, y: f.y0, dx: f.x - f.x0, dy: f.y - f.y0 } : null; }
  down(id: number, x: number, y: number, t: number) { if (this.fingers.some((f) => f.id === id)) return; const side: Side = x < this.w / 2 ? 'left' : 'right'; this.fingers.push({ id, side, x0: x, y0: y, x, y, t0: t, far: 0, trail: [[t, x, y]], log: [[t, x, y]] }); this.taps.push({ side, id, kind: 'press', short: false }); }
  move(id: number, x: number, y: number, t: number) {
    const f = this.fingers.find((q) => q.id === id); if (!f) return; const dx = x - f.x, dy = y - f.y; /* a thumb that lay still and then flicks may arrive as one single move: until just now it was where it lay */ { const last = f.trail[f.trail.length - 1]; if (t - last[0] > 0.03) f.trail.push([Math.max(last[0], t - 0.06), f.x, f.y]); } f.x = x; f.y = y; f.far = Math.max(f.far, Math.hypot(x - f.x0, y - f.y0)); f.trail.push([t, x, y]); f.log.push([t, x, y]); while (f.log.length > 2 && t - f.log[1][0] > 0.35) f.log.shift(); while (f.trail.length > 2 && t - f.trail[0][0] > 0.09) f.trail.shift();
    if (f.side === 'left') { /* the stick follows a thumb that wanders off */ const L = Math.hypot(x - f.x0, y - f.y0), most = STICK * 1.4; if (L > most) { const k = (L - most) / L; f.x0 += (x - f.x0) * k; f.y0 += (y - f.y0) * k; } } else if (f === this.fingers.find((q) => q.side === 'right') && f.far > 4) { this.lx += dx; this.ly += dy; this.idle = 0; }
  }
  up(id: number, t: number) { const i = this.fingers.findIndex((f) => f.id === id); if (i < 0) return; const f = this.fingers[i]; this.fingers.splice(i, 1); const [a, , b] = f.trail[0], q = Math.max(0.012, t - a), rise = b - f.y, side = Math.abs(f.x - f.trail[0][1]); /* off the glass while it moves fast upwards */ const flick = rise > 26 && rise / q > 520 && rise > side * 1.3; if (flick && f.side === 'right') { /* the flick was meant for the hand, not for the eyes: the view goes back */ const from = f.log.reduce((m, q) => (q[2] >= m[2] ? q : m)); this.lx -= f.x - from[1]; this.ly -= f.y - from[2]; } this.taps.push({ side: f.side, id, kind: flick ? 'flick' : 'lift', short: f.far < 14 && t - f.t0 < 0.28 }); }
  /** the phone took the fingers away (a call, another app): nobody lifted anything. The page stops time */
  lost() { this.fingers = []; this.lx = this.ly = 0; }
  /** the wishes since the last step. x right, y ahead, 0..1; lx, ly in pixels */
  read(dt: number) { this.idle += dt; const s = this.stick, out = { x: 0, y: 0, lx: this.lx, ly: this.ly, taps: this.taps }; this.lx = this.ly = 0; this.taps = []; if (s) { const L = Math.hypot(s.dx, s.dy), k = Math.min(1, L / (STICK * 0.85)), q = k < 0.16 ? 0 : (k - 0.16) / 0.84; if (L > 1) { out.x = s.dx / L * q; out.y = -s.dy / L * q; } } return out; }
}
