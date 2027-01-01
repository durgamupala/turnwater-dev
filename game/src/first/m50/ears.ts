import type * as THREE from 'three';
import { Movers, type Mover } from '../../audio/movers';
import type { Sim } from '../sim';
import { V } from '../things';
import { inside } from './light';
import { X } from './plan';
import type { Rails } from './state';
/* What one hears in mission 50 besides the fights: the train, from recordings of real old engines (src/audio/movers.ts, CC0), the wind, which goes quiet inside the hill and howls in the storm, and a goat. */
const DIR = 'first/m50/';
export class Ears { private mv: Movers | null = null; private train: Mover | null = null; private v = 0; private wind: { g: GainNode; f: BiquadFilterNode } | null = null; private goats: AudioBuffer[] = []; private bleat = 1; private whistled = 0;
  private start(c: AudioContext, out: AudioNode) { const mv = this.mv = new Movers(); void mv.build(c, out, DIR); this.train = mv.add('train', { cars: 3, gain: 0.55 }); const get = (f: string) => fetch(`${DIR}audio/${f}.mp3`).then((r) => r.arrayBuffer()).then((b) => c.decodeAudioData(b)).catch(() => null);
    void get('gust').then((b) => { if (!b) return; const s = c.createBufferSource(), f = c.createBiquadFilter(), g = c.createGain(); s.buffer = b; s.loop = true; s.loopStart = 0.06; s.loopEnd = b.duration - 0.08; s.playbackRate.value = 0.8; f.type = 'lowpass'; f.frequency.value = 900; g.gain.value = 0; s.connect(f).connect(g).connect(out); s.start(); this.wind = { g, f }; }); for (const n of [1, 2, 3]) void get(`goat_${n}`).then((b) => { if (b) this.goats.push(b); }); }
  update(dt: number, M: Rails, S: Sim, cam: THREE.Camera, snd: { c: AudioContext | null; out: AudioNode; muted: boolean }) { const c = snd.c; if (!c || c.state !== 'running') return; if (!this.mv) this.start(c, snd.out); const mv = this.mv!, p = cam.getWorldPosition(V()), d = cam.getWorldDirection(V()), e = M.T.cars.engine, v = M.T.loose ? M.T.loose.v : M.T.v, t = c.currentTime; if (mv.muted !== snd.muted) mv.mute(snd.muted);
    this.v += (v - this.v) * Math.min(1, dt * 3); const s = Math.sin(e.yaw), k = Math.cos(e.yaw); this.train!.update(e.on ? { x: e.x, y: 2, z: e.z } : { x: X, y: -900, z: -9000 }, { x: s * this.v, y: 0, z: k * this.v }, Math.min(1, 0.25 + Math.abs(v) * 0.16)); if (M.whistle > 0 && this.whistled <= 0) this.train!.event('whistle'); this.whistled = M.whistle; try { mv.tick(dt, p, d); } catch { /* on a very slow phone a fade may come too late: the next picture goes on */ }
    const inn = inside(p.x - X, p.y, p.z); if (this.wind) { const w = 0.5 + 0.5 * Math.sin(t * 0.37) * Math.sin(t * 0.23 + 1); this.wind.g.gain.setTargetAtTime((inn ? 0.02 : 0.05 + 0.42 * M.snow * (0.55 + 0.45 * w)) * (snd.muted ? 0 : 1), t, 0.5); this.wind.f.frequency.setTargetAtTime(inn ? 260 : 500 + 2200 * M.snow * w, t, 0.5); }
    if (String(S.phase) === 'p_50_drive' && !snd.muted && this.goats.length) { const z = M.room.goatZ ?? 104, far = Math.hypot(p.x - X, p.z - z); this.bleat -= dt; if (far < 45 && this.bleat < 0) { this.bleat = 3.5 + Math.random() * 3; const q = c.createBufferSource(), g = c.createGain(), o = c.createStereoPanner(); q.buffer = this.goats[Math.floor(Math.random() * this.goats.length)]; g.gain.value = 0.7 / (1 + far * 0.07); const a = Math.atan2(X - p.x, z - p.z) - Math.atan2(d.x, d.z); o.pan.value = Math.max(-0.8, Math.min(0.8, -Math.sin(a))); q.connect(g).connect(o).connect(snd.out); q.start(); } } }
  quiet() { if (this.wind) this.wind.g.gain.value = 0; this.mv?.mute(true); }
}
