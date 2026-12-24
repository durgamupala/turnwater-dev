/* THE THINGS THAT MOVE (Movers): the sound of every machine and animal that travels through Turnwater in 1905.
   Kinds: 'train' (steam locomotive and its cars), 'biplane' (a rotary-engined biplane), 'airship' (two engines and props, high up),
   'landship' (the day-7 iron land-ship: a slow chugging engine, steam, tracks, iron squeal, clanks), 'wagon' (a horse-drawn wagon
   on stone, its team, harness iron), 'horse' (a horse and rider: hooves in the gait for the speed), 'car' (a hand-cranked motorcar)
   and 'bicycle' (chain and freewheel, tyre on stone, bell).
   Every engine and wheel is a real recording (CC0; game/public/audio/movers/credits.json): craigsmith's vintage film-library effects
   for the steam trains, the rotary biplane, the old motorcar, the wagons and horses, so the machines are of the period.
   How a mover is heard, per frame (tick):
   - sound takes time to arrive: every mover plays through a delay line of d / 343 m/s, so a pass-by bends in pitch by itself
     (Doppler from the radial speed, the right amount and direction, on every layer at once), and a far train's whistle comes late;
   - distance: level falls as ref/d, the air takes the highs off (low-pass 20 kHz / (1 + d/40 m), never under 700 Hz), and a share
     goes to a small outdoor reverb that falls slower, so far things sound far, not only quiet;
   - stereo pan from where it is (as heard, i.e. where it was d/343 s ago) against the listener's facing;
   - engines follow throttle and speed: pitch at most +-15% of the recording (more would read as a tape effect), and the load comes from
     crossfading recordings (idle / running / full out) and a brighter top end, not from stretching one sound;
   - an engine layer plays long stretches (3-5.5 s) from random places in a >= 10 s seamless recording, crossfaded at equal power,
     with a slow random drift in speed; textures play as random short grains: nothing repeats;
   - start and stop: a train chuffs slowly and speeds up as it moves, squeals its brakes when it slows hard, whistles on call;
     a biplane's engine catches (start), a car is cranked, a land-ship clanks into motion, a wagon creaks to a stop, a bicycle rings.
   A phone speaker plays about 350 Hz-9 kHz; the recordings carry their body there (chuffs, exhaust bark, rattles), the lows are a bonus.
   Use:
     const mv = new Movers(); mv.build(ctx, ctx.destination); await mv.loaded;
     const t = mv.add('train', { cars: 6 }); t.event('whistle');
     every frame: t.update({ x, y, z }, { x: vx, y: vy, z: vz }, throttle); mv.tick(dt, listenerPos, listenerForward);
     t.remove() when it is gone. Units are metres and seconds, y is up.
   Gate: tools/audio/gate_movers.py on renders from tools/audio/movers_render.mjs. */

export type Kind = 'train' | 'biplane' | 'airship' | 'landship' | 'wagon' | 'horse' | 'car' | 'bicycle';
export type Vec = { x: number; y: number; z: number };
/** optional per-frame extras: dive 0..1 (a plane pushing over), brake 0..1 (force the brakes), pedal 0..1 (a bicycle: pedalling or freewheeling) */
export type Extra = { dive?: number; brake?: number; pedal?: number };
export type MoverOpts = { /** overall level, linear */ gain?: number; /** a train's cars behind the engine */ cars?: number; /** a wagon's horses */ team?: number;
  /** play the start (crank, catch, clank) when it first moves; otherwise it is already running */ start?: boolean };
export type MoverEvent = 'whistle' | 'whistle_long' | 'brake' | 'bell' | 'start' | 'snort' | 'stop';
export interface Mover { readonly kind: Kind; update(pos: Vec, vel?: Vec, throttle?: number, extra?: Extra): void; event(e: MoverEvent): void; remove(): void; }

const DIR = 'audio/movers/';
const C = 343;          // m/s
const MAXD = 1200;      // m: beyond this a mover is silent and its delay held
type Asset = { shape: 'loop'; kind: string; P: number; L: number } | { shape: 'bed'; kind: string; dur: number } | { shape: 'shot'; kind: string; takes: [number, number, number][] };
type Index = Record<string, Asset>;

/** what a layer reads: speed (m/s), throttle, extras, distance */
type St = { v: number; thr: number; dive: number; pedal: number; d: number; on: number; acc: number };
type Fn = (s: St) => number;
const cl = (x: number, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const ss = (a: number, b: number, x: number) => { const t = cl((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const rnd = (a: number, b: number) => a + Math.random() * (b - a);
/** pitch stays within +-15% of the recording */
const pit = (x: number) => cl(x, 0.85, 1.15);

/** a layer of a mover: a loop, a bed of grains, or a pulse of one-shots (chuffs, hooves, clanks) */
type LayerDef = { a: string; type: 'loop' | 'bed' | 'pulse'; g: Fn; r?: Fn; em?: 0 | 1; bright?: Fn;
  /** pulse: cycles per second, and the beats in a cycle: [phase 0..1, accent] */ hz?: Fn; beats?: (s: St) => [number, number][]; grain?: [number, number] };
type KindDef = { ref: number; vol: number; vmax: number; layers: LayerDef[]; whoosh?: boolean };

// ---------- the kinds (levels are linear, per layer, at the kind's reference distance `ref`) ----------
const WALK: [number, number][] = [[0, 1], [0.25, 0.75], [0.5, 0.9], [0.75, 0.7]];
const TROT: [number, number][] = [[0, 1], [0.03, 0.6], [0.5, 0.9], [0.53, 0.55]];
const GALLOP: [number, number][] = [[0, 0.8], [0.12, 0.9], [0.27, 1], [0.37, 0.85]];
const gait = (v: number) => v < 2.2 ? WALK : v < 5 ? TROT : GALLOP;
/** strides per second for a horse at v m/s: walk ~0.9, trot ~1.3, gallop ~2 */
const stride = (v: number) => v < 0.25 ? 0 : v < 2.2 ? 0.55 + v * 0.2 : v < 5 ? 1.0 + (v - 2.2) * 0.12 : 1.6 + (v - 5) * 0.06;
const hooves = (n: number, g: number): LayerDef[] => Array.from({ length: n }, (_, i) => ({ a: 'hoof', type: 'pulse' as const, g: (s: St) => g * ss(0.1, 0.6, s.v) * (i ? 0.8 : 1),
  hz: (s: St) => stride(s.v) * (1 + i * 0.037), beats: (s: St) => gait(s.v), r: () => rnd(0.94, 1.06) * (i % 2 ? 0.96 : 1.02) }));

const KINDS: Record<Kind, KindDef> = {
  train: { ref: 10, vol: 1.45, vmax: 22, layers: [
    // standing: the engine breathes and hisses
    { a: 'train_idle', type: 'loop', g: (s) => 0.5 * (1 - ss(2, 7, s.v)) * s.on },
    // the exhaust: 4 chuffs a turn of the 1.7 m driving wheel (5.3 m), louder with the regulator open, merging into the run above ~8 m/s
    { a: 'train_chuff', type: 'pulse', g: (s) => 0.95 * (0.35 + 0.65 * s.thr) * (1 - ss(6, 11, s.v)) * ss(0.05, 0.4, s.v) * s.on, hz: (s) => s.v / 5.3,
      beats: () => [[0, 1], [0.25, 0.7], [0.5, 0.9], [0.75, 0.65]], r: (s) => pit(0.92 + s.thr * 0.12) * rnd(0.97, 1.03) },
    { a: 'train_run', type: 'loop', g: (s) => 0.85 * ss(4, 10, s.v) * (0.45 + 0.55 * s.thr) * s.on, r: (s) => pit(0.88 + 0.27 * cl((s.v - 6) / 18)), bright: (s) => s.thr },
    // the cars: wheels over the rail joints, heard from the nearest part of the train
    { a: 'train_roll', type: 'loop', em: 1, g: (s) => 0.7 * ss(0.5, 12, s.v), r: (s) => pit(0.86 + 0.3 * cl(s.v / 22)) },
  ] },
  biplane: { ref: 30, vol: 0.8, vmax: 50, whoosh: true, layers: [
    { a: 'bip_idle', type: 'loop', g: (s) => 0.75 * (1 - ss(0.25, 0.55, s.thr)) * s.on, r: (s) => pit(0.92 + 0.3 * s.thr) },
    { a: 'bip_run', type: 'loop', g: (s) => 0.95 * ss(0.25, 0.55, s.thr) * s.on, r: (s) => pit(0.9 + 0.16 * s.thr + 0.06 * s.dive), bright: (s) => cl(s.thr + s.dive) },
    { a: 'bip_gun', type: 'bed', g: (s) => 0.7 * ss(0.75, 1, s.thr + s.dive * 0.5) * s.on, r: (s) => pit(0.96 + 0.08 * s.dive), grain: [0.3, 0.6] },
    // the air over wings and wires at speed
    { a: 'whoosh', type: 'bed', g: (s) => 0.5 * ss(25, 60, s.v) ** 2, grain: [0.4, 0.8] },
  ] },
  airship: { ref: 80, vol: 1, vmax: 14, layers: [
    // two engines, slightly apart in speed: they beat against each other as a big ship's do
    { a: 'air_run', type: 'loop', g: (s) => 0.7 * (0.6 + 0.4 * s.thr) * s.on, r: (s) => pit(0.86 + 0.08 * s.thr) },
    { a: 'air_run', type: 'loop', g: (s) => 0.55 * (0.6 + 0.4 * s.thr) * s.on, r: (s) => pit(0.885 + 0.08 * s.thr) },
  ] },
  landship: { ref: 15, vol: 1, vmax: 3.5, layers: [
    { a: 'ls_engine', type: 'loop', g: (s) => 0.8 * (0.55 + 0.45 * s.thr) * s.on, r: (s) => pit(0.88 + 0.22 * s.thr), bright: (s) => s.thr },
    { a: 'ls_steam', type: 'loop', g: (s) => 0.4 * (0.5 + 0.5 * s.thr) * s.on, r: () => 0.97 },
    { a: 'ls_track', type: 'loop', g: (s) => 0.8 * ss(0.05, 1.5, s.v), r: (s) => pit(0.88 + 0.2 * cl(s.v / 3.5)) },
    { a: 'ls_groan', type: 'bed', g: (s) => 0.45 * ss(0.1, 2.5, s.v), r: (s) => pit(0.9 + 0.1 * cl(s.v / 3.5)), grain: [0.4, 0.9] },
    // a track plate (0.5 m) meets the sprocket
    { a: 'ls_clank', type: 'pulse', g: (s) => 0.5 * ss(0.05, 0.8, s.v), hz: (s) => s.v / 0.9, beats: () => [[0, 1], [0.5, 0.6]], r: () => rnd(0.88, 1.05) },
  ] },
  wagon: { ref: 8, vol: 1, vmax: 4, layers: [
    { a: 'wag_roll', type: 'bed', g: (s) => 0.9 * ss(0.1, 2.5, s.v), r: (s) => pit(0.9 + 0.12 * cl(s.v / 4)), grain: [0.25, 0.5] },
    { a: 'wag_jingle', type: 'bed', g: (s) => 0.45 * ss(0.2, 2, s.v), grain: [0.3, 0.6] },
    ...hooves(2, 0.55),
  ] },
  horse: { ref: 8, vol: 1, vmax: 11, layers: [
    ...hooves(1, 0.8),
    { a: 'gallop', type: 'bed', g: (s) => 0.6 * ss(5, 8, s.v), r: (s) => pit(0.92 + 0.1 * cl((s.v - 5) / 6)), grain: [0.3, 0.6] },
    { a: 'wag_jingle', type: 'bed', g: (s) => 0.18 * ss(0.5, 4, s.v), grain: [0.3, 0.6] },
  ] },
  car: { ref: 8, vol: 1, vmax: 14, layers: [
    { a: 'car_idle', type: 'loop', g: (s) => 0.7 * (1 - ss(1, 5, s.v + s.thr * 3)) * s.on, r: (s) => pit(0.93 + 0.14 * s.thr) },
    { a: 'car_run', type: 'loop', g: (s) => 0.8 * ss(1, 5, s.v + s.thr * 3) * (0.55 + 0.45 * s.thr) * s.on, r: (s) => pit(0.86 + 0.29 * cl(s.v / 14)), bright: (s) => s.thr },
    { a: 'car_rattle', type: 'bed', g: (s) => 0.45 * ss(0.3, 6, s.v) * s.on + 0.15 * ss(0.3, 6, s.v), r: (s) => pit(0.92 + 0.12 * cl(s.v / 14)), grain: [0.25, 0.5] },
  ] },
  bicycle: { ref: 4, vol: 1, vmax: 7, layers: [
    { a: 'bike_chain', type: 'loop', g: (s) => 0.7 * s.pedal * ss(0.3, 2, s.v), r: (s) => pit(0.88 + 0.2 * cl(s.v / 7)) },
    { a: 'bike_tick', type: 'bed', g: (s) => 0.5 * (1 - s.pedal) * ss(0.3, 2, s.v), r: (s) => pit(0.88 + 0.22 * cl(s.v / 7)), grain: [0.3, 0.6] },
    { a: 'bike_tyre', type: 'bed', g: (s) => 0.35 * ss(0.3, 5, s.v), r: (s) => pit(0.9 + 0.15 * cl(s.v / 7)), grain: [0.25, 0.5] },
  ] },
};
/** one-shots per kind and event: asset, level, which emitter */
const SHOTS: Partial<Record<Kind, Partial<Record<MoverEvent, [string, number]>>>> = {
  train: { whistle: ['train_whistle', 0.75], whistle_long: ['train_whistle_long', 0.75], brake: ['train_brake', 1.5], start: ['train_whistle_long', 0.6] },
  biplane: { start: ['bip_start', 0.9] },
  landship: { start: ['ls_clank', 1.1], stop: ['ls_clank', 0.7] },
  wagon: { stop: ['wag_stop', 0.7], snort: ['snort', 0.5] },
  horse: { snort: ['snort', 0.6] },
  car: { start: ['car_start', 0.9] },
  bicycle: { bell: ['bike_bell', 0.9] },
};
/** after a start shot, the engine comes in this many seconds later (it has caught) */
const CATCH: Partial<Record<Kind, number>> = { biplane: 1.2, car: 1.5, landship: 0.4, train: 0 };

const REVERB_S = 1.7, WET = 0.16;

export class Movers {
  c: BaseAudioContext | null = null; out!: GainNode; private rev!: ConvolverNode; private buf = new Map<string, AudioBuffer>(); idx: Index = {};
  loaded: Promise<void> = Promise.resolve(); private list = new Set<M>(); muted = false;
  /** what happened, for the gate: [time, kind, event] */ log: [number, string, string][] = [];
  /** false only for tests: the travel delay is held at 0 (no Doppler, no lag), all else the same: the gate's dry reference */ doppler = true;
  build(c: BaseAudioContext, dest: AudioNode, base = '') {
    this.c = c; this.out = c.createGain(); this.out.gain.value = this.muted ? 0 : 1;
    const lim = c.createDynamicsCompressor(); lim.threshold.value = -6; lim.knee.value = 4; lim.ratio.value = 12; lim.attack.value = 0.002; lim.release.value = 0.15;
    this.out.connect(lim); lim.connect(dest);
    this.rev = c.createConvolver(); this.rev.buffer = this.impulse(); const rg = c.createGain(); rg.gain.value = 1; this.rev.connect(rg); rg.connect(this.out);
    this.loaded = (async () => {
      try { this.idx = await (await fetch(base + DIR + 'index.json')).json() as Index; } catch { this.idx = {}; }
      await Promise.all(Object.keys(this.idx).map(async (k) => { try { const b = await (await fetch(base + DIR + k + '.mp3')).arrayBuffer(); this.buf.set(k, await c.decodeAudioData(b)); } catch { /* the fallback below */ } }));
    })();
    return this.loaded;
  }
  mute(on: boolean) { this.muted = on; if (this.c) this.out.gain.setTargetAtTime(on ? 0 : 1, this.c.currentTime, 0.05); }
  add(kind: Kind, o: MoverOpts = {}): Mover { const m = new M(this, kind, o); this.list.add(m); return m; }
  /** call every frame: dt in s, where the ears are and where they face */
  tick(dt: number, at: Vec, fwd: Vec = { x: 0, y: 0, z: -1 }) { if (!this.c) return; for (const m of this.list) m.tick(dt, at, fwd); }
  /** @internal */ drop(m: M) { this.list.delete(m); }
  /** @internal */ get(k: string): AudioBuffer | null { if (!this.c) return null; let b = this.buf.get(k); if (!b) { b = this.noise(k); this.buf.set(k, b); } return b; }
  /** @internal */ get wet() { return this.rev; }
  /** a stand-in when a recording did not load: a little filtered noise, so a mover is never silent (not meant to be heard often) */
  private noise(k: string) { const c = this.c!, n = Math.round(c.sampleRate * 2), b = c.createBuffer(1, n, c.sampleRate), d = b.getChannelData(0); let y = 0;
    for (let i = 0; i < n; i++) { y = 0.97 * y + 0.03 * (Math.random() * 2 - 1); d[i] = y * 3 * (k.includes('hoof') || k.includes('chuff') || k.includes('clank') ? Math.exp(-i / (c.sampleRate * 0.05)) : 1); } return b; }
  private impulse() { const c = this.c!, n = Math.round(c.sampleRate * REVERB_S), b = c.createBuffer(2, n, c.sampleRate);
    for (let ch = 0; ch < 2; ch++) { const d = b.getChannelData(ch); let lp = 0; for (let i = 0; i < n; i++) { const t = i / c.sampleRate; lp = 0.6 * lp + 0.4 * (Math.random() * 2 - 1); d[i] = lp * Math.exp(-t * 4.2) * (t < 0.012 ? t / 0.012 : 1) * 0.5; } } return b; }
}

type Em = { fresh: boolean; pre: GainNode; dl: DelayNode; air: BiquadFilterNode; dist: GainNode; pan: StereoPannerNode; send: GainNode; last: number; p: Vec };
type Lay = { def: LayerDef; g: GainNode; hs?: BiquadFilterNode; live: AudioBufferSourceNode[]; recent: number[]; next: number; beat: number; wow: number; wowV: number };

class M implements Mover {
  private ems: Em[] = []; private lay: Lay[] = []; private p: Vec = { x: 0, y: 0, z: 0 }; private v: Vec = { x: 0, y: 0, z: 0 }; private vGiven = false;
  private thr = -1; private ex: Extra = {}; private s: St = { v: 0, thr: 0, dive: 0, pedal: 1, d: 0, on: 1, acc: 0 }; private def: KindDef; private seen = false; private dead = false; private t0: number;
  private on = 1; private startAt = -1; private wantStart: boolean; private moving = false; private vPrev = 0; private braking = 0; private pass = true; private snortAt = 0; private lastPos: Vec | null = null;
  constructor(private mv: Movers, readonly kind: Kind, private o: MoverOpts) {
    this.def = KINDS[kind]; const c = mv.c!; this.t0 = c.currentTime; this.wantStart = !!o.start; if (o.start) this.on = 0;
    const out = c.createGain(); out.gain.value = (o.gain ?? 1) * this.def.vol; out.connect(mv.out);
    for (let i = 0; i < (kind === 'train' ? 2 : 1); i++) {
      const pre = c.createGain(), dl = c.createDelay(MAXD / C + 0.5), air = c.createBiquadFilter(), dist = c.createGain(), pan = c.createStereoPanner(), send = c.createGain();
      air.type = 'lowpass'; air.Q.value = 0.5; air.frequency.value = 16000; dist.gain.value = 0; send.gain.value = 0; dl.delayTime.value = 0.03;
      pre.connect(dl); dl.connect(air); air.connect(dist); dist.connect(pan); pan.connect(out); air.connect(send); send.connect(mv.wet);
      this.ems.push({ fresh: true, pre, dl, air, dist, pan, send, last: -1, p: { x: 0, y: 0, z: 0 } });
    }
    for (const d of this.def.layers) {
      const g = c.createGain(); g.gain.value = 0; let to: AudioNode = this.ems[d.em ?? 0].pre, hs: BiquadFilterNode | undefined;
      if (d.bright) { hs = c.createBiquadFilter(); hs.type = 'highshelf'; hs.frequency.value = 1800; hs.gain.value = 0; hs.connect(to); to = hs; }
      g.connect(to); this.lay.push({ def: d, g, hs, live: [], recent: [], next: 0, beat: Math.floor(Math.random() * 4), wow: 1, wowV: 0 });
    }
    this.snortAt = this.t0 + rnd(4, 12);
  }
  update(pos: Vec, vel?: Vec, throttle?: number, extra?: Extra) { this.p = { ...pos }; if (vel) { this.v = { ...vel }; this.vGiven = true; } else this.vGiven = false; this.thr = throttle ?? -1; this.ex = extra ?? {}; this.seen = true; }
  event(e: MoverEvent) { const c = this.mv.c!; this.mv.log.push([+c.currentTime.toFixed(3), this.kind, e]);
    if (e === 'start') { this.on = 0; this.startAt = c.currentTime + (CATCH[this.kind] ?? 0.5); this.wantStart = false; }
    if (e === 'brake') this.braking = c.currentTime + 4;
    const sh = SHOTS[this.kind]?.[e]; if (sh) this.shot(sh[0], sh[1], e === 'brake' && this.kind === 'train' ? 1 : 0);
    // the land-ship gets under way: the drive takes up with three heavy clanks
    if (this.kind === 'landship' && e === 'start') for (const [dt, v] of [[0.28, 0.8], [0.6, 1.0]]) this.shot('ls_clank', v * 1.2, 0, rnd(0.85, 0.95), c.currentTime + dt); }
  remove() { if (this.dead) return; this.dead = true; const c = this.mv.c!, t = c.currentTime;
    for (const e of this.ems) { hold(e.dist.gain, t); e.dist.gain.setTargetAtTime(0, t, 0.3); hold(e.send.gain, t); e.send.gain.setTargetAtTime(0, t, 0.3); }
    for (const l of this.lay) { hold(l.g.gain, t); l.g.gain.setTargetAtTime(0, t, 0.3); for (const x of l.live) { try { x.stop(t + 2); } catch { /* done */ } } }
    this.mv.drop(this); }
  private shot(k: string, vol: number, em = 0, rate = 1, at = 0) { const c = this.mv.c!, b = this.mv.get(k), a = this.mv.idx[k]; if (!b) return;
    const takes = a && a.shape === 'shot' ? a.takes : [[0, b.duration, 0] as [number, number, number]], tk = takes[Math.floor(Math.random() * takes.length)];
    const s = c.createBufferSource(), g = c.createGain(); s.buffer = b; s.playbackRate.value = rate; g.gain.value = vol; s.connect(g); g.connect(this.ems[em].pre);
    const t = Math.max(c.currentTime, at || c.currentTime); s.start(t, tk[0], tk[1]); s.onended = () => g.disconnect(); return tk; }
  tick(dt: number, L: Vec, F: Vec) {
    if (!this.seen || this.dead) return; const c = this.mv.c!, now = c.currentTime;
    // speed: given, or from the last position
    if (!this.vGiven && this.lastPos && dt > 0) this.v = { x: (this.p.x - this.lastPos.x) / dt, y: (this.p.y - this.lastPos.y) / dt, z: (this.p.z - this.lastPos.z) / dt };
    this.lastPos = { ...this.p };
    const sp = Math.hypot(this.v.x, this.v.y, this.v.z), s = this.s; s.acc = dt > 0 ? (sp - this.vPrev) / dt : 0; this.vPrev = sp; s.v = sp;
    s.thr = this.thr >= 0 ? cl(this.thr) : cl(0.25 + 0.75 * sp / this.def.vmax); s.dive = cl(this.ex.dive ?? 0); if (now < this.braking) s.thr = Math.min(s.thr, 0.12);   // the driver shuts the regulator to brake
    s.pedal = cl(this.ex.pedal ?? 1);
    // start: the engine is off until its start has caught
    if (this.wantStart && (sp > 0.3 || s.thr > 0.05)) this.event('start');
    if (this.startAt > 0 && now >= this.startAt) { this.on = 1; this.startAt = -1; }
    s.on += (this.on - s.on) * cl(dt * 3);
    // stops: brakes on a hard slow-down, a wagon's creak to a halt
    if (sp > 2.5) this.moving = true;
    if (this.kind === 'train' && (s.acc < -0.6 || (this.ex.brake ?? 0) > 0.3) && sp > 2 && now > this.braking) this.event('brake');
    if (this.moving && sp < 0.3) { this.moving = false; if (this.kind === 'wagon' || this.kind === 'landship') this.event('stop'); }
    if ((this.kind === 'horse' || this.kind === 'wagon') && now > this.snortAt) { this.snortAt = now + rnd(9, 22); if (sp > 0.5 && Math.random() < 0.6) this.event('snort'); }
    // where each emitter is: the engine, and for a train the nearest point of its cars
    const len = this.kind === 'train' ? 14 + (this.o.cars ?? 5) * 14 : 0, dir = sp > 0.1 ? { x: this.v.x / sp, y: this.v.y / sp, z: this.v.z / sp } : { x: 1, y: 0, z: 0 };
    this.ems.forEach((e, i) => {
      let q = this.p;
      if (i === 1) { const w = { x: L.x - this.p.x, y: L.y - this.p.y, z: L.z - this.p.z }, k = cl(-(w.x * dir.x + w.y * dir.y + w.z * dir.z), 0, len); q = { x: this.p.x - dir.x * k, y: this.p.y - dir.y * k, z: this.p.z - dir.z * k }; }
      e.p = q; const dx = q.x - L.x, dy = q.y - L.y, dz = q.z - L.z, d = Math.max(0.5, Math.hypot(dx, dy, dz)); if (i === 0) s.d = d;
      // as heard: where it was d/C ago
      const lag = Math.min(d, MAXD) / C, hx = dx - this.v.x * lag, hz = dz - this.v.z * lag, hd = Math.max(0.5, Math.hypot(hx, dy - this.v.y * lag, hz));
      const right = { x: -F.z, z: F.x }, rn = Math.hypot(right.x, right.z) || 1, pan = cl(((hx * right.x + hz * right.z) / rn) / hd, -1, 1) * 0.85;
      const T = now + Math.max(dt, 1 / 60) + 0.02, delay = this.mv.doppler ? Math.min(d, MAXD) / C : 0;
      if (e.last < 0) { e.dl.delayTime.setValueAtTime(delay, now); } else e.dl.delayTime.linearRampToValueAtTime(delay, T);
      e.last = delay;
      const g = d > MAXD ? 0 : Math.min(2, this.def.ref / Math.max(d, this.def.ref * 0.5)), fc = Math.max(700, 20000 / (1 + d / 40));
      e.dist.gain.setTargetAtTime(g, now, e.fresh ? 0.25 : 0.03); e.fresh = false;   /* a mover that appears fades in: no pop */ e.air.frequency.setTargetAtTime(fc, now, 0.03); e.pan.pan.setTargetAtTime(pan, now, 0.04);
      e.send.gain.setTargetAtTime(d > MAXD ? 0 : WET * Math.min(1.4, Math.sqrt(this.def.ref / d)), now, 0.05);
    });
    // a fast pass: the rush of air at the closest moment (it is sent ahead by the asset's own loudest moment, then delayed like the rest)
    if (this.def.whoosh && sp > 20) {
      const r = { x: this.p.x - L.x, y: this.p.y - L.y, z: this.p.z - L.z }, tca = -(r.x * this.v.x + r.y * this.v.y + r.z * this.v.z) / (sp * sp), m = Math.hypot(r.x + this.v.x * tca, r.y + this.v.y * tca, r.z + this.v.z * tca);
      const wa = this.mv.idx.whoosh, pk = wa && wa.shape === 'shot' ? wa.takes[0][2] : 4.5;
      if (this.pass && tca > 0 && tca <= pk && m < 80) { this.pass = false; this.mv.log.push([+now.toFixed(3), this.kind, 'whoosh']); this.shot('whoosh', 0.9 * cl(sp / 45, 0.5, 1.4) * cl(25 / Math.max(m, 8), 0.3, 1.2) * (this.def.ref / 30), 0, 1, now + Math.max(0, tca - pk)); }
      if (tca < -2) this.pass = true;
    }
    // the layers
    for (const l of this.lay) this.layer(l, dt, now);
  }
  private layer(l: Lay, dt: number, now: number) {
    const c = this.mv.c!, d = l.def, s = this.s, g = Math.max(0, d.g(s));
    l.wowV += (Math.random() - 0.5) * dt * 0.02; l.wowV *= 0.995; l.wow = cl(l.wow + l.wowV * dt * 10, 0.992, 1.008);   // a slow random drift of speed: no two passes of a loop line up
    const r = (d.r ? d.r(s) : 1) * l.wow;
    l.g.gain.setTargetAtTime(g, now, 0.08); if (l.hs && d.bright) l.hs.gain.setTargetAtTime(-5 + 9 * cl(d.bright(s)), now, 0.15);
    const b = this.mv.get(d.a); if (!b) return; const a = this.mv.idx[d.a];
    const AHEAD = 0.25;
    if (d.type === 'loop') {
      // long stretches (3-5.5 s) from random places in the seamless loop, crossfaded at equal power over 0.35 s: a steady engine, never the same twice
      for (const x of l.live) x.playbackRate.setTargetAtTime(r, now, 0.12);
      if (g < 1e-4 && !l.live.length) { l.next = now; return; }
      const P = a && a.shape === 'loop' ? a.P : 0, Ln = a && a.shape === 'loop' ? a.L : b.duration, X = 0.35; if (l.next < now) l.next = now;
      while (l.next < now + AHEAD) { const t = l.next, dur = Math.min(rnd(3, 5.5), Ln / 1.25), x = c.createBufferSource(), w = c.createGain(); x.buffer = b; x.playbackRate.value = r;
        w.gain.value = 0; w.gain.setValueCurveAtTime(RISE, t, X); w.gain.setValueAtTime(1, t + X + 1e-4); w.gain.setValueCurveAtTime(FALL, t + dur - X, X);
        const span = Math.max(0, Ln - dur * 1.2); let off = 0;
        for (let k = 0; k < 8; k++) { off = Math.random() * span; if (l.recent.every((q) => Math.abs(q - off) > 1.5)) break; }   // never the stretch of a moment ago
        l.recent.push(off); if (l.recent.length > 3) l.recent.shift();
        x.connect(w); w.connect(l.g); x.start(t, P + off); x.stop(t + dur + 0.02); l.live.push(x);
        x.onended = () => { w.disconnect(); l.live.splice(l.live.indexOf(x), 1); }; l.next = t + dur - X; }
      return;
    }
    if (d.type === 'bed') {
      if (g < 1e-4) { l.next = Math.max(l.next, now); return; }
      const [lo, hi] = d.grain ?? [0.3, 0.6]; if (l.next < now) l.next = now;
      while (l.next < now + AHEAD) { const dur = rnd(lo, hi), x = c.createBufferSource(), w = c.createGain(); x.buffer = b; x.playbackRate.value = r * rnd(0.985, 1.015);
        const span = Math.max(0, b.duration - dur * r * 1.05 - 0.02), off = 0.01 + Math.random() * span;
        w.gain.value = 0; w.gain.setValueCurveAtTime(SINE, l.next, dur); x.connect(w); w.connect(l.g); x.start(l.next, off, dur * r * 1.05); x.stop(l.next + dur + 0.02); x.onended = () => w.disconnect();
        l.next += dur / 2; }
      return;
    }
    // pulse: beats in a cycle at hz cycles per second; the next beat's time follows the speed as it changes
    const hz = d.hz ? d.hz(s) : 0; if (hz <= 0.05 || g < 1e-4) { l.next = 0; return; }
    const beats = d.beats ? d.beats(s) : [[0, 1]] as [number, number][], n = beats.length;
    if (l.next < now - 0.05) l.next = now + rnd(0.005, 0.06);   // starting, or after a pause: from now
    let guard = 0;
    while (l.next < now + AHEAD && guard++ < 24) {
      const i = l.beat % n, bt = beats[i], nx = beats[(i + 1) % n]; let step = nx[0] - bt[0]; if (step <= 0) step += 1;
      this.shotPulse(d.a, bt[1] * rnd(0.8, 1.1), l, r, Math.max(now, l.next)); l.next += step / hz * rnd(0.97, 1.03); l.beat++;
    }
  }
  private shotPulse(k: string, vol: number, l: Lay, rate: number, at: number) {
    const c = this.mv.c!, b = this.mv.get(k), a = this.mv.idx[k]; if (!b) return null;
    const takes = a && a.shape === 'shot' ? a.takes : [[0, b.duration, 0] as [number, number, number]], tk = takes[Math.floor(Math.random() * takes.length)];
    const x = c.createBufferSource(), w = c.createGain(); x.buffer = b; x.playbackRate.value = rate; w.gain.value = vol; x.connect(w); w.connect(l.g); x.start(at + rnd(0, 0.012), tk[0], tk[1]); x.onended = () => w.disconnect(); return tk;
  }
}
/** stop an AudioParam where it is (no jump), then it can glide on */
const hold = (p: AudioParam, t: number) => { if (p.cancelAndHoldAtTime) p.cancelAndHoldAtTime(t); else p.cancelScheduledValues(t); };
const SINE = new Float32Array(33).map((_, i) => Math.sin(Math.PI * i / 32)), RISE = new Float32Array(17).map((_, i) => Math.sin(Math.PI / 2 * i / 16)), FALL = RISE.slice().reverse();
