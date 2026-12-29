/* Two thumbs: the left half of the screen walks (a stick appears where you touch, its edge runs), the right half looks.
   Buttons laid over the page keep their own touches. Keys and a mouse do the same for testing. */
import { settings } from '../ui/settings';
export class Stick {
  /** where you push, screen up = +y, length 0..1 */ x = 0; y = 0; run = false; /** seconds since you last turned the view yourself */ idle = 9; moved = false; looked = false;
  private lx = 0; private ly = 0; private walk: { id: number; x: number; y: number } | null = null; private look: { id: number; x: number; y: number; far: number; t: number } | null = null; private keys = new Set<string>(); private base: HTMLDivElement; private knob: HTMLDivElement; on = true; /** a short tap that turned nothing */ onTap: ((x: number, y: number) => void) | null = null;
  static R = 58;
  constructor(public el: HTMLElement) {
    const css = document.createElement('style'); css.textContent = `.stk{position:fixed;left:0;top:0;width:${Stick.R * 2}px;height:${Stick.R * 2}px;margin:-${Stick.R}px 0 0 -${Stick.R}px;border-radius:50%;border:1.5px solid rgba(255,250,238,.42);background:radial-gradient(circle,rgba(12,14,18,.10) 40%,rgba(12,14,18,.30));opacity:0;transition:opacity .18s;pointer-events:none;z-index:20}.stk i{position:absolute;left:50%;top:50%;width:52px;height:52px;margin:-26px 0 0 -26px;border-radius:50%;background:rgba(255,250,238,.80);box-shadow:0 2px 10px rgba(0,0,0,.35)}.stk.r{border-color:#ffcf77}.stk.r i{background:#ffdf9f}`; document.head.append(css);
    this.base = document.createElement('div'); this.base.className = 'stk'; this.knob = document.createElement('i') as unknown as HTMLDivElement; this.base.append(this.knob); document.body.append(this.base);
    /* a thumb that starts at the very edge would turn the browser's page instead of him */ el.addEventListener('touchstart', (e) => { if (this.on && e.cancelable) e.preventDefault(); }, { passive: false });
    el.addEventListener('pointerdown', (e) => { if (!this.on) return; e.preventDefault(); try { el.setPointerCapture(e.pointerId); } catch { /* a scripted touch */ } if (e.pointerType !== 'mouse' && !this.walk && e.clientX < innerWidth * 0.5) { const m = Stick.R * 0.7, x = Math.max(m, e.clientX), y = Math.min(innerHeight - m, e.clientY); this.walk = { id: e.pointerId, x, y }; this.base.style.transform = `translate(${x}px,${y}px)`; this.base.style.opacity = '1'; this.push(e.clientX, e.clientY); } else if (!this.look) this.look = { id: e.pointerId, x: e.clientX, y: e.clientY, far: 0, t: performance.now() }; });
    el.addEventListener('pointermove', (e) => { if (this.walk?.id === e.pointerId) this.push(e.clientX, e.clientY); else if (this.look?.id === e.pointerId) { const l = this.look, dx = e.clientX - l.x, dy = e.clientY - l.y; l.x = e.clientX; l.y = e.clientY; l.far += Math.hypot(dx, dy); if (l.far > 5) { this.lx += dx; this.ly += dy; this.idle = 0; this.looked = true; } } });
    const up = (e: PointerEvent) => { if (this.walk?.id === e.pointerId) { this.walk = null; this.x = this.y = 0; this.run = false; this.base.style.opacity = '0'; this.base.classList.remove('r'); } if (this.look?.id === e.pointerId) { const l = this.look; this.look = null; if (e.type === 'pointerup' && l.far < 8 && performance.now() - l.t < 350) this.onTap?.(e.clientX, e.clientY); } };
    el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up); el.addEventListener('lostpointercapture', up);
    addEventListener('keydown', (e) => this.keys.add(e.code)); addEventListener('keyup', (e) => this.keys.delete(e.code)); addEventListener('blur', () => this.free());
  }
  /** let go of everything: a scene takes over, the window lost the finger */
  free() { this.keys.clear(); this.walk = this.look = null; this.x = this.y = this.lx = this.ly = 0; this.run = false; this.base.style.opacity = '0'; }
  /** a thumb is on the walking side */ get walking() { return !!this.walk; }
  /** the thumb that looks is down and has moved */ get looking() { return !!this.look && this.look.far > 5; }
  private push(x: number, y: number) { const w = this.walk!; let dx = x - w.x, dy = y - w.y; const R = Stick.R - 12, L = Math.hypot(dx, dy), k = Math.min(1, L / R); if (L > R * 1.7) { /* the stick follows a thumb that wanders off */ const f = (L - R * 1.7) / L; w.x += dx * f; w.y += dy * f; this.base.style.transform = `translate(${w.x}px,${w.y}px)`; } if (L > 1e-3) { dx /= L; dy /= L; } this.knob.style.transform = `translate(${dx * k * R}px,${dy * k * R}px)`; const q = k < 0.14 ? 0 : (k - 0.14) / 0.86; this.x = dx * q; this.y = -dy * q; this.run = L > R * 1.12; this.base.classList.toggle('r', this.run); if (q > 0) this.moved = true; }
  /** one step: what the thumbs ask for since the last one; look comes back in screen pixels */
  read(dt: number): { x: number; y: number; run: boolean; lx: number; ly: number } {
    this.idle += dt; const k = (a: string, b: string) => Number(this.keys.has(a) || this.keys.has(b)); let x = this.x, y = this.y, run = this.run; const kx = k('KeyD', 'ArrowRight') - k('KeyA', 'ArrowLeft'), ky = k('KeyW', 'ArrowUp') - k('KeyS', 'ArrowDown'); if (kx || ky) { const L = Math.hypot(kx, ky), g = this.keys.has('AltLeft') ? 0.4 : 0.9; x = kx / L * g; y = ky / L * g; run = this.keys.has('ShiftLeft'); this.moved = true; }
    const { lookSpeed: v, invertY } = settings(), o = { x, y, run, lx: this.lx * v, ly: this.ly * v * (invertY ? -1 : 1) }; this.lx = this.ly = 0; return this.on ? o : { x: 0, y: 0, run: false, lx: 0, ly: 0 };
  }
}
