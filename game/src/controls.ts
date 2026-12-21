import { settings } from './ui/settings';
// Touch first (the owner plays on an iPhone): left half of the screen = move stick, right half = look by dragging.
// Keyboard/mouse too: WASD/arrows move, Shift runs, drag to look, Q/E down/up when flying.
export class Controls {
  yaw = 0; pitch = 0; run = false;
  private keys = new Set<string>();
  private stick: { id: number; x0: number; y0: number; x: number; y: number } | null = null;
  private look: { id: number; x: number; y: number } | null = null;
  private ring = document.createElement('div'); private knob = document.createElement('div');
  constructor(el: HTMLElement) {
    // the move stick shows where the thumb landed (touch only)
    for (const [d, r] of [[this.ring, 64], [this.knob, 26]] as const) { Object.assign(d.style, { position: 'fixed', width: `${r * 2}px`, height: `${r * 2}px`, marginLeft: `${-r}px`, marginTop: `${-r}px`, borderRadius: '50%', border: '2px solid rgba(255,255,255,0.55)', background: 'rgba(20,30,40,0.18)', pointerEvents: 'none', display: 'none', zIndex: '4' }); document.body.appendChild(d); }
    addEventListener('keydown', (e) => { this.keys.add(e.code); this.run = e.shiftKey; });
    addEventListener('keyup', (e) => { this.keys.delete(e.code); this.run = e.shiftKey; });
    el.addEventListener('pointerdown', (e) => {
      try { el.setPointerCapture(e.pointerId); } catch { /* synthetic or already-ended pointer */ }
      if (e.pointerType === 'touch' && e.clientX < innerWidth / 2 && !this.stick) this.stick = { id: e.pointerId, x0: e.clientX, y0: e.clientY, x: e.clientX, y: e.clientY };
      else this.look = { id: e.pointerId, x: e.clientX, y: e.clientY };
    });
    el.addEventListener('pointermove', (e) => {
      if (this.stick?.id === e.pointerId) { this.stick.x = e.clientX; this.stick.y = e.clientY; }
      else if (this.look?.id === e.pointerId) {
        const st = settings(); const k = (e.pointerType === 'touch' ? 0.006 : 0.004) * st.lookSpeed;   // Settings > Controls
        this.yaw -= (e.clientX - this.look.x) * k; this.pitch = Math.max(-1.45, Math.min(1.45, this.pitch - (e.clientY - this.look.y) * k * (st.invertY ? -1 : 1)));
        this.look.x = e.clientX; this.look.y = e.clientY;
      }
    });
    const up = (e: PointerEvent) => { if (this.stick?.id === e.pointerId) this.stick = null; if (this.look?.id === e.pointerId) this.look = null; };
    el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up);
  }
  // metres this frame: x right, y forward, z up
  move(dt: number, speed: number) {
    let x = 0, y = 0, z = 0; const k = this.keys;
    if (k.has('KeyW') || k.has('ArrowUp')) y += 1; if (k.has('KeyS') || k.has('ArrowDown')) y -= 1;
    if (k.has('KeyD') || k.has('ArrowRight')) x += 1; if (k.has('KeyA') || k.has('ArrowLeft')) x -= 1;
    if (k.has('KeyE')) z += 1; if (k.has('KeyQ')) z -= 1;
    this.ring.style.display = this.knob.style.display = this.stick ? 'block' : 'none';
    if (this.stick) {
      const ox = this.stick.x - this.stick.x0, oy = this.stick.y - this.stick.y0, ol = Math.max(1, Math.hypot(ox, oy) / 60);
      Object.assign(this.ring.style, { left: `${this.stick.x0}px`, top: `${this.stick.y0}px` }); Object.assign(this.knob.style, { left: `${this.stick.x0 + ox / ol}px`, top: `${this.stick.y0 + oy / ol}px` });
      const dx = (this.stick.x - this.stick.x0) / 60, dy = (this.stick.y - this.stick.y0) / 60; const m = Math.min(1, Math.hypot(dx, dy));
      if (m > 0.08) { const a = Math.atan2(dx, -dy); x += Math.sin(a) * m; y += Math.cos(a) * m; this.run = m > 0.75; }
    }
    const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; }
    return { x: x * speed * dt, y: y * speed * dt, z: z * speed * dt };
  }
}
