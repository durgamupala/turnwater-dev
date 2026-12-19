// Touch first (the owner plays on an iPhone): left half of the screen = move stick, right half = look by dragging.
// Keyboard/mouse too: WASD/arrows move, Shift runs, drag to look, Q/E down/up when flying.
export class Controls {
  yaw = 0; pitch = 0; run = false;
  private keys = new Set<string>();
  private stick: { id: number; x0: number; y0: number; x: number; y: number } | null = null;
  private look: { id: number; x: number; y: number } | null = null;
  constructor(el: HTMLElement) {
    addEventListener('keydown', (e) => { this.keys.add(e.code); this.run = e.shiftKey; });
    addEventListener('keyup', (e) => { this.keys.delete(e.code); this.run = e.shiftKey; });
    el.addEventListener('pointerdown', (e) => {
      el.setPointerCapture(e.pointerId);
      if (e.pointerType === 'touch' && e.clientX < innerWidth / 2 && !this.stick) this.stick = { id: e.pointerId, x0: e.clientX, y0: e.clientY, x: e.clientX, y: e.clientY };
      else this.look = { id: e.pointerId, x: e.clientX, y: e.clientY };
    });
    el.addEventListener('pointermove', (e) => {
      if (this.stick?.id === e.pointerId) { this.stick.x = e.clientX; this.stick.y = e.clientY; }
      else if (this.look?.id === e.pointerId) {
        const k = e.pointerType === 'touch' ? 0.006 : 0.004;
        this.yaw -= (e.clientX - this.look.x) * k; this.pitch = Math.max(-1.45, Math.min(1.45, this.pitch - (e.clientY - this.look.y) * k));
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
    if (this.stick) {
      const dx = (this.stick.x - this.stick.x0) / 60, dy = (this.stick.y - this.stick.y0) / 60; const m = Math.min(1, Math.hypot(dx, dy));
      if (m > 0.08) { const a = Math.atan2(dx, -dy); x += Math.sin(a) * m; y += Math.cos(a) * m; this.run = m > 0.95; }
    }
    const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; }
    return { x: x * speed * dt, y: y * speed * dt, z: z * speed * dt };
  }
}
