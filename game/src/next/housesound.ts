/* Sounds of a house and of the things you ride, made here from noise and a few oscillators: nothing to download but the radio's tune.
   It starts with the first touch, as phones require. */
export type Loop = 'sizzle' | 'kettle' | 'water' | 'fire' | 'wind' | 'birds' | 'engine' | 'steam' | 'aero' | 'radio' | 'gravel';
export class HouseSound {
  private c: AudioContext | null = null; private out!: GainNode; private n!: AudioBuffer; private L: Partial<Record<Loop, { g: GainNode; set?: (k: number) => void }>> = {}; private want: Partial<Record<Loop, [number, number]>> = {}; muted = false; /** a recording to use for the hearth in place of the made one */ realFire = '';
  private held = false; /** silent while another part of the day is on screen */ hold(h: boolean) { this.held = h; if (this.c) void (h ? this.c.suspend() : this.c.resume()); }
  wake() { if (this.held) return; if (this.c) { if (this.c.state !== 'running') void this.c.resume(); return; } const A = window.AudioContext ?? (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext; if (!A) return; const c = (this.c = new A());
    const n = (this.n = c.createBuffer(1, c.sampleRate * 3, c.sampleRate)), d = n.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    const lim = c.createDynamicsCompressor(); lim.threshold.value = -14; lim.ratio.value = 8; lim.connect(c.destination); this.out = this.gain(this.muted ? 0 : 0.9, lim); for (const k of Object.keys(this.want) as Loop[]) this.loop(k, ...this.want[k]!); }
  mute(on: boolean) { this.muted = on; if (this.c) this.out.gain.setTargetAtTime(on ? 0 : 0.9, this.c.currentTime, 0.05); }
  private gain(v: number, to: AudioNode) { const g = this.c!.createGain(); g.gain.value = v; g.connect(to); return g; }
  private filt(t: BiquadFilterType, f: number, q: number, to: AudioNode) { const b = this.c!.createBiquadFilter(); b.type = t; b.frequency.value = f; b.Q.value = q; b.connect(to); return b; }
  private noise(rate: number, to: AudioNode) { const s = this.c!.createBufferSource(); s.buffer = this.n; s.loop = true; s.playbackRate.value = rate; s.connect(to); s.start(0, Math.random() * 2); return s; }
  private osc(type: OscillatorType, f: number, to: AudioNode) { const o = this.c!.createOscillator(); o.type = type; o.frequency.value = f; o.connect(to); o.start(); return o; }
  /** crackle: a sparse train of clicks, as fat and burning wood make */
  private crackle(to: AudioNode, rate: number, f: number) { const c = this.c!, b = c.createBuffer(1, c.sampleRate * 4, c.sampleRate), d = b.getChannelData(0); for (let i = 0; i < d.length * rate / 1000; i++) { const at = Math.floor(Math.random() * d.length), a = Math.pow(Math.random(), 3), L = 30 + Math.random() * 160; for (let j = 0; j < L && at + j < d.length; j++) d[at + j] += (Math.random() * 2 - 1) * a * Math.exp(-j / L * 4); } const s = c.createBufferSource(); s.buffer = b; s.loop = true; s.connect(this.filt('bandpass', f, 0.6, to)); s.start(); }
  private make(k: Loop): { g: GainNode; set?: (k: number) => void } {
    const g = this.gain(0, this.out), c = this.c!; switch (k) {
      case 'sizzle': this.noise(1.3, this.filt('highpass', 4200, 0.6, this.gain(0.09, g))); this.crackle(this.gain(1.1, g), 0.9, 3600); break;
      case 'kettle': { const f = this.filt('lowpass', 500, 0.8, this.gain(0.34, g)); this.noise(0.8, f); const w = this.gain(0, g), o = this.osc('sine', 1500, w), o2 = this.osc('sine', 1507, w); return { g, set: (x) => { const t = c.currentTime; f.frequency.setTargetAtTime(300 + 1700 * x, t, 0.4); w.gain.setTargetAtTime(Math.max(0, x - 0.8) * 0.22, t, 0.5); o.frequency.setTargetAtTime(1300 + 700 * x, t, 0.6); o2.frequency.setTargetAtTime(1306 + 700 * x, t, 0.6); } }; }
      case 'water': this.noise(1.2, this.filt('bandpass', 2600, 0.5, this.gain(0.20, g))); this.noise(0.6, this.filt('bandpass', 640, 1.4, this.gain(0.16, g))); break;
      case 'fire': if (this.realFire) { /* a recorded hearth: clicks made here sounded like a broken speaker. Its end is laid over its beginning, so it goes round without a seam */ const to = this.gain(1, g); void fetch(this.realFire).then((r) => r.arrayBuffer()).then((a) => c.decodeAudioData(a)).then((a) => { const x = a.getChannelData(0), R = a.sampleRate, F = Math.floor(R * 1.5), skip = Math.floor(R * 0.1), N = x.length - 2 * skip - F, b = c.createBuffer(1, N, R), y = b.getChannelData(0); for (let i = 0; i < N; i++) { const k = i < F ? i / F : 1; y[i] = x[skip + i] * Math.sin(k * Math.PI / 2) + (k < 1 ? x[skip + N + i] * Math.cos(k * Math.PI / 2) : 0); } const s = c.createBufferSource(); s.buffer = b; s.loop = true; s.connect(to); s.start(0, Math.random() * 5); }).catch(() => { /* a silent hearth */ }); break; }
        this.crackle(this.gain(1.3, g), 0.35, 1900); this.noise(0.5, this.filt('lowpass', 210, 0.7, this.gain(0.20, g))); break;
      case 'wind': { const f = this.filt('bandpass', 280, 0.5, this.gain(0.15, g)); this.noise(0.6, f); const l = c.createGain(); l.gain.value = 110; l.connect(f.frequency); this.osc('sine', 0.11, l); break; }
      case 'birds': { const t0 = () => { if (this.want.birds?.[0]) { const n = 2 + Math.floor(Math.random() * 4), f = 2600 + Math.random() * 2200, t = c.currentTime + 0.02; for (let i = 0; i < n; i++) this.tone(t + i * 0.13, 0.016 * this.want.birds[0], 0.10, f * (1 + 0.2 * Math.random()), f * (0.8 + 0.3 * Math.random()), 'sine'); } setTimeout(t0, 900 + Math.random() * 3800); }; t0(); break; }
      case 'engine': { const f = this.filt('lowpass', 420, 1.4, this.gain(0.30, g)); const o = this.osc('sawtooth', 28, f), o2 = this.osc('square', 14, this.gain(0.6, f)); const pg = this.gain(0.35, f), am = c.createGain(); am.gain.value = 0.5; this.noise(0.7, pg); const l = this.osc('sawtooth', 28, am); am.connect(pg.gain); return { g, set: (x) => { const t = c.currentTime, h = 22 + 62 * x; for (const [q, m] of [[o, 1], [o2, 0.5], [l, 1]] as const) q.frequency.setTargetAtTime(h * m, t, 0.12); f.frequency.setTargetAtTime(300 + 900 * x, t, 0.12); } }; }
      case 'steam': { const am = this.gain(0, g); this.noise(0.8, this.filt('bandpass', 760, 0.5, am)); const dc = c.createGain(); dc.gain.value = 0.34; dc.connect(am.gain); const l = this.osc('sawtooth', 1.2, dc); this.noise(0.4, this.filt('lowpass', 120, 0.8, this.gain(0.5, g))); return { g, set: (x) => l.frequency.setTargetAtTime(0.7 + x * 11, c.currentTime, 0.2) }; }
      case 'aero': { const f = this.filt('lowpass', 900, 1, this.gain(0.32, g)); const o = this.osc('sawtooth', 60, f), o2 = this.osc('sawtooth', 61.2, f), wn = this.gain(0, g); this.noise(0.9, this.filt('bandpass', 700, 0.4, wn)); return { g, set: (x) => { const t = c.currentTime; o.frequency.setTargetAtTime(38 + 62 * x, t, 0.2); o2.frequency.setTargetAtTime(38.7 + 63 * x, t, 0.2); wn.gain.setTargetAtTime(0.25 * x, t, 0.3); } }; }
      case 'gravel': this.crackle(this.gain(0.8, g), 1.6, 1300); this.noise(0.6, this.filt('bandpass', 420, 0.5, this.gain(0.16, g))); break;
      case 'radio': { const f = this.filt('bandpass', 1300, 0.55, this.gain(0.9, g)); void fetch('audio/music/valley.mp3').then((r) => r.arrayBuffer()).then((b) => c.decodeAudioData(b)).then((b) => { const s = c.createBufferSource(); s.buffer = b; s.loop = true; s.connect(f); s.start(0, 8); }).catch(() => { /* no station */ }); this.noise(1, this.filt('highpass', 3000, 0.4, this.gain(0.006, g))); break; }
    } return { g };
  }
  /** a steady sound at volume v; k drives it (revs, boil) */
  loop(k: Loop, v: number, x = 0) { this.want[k] = [v, x]; if (!this.c) return; if (!this.L[k]) { if (v <= 0) return; this.L[k] = this.make(k); } const l = this.L[k]!; l.g.gain.setTargetAtTime(v, this.c.currentTime, 0.15); l.set?.(x); }
  private tone(t: number, v: number, dur: number, a: number, b: number, type: OscillatorType = 'sine') { const c = this.c!, o = c.createOscillator(), g = c.createGain(); o.type = type; o.frequency.setValueAtTime(a, t); o.frequency.exponentialRampToValueAtTime(b, t + dur); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + 0.006); g.gain.exponentialRampToValueAtTime(0.0004, t + dur); o.connect(g); g.connect(this.out); o.start(t); o.stop(t + dur + 0.05); }
  private hit(t: number, v: number, dur: number, type: BiquadFilterType, a: number, b: number, q = 0.8, rate = 1) { const c = this.c!, s = c.createBufferSource(), g = c.createGain(), f = this.filt(type, a, q, g); s.buffer = this.n; s.playbackRate.value = rate; f.frequency.setValueAtTime(a, t); f.frequency.exponentialRampToValueAtTime(b, t + dur); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + 0.003); g.gain.exponentialRampToValueAtTime(0.0004, t + dur); s.connect(f); g.connect(this.out); s.start(t, Math.random() * 2); s.stop(t + dur + 0.05); }
  play(k: 'step' | 'stepOut' | 'door' | 'shut' | 'click' | 'clink' | 'crack' | 'plop' | 'crunch' | 'gulp' | 'pour' | 'hoof' | 'neigh' | 'toast' | 'cloth' | 'chair' | 'strike' | 'whistle' | 'horn' | 'chime' | 'bump' | 'start', v = 1) {
    if (!this.c || this.c.state !== 'running') return; const t = this.c.currentTime + 0.005, r = Math.random; switch (k) {
      case 'step': this.hit(t, 0.16 * v, 0.07, 'lowpass', 300 + r() * 120, 90); this.hit(t + 0.05, 0.035 * v, 0.05, 'bandpass', 1100, 700); if (r() < 0.12) this.tone(t, 0.012, 0.18, 210, 170, 'sawtooth'); break;
      case 'stepOut': this.hit(t, 0.13 * v, 0.12, 'bandpass', 900 + r() * 500, 500, 0.5); this.hit(t + 0.07, 0.07 * v, 0.08, 'bandpass', 1500, 800, 0.6); break;
      case 'door': this.hit(t, 0.12, 0.05, 'bandpass', 1800, 900, 2); this.tone(t + 0.06, 0.013, 0.5, 300, 420, 'sawtooth'); break;
      case 'shut': this.hit(t, 0.4 * v, 0.14, 'lowpass', 260, 70); this.hit(t + 0.01, 0.10 * v, 0.04, 'bandpass', 2000, 1200, 2); break;
      case 'click': this.hit(t, 0.14, 0.025, 'bandpass', 2600, 1800, 3); break;
      case 'clink': this.tone(t, 0.05 * v, 0.35, 2350 + r() * 500, 2300); this.tone(t, 0.025 * v, 0.22, 5200, 5100); this.hit(t, 0.08, 0.02, 'highpass', 3000, 2500); break;
      case 'crack': this.hit(t, 0.3, 0.03, 'bandpass', 3000, 1800, 1.2); this.hit(t + 0.05, 0.18, 0.05, 'bandpass', 2200, 1400, 1.2); break;
      case 'plop': this.tone(t, 0.10, 0.10, 260, 120); this.hit(t, 0.1, 0.12, 'lowpass', 900, 300); break;
      case 'crunch': for (let i = 0; i < 3; i++) for (let j = 0; j < 4; j++) this.hit(t + i * 0.27 + j * 0.018, 0.10 * v * (1 - i * 0.25), 0.03, 'bandpass', 1100 + r() * 1800, 800, 0.9); break;
      case 'gulp': for (let i = 0; i < 3; i++) this.tone(t + 0.25 + i * 0.42, 0.07, 0.11, 190, 340); this.hit(t, 0.03, 1.3, 'bandpass', 700, 500, 1.5); break;
      case 'pour': this.hit(t, 0.10, 1.5, 'bandpass', 700, 1900, 2.2); this.hit(t, 0.06, 1.5, 'highpass', 3000, 3600); break;
      case 'hoof': this.hit(t, 0.34 * v, 0.07, 'lowpass', 420 + r() * 160, 110); this.hit(t, 0.10 * v, 0.03, 'bandpass', 1300 + r() * 500, 900, 2); break;
      case 'neigh': for (let i = 0; i < 9; i++) this.tone(t + i * 0.085, 0.035, 0.09, 950 - i * 45 + (i % 2) * 160, 800 - i * 45, 'sawtooth'); this.hit(t + 0.8, 0.16, 0.45, 'bandpass', 600, 260, 0.8); break;
      case 'toast': this.hit(t, 0.25, 0.05, 'bandpass', 1500, 700, 1.5); this.tone(t, 0.05, 0.25, 620, 600); break;
      case 'cloth': this.hit(t, 0.07 * v, 0.4, 'bandpass', 900, 500, 0.4); break;
      case 'chair': this.hit(t, 0.12, 0.35, 'bandpass', 380, 260, 1.6); break;
      case 'strike': this.hit(t, 0.2, 0.5, 'highpass', 2400, 1500); this.hit(t + 0.35, 0.25, 0.8, 'lowpass', 200, 420); break;
      case 'whistle': for (const f of [740, 932, 1108]) this.tone(t, 0.07, 1.3, f, f * 0.985, 'triangle'); this.hit(t, 0.08, 1.2, 'bandpass', 2200, 1900); break;
      case 'horn': this.tone(t, 0.12, 0.32, 255, 240, 'sawtooth'); this.tone(t + 0.02, 0.08, 0.32, 382, 360, 'sawtooth'); break;
      case 'chime': for (const [i, f] of [523, 659, 784].entries()) this.tone(t + i * 0.09, 0.035, 0.7, f, f, 'sine'); break;
      case 'bump': this.hit(t, 0.4 * v, 0.2, 'lowpass', 180, 50); this.tone(t, 0.02, 0.2, 170, 120, 'sawtooth'); break;
      case 'start': for (let i = 0; i < 5; i++) this.hit(t + i * 0.17, 0.2, 0.13, 'lowpass', 260 + i * 40, 90); break;
    }
  }
}
