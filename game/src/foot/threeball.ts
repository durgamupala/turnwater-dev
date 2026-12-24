import * as THREE from 'three';
import { airOn } from '../next/cine';
import type { Clip } from '../next/crowd';
import type { Folk } from './folk';
import type { Hands, Mark, Thing } from './hands';
import { wx, wz, Y } from './town';
/* Three-ball, the brothers' game. They throw, you stop; what you send, they try to catch. A ball that gets past them is yours, a ball
   that hits you is theirs. A brother who has just thrown or caught has his hands full for a moment: two balls sent quickly one after
   the other are the way past him. Nobody has to read that; Corin says it. */
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
interface Bro { name: string; id: number; x: number; y: number; z: number; yaw: number; has: number; /** hands full for this long */ busy: number; clip: Clip; ct: number; mark: Mark; aim: number }
const LINES = { hello: ['Tam: \u201cCatch!\u201d'], first: ['Tam: \u201cTwo hands, two balls.\u201d', 'Corin: \u201cAnd three?\u201d', 'Tam: \u201cThen you drop one, clever.\u201d'], past: ['Corin: \u201cThrough you, Tam!\u201d', 'Tam: \u201cI wasn\u2019t ready!\u201d', 'Corin: \u201cBoth at once. Clever.\u201d'], hit: ['Tam: \u201cThat\u2019s one for us!\u201d', 'Corin: \u201cUse the other hand!\u201d', 'Tam: \u201cToo slow!\u201d'], win: ['Tam: \u201cAgain! Faster this time.\u201d'], lose: ['Corin: \u201cAgain? We\u2019ll go easy.\u201d Tam: \u201cWe won\u2019t.\u201d'] };
export class ThreeBall {
  on = false; you = 0; them = 0; round = 0; bros: Bro[] = []; best = 0; stops = 0; private t = 0; private next = 0; private told = 0; private sayAt = 0; private balls = 0; private mat: THREE.MeshStandardMaterial; private geo: THREE.BufferGeometry; private away = 0; private toss: Thing | null = null; private board: HTMLDivElement; private shown = ''; say: (t: string, s: number) => void = () => { /* page */ }; private idle = 2; private lineN: Record<string, number> = {}; private rest = 0;
  constructor(public hands: Hands, public folk: Folk) {
    this.mat = new THREE.MeshStandardMaterial({ color: 0x5e3a22, roughness: 0.62 }); this.geo = new THREE.IcosahedronGeometry(0.115, 3); { const p = this.geo.getAttribute('position'), c = new Float32Array(p.count * 3); for (let i = 0; i < p.count; i++) { const v = V(p.getX(i), p.getY(i), p.getZ(i)).normalize(), seam = Math.min(Math.abs(v.x), Math.abs(v.y), Math.abs(v.z)) < 0.05 ? 0.35 : 1; c.set([seam, seam, seam], i * 3); } this.geo.setAttribute('color', new THREE.BufferAttribute(c, 3)); this.mat.vertexColors = true; }
    const css = document.createElement('style'); css.textContent = `.tb{position:fixed;left:50%;top:calc(env(safe-area-inset-top) + 14px);transform:translate(-50%,-14px);display:flex;gap:14px;align-items:center;color:#fff;font:600 19px/1 BC,system-ui,sans-serif;text-shadow:0 1px 6px rgba(0,0,0,.75);opacity:0;transition:opacity .3s,transform .3s;pointer-events:none;z-index:19}.tb.on{opacity:1;transform:translate(-50%,0)}.tb b{font-weight:800;font-size:34px;font-variant-numeric:tabular-nums}.tb i{width:1px;height:26px;background:rgba(255,255,255,.4)}.tb span{display:flex;gap:9px;align-items:center}.tb .up{animation:tbp .4s}@keyframes tbp{40%{transform:scale(1.5);color:#ffcf77}}`; document.head.append(css); this.board = document.createElement('div'); this.board.className = 'tb'; document.body.append(this.board);
  }
  load() {
    const make = (name: string, s: number, w: number, up: number, coat: number, gear: number): Bro => { const id = this.folk.crowd.add('civilian', { coat, gear }), b: Bro = { name, id, x: wx(s), y: Y + up, z: wz(w), yaw: -Math.PI / 2, has: 1, busy: 0, clip: 'Stand', ct: 0, aim: 0, mark: { p: V(wx(s), Y + up + 1.25, wz(w)), r: 0.75, hit: (t) => this.reached(b, t) } }; return b; };
    this.bros = [make('Tam', 50.6, -1.5, 0.71, 0x6d6a4a, 0x8b7355), make('Corin', 50.0, 1.7, 0, 0x4d5a66, 0x9a8a6c)]; airOn(this.hands.root); for (const b of this.bros) this.hands.solids.bodies.push({ x: b.x, z: b.z, r: 0.35 });
    this.hands.onStop = (_t, late) => { if (!this.on) return; this.stops++; if (this.told < 3 && this.stops > this.told) this.speak('first'); else if (late) this.pop('In the last moment. It will fly faster.', 1.6); }; this.hands.onHurt = () => { if (this.on) { this.them++; this.speak('hit'); this.check(); } this.hands.hero.play('hurt', 1.4); }; this.hands.onLand = () => { /* it lies there until they fetch it */ };
  }
  private speak(k: keyof typeof LINES) { const L = LINES[k], n = this.lineN[k] ?? 0; this.lineN[k] = n + 1; if (k === 'first') this.told++; this.say(L[n % L.length], 2.6); this.sayAt = this.t; }
  private pop(s: string, d: number) { if (this.t - this.sayAt > 2.6 && !this.lineN.late) { this.lineN.late = 1; this.say(s, d + 1); this.sayAt = this.t; } }
  /** a ball you sent is at his hands: does he hold it? */
  private reached(b: Bro, t: Thing): boolean {
    if (t.t < 0.05) return false; const quick = t.v.length() > 30; if (b.busy <= 0 && !(quick && Math.random() < 0.35)) { this.hands.drop(t); this.balls--; b.has++; b.busy = Math.max(0.4, 0.85 - this.round * 0.09); b.clip = 'Wave'; b.ct = 0.35; this.hands.sound('knock', 0.6); return true; }
    if (!t.hitYou) { t.hitYou = true; if (this.on) { this.you++; this.best = Math.max(this.best, this.you); this.speak('past'); } b.clip = 'Reel'; b.ct = 0; b.busy = 0.9; this.hands.sound('knock'); t.v.multiplyScalar(0.5); t.v.y = 3; this.check(); } return false;
  }
  private check() { if (this.you >= 5 || this.them >= 5) { const won = this.you >= 5; this.speak(won ? 'win' : 'lose'); if (won) this.round++; else this.round = Math.max(0, this.round - 1); this.hands.thick = Math.max(0.2, 1 - this.round * 0.16); this.rest = 4; this.over = true; } }
  private over = false;
  private throw(b: Bro, at: THREE.Vector3, sp: number, by: number, v?: THREE.Vector3): Thing { const o = new THREE.Mesh(this.geo, this.mat); o.castShadow = true; const p = V(b.x, b.y + 1.62, b.z), d = at.clone().sub(p), T = d.length() / sp, vel = d.multiplyScalar(1 / T); if (v) vel.addScaledVector(v, 0.6); vel.y += 9.8 * T / 2; b.has--; this.balls++; b.busy = Math.max(b.busy, 0.75); return this.hands.add(o, p, vel, 0.115, by); }
  update(dt: number) {
    if (!this.bros.length) return; this.t += dt; const you = this.hands.hero.pos, d = Math.hypot(you.x - (this.bros[0].x + this.bros[1].x) / 2, you.z - (this.bros[0].z + this.bros[1].z) / 2);
    if (!this.on && d < 13 && d > 3 && this.away <= 0) { this.on = true; this.you = this.them = 0; this.next = 1.1; this.rest = 0; this.over = false; if (this.toss) { this.hands.drop(this.toss); this.toss = null; this.balls--; } for (const b of this.bros) b.has = 0; this.bros[0].has = 2; this.bros[1].has = 1; this.speak('hello'); } else if (this.on && d > 19) { this.on = false; this.away = 1.5; }
    this.away -= dt; const inPlay = this.hands.things.filter((t) => t.state === 'fly' && t.by > 0 && !t.hitYou).length;
    if (this.on) {
      if (this.rest > 0) { this.rest -= dt; if (this.rest <= 0 && this.over) { this.over = false; this.you = this.them = 0; this.next = 0.8; } }
      else { this.next -= dt; const n = Math.min(this.stops, 12) + this.round * 6, many = n < 3 ? 1 : n < 9 ? 2 : 3; if (this.next <= 0 && inPlay < many) { const f = this.bros.filter((b) => b.has > 0 && b.busy <= 0); if (f.length) { const b = f[Math.floor(Math.random() * f.length)]; b.aim = 0.42; b.busy = 0.42; b.clip = 'Wave'; b.ct = 0; this.next = Math.max(Math.max(0.42, 0.75 - this.round * 0.06), 2.0 - n * 0.09) * (0.8 + Math.random() * 0.4); } } }
    } else { /* on their own they throw one to and fro */ this.idle -= dt; if (this.idle <= 0 && !this.toss) { const b = this.bros.find((x) => x.has > 0); if (b) { const o = this.bros.find((x) => x !== b)!; b.clip = 'Wave'; b.ct = 0.3; this.toss = this.throw(b, V(o.x, o.y + 1.3, o.z), 5.5, 1); this.toss.hitYou = true; } } if (this.toss) { const o = this.bros.find((x) => this.toss!.p.distanceTo(x.mark.p) < 0.8 && this.toss!.t > 0.35); if (o || this.toss.t > 3) { this.hands.drop(this.toss); this.balls--; (o ?? this.bros[0]).has++; if (o) { o.clip = 'Wave'; o.ct = 0.4; } this.toss = null; this.idle = 1.2 + Math.random(); } } }
    for (const b of this.bros) {
      b.busy -= dt; b.ct += dt; if (b.aim > 0) { b.aim -= dt; if (b.aim <= 0 && this.on && b.has > 0) { const n = this.stops + this.round * 6, h = this.hands.hero; this.throw(b, V(you.x, you.y + 1.25, you.z), Math.min(20 + this.round * 1.8, 11 + n * 0.45), 1, V(h.vx, 0, h.vz)); this.hands.sound('send', 0.45); } }
      const o = this.bros.find((x) => x !== b)!, face = this.on || d < 16 ? Math.atan2(you.x - b.x, you.z - b.z) : Math.atan2(o.x - b.x, o.z - b.z), e = wrap(face - b.yaw); b.yaw += Math.sign(e) * Math.min(Math.abs(e), dt * 5); const len = b.clip === 'Wave' ? 1.2 : b.clip === 'Reel' ? 0.9 : 1e9; if (b.ct > len) { b.clip = 'Stand'; b.ct = 0; } this.folk.crowd.set(b.id, b.x, b.y, b.z, b.yaw, b.clip, b.ct * (b.clip === 'Wave' ? 1.5 : 1));
    }
    // a lost ball comes back to them: a boy always has another in his pocket
    for (const t of [...this.hands.things]) if (t !== this.toss && t.state !== 'held' && (t.state === 'rest' || t.t > 5) && t.t > 1.2) { this.hands.drop(t); this.balls--; const b = this.bros[0].has <= this.bros[1].has ? this.bros[0] : this.bros[1]; b.has++; }
    this.hands.marks = this.bros.map((b) => b.mark);
    const s = this.on ? `${this.you}|${this.them}` : ''; if (s !== this.shown) { const [a, c] = this.shown.split('|'); this.shown = s; this.board.classList.toggle('on', this.on); if (this.on) this.board.innerHTML = `<span>You <b class="${a !== String(this.you) && this.you ? 'up' : ''}">${this.you}</b></span><i></i><span><b class="${c !== String(this.them) && this.them ? 'up' : ''}">${this.them}</b> Brothers</span>`; }
  }
}
