/* THE THINGS THAT MOVE (Movers): the sound of every machine and animal that travels through Turnwater in 1905.
   Kinds: 'train' (steam locomotive and its cars), 'biplane' (a rotary-engined biplane), 'airship' (two engines and props, high up),
   'landship' (the day-7 iron land-ship, a steam walker: it walks on iron legs, then slides on its belly; see LandShip below),
   'fieldgun' (the player's own field gun pushed by its crew on wooden wheels over cobbles), 'wagon' (a horse-drawn wagon on stone, its
   team, harness iron), 'horse' (a horse and rider: hooves in the gait for the speed), 'car' (a hand-cranked motorcar with three gears)
   and 'bicycle' (pedalling: chain and crank at the cadence; coasting: the freewheel; tyres; bell).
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
     a biplane's engine catches (start), a car is cranked, a land-ship's steam comes up, a wagon creaks to a stop, a bicycle rings.
   The road ladder (at the same distance, on a phone): motorcar > wagon > horse > bicycle; the car is >= 3 dB over the wagon, the
   bicycle >= 8 dB under the car (gated, L4). The land-ship is the loudest thing in the game: its steps at 15 m read like a train's pass.
   A phone speaker plays about 350 Hz-9 kHz; the recordings carry their body there (chuffs, exhaust bark, rattles), the lows are a bonus.
   Use:
     const mv = new Movers(); mv.build(ctx, ctx.destination); await mv.loaded;
     const t = mv.add('train', { cars: 6 }); t.event('whistle');
     every frame: t.update({ x, y, z }, { x: vx, y: vy, z: vz }, throttle); mv.tick(dt, listenerPos, listenerForward);
     t.remove() when it is gone. Units are metres and seconds, y is up.
   The land-ship (add('landship') returns a LandShip): the scene calls its moments as they happen:
     ls.step(weight)   one iron foot comes down (the impact, the ground's thud, its chains; steam hisses as the next leg lifts)
     ls.slide(on)      its legs gone, it goes down on its belly and slides (iron scraping, stone grinding) / stops sliding
     ls.arm()          an iron arm swings (ratchet, steam ram)       ls.charge(s = 1.3)  the great gun charges: steam pressure rising for s
     ls.fire(big)      the great gun (big, default) or a cannon fires ls.tear(size 0..1) a piece tears off and falls
     ls.breakup()      the end: boiler, plates and frame go, the engine dies
   Between them its engine and pistons run, the funnels vent and the iron groans. The field gun (add('fieldgun') returns a FieldGun):
     g.gunPush(speed)  the crew push it at speed m/s (0: stopped): wheels rumble on the cobbles, the axle squeaks, the men heave
   Gate: tools/audio/gate_movers.py on renders from tools/audio/movers_render.mjs. */

export type Kind = 'train' | 'biplane' | 'airship' | 'landship' | 'fieldgun' | 'wagon' | 'horse' | 'car' | 'bicycle';
export type Vec = { x: number; y: number; z: number };
/** optional per-frame extras: dive 0..1 (a plane pushing over), brake 0..1 (force the brakes), pedal 0..1 (a bicycle: pedalling or freewheeling) */
export type Extra = { dive?: number; brake?: number; pedal?: number };
export type MoverOpts = { /** overall level, linear */ gain?: number; /** a train's cars behind the engine */ cars?: number; /** a wagon's horses */ team?: number;
  /** play the start (crank, catch, clank) when it first moves; otherwise it is already running */ start?: boolean };
export type MoverEvent = 'whistle' | 'whistle_long' | 'brake' | 'bell' | 'start' | 'snort' | 'stop'
  | 'step' | 'slide' | 'unslide' | 'arm' | 'charge' | 'fire' | 'cannon' | 'tear' | 'tear_big' | 'breakup';
export interface Mover { readonly kind: Kind; update(pos: Vec, vel?: Vec, throttle?: number, extra?: Extra): void; event(e: MoverEvent): void; remove(): void; }
/** the land-ship's moments (see the header) */
export interface LandShip extends Mover { step(weight?: number): void; slide(on: boolean): void; arm(): void; charge(s?: number): void; fire(big?: boolean): void; tear(size?: number): void; breakup(): void; }
/** the field gun: pushed at speed m/s (0 when it stands) */
export interface FieldGun extends Mover { gunPush(speed: number): void; }

const DIR = 'audio/movers/';
const C = 343;          // m/s
const MAXD = 1200;      // m: beyond this a mover is silent and its delay held
type Asset = { shape: 'loop'; kind: string; P: number; L: number } | { shape: 'bed'; kind: string; dur: number } | { shape: 'shot'; kind: string; takes: [number, number, number][] };
type Index = Record<string, Asset>;

/** what a layer reads: speed (m/s), throttle, extras, distance */
type St = { v: number; thr: number; dive: number; pedal: number; d: number; on: number; acc: number; slide: number; brk: number; rpm: number; push: number; hush: number };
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

/** the motorcar's gears: the road speed (m/s) at full revs in each */
const GEARS = [5, 10, 15];
const KINDS: Record<Kind, KindDef> = {
  train: { ref: 10, vol: 1.3, vmax: 22, layers: [
    // standing: the engine breathes and hisses
    { a: 'train_idle', type: 'loop', g: (s) => 0.5 * (1 - ss(2, 7, s.v)) * s.on },
    // the exhaust: 4 chuffs a turn of the 1.7 m driving wheel (5.3 m), louder with the regulator open; over ~8 m/s the run carries the
    // body, but the beat stays in (quieter) up to top speed, so a train still speeding up is heard to
    { a: 'train_chuff', type: 'pulse', g: (s) => 0.95 * (0.35 + 0.65 * s.thr) * (1 - 0.6 * ss(6, 11, s.v)) * ss(0.05, 0.4, s.v) * s.on, hz: (s) => s.v / 5.3,
      beats: () => [[0, 1], [0.25, 0.7], [0.5, 0.9], [0.75, 0.65]], r: (s) => pit(0.92 + s.thr * 0.12) * rnd(0.97, 1.03) },
    { a: 'train_run', type: 'loop', g: (s) => 0.85 * ss(4, 10, s.v) * (0.45 + 0.55 * s.thr) * s.on, r: (s) => pit(0.88 + 0.27 * cl((s.v - 6) / 18)), bright: (s) => s.thr },
    // the cars: wheels over the rail joints, heard from the nearest part of the train
    { a: 'train_roll', type: 'loop', em: 1, g: (s) => 0.7 * ss(0.5, 12, s.v), r: (s) => pit(0.86 + 0.3 * cl(s.v / 22)) },
    // the brakes: steam on the brake cylinders and the cast-iron shoes grinding on the tyres, as hard as it slows (and only while it moves)
    { a: 'train_brake', type: 'bed', em: 1, g: (s) => 1.3 * s.brk * ss(0.3, 3, s.v), r: (s) => pit(0.9 + 0.12 * cl(s.v / 12)), grain: [0.3, 0.6] },
  ] },
  biplane: { ref: 30, vol: 0.8, vmax: 50, whoosh: true, layers: [
    { a: 'bip_idle', type: 'loop', g: (s) => 0.75 * (1 - ss(0.25, 0.55, s.thr)) * s.on, r: (s) => pit(0.92 + 0.3 * s.thr) },
    { a: 'bip_run', type: 'loop', g: (s) => 0.95 * ss(0.25, 0.55, s.thr) * s.on, r: (s) => pit(0.9 + 0.16 * s.thr + 0.06 * s.dive), bright: (s) => cl(s.thr + s.dive) },
    { a: 'bip_gun', type: 'bed', g: (s) => 0.7 * ss(0.75, 1, s.thr + s.dive * 0.5) * s.on, r: (s) => pit(0.96 + 0.08 * s.dive), grain: [0.3, 0.6] },
    // the air over wings and wires at speed
    { a: 'whoosh', type: 'bed', g: (s) => 0.5 * ss(25, 60, s.v) ** 2, grain: [0.4, 0.8] },
  ] },
  airship: { ref: 80, vol: 1, vmax: 14, layers: [
    // the props' low drone (two engines, slightly apart in speed: they beat against each other as a big ship's do)
    { a: 'air_run', type: 'loop', g: (s) => 0.5 * (0.6 + 0.4 * s.thr) * s.on, r: (s) => pit(0.86 + 0.08 * s.thr) },
    { a: 'air_run', type: 'loop', g: (s) => 0.38 * (0.6 + 0.4 * s.thr) * s.on, r: (s) => pit(0.885 + 0.08 * s.thr) },
    // the engines themselves, as a phone hears them: two early rotaries' clatter and bark, slowed (gondola engines of 1905-1915)
    { a: 'bip_idle', type: 'loop', g: (s) => 0.22 * (0.6 + 0.4 * s.thr) * s.on, r: (s) => pit(0.86 + 0.06 * s.thr), bright: () => 0.15 },
    { a: 'bip_idle', type: 'loop', g: (s) => 0.16 * (0.6 + 0.4 * s.thr) * s.on, r: (s) => pit(0.875 + 0.06 * s.thr), bright: () => 0.15 },
    // the frame's timber and wire creaking, the gas-bags' fabric fluttering in the wind of its going
    { a: 'air_creak', type: 'bed', g: () => 0.17, r: () => rnd(0.88, 0.95), grain: [0.6, 1.2] },
    { a: 'air_flutter', type: 'bed', g: (s) => 0.14 * (0.6 + 0.4 * cl(s.v / 10)), r: () => 0.88, grain: [0.4, 0.8] },
  ] },
  // the land-ship: its own moments are the LandShip methods (steps, slide, arms, gun, tearing, the end); here what runs between them
  landship: { ref: 15, vol: 0.62, vmax: 3.5, layers: [
    // the steam engine: a slow heavy beat, and the pistons and valve gear working
    { a: 'ls_engine', type: 'loop', g: (s) => 0.5 * (0.55 + 0.45 * s.thr) * s.on, r: (s) => pit(0.86 + 0.2 * s.thr), bright: (s) => s.thr },
    { a: 'ls_pistons', type: 'loop', g: (s) => 0.45 * (0.4 + 0.6 * s.thr) * s.on, r: (s) => pit(0.88 + 0.16 * s.thr) },
    // the funnels venting: a burst of steam every few seconds, more often with the engine working
    { a: 'ls_hiss', type: 'pulse', g: (s) => 0.5 * s.on * (1 - s.hush), hz: (s) => 0.14 + 0.12 * s.thr, beats: () => [[0, 1], [0.62, 0.6]], r: () => rnd(0.86, 1.0) },
    // the iron of the body groaning as it walks or drags
    { a: 'ls_groan', type: 'bed', g: (s) => 0.15 * ss(0.05, 1.5, s.v) * (1 - 0.4 * s.slide) + 0.25 * s.slide * ss(0.05, 1, s.v), r: () => rnd(0.86, 0.94), grain: [0.5, 1.0] },
    // on its belly: iron scraping and stone grinding, as fast as it slides
    { a: 'ls_scrape', type: 'bed', g: (s) => 1.8 * s.slide * ss(0.05, 1.2, s.v), r: (s) => pit(0.88 + 0.12 * cl(s.v / 3)), grain: [0.3, 0.7] },
    { a: 'ls_grind', type: 'bed', g: (s) => 1.4 * s.slide * ss(0.05, 1.5, s.v), r: (s) => pit(0.86 + 0.1 * cl(s.v / 3)), grain: [0.4, 0.9] },
  ] },
  // the field gun: two 1.3 m wooden wheels with iron tyres on cobbles, the carriage, the axle, the crew
  fieldgun: { ref: 6, vol: 0.75, vmax: 2.5, layers: [
    { a: 'gun_wheels', type: 'bed', g: (s) => 0.95 * ss(0.05, 1.2, s.v), r: (s) => pit(0.86 + 0.24 * cl(s.v / 2.5)), grain: [0.3, 0.6] },
    { a: 'gun_rattle', type: 'bed', g: (s) => 0.65 * ss(0.1, 1.5, s.v), r: (s) => pit(0.9 + 0.15 * cl(s.v / 2.5)), grain: [0.25, 0.5] },
    // the axle squeaks once a turn of the wheel (4.1 m), not every time
    { a: 'gun_squeak', type: 'pulse', g: (s) => 0.9 * ss(0.1, 0.8, s.v), hz: (s) => s.v / 4.1, beats: () => [[0, 1], [0.5, 0.45]], r: () => rnd(0.9, 1.08) },
    // the men heaving: hardest from standing and uphill (push effort), a grunt on each shove
    { a: 'gun_grunt', type: 'pulse', g: (s) => 1.1 * s.push, hz: (s) => s.push > 0.05 ? 0.38 + 0.2 * s.push : 0, beats: () => [[0, 1], [0.42, 0.7], [0.7, 0.5]], r: () => rnd(0.92, 1.06) },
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
  // the motorcar: pitch follows the engine's revs (rpm 0..1): standing, the throttle revs it; moving, the road speed in the gear does
  // (rpm = max(idle + throttle, speed / gear top)), so it climbs through each gear and drops at the change
  car: { ref: 8, vol: 2.2, vmax: 14, layers: [
    { a: 'car_idle', type: 'loop', g: (s) => 0.7 * (1 - ss(0.3, 0.6, s.rpm)) * s.on, r: (s) => pit(0.94 + 0.5 * s.rpm) },
    { a: 'car_run', type: 'loop', g: (s) => 0.85 * ss(0.3, 0.6, s.rpm) * (0.6 + 0.4 * s.thr) * s.on, r: (s) => pit(0.85 + 0.32 * s.rpm), bright: (s) => 0.6 * s.thr },
    { a: 'car_rattle', type: 'bed', g: (s) => 0.2 * ss(0.3, 6, s.v) * s.on + 0.1 * ss(0.3, 6, s.v), r: (s) => pit(0.92 + 0.12 * cl(s.v / 14)), grain: [0.25, 0.5] },
  ] },
  // the bicycle: pedalling (extra.pedal 1) the chain runs over the sprocket and the cranks creak twice a turn (5 m a turn: a 1905
  // roadster's gear); coasting (pedal 0) only the freewheel's pawls tick, faster the faster it rolls; the tyres hiss on the stone
  // level: a rider passing 5 m away reads about -23 LUFS on a phone (as loud as your own steps), coasting under it by a few dB, not silent
  bicycle: { ref: 4, vol: 1.25, vmax: 7, layers: [
    { a: 'bike_chain', type: 'loop', g: (s) => 0.6 * s.pedal * ss(0.3, 2, s.v), r: (s) => pit(0.88 + 0.24 * cl(s.v / 7)) },
    { a: 'bike_crank', type: 'pulse', g: (s) => 0.45 * s.pedal * ss(0.3, 1.5, s.v), hz: (s) => s.pedal > 0.05 ? s.v / 5 : 0, beats: () => [[0, 1], [0.5, 0.75]], r: () => rnd(0.92, 1.06) },
    { a: 'bike_free', type: 'bed', g: (s) => 1.2 * (1 - s.pedal) * ss(0.4, 2.5, s.v), r: (s) => pit(0.86 + 0.28 * cl(s.v / 7)), grain: [0.2, 0.4] },
    // the tyres on the cobbles, a touch louder coasting (nothing else covers them), and the frame and mudguards rattling over the stones
    { a: 'bike_tyre', type: 'bed', g: (s) => (0.5 + 0.25 * (1 - s.pedal)) * ss(0.3, 5, s.v), r: (s) => pit(0.9 + 0.15 * cl(s.v / 7)), grain: [0.25, 0.5] },
    { a: 'wag_jingle', type: 'bed', g: (s) => 0.12 * ss(1, 5, s.v), r: () => rnd(1.05, 1.12), grain: [0.2, 0.4] },
  ] },
};
/** one-shots per kind and event: asset, level */
const SHOTS: Partial<Record<Kind, Partial<Record<MoverEvent, [string, number]>>>> = {
  train: { whistle: ['train_whistle', 0.75], whistle_long: ['train_whistle_long', 0.8], brake: ['train_brake', 1.0], start: ['train_whistle_long', 0.6] },
  biplane: { start: ['bip_start', 0.9] },
  landship: { start: ['ls_hiss', 0.8], stop: ['ls_hiss', 0.8] },
  wagon: { stop: ['wag_stop', 0.7], snort: ['snort', 0.5] },
  horse: { snort: ['snort', 0.6] },
  car: { start: ['car_start', 0.9] },
  bicycle: { bell: ['bike_bell', 1.6] },
};
/** after a start shot, the engine comes in this many seconds later (it has caught) */
const CATCH: Partial<Record<Kind, number>> = { biplane: 1.2, car: 1.5, landship: 0.6, train: 0 };

const REVERB_S = 1.7, WET = 0.16;

export class Movers {
  c: BaseAudioContext | null = null; out!: GainNode; private rev!: ConvolverNode; private buf = new Map<string, AudioBuffer>(); idx: Index = {};
  loaded: Promise<void> = Promise.resolve(); private list = new Set<M>(); private _muted = false;
  /** what happened, for the gate: [time, kind, event] */ log: [number, string, string][] = [];
  /** false only for tests: the travel delay is held at 0 (no Doppler, no lag), all else the same: the gate's dry reference */ doppler = true;
  build(c: BaseAudioContext, dest: AudioNode, base = '') {
    this.c = c; this.out = c.createGain(); this.out.gain.value = this.muted ? 0 : 1;
    const lim = c.createDynamicsCompressor(); lim.threshold.value = -8; lim.knee.value = 4; lim.ratio.value = 16; lim.attack.value = 0.001; lim.release.value = 0.15;
    // the compressor adds its own make-up gain (about +1.2 dB at these settings): taken back after it
    const trim = c.createGain(); trim.gain.value = 0.87; this.out.connect(lim); lim.connect(trim); trim.connect(dest);
    this.rev = c.createConvolver(); this.rev.buffer = this.impulse(); const rg = c.createGain(); rg.gain.value = 1; this.rev.connect(rg); rg.connect(this.out);
    this.loaded = (async () => {
      try { this.idx = await (await fetch(base + DIR + 'index.json')).json() as Index; } catch { this.idx = {}; }
      await Promise.all(Object.keys(this.idx).map(async (k) => { try { const b = await (await fetch(base + DIR + k + '.mp3')).arrayBuffer(); this.buf.set(k, await c.decodeAudioData(b)); } catch { /* the fallback below */ } }));
    })();
    return this.loaded;
  }
  /** muted: the output is silent within 10 ms and nothing new is scheduled (movers keep their state, so unmuting carries on); as in Steps */
  get muted() { return this._muted; }
  set muted(on: boolean) { this._muted = on; if (this.c) { const t = this.c.currentTime; hold(this.out.gain, t); this.out.gain.setTargetAtTime(on ? 0 : 1, t, on ? 0.002 : 0.05); } }
  mute(on: boolean) { this.muted = on; }
  add(kind: 'landship', o?: MoverOpts): LandShip;
  add(kind: 'fieldgun', o?: MoverOpts): FieldGun;
  add(kind: Kind, o?: MoverOpts): Mover;
  add(kind: Kind, o: MoverOpts = {}): Mover { const m = new M(this, kind, o); this.list.add(m); return m; }
  /** call every frame: dt in s, where the ears are and where they face */
  tick(dt: number, at: Vec, fwd: Vec = { x: 0, y: 0, z: -1 }) { if (!this.c || this._muted) return; for (const m of this.list) m.tick(dt, at, fwd); }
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

class M implements LandShip, FieldGun {
  private ems: Em[] = []; private lay: Lay[] = []; private p: Vec = { x: 0, y: 0, z: 0 }; private v: Vec = { x: 0, y: 0, z: 0 }; private vGiven = false;
  private thr = -1; private ex: Extra = {}; private s: St = { v: 0, thr: 0, dive: 0, pedal: 1, d: 0, on: 1, acc: 0, slide: 0, brk: 0, rpm: 0.12, push: 0, hush: 0 }; private def: KindDef; private seen = false; private dead = false; private t0: number;
  private on = 1; private startAt = -1; private wantStart: boolean; private moving = false; private vPrev = 0; private braking = 0; private pass = true; private snortAt = 0; private lastPos: Vec | null = null;
  private shots: AudioBufferSourceNode[] = []; private sliding = false; private hushTill = 0; private pushV = -1; private gear = 0; private dying = -1;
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
    if (this.kind === 'landship' && e === 'start') this.shot('ls_chain', 0.7, 0, 0.9, c.currentTime + 0.35);
    if (this.kind !== 'landship') return;
    if (e === 'step') this.doStep(1); else if (e === 'slide' || e === 'unslide') this.doSlide(e === 'slide'); else if (e === 'arm') this.doArm();
    else if (e === 'charge') this.doCharge(1.3); else if (e === 'fire' || e === 'cannon') this.doFire(e === 'fire'); else if (e === 'tear' || e === 'tear_big') this.doTear(e === 'tear' ? 0.4 : 0.9);
    else if (e === 'breakup') this.doBreak(); }
  // ---- the land-ship's moments (and the field gun's push); each also lands in the log
  step(weight = 1) { this.note('step'); this.doStep(weight); }
  slide(on: boolean) { this.note(on ? 'slide' : 'unslide'); this.doSlide(on); }
  arm() { this.note('arm'); this.doArm(); }
  charge(sec = 1.3) { this.note('charge'); this.doCharge(sec); }
  fire(big = true) { this.note(big ? 'fire' : 'cannon'); this.doFire(big); }
  tear(size = 0.5) { this.note(size >= 0.6 ? 'tear_big' : 'tear'); this.doTear(size); }
  breakup() { this.note('breakup'); this.doBreak(); }
  gunPush(speed: number) { this.pushV = Math.max(0, speed); }
  private note(e: string) { this.mv.log.push([+this.mv.c!.currentTime.toFixed(3), this.kind, e]); }
  private ok() { return this.kind === 'landship' && !this.dead; }
  /** a foot comes down: iron on stone (pitched down: it is huge), the ground's thud under it, its chains swinging after; then the
   *  steam of the lift as the next leg comes up */
  private doStep(w: number) { if (!this.ok()) return; const t = this.mv.c!.currentTime, k = cl(w, 0.2, 1.5);
    this.shot('ls_foot', 2.6 * k, 0, rnd(0.87, 0.9), t); this.shot('ls_thud', 1.8 * k, 0, rnd(0.86, 0.9), t + 0.012);
    this.shot('ls_chain', 1.0 * k, 0, rnd(0.88, 1.0), t + rnd(0.08, 0.16)); this.shot('ls_hiss', 0.35 * k, 0, rnd(0.95, 1.02), t + 0.5); }
  /** down on its belly (a heavy crash and thud as it drops) and sliding; or it stops sliding */
  private doSlide(on: boolean) { if (!this.ok() || on === this.sliding) return; this.sliding = on; const t = this.mv.c!.currentTime;
    if (on) { this.shot('ls_tear', 1.0, 0, 0.88, t, 2); this.shot('ls_thud', 1.3, 0, 0.86, t + 0.05); this.shot('ls_foot', 0.9, 0, 0.86, t + 0.1, 0); } }
  /** an iron arm swings: its ratchet, the steam ram driving it, the hiss of the ram */
  private doArm() { if (!this.ok()) return; const t = this.mv.c!.currentTime;
    this.shot('ls_arm', 0.9, 0, rnd(0.88, 0.96), t, Math.random() < 0.5 ? 0 : 1); this.shot('ls_arm', 1.0, 0, rnd(0.86, 0.92), t + 0.25, Math.random() < 0.5 ? 2 : 3);
    this.shot('ls_hiss', 0.5, 0, 1.05, t + 0.1); }
  /** the great gun charging: steam pressure and a whine rising for `sec` (pitch climbing 0.86 to 1.14, as loud as it gets), then cut */
  private doCharge(sec: number) { if (!this.ok()) return; const c = this.mv.c!, t = c.currentTime, d = cl(sec, 0.3, 4);
    this.hushTill = t + d + 0.3;   // the funnels hold their steam while the gun takes it
    const x = this.shot('ls_charge', 0.9, 0, 0.86, t); if (!x) return; const [src, g] = x, dur = src.buffer!.duration;
    src.loop = d > 1.5; src.loopStart = 0.4; src.loopEnd = Math.min(dur - 0.05, 1.6);
    src.playbackRate.setValueAtTime(0.86, t); src.playbackRate.linearRampToValueAtTime(1.14, t + d);
    g.gain.setValueAtTime(0.9, t); g.gain.linearRampToValueAtTime(1.7, t + d); g.gain.setTargetAtTime(0, t + d, 0.03); src.stop(t + d + 0.25);
  }
  /** the great gun (or a lesser cannon) fires: the shot, the ground thumped, the steam blown back */
  private doFire(big: boolean) { if (!this.ok()) return; const t = this.mv.c!.currentTime;
    this.shot('ls_fire', big ? 1.5 : 0.9, 0, big ? rnd(0.86, 0.9) : rnd(1.0, 1.1), t); if (big) { this.shot('ls_thud', 1.2, 0, 0.86, t + 0.01); this.shot('ls_hiss', 0.6, 0, 0.95, t + 0.35); } }
  /** a piece tears off (size 0..1: a plate .. a leg or a funnel): the tearing, then it falling and hitting the ground */
  private doTear(size: number) { if (!this.ok()) return; const t = this.mv.c!.currentTime, z = cl(size);
    const tk = z < 0.3 ? 0 : z < 0.6 ? 1 + Math.floor(Math.random() * 2) : 3 + Math.floor(Math.random() * 2);
    this.shot('ls_tear', 0.7 + 0.6 * z, 0, pit(1.08 - 0.22 * z), t, tk);
    if (z >= 0.3) { const fall = 0.45 + 0.5 * z; this.shot('ls_thud', 0.6 + 0.6 * z, 0, 0.86, t + fall); this.shot('ls_foot', 0.4 + 0.5 * z, 0, 0.88, t + fall + 0.02); this.shot('ls_chain', 0.5, 0, 0.9, t + fall + 0.1); } }
  /** the end: the boiler goes, plates and frame tear and fall for seconds, the engine dies */
  private doBreak() { if (!this.ok()) return; const t = this.mv.c!.currentTime;
    this.shot('ls_break', 1.05, 0, 0.9, t); this.shot('ls_break', 1.0, 0, 0.86, t + 2.6); this.shot('ls_hiss', 1.0, 0, 0.86, t + 0.15); this.shot('ls_thud', 1.0, 0, 0.86, t + 0.02);
    ([[0.5, 3], [1.3, 4], [2.2, 1], [3.1, 2], [3.8, 3], [4.4, 4], [5.1, 1]] as [number, number][]).forEach(([dt, tk]) => this.shot('ls_tear', 1.7, 0, rnd(0.86, 0.95), t + dt, tk));
    ([[1.8, 1.3], [2.9, 1.2], [4.3, 1.3], [5.0, 1.3], [5.6, 1.1]] as [number, number][]).forEach(([dt, v]) => this.shot('ls_thud', v, 0, 0.86, t + dt));
    this.dying = t + 0.4; this.sliding = false; }
  remove() { if (this.dead) return; this.dead = true; const c = this.mv.c!, t = c.currentTime;
    for (const e of this.ems) { hold(e.dist.gain, t); e.dist.gain.setTargetAtTime(0, t, 0.3); hold(e.send.gain, t); e.send.gain.setTargetAtTime(0, t, 0.3); }
    for (const l of this.lay) { hold(l.g.gain, t); l.g.gain.setTargetAtTime(0, t, 0.3); for (const x of l.live) { try { x.stop(t + 2); } catch { /* done */ } } }
    for (const x of this.shots) { try { x.stop(t + 2); } catch { /* done */ } }
    this.mv.drop(this); }
  /** a one-shot: a random take of the asset (or take `take`), at `at` (now if 0); returns its source and gain */
  private shot(k: string, vol: number, em = 0, rate = 1, at = 0, take = -1): [AudioBufferSourceNode, GainNode] | null { const c = this.mv.c!, b = this.mv.get(k), a = this.mv.idx[k]; if (!b || this.dead || this.mv.muted) return null;
    const takes = a && a.shape === 'shot' ? a.takes : [[0, b.duration, 0] as [number, number, number]], tk = takes[take >= 0 ? Math.min(take, takes.length - 1) : Math.floor(Math.random() * takes.length)];
    const s = c.createBufferSource(), g = c.createGain(); s.buffer = b; s.playbackRate.value = rate; g.gain.value = vol; s.connect(g); g.connect(this.ems[em].pre);
    const t = Math.max(c.currentTime, at || c.currentTime); if (k === 'ls_charge') s.start(t, tk[0]); else s.start(t, tk[0], tk[1]); s.onended = () => g.disconnect(); this.shots.push(s); if (this.shots.length > 40) this.shots.shift(); return [s, g]; }
  tick(dt: number, L: Vec, F: Vec) {
    if (!this.seen || this.dead) return; const c = this.mv.c!, now = c.currentTime;
    // speed: given, or from the last position
    if (!this.vGiven && this.lastPos && dt > 0) this.v = { x: (this.p.x - this.lastPos.x) / dt, y: (this.p.y - this.lastPos.y) / dt, z: (this.p.z - this.lastPos.z) / dt };
    this.lastPos = { ...this.p };
    let sp = Math.hypot(this.v.x, this.v.y, this.v.z); const s = this.s;
    if (this.kind === 'fieldgun' && this.pushV >= 0) sp = Math.max(sp, this.pushV);   // the crew's push, when the game moves it by hand
    s.acc = dt > 0 ? (sp - this.vPrev) / dt : 0; this.vPrev = sp; s.v = sp;
    s.thr = this.thr >= 0 ? cl(this.thr) : cl(0.25 + 0.75 * sp / this.def.vmax); s.dive = cl(this.ex.dive ?? 0); if (now < this.braking) s.thr = Math.min(s.thr, 0.12);   // the driver shuts the regulator to brake
    s.pedal += (cl(this.ex.pedal ?? 1) - s.pedal) * cl(dt * 6);
    const k = cl(dt * 4); s.slide += ((this.sliding ? 1 : 0) - s.slide) * k;
    // the brakes: as hard as it slows (or as the game says), smoothed
    s.brk += (Math.max(cl(-s.acc / 1.6) * (s.acc < -0.25 ? 1 : 0), cl(this.ex.brake ?? 0)) - s.brk) * cl(dt * (s.acc < -0.25 ? 4 : 1.5));
    // the field gun: the crew's effort, most when it starts off from standing
    if (this.kind === 'fieldgun') s.push += ((sp > 0.05 ? cl(0.45 + sp / 3 + Math.max(0, s.acc) * 0.8) : 0) - s.push) * cl(dt * 2);
    // the motorcar's revs: a gear for the speed (up at 90% of its top, down at 35%), then rpm = max(idle + throttle, speed / gear top)
    if (this.kind === 'car') { while (this.gear < GEARS.length - 1 && sp > GEARS[this.gear] * 0.9) this.gear++; while (this.gear > 0 && sp < GEARS[this.gear - 1] * 0.35) this.gear--;
      const want = Math.max(0.12 + (sp < 0.5 ? 0.88 : 0.3) * s.thr, sp / GEARS[this.gear]); s.rpm += (cl(want) - s.rpm) * cl(dt * (want > s.rpm ? 4 : 2.5)); }
    s.hush += ((now < this.hushTill ? 1 : 0) - s.hush) * cl(dt * 8);
    if (this.dying > 0 && now >= this.dying) { this.on = 0; this.dying = -1; }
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
      const P = a && a.shape === 'loop' ? a.P : 0, Ln = a && a.shape === 'loop' ? a.L : b.duration, X = 0.35; if (l.next < now + TUNE.lead) l.next = now + TUNE.lead;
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
      const [lo, hi] = d.grain ?? [0.3, 0.6]; if (l.next < now + TUNE.lead) l.next = now + TUNE.lead;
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
/** a curve is never scheduled at the very moment read: on a live context the clock can pass it before the call, and Chrome then clamps
 *  the curve's start and throws on the next value that touches it ("overlaps setValueCurveAtTime") */
export const TUNE = { /** s ahead of the clock a crossfade curve starts (a test may set 0 to show the race) */ lead: 0.03 };
const hold = (p: AudioParam, t: number) => { if (p.cancelAndHoldAtTime) p.cancelAndHoldAtTime(t); else p.cancelScheduledValues(t); };
const SINE = new Float32Array(33).map((_, i) => Math.sin(Math.PI * i / 32)), RISE = new Float32Array(17).map((_, i) => Math.sin(Math.PI / 2 * i / 16)), FALL = RISE.slice().reverse();
