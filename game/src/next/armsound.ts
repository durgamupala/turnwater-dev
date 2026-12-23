/* THE ARMS BATTLE'S SOUND (firefight.html?arms): the one-minute fight with your own rifles, machine gun and cannon.
   The battle is fast and the weapon strip is small, so the ears carry what the eyes miss:
   - each of your weapons has its own voice: the rifles a crisp ragged crack, the machine gun a rattling burst (its rhythm is its name),
     the cannon a deep boom with a crack in front and a rolling tail. Your fire is the loudest thing on the field.
   - each weapon tells you when it is loaded, with its own short mechanical sound, pitched apart: rifle bolt click-clack (high),
     machine-gun belt and cocking handle (middle), cannon breech clang and a soft bell (low). The field steps aside for it.
   - each danger warns you early enough to act: their line makes ready (drum roll and an officer's shout, about 1 s before their volley),
     their gun takes aim (a rising traverse over its aim time), their riders charge (a horn and the ground starting to rumble),
     your line is breaking (a low pulsing alarm, at most once in 10 s).
   - the catch ring hums as it closes and rings a clear "now" when it turns green; a tap too soon is a dull thud, a tap on an empty gun a small click.
   A phone speaker plays roughly 350 Hz-9 kHz, so everything that must be heard lives there; the lows are only for headphones.
   Recordings: game/public/next/arms_sfx/ (CC0, see credits.json). Every cue is also synthesised, so nothing is silent if they fail to load.
   Gate: tools/audio/gate_arms.py on renders from tools/audio/arms_render.mjs. */

const DIR = 'next/arms_sfx/';
/** the takes: pool -> file numbers in arms_sfx/ */
const POOLS = { musket: [1, 2, 3, 4, 5], crack: [1, 2], cannon: [1, 2, 3], earth: [1, 2, 3], metal: [1, 2, 3, 4, 5], bell: [2, 3], hoof: [1], rumble: [1], grunt: [1, 2, 3, 4, 5], cheer: [1, 2], crowd: [1], whoosh: [1], wood: [1, 2, 3, 4] } as const;
type Pool = keyof typeof POOLS;
type Clip = { b: AudioBuffer; on: number };
type Opt = { vol: number; rate?: number; to?: AudioNode; wet?: number; pan?: number; lp?: number; hp?: number; dur?: number; att?: number; off?: number; only?: number };
export type Early = 'volley' | 'gun' | 'riders' | 'breaking';
/** what the battle tells the sound. Fire's own events (fire, stop, throw, hit, landed, drop, end) pass straight in; the rest come from firefight.ts */
export type ArmEvent = { k: string; n?: number; x?: number; power?: number; perfect?: boolean; won?: boolean; w?: number; gun?: boolean; broke?: boolean };
/** what field() reads each frame */
export type FieldState = { held: boolean; /** their shell in the air, 0..1 of its flight, or < 0 */ shell: number; /** their riders coming, 0 far .. 1 on you, or < 0 */ riders: number; over: boolean };

// ---------- the mix (linear gains before the master) ----------
const MASTER = 3.2;          // into the limiter (ceiling -1.7 dBFS)
const BED = 0.011;           // the field: low murmur and far shots, ~20 dB under everything you must hear
const OWN = [1.0, 1.0, 1.0];  // rifles, machine gun, cannon: the top of the ladder
const FOE = 0.16;            // their volley (many far muskets): well under your rifles
const THEIR_GUN = 0.24, SHELL = 0.24, LANDED = 0.13, CRASH = 0.3;
const BLOW = 0.45;           // your caught volley / shell / riders landing on them
const READY = [0.6, 0.42, 0.28];   // the loaded cues: >= 6 dB over the field, never masked
const READY_DUCK = 0.56, READY_DUCK_S = 0.3, OWN_TAIL_DUCK = 0.3, WARN_DUCK = 0.5;  // the field (and their side's sounds) step aside -5 dB for 300 ms, the tail of your own last shot or blow -10 dB
const WARN = { volley: 0.12, gun: 0.15, riders: 0.15, breaking: 0.13 };
const LEAD = { volley: 1.3, gun: 3.2, riders: 99, breaking: 99 };   // how early each warning starts (s): the gun's aim tone fills whatever aim time the game gives it (3 s in the calm battle, 1.7 s with ?fast); riders and breaking start when called
const AGAIN = { volley: 0, gun: 0, riders: 3, breaking: 10 };       // at most once in this many seconds
const CAPTURE = 0.22;        // their cannon dragged home after a win
const RING = 0.05, NOW = 0.11, SOON = 0.22, DRY = 0.3;
const HELD_DUCK = 0.18;      // the world while you hold time: -15 dB, dark

const LIMITER = `registerProcessor('arms-limiter', class extends AudioWorkletProcessor {
  constructor() { super(); this.n = Math.round(sampleRate * 0.004); this.d = [new Float32Array(this.n), new Float32Array(this.n)]; this.i = 0; this.g = 1; this.hold = 1; this.hc = 0;
    this.h = [new Float32Array(3), new Float32Array(3)]; this.ceil = 0.822; this.clamp = 0.85; this.att = Math.exp(-5 / this.n); this.rel = Math.exp(-1 / (sampleRate * 0.06)); }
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
/** formants (Hz) of the officer's vowels: no real language, only the shape of an order */
const VOWEL = { o: [520, 880, 2500], a: [760, 1250, 2600], e: [480, 1850, 2600] } as const;

export class ArmSound {
  /** how often each method was called (the page's smoke test reads it): window.__armsnd.calls */
  calls: Record<string, number> = {};
  /** resolves when the limiter and the recordings are in (the game never waits for it) */
  loaded: Promise<void> = Promise.resolve();
  muted = false;
  private c: BaseAudioContext | null = null;
  private master!: GainNode; private mix!: GainNode; private own!: GainNode; private cue!: GainNode; private warn!: GainNode; private foe!: GainNode; private foeDuck!: GainNode; private world!: GainNode; private worldLp!: BiquadFilterNode; private bed!: GainNode; private bedDuck!: GainNode; private room!: GainNode; private sub!: GainNode;
  private noise!: AudioBuffer; private drive!: Float32Array<ArrayBuffer>;
  private clips: Partial<Record<Pool, (Clip | undefined)[]>> = {}; private last: Partial<Record<Pool, number>> = {};
  private isHeld = false; private heldV: { g: GainNode; o: AudioScheduledSourceNode[] } | null = null;
  private ringV: { g: GainNode; f1: BiquadFilterNode; f2: BiquadFilterNode; lfo: OscillatorNode; am: GainNode; miss: number; green: boolean; on: boolean } | null = null;
  private warnAt: Record<Early, number> = { volley: -99, gun: -99, riders: -99, breaking: -99 }; private armed: Record<Early, boolean> = { volley: true, gun: true, riders: true, breaking: true };
  private gunV: { g: GainNode; o: AudioScheduledSourceNode[]; end: number } | null = null;
  private whistle: { g: GainNode; f: BiquadFilterNode; f2: BiquadFilterNode } | null = null;
  private herd: { g: GainNode; next: number; k: number } | null = null;
  private lastFire = -9; private lastBlow = -9; private lastReady = -9; private nextPop = 0; private lastNow = -9; private lastDry = -9; private lastSoon = -9; private duckUntil = 0; private ended = false;

  constructor() { (globalThis as unknown as { __armsnd?: ArmSound }).__armsnd = this; }
  private count(k: string) { this.calls[k] = (this.calls[k] ?? 0) + 1; }

  /** call from inside the first tap: a phone only lets sound start from a touch */
  wake() { this.count('wake'); const c0 = this.c as AudioContext | null; if (c0) { if (c0.state !== 'running' && c0.resume) void c0.resume(); return; }
    const A = window.AudioContext ?? (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext; if (!A) return; const c = new A({ latencyHint: 'interactive' }); this.build(c, c.destination); }

  /** the whole chain into dest (the renderer calls this with an OfflineAudioContext) */
  build(c: BaseAudioContext, dest: AudioNode) {
    this.c = c; const sr = c.sampleRate, nb = (this.noise = c.createBuffer(1, sr * 8, sr)), d = nb.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    this.drive = new Float32Array(1024); for (let i = 0; i < 1024; i++) { const x = i / 511.5 - 1; this.drive[i] = Math.tanh(4 * x) / Math.tanh(4); }
    // the end of the chain: mix -> glue -> 11 kHz -> master -> limiter -> out. Until the worklet is in, a hard compressor and a soft clip hold the line
    const glue = c.createDynamicsCompressor(); glue.threshold.value = -20; glue.knee.value = 10; glue.ratio.value = 1.6; glue.attack.value = 0.01; glue.release.value = 0.25;
    this.mix = this.gain(1, glue); this.master = this.gain(this.muted ? 0 : MASTER); glue.connect(this.filter('lowpass', 11000, 0.6, this.master));
    const safe = c.createDynamicsCompressor(); safe.threshold.value = -4; safe.knee.value = 0; safe.ratio.value = 20; safe.attack.value = 0.001; safe.release.value = 0.12; const clip = c.createWaveShaper(), cv = new Float32Array(1024); for (let i = 0; i < 1024; i++) { const x = i / 511.5 - 1; cv[i] = 0.84 * Math.tanh(x * 1.2) / Math.tanh(1.2); } clip.curve = cv; safe.connect(clip); clip.connect(dest); this.master.connect(safe);
    const worklet = c.audioWorklet && typeof AudioWorkletNode !== 'undefined' ? c.audioWorklet.addModule(URL.createObjectURL(new Blob([LIMITER], { type: 'application/javascript' }))).then(() => { const l = new AudioWorkletNode(c, 'arms-limiter', { outputChannelCount: [2] }); l.connect(dest); this.master.disconnect(); this.master.connect(l); }).catch(() => undefined) : Promise.resolve();
    // buses: your own (weapons, blows) and the cues sit outside the world, which a hold darkens and drops
    this.own = this.gain(1, this.mix); this.cue = this.gain(1, this.mix); this.warn = this.gain(1, this.mix);   // warnings on their own bus, so a loaded cue can step over them
    this.worldLp = this.filter('lowpass', 16000, 0.5, this.mix); this.world = this.gain(1, this.worldLp);
    this.foeDuck = this.gain(1, this.world); this.foe = this.gain(1, this.foeDuck); this.bedDuck = this.gain(1, this.world); this.bed = this.gain(1, this.bedDuck);
    this.sub = this.gain(0.35, this.filter('lowpass', 150, 0.7, this.mix));
    // the field answers: a short noise tail, kept out of the mud
    const ir = c.createBuffer(2, sr * 2.2, sr); for (let k = 0; k < 2; k++) { const x = ir.getChannelData(k); let lp = 0; for (let i = 0; i < x.length; i++) { const t = i / sr; lp += (Math.random() * 2 - 1 - lp) * (0.5 * Math.exp(-t * 1.8) + 0.04); x[i] = lp * Math.exp(-t * 2.4) * (t < 0.03 ? t / 0.03 : 1); } }
    const conv = c.createConvolver(); conv.buffer = ir; conv.connect(this.gain(0.8, this.filter('highpass', 260, 0.7, this.mix))); this.room = this.gain(0.5, conv);
    // the bed: a low murmur of two armies, breathing slowly, and the wind over the fields (the far shots are scheduled in field())
    { const g = this.gain(BED, this.bed), f = this.filter('bandpass', 520, 0.8, g), s = this.loop(0.5); const lp = this.filter('lowpass', 1100, 0.7, f); s.connect(lp); const l = c.createOscillator(), lg = this.gain(BED * 0.4); l.frequency.value = 0.09; l.connect(lg); lg.connect(g.gain); l.start();
      const w = this.gain(BED * 0.35, this.bed), wf = this.filter('bandpass', 1700, 0.6, w); this.loop(0.9).connect(wf); const l2 = c.createOscillator(), l2g = this.gain(500); l2.frequency.value = 0.053; l2.connect(l2g); l2g.connect(wf.frequency); l2.start();
      this.loop(0.25).connect(this.gain(BED * 2, this.filter('lowpass', 160, 0.7, this.bed))); }
    this.nextPop = c.currentTime + 0.6;
    this.loaded = Promise.all([worklet, this.load(c)]).then(() => undefined);
  }

  // ---------- the recordings ----------
  private load(c: BaseAudioContext) {
    const jobs: Promise<void>[] = [];
    for (const p of Object.keys(POOLS) as Pool[]) { const nums = POOLS[p], arr: (Clip | undefined)[] = (this.clips[p] = new Array(nums.length).fill(undefined));
      nums.forEach((n, i) => jobs.push(fetch(`${DIR}${p}_${n}.mp3`).then((r) => (r.ok ? r.arrayBuffer() : Promise.reject(new Error(String(r.status))))).then((a) => new Promise<AudioBuffer>((res, rej) => { void c.decodeAudioData(a, res, rej); })).then((b) => { const x = b.getChannelData(0); let pk = 0; for (let k = 0; k < x.length; k++) pk = Math.max(pk, Math.abs(x[k])); let on = 0; while (on < x.length && Math.abs(x[on]) < pk * 0.05) on++; arr[i] = { b, on: Math.max(0, on / b.sampleRate - 0.002) }; }).catch(() => undefined))); }
    return Promise.all(jobs);
  }
  /** a different take each time, never the one just played */
  private pick(p: Pool): Clip | null { const a = this.clips[p]; if (!a) return null; const have = a.map((x, i) => (x ? i : -1)).filter((i) => i >= 0); if (!have.length) return null; let i = have[Math.floor(Math.random() * have.length)]; if (have.length > 1 && i === this.last[p]) i = have[(have.indexOf(i) + 1) % have.length]; this.last[p] = i; return a[i]!; }
  /** one recorded layer, with a short fade in so no take starts on a click. false if it has not loaded */
  private play(p: Pool, t: number, o: Opt) {
    const k = o.only !== undefined ? this.clips[p]?.[o.only] ?? null : this.pick(p); if (!k) return false; if (o.vol < 1e-4) return true;
    const c = this.c!, s = c.createBufferSource(), rate = o.rate ?? 1; s.buffer = k.b; s.playbackRate.value = rate;
    let x: AudioNode = s; if (o.hp) { const f = this.filter('highpass', o.hp, 0.7); x.connect(f); x = f; } if (o.lp) { const f = this.filter('lowpass', o.lp, 0.6); x.connect(f); x = f; }
    const g = c.createGain(), att = o.att ?? 0.003, len = o.dur ?? (k.b.duration - k.on - (o.off ?? 0)) / rate, fade = Math.min(len * 0.9, Math.max(0.08, len * 0.4)); g.gain.value = 0; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(o.vol, t + att); g.gain.setValueAtTime(o.vol, t + Math.max(att, len - fade)); g.gain.exponentialRampToValueAtTime(o.vol * 0.001, t + len); x.connect(g);   // the fade out is >= 80 ms: a take is let go, never cut
    const out = this.pan(g, o.pan ?? rnd(-0.2, 0.2)); out.connect(o.to ?? this.own); if (o.wet) out.connect(this.gain(o.wet, this.room));
    s.start(t, Math.min(k.b.duration - 0.01, k.on + (o.off ?? 0))); s.stop(t + len + 0.05); return true;
  }

  // ---------- synthesis ----------
  private gain(v: number, to?: AudioNode) { const g = this.c!.createGain(); g.gain.value = v; if (to) g.connect(to); return g; }
  private filter(t: BiquadFilterType, f: number, q: number, to?: AudioNode) { const b = this.c!.createBiquadFilter(); b.type = t; b.frequency.value = f; b.Q.value = q; if (to) b.connect(to); return b; }
  private pan(x: AudioNode, p: number): AudioNode { const c = this.c!; if (!c.createStereoPanner) return x; const s = c.createStereoPanner(); s.pan.value = Math.max(-1, Math.min(1, p)); x.connect(s); return s; }
  private loop(rate: number) { const s = this.c!.createBufferSource(); s.buffer = this.noise; s.loop = true; s.playbackRate.value = rate; s.start(0, Math.random() * 7); return s; }
  private env(p: AudioParam, t: number, vol: number, att: number, dur: number) { p.value = 0; p.setValueAtTime(0, t);   // a fresh gain starts at 1: hold it at 0 until its time, so no sample slips through at full level
    p.linearRampToValueAtTime(vol, t + att); p.exponentialRampToValueAtTime(Math.max(1e-6, vol * 0.001), t + dur); }
  /** move a param smoothly from wherever it is now */
  private glide(p: AudioParam, v: number, t: number, tau: number) { const q = p as AudioParam & { cancelAndHoldAtTime?: (t: number) => void }; if (q.cancelAndHoldAtTime) q.cancelAndHoldAtTime(t); else { p.cancelScheduledValues(t); p.setValueAtTime(p.value, t); } p.setTargetAtTime(v, t, tau); }
  /** a burst of filtered noise, its filter sweeping f0 -> f1 */
  private burst(t: number, vol: number, dur: number, type: BiquadFilterType, f0: number, f1: number, q = 0.8, to: AudioNode = this.own, pan = 0, wet = 0.2, att = 0.002) { const c = this.c!, s = c.createBufferSource(), g = c.createGain(); s.buffer = this.noise; this.env(g.gain, t, vol, att, dur); const f = this.filter(type, f0, q, g); f.frequency.setValueAtTime(f0, t); f.frequency.exponentialRampToValueAtTime(Math.max(30, f1), t + dur); s.connect(f); const o = this.pan(g, pan); o.connect(to); if (wet) o.connect(this.gain(wet, this.room)); s.start(t, Math.random() * 3); s.stop(t + dur + 0.05); }
  private tone(t: number, vol: number, dur: number, f0: number, f1: number, type: OscillatorType = 'sine', to: AudioNode = this.cue, att = 0.004, wet = 0.15, pan = 0) { const c = this.c!, o = c.createOscillator(), g = c.createGain(); o.type = type; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(Math.max(20, f1), t + dur); this.env(g.gain, t, vol, att, dur); o.connect(g); const out = this.pan(g, pan); out.connect(to); if (wet) out.connect(this.gain(wet, this.room)); o.start(t); o.stop(t + dur + 0.05); }
  /** a falling low sine: clean to the sub for headphones, and through a saturator into 190 Hz-2.4 kHz so a phone hears its harmonics */
  private thump(t: number, vol: number, f0: number, f1: number, dur: number, to: AudioNode = this.own, hp = 190, lpf = 2400) {
    const c = this.c!, o = c.createOscillator(); o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + dur);
    const gs = c.createGain(); this.env(gs.gain, t, vol, 0.004, dur); o.connect(gs); gs.connect(this.sub);
    const ws = c.createWaveShaper(); ws.curve = this.drive; const pre = c.createGain(); this.env(pre.gain, t, 1, 0.003, dur); o.connect(pre); pre.connect(ws); const f = this.filter('highpass', hp, 0.8), lp = this.filter('lowpass', lpf, 0.6), g = this.gain(vol * 0.6); ws.connect(f); f.connect(lp); lp.connect(g); g.connect(to);
    o.start(t); o.stop(t + dur + 0.05);
  }
  /** a soft clip into dest: drive x into tanh(2.2x), out at most `out` (dense, not just tall) */
  private squash(dest: AudioNode, drive: number, out: number) { const c = this.c!, w = c.createWaveShaper(), cv = new Float32Array(1024); for (let i = 0; i < 1024; i++) { const x = i / 511.5 - 1; cv[i] = Math.tanh(2.2 * x) / Math.tanh(2.2); } w.curve = cv; w.oversample = '4x'; const i = this.gain(drive, w); w.connect(this.gain(out, dest)); return i; }
  /** a struck piece of steel: a noise tick ringing a few narrow resonances (the mechanical cues) */
  private strike(t: number, vol: number, freqs: number[], decay: number, to: AudioNode = this.cue, pan = 0, q = 16, tick = 0.004) {
    const c = this.c!, s = c.createBufferSource(); s.buffer = this.noise; const ex = this.gain(0); ex.gain.setValueAtTime(0, t); ex.gain.linearRampToValueAtTime(1, t + 0.0015); ex.gain.exponentialRampToValueAtTime(0.001, t + Math.max(0.003, tick)); s.connect(ex);
    decay = Math.max(0.08, decay); const out = c.createGain(); this.env(out.gain, t, vol, 0.002, decay);   // >= 80 ms: a click that rings out, never one that is cut off
    freqs.forEach((f, i) => { const b = this.filter('bandpass', f, q * (1 + i * 0.2)); ex.connect(b); b.connect(this.gain(q * 0.35 / (1 + i * 0.5), out)); });   // a narrow band passes little of a tick: q * 0.35 gives it back
    const hi = this.filter('highpass', 2500, 0.7); ex.connect(hi); hi.connect(this.gain(0.12, out));   // the contact itself
    const o = this.pan(out, pan); o.connect(to); o.connect(this.gain(0.08, this.room)); s.start(t, Math.random() * 3); s.stop(t + decay + 0.05);
    this.burst(t, vol * 0.3, decay, 'bandpass', freqs[0], freqs[0] * 0.85, 2.5, to, pan, 0.05, 0.002);   // the metal's own short ring after the tick, so a click dies away and is never cut off
  }
  /** one brass voice (horn, bugle, alarm): saw through a low-pass that opens with the breath */
  private brass(t: number, vol: number, f: number, dur: number, to: AudioNode = this.cue, bright = 2600, pan = 0, f1 = f) {
    const c = this.c!, o = c.createOscillator(), o2 = c.createOscillator(); o.type = 'sawtooth'; o2.type = 'sawtooth'; o.frequency.setValueAtTime(f * 0.97, t); o.frequency.linearRampToValueAtTime(f, t + 0.05); o.frequency.linearRampToValueAtTime(f1, t + dur); o2.frequency.setValueAtTime(f * 1.004, t); o2.frequency.linearRampToValueAtTime(f1 * 1.004, t + dur);
    const vib = c.createOscillator(), vg = this.gain(f * 0.008); vib.frequency.value = 5.2; vib.connect(vg); vg.connect(o.frequency); vg.connect(o2.frequency);
    const lp = this.filter('lowpass', 500, 1.2); lp.frequency.setValueAtTime(500, t); lp.frequency.linearRampToValueAtTime(bright, t + 0.07); lp.frequency.setTargetAtTime(bright * 0.7, t + 0.1, dur * 0.5);
    const g = this.gain(0); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol, t + 0.035); g.gain.setTargetAtTime(vol * 0.75, t + 0.06, 0.1); g.gain.setValueAtTime(vol * 0.75, t + dur - 0.06); g.gain.linearRampToValueAtTime(0, t + dur);
    o.connect(lp); o2.connect(lp); lp.connect(g); const out = this.pan(g, pan); out.connect(to); out.connect(this.gain(0.35, this.room)); for (const x of [o, o2, vib]) { x.start(t); x.stop(t + dur + 0.05); }
  }
  /** an officer's order, far off: two syllables, no real words, sawtooth voice through formants */
  private shout(t: number, vol: number, pan = 0, to: AudioNode = this.cue) {
    const c = this.c!; const syl: [number, number, keyof typeof VOWEL, number, number][] = [[0, 0.16, 'o', 175, 190], [0.22, 0.4, 'a', 215, 150]];
    for (const [d, len, v, f0, f1] of syl) { const t0 = t + d; this.burst(t0 - 0.03, vol * 0.5, 0.06, 'bandpass', 1600, 1300, 1.2, to, pan, 0.2);   // the breath before it
      const o = c.createOscillator(); o.type = 'sawtooth'; o.frequency.setValueAtTime(f0, t0); o.frequency.linearRampToValueAtTime(f0 * 1.08, t0 + len * 0.3); o.frequency.exponentialRampToValueAtTime(f1, t0 + len); const vib = c.createOscillator(), vg = this.gain(f0 * 0.025); vib.frequency.value = 6.3; vib.connect(vg); vg.connect(o.frequency);
      const ws = c.createWaveShaper(); ws.curve = this.drive; const pre = this.gain(0.5); o.connect(pre); pre.connect(ws); const g = this.gain(0); g.gain.setValueAtTime(0, t0); g.gain.linearRampToValueAtTime(vol, t0 + 0.03); g.gain.setTargetAtTime(vol * 0.8, t0 + 0.05, 0.08); g.gain.setValueAtTime(vol * 0.8, t0 + len - 0.06); g.gain.linearRampToValueAtTime(0, t0 + len);
      VOWEL[v].forEach((f, i) => { const b = this.filter('bandpass', f, 7 + i * 2); ws.connect(b); b.connect(this.gain([1, 0.7, 0.35][i], g)); });
      const n = c.createBufferSource(); n.buffer = this.noise; const nb = this.filter('bandpass', VOWEL[v][1], 3); n.connect(nb); nb.connect(this.gain(0.12, g));
      const out = this.pan(g, pan); out.connect(to); out.connect(this.gain(0.5, this.room)); for (const x of [o, vib, n]) { x.start(t0); x.stop(t0 + len + 0.05); } }
  }
  /** the world steps aside for a moment (a loaded cue, a warning) */
  private duck(t: number, depth: number, hold: number, all = false) { if (t + hold < this.duckUntil) return; this.duckUntil = t + hold; const own = all && t - Math.max(this.lastFire, this.lastBlow) >= 0.12;   // a loaded cue also steps over the tail of your own last shot (never over its front)
    for (const [g, k] of [[this.bedDuck.gain, depth], [this.foeDuck.gain, all ? depth : Math.sqrt(depth)], ...(all ? [[this.warn.gain, WARN_DUCK]] as const : []), ...(own ? [[this.own.gain, OWN_TAIL_DUCK]] as const : [])] as const) { this.glide(g, k, t, 0.012); g.setTargetAtTime(1, t + hold, 0.08); } }
  private get at() { return this.c!.currentTime + 0.005; }

  // ---------- your weapons ----------
  /** your weapon i fires: 0 rifles (crisp ragged crack, upper-mid), 1 machine gun (a fast even rattle: its rhythm is its name), 2 cannon (deep boom, crack in front, rolling tail) */
  fire(i: number, pan = 0) { this.count(`fire${i}`); if (!this.c) return; const t = this.at, v = OWN[i] ?? OWN[0]; this.lastFire = t; if (this.own.gain.value < 1) this.glide(this.own.gain, 1, t, 0.005);
    if (i === 0) {   // a ragged volley of eight rifles in 140 ms: bright cracks, little body, driven into a soft clip so they are dense, not just tall
      const sq = this.squash(this.own, 3, 0.55);
      for (let k = 0; k < 8; k++) { const tk = t + (k ? rnd(0.012, 0.14) : 0), p = pan + rnd(-0.5, 0.5), a = k ? rnd(0.55, 0.85) : 1;
        if (!this.play('musket', tk, { vol: v * 0.5 * a, rate: rnd(1.0, 1.18), hp: 700, pan: p, wet: 0.25, dur: 0.3, to: sq })) this.burst(tk, v * 0.45 * a, 0.09, 'bandpass', 2600, 1500, 0.9, sq, p, 0.3);
        this.burst(tk, v * 0.55 * a, 0.028, 'bandpass', 3400, 2600, 1.1, sq, p, 0.1, 0.001); }
      this.burst(t + 0.05, v * 0.12, 0.5, 'bandpass', 1800, 900, 0.8, this.own, pan, 0.4, 0.04);   // the crack rolling off the field
    } else if (i === 1) {   // 12 rounds at 11 a second, even: you hear it is the gun before you see it; the reports through a soft clip, so each round is dense
      const sq = this.squash(this.own, 3, 0.5);
      for (let k = 0; k < 12; k++) { const tk = t + k * 0.088 + rnd(-0.003, 0.003), a = k === 0 ? 1 : 0.8 + 0.2 * Math.sin(k * 2.1), p = pan + 0.15 * Math.sin(k);
        this.burst(tk, v * 0.9 * a, 0.035, 'bandpass', 1500, 1100, 1.3, sq, p, 0.12, 0.001);   // the report
        if (!this.play('crack', tk, { vol: v * 0.45 * a, rate: rnd(0.78, 0.86), hp: 600, lp: 3200, pan: p, dur: 0.07, to: sq })) this.burst(tk, v * 0.4 * a, 0.08, 'bandpass', 900, 700, 1, sq, p, 0.1);
        this.thump(tk, v * 0.35 * a, 150, 90, 0.06, this.own, 300);
        this.strike(tk + 0.012, v * 0.04, [4300, 5600], 0.02, this.own, p, 10); }   // the action cycling
      this.burst(t + 0.1, v * 0.1, 1.3, 'bandpass', 1200, 700, 0.8, this.own, pan, 0.4, 0.2);
    } else {   // the field gun: crack, boom, and its roll across the fields for ~1.6 s
      this.burst(t, v * (this.clips.cannon?.some(Boolean) ? 0.3 : 0.2), 0.035, 'bandpass', 2400, 1800, 0.9, this.own, pan, 0.2, 0.001);
      this.burst(t, v * 1.1, 0.7, 'bandpass', 620, 380, 1.1, this.own, pan, 0.3, 0.004);   // the boom's body where a phone still plays it (400-900 Hz)
      if (!this.play('cannon', t, { vol: v * 1.8, rate: rnd(0.8, 0.88), hp: 250, lp: 1700, pan, wet: 0.4 })) { this.burst(t, v * 1.4, 0.9, 'lowpass', 900, 250, 0.7, this.own, pan, 0.4); this.burst(t, v * 1.6, 0.5, 'bandpass', 800, 420, 0.9, this.own, pan, 0.3, 0.003); this.burst(t, v * 1.2, 0.15, 'bandpass', 950, 600, 1, this.own, pan, 0.2, 0.002); }
      this.thump(t, v * 2, 58, 38, 0.9, this.own, 180, 1200); this.thump(t + 0.004, v * 1.0, 117, 70, 0.6, this.own, 250, 1200);
      const s = this.c.createBufferSource(); s.buffer = this.noise; const f = this.filter('bandpass', 700, 1.6); f.frequency.setValueAtTime(800, t + 0.1); f.frequency.exponentialRampToValueAtTime(320, t + 1.8); const g = this.gain(0); g.gain.setValueAtTime(0, t + 0.05); g.gain.linearRampToValueAtTime(v * 0.42, t + 0.35); g.gain.exponentialRampToValueAtTime(v * 0.001, t + 1.9);
      const fl = this.c.createOscillator(), flg = this.gain(v * 0.12); fl.frequency.value = 7; fl.connect(flg); flg.connect(g.gain); s.connect(f); f.connect(g); g.connect(this.pan(this.gain(1, this.own), -pan)); g.connect(this.gain(0.5, this.room)); s.start(t, Math.random() * 3); s.stop(t + 2); fl.start(t); fl.stop(t + 2);
      this.duck(t, 0.5, 0.5);
    } }
  /** weapon i is loaded again: short, mechanical, pitched apart (rifle high, machine gun middle, cannon low with a bell). The field steps aside */
  ready(i: number) { this.count(`ready${i}`); if (!this.c) return; const t = Math.max(this.at, this.lastReady + 0.28), v = READY[i] ?? READY[0]; this.lastReady = t; this.duck(t, READY_DUCK, READY_DUCK_S, true);   // on the glow; two weapons ready at once are told apart 0.28 s apart. Over your own last shot or blow, its tail steps aside 10 dB
    if (i === 0) {   // rifle bolt: click (up), clack (back), snap (home)
      this.strike(t, v, [3300, 4900, 6400], 0.045, this.cue, 0.2); this.strike(t + 0.085, v * 0.95, [3100, 4600], 0.06, this.cue, 0.15); this.strike(t + 0.16, v * 1.1, [3500, 5200], 0.05, this.cue, 0.2);
    } else if (i === 1) {   // machine gun: the belt ratchets in, the handle is drawn and slams home
      for (let k = 0; k < 3; k++) this.strike(t + k * 0.032, v * 0.6, [1800, 2500], 0.025, this.cue, -0.2, 8);
      this.burst(t + 0.12, v * 0.8, 0.09, 'bandpass', 1100, 2000, 2.5, this.cue, -0.2, 0.05, 0.03);   // the handle drawn back
      this.strike(t + 0.22, v * 2.2, [1500, 1950], 0.11, this.cue, -0.2, 7); this.burst(t + 0.22, v * 0.8, 0.07, 'bandpass', 1700, 1400, 2, this.cue, -0.2, 0.08, 0.002);   // and slammed home
      for (let k = 0; k < 4; k++) this.strike(t + 0.36 + k * 0.05, v * (0.35 - k * 0.06), [2000, 2700], 0.03, this.cue, -0.2, 8);   // the belt settling
    } else {   // cannon: the breech swings shut (a heavy clang) and a soft bell says ready
      if (!this.play('metal', t, { vol: v * 0.9, rate: 0.62, only: 0, hp: 400, lp: 1800, to: this.cue, dur: 0.6, pan: 0 })) this.strike(t, v * 1.1, [620, 1130, 1710, 2380], 0.5, this.cue, 0, 22);
      this.strike(t, v * 0.6, [880, 1460], 0.18, this.cue, 0, 9); this.thump(t, v * 0.5, 180, 120, 0.12, this.cue, 300);
      if (!this.play('bell', t + 0.14, { vol: v * 0.5, rate: 0.75, only: 0, lp: 1900, to: this.cue, dur: 0.9, pan: 0 })) this.tone(t + 0.14, v * 0.3, 0.9, 1047, 1047);
      this.tone(t + 0.14, v * 0.16, 0.8, 1047, 1046, 'sine', this.cue, 0.006);
    } }
  /** a tap on weapon i while it reloads: a small dry click */
  dry(i: number) { this.count(`dry${i}`); if (!this.c) return; const t = this.at; if (t - this.lastDry < 0.12) return; this.lastDry = t; this.strike(t, DRY, [[2600, 3800], [1900, 2700], [1300, 1900]][i] ?? [2600], 0.03, this.cue, 0, 6); }

  // ---------- the catch ----------
  /** every frame: the catch ring closing, p 0..1 (p < 0: no ring); green once a stop would hold. A rising hum, steady and bright on green */
  ring(p: number, green: boolean) { this.count('ring'); if (!this.c) return; const c = this.c, t = c.currentTime;
    if (!this.ringV) { const g = this.gain(0, this.cue), f1 = this.filter('bandpass', 500, 9), f2 = this.filter('bandpass', 750, 9), am = this.gain(1, g), lfo = c.createOscillator(), lg = this.gain(0.45); this.loop(1).connect(f1); this.loop(1.3).connect(f2); f1.connect(am); f2.connect(this.gain(0.7, am)); lfo.frequency.value = 4; lfo.connect(lg); lg.connect(am.gain); lfo.start(); this.ringV = { g, f1, f2, lfo, am, miss: 0, green: false, on: false }; }
    const r = this.ringV; r.miss = 0; if (p < 0 || this.isHeld || this.ended) { if (r.on) { this.glide(r.g.gain, 0, t, 0.05); r.on = false; } r.green = false; return; }
    const k = Math.max(0, Math.min(1, p)), f = green ? 1500 : 480 + 900 * k; r.on = true;
    r.f1.frequency.setTargetAtTime(f, t, 0.03); r.f2.frequency.setTargetAtTime(f * 1.5, t, 0.03); r.lfo.frequency.setTargetAtTime(green ? 0.5 : 4 + 9 * k, t, 0.05); r.g.gain.setTargetAtTime(RING * (green ? 0.7 : 0.25 + 0.75 * Math.pow(k, 1.5)), t, 0.04);
    if (green && !r.green) this.now_(); r.green = green; }
  /** the ring has just turned green: a bright clear ping (ring() calls it itself) */
  now() { this.now_(); }
  private now_() { this.count('now'); if (!this.c) return; const t = this.at; if (t - this.lastNow < 0.35) return; this.lastNow = t;
    if (!this.play('bell', t, { vol: NOW * 0.6, rate: 2.0, only: 1, to: this.cue, dur: 0.45 })) this.tone(t, NOW * 0.4, 0.45, 2637, 2637);
    this.tone(t, NOW * 0.45, 0.4, 2637, 2637, 'sine', this.cue, 0.002); this.tone(t, NOW * 0.2, 0.25, 5274, 5274, 'sine', this.cue, 0.002); this.strike(t, NOW * 0.1, [6200], 0.03, this.cue, 0, 8); }
  /** a stop or a send tried too soon: a dull thud */
  tooSoon() { this.count('tooSoon'); if (!this.c) return; const t = this.at; if (t - this.lastSoon < 0.25) return; this.lastSoon = t;
    this.thump(t, SOON, 160, 85, 0.22, this.cue, 250); this.burst(t, SOON * 0.6, 0.12, 'lowpass', 900, 350, 0.8, this.cue, 0, 0.05); this.tone(t, SOON * 0.35, 0.2, 420, 300, 'triangle', this.cue, 0.004, 0.05); }

  /** time held (a caught volley, a held shell or riders): the world drops 15 dB behind a dark filter, a cold air hangs; your own cues stay clear */
  held(on: boolean) { if (on === this.isHeld || !this.c) return; this.isHeld = on; this.count(on ? 'held' : 'release'); const c = this.c, t = c.currentTime;
    this.glide(this.world.gain, on ? HELD_DUCK : 1, t, on ? 0.03 : 0.12); this.glide(this.worldLp.frequency, on ? 650 : 16000, t, on ? 0.04 : 0.15);
    if (on) { this.burst(t, 0.12, 0.3, 'bandpass', 4200, 700, 1.4, this.cue, 0, 0.3, 0.01); this.thump(t, 0.12, 90, 50, 0.3, this.cue, 250);   // time sucked in
      const g = this.gain(0, this.cue), f = this.filter('bandpass', 5200, 3, g), s = this.loop(1.1); s.connect(f); const f2 = this.filter('bandpass', 2350, 6, g), s2 = this.loop(0.7); s2.connect(f2); const l = c.createOscillator(), lg = this.gain(0.006); l.frequency.value = 0.8; l.connect(lg); lg.connect(g.gain); l.start(); g.gain.setTargetAtTime(0.012, t + 0.1, 0.2); this.heldV = { g, o: [s, s2, l] };
      if (this.gunV) this.cancelGun(t); }
    else { this.burst(t, 0.07, 0.22, 'bandpass', 700, 3600, 1.2, this.cue, 0, 0.3, 0.05);   // let go
      const h = this.heldV; if (h) { this.glide(h.g.gain, 0, t, 0.05); for (const o of h.o) o.stop(t + 0.4); this.heldV = null; } } }

  // ---------- dangers ----------
  /** a danger coming in secondsAhead s. Call it every frame with the time left (or once): each warning starts when the threat is close enough,
   *  once per threat. volley: their line making ready (drum roll, an officer's shout); gun: their gun taking aim (a rising traverse that ends on the shot;
   *  a large value cancels it); riders: their charge starts (horn, the ground rumbling); breaking: your line breaking (a low pulsing alarm, at most once in 10 s) */
  early(kind: Early, secondsAhead: number) { if (!this.c || this.ended) return; const t = this.at, s = secondsAhead;
    if (kind === 'volley' || kind === 'gun') { if (this.isHeld) return; if (s > LEAD[kind] + 0.2) { this.armed[kind] = true; if (kind === 'gun' && this.gunV && t < this.gunV.end - 0.1) this.cancelGun(t); return; } if (!this.armed[kind] || s < 0.3 || s > LEAD[kind]) return; }
    else if (t - this.warnAt[kind] < AGAIN[kind]) return;
    this.armed[kind] = false; this.warnAt[kind] = t; this.count(`early_${kind}`);
    if (kind === 'volley') { const v = WARN.volley, len = Math.max(0.3, s - 0.08), n = Math.floor(len * 17);   // the roll swells to the shout; the shout ends before they fire
      for (let k = 0; k < n; k++) { const tk = t + k / 17, a = (0.5 + 0.5 * k / Math.max(1, n - 1)) * (k % 2 ? 0.8 : 1); this.burst(tk, v * a, 0.055, 'bandpass', 2300, 1800, 0.7, this.warn, 0.3, 0.15, 0.001); this.burst(tk, v * a * 0.5, 0.04, 'bandpass', 600, 450, 1.2, this.warn, 0.3, 0); }
      this.shout(t + Math.max(0.05, s - 0.72), v * 0.9, 0.35, this.warn); this.duck(t, 0.7, len);
    } else if (kind === 'gun') { const v = WARN.gun, len = Math.max(0.4, s), g = this.gain(0, this.warn), o: AudioScheduledSourceNode[] = [];   // traverse: the gear ratchets faster, a whine rises; all of it through g, so a cancel silences it
      g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.55, t + 0.06); g.gain.linearRampToValueAtTime(1, t + len); g.gain.setTargetAtTime(0, t + len, 0.03);
      const nz = this.loop(1), wg = this.gain(v * 0.9, g), wf = this.filter('bandpass', 650, 8, wg); wf.frequency.setValueAtTime(650, t); wf.frequency.exponentialRampToValueAtTime(1700, t + len); nz.connect(wf); const wf2 = this.filter('bandpass', 1300, 8, this.gain(0.6, wg)); wf2.frequency.setValueAtTime(1300, t); wf2.frequency.exponentialRampToValueAtTime(3400, t + len); nz.connect(wf2); o.push(nz);
      for (let x = 0; x < len - 0.03;) { this.strike(t + x, v * 0.25, [2600, 3700], 0.02, g, -0.3, 10); x += 1 / (9 + 16 * x / len); }
      this.strike(t, v * 0.3, [900, 1350], 0.12, g, -0.3, 12);   // the trail spike knocked round
      this.gunV = { g, o, end: t + len }; for (const x of o) x.stop(t + len + 0.3);
    } else if (kind === 'riders') { const v = WARN.riders;   // their horn: two short, one long; and the ground begins to shake
      this.brass(t, v, 392, 0.16, this.warn, 2400, -0.4); this.brass(t + 0.2, v, 392, 0.16, this.warn, 2400, -0.4); this.brass(t + 0.4, v * 1.1, 587, 0.6, this.warn, 2800, -0.4, 560);
      if (!this.play('rumble', t, { vol: v * 1.4, hp: 300, lp: 2200, att: 0.8, dur: 3, to: this.foe, pan: -0.3 })) this.burst(t, v * 0.6, 3, 'bandpass', 500, 700, 0.8, this.foe, -0.3, 0.2, 0.8);
      this.duck(t, 0.7, 1);
    } else { const v = WARN.breaking;   // a low alarm, three slow pulses: urgent, not shrill
      for (let k = 0; k < 3; k++) { const tk = t + k * 0.48; this.brass(tk, v, 147, 0.3, this.warn, 1300, 0); this.brass(tk, v * 0.7, 220, 0.3, this.warn, 1300, 0); this.thump(tk, v * 1.1, 110, 70, 0.25, this.warn, 250); }
    } }
  private cancelGun(t: number) { const g = this.gunV; if (!g) return; this.glide(g.g.gain, 0, t, 0.03); for (const o of g.o) try { o.stop(t + 0.2); } catch { /* stopped */ } this.gunV = null; }

  // ---------- what happened ----------
  /** results and the enemy's blows. Fire's events pass straight in (fire, stop, throw, hit, landed, drop, end); firefight.ts adds
   *  theirgun (their cannon fires), shell (it lands on your line, n lost), shellback (your held shell lands on them; gun: it hit their gun),
   *  crash (their riders reach you, n lost), ridersback (the riders you held thrown into their line, n), captured (a win drags their cannon to your side, ~2.6 s),
   *  land (one of your shots lands: w weapon, n down, gun: their gun is down, broke: their charge is broken) */
  event(e: ArmEvent) { this.count(`ev_${e.k}`); if (!this.c) return; const t = this.at, n = e.n ?? 0, pan = Math.max(-0.8, Math.min(0.8, (e.x ?? 0) / 50));
    switch (e.k) {
      case 'fire': {   // their volley: many muskets, far, darker and under your rifles
        for (let k = 0; k < 14; k++) { const tk = t + (k ? rnd(0.01, 0.32) : 0), p = pan + rnd(-0.6, 0.6), a = rnd(0.6, 1); if (!this.play('musket', tk, { vol: FOE * 0.5 * a, rate: rnd(0.82, 0.98), hp: 450, lp: 2600, pan: p, wet: 0.6, dur: 0.35, to: this.foe })) this.burst(tk, FOE * a, 0.1, 'bandpass', 1500, 800, 0.8, this.foe, p, 0.6); }
        this.thump(t, FOE * 0.6, 80, 50, 0.4, this.foe, 250); break; }
      case 'landed': {   // their volley reaches your line: balls zip past, thud into the earth; men cry out
        for (let k = 0; k < 8; k++) { const tk = t + rnd(0, 0.22), p = rnd(-0.8, 0.8); this.burst(tk, LANDED * 0.5, 0.07, 'bandpass', rnd(4200, 5200), 2200, 2, this.foe, p, 0.05); this.burst(tk + 0.03, LANDED * 0.6, 0.06, 'bandpass', 700, 400, 1, this.foe, p, 0.1); }
        for (let k = 0; k < Math.min(3, n); k++) if (!this.play('grunt', t + rnd(0.1, 0.4), { vol: LANDED * 0.6, rate: rnd(0.9, 1.12), pan: rnd(-0.6, 0.6), to: this.foe, wet: 0.3 })) this.brass(t + rnd(0.1, 0.4), LANDED * 0.08, rnd(150, 190), 0.25, this.foe, 900);
        break; }
      case 'stop': if (e.perfect) { const v = 0.09; if (!this.play('bell', t + 0.05, { vol: v, rate: 1.5, only: 1, to: this.cue, dur: 1.2 })) this.tone(t + 0.05, v * 0.4, 1, 1568, 1568); if (!this.play('bell', t + 0.13, { vol: v * 0.7, rate: 2.25, only: 0, to: this.cue, dur: 1 })) this.tone(t + 0.13, v * 0.3, 0.9, 2349, 2349); } break;
      case 'throw': { if (!this.play('whoosh', t, { vol: 0.25, rate: 1.2, hp: 500, to: this.own })) this.burst(t, 0.2, 0.4, 'bandpass', 600, 3000, 1.2, this.own, 0, 0.3, 0.12); this.burst(t, 0.12, 0.35, 'bandpass', 900, 3600, 1.5, this.own, 0, 0.3, 0.1); break; }
      case 'captured': this.captured(t); break;
      case 'hit': this.blow(t, n, e.power ?? 1, pan); break;
      case 'drop': this.tooSoon(); break;
      case 'end': this.end(!!e.won); break;
      case 'theirgun': {   // their field gun, across the fields: darker and smaller than yours
        if (!this.play('cannon', t, { vol: THEIR_GUN, rate: rnd(0.72, 0.8), hp: 300, lp: 2200, pan: 0.3, wet: 0.7, to: this.foe })) this.burst(t, THEIR_GUN * 0.7, 0.9, 'lowpass', 1400, 300, 0.7, this.foe, 0.3, 0.6);
        this.burst(t, THEIR_GUN * 0.3, 0.05, 'bandpass', 1900, 1500, 0.9, this.foe, 0.3, 0.3); this.thump(t, THEIR_GUN * 0.9, 50, 36, 0.8, this.foe, 200); break; }
      case 'shell': {   // their shell lands on your line
        if (!this.play('earth', t, { vol: SHELL, rate: rnd(0.85, 0.95), hp: 300, wet: 0.5, to: this.foe })) this.burst(t, SHELL * 0.45, 0.7, 'lowpass', 2500, 300, 0.7, this.foe, 0, 0.5);
        this.burst(t, SHELL * 0.5, 0.06, 'bandpass', 2900, 2000, 1, this.foe, 0, 0.2); this.thump(t, SHELL * 1.2, 70, 40, 0.6, this.foe, 200);
        for (let k = 0; k < Math.min(3, Math.ceil(n / 5)); k++) this.play('grunt', t + rnd(0.15, 0.5), { vol: SHELL * 0.4, rate: rnd(0.9, 1.1), pan: rnd(-0.6, 0.6), to: this.foe }); break; }
      case 'crash': {   // their riders reach you
        for (let k = 0; k < 10; k++) { const tk = t + rnd(0, 0.35); if (!this.play('hoof', tk, { vol: CRASH * 0.5, rate: rnd(0.6, 0.8), off: rnd(0, 4.5), dur: 0.12, hp: 300, to: this.foe })) this.burst(tk, CRASH * 0.5, 0.08, 'bandpass', 700, 400, 1, this.foe); this.thump(tk, CRASH * 0.3, 110, 70, 0.1, this.foe, 250); }
        for (let k = 0; k < Math.min(3, Math.ceil(n / 4)); k++) this.play('grunt', t + rnd(0.05, 0.4), { vol: CRASH * 0.45, rate: rnd(0.9, 1.1), pan: rnd(-0.6, 0.6), to: this.foe }); break; }
      case 'shellback': { this.blow(t, n, 1.4, pan, true); if (e.gun) this.gunDown(t + 0.05); break; }
      case 'ridersback': { this.blow(t, n, 1.3, pan); this.ridersDown(t, this.own, BLOW); break; }
      case 'land': {   // one of your shots arrives
        if (e.gun) this.gunDown(t); if (e.broke) this.ridersDown(t, this.own, BLOW * 0.8);
        if (!e.gun && !e.broke && n > 0) { const v = 0.08; for (let k = 0; k < Math.min(3, n); k++) this.play('grunt', t + rnd(0.02, 0.3), { vol: v, rate: rnd(0.95, 1.15), pan: rnd(-0.5, 0.5), lp: 3500, to: this.own, wet: 0.4 }); }
        if ((e.w ?? 0) === 2 && !e.gun) { if (!this.play('earth', t, { vol: BLOW * 0.6, rate: 0.9, hp: 300, wet: 0.5 })) this.burst(t, BLOW * 0.5, 0.6, 'lowpass', 2500, 300, 0.7); }
        break; }
    } }
  /** your caught volley (or shell) lands on their line: a tearing impact, earth thrown up, men down */
  private blow(t: number, n: number, power: number, pan: number, big = false) { this.lastBlow = t; const v = BLOW * Math.min(1.25, 0.75 + 0.3 * power);
    for (let k = 0; k < 14; k++) { const tk = t + rnd(0, 0.2), p = pan + rnd(-0.5, 0.5); this.burst(tk, v * 0.55, 0.04, 'bandpass', rnd(2000, 3400), 1400, 1, this.own, p, 0.15, 0.001); }
    if (!this.play('earth', t, { vol: v * (big ? 1.1 : 0.8), rate: rnd(0.85, 1), hp: 300, pan, wet: 0.4 })) this.burst(t, v * 0.8, 0.6, 'lowpass', 2600, 300, 0.7, this.own, pan, 0.4);
    this.thump(t, v * (big ? 1.6 : 1.0), 70, 42, big ? 0.7 : 0.45, this.own, 200);
    for (let k = 0; k < Math.min(4, Math.ceil(n / 3)); k++) this.play('grunt', t + rnd(0.05, 0.45), { vol: v * 0.45, rate: rnd(0.9, 1.15), pan: pan + rnd(-0.5, 0.5), lp: 3800, wet: 0.4 });
    this.duck(t, 0.5, 0.4); }
  /** their cannon dragged to your side after a win (the game moves it for 2.6 s): horses straining, the wheels creaking and rumbling over the field, ropes, a heavy clank as it drops into place, and a shout */
  private captured(t: number) { const L = 2.6, v = CAPTURE;
    if (!this.play('rumble', t + 0.2, { vol: v * 1.1, hp: 300, lp: 1200, att: 0.5, dur: L, to: this.cue, pan: 0.2 })) this.burst(t + 0.2, v * 0.5, L, 'bandpass', 500, 400, 0.9, this.cue, 0.2, 0.2, 0.5);   // the heavy roll
    for (let x = 0.3; x < L - 0.1; x += rnd(0.42, 0.55)) {   // each turn of the wheels: a wooden creak and an iron squeal
      if (!this.play('wood', t + x, { vol: v * 0.55, rate: rnd(0.55, 0.7), hp: 400, dur: 0.28, to: this.cue, pan: rnd(-0.2, 0.5) })) this.burst(t + x, v * 0.4, 0.2, 'bandpass', 900, 700, 3, this.cue, 0.2, 0.1, 0.03);
      const sq = this.c!.createOscillator(), sg = this.gain(0), sf = this.filter('bandpass', 1300, 6); sq.type = 'sawtooth'; sq.frequency.setValueAtTime(rnd(330, 380), t + x); sq.frequency.linearRampToValueAtTime(rnd(300, 340), t + x + 0.22); sg.gain.setValueAtTime(0, t + x); sg.gain.linearRampToValueAtTime(v * 0.08, t + x + 0.05); sg.gain.linearRampToValueAtTime(0, t + x + 0.24); sq.connect(sf); sf.connect(sg); sg.connect(this.cue); sq.start(t + x); sq.stop(t + x + 0.3); }
    for (let x = 0.15; x < L; x += rnd(0.22, 0.32)) if (!this.play('hoof', t + x, { vol: v * 0.45, rate: rnd(0.55, 0.65), off: rnd(0, 4.6), dur: 0.1, hp: 320, lp: 2400, to: this.cue, pan: rnd(-0.5, 0) })) this.burst(t + x, v * 0.3, 0.07, 'bandpass', 650, 420, 1, this.cue);   // horses pulling, slow
    this.play('grunt', t + 0.25, { vol: v * 0.5, rate: 0.85, to: this.cue, pan: -0.3 }); this.play('grunt', t + 1.3, { vol: v * 0.4, rate: 0.8, to: this.cue, pan: 0.3 });   // heave
    const e = t + L; if (!this.play('metal', e, { vol: v * 0.9, rate: 0.55, only: 2, hp: 300, lp: 2500, to: this.cue })) this.strike(e, v * 0.8, [520, 940, 1430], 0.5, this.cue, 0, 18); this.thump(e, v * 1.4, 70, 45, 0.4, this.cue, 250); this.burst(e, v * 0.4, 0.3, 'lowpass', 1500, 300, 0.8, this.cue, 0, 0.3);   // home: the trail drops, iron on stone
    if (!this.play('crowd', e + 0.15, { vol: v * 1.2, att: 0.15, hp: 300, dur: 1.6, to: this.cue, wet: 0.3 })) this.burst(e + 0.15, v * 0.3, 1.4, 'bandpass', 2000, 1500, 0.6, this.cue, 0, 0.3, 0.1); }
  /** their gun is hit: iron rings, and its charge goes up */
  private gunDown(t: number) { if (!this.play('metal', t, { vol: BLOW * 0.5, rate: 0.8, only: 3, hp: 400 })) this.strike(t, BLOW * 0.5, [700, 1240, 1890, 2650], 0.7, this.own, 0, 20); this.play('metal', t + 0.04, { vol: BLOW * 0.35, rate: 0.7, only: 4, hp: 400 }); this.thump(t + 0.08, BLOW * 1.2, 60, 38, 0.8); this.burst(t + 0.08, BLOW * 0.5, 0.9, 'lowpass', 2400, 300, 0.7, this.own, 0, 0.5); }
  /** a charge goes down: hooves and bodies in a heap */
  private ridersDown(t: number, to: AudioNode, v: number) { for (let k = 0; k < 9; k++) { const tk = t + rnd(0, 0.4); if (!this.play('hoof', tk, { vol: v * 0.45, rate: rnd(0.55, 0.7), off: rnd(0, 4.5), dur: 0.14, hp: 300, to })) this.burst(tk, v * 0.4, 0.09, 'bandpass', 650, 380, 1, to); this.thump(tk, v * 0.3, 100, 60, 0.12, to, 250); } for (let k = 0; k < 2; k++) this.play('grunt', t + rnd(0.1, 0.4), { vol: v * 0.35, rate: rnd(0.8, 0.95), to }); }

  // ---------- the field ----------
  /** every frame: the bed (far shots), their shell's whistle, their riders' hooves, and the hold */
  field(dt: number, s: FieldState) { this.count('field'); if (!this.c) return; const c = this.c, t = c.currentTime + 0.01; void dt;   // grains start 10 ms ahead, never on the sample being rendered
    this.held(s.held && !s.over);
    if (this.ringV && this.ringV.on && ++this.ringV.miss > 2) {   // ring() has stopped being called (by frames, not time: a slow phone must not make it stutter)
      this.glide(this.ringV.g.gain, 0, t, 0.05); this.ringV.on = false; this.ringV.green = false; }
    // far shots across the field, never in a pattern
    while (!this.ended && this.nextPop < t + 0.1) { const tp = Math.max(t, this.nextPop), p = rnd(-0.9, 0.9); if (!this.play('musket', tp, { vol: BED * rnd(1.5, 4), rate: rnd(0.7, 0.9), hp: 450, lp: 1500, pan: p, wet: 0.8, to: this.bed, dur: 0.3 })) this.burst(tp, BED * 3, 0.1, 'bandpass', 1000, 600, 0.8, this.bed, p, 0.8); this.nextPop = tp + rnd(0.35, 2.4); }
    // their shell in the air: torn air, falling in pitch, louder as it comes
    if (s.shell >= 0 && !s.held) { if (!this.whistle) { const g = this.gain(0, this.foe), f = this.filter('bandpass', 2400, 4, g), f2 = this.filter('bandpass', 4800, 5, this.gain(0.4, g)), n = this.loop(1); n.connect(f); n.connect(f2); this.whistle = { g, f, f2 }; }
      const k = Math.max(0, Math.min(1, s.shell)); this.whistle.g.gain.setTargetAtTime(0.012 + 0.07 * k * k, t, 0.05); this.whistle.f.frequency.setTargetAtTime(2600 - 1500 * k, t, 0.05); this.whistle.f2.frequency.setTargetAtTime(5000 - 2600 * k, t, 0.05); }
    else if (this.whistle) { this.whistle.g.gain.setTargetAtTime(0, t, s.held ? 0.02 : 0.06); }
    // their riders: a gallop of many horses, louder and denser as they come
    if (s.riders >= 0 && !s.held && !s.over) { const k = Math.max(0, Math.min(1, s.riders)); if (!this.herd) this.herd = { g: this.gain(1, this.foe), next: t, k }; const h = this.herd; h.k = k;
      while (h.next < t + 0.1) { const tb = Math.max(t, h.next), v = 0.04 + 0.16 * Math.pow(k, 1.2), p = rnd(-0.6, 0.6);
        if (!this.play('hoof', tb, { vol: v, rate: rnd(0.62, 0.78), off: rnd(0, 4.6), dur: 0.11, hp: 320, lp: 1600 + 2600 * k, pan: p, to: h.g, wet: 0.3 })) this.burst(tb, v, 0.07, 'bandpass', 700, 450, 1.1, h.g, p, 0.3);
        this.thump(tb, v * 0.4, 120, 80, 0.07, h.g, 260); h.next = tb + rnd(0.035, 0.11) / (0.6 + k); } }
    else if (this.herd) { this.herd = null; }
  }

  /** the battle is over: a downbeat on the instant, then the bugle and the men's cheer (won), or slow low horns (lost) */
  end(won: boolean) { this.count(won ? 'end_won' : 'end_lost'); if (!this.c || this.ended) return; this.ended = true; const t = this.at;
    this.held(false); this.cancelGun(t); this.glide(this.bed.gain, 0.3, t, 0.5); if (this.ringV) this.glide(this.ringV.g.gain, 0, t, 0.05);
    if (won) { this.thump(t, 0.4, 65, 45, 0.8, this.cue); this.burst(t, 0.15, 0.5, 'bandpass', 1600, 900, 0.7, this.cue, 0, 0.5, 0.005);
      for (const f of [262, 392, 523]) this.brass(t, 0.06, f, 0.7, this.cue, 2200);
      [[0.6, 523, 0.14], [0.78, 659, 0.14], [0.96, 784, 0.14], [1.14, 1047, 0.9]].forEach(([d, f, l]) => this.brass(t + d, 0.08, f, l, this.cue, 3200));
      for (const [k, d] of [[0, 0.5], [1, 2.6]] as const) if (!this.play('cheer', t + d, { vol: 0.32, only: k, att: 0.4, hp: 300, to: this.cue, wet: 0.2 })) this.burst(t + d, 0.06, 3.5, 'bandpass', 2400, 1800, 0.5, this.cue, 0, 0.3, 0.4);
      this.play('crowd', t + 0.4, { vol: 0.3, att: 0.3, hp: 300, to: this.cue, wet: 0.3 });
    } else { for (let k = 0; k < 3; k++) { this.brass(t + k * 0.9, 0.07, [196, 175, 147][k], 0.8, this.cue, 1100, 0, [190, 165, 131][k]); this.thump(t + k * 0.9, 0.25, 80, 50, 0.6, this.cue); } } }
}
