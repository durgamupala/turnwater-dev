/* HANGING CLOTH GIVES WAY. Whoever walks into washing on a line pushes it ahead of him with his chest; it slides over his shoulder and falls back behind him. Nothing goes through him and he goes through nothing.
   One Drape per sheet or line: tell it how far he is from the cloth (with a sign for the side), and how far along it. It answers how far the cloth stands out at his height, with the same sign. */
export class Drape {
  /** how far it stands out now, m */ out = 0; private side = 0; private over = false;
  constructor(private reach = 1.05) {}
  /** d: his place across the cloth, near: is he in front of it at all? */
  step(dt: number, d: number, near: boolean) { const a = Math.abs(d), body = 0.34;
    if (!near || a > this.reach + 0.5) { this.side = 0; this.over = false; } else if (!this.side && a < 0.95) this.side = d > 0 ? -1 : 1; /* it goes to the side he doesn't come from */
    let want = 0; if (this.side && !this.over) { const q = d * this.side + body; if (q > this.reach) this.over = true; else want = Math.max(0, q) * this.side; } if (this.over) { /* past it: it hangs behind his back again, and is pushed from there when he turns round */ const q = d * this.side - body; if (q < 0) { this.over = false; this.side = -this.side; want = (d * this.side + body) * this.side; } }
    const k = Math.abs(want) > Math.abs(this.out) && want * this.out >= 0 ? 1 : Math.min(1, dt * 7); this.out += (want - this.out) * k; return this.out; }
}
