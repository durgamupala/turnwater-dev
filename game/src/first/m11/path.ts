/* The road through Dala and over the plain, as a line one drives along: s metres from the start. The truck never moves: town and plain go by. */
export interface At { x: number; z: number; h: number }
const STEP = 2; export class Way {
  private p: At[] = []; constructor(public len: number, /** where it bends: from s, over so many metres, by so much (left is plus) */ public bends: [number, number, number][], wave = 0) { let x = 0, z = 0; for (let s = -260; s <= len + 400; s += STEP) { let h = wave * Math.sin(s * 0.011) * 0.4 + wave * Math.sin(s * 0.0047 + 1) * 0.5; for (const [a, l, w] of bends) { const k = Math.max(0, Math.min(1, (s - a) / l)); h += w * k * k * (3 - 2 * k); } this.p.push({ x, z, h }); x += Math.sin(h) * STEP; z += Math.cos(h) * STEP; } }
  at(s: number, u = 0): At { const q = Math.max(0, Math.min(this.p.length - 2, (s + 260) / STEP)), i = Math.floor(q), k = q - i, a = this.p[i], b = this.p[i + 1], h = a.h + (b.h - a.h) * k; return { x: a.x + (b.x - a.x) * k + Math.cos(h) * u, z: a.z + (b.z - a.z) * k - Math.sin(h) * u, h }; }
  /** seen from somebody at s, u0 beside the middle: the point at q, u */ from(s: number, u0: number, q: number, u: number): At { const a = this.at(s, u0), b = this.at(q, u), x = b.x - a.x, z = b.z - a.z, c = Math.cos(a.h), n = Math.sin(a.h); return { x: x * c - z * n, z: x * n + z * c, h: b.h - a.h }; }
  /** how sharp it bends there */ bend(s: number) { return (this.at(s + 6).h - this.at(s - 6).h) / 12; }
}
const R = Math.PI / 2; /** through the town: five corners, and the bridge at its end */ export const TOWN = new Way(1720, [[250, 30, R], [560, 30, -R], [830, 28, -R], [1090, 30, R], [1330, 30, R * 0.6]], 0.12), BRIDGE = 1690;
/** over the plain to the gap */ export const PLAIN = new Way(2600, [[700, 120, 0.5], [1300, 160, -0.7], [1900, 140, 0.5]], 0.5);
/** every so many metres there is an alley between the houses */ export const ALLEY = 36;
/** the houses along the street: three between two alleys on each side, six kinds. The same for the rules (who stands on a roof) and for the picture */
export const TALL = [4.6, 6.2, 5.2, 7.2, 4.6, 5.8], WIDE = 10.2, FRONT = 6.7;
export const kindAt = (i: number, side: number) => { const x = Math.sin(i * 12.9898 + side * 78.233) * 43758.5453; return Math.floor((x - Math.floor(x)) * 6) % 6; };
/** the middle of house number i */ export const houseAt = (i: number) => Math.floor(i / 3) * ALLEY + 7.8 + (((i % 3) + 3) % 3) * WIDE;
/** the next house from s on that side whose roof is as low as a man's throw */ export const lowRoof = (s: number, side: number) => { for (let i = Math.floor(s / ALLEY) * 3; i < 400; i++) if (houseAt(i) >= s && TALL[kindAt(i, side)] === 4.6) return houseAt(i); return s; };
