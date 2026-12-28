import * as THREE from 'three';
import { settings } from '../ui/settings';
import { floor, VoiceBank } from './voicebank';
/* Somebody's voice and the face that goes with it: one line after the other, the mouth follows the sound, the lips follow the letters and
   the rest of the face what is meant. Bram has his own, older copy of this in bramlife.ts. */
export interface Said { say: string; d: number; env: string }
/** smile, worry, frown, brows up: 0 to 1 */ export type Mood = [number, number, number, number];
const clamp = THREE.MathUtils.clamp;
export class Speaker<L extends string> {
  audio: () => AudioContext | null = () => null; muted: () => boolean = () => false; words: (s: string, d: number) => void = () => undefined;
  /** the line she is at, and how long already */ now: { id: L; t: number; src: AudioBufferSourceNode | null; pan: StereoPannerNode | null; vol: GainNode | null } | null = null;
  /** her face between two lines */ calm: Mood = [0.1, 0, 0, 0.1]; /** looks aside and up with the eyes alone, -1 to 1 */ eyes = { side: 0, up: 0 };
  /** a face that lives by itself (face.ts): what is said lies on top of it, and speech has the mouth */ living: { now: Record<string, number> } | null = null; private says = 0;
  private queue: L[] = []; private hush = 0; private bank: VoiceBank; private late = 0; /** a line has been said to its end */ ended: (id: L) => void = () => undefined; private open = 0; private lips: Record<string, number[]> = {}; private f = { smile: 0, worry: 0, frown: 0, up: 0, round: 0, wide: 0 };
  constructor(private name: string, file: string, private lines: Record<L, Said>, private mood: Partial<Record<L, Mood>>) { this.bank = new VoiceBank(file); const said = lines;
    for (const id of Object.keys(said) as L[]) { const e = said[id].env, w = said[id].say.toLowerCase().replace(/[^a-z]/g, ''); let n = 0; const at = [...e].map((c) => (n += c > '0' ? 1 : 0)); this.lips[id] = at.map((v) => { const c = w[Math.min(w.length - 1, Math.floor((v / Math.max(1, n)) * w.length))]; return /[ouw]/.test(c) ? 1 : /[eiy]/.test(c) ? -1 : /[mbp]/.test(c) ? 2 : 0; }); }
  }
  get busy() { return !!this.now || this.queue.length > 0; }
  speak(id: L) { this.queue.push(id); }
  silence() { this.queue.length = 0; floor.leave(this); try { this.now?.src?.stop(); } catch { /* it had ended */ } this.now = null; }
  /** fetched before she is needed */ fetch(_ac?: AudioContext) { return this.bank.fetch(Object.keys(this.lines)); }
  /** `at`: where the mouth is; `meshes`: what has a face */
  update(dt: number, at: THREE.Vector3, cam: THREE.Vector3, camYaw: number, meshes: THREE.Mesh[]) {
    const ac = this.audio(); this.hush -= dt;
    const next = this.queue[0], can = !!ac && ac.state === 'running', got = !this.now && next && can ? this.bank.get(ac!, next) : null; if (got === undefined) this.late += dt; else if (next) this.late = 0;
    if (!this.now && this.queue.length && this.hush <= 0 && floor.free(this) && (got !== undefined || this.late > 0.8)) {
      const id = this.queue.shift()!, buf = got ?? undefined, quiet = !ac || ac.state !== 'running' || !buf || this.muted() || settings().master * settings().effects <= 0; this.now = { id, t: 0, src: null, pan: null, vol: null }; this.late = 0; floor.take(this, `${this.name}: ${this.lines[id].say} [${buf && !quiet ? 'voice' : 'words'}]`);
      if (ac && buf && !quiet) { const s = ac.createBufferSource(), g = ac.createGain(), p = ac.createStereoPanner?.() ?? null; s.buffer = buf; s.connect(g); if (p) g.connect(p).connect(ac.destination); else g.connect(ac.destination); g.gain.value = 0; Object.assign(this.now, { src: s, vol: g, pan: p }); s.start(); }
      /* always with words, as with Bram: a phone on silent mutes the voice and the page is never told */ this.words(`${this.name}: \u201c${this.lines[id].say}\u201d`, Math.max(2.4, this.lines[id].d + 0.8));
    }
    const n = this.now; if (n) { const d = at.distanceTo(cam), a = Math.atan2(at.x - cam.x, at.z - cam.z) - camYaw, v = clamp(2.6 / Math.max(2.6, d), 0.2, 1) * Math.min(1, settings().voices / 0.9); if (n.vol) n.vol.gain.value = n.vol.gain.value === 0 ? v : n.vol.gain.value + (v - n.vol.gain.value) * Math.min(1, dt * 6); if (n.pan) n.pan.pan.value = clamp(-Math.sin(a) * 0.5, -0.5, 0.5); }
    let want = 0, lip = 0; if (n) { n.t += dt; const e = this.lines[n.id].env, f = n.t * 30, i = Math.floor(f), q = (j: number) => (Number(e[j]) || 0) / 9; want = q(i) + (q(i + 1) - q(i)) * (f - i); const l = this.lips[n.id]; lip = l[Math.min(l.length - 1, i)]; if (n.t > this.lines[n.id].d) { const id = n.id; this.now = null; this.hush = 0.35; this.bank.drop(id); floor.leave(this); this.ended(id); } }
    this.open += (want - this.open) * Math.min(1, dt * 26); const F = this.f, m = (n && this.mood[n.id]) || this.calm, to = (k: keyof typeof F, v: number, s: number) => { F[k] += (v - F[k]) * Math.min(1, dt * s); }, slow = n ? 5 : 2;
    to('smile', m[0], slow); to('worry', m[1], slow); to('frown', m[2], slow); to('up', Math.min(1, m[3] + (n ? 0.25 * want : 0)), 7); to('round', lip === 1 ? 1 : 0, 16); to('wide', lip === -1 ? 1 : 0, 16);
    const set: Record<string, number> = { mouth_open: this.open * (lip === 2 ? 0.4 : 1) * 0.62, smile: Math.min(1, F.smile * (1 - 0.35 * this.open) + F.wide * this.open * 0.3), pucker: F.round * Math.min(1, this.open * 1.5) * 0.7, worry: F.worry, frown: F.frown, brow_up_L: F.up * 0.9, brow_up_R: F.up * 0.75, look_side: this.eyes.side, look_up: this.eyes.up };
    if (this.living) { this.says += ((n ? 1 : 0) - this.says) * Math.min(1, dt * 7); const own = this.living.now; for (const k in set) if (own[k] !== undefined) set[k] = Math.min(1, set[k] + own[k] * (1 - this.says * (k === 'mouth_open' || k === 'pucker' ? 1 : 0.6))); }
    for (const q of meshes) { const D = q.morphTargetDictionary, I = q.morphTargetInfluences; if (D && I) for (const k in set) if (D[k] !== undefined) I[D[k]] = set[k]; }
  }
}
