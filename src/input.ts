// Touch and keyboard. One thumb moves the Walker (a floating stick wherever the thumb lands on the left two-thirds);
// a drag elsewhere turns the camera; three power buttons sit under the right thumb. Keyboard: WASD/arrows, Shift to
// walk, Space or F = Freeze, E = Echo, R = Rewind (hold), mouse drag to look.
export type Power = 'freeze' | 'echo' | 'rewind';
export class Input {
  move = { x: 0, y: 0 };            // -1..1, y forward
  look = 0;                          // accumulated camera yaw drag (radians) since last read
  lookPitch = 0;
  lockLook = false;               // a drag that grabbed something in the world does not turn the camera
  taps: { x: number; y: number }[] = [];
  tapDown?: (x: number, y: number) => boolean;
  grabTest?: (x: number, y: number) => boolean;
  drags: { x0: number; y0: number; x: number; y: number; done: boolean }[] = [];
  enabled = { move: true, freeze: true, echo: true, rewind: true };
  onPower?: (p: Power, down: boolean) => void;
  private stick: { id: number; x0: number; y0: number } | null = null;
  private lookT: { id: number; x: number; y: number; x0: number; y0: number; t0: number; drag: { x0: number; y0: number; x: number; y: number; done: boolean } } | null = null;
  private keys = new Set<string>();
  readonly el: HTMLElement;
  private knob: HTMLElement; private base: HTMLElement;
  readonly btn: Record<Power, HTMLElement> = {} as Record<Power, HTMLElement>;

  constructor() {
    const root = document.createElement('div'); root.id = 'ctl'; document.body.appendChild(root); this.el = root;
    root.innerHTML = `
      <div id="stick"><div id="knob"></div></div>
      <div id="pw">
        <button id="b-echo" aria-label="Echo: see what is about to happen"><svg viewBox="0 0 48 48"><circle cx="24" cy="24" r="7"/><path d="M4 24c6-10 13-15 20-15s14 5 20 15c-6 10-13 15-20 15S10 34 4 24z"/></svg><i>ECHO</i></button>
        <button id="b-freeze" aria-label="Freeze time"><svg viewBox="0 0 48 48"><path d="M24 4v40M6.7 14l34.6 20M6.7 34l34.6-20M18 6l6 5 6-5M18 42l6-5 6 5"/></svg><i>FREEZE</i><b class="ring"></b></button>
        <button id="b-rewind" aria-label="Rewind time"><svg viewBox="0 0 48 48"><path d="M10 24a14 14 0 1 0 4-10"/><path d="M8 8v8h8"/></svg><i>REWIND</i><span class="pips"></span></button>
      </div>`;
    this.base = root.querySelector('#stick')!; this.knob = root.querySelector('#knob')!;
    for (const p of ['freeze', 'echo', 'rewind'] as Power[]) {
      const b = root.querySelector('#b-' + p) as HTMLElement; this.btn[p] = b;
      b.addEventListener('pointerdown', (e) => { e.stopPropagation(); e.preventDefault(); if (!this.enabled[p] || b.classList.contains('off')) return; b.classList.add('down'); this.onPower?.(p, true); });
      const up = (e: Event) => { e.stopPropagation(); if (!b.classList.contains('down')) return; b.classList.remove('down'); this.onPower?.(p, false); };
      b.addEventListener('pointerup', up); b.addEventListener('pointercancel', up); b.addEventListener('pointerleave', up);
    }
    const cv = document.getElementById('game')!;
    cv.addEventListener('pointerdown', (e) => this.down(e));
    addEventListener('pointermove', (e) => this.moveP(e));
    addEventListener('pointerup', (e) => this.up(e)); addEventListener('pointercancel', (e) => this.up(e));
    addEventListener('keydown', (e) => {
      if (e.repeat) return; this.keys.add(e.code);
      const p: Power | null = e.code === 'Space' || e.code === 'KeyF' ? 'freeze' : e.code === 'KeyE' ? 'echo' : e.code === 'KeyR' ? 'rewind' : null;
      if (p && this.enabled[p] && !this.btn[p].classList.contains('off')) { this.btn[p].classList.add('down'); this.onPower?.(p, true); }
    });
    addEventListener('keyup', (e) => {
      this.keys.delete(e.code);
      const p: Power | null = e.code === 'Space' || e.code === 'KeyF' ? 'freeze' : e.code === 'KeyE' ? 'echo' : e.code === 'KeyR' ? 'rewind' : null;
      if (p && this.btn[p].classList.contains('down')) { this.btn[p].classList.remove('down'); this.onPower?.(p, false); }
    });
  }
  private down(e: PointerEvent) {
    // a touch on a stone in frozen time acts at once (no lift timing, no drag needed)
    if (this.tapDown?.(e.clientX, e.clientY)) return;
    // a finger that lands on something grabbable (a stone in frozen time) is a drag, even on the stick side
    const left = e.clientX < innerWidth * 0.62 && e.pointerType !== 'mouse' && !this.grabTest?.(e.clientX, e.clientY);
    if (left && !this.stick && this.enabled.move) {
      this.stick = { id: e.pointerId, x0: e.clientX, y0: e.clientY };
      this.base.style.cssText = `left:${e.clientX}px;top:${e.clientY}px;opacity:1`; this.knob.style.transform = '';
    } else if (!this.lookT) {
      const drag = { x0: e.clientX, y0: e.clientY, x: e.clientX, y: e.clientY, done: false };
      this.lookT = { id: e.pointerId, x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, t0: performance.now(), drag };
      this.drags.push(drag);
    }
  }
  private moveP(e: PointerEvent) {
    if (this.stick && e.pointerId === this.stick.id) {
      let dx = e.clientX - this.stick.x0, dy = e.clientY - this.stick.y0; const R = 56, d = Math.hypot(dx, dy);
      if (d > R) { dx *= R / d; dy *= R / d; }
      this.move.x = dx / R; this.move.y = -dy / R; this.knob.style.transform = `translate(${dx}px,${dy}px)`;
    } else if (this.lookT && e.pointerId === this.lookT.id) {
      if (!this.lockLook) { this.look += (e.clientX - this.lookT.x) * 0.006; this.lookPitch += (e.clientY - this.lookT.y) * 0.004; }
      this.lookT.x = e.clientX; this.lookT.y = e.clientY; this.lookT.drag.x = e.clientX; this.lookT.drag.y = e.clientY;
    }
  }
  private up(e: PointerEvent) {
    if (this.stick && e.pointerId === this.stick.id) { this.stick = null; this.move.x = this.move.y = 0; this.base.style.opacity = '0'; }
    else if (this.lookT && e.pointerId === this.lookT.id) {
      const t = this.lookT; t.drag.done = true;
      if (Math.hypot(e.clientX - t.x0, e.clientY - t.y0) < 12 && performance.now() - t.t0 < 350) this.taps.push({ x: e.clientX, y: e.clientY });
      this.lookT = null; this.lockLook = false;
    }
  }
  /** Keyboard movement merged with the stick. */
  read() {
    let x = this.move.x, y = this.move.y;
    const k = this.keys;
    if (k.has('KeyW') || k.has('ArrowUp')) y = 1; if (k.has('KeyS') || k.has('ArrowDown')) y = -1;
    if (k.has('KeyA') || k.has('ArrowLeft')) x = -1; if (k.has('KeyD') || k.has('ArrowRight')) x = 1;
    if ((x || y) && (k.has('ShiftLeft') || k.has('ShiftRight'))) { x *= 0.4; y *= 0.4; }
    if (!this.enabled.move) { x = 0; y = 0; }
    return { x, y };
  }
  /** Is a drag in progress on the look side (used to turn frozen boulders)? */
  activeDrag() { return this.lookT ? this.lookT.drag : null; }
  show(on: boolean) { this.el.style.display = on ? '' : 'none'; }
  setPower(p: Power, visible: boolean, usable = true) { this.btn[p].style.display = visible ? '' : 'none'; this.btn[p].classList.toggle('off', !usable); }
  hud(energy: number, turns: number, freezeOn: boolean) {
    (this.btn.freeze.querySelector('.ring') as HTMLElement).style.setProperty('--e', String(energy));
    this.btn.freeze.classList.toggle('live', freezeOn);
    const pips = this.btn.rewind.querySelector('.pips') as HTMLElement;
    const want = '●'.repeat(Math.max(0, turns)) + '○'.repeat(Math.max(0, 3 - turns));
    if (pips.textContent !== want) pips.textContent = want;
    this.btn.rewind.classList.toggle('off', turns <= 0);
  }
}
