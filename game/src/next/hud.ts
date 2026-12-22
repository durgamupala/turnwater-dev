import * as THREE from 'three';

// Everything drawn flat over the world: the bridge's twelve panes, the gate, what is coming at us, and the stroke under the thumb.
// One 2D canvas, redrawn each frame from a plain state object. Sizes are in CSS pixels.
export interface Threat { p: THREE.Vector3; eta: number; size: number }
export interface Stroke { thumb: THREE.Vector2; charge: number; aim: THREE.Vector2 | null; src: { p: THREE.Vector3; label: string }; to: { p: THREE.Vector3; label: string } | null; hot: boolean }
export interface HudState { panes: ArrayLike<number>; gate: number; threats: Threat[]; stroke: Stroke | null; refill: number; hint: { p: THREE.Vector3; text: string } | null; call: string; tip?: string; end?: { won: boolean; lines: string[]; k: number } | null; t: number }
const GOLD = '#ffd9a0', WHITE = '#f3f6f8', RED = '#ff5a3c', DIM = 'rgba(200,216,228,0.28)', FONT = 'Deadstill,"Avenir Next Condensed","Roboto Condensed","Arial Narrow",system-ui,sans-serif';
const ease = (k: number) => 1 - Math.pow(1 - Math.min(1, Math.max(0, k)), 3);

export class Hud {
  c = document.createElement('canvas'); private g: CanvasRenderingContext2D; private w = 1; private h = 1; private top = 0; private v = new THREE.Vector3(); private lost = new Float32Array(12); private gateShown = 1; private strokeAt = -9; private call = ''; private callAt = -9; private had = false;
  constructor(private cam: THREE.PerspectiveCamera) {
    this.g = this.c.getContext('2d')!; for (const [w, f] of [['600', 'bc600'], ['800', 'bc800']]) { const x = new FontFace('Deadstill', `url(next/font/${f}.woff2)`, { weight: w }); void x.load().then((y) => (document.fonts as unknown as { add(f: FontFace): void }).add(y)); }
    this.c.style.cssText = 'position:fixed;inset:0;width:100vw;height:100vh;pointer-events:none'; document.body.append(this.c);
    const probe = document.createElement('div'); probe.style.cssText = 'position:fixed;top:0;height:env(safe-area-inset-top,0px);width:0'; document.body.append(probe);
    const fit = () => { const d = Math.min(2.5, devicePixelRatio); this.w = innerWidth; this.h = innerHeight; this.c.width = this.w * d; this.c.height = this.h * d; this.g.setTransform(d, 0, 0, d, 0, 0); this.top = probe.offsetHeight; }; fit(); addEventListener('resize', fit);
  }
  /** world to screen; z > 0 means behind the camera */
  at(p: THREE.Vector3) { const v = this.v.copy(p).project(this.cam); return { x: (v.x * 0.5 + 0.5) * this.w, y: (0.5 - v.y * 0.5) * this.h, back: v.z > 1 }; }
  private text(s: string, x: number, y: number, px: number, col: string, o: { w?: number; al?: CanvasTextAlign; sp?: number } = {}) { const g = this.g; g.font = `${o.w ?? 600} ${px}px ${FONT}`; g.textAlign = o.al ?? 'center'; g.textBaseline = 'middle'; (g as CanvasRenderingContext2D & { letterSpacing: string }).letterSpacing = (o.sp ?? 0) + 'px'; g.shadowColor = 'rgba(4,8,14,0.9)'; g.shadowBlur = 5; g.fillStyle = col; g.fillText(s, x, y); g.shadowBlur = 0; }
  private arc(x: number, y: number, r: number, a: number, b: number, col: string, w: number) { const g = this.g; g.beginPath(); g.arc(x, y, r, a, b); g.strokeStyle = col; g.lineWidth = w; g.stroke(); }
  private corners(x: number, y: number, r: number, col: string, w: number, turn = 0) { const g = this.g, l = r * 0.42; g.save(); g.translate(x, y); g.rotate(turn); g.strokeStyle = col; g.lineWidth = w; g.beginPath(); for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { g.moveTo(a * r, b * (r - l)); g.lineTo(a * r, b * r); g.lineTo(a * (r - l), b * r); } g.stroke(); g.restore(); }
  /** a label on a dark plate, so numbers stay readable over fire */
  private plate(x: number, y: number, big: string, small: string, col: string) { const g = this.g; g.font = `800 22px ${FONT}`; const a = g.measureText(big).width; g.font = `600 13px ${FONT}`; const b = g.measureText(small).width, w = Math.max(a, b) + 18; x = Math.min(this.w - w / 2 - 8, Math.max(w / 2 + 8, x)); g.fillStyle = 'rgba(8,13,20,0.62)'; g.beginPath(); g.roundRect(x - w / 2, y - 19, w, 38, 3); g.fill(); g.fillStyle = col; g.fillRect(x - w / 2, y - 19, 2.5, 38); this.text(big, x + 1, y - 6, 19, col, { w: 700 }); this.text(small, x + 1, y + 10, 12, 'rgba(225,234,241,0.86)', { sp: 0.4 }); }
  draw(s: HudState) {
    const g = this.g, W = this.w, H = this.h, t = s.t; g.clearRect(0, 0, W, H); g.lineCap = 'round'; g.lineJoin = 'round';
    // ---- the two lives: our twelve panes, their gate ----
    const sh = g.createLinearGradient(0, 0, 0, this.top + 92); sh.addColorStop(0, 'rgba(6,10,16,0.78)'); sh.addColorStop(1, 'rgba(6,10,16,0)'); g.fillStyle = sh; g.fillRect(0, 0, W, this.top + 92);
    const y = this.top + 30, bw = W / 2 - 58, pw = bw / 12, x0 = 44, sk = 4; const slab = (x: number, w: number, col: string) => { if (w < 0.6) return; g.fillStyle = col; g.beginPath(); g.moveTo(x + sk, y - 6); g.lineTo(x + w + sk, y - 6); g.lineTo(x + w, y + 7); g.lineTo(x, y + 7); g.fill(); };
    // our mark: a span on two cables. Theirs: a barred arch
    g.strokeStyle = '#c9eef2'; g.lineWidth = 2; g.beginPath(); g.moveTo(12, y + 7); g.lineTo(36, y + 7); g.moveTo(16, y + 11); g.lineTo(16, y - 9); g.moveTo(32, y + 11); g.lineTo(32, y - 9); g.moveTo(16, y - 8); g.quadraticCurveTo(24, y + 9, 32, y - 8); g.stroke();
    g.strokeStyle = '#ff8a70'; g.beginPath(); const gx = W - 34; g.moveTo(gx, y + 10); g.lineTo(gx, y - 2); g.arc(gx + 10, y - 1, 10, Math.PI, 0); g.lineTo(gx + 20, y + 10); g.moveTo(gx + 6.5, y + 10); g.lineTo(gx + 6.5, y - 9); g.moveTo(gx + 13.5, y + 10); g.lineTo(gx + 13.5, y - 9); g.moveTo(gx, y + 2); g.lineTo(gx + 20, y + 2); g.stroke();
    for (let i = 0; i < 12; i++) { const d = s.panes[i] ?? 0, px = x0 + i * pw, w = pw - 2.5; this.lost[i] += (d - this.lost[i]) * 0.12; slab(px, w, 'rgba(120,150,170,0.22)'); if (d < 1) slab(px, w * (d > 0 ? Math.max(0.3, 1 - d) : 1), d > 0.5 ? RED : d > 0 ? '#ffb27a' : '#bff0f3'); if (Math.abs(this.lost[i] - d) > 0.02) slab(px, w, `rgba(255,255,255,${Math.min(1, Math.abs(this.lost[i] - d) * 2)})`); }
    this.gateShown += (s.gate - this.gateShown) * 0.08; const gr = W - 44; slab(gr - bw - sk, bw, 'rgba(120,150,170,0.22)'); slab(gr - bw * this.gateShown - sk, bw * this.gateShown, '#ffffff'); slab(gr - bw * s.gate - sk, bw * s.gate, '#ff6a4a');
    this.text('OUR BRIDGE', x0, y + 19, 13, 'rgba(225,234,241,0.85)', { al: 'left', sp: 1.4 }); this.text('THEIR GATE', gr, y + 19, 13, 'rgba(225,234,241,0.85)', { al: 'right', sp: 1.4 });
    // ---- what is about to hit us: a ring that closes as it nears ----
    if (!s.stroke) for (const q of s.threats) { const p = this.at(q.p); if (p.back) continue; const k = Math.min(1, q.eta / 3.2), r = q.size + k * 26, pulse = q.eta < 1 ? 0.6 + 0.4 * Math.sin(t * 22) : 1; const x = Math.min(W - 24, Math.max(24, p.x)), yy = Math.min(H - 90, Math.max(this.top + 60, p.y)); this.arc(x, yy, r, -1.57, -1.57 + 6.283 * k, `rgba(255,96,64,${0.95 * pulse})`, 2.5); this.corners(x, yy, q.size, `rgba(255,150,120,${pulse})`, 2.2, Math.PI / 4); }
    // ---- the stroke ----
    const S = s.stroke; if (S && !this.had) this.strokeAt = t; this.had = !!S;
    if (S) { const k = ease((t - this.strokeAt) / 0.16), a = this.at(S.src.p); if (!S.to) this.corners(a.x, a.y, 34 + (1 - k) * 60, WHITE, 2.4); if (!S.to) this.plate(a.x + 46, a.y + 52, S.src.label.split('|')[0], S.src.label.split('|')[1] ?? '', '#bfe2ff');
      if (S.to) { const b = this.at(S.to.p); this.corners(b.x, b.y, 31, GOLD, 2.8); this.plate(b.x - 24, b.y + 56, S.to.label.split('|')[0], S.to.label.split('|')[1] ?? '', GOLD); }
      if (S.aim) { const m = S.aim, r = S.hot ? 17 : 21, col = S.hot ? RED : WHITE; this.arc(m.x, m.y, r, 0, 6.283, 'rgba(8,13,20,0.55)', 5); for (let i = 0; i < 4; i++) { const q = i * 1.5708 + 0.32; this.arc(m.x, m.y, r, q, q + 0.93, col, 2.6); } g.fillStyle = col; g.beginPath(); g.arc(m.x, m.y, 2.4, 0, 7); g.fill(); }
      // time left closes round the aim mark, where the eye already is; under the thumb only a soft pool of light
      const u = S.thumb, low = S.charge < 0.3, q = S.aim ?? u, rr = (S.aim ? 31 : 44) * k; const pool = g.createRadialGradient(u.x, u.y, 4, u.x, u.y, 40); pool.addColorStop(0, 'rgba(210,235,255,0.30)'); pool.addColorStop(1, 'rgba(210,235,255,0)'); g.fillStyle = pool; g.fillRect(u.x - 40, u.y - 40, 80, 80); this.arc(q.x, q.y, rr, 0, 6.283, 'rgba(8,13,20,0.45)', 6); this.arc(q.x, q.y, rr, -1.57, -1.57 + 6.283 * S.charge, low ? RED : '#d8efff', 4); }
    else if (s.refill < 0.995) { const w = 120; g.fillStyle = 'rgba(8,13,20,0.55)'; g.fillRect(W / 2 - 74, H - 58, 148, 34); this.text('POWER RETURNING', W / 2, H - 46, 13, 'rgba(226,242,255,0.95)', { sp: 1.4 }); g.fillStyle = 'rgba(8,13,20,0.55)'; g.fillRect(W / 2 - w / 2, H - 35, w, 6); g.fillStyle = '#d8efff'; g.fillRect(W / 2 - w / 2, H - 35, w * s.refill, 6); }
    if (s.hint && !S) { const p = this.at(s.hint.p), k = (t * 1.1) % 1; this.arc(p.x, p.y, 16 + k * 30, 0, 6.283, `rgba(255,255,255,${(1 - k) * 0.9})`, 3); this.arc(p.x, p.y, 15, 0, 6.283, 'rgba(255,255,255,0.95)', 2.5); this.text(s.hint.text, W / 2, H - 66, 28, WHITE, { w: 800, sp: 1 }); }
    // ---- one short line when something big lands ----
    if (s.call !== this.call) { this.call = s.call; this.callAt = t; } const ca = t - this.callAt; if (this.call && ca < 2 && !s.end) { const k = ease(ca / 0.18), o = Math.min(1, (2 - ca) * 3); g.globalAlpha = o; const [a, b] = this.call.split('|'); g.font = `800 46px ${FONT}`; const fitK = Math.min(1, (W - 36) / (g.measureText(a).width + a.length * 1.5)); this.text(a, W / 2, H * 0.80, (46 + (1 - k) * 20) * fitK, WHITE, { w: 800, sp: 1.5 }); if (b) g.font = `600 19px ${FONT}`; if (b) { const w = g.measureText(b).width + 22; g.fillStyle = 'rgba(8,13,20,0.6)'; g.fillRect(W / 2 - w / 2, H * 0.80 + 18, w, 25); } if (b) this.text(b, W / 2, H * 0.80 + 30, 19, WHITE, { w: 600, sp: 0.6 }); g.globalAlpha = 1; }
    if (s.tip) this.text(s.tip, W / 2, H - 66, 28, WHITE, { w: 800, sp: 1 });
    // ---- how it ended ----
    if (s.end) { const e = s.end, k = ease(e.k / 0.5); g.globalAlpha = k; const sh2 = g.createLinearGradient(0, H * 0.42, 0, H); sh2.addColorStop(0, 'rgba(6,10,16,0)'); sh2.addColorStop(0.4, 'rgba(6,10,16,0.82)'); sh2.addColorStop(1, 'rgba(6,10,16,0.92)'); g.fillStyle = sh2; g.fillRect(0, H * 0.42, W, H * 0.58); const y0 = H * 0.66 + (1 - k) * 30; this.text(e.won ? 'THE GATE IS OPEN' : 'THE BRIDGE IS GONE', W / 2, y0, 44, e.won ? GOLD : WHITE, { w: 800, sp: 1 }); e.lines.forEach((l, i) => this.text(l, W / 2, y0 + 38 + i * 24, 19, 'rgba(225,234,241,0.92)', { sp: 0.4 }));
      const by = H - 92; g.fillStyle = e.won ? GOLD : '#d8efff'; g.beginPath(); g.moveTo(W / 2 - 96, by - 26); g.lineTo(W / 2 + 104, by - 26); g.lineTo(W / 2 + 96, by + 26); g.lineTo(W / 2 - 104, by + 26); g.fill(); g.font = `800 28px ${FONT}`; g.fillStyle = '#0b0f15'; g.fillText('AGAIN', W / 2, by + 1); g.globalAlpha = 1; }
    void DIM;
  }
}
