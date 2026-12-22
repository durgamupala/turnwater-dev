import type { Sim } from './sim';

// Deadstill's sound, made for a phone speaker first: a phone gives back almost nothing under ~300 Hz, so every cue carries its
// weight in 300 Hz-6 kHz. Each one is layered: a crack (the transient), a body (a CC0 recording, or saturated harmonics of a sub
// sine so the ear fills in the low end), a tail of debris and room; the clean sub is kept underneath as a bonus for headphones.
// Recordings (next/sfx, ~400 KB, see next/sfx/credits.json) are decoded once after the first touch; until they arrive every cue
// is synthesised, so nothing is ever silent. Mix: per-bus gains, a gentle glue compressor, ducking under big blasts and while time
// is held, then a look-ahead limiter (AudioWorklet) that keeps true peaks under -1 dBFS without pumping.
// Offline check: tools/audio/deadstill_render.mjs renders a scripted battle, tools/audio/gate_deadstill.py measures it.

const POOLS = { crack: 4, body: 7, big: 9, debris: 6, gl_hit: 4, gl_brk: 4, metal: 5, whoosh: 5 } as const;
type Pool = keyof typeof POOLS;
/** the files are baked to equal phone loudness inside each pool (tools/audio/deadstill_sfx.py); these put the pools back in proportion */
/** master gain with the look-ahead limiter in */
const MASTER = 5.0;
/** the gate falling: its first blow, and the collapse that follows (the roar stays >= 3 dB under the blow) */
const GATE_HIT = 0.9, GATE_ROAR = 0.12, GATE_RUMBLE = 0.055;
const TRIM: Record<Pool, number> = { crack: 3.2, body: 2.2, big: 2.4, debris: 2, gl_hit: 1.7, gl_brk: 1.7, metal: 2.2, whoosh: 1.4 };
type Clip = { b: AudioBuffer; on: number };
type Opt = { vol: number; rate?: number; to?: AudioNode; wet?: number; pan?: number; lp?: number; hp?: number; bend?: number; dur?: number; att?: number };

/** look-ahead peak limiter: 4 ms look-ahead, inter-sample peaks estimated at 4x (Catmull-Rom), ceiling -1.7 dBFS, 50 ms release, last-resort clamp at -1.4 dBFS */
const LIMITER = `registerProcessor('ds-limiter', class extends AudioWorkletProcessor {
  constructor() { super(); this.n = Math.round(sampleRate * 0.004); this.d = [new Float32Array(this.n), new Float32Array(this.n)]; this.i = 0; this.g = 1; this.hold = 1; this.hc = 0;
    this.h = [new Float32Array(3), new Float32Array(3)]; this.ceil = 0.822; this.clamp = 0.85; this.att = Math.exp(-5 / this.n); this.rel = Math.exp(-1 / (sampleRate * 0.05)); }
  process(ins, outs) { const I = ins[0] || [], O = outs[0]; if (!O || !O.length) return true; const a = I[0], b = I[1] || I[0], L = O[0], R = O[1] || O[0], n = L.length;
    for (let k = 0; k < n; k++) { const x = [a ? a[k] : 0, b ? b[k] : 0]; let pk = 0;
      for (let c = 0; c < 2; c++) { const h = this.h[c], p0 = h[0], p1 = h[1], p2 = h[2], p3 = x[c], A = -p0 + p2, B = 2 * p0 - 5 * p1 + 4 * p2 - p3, C = -p0 + 3 * p1 - 3 * p2 + p3; pk = Math.max(pk, Math.abs(p3));
        for (const t of [0.25, 0.5, 0.75]) pk = Math.max(pk, Math.abs(0.5 * (2 * p1 + A * t + B * t * t + C * t * t * t))); h[0] = p1; h[1] = p2; h[2] = p3; }
      const req = pk > this.ceil ? this.ceil / pk : 1; if (req <= this.hold) { this.hold = req; this.hc = this.n + 4; } else if (--this.hc <= 0) { this.hold = req; this.hc = this.n + 4; }
      this.g = this.hold < this.g ? this.hold + (this.g - this.hold) * this.att : this.hold + (this.g - this.hold) * this.rel;
      const i = this.i, yl = this.d[0][i] * this.g, yr = this.d[1][i] * this.g; this.d[0][i] = x[0]; this.d[1][i] = x[1]; this.i = (i + 1) % this.n;
      L[k] = Math.max(-this.clamp, Math.min(this.clamp, yl)); if (R !== L) R[k] = Math.max(-this.clamp, Math.min(this.clamp, yr)); }
    return true; } });`;

const rnd = (a: number, b: number) => a + Math.random() * (b - a);

export class Sound {
  private c: AudioContext | null = null; muted = false; /** resolves when the limiter and the recordings are in (the game never waits for it) */ ready: Promise<void> = Promise.resolve();
  private master!: GainNode; private glue!: DynamicsCompressorNode;
  /** buses. The scene (impacts, small/far things, glass, beds, clean sub, the valley's reverb) is what time holding stops: it drops 20 dB
   *  behind a 500 Hz low-pass. The player's own cues (the stop, the throw, the hum) and the music are outside it */
  private scene!: GainNode; private sceneLp!: BiquadFilterNode; private me!: GainNode; private fx!: GainNode; private small!: GainNode; private smallDuck!: GainNode; private glass!: GainNode; private world!: GainNode; private worldDuck!: GainNode; private humBus!: GainNode; private mus!: GainNode; private sub!: GainNode; private room!: GainNode;
  private prevBlast: GainNode | null = null; private prevBlastT = -1;
  private noise!: AudioBuffer; private drive!: Float32Array<ArrayBuffer>; private spike!: Float32Array<ArrayBuffer>;
  private clips: Partial<Record<Pool, (Clip | undefined)[]>> = {}; private last: Partial<Record<Pool, number>> = {};
  private train!: { g: GainNode; f: BiquadFilterNode; clack: GainNode; lfo: OscillatorNode }; private jet!: { g: GainNode; f: BiquadFilterNode; whine: OscillatorNode }; private hum!: { g: GainNode; o: OscillatorNode; air: BiquadFilterNode };
  private shut = false; /** after a throw, the next impact is the player's: it gets the hero law */ private heroUntil = -1; private lim = false; private gateBus: GainNode | null = null; private gateT = -9; private bedHold = -1; private lastTr = 0; private lastJe = 0; private tick!: GainNode; private tickLfo!: OscillatorNode; private lastPane = -1; private lastShot = -1; private lastBig = -1; private duckUntil = 0;

  /** call from inside a touch */
  wake() { if (this.c) { if (this.c.state !== 'running') void this.c.resume(); return; } const A = (window.AudioContext ?? (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext); if (!A) return; const c = (this.c = new A({ latencyHint: 'interactive' })); this.build(c, c.destination); }

  build(c: BaseAudioContext, dest: AudioNode) {
    this.c = c as AudioContext; const sr = c.sampleRate, n = (this.noise = c.createBuffer(1, sr * 3, sr)), d = n.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    this.drive = new Float32Array(1024); for (let i = 0; i < 1024; i++) { const x = i / 511.5 - 1; this.drive[i] = Math.tanh(5 * x) / Math.tanh(5); }
    this.spike = new Float32Array(256); for (let i = 0; i < 256; i++) { const x = i / 255; this.spike[i] = Math.pow(x, 10); }
    // the end of the chain: glue -> master -> limiter -> out. Until the worklet is in, a hard compressor and a soft clipper hold the line
    this.glue = c.createDynamicsCompressor(); this.glue.threshold.value = -18; this.glue.knee.value = 12; this.glue.ratio.value = 1.5; this.glue.attack.value = 0.012; this.glue.release.value = 0.3;
    this.master = this.gain(1.4); { const air = this.filter('lowpass', 15000, 0.6, this.master); this.glue.connect(air); }   // nothing a phone plays lives above 15 kHz; what does there only makes inter-sample peaks
    const safe = c.createDynamicsCompressor(); safe.threshold.value = -4; safe.knee.value = 0; safe.ratio.value = 20; safe.attack.value = 0.001; safe.release.value = 0.12; const clip = c.createWaveShaper(); const cv = new Float32Array(1024); for (let i = 0; i < 1024; i++) { const x = i / 511.5 - 1; cv[i] = 0.84 * Math.tanh(x * 1.2) / Math.tanh(1.2); } clip.curve = cv; safe.connect(clip); clip.connect(dest); this.master.connect(safe);
    const worklet = c.audioWorklet && typeof AudioWorkletNode !== 'undefined' ? c.audioWorklet.addModule(URL.createObjectURL(new Blob([LIMITER], { type: 'application/javascript' }))).then(() => { const l = new AudioWorkletNode(c, 'ds-limiter', { outputChannelCount: [2] }); l.connect(dest); this.master.disconnect(); this.master.connect(l); this.lim = true; if (!this.muted) this.master.gain.setTargetAtTime(MASTER, c.currentTime, 0.05); }).catch(() => undefined) : Promise.resolve();
    // buses
    // parallel drive: impacts get denser in the band a phone plays, not louder at the peak
    this.sceneLp = this.filter('lowpass', 16000, 0.5, this.glue); this.scene = this.gain(1, this.sceneLp); this.me = this.gain(1, this.glue);
    this.fx = this.gain(0.6, this.scene); { const ws = c.createWaveShaper(), pre = this.gain(1), hp = this.filter('highpass', 280, 0.7), lp = this.filter('lowpass', 5200, 0.7); const soft = new Float32Array(1024); for (let i = 0; i < 1024; i++) { const x = (i / 511.5 - 1) * 2; soft[i] = Math.tanh(1.6 * x) / 1.6; } ws.curve = soft; this.fx.connect(pre); pre.connect(ws); ws.connect(hp); hp.connect(lp); lp.connect(this.gain(0.2, this.scene)); }
    this.smallDuck = this.gain(1, this.scene); this.small = this.gain(1, this.smallDuck); this.glass = this.gain(0.08, this.scene); this.mus = this.gain(0.28, this.glue); this.humBus = this.gain(1, this.glue);
    this.worldDuck = this.gain(1, this.scene); this.world = this.gain(1.25, this.worldDuck);
    this.sub = this.gain(0.3, this.filter('lowpass', 140, 0.7, this.scene));
    // the valley answers: a short noise tail, kept out of the mud
    const ir = c.createBuffer(2, sr * 2.6, sr); for (let k = 0; k < 2; k++) { const x = ir.getChannelData(k); let lp = 0; for (let i = 0; i < x.length; i++) { const t = i / sr; lp += (Math.random() * 2 - 1 - lp) * (0.5 * Math.exp(-t * 1.6) + 0.04); x[i] = lp * Math.exp(-t * 2.1) * (t < 0.05 ? 0 : 1); } }
    const conv = c.createConvolver(); conv.buffer = ir; const rr = this.filter('highpass', 220, 0.7, this.scene); const rg = this.gain(0.9, rr); conv.connect(rg); this.room = this.gain(0.5, conv);
    // beds that never stop: wind, wheels, engines
    { const w = this.loop(0.6), f = this.filter('bandpass', 520, 0.7, this.gain(0.045, this.world)); w.connect(f); const l = c.createOscillator(), lg = this.gain(260); l.frequency.value = 0.11; l.connect(lg); lg.connect(f.frequency); l.start(); const hi = this.filter('bandpass', 2600, 1.5, this.gain(0.008, this.world)); this.loop(1.3).connect(hi); }
    { const g = this.gain(0, this.filter('highpass', 450, 0.7, this.world)), f = this.filter('lowpass', 400, 0.9, g); this.loop(0.5).connect(this.gain(0.5, f)); const ws = c.createWaveShaper(); ws.curve = this.drive; ws.connect(this.gain(0.22, f));
      for (const hz of [41, 61.7]) { const o = c.createOscillator(); o.type = 'sawtooth'; o.frequency.value = hz; o.connect(ws); o.start(); }
      const cg = this.gain(0, g), cf = this.filter('bandpass', 1900, 2.2, cg); this.loop(1.1).connect(cf); const lfo = c.createOscillator(); lfo.type = 'sawtooth'; lfo.frequency.value = 5.2; const sp = c.createWaveShaper(); sp.curve = this.spike; lfo.connect(sp); sp.connect(cg.gain); lfo.start(); this.train = { g, f, clack: cg, lfo }; }
    { const g = this.gain(0, this.world), f = this.filter('bandpass', 900, 0.8, g); this.loop(1.4).connect(f); const wf = this.filter('bandpass', 1800, 5, this.gain(0.05, g)), whine = c.createOscillator(); whine.type = 'sawtooth'; whine.frequency.value = 1400; whine.connect(wf); whine.start(); this.jet = { g, f, whine }; }
    // the held hum: a soft sine and a breath of air, near silence, that only rises in the last 40% of the hold
    { const g = this.gain(0, this.humBus), o = c.createOscillator(), og = this.gain(0.5, g), air = this.filter('bandpass', 3200, 4, this.gain(0.6, g)); o.frequency.value = 392; o.connect(og); o.start(); this.loop(0.9).connect(air); this.hum = { g, o, air }; }
    // the charge running out: soft ticks in the last 0.8 s of the hold, quickening, far under the world
    { const g = (this.tick = this.gain(0, this.humBus)), f = this.filter('bandpass', 2600, 3, g), cg = this.gain(0, f); this.loop(1.2).connect(cg); const l = (this.tickLfo = c.createOscillator()); l.type = 'sawtooth'; l.frequency.value = 6; const sp = c.createWaveShaper(); sp.curve = this.spike; l.connect(sp); sp.connect(cg.gain); l.start(); }
    this.ready = Promise.all([worklet, this.load(c)]).then(() => undefined);
  }

  // ---------- the recordings ----------
  private load(c: BaseAudioContext) {
    const jobs: Promise<void>[] = []; for (const p of Object.keys(POOLS) as Pool[]) { const arr: (Clip | undefined)[] = (this.clips[p] = new Array(POOLS[p]).fill(undefined)); for (let i = 0; i < POOLS[p]; i++) jobs.push(fetch(`next/sfx/${p}_${i + 1}.mp3`).then((r) => r.ok ? r.arrayBuffer() : Promise.reject(new Error(String(r.status)))).then((a) => new Promise<AudioBuffer>((res, rej) => { void c.decodeAudioData(a, res, rej); })).then((b) => { const x = b.getChannelData(0); let pk = 0; for (let k = 0; k < x.length; k++) pk = Math.max(pk, Math.abs(x[k])); let on = 0; while (on < x.length && Math.abs(x[on]) < pk * 0.05) on++; arr[i] = { b, on: Math.max(0, on / b.sampleRate - 0.002) }; }).catch(() => undefined)); }
    return Promise.all(jobs);
  }
  /** a different take each time, never the one just played */
  private pick(p: Pool): Clip | null { const a = this.clips[p]; if (!a) return null; const have = a.map((x, i) => (x ? i : -1)).filter((i) => i >= 0); if (!have.length) return null; let i = have[Math.floor(Math.random() * have.length)]; if (have.length > 1 && i === this.last[p]) i = have[(have.indexOf(i) + 1 + Math.floor(Math.random() * (have.length - 1))) % have.length]; this.last[p] = i; return a[i]!; }
  /** one recorded layer: picked, pitched, filtered, panned, sent to the room. false if nothing has loaded yet */
  private play(p: Pool, t: number, o: Opt) {
    const k = this.pick(p); if (!k || o.vol < 0.002) return !!k; const c = this.c!, s = c.createBufferSource(), rate = o.rate ?? 1, vol = o.vol * TRIM[p]; s.buffer = k.b; s.playbackRate.setValueAtTime(rate, t); if (o.bend) s.playbackRate.exponentialRampToValueAtTime(rate * o.bend, t + (o.dur ?? 0.3));
    let x: AudioNode = s; if (o.hp) { const f = this.filter('highpass', o.hp, 0.7); x.connect(f); x = f; } if (o.lp && o.lp < 18000) { const f = this.filter('lowpass', o.lp, 0.6); x.connect(f); x = f; }
    const g = this.gain(vol); x.connect(g); if (o.att) { g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol, t + o.att); } if (o.dur) { g.gain.setValueAtTime(vol, t + o.dur * 0.6); g.gain.exponentialRampToValueAtTime(vol * 0.001, t + o.dur); } const out = this.pan(g, o.pan ?? rnd(-0.25, 0.25)); out.connect(o.to ?? this.fx); if (o.wet) out.connect(this.gain(o.wet, this.room));
    s.start(t, k.on); s.stop(t + (o.dur ?? (k.b.duration - k.on) / Math.min(rate, rate * (o.bend ?? 1))) + 0.05); return true;
  }

  // ---------- synthesis ----------
  /** the gate's own bus: driven into a soft clip, so its first blow is dense (more weight at the same peak) */
  private gateDrive() { const c = this.c!, w = c.createWaveShaper(), cv = new Float32Array(1024); for (let i = 0; i < 1024; i++) { const x = i / 511.5 - 1; cv[i] = Math.tanh(2.2 * x) / Math.tanh(2.2); } w.curve = cv; w.oversample = '4x'; const i = this.gain(0.5, w); w.connect(this.fx); return i; }
  private gain(v: number, to?: AudioNode) { const g = this.c!.createGain(); g.gain.value = v; if (to) g.connect(to); return g; }
  private filter(t: BiquadFilterType, f: number, q: number, to?: AudioNode) { const b = this.c!.createBiquadFilter(); b.type = t; b.frequency.value = f; b.Q.value = q; if (to) b.connect(to); return b; }
  private pan(x: AudioNode, p: number): AudioNode { const c = this.c!; if (!c.createStereoPanner) return x; const s = c.createStereoPanner(); s.pan.value = Math.max(-1, Math.min(1, p)); x.connect(s); return s; }
  private loop(rate: number) { const s = this.c!.createBufferSource(); s.buffer = this.noise; s.loop = true; s.playbackRate.value = rate; s.start(0, Math.random() * 2); return s; }
  private env(p: AudioParam, t: number, vol: number, att: number, dur: number) { p.setValueAtTime(0, t); p.linearRampToValueAtTime(vol, t + att); p.exponentialRampToValueAtTime(Math.max(1e-5, vol * 0.001), t + dur); }
  /** a burst of filtered noise */
  private burst(t: number, vol: number, dur: number, type: BiquadFilterType, f0: number, f1: number, q = 0.8, rate = 1, wet = 0.3, to: AudioNode = this.fx, pan = 0) { const c = this.c!, s = c.createBufferSource(), g = c.createGain(); s.buffer = this.noise; s.playbackRate.value = rate; this.env(g.gain, t, vol, 0.003, dur); const f = this.filter(type, f0, q, g); f.frequency.setValueAtTime(f0, t); f.frequency.exponentialRampToValueAtTime(Math.max(20, f1), t + dur); s.connect(f); const o = this.pan(g, pan); o.connect(to); if (wet) o.connect(this.gain(wet, this.room)); s.start(t, Math.random() * 1.5); s.stop(t + dur + 0.05); }
  private tone(t: number, vol: number, dur: number, f0: number, f1: number, type: OscillatorType = 'sine', wet = 0.3, to: AudioNode = this.fx, att = 0.004) { const c = this.c!, o = c.createOscillator(), g = c.createGain(); o.type = type; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(Math.max(18, f1), t + dur); this.env(g.gain, t, vol, att, dur); o.connect(g); g.connect(to); if (wet) g.connect(this.gain(wet, this.room)); o.start(t); o.stop(t + dur + 0.05); }
  /** a falling sub sine: clean to the sub bus for headphones, and through a hard saturator into 200 Hz-2.4 kHz so a phone hears its harmonics */
  private thump(t: number, vol: number, f0: number, f1: number, dur: number, to: AudioNode = this.fx, sub = 1) {
    const c = this.c!, o = c.createOscillator(); o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + dur);
    const gs = c.createGain(); this.env(gs.gain, t, vol * sub, 0.004, dur); o.connect(gs); gs.connect(this.sub);
    const ws = c.createWaveShaper(); ws.curve = this.drive; o.connect(ws); const hp = this.filter('highpass', 190, 0.8), lp = this.filter('lowpass', 2400, 0.6), g = c.createGain(); this.env(g.gain, t, vol * 0.55, 0.003, dur * 0.8); ws.connect(hp); hp.connect(lp); lp.connect(g); g.connect(to);
    o.start(t); o.stop(t + dur + 0.05);
  }
  /** world and small things step aside for a big blast */
  private duck(t: number, depth: number, hold: number) { if (t + hold < this.duckUntil) return; this.duckUntil = t + hold; for (const g of [this.worldDuck.gain, this.smallDuck.gain]) { g.cancelScheduledValues(t); g.setTargetAtTime(depth, t, 0.01); g.setTargetAtTime(1, t + hold, 0.25); } }
  private get now() { return this.c!.currentTime + 0.005; }

  // ---------- the cues ----------
  /** the world stops: a crack, everything pulled down like a tape stopping, a cold shimmer; perfect rings three bells */
  stopped(perfect = false) {
    if (!this.c) return; this.scene.gain.cancelScheduledValues(this.c.currentTime); this.scene.gain.setTargetAtTime(0.1, this.c.currentTime, 0.008); this.sceneLp.frequency.setTargetAtTime(500, this.c.currentTime, 0.008); this.shut = true;
    const t = this.now, me = this.me, b = 0.15, a = 0.42 * 4;   // a: the attack (crack, thump, air), the same for a perfect stop; b: the body   // a cue, not an event: 6 dB under round 3, well under the limiter, so it keeps its snap
    if (!this.play('crack', t, { vol: 0.07 * a * 0.6, rate: rnd(1.32, 1.38), hp: 1200, to: me })) this.burst(t, 0.18 * a, 0.05, 'highpass', 3200, 2000, 0.7, 1.4, 0, me);
    if (!this.play('body', t, { vol: 0.13 * b, rate: rnd(1.0, 1.04), bend: 0.22, dur: 0.38, lp: 3600, pan: 0, to: me })) { this.tone(t, 0.11 * b, 0.35, 330, 70, 'sawtooth', 0, me); this.burst(t, 0.18 * b, 0.3, 'bandpass', 2400, 260, 1.1, 1, 0, me); }
    this.thump(t, 0.12 * a, 160, 30, 0.3, me, 0); this.burst(t + 0.002, 0.6, 0.07, 'bandpass', 2600, 1800, 0.9, 0.7, 0, me); this.tone(t, 0.13, 0.08, 620, 240, 'square', 0, me, 0.002);   // a dense 70 ms thud in the band a phone plays (a square: weight without peak) this.burst(t + 0.02, 0.06 * b, 0.35, 'bandpass', 5200, 6800, 6, 1, 0, me);
    if (perfect) for (const [f, dl] of [[1174.7, 0.03], [1760, 0.09], [2349, 0.15], [3520, 0.21]]) this.tone(t + dl, f > 2000 ? 0.006 : 0.009, 0.45, f, f * 0.999, 'sine', 0, me, 0.003);   // three bells after the crack, not under it
  }
  /** out it goes: whip crack, a thump you hear as a punch, the air torn after it */
  launched(k: number) {
    if (!this.c) return; const t = this.now, v = 0.6 * (0.09 + 0.105 * Math.max(0, Math.min(1, k))), p = rnd(-0.3, 0.3), me = this.me, tilt = rnd(0.7, 1.4);   // tilt: each throw a little brighter or darker
    this.heroUntil = t + 4; if (!this.play('crack', t, { vol: 0.5 * v, rate: rnd(0.8, 1.2), hp: 500 * tilt, wet: 0.25, pan: p, to: me })) this.burst(t, 0.9 * v, 0.08, 'highpass', 1800, 900, 0.7, 1.6, 0.4, me);
    this.thump(t, 0.8 * v, rnd(100, 140), rnd(26, 34), 0.35 + rnd(0, 0.12), me);
    const got = this.play('whoosh', t, { vol: v * rnd(0.8, 1.1), rate: rnd(0.85, 1.05) + 0.25 * k, lp: 5000 * tilt, hp: 250, wet: 0.35, pan: -p, to: me });
    const d = 0.45 + 0.25 * v + rnd(-0.06, 0.06), c = this.c, s = c.createBufferSource(), g = c.createGain(), f = this.filter('bandpass', 700, 1.3); s.buffer = this.noise; s.playbackRate.value = rnd(0.9, 1.2); f.frequency.setValueAtTime(rnd(600, 800), t); f.frequency.exponentialRampToValueAtTime(rnd(2000, 3400) * tilt, t + rnd(0.08, 0.16)); f.frequency.exponentialRampToValueAtTime(rnd(380, 520), t + d);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime((got ? 0.25 : 0.55) * v, t + 0.06); g.gain.exponentialRampToValueAtTime(0.0005, t + d); s.connect(f); f.connect(g); const pn = c.createStereoPanner ? c.createStereoPanner() : null; if (pn) { pn.pan.setValueAtTime(p, t); pn.pan.linearRampToValueAtTime(-p * 1.5, t + d); g.connect(pn); pn.connect(me); } else g.connect(me); g.connect(this.gain(0.4, this.room)); s.start(t, Math.random()); s.stop(t + d + 0.05);
    this.burst(t + 0.03, 0.18 * v, 0.4, 'highpass', 3600 * tilt, 2200, 0.7, 1, 0.5, me);
    if (k > 0.8 && Math.random() < 0.6) this.play('debris', t + rnd(0.04, 0.1), { vol: 0.14, rate: rnd(1.1, 1.4), hp: 900, wet: 0.3, to: me });
  }
  /** size 0.8 (a gun, a volley) to 6 (the tower), far in metres from the camera */
  /** hero: the player's own hit (a thrown body landing). Undefined: guessed from the time since the last throw */
  blast(size: number, far: number, hero?: boolean) {
    if (!this.c) return; const t0 = this.now; if (size < 1 && t0 - this.lastShot < 0.07) return; if (size < 1) this.lastShot = t0;
    const gate = size >= 5 && far <= 25;   // the gate itself coming down: the one blast that gets everything
    // the player's own hit (the first blasts after a throw) lands at the enemy, 150-410 m away: it must still be the loudest moment of the throw,
    // so it gets a hero law: near counted as at least 0.75, almost no delay, the crack kept. Enemy and background blasts keep the full law
    const own = hero === undefined ? !gate && size >= 1.4 && t0 < this.heroUntil && far > 50 : hero && !gate; if (own) { if (hero === undefined) this.heroUntil = t0 + 0.4; this.bedHold = t0 + 0.15; }
    const stack = (size >= 2 || own) && t0 - this.lastBig < 0.08; if (size >= 2 || own) this.lastBig = t0;   // three blows in one frame (or crates landing together): one big hit and two smaller ones
    const near = own ? Math.max(0.85, 1 / (1 + far / 160)) : 1 / (1 + far / 160), t = t0 + (own ? 0.02 : Math.min(0.12, far / 1400)), v = (own ? Math.min(size > 4.2 ? 0.25 : 0.34, 0.55 * Math.pow(size / 4, 0.6)) : Math.min(gate ? GATE_HIT : 0.06, Math.pow(size / 4, gate ? 1.5 : 2) * (gate ? 0.9 : 0.65))) * (0.04 + 0.96 * Math.pow(near, 1.6)) * (stack ? 0.25 : 1) * (size < 1.2 ? Math.min(8, 0.017 / Math.max(1e-4, Math.pow(size / 4, 2) * 0.65 * (0.04 + 0.96 * Math.pow(near, 1.6)))) : !own && !gate && size < 2 ? 0.7 : 1), lp = 1400 + 15000 * Math.pow(near, 1.6), wet = 0.12 + 0.5 * (1 - near), p = rnd(-0.35, 0.35);
    // each blast has its own fader: when the next big one lands, the last one's tail steps back so two never merge into one roar
    const bus = this.gain(1, size < 1.2 ? this.small : gate ? this.gateDrive() : this.fx), to = bus; if (size >= 2 && !stack) { if (this.prevBlast && t - this.prevBlastT > 0.15) { this.prevBlast.gain.cancelScheduledValues(t); this.prevBlast.gain.setTargetAtTime(0.25, t, 0.04); } this.prevBlast = bus; this.prevBlastT = t; }
    const j = own || gate ? 0.2 : 1, r = (a: number, b: number) => Math.max(0.6, Math.min(1.35, rnd(1 - (1 - a) * j, 1 + (b - 1) * j) * (1.1 - Math.min(size, 4) * 0.035)));   // j: the player's hits and the gate keep their pitch (a phone's 350 Hz floor makes pitch a level)
    let got = true;
    if (size >= 1.4 || near > 0.6) got = this.play('crack', t, { vol: v * (stack ? 0.5 : 1) * (gate ? 1.5 : size >= 3 ? 1.1 : 0.9) * Math.pow(near, size >= 3 ? 0.8 : 1.4), rate: r(0.85, 1.2), hp: 500, lp, wet: wet * 0.4, pan: p, to }) && got;
    if (!stack) got = this.play('body', t + (size >= 3 ? 0 : rnd(0, 0.008)), { vol: v * (size < 1.2 ? 0.75 : size >= 3 ? 0.4 : 0.75), rate: size < 1.2 ? rnd(1.1, 1.45) : r(0.88, 1.12), lp, wet, pan: p, to }) && got;
    if ((size >= 3 || (own && size >= 2.4)) && !stack) got = this.play('big', t, { vol: v * (size < 3 ? 0.5 : 0.9), rate: r(0.88, 1.1), lp, wet, dur: gate ? 0.3 : own ? 0.45 : undefined, pan: -p * 0.5, to }) && got;
    if (gate) { const cb = this.gain(1, this.fx); this.gateBus = cb; this.gateT = t; const k = GATE_ROAR;   // the collapse on its own clean bus: only the first blow is driven
      this.play('big', t + 0.004, { vol: v * 0.7, rate: rnd(0.84, 0.86), lp, wet, dur: 0.28, pan: p, to });   // the blow ends by 0.4 s: the collapse (its own layers) is the tail   // a second take under the first blow: denser, not higher
      this.burst(t + 0.03, 1.8, 0.24, 'bandpass', 1800, 700, 0.6, 0.8, 0.15, to, p);   // the blow holds for a third of a second: no hole before the collapse
      this.play('big', t + 0.33, { vol: 1.0 * k, att: 0.12, rate: rnd(0.9, 0.96), wet: 0.7, pan: p, to: cb }); this.play('body', t + 0.36, { vol: 1.2 * k, att: 0.1, rate: rnd(0.85, 0.95), wet: 0.6, pan: -p, to: cb }); this.play('big', t + 0.6, { vol: 0.6 * k, att: 0.2, rate: rnd(0.8, 0.86), lp: lp * 0.7, wet: 0.8, pan: -p, to: cb }); this.thump(t + 0.33, 0.7 * k, 80, 20, 2.2, cb, 1.4); this.burst(t + 0.33, 0.5 * k, 2.4, 'bandpass', 1600, 300, 0.6, 0.6, 0.8, cb);
      { const c = this.c, n = c.createBufferSource(), f = this.filter('bandpass', 1400, 0.5), g = c.createGain(); n.buffer = this.noise; n.playbackRate.value = 0.7; g.gain.setValueAtTime(0, t + 0.1); g.gain.linearRampToValueAtTime(GATE_RUMBLE, t + 0.45); g.gain.setTargetAtTime(0, t + 1.4, 0.5); /* a sustained roar, flat and under the blow */ f.frequency.setValueAtTime(2200, t + 0.1); f.frequency.exponentialRampToValueAtTime(500, t + 2.6); n.connect(f); f.connect(g); g.connect(cb); g.connect(this.gain(0.5, this.room)); n.start(t + 0.1, Math.random()); n.stop(t + 3.2); } }   // the wall's roar: dense, in the band a phone plays, swelling in   // and then it comes down: a roar that swells in (no second crack) and a long rumble
    if (size >= 1.4) this.burst(t + 0.002, v * 0.2 * Math.pow(near, 1.5), 0.1 + size * 0.03, 'bandpass', rnd(3000, 4200), rnd(1300, 1800), 0.9, rnd(0.9, 1.2), wet * 0.6, to, p);   // the air tearing: 1.5-5 kHz, what a phone speaker shouts best
    if (size >= 1.5) for (let i = 0; i < (gate ? 6 : size >= 3 ? 2 : 1); i++) this.play('debris', t + (gate ? 0.5 : 0) + rnd(0.18, 0.4) + i * rnd(0.15, 0.4), { vol: v * (gate ? 0.13 : 0.22) * (0.5 + 0.5 * near), rate: rnd(0.8, 1.2), hp: 300, lp, wet: wet + 0.1, pan: rnd(-0.6, 0.6), to: gate && this.gateBus ? this.gateBus : to });
    if (!got) { if (gate) this.burst(t + 0.33, 0.12, 1.4, 'lowpass', 2400, 150, 0.7, 0.7, 0.6, this.gateBus ?? to, p); this.burst(t, v * 0.45, 0.05, 'bandpass', 2600, 1200, 0.7, 1.3, wet * 0.3, to, p); this.thump(t, v * 0.6, 110, 40, 0.3, to, 0); this.burst(t, v * 1.15, 0.2 + size * 0.12, 'lowpass', Math.min(lp, 900 + 3200 * near), 160, 0.7, 0.8, wet, to, p); if (size > 2) this.burst(t + 0.25, v * 0.2, size * 0.3, 'bandpass', 700, 220, 0.6, 0.5, 0.8, to); }
    if (!stack) this.thump(t, v * (size < 1.2 ? 0.4 : size >= 3 ? 0.3 : 0.7), 70 + 30 / Math.max(0.8, size) + rnd(-5, 5), 24, 0.2 + size * 0.08, to, near);
    // only loud blasts duck, and by how loud they are: far quiet ones leave the bed alone; the player's hit only dips it a little
    if (size >= 2.5 && v > 0.5) this.duck(t + 0.03, own ? 0.7 : 1 - 0.7 * Math.min(1, (v - 0.5) / 0.5), 0.3 + size * 0.06);
  }
  /** iron that did not give */
  clang() {
    if (!this.c) return; const t = this.now + 0.25, r = rnd(0.9, 1.1), p = rnd(-0.2, 0.2);
    const got = this.play('metal', t, { vol: 0.03, rate: r, wet: 0.7, pan: p }); this.play('metal', t + rnd(0, 0.01), { vol: 0.025, rate: r * rnd(0.85, 1), wet: 0.5, pan: -p });
    for (const [f, vv, d] of [[467, 0.12, 0.8], [743, 0.1, 0.7], [1190, 0.08, 0.5], [1870, 0.05, 0.35]]) this.tone(t, got ? vv * 0.03 : vv * 0.21, d * rnd(0.8, 1.1), f * r * rnd(0.98, 1.02), f * r * 0.995, 'triangle', 0.6);
    this.burst(t, 0.02, 0.05, 'highpass', 2600, 1600, 0.8, 1.4, 0.4); this.thump(t, 0.07, 150, 70, 0.3);
  }
  pane(broke: boolean) {
    if (!this.c) return; const t0 = this.now; if (t0 - this.lastPane < 0.06) return; this.lastPane = t0; const p = rnd(-0.4, 0.4), t = t0 + (t0 - this.lastBig < 0.06 ? rnd(0.02, 0.04) : 0);   // glass lands just after a blast's crack, not under it
    const under = t0 - this.lastBig < 0.5 || t0 - this.lastShot < 0.5 ? 0.25 : 1;   // under a big blast the glass steps back a little, never more
    const got = this.play(broke ? 'gl_brk' : 'gl_hit', t, { vol: (broke ? 0.8 : 0.55) * under, rate: rnd(0.88, 1.15), wet: 0.4, pan: p, to: this.glass });
    if (broke) { this.play('gl_brk', t + rnd(0.12, 0.3), { vol: 0.35 * under, rate: rnd(0.9, 1.2), wet: 0.5, pan: rnd(-0.6, 0.6), to: this.glass }); this.play('gl_hit', t, { vol: 0.4 * under, rate: rnd(0.8, 1), pan: p, to: this.glass }); this.play('debris', t + 0.01, { vol: 0.25 * under, rate: rnd(1.3, 1.6), hp: 600, pan: p, to: this.glass }); }
    for (let i = 0; i < (got ? (broke ? 4 : 1) : broke ? 12 : 3); i++) { const f = 2100 + Math.random() * 4200; this.tone(t + Math.random() * (broke ? 0.35 : 0.05), got ? 0.04 : 0.06, 0.09 + Math.random() * 0.3, f, f * 0.97, 'sine', 0.5, this.glass); }
    if (!got) this.burst(t, broke ? 0.45 : 0.16, broke ? 0.4 : 0.09, 'highpass', 3600, 2600, 0.6, 1.8, 0.5, this.glass);
  }
  end(won: boolean) {
    if (!this.c) return; const t = this.now + (won ? 1.2 : 0.5);
    if (this.gateBus && t - this.gateT < 4) { this.gateBus.gain.cancelScheduledValues(t - 0.04); this.gateBus.gain.setTargetAtTime(0.25, t - 0.04, 0.02); }   // the gate's roar steps aside for the stab
    const ch = won ? [73.4, 110, 146.8, 185, 220, 293.7, 370] : [146.8, 174.6, 220, 293.7];
    ch.forEach((f, i) => { const c = this.c!, o = c.createOscillator(), o2 = c.createOscillator(), g = c.createGain(), lp = this.filter('lowpass', 900, 0.7, g); o.type = o2.type = 'sawtooth'; o.frequency.value = f; o2.frequency.value = f * 1.004; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.025, t + (won ? 0.25 : 1)); g.gain.setValueAtTime(0.025, t + 2.4); g.gain.linearRampToValueAtTime(0.04, t + 3.6); g.gain.setTargetAtTime(0, t + 4.2, 1.0);   /* the pad stays under the stab, then swells */ lp.frequency.setValueAtTime(900, t); lp.frequency.exponentialRampToValueAtTime(won ? 2800 : 1500, t + 0.9 + i * 0.06); lp.frequency.exponentialRampToValueAtTime(won ? 700 : 500, t + 5); o.connect(lp); o2.connect(lp); g.connect(this.mus); g.connect(this.gain(0.6, this.room)); o.start(t); o2.start(t); o.stop(t + 7); o2.stop(t + 7); });
    // the stab that speaks at once on a phone: brassy saws an octave up, the filter snapping open then closing, and a struck tone
    for (const f of (won ? [293.7, 440, 587.3, 740] : [293.7, 349.2, 440])) { const c = this.c, o = c.createOscillator(), g = c.createGain(), lp = this.filter('lowpass', 3200, 1.2, g); o.type = 'sawtooth'; o.frequency.value = f * rnd(0.998, 1.002); lp.frequency.setValueAtTime(won ? 3400 : 2400, t); lp.frequency.exponentialRampToValueAtTime(700, t + 0.6); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.2, t + 0.012); g.gain.exponentialRampToValueAtTime(0.02, t + 0.4); g.gain.setTargetAtTime(0, t + 0.5, 0.15); o.connect(lp); g.connect(this.mus); g.connect(this.gain(0.4, this.room)); o.start(t); o.stop(t + 3);
      this.tone(t, 0.05, 0.5, f * 4, f * 4 * 0.999, 'triangle', 0.4, this.mus, 0.002); }
    this.play('metal', t, { vol: won ? 0.25 : 0.18, rate: won ? 1.1 : 0.8, hp: won ? 0 : 350, wet: 0.6, to: this.mus });
    this.thump(t, won ? 0.35 : 0.18, won ? 90 : 70, 36, 1.2, this.mus);   // bass a phone cannot play: kept small
  }
  /** you are in the cab: the engine under you, 0 to 1 */
  ride(k: number) { const c = this.c; if (!c) return; const t = c.currentTime; this.train.g.gain.setTargetAtTime(k * 0.1, t, 0.15); this.train.f.frequency.setTargetAtTime(300 + k * 1500, t, 0.15); }
  /** follow the state: what is near is loud, and while time is held the world is muffled under your own hum */
  frame(s: Sim) {
    const c = this.c; if (!c) return; const t = c.currentTime, held = !!s.stroke?.src || s.pending;
    this.master.gain.setTargetAtTime(this.muted ? 0 : this.lim ? MASTER : 1.4, t, 0.05);   // the fallback chain (no worklet) squashes: it runs 5 dB lower
    if (held !== this.shut) { this.shut = held; this.scene.gain.cancelScheduledValues(t); this.scene.gain.setTargetAtTime(held ? 0.1 : 1, t, held ? 0.012 : 0.08); this.sceneLp.frequency.cancelScheduledValues(t); this.sceneLp.frequency.setTargetAtTime(held ? 500 : 16000, t, held ? 0.012 : 0.1); }
    let tr = 0, je = 0; for (const b of s.bodies) { if (b.v.lengthSq() < 9) continue; const d = 1 / (1 + Math.pow(Math.max(0, -b.p.z) / 70, 2)); if (b.kind === 'train') tr = Math.max(tr, d); if (b.kind === 'jet' || b.kind === 'tower' || b.kind === 'ball') je = Math.max(je, d * (b.kind === 'ball' ? 0.22 : b.kind === 'tower' ? 0.15 : 1)); }
    if (t < this.bedHold) { tr = Math.max(tr, this.lastTr); je = Math.max(je, this.lastJe); } else { this.lastTr = tr; this.lastJe = je; }   // a thing that hits keeps its sound 150 ms into the blast, then fades
    this.train.g.gain.setTargetAtTime(tr * 0.1, t, 0.08); this.train.f.frequency.setTargetAtTime(300 + tr * 1500, t, 0.1); this.train.lfo.frequency.setTargetAtTime(3 + tr * 5, t, 0.2);
    this.jet.g.gain.setTargetAtTime(je * 0.11, t, 0.05); this.jet.f.frequency.setTargetAtTime(600 + je * 1900, t, 0.05); this.jet.whine.frequency.setTargetAtTime(1100 + je * 900, t, 0.08);
    const q = s.stroke?.src ? s.charge : 0, late = q ? Math.max(0, (0.6 - q) / 0.6) : 0, run = q ? Math.max(0, (0.57 - q) / 0.57) : 0; this.tick.gain.setTargetAtTime(q ? 0.005 + run * 0.025 : 0, t, 0.05); this.tickLfo.frequency.setTargetAtTime(q ? 6 + run * 10 : 6, t, 0.05); this.hum.g.gain.setTargetAtTime(late * 0.012, t, 0.08); this.hum.o.frequency.setTargetAtTime(392 + late * 60, t, 0.1); this.hum.air.frequency.setTargetAtTime(3200 + late * 1600, t, 0.1);
  }
}
