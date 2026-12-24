import * as THREE from 'three';
import type { Ways } from './ways';
import { HOME } from '../next/town';
import { ARCH } from '../next/house';
import { WALL_X } from '../next/indoor';
import { wx } from './town';
/* What to do next, for whoever wants to know: one small gold mark over the place, with its name and how far it is. It never stops you
   from going elsewhere, and what you have already done by yourself is skipped. */
export interface Goal { day: number; name: string; at: () => THREE.Vector3; /** stands inside the house */ inside?: boolean; /** its name while you are still outside */ out?: string; when?: () => boolean; done: () => boolean }
export class Goals {
  private o = document.createElement('div'); private mark = document.createElement('i'); private word = document.createElement('span'); private p = new THREE.Vector3(); private via = new THREE.Vector3(); private k = 0; private was: Goal | null = null; private passed = new Set<Goal>(); /** another mark that this one must not cover */ beside: Goals | null = null; private at = { x: 0, y: 0, w: 0, on: false };
  /** the way there on foot, when a house stands between */ ways: Ways | null = null; private corner: { x: number; z: number; far: number } | null = null; private look = 0; private far = 0; private side = 0; /** where the mark leads on foot just now */ to: { x: number; z: number } | null = null;
  constructor(private list: Goal[], /** the way in and out of the house */ private door: () => THREE.Vector3) {
    const css = document.createElement('style'); css.textContent = '.goal{position:fixed;left:0;top:0;z-index:18;pointer-events:none;display:flex;flex-direction:column;align-items:center;gap:9px;opacity:0;will-change:transform}.goal i{width:13px;height:13px;background:#ffc84a;transform:rotate(45deg);box-shadow:0 0 0 1.5px rgba(0,0,0,.55),0 2px 8px rgba(0,0,0,.4)}.goal i.l,.goal i.r{background:none;box-shadow:none;border:solid #ffc84a;border-width:4px 4px 0 0;width:12px;height:12px;filter:drop-shadow(0 1px 3px rgba(0,0,0,.8))}.goal i.l{transform:rotate(-135deg)}.goal span{font:600 14px/1.2 system-ui,-apple-system,"Segoe UI",sans-serif;color:#fff;background:rgba(12,12,14,.5);border-radius:9px;padding:4px 9px;white-space:nowrap}'; document.head.append(css);
    this.o.className = 'goal'; this.o.append(this.mark, this.word); document.body.append(this.o);
  }
  /** the first one of today that is still open */
  now(day: number) { for (const g of this.list) { if (g.day !== day || this.passed.has(g)) continue; if (g.when && !g.when()) continue; if (g.done()) { this.passed.add(g); continue; } return g; } return null; }
  update(dt: number, cam: THREE.PerspectiveCamera, you: THREE.Vector3, room: boolean, day: number, show: boolean) {
    const g = show ? this.now(day) : null; if (g !== this.was) { this.was = g; this.k = Math.min(this.k, 0); }
    let on = !!g; this.to = null; if (g) {
      const away = !g.inside === room, name = away && g.inside && g.out || g.name; let a = away ? this.door() : g.at(); this.to = { x: a.x, z: a.z }; let d = Math.hypot(a.x - you.x, a.z - you.z); const open = this.ways && !room && a.x < wx(400) && you.x < wx(400); if (this.look <= 0 || !open) { this.look = 0.3; this.corner = open ? this.ways!.next(you, a.x, a.z) : null; } this.look -= dt; if (this.corner) { d = this.corner.far; a = this.via.set(this.corner.x, you.y + 2.1, this.corner.z); } const wall = HOME.x + WALL_X; if (room && (you.x < wall) !== (a.x < wall)) { /* from room to room: the doorway between them */ const z = HOME.z + ARCH.z; d = Math.hypot(wall - you.x, z - you.z) + Math.hypot(a.x - wall, a.z - z); a = this.via.set(wall, you.y + 1.6, z); } const p = this.p.copy(a).applyMatrix4(cam.matrixWorldInverse), W = innerWidth, H = innerHeight, tan = Math.tan(cam.fov * Math.PI / 360), back = p.z > -0.1, z = Math.max(0.1, Math.abs(p.z)); let x = (p.x / (z * tan * cam.aspect) * 0.5 + 0.5) * W, y = (0.5 - p.y / (z * tan) * 0.5) * H;
      if (back) { x = p.x < 0 ? 0 : W; y = H * 0.42; } const half = Math.max(46, this.word.offsetWidth / 2 + 12); { /* out of the picture: an arrow that says which way to turn */ const e = x < 4 ? -1 : x > W - 4 ? 1 : 0; if (e !== this.side) { this.side = e; this.mark.className = e < 0 ? 'l' : e > 0 ? 'r' : ''; } } x = Math.max(half, Math.min(W - half, x)); y = Math.max(H < 500 ? 124 : 150, Math.min(H * 0.56, y)); on = d > (g.inside && room ? 1.4 : 3);
      const b = this.beside?.at; if (b?.on && Math.abs(b.x - x) < (b.w + this.word.offsetWidth) / 2 + 8 && Math.abs(b.y - y) < 54) y = b.y + 54; { /* never on your own back */ const h = this.p.set(you.x, you.y + 1.85, you.z).project(cam), hx = (h.x * 0.5 + 0.5) * W, hy = (0.5 - h.y * 0.5) * H; if (!(b?.on && b.y > hy - 110 && b.y < hy) && h.z < 1 && Math.abs(hx - x) < this.word.offsetWidth / 2 + 34 && y > hy - 46) y = Math.max(96, hy - 56); } this.at.x = x; this.at.y = y; this.at.w = this.word.offsetWidth;
      /* the number runs, it does not jump */ if (this.k <= 0.02 || Math.abs(d - this.far) > 90) this.far = d; this.far += Math.sign(d - this.far) * Math.min(Math.abs(d - this.far), dt * 14); const s = d > 6 ? `${name} \u00b7 ${Math.round(this.far)} m` : name; if (this.word.textContent !== s) this.word.textContent = s; this.o.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px) translate(-50%,-6px)`;
    }
    this.at.on = on; this.k += ((on ? 1 : 0) - this.k) * Math.min(1, dt * 4); const v = this.k.toFixed(2); if (this.o.style.opacity !== v) this.o.style.opacity = v;
  }
}
