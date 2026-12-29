import * as THREE from 'three';
import type { Game } from '../../game';
import { clamp, wrap } from './stage';
/* Help for somebody who does not find the way: after a few seconds without getting nearer a small mark stands over the place, or at the edge of the picture on its side, and the view turns there by itself when the right thumb leaves it alone.
   And a row of dots for "one of three". Nothing to read in either. */
const CSS = `.wy8{position:fixed;z-index:24;left:0;top:0;width:46px;height:46px;margin:-23px 0 0 -23px;pointer-events:none;opacity:0;transition:opacity .3s;filter:drop-shadow(0 1px 4px rgba(0,0,0,.75))}.wy8.on{opacity:1}.wy8 svg{width:46px;height:46px;display:block}
.dt8{position:fixed;z-index:24;left:0;right:0;top:calc(env(safe-area-inset-top) + 62px);display:flex;justify-content:center;gap:12px;pointer-events:none}.dt8 i{width:15px;height:15px;border-radius:50%;border:2px solid #f2f6f8;box-shadow:0 0 5px rgba(0,0,0,.6);transition:background .2s,transform .3s}.dt8 i.on{background:#f2f6f8;transform:scale(1.25)}`;
let styled = false; const style = () => { if (styled) return; styled = true; const e = document.createElement('style'); e.textContent = CSS; document.head.append(e); };
const p = new THREE.Vector3(), q = new THREE.Vector3();
export class Way {
  private el = document.createElement('div'); private key = ''; private t = 0; private best = 1e9; private was = ''; private dots: HTMLElement | null = null;
  constructor(readonly g: Game) { style(); this.el.className = 'wy8'; this.el.setAttribute('aria-hidden', 'true'); this.el.innerHTML = '<svg viewBox="0 0 46 46"><path d="M10 15l13 14 13-14" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg>'; document.body.append(this.el); }
  private css(v: string) { if (v !== this.was) this.el.style.transform = this.was = v; }
  /** `to`: what he should reach now, or null. `after`: s without getting nearer before the mark shows */
  step(dt: number, key: string, to: { x: number; y: number; z: number } | null, after = 5) {
    const g = this.g, y = g.you.pos; if (!to || g.still || g.dark > 0.3) { this.el.classList.remove('on'); if (!to) this.key = ''; return; }
    const d = Math.hypot(to.x - y.x, to.z - y.z); if (key !== this.key) { this.key = key; this.t = 0; this.best = d; } if (d < this.best - 0.8) { this.best = d; this.t = Math.min(this.t, after - 1.5); } this.t += dt; const on = this.t > after; this.el.classList.toggle('on', on); if (!on) return;
    const w = wrap(Math.atan2(to.x - y.x, to.z - y.z) - g.eye.yaw); if (d > 1 && g.thumbs.idle > 1 && Math.abs(w) > 0.25) this.turn(dt, to, 2);
    const W = innerWidth, H = innerHeight; g.cam.updateMatrixWorld(); q.set(to.x, to.y + 0.75, to.z); p.copy(q).applyMatrix4(g.cam.matrixWorldInverse); const front = p.z < -0.2; q.project(g.cam); let x = (q.x * 0.5 + 0.5) * W, h = (0.5 - q.y * 0.5) * H, turn = 0; const m = 34;
    if (!front || x < m || x > W - m) { const right = p.x > 0; x = right ? W - m : m; h = H * 0.42; turn = right ? -90 : 90; } else h = clamp(h, 110, H * 0.62); const b = Math.sin(this.t * 5) * 5; this.css(`translate(${(x + (turn ? Math.sign(-turn) * b : 0)).toFixed(1)}px,${(h + (turn ? 0 : b)).toFixed(1)}px) rotate(${turn}deg)`);
  }
  /** a mark that stands over something now, whatever else */ over(at: { x: number; y: number; z: number } | null, t = 0) { this.el.classList.toggle('on', !!at); if (!at) return; this.g.cam.updateMatrixWorld(); q.set(at.x, at.y, at.z).project(this.g.cam); this.css(`translate(${((q.x * 0.5 + 0.5) * innerWidth).toFixed(1)}px,${((0.5 - q.y * 0.5) * innerHeight - 40 + Math.sin(t * 5) * 5).toFixed(1)}px) scale(1.25)`); }
  /** the view goes there, softly; the way up and down comes back level */
  turn(dt: number, to: { x: number; z: number }, rate = 3, pitch = -0.05) { const g = this.g, y = g.you.pos, w = wrap(Math.atan2(to.x - y.x, to.z - y.z) - g.eye.yaw); g.eye.yaw += clamp(w * 3, -rate, rate) * dt; this.level(dt, pitch); return Math.abs(w); }
  /** after a flick the view does not stay in the sky */ level(dt: number, pitch = -0.05) { const e = this.g.eye; e.pitch += (pitch - e.pitch) * Math.min(1, dt * 3); }
  /** n of m, as dots; m = 0 takes them away */ count(n: number, m: number) { if (!m) { this.dots?.remove(); this.dots = null; return; } if (!this.dots) { this.dots = document.createElement('div'); this.dots.className = 'dt8'; for (let i = 0; i < m; i++) this.dots.append(document.createElement('i')); document.body.append(this.dots); } Array.from(this.dots.children).forEach((c, i) => c.classList.toggle('on', i < n)); }
  free() { this.el.remove(); this.count(0, 0); }
}
