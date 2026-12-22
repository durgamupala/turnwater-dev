import type { Sim } from './sim';

// Deadstill's sound, made for a phone speaker first: a phone gives back almost nothing under ~300 Hz, so every cue carries its
// weight in 300 Hz-6 kHz. Each one is layered: a crack (the transient), a body (a CC0 recording, or saturated harmonics of a sub
// sine so the ear fills in the low end), a tail of debris and room; the clean sub is kept underneath as a bonus for headphones.
// Recordings (next/sfx, ~400 KB, see next/sfx/credits.json) are decoded once after the first touch; until they arrive every cue
// is synthesised, so nothing is ever silent. Mix: per-bus gains, a gentle glue compressor, ducking under big blasts and while time
// is held, then a look-ahead limiter (AudioWorklet) that keeps true peaks under -1 dBFS without pumping.
// Offline check: tools/audio/deadstill_render.mjs renders a scripted battle, tools/audio/gate_deadstill.py measures it.

const POOLS = { crack: 4, body: 8, big: 4, debris: 6, gl_hit: 4, gl_brk: 4, metal: 5 } as const;
type Pool = keyof typeof POOLS;
/** the files are baked to equal phone loudness inside each pool (tools/audio/deadstill_sfx.py); these put the pools back in proportion */
const TRIM: Record<Pool, number> = { crack: 2.4, body: 1.6, big: 1.6, debris: 2, gl_hit: 1.7, gl_brk: 1.7, metal: 2.2 };
type Clip = { b: AudioBuffer; on: number };
type Opt = { vol: number; rate?: number; to?: AudioNode; wet?: number; pan?: number; lp?: number; hp?: number; bend?: number; dur?: number };

/** look-ahead peak limiter: 4 ms look-ahead, inter-sample peaks estimated at 4x (Catmull-Rom), ceiling -1.7 dBFS, 120 ms release, last-resort clamp at -1.4 dBFS */
const LIMITER = `registerProcessor('ds-limiter', class extends AudioWorkletProcessor {
  constructor() { super(); this.n = Math.round(sampleRate * 0.004); this.d = [new Float32Array(this.n), new Float32Array(this.n)]; this.i = 0; this.g = 1; this.hold = 1; this.hc = 0;
    this.h = [new Float32Array(3), new Float32Array(3)]; this.ceil = 0.822; this.clamp = 0.85; this.att = Math.exp(-5 / this.n); this.rel = Math.exp(-1 / (sampleRate * 0.12)); }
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
  /** buses: big impacts, small/far things, beds (held + ducked + muffled), the hum, music, clean sub, the valley's reverb */
  private fx!: GainNode; private small!: GainNode; private smallDuck!: GainNode; private world!: GainNode; private worldDuck!: GainNode; private worldLp!: BiquadFilterNode; private humBus!: GainNode; private mus!: GainNode; private sub!: GainNode; private room!: GainNode;
  private noise!: AudioBuffer; private drive!: Float32Array<ArrayBuffer>; private spike!: Float32Array<ArrayBuffer>;
  private clips: Partial<Record<Pool, (Clip | undefined)[]>> = {}; private last: Partial<Record<Pool, number>> = {};
  private train!: { g: GainNode; f: BiquadFilterNode; clack: GainNode; lfo: OscillatorNode }; private jet!: { g: GainNode; f: BiquadFilterNode; whine: OscillatorNode }; private hum!: { g: GainNode; o: OscillatorNode; o2: OscillatorNode; f: BiquadFilterNode; trem: OscillatorNode; sub: GainNode };
  private shut = false; private lastPane = -1; private lastShot = -1; private lastBig = -1; private duckUntil = 0;

  /** call from inside a touch */
  wake() { if (this.c) { if (this.c.state !== 'running') void this.c.resume(); return; } const A = (window.AudioContext ?? (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext); if (!A) return; const c = (this.c = new A({ latencyHint: 'interactive' })); this.build(c, c.destination); }

  build(c: BaseAudioContext, dest: AudioNode) {
    this.c = c as AudioContext; const sr = c.sampleRate, n = (this.noise = c.createBuffer(1, sr * 3, sr)), d = n.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    this.drive = new Float32Array(1024); for (let i = 0; i < 1024; i++) { const x = i / 511.5 - 1; this.drive[i] = Math.tanh(5 * x) / Math.tanh(5); }
    this.spike = new Float32Array(256); for (let i = 0; i < 256; i++) { const x = i / 255; this.spike[i] = Math.pow(x, 10); }
    // the end of the chain: glue -> master -> limiter -> out. Until the worklet is in, a hard compressor and a soft clipper hold the line
    this.glue = c.createDynamicsCompressor(); this.glue.threshold.value = -20; this.glue.knee.value = 12; this.glue.ratio.value = 2; this.glue.attack.value = 0.012; this.glue.release.value = 0.3;
    this.master = this.gain(0.9); { const air = this.filter('lowpass', 15000, 0.6, this.master); this.glue.connect(air); }   // nothing a phone plays lives above 15 kHz; what does there only makes inter-sample peaks
    const safe = c.createDynamicsCompressor(); safe.threshold.value = -4; safe.knee.value = 0; safe.ratio.value = 20; safe.attack.value = 0.001; safe.release.value = 0.12; const clip = c.createWaveShaper(); const cv = new Float32Array(1024); for (let i = 0; i < 1024; i++) { const x = i / 511.5 - 1; cv[i] = 0.84 * Math.tanh(x * 1.2) / Math.tanh(1.2); } clip.curve = cv; safe.connect(clip); clip.connect(dest); this.master.connect(safe);
    const worklet = c.audioWorklet && typeof AudioWorkletNode !== 'undefined' ? c.audioWorklet.addModule(URL.createObjectURL(new Blob([LIMITER], { type: 'application/javascript' }))).then(() => { const l = new AudioWorkletNode(c, 'ds-limiter', { outputChannelCount: [2] }); l.connect(dest); this.master.disconnect(); this.master.connect(l); }).catch(() => undefined) : Promise.resolve();
    // buses
    // parallel drive: impacts get denser in the band a phone plays, not louder at the peak
    this.fx = this.gain(1, this.glue); { const ws = c.createWaveShaper(), pre = this.gain(1), hp = this.filter('highpass', 280, 0.7), lp = this.filter('lowpass', 5200, 0.7); const soft = new Float32Array(1024); for (let i = 0; i < 1024; i++) { const x = (i / 511.5 - 1) * 2; soft[i] = Math.tanh(1.6 * x) / 1.6; } ws.curve = soft; this.fx.connect(pre); pre.connect(ws); ws.connect(hp); hp.connect(lp); lp.connect(this.gain(0.45, this.glue)); }
    this.smallDuck = this.gain(1, this.glue); this.small = this.gain(0.8, this.smallDuck); this.mus = this.gain(0.8, this.glue); this.humBus = this.gain(1, this.glue);
    this.worldLp = this.filter('lowpass', 16000, 0.5, this.glue); this.worldDuck = this.gain(1, this.worldLp); this.world = this.gain(1, this.worldDuck);
    this.sub = this.gain(0.3, this.filter('lowpass', 140, 0.7, this.glue));
    // the valley answers: a short noise tail, kept out of the mud
    const ir = c.createBuffer(2, sr * 2.6, sr); for (let k = 0; k < 2; k++) { const x = ir.getChannelData(k); let lp = 0; for (let i = 0; i < x.length; i++) { const t = i / sr; lp += (Math.random() * 2 - 1 - lp) * (0.5 * Math.exp(-t * 1.6) + 0.04); x[i] = lp * Math.exp(-t * 2.1) * (t < 0.05 ? 0 : 1); } }
    const conv = c.createConvolver(); conv.buffer = ir; const rr = this.filter('highpass', 220, 0.7, this.glue); const rg = this.gain(0.9, rr); conv.connect(rg); this.room = this.gain(0.5, conv);
    // beds that never stop: wind, wheels, engines
    { const w = this.loop(0.6), f = this.filter('bandpass', 520, 0.7, this.gain(0.07, this.world)); w.connect(f); const l = c.createOscillator(), lg = this.gain(260); l.frequency.value = 0.11; l.connect(lg); lg.connect(f.frequency); l.start(); const hi = this.filter('bandpass', 2600, 1.5, this.gain(0.012, this.world)); this.loop(1.3).connect(hi); }
    { const g = this.gain(0, this.world), f = this.filter('lowpass', 400, 0.9, g); this.loop(0.5).connect(this.gain(0.5, f)); const ws = c.createWaveShaper(); ws.curve = this.drive; ws.connect(this.gain(0.22, f));
      for (const hz of [41, 61.7]) { const o = c.createOscillator(); o.type = 'sawtooth'; o.frequency.value = hz; o.connect(ws); o.start(); }
      const cg = this.gain(0, g), cf = this.filter('bandpass', 1900, 2.2, cg); this.loop(1.1).connect(cf); const lfo = c.createOscillator(); lfo.type = 'sawtooth'; lfo.frequency.value = 5.2; const sp = c.createWaveShaper(); sp.curve = this.spike; lfo.connect(sp); sp.connect(cg.gain); lfo.start(); this.train = { g, f, clack: cg, lfo }; }
    { const g = this.gain(0, this.world), f = this.filter('bandpass', 900, 0.8, g); this.loop(1.4).connect(f); const wf = this.filter('bandpass', 1800, 5, this.gain(0.05, g)), whine = c.createOscillator(); whine.type = 'sawtooth'; whine.frequency.value = 1400; whine.connect(wf); whine.start(); this.jet = { g, f, whine }; }
    { const g = this.gain(0, this.humBus), f = this.filter('lowpass', 900, 0.9, g), tg = this.gain(0.7, f), o = c.createOscillator(), o2 = c.createOscillator(), trem = c.createOscillator(), td = this.gain(0.3); o.type = 'sawtooth'; o2.type = 'triangle'; o.frequency.value = 110; o2.frequency.value = 165.4; o.connect(tg); o2.connect(tg); trem.frequency.value = 6; trem.connect(td); td.connect(tg.gain); o.start(); o2.start(); trem.start();
      const sub = this.gain(0, this.sub), so = c.createOscillator(); so.frequency.value = 55; so.connect(sub); so.start(); this.hum = { g, o, o2, f, trem, sub }; }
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
    const g = this.gain(vol); x.connect(g); if (o.dur) { g.gain.setValueAtTime(vol, t + o.dur * 0.6); g.gain.exponentialRampToValueAtTime(vol * 0.001, t + o.dur); } const out = this.pan(g, o.pan ?? rnd(-0.25, 0.25)); out.connect(o.to ?? this.fx); if (o.wet) out.connect(this.gain(o.wet, this.room));
    s.start(t, k.on); s.stop(t + (o.dur ?? (k.b.duration - k.on) / Math.min(rate, rate * (o.bend ?? 1))) + 0.05); return true;
  }

  // ---------- synthesis ----------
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
    if (!this.c) return; const t = this.now;
    if (!this.play('crack', t, { vol: 0.28, rate: rnd(1.2, 1.5), hp: 1200, wet: 0.1 })) this.burst(t, 0.5, 0.05, 'highpass', 3200, 2000, 0.7, 1.4, 0);
    if (!this.play('body', t, { vol: 0.38, rate: rnd(0.95, 1.1), bend: 0.22, dur: 0.38, lp: 3600, wet: 0.2, pan: 0 })) { this.tone(t, 0.3, 0.35, 330, 70, 'sawtooth', 0.1); this.burst(t, 0.5, 0.3, 'bandpass', 2400, 260, 1.1, 1, 0.1); }
    this.thump(t, 0.35, 160, 30, 0.3, this.fx, 1.3); this.burst(t + 0.02, 0.1, 0.55, 'bandpass', 5200, 6800, 6, 1, 0.6);
    if (perfect) for (const [f, dl] of [[1174.7, 0], [1760, 0.05], [2349, 0.1], [3520, 0.15]]) this.tone(t + dl, f > 2000 ? 0.03 : 0.05, 1.3, f, f * 0.999, 'sine', 0.8, this.fx, 0.003);
  }
  /** out it goes: whip crack, a thump you hear as a punch, the air torn after it */
  launched(k: number) {
    if (!this.c) return; const t = this.now, v = 0.5 + 0.6 * Math.max(0, Math.min(1, k)), p = rnd(-0.3, 0.3);
    if (!this.play('crack', t, { vol: 0.75 * v, rate: rnd(0.85, 1.15), hp: 500, wet: 0.25, pan: p })) this.burst(t, 0.9 * v, 0.08, 'highpass', 1800, 900, 0.7, 1.6, 0.4);
    this.thump(t, 0.8 * v, rnd(110, 135), 30, 0.45 + rnd(0, 0.1));
    const d = 0.55 + 0.25 * v + rnd(-0.06, 0.06), c = this.c, s = c.createBufferSource(), g = c.createGain(), f = this.filter('bandpass', 700, 1.3); s.buffer = this.noise; s.playbackRate.value = rnd(0.9, 1.2); f.frequency.setValueAtTime(rnd(600, 800), t); f.frequency.exponentialRampToValueAtTime(rnd(2400, 3200), t + 0.12); f.frequency.exponentialRampToValueAtTime(rnd(380, 520), t + d);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.55 * v, t + 0.06); g.gain.exponentialRampToValueAtTime(0.0005, t + d); s.connect(f); f.connect(g); const pn = c.createStereoPanner ? c.createStereoPanner() : null; if (pn) { pn.pan.setValueAtTime(p, t); pn.pan.linearRampToValueAtTime(-p * 1.5, t + d); g.connect(pn); pn.connect(this.fx); } else g.connect(this.fx); g.connect(this.gain(0.4, this.room)); s.start(t, Math.random()); s.stop(t + d + 0.05);
    this.burst(t + 0.03, 0.22 * v, 0.5, 'highpass', 3600, 2200, 0.7, 1, 0.5);
    if (v > 1.1) this.play('debris', t + rnd(0.04, 0.1), { vol: 0.18, rate: rnd(1.1, 1.4), hp: 900, wet: 0.3 });
  }
  /** size 0.8 (a gun, a volley) to 6 (the tower), far in metres from the camera */
  blast(size: number, far: number) {
    if (!this.c) return; const t0 = this.now; if (size < 1 && t0 - this.lastShot < 0.07) return; if (size < 1) this.lastShot = t0;
    const stack = size >= 2 && t0 - this.lastBig < 0.08; if (size >= 2) this.lastBig = t0;   // three blows in one frame: one big hit and two smaller ones
    const near = 1 / (1 + far / 160), t = t0 + Math.min(0.3, far / 1400), v = Math.min(1.25, 0.2 + size * 0.22) * (0.4 + 0.6 * near) * (stack ? 0.5 : 1) * (size < 1.2 ? 0.9 : 1), lp = 1600 + 15000 * Math.pow(near, 1.4), wet = 0.15 + 0.55 * (1 - near), to = size < 1.2 ? this.small : this.fx, p = rnd(-0.35, 0.35);
    const r = (a: number, b: number) => Math.max(0.6, Math.min(1.35, rnd(a, b) * (1.1 - size * 0.035)));
    let got = true;
    if (size >= 1.4 || near > 0.6) got = this.play('crack', t, { vol: v * 0.8 * Math.pow(near, 1.2), rate: r(0.9, 1.15), hp: 500, lp, wet: wet * 0.5, pan: p, to }) && got;
    got = this.play('body', t + rnd(0, 0.008), { vol: v * (size < 1.2 ? 0.75 : 1), rate: size < 1.2 ? rnd(1.1, 1.45) : r(0.9, 1.1), lp, wet, pan: p, to }) && got;
    if (size >= 3 && !stack) got = this.play('big', t + rnd(0.005, 0.02), { vol: v * 0.85, rate: r(0.92, 1.08), lp, wet, pan: -p * 0.5 }) && got;
    if (size >= 4 && !stack) this.play('body', t + 0.03, { vol: v * 0.45, rate: rnd(0.78, 0.88), lp: lp * 0.7, wet, pan: -p });
    if (size >= 1.4) this.burst(t + 0.005, v * 0.32 * Math.pow(near, 0.7), 0.18 + size * 0.07, 'bandpass', rnd(3000, 4200), rnd(1300, 1800), 0.9, rnd(0.9, 1.2), wet * 0.6, to, p);   // the air tearing: 1.5-5 kHz, what a phone speaker shouts best
    if (size >= 1.5) for (let i = 0; i < (size >= 3 ? 2 : 1); i++) this.play('debris', t + rnd(0.1, 0.35) + i * rnd(0.15, 0.4), { vol: v * 0.3 * (0.5 + 0.5 * near), rate: rnd(0.8, 1.2), hp: 300, lp, wet: wet + 0.1, pan: rnd(-0.6, 0.6), to });
    if (!got) { this.burst(t, v * 0.8, 0.3 + size * 0.3, 'lowpass', Math.min(lp, 900 + 3200 * near), 160, 0.7, 0.8, wet, to, p); this.burst(t, v * 0.5 * near, 0.12, 'bandpass', 2400, 900, 0.8, 1.3, wet * 0.5, to, p); if (size > 2) this.burst(t + 0.25, v * 0.35, size * 0.6, 'bandpass', 700, 220, 0.6, 0.5, 0.8, to); }
    if (!stack) this.thump(t, v * (size < 1.2 ? 0.5 : 0.9), 70 + 30 / Math.max(0.8, size) + rnd(-5, 5), 24, 0.35 + size * 0.3, to, near);
    if (size >= 2.5 && near > 0.25) this.duck(t, 0.3, 0.35 + size * 0.1);
  }
  /** iron that did not give */
  clang() {
    if (!this.c) return; const t = this.now + 0.25, r = rnd(0.9, 1.1), p = rnd(-0.2, 0.2);
    const got = this.play('metal', t, { vol: 0.45, rate: r, wet: 0.7, pan: p }); this.play('metal', t + rnd(0, 0.01), { vol: 0.35, rate: r * rnd(0.85, 1), wet: 0.5, pan: -p });
    for (const [f, vv, d] of [[311, 0.14, 1.7], [467, 0.12, 1.3], [743, 0.1, 0.9], [1190, 0.08, 0.6], [1870, 0.05, 0.4]]) this.tone(t, got ? vv * 0.5 : vv * 1.6, d, f * r, f * r * 0.995, 'triangle', 0.8);
    this.burst(t, 0.3, 0.05, 'highpass', 2600, 1600, 0.8, 1.4, 0.4); this.thump(t, 0.25, 140, 60, 0.25);
  }
  pane(broke: boolean) {
    if (!this.c) return; const t = this.now; if (t - this.lastPane < 0.06) return; this.lastPane = t; const p = rnd(-0.4, 0.4);
    const got = this.play(broke ? 'gl_brk' : 'gl_hit', t, { vol: broke ? 0.8 : 0.55, rate: rnd(0.88, 1.15), wet: 0.4, pan: p, to: this.small });
    if (broke) { this.play('gl_brk', t + rnd(0.12, 0.3), { vol: 0.35, rate: rnd(0.9, 1.2), wet: 0.5, pan: rnd(-0.6, 0.6), to: this.small }); this.play('gl_hit', t, { vol: 0.4, rate: rnd(0.8, 1), pan: p, to: this.small }); this.play('debris', t + 0.01, { vol: 0.25, rate: rnd(1.3, 1.6), hp: 600, pan: p, to: this.small }); }
    for (let i = 0; i < (got ? (broke ? 4 : 1) : broke ? 12 : 3); i++) { const f = 2100 + Math.random() * 4200; this.tone(t + Math.random() * (broke ? 0.35 : 0.05), got ? 0.04 : 0.09, 0.09 + Math.random() * 0.3, f, f * 0.97, 'sine', 0.5, this.small); }
    if (!got) this.burst(t, broke ? 0.45 : 0.16, broke ? 0.4 : 0.09, 'highpass', 3600, 2600, 0.6, 1.8, 0.5, this.small);
  }
  end(won: boolean) {
    if (!this.c) return; const t = this.now + (won ? 1.2 : 0.5), ch = won ? [73.4, 110, 146.8, 185, 220, 293.7, 370] : [73.4, 110, 146.8, 174.6, 220];
    ch.forEach((f, i) => { const c = this.c!, o = c.createOscillator(), o2 = c.createOscillator(), g = c.createGain(), lp = this.filter('lowpass', 300, 0.7, g); o.type = o2.type = 'sawtooth'; o.frequency.value = f; o2.frequency.value = f * 1.004; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.07, t + (won ? 0.25 : 1)); g.gain.setTargetAtTime(0, t + 2.6, 1.0); lp.frequency.setValueAtTime(300, t); lp.frequency.exponentialRampToValueAtTime(won ? 2800 : 1500, t + 0.9 + i * 0.06); lp.frequency.exponentialRampToValueAtTime(won ? 700 : 500, t + 5); o.connect(lp); o2.connect(lp); g.connect(this.mus); g.connect(this.gain(0.6, this.room)); o.start(t); o2.start(t); o.stop(t + 7); o2.stop(t + 7); });
    this.thump(t, won ? 0.5 : 0.6, won ? 90 : 70, 36, 1.2, this.mus); if (!won) this.play('big', t, { vol: 0.35, rate: 0.7, lp: 1800, wet: 0.8, to: this.mus });
  }
  /** follow the state: what is near is loud, and while time is held the world is muffled under your own hum */
  frame(s: Sim) {
    const c = this.c; if (!c) return; const t = c.currentTime, held = !!s.stroke?.src || s.pending;
    this.master.gain.setTargetAtTime(this.muted ? 0 : 0.9, t, 0.05);
    if (held !== this.shut) { this.shut = held; this.world.gain.cancelScheduledValues(t); this.world.gain.setTargetAtTime(held ? 0.12 : 1, t, held ? 0.01 : 0.12); this.worldLp.frequency.cancelScheduledValues(t); this.worldLp.frequency.setTargetAtTime(held ? 380 : 16000, t, held ? 0.01 : 0.15); }
    let tr = 0, je = 0; for (const b of s.bodies) { if (b.v.lengthSq() < 9) continue; const d = 1 / (1 + Math.pow(Math.max(0, -b.p.z) / 70, 2)); if (b.kind === 'train') tr = Math.max(tr, d); if (b.kind === 'jet' || b.kind === 'tower' || b.kind === 'ball') je = Math.max(je, d * (b.kind === 'ball' ? 0.35 : 1)); }
    this.train.g.gain.setTargetAtTime(tr * 0.6, t, 0.08); this.train.f.frequency.setTargetAtTime(300 + tr * 1500, t, 0.1); this.train.lfo.frequency.setTargetAtTime(3 + tr * 5, t, 0.2);
    this.jet.g.gain.setTargetAtTime(je * 0.36, t, 0.05); this.jet.f.frequency.setTargetAtTime(600 + je * 1900, t, 0.05); this.jet.whine.frequency.setTargetAtTime(1100 + je * 900, t, 0.08);
    const q = s.stroke?.src ? s.charge : 0; this.hum.g.gain.setTargetAtTime(q ? 0.07 + (1 - q) * 0.1 : 0, t, q ? 0.06 : 0.015); this.hum.sub.gain.setTargetAtTime(q ? 0.25 : 0, t, 0.05);
    this.hum.o.frequency.setTargetAtTime(110 + (1 - q) * 70, t, 0.04); this.hum.o2.frequency.setTargetAtTime(165.4 + (1 - q) * 105, t, 0.04); this.hum.f.frequency.setTargetAtTime(700 + (1 - q) * 1800, t, 0.05); this.hum.trem.frequency.setTargetAtTime(5 + (1 - q) * 9, t, 0.05);
  }
}
