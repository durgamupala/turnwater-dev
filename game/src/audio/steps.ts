/* FOOTSTEPS (foley): the hero's boots, the squad and marching lines (1..500 men), civilians, horses, and the street run's vault and dive.
   Every sound is a real recorded step, hoof, body fall, buckle or drum stroke (CC0, game/public/audio/steps/credits.json), packed one mp3
   sprite per ground (tools/audio/steps_build.py). Nothing loops and nothing ticks like a machine: each footfall picks a take it has not
   just played (>= 8 per ground and pool), pitch +-4%, level +-2 dB. The hero walks like a man, not a metronome and not a limp: his stride
   varies 2-4% (left and right within 1%, a slow drift, now and then a short or long step, +-12 ms), the left foot a shade darker in tone;
   running he lands on the ground's run takes, and his sling, buckles and canteen rattle after the footfall.
   Groups are a few "files" of men, each playing a cluster of many real steps baked at load, phased against each other: the texture
   thickens with the number of men, a long column stretches from head to tail, the sound smears and darkens with distance (6 dB per
   doubling past 10 m, air takes the top, the street throws a slap back past 30 m); gear clinks among them; marching in step they keep
   drill time (116 paces a minute, 165 at the double) to a side drum beating a 2/4 quick march (strokes, ghost taps, flams, rolls).
   Civilians wear shoes: leather soles and women's heels on hard ground. Horses have shod hooves ringing on setts, hooves on dirt,
   a gallop on hard ground, and the rumble of a charge under many horses.

   How a page uses it (each page has its own AudioContext):
     const steps = new Steps(); steps.build(ctx, someGainNode);                      // loads all grounds; or build(ctx, dest, { grounds: ['cobble'] })
     every frame:  steps.walk(dt, heroSpeed, 'cobble', heroPan);                   // 0 = standing; ~1.4 walk; ~4 run (m/s). Stopping scuffs by itself.
                   steps.march(dt, 300, 1.4, 'mud', 35, -0.2, { key: 'foe', inStep: true });   // a column marching in step at 35 m, a little left
                   steps.march(dt, 12, 2.5, 'cobble', 8, 0.3, { key: 'squad' });              // your squad advancing (out of step)
                   steps.crowd(dt, 40, 1.0, 'cobble', 25, 0, 'square');                         // civilians (shoes and heels, never in step)
                   steps.hooves(dt, 6, 'trot', 'cobble', 30, 0.4, 'riders');
     events:       steps.land('mud', 1); steps.turn('gravel'); steps.stop('wood');
                   steps.vault('cobble');                 // over a barricade: push-off, gear in the air, a heavy landing
                   steps.dive('dirt', 0, 'sandbags');     // into cover: the body onto sandbags / boards / the ground, rifle and kit after
   A group that is not called for 1.5 s fades out and is freed. dt is in seconds (cap it, as pages do, at 0.05).
   steps.muted = true silences it at once (and schedules nothing); steps.vol scales it.
   Every step take of a ground is levelled to the same phone-band energy over its first 200 ms, so no footfall drops out.
   Levels (into dest at unity, phone-voiced): the hero walking about -25..-28 LUFS on a phone, running about -23; 300 men at 20 m about -22;
   six trotting horses at 20 m about -25. steps.vol scales all.
   Gate: tools/audio/gate_steps.py on renders from tools/audio/steps_render.mjs (assets: steps_fetch.py, steps_fetch_fsd.py, steps_build.py). */

export type Ground = 'cobble' | 'mud' | 'gravel' | 'grass' | 'wood' | 'stone' | 'snow' | 'boards' | 'dirt';
export type Gait = 'walk' | 'trot' | 'canter' | 'gallop';
export type Cover = 'sandbags' | 'boards' | 'ground';
export const GROUNDS: Ground[] = ['cobble', 'mud', 'gravel', 'grass', 'wood', 'stone', 'snow', 'boards', 'dirt'];
export type MarchOpts = { key?: string; /** all on the same foot, in drill time, to the drum */ inStep?: boolean; /** the side drum (default: in step and >= 20 men) */ drum?: boolean; /** 0..1 gear clinks (default 1) */ gear?: number;
  /** civilians: shoes and heels, softer, no gear */ soft?: boolean; /** civilians: the share of women's heels (default 0.4) */ women?: number; /** stereo spread of the group, 0..1 (default grows with n) */ width?: number; /** paces a minute in step (default 116, 165 at the double) */ cadence?: number };
/** what was scheduled (for the gate): set steps.trace = [] to record */
export type StepEv = { t: number; k: string; g: string; i: number; v: number; key?: string; foot?: string; /** which file of the group */ f?: number; pool?: string };

type Take = { at: number; dur: number; foot: string; ref: number };
type Sprite = { b: AudioBuffer; pools: Record<string, Take[]> };
type Play = { gain: number; rate?: number; pan?: number; to?: AudioNode; off?: number; att?: number; dur?: number };
type Hero = { t: number; moving: boolean; top: number; foot: number; wander: number; g: Ground };
type Voice = { off: number; t: number; wander: number; pan: number; foot: number };
type Group = { kind: 'march' | 'hoof'; t: number; beat: number; voices: Voice[]; bus: GainNode; shelf: BiquadFilterNode; lp: BiquadFilterNode; pan: StereoPannerNode; slap: GainNode; seen: number; gearT: number; herdT: number; wander: number; order: number[] };

const META = 'steps.json';
const HARD = new Set<Ground>(['cobble', 'stone', 'wood', 'boards']);
const SOFT = new Set<Ground>(['mud', 'grass', 'snow', 'dirt']);
/** the natural loudness of each ground (a heel on setts is loud, grass and snow are soft) */
const GROUND_VOL: Record<Ground, number> = { cobble: 1.69, stone: 1.37, wood: 1.72, gravel: 1.79, grass: 1.36, mud: 1.4, snow: 1.35, boards: 1.79, dirt: 1.6 };
// ---------- the mix (linear, into dest) ----------
const HERO = 0.45;       // the hero walking on cobble: ~-25 LUFS phone
const RUN = 0.82;        // a running footfall (the run takes are heavier and denser already): ~-23.5
const MARCH = 0.118;     // one man in a group at 10 m
const CIVIL = 0.6;       // a civilian's shoe against a soldier's boot
const HOOF = 0.28;       // one horse at 10 m: six trotting on setts at 20 m ~-25 LUFS phone, louder than a squad
const LOOK = 0.03;       // schedule this far ahead of the clock (a frame is <= 50 ms)
const JIT = 0.012;       // a walking man's footfalls wander +-12 ms
const REF_D = 10;
const NCL = 16;          // baked clusters per ground: a beat never plays one twice

const rnd = (a: number, b: number) => a + Math.random() * (b - a);
const clamp = (x: number, a: number, b: number) => Math.max(a, Math.min(b, x));
const db = (x: number) => Math.pow(10, x / 20);
/** steps per second from speed (m/s): a walk ~1.8, a run ~2.85 */
export const cadence = (speed: number) => clamp(1.25 + 0.4 * speed, 1.3, 3.3);
const lvlAt = (d: number) => { d = Math.max(1, d); return d > REF_D ? REF_D / d : Math.sqrt(REF_D / d); };
const shuffle = (n: number) => { const a = [...Array(n).keys()]; for (let i = n - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };

export class Steps {
  /** overall level (0..1+); applied on the next call */
  vol = 1;
  private mute = false;
  /** true silences everything at once (a page's mute setting) and schedules nothing new; false brings it back */
  get muted() { return this.mute; }
  set muted(m: boolean) { this.mute = m; if (this.c && this.master) { const t = this.now(), g = this.master.gain; g.cancelScheduledValues(t); g.setValueAtTime(m ? this.vol : 0, t); g.linearRampToValueAtTime(m ? 0 : this.vol, t + 0.01); } }
  trace: StepEv[] | null = null;
  /** the clock (default the context's); an offline render can drive its own */
  clock: (() => number) | null = null;
  /** resolves when every requested sprite is decoded (the game never waits for it) */
  loaded: Promise<void> = Promise.resolve();
  private c: BaseAudioContext | null = null;
  private master!: GainNode; private heroBus!: GainNode; private crowdBus!: DynamicsCompressorNode;
  private base = 'audio/steps/';
  private meta: Promise<Record<string, Record<string, [number, number, string, number][]>>> | null = null;
  private sprites: Partial<Record<string, Sprite>> = {}; private asked = new Set<string>();
  private clusters: Record<string, AudioBuffer[]> = {};
  private last: Record<string, number[]> = {};
  private hero: Hero = { t: 0, moving: false, top: 0, foot: 0, wander: 0, g: 'cobble' };
  private groups = new Map<string, Group>();

  build(c: BaseAudioContext, dest: AudioNode, o: { base?: string; grounds?: Ground[] } = {}) {
    this.c = c; if (o.base) this.base = o.base;
    this.master = c.createGain(); this.master.gain.value = this.mute ? 0 : this.vol; this.master.connect(dest);
    this.heroBus = c.createGain(); this.heroBus.connect(this.master);
    // the crowd's own soft ceiling: hundreds of men thicken, never clip
    this.crowdBus = c.createDynamicsCompressor(); this.crowdBus.threshold.value = -14; this.crowdBus.knee.value = 8; this.crowdBus.ratio.value = 4; this.crowdBus.attack.value = 0.004; this.crowdBus.release.value = 0.25;
    this.crowdBus.connect(this.master);
    const want = [...new Set([...(o.grounds ?? GROUNDS), 'civil', 'hooves', 'kit'])] as string[];
    this.loaded = Promise.all(want.map((f) => this.need(f))).then(() => undefined);
    return this.loaded;
  }

  private now() { return this.clock ? this.clock() : this.c!.currentTime; }
  private lastVol = -1;
  /** follow steps.vol (never while muted) */
  private level() { if (this.mute || this.vol === this.lastVol) return; this.lastVol = this.vol; this.master.gain.setTargetAtTime(this.vol, this.now(), 0.02); }

  /** load one sprite (once); resolves when decoded */
  private need(name: string): Promise<void> {
    const c = this.c; if (!c || this.asked.has(name)) return Promise.resolve(); this.asked.add(name);
    this.meta ??= fetch(this.base + META).then((r) => r.json()).then((m: { files: Record<string, Record<string, [number, number, string, number][]>> }) => m.files);
    return Promise.all([this.meta, fetch(this.base + name + '.mp3').then((r) => r.arrayBuffer()).then((d) => c.decodeAudioData(d))]).then(([m, b]) => {
      const pools: Record<string, Take[]> = {}; const raw = m[name] ?? {};
      // the decoder may keep the mp3's priming samples: find each take's first loud sample again and shift the whole sprite by the median
      const x = b.getChannelData(0), sr = b.sampleRate, shifts: number[] = [];
      for (const takes of Object.values(raw)) for (const [at, dur, , ref] of takes) {
        let pk = 0; const a = Math.max(0, Math.floor((at - 0.01) * sr)), e = Math.min(x.length, Math.floor((at + dur + 0.08) * sr));
        for (let i = a; i < e; i++) pk = Math.max(pk, Math.abs(x[i]));
        for (let i = Math.max(0, Math.floor((ref - 0.015) * sr)); i < e; i++) if (Math.abs(x[i]) > 0.25 * pk) { shifts.push(i / sr - ref); break; }
      }
      shifts.sort((p, q) => p - q); const sh = clamp(shifts.length ? shifts[shifts.length >> 1] : 0, 0, 0.08);
      for (const [pool, takes] of Object.entries(raw)) pools[pool] = takes.map(([at, dur, foot, ref]) => ({ at: at + sh, dur, foot, ref: ref + sh }));
      this.sprites[name] = { b, pools }; this.log({ t: sh, k: 'shift', g: name, i: shifts.length, v: 0 });
    }).catch(() => { this.asked.delete(name); });
  }

  private pool(file: string, pool = file): { s: Sprite; t: Take[] } | null {
    const s = this.sprites[file]; if (!s) { void this.need(file); return null; }
    const t = s.pools[pool]; return t && t.length ? { s, t } : null;
  }

  /** a take of the pool it has not played in the last few picks (never the same twice in a row), on the asked foot when it can */
  private pick(file: string, pool: string, foot = ''): number {
    const p = this.pool(file, pool)!; const n = p.t.length, key = file + '/' + pool, last = (this.last[key] ??= []);
    const avoid = new Set(last.slice(-Math.min(n - 1, n >= 8 ? 3 : 1)));
    const free = [...Array(n).keys()].filter((k) => !avoid.has(k)), on = foot ? free.filter((k) => !p.t[k].foot || p.t[k].foot === foot) : free;
    const from = on.length && Math.random() < 0.8 ? on : free, i = from[Math.floor(Math.random() * from.length)] ?? 0;
    last.push(i); if (last.length > 6) last.shift(); return i;
  }

  private play(file: string, pool: string, i: number, when: number, o: Play) {
    const c = this.c, p = this.pool(file, pool); if (!c || !p || this.mute) return;
    const tk = p.t[i], src = c.createBufferSource(), g = c.createGain(); src.buffer = p.s.b; const r = o.rate ?? 1; src.playbackRate.value = r;
    const off = o.off ?? 0, dur = Math.min(o.dur ?? tk.dur, tk.dur - off), t0 = Math.max(when, c.currentTime);
    if (o.att || off) { g.gain.setValueAtTime(0, t0); g.gain.linearRampToValueAtTime(o.gain, t0 + Math.max(o.att ?? 0, 0.004)); } else g.gain.value = o.gain;
    if (off || dur < tk.dur) { g.gain.setValueAtTime(o.gain, t0 + Math.max(0.005, dur / r - 0.03)); g.gain.linearRampToValueAtTime(0, t0 + dur / r); }
    src.connect(g);
    if (o.pan) { const pn = c.createStereoPanner(); pn.pan.value = clamp(o.pan, -1, 1); g.connect(pn).connect(o.to ?? this.heroBus); } else g.connect(o.to ?? this.heroBus);
    src.start(t0, tk.at + off, dur); src.onended = () => { src.disconnect(); g.disconnect(); };
  }

  private log(e: StepEv) { if (this.trace) this.trace.push(e); }

  // ---------------- the hero ----------------
  /** call every frame: speed in m/s (0 standing), the ground under the boots, pan -1..1 */
  walk(dt: number, speed: number, ground: Ground, pan = 0) {
    if (!this.c) return; this.level(); const h = this.hero; h.g = ground;
    const moving = speed > 0.25;
    if (!moving) {
      if (h.moving && h.top > 0.9) this.stop(ground, pan, h.top > 2.6 ? 1 : 0.6);
      h.moving = false; h.top = 0; h.t = 0.11; return;
    }
    if (!h.moving) { h.moving = true; h.t = Math.min(h.t, 0.11); }
    h.top = Math.max(h.top * Math.exp(-dt / 0.6), speed);
    const cad = cadence(speed); if (h.t > 1.4 / cad) h.t = 1 / cad;
    h.t -= dt;
    if (h.t > 0) return;
    const late = -h.t; h.foot ^= 1;
    // the next stride: left and right within 1%, a slow drift of +-2%, one step in twenty a little short or long (a loose sett)
    h.wander = clamp(h.wander * 0.85 + rnd(-0.01, 0.01), -0.025, 0.025);
    const adj = Math.random() < 0.06 ? rnd(0.035, 0.055) * (Math.random() < 0.5 ? -1 : 1) : 0;
    h.t += (1 / cad) * (1 + (h.foot ? 0.008 : -0.008) + h.wander + adj);
    this.footfall(ground, this.now() + LOOK - late + rnd(-JIT, JIT), speed, pan, h.foot ? 'L' : 'R');
  }

  /** one of the hero's footfalls at `when` */
  private footfall(ground: Ground, when: number, speed: number, pan: number, foot: string) {
    if (!this.pool(ground)) return;
    const run = clamp((speed - 2) / 1.6, 0, 1), useRun = run > 0.4 && !!this.pool(ground, 'run') && Math.random() < 0.3 + 0.7 * run, pool = useRun ? 'run' : ground;
    const i = this.pick(ground, pool, foot);
    const v = HERO * GROUND_VOL[ground] * (1 + (RUN - 1) * run) * db(rnd(-1, 1));   // every footfall within a dB of the last two takes' level; left and right alike, only the tone differs
    const rate = rnd(0.96, 1.04) * (foot === 'L' ? 0.992 : 1.008) * (1 + 0.02 * run);
    this.play(ground, pool, i, when, { gain: v, rate, pan });
    this.log({ t: when, k: 'hero', g: ground, i, v, foot, pool });
    if ((ground === 'wood' || ground === 'boards') && Math.random() < 0.2) this.kit('creak', when + rnd(0.02, 0.07), v * db(-9), pan, rnd(0.9, 1.12));
    // gear: when running, the sling, belt and canteen rattle after each footfall; walking, now and then
    if (Math.random() < 0.12 + 0.68 * run) {
      const r = Math.random(), k = r < 0.55 ? 'buckle' : r < 0.82 ? 'leather' : 'clink';
      this.kit(k, when + rnd(0.025, 0.07), v * db(rnd(-12, -8)) * (0.5 + 0.5 * run), pan + rnd(-0.1, 0.1));
      if (run > 0.6 && Math.random() < 0.35) this.kit(Math.random() < 0.5 ? 'clink' : 'buckle', when + rnd(0.09, 0.16), v * db(-15), pan);
    }
  }

  private kit(pool: string, when: number, gain: number, pan = 0, rate = rnd(0.94, 1.06), to?: AudioNode, dur?: number) {
    if (!this.pool('kit', pool)) return; const i = this.pick('kit', pool); this.play('kit', pool, i, when, { gain, rate, pan, to, dur }); this.log({ t: when, k: pool, g: 'kit', i, v: gain });
  }

  private ground(ground: Ground, when: number, gain: number, rate: number, pan: number, o: Partial<Play> = {}) {
    if (!this.pool(ground)) return -1; const i = this.pick(ground, ground); this.play(ground, ground, i, when, { gain, rate, pan, ...o }); return i;
  }

  /** a stop: the last foot drags in (a real scuff) and the gear settles (walk() calls it by itself when the hero stops) */
  stop(ground: Ground = this.hero.g, pan = 0, power = 0.7) {
    if (!this.c || !this.pool(ground)) return; const t = this.now() + LOOK + rnd(0.08, 0.14), v = HERO * GROUND_VOL[ground] * power;
    this.kit('scuff', t, v * (SOFT.has(ground) ? 0.35 : 0.6), pan, rnd(0.95, 1.05));
    const i = this.ground(ground, t + rnd(0.02, 0.05), v * 0.55, rnd(0.95, 1.02), pan);
    this.kit('leather', t + 0.08, v * db(-10), pan); if (power > 0.8) this.kit('buckle', t + 0.14, v * db(-11), pan);
    this.log({ t, k: 'stop', g: ground, i, v });
  }

  /** a quick turn on the spot: a twist of the sole */
  turn(ground: Ground = this.hero.g, pan = 0) {
    if (!this.c || !this.pool(ground)) return; const t = this.now() + LOOK, v = HERO * GROUND_VOL[ground] * 0.5;
    this.kit('scuff', t, v * 0.8, pan, rnd(1.0, 1.1), undefined, 0.25);
    this.kit('leather', t + 0.03, v * db(-6), pan); this.log({ t, k: 'turn', g: ground, i: 0, v });
  }

  /** landing from a jump or a dive: boots, the ground, the kit (power 0..1.5) */
  land(ground: Ground = this.hero.g, power = 1, pan = 0) { if (this.c) this.landAt(this.now() + LOOK, ground, power, pan); }

  private landAt(t: number, ground: Ground, power: number, pan: number) {
    if (!this.pool(ground)) return; const v = HERO * GROUND_VOL[ground] * (0.65 + 0.35 * power);   // heavy, but under -1 dBTP with its layers
    const i = this.ground(ground, t, v, rnd(0.9, 0.95), pan);
    this.ground(ground, t + rnd(0.02, 0.04), v * 0.6, rnd(0.95, 1.02), pan);
    this.kit('land', t, v * 0.8, pan); this.kit('buckle', t + rnd(0.04, 0.08), v * db(-7), pan); this.kit('clink', t + rnd(0.1, 0.16), v * db(-12), pan);
    this.log({ t, k: 'land', g: ground, i, v });
  }

  /** over a barricade: the push-off scuff, the kit rattling in the air, a heavy landing on the far side (about 0.45 s later) */
  vault(ground: Ground = this.hero.g, pan = 0, power = 1) {
    if (!this.c || !this.pool(ground)) return; const t = this.now() + LOOK, v = HERO * GROUND_VOL[ground];
    this.kit('scuff', t, v * 0.7, pan, rnd(1.05, 1.15), undefined, 0.2);
    this.ground(ground, t + 0.01, v * 0.8, rnd(1.0, 1.05), pan);
    this.kit('leather', t + 0.08, v * db(-6), pan); this.kit('buckle', t + rnd(0.16, 0.22), v * db(-8), pan + 0.05); this.kit('clink', t + rnd(0.26, 0.32), v * db(-11), pan - 0.05);
    this.landAt(t + rnd(0.42, 0.5), ground, 1.2 * power, pan);
    this.log({ t, k: 'vault', g: ground, i: 0, v });
  }

  /** into cover: a lunge, the body onto sandbags (sand and canvas), boards (planks) or the ground, the rifle and kit after it */
  dive(ground: Ground = this.hero.g, pan = 0, onto: Cover = 'ground') {
    if (!this.c) return; const t = this.now() + LOOK, v = HERO * 1.1, hit = t + rnd(0.24, 0.3);
    this.ground(ground, t, v * GROUND_VOL[ground] * 0.8, rnd(0.97, 1.03), pan);
    this.kit('leather', t + 0.06, v * db(-6), pan);
    this.kit('body', hit, v * 1.1, pan, rnd(0.95, 1.05));
    const on: Ground = onto === 'sandbags' ? 'gravel' : onto === 'boards' ? 'boards' : ground;
    this.ground(on, hit + 0.005, v * GROUND_VOL[on] * (onto === 'sandbags' ? 0.55 : 0.8), rnd(0.75, 0.85), pan, { att: 0.006 });
    if (onto === 'sandbags') this.ground(SOFT.has(ground) ? ground : 'dirt', hit + rnd(0.03, 0.06), v * 0.5, rnd(0.8, 0.9), pan);
    if (onto === 'boards') this.kit('creak', hit + rnd(0.05, 0.1), v * db(-8), pan);
    this.kit('buckle', hit + rnd(0.03, 0.06), v * db(-6), pan); this.kit('clink', hit + rnd(0.1, 0.16), v * db(-8), pan + 0.1); this.kit('leather', hit + rnd(0.2, 0.3), v * db(-10), pan);
    this.log({ t: hit, k: 'dive', g: on, i: 0, v });
  }

  // ---------------- groups ----------------
  private group(key: string, kind: Group['kind'], nv: number): Group {
    let g = this.groups.get(key);
    if (!g) {
      const c = this.c!, bus = c.createGain(), shelf = c.createBiquadFilter(), lp = c.createBiquadFilter(), pan = c.createStereoPanner(), dl = c.createDelay(0.5), slap = c.createGain();
      shelf.type = 'highshelf'; shelf.frequency.value = 3000; shelf.gain.value = 0; lp.type = 'lowpass'; lp.Q.value = 0.5; lp.frequency.value = 9000; bus.gain.value = 0;
      // the street answers a far group: one dark slap back off the house fronts
      dl.delayTime.value = rnd(0.07, 0.12); slap.gain.value = 0;
      bus.connect(shelf).connect(lp).connect(pan).connect(this.crowdBus); pan.connect(dl).connect(slap).connect(this.crowdBus);
      g = { kind, t: rnd(0, 0.3), beat: 0, voices: [], bus, shelf, lp, pan, slap, seen: this.now(), gearT: rnd(0.2, 1), herdT: 0, wander: 0, order: shuffle(NCL) }; this.groups.set(key, g);
    }
    while (g.voices.length < nv) g.voices.push({ off: 0, t: rnd(0, 0.5), wander: 0, pan: rnd(-1, 1), foot: Math.random() < 0.5 ? 1 : 0 });
    if (g.voices.length > nv) g.voices.length = nv;
    g.seen = this.now(); return g;
  }

  /** where the group is: the level falls 6 dB per doubling past 10 m (less steeply inside), the air takes the top off with distance */
  private place(g: Group, distance: number, pan: number, extraLp = 20000, gain = 1, bright = 0) {
    const d = Math.max(1, distance), t = this.now();
    g.bus.gain.setTargetAtTime(lvlAt(d) * gain, t, 0.12);
    g.lp.frequency.setTargetAtTime(Math.min(extraLp, 15000 * (REF_D / (d + 6)) + 1000), t, 0.12);
    g.shelf.gain.setTargetAtTime(bright, t, 0.12);
    g.pan.pan.setTargetAtTime(clamp(pan, -1, 1), t, 0.12);
    g.slap.gain.setTargetAtTime(d > 30 ? 0.22 * clamp((d - 30) / 30, 0, 1) : 0, t, 0.2);
  }

  private sweep() { const t = this.now(); for (const [k, g] of this.groups) if (t - g.seen > 1.5) { g.bus.gain.setTargetAtTime(0, t, 0.15); if (t - g.seen > 3 && !this.clock) { g.bus.disconnect(); this.groups.delete(k); } } }   // (an offline render schedules ahead of its audio: it keeps the silent bus)

  /** a group of men walking or marching: n 1..500, speed m/s, distance m. Out of step unless o.inStep (then drill time and a side drum) */
  march(dt: number, n: number, speed: number, ground: Ground, distance: number, pan = 0, o: MarchOpts = {}) {
    if (!this.c) return; this.level(); this.sweep();
    n = Math.round(clamp(n, 0, 600)); const key = o.key ?? 'march';
    if (n < 1 || speed < 0.25) { const g = this.groups.get(key); if (g) g.bus.gain.setTargetAtTime(0, this.now(), 0.2); return; }
    const civ = !!o.soft;
    if (!this.pool(ground) || (civ && !this.pool('civil', 'shoe'))) return;
    const nv = n <= 4 ? n : Math.min(14, Math.round(3 + 1.6 * Math.sqrt(n))), per = n / nv, cl = per > 1.6;
    const g = this.group(key, 'march', nv), width = o.width ?? clamp(0.12 + 0.5 * Math.log10(n) / 2.7, 0, 0.7);
    // mass: power grows with n up to a section (30 men), then more slowly: a battalion is a wall of sound, not 20 x louder than a section
    const mass = (n <= 30 ? Math.sqrt(n) : Math.sqrt(30) * Math.pow(n / 30, 0.3)) / Math.sqrt(n);
    const soft = civ ? CIVIL : 1;
    this.place(g, distance, pan, civ ? 9000 : 20000, MARCH * GROUND_VOL[ground] * soft);
    const now = this.now(), smear = 0.008 + 0.03 * clamp(Math.log10(n) / 2.7, 0, 1) + distance * 0.0004;
    // a column has depth: its files stand from head to tail (in step: 8 abreast; out of step: a looser line)
    // (`distance` is to the middle of the group; you stand beside the road, so no file is nearer than 0.8 of it)
    const depth = clamp(o.inStep ? n / 8 : n / 60, 0, 45), far = (f: number) => Math.max(0.8 * distance, distance + (nv > 1 ? f / (nv - 1) - 0.5 : 0) * depth);
    const fileGain = (f: number) => lvlAt(far(f)) / lvlAt(distance), fileDelay = (f: number) => (far(f) - 0.8 * distance) / 343;
    if (o.inStep && !civ) {
      const cad = (o.cadence ?? (speed > 2.2 ? 165 : 116)) / 60;
      g.t -= dt;
      if (g.t <= 0) {
        const late = -g.t; g.wander = clamp(g.wander * 0.85 + rnd(-0.02, 0.02), -0.04, 0.04); g.t += (1 / cad) * (1 + g.wander + rnd(-0.03, 0.03)); g.beat++;   // men and a drummer, not a sequencer
        const when = now + LOOK + 0.03 - late, foot = g.beat & 1 ? 'L' : 'R'; g.order = shuffle(NCL);
        g.voices.forEach((v, f) => { if (!v.off) v.off = rnd(-1, 1) * smear; this.groupStep(g, ground, when + fileDelay(f) + v.off + rnd(-0.6, 0.6) * smear, cl, per, mass * fileGain(f), v.pan * width, foot, key, false, f); });
        if (o.drum ?? n >= 20) this.drum(g, when, foot, distance, 1 / cad);
      }
    } else {
      const cad = cadence(speed) * (civ ? 1.05 : 1);
      g.voices.forEach((v, f) => {
        v.t -= dt; if (v.t > 0) return;
        const late = -v.t; v.foot ^= 1; v.wander = clamp(v.wander * 0.8 + rnd(-0.035, 0.035), -0.08, 0.08);
        v.t += (1 / cad) * (1 + (v.foot ? 0.07 : -0.07) + v.wander + (Math.random() < 0.25 ? rnd(-0.14, 0.14) : rnd(-0.07, 0.07)));
        if (v.t <= 0) v.t = 0.2;
        g.order = [g.order[g.order.length - 1], ...g.order.slice(0, -1)];
        this.groupStep(g, ground, now + LOOK + rnd(0, 0.04) - late + fileDelay(f), cl, per, mass * fileGain(f), v.pan * width, v.foot ? 'L' : 'R', key, civ, f, o.women ?? 0.4);
      });
    }
    // gear among them: buckles, a canteen, a bayonet against a rifle
    const gear = civ ? 0 : (o.gear ?? 1);
    if (gear > 0) {
      g.gearT -= dt * Math.min(9, 0.15 * n) * gear * (speed > 2.2 ? 1.6 : 1);
      if (g.gearT <= 0) { g.gearT += rnd(0.4, 1.6); const r = Math.random(); this.kit(r < 0.45 ? 'buckle' : r < 0.8 ? 'clink' : 'leather', now + LOOK + rnd(0, 0.1), db(rnd(-14, -8)), rnd(-1, 1) * width, rnd(0.9, 1.1), g.bus); }
    }
  }

  /** civilians on foot: shoes and heels on hard ground, never in step, no gear */
  crowd(dt: number, n: number, speed: number, ground: Ground, distance: number, pan = 0, key = 'crowd', women = 0.4) { this.march(dt, n, speed, ground, distance, pan, { key, soft: true, inStep: false, gear: 0, women }); }

  private groupStep(g: Group, ground: Ground, when: number, cl: boolean, per: number, mass: number, pan: number, foot: string, key: string, civ: boolean, f: number, women = 0.4) {
    let i: number, v: number, pool = ground as string, file = ground as string;
    if (civ && HARD.has(ground)) { file = 'civil'; pool = Math.random() < women ? 'heel' : 'shoe'; }
    if (cl) {
      const cs = this.cluster(ground, civ, women); if (!cs) return; const c = this.c!; i = g.order[f % NCL] % cs.length;
      // one file of men: a baked cluster of 6 real steps (the power of one step), standing for `per` men; a big file is two clusters a beat apart
      const two = per > 12; v = db(rnd(-2, 2)) * mass * Math.sqrt(per / (two ? 2 : 1));
      for (let k = 0; k < (two ? 2 : 1); k++) {
        const src = c.createBufferSource(), ga = c.createGain(), pn = c.createStereoPanner(), j = k ? g.order[(f + 14) % NCL] % cs.length : i; src.buffer = cs[j]; src.playbackRate.value = rnd(0.96, 1.04) * (foot === 'L' ? 0.99 : 1.01);
        ga.gain.value = v; pn.pan.value = clamp(pan + (k ? rnd(-0.15, 0.15) : 0), -1, 1); src.connect(ga).connect(pn).connect(g.bus); src.start(Math.max(when + (k ? rnd(0.03, 0.1) : 0), c.currentTime)); src.onended = () => { src.disconnect(); ga.disconnect(); pn.disconnect(); };
      }
    } else {
      i = this.pick(file, pool, foot); v = db(rnd(-2, 2)) * mass * Math.sqrt(per);
      this.play(file, pool, i, when, { gain: v, rate: rnd(0.96, 1.04) * (foot === 'L' ? 0.985 : 1.015), pan, to: g.bus });
      // a civilian on soft ground: the earth under a shoe
      if (civ && !HARD.has(ground) && this.pool('civil', 'shoe') && Math.random() < 0.5) this.play('civil', 'shoe', this.pick('civil', 'shoe'), when, { gain: v * 0.3, rate: rnd(0.95, 1.05), pan, to: g.bus });
    }
    this.log({ t: when, k: cl ? 'cluster' : 'man', g: ground, i, v, key, foot, f, pool: civ ? pool : undefined });
  }

  /** the side drum in front of a marching column, a 2/4 quick-march beating: the left foot on an accented stroke (a flam now and then),
      the right on a plain stroke, ghost taps on the off-beats, a roll into every fourth bar's downbeat */
  private drum(g: Group, when: number, foot: string, distance: number, beat: number) {
    if (!this.pool('kit', 'drum')) return; const bar = (g.beat - 1) >> 1, v = 0.06 * clamp(Math.sqrt(distance / REF_D), 1, 2), to = g.bus;   // the drum carries further than the feet
    const stroke = (t: number, gain: number) => this.kit('drum', t, gain * db(rnd(-1, 1)), 0, rnd(0.98, 1.02), to);
    if (foot === 'L') {
      const acc = bar % 4 === 0 ? 1.5 : bar % 2 === 0 ? 1.25 : 1.1;
      if (Math.random() < 0.3) this.kit('tap', when - rnd(0.025, 0.035), v * 0.4, 0, rnd(0.98, 1.02), to);
      stroke(when, v * acc);
    } else if (bar % 4 === 3) {
      this.kit('roll', when, v * 0.75, 0, rnd(0.98, 1.02), to, Math.min(0.42, beat * 0.85));
    } else stroke(when, v * 0.85);
    if (Math.random() < 0.55 && !(foot === 'R' && bar % 4 === 3)) this.kit('tap', when + beat / 2 + rnd(-0.01, 0.01), v * 0.38, 0, rnd(0.97, 1.03), to);
  }

  /** a ground's clusters: 16 buffers, each 6 different real steps (+-4% pitch, +-2.5 dB, 0..70 ms apart), baked once. Civilians on hard
      ground get clusters of shoes and heels */
  private cluster(ground: Ground, civ = false, women = 0.4): AudioBuffer[] | null {
    const key = civ && HARD.has(ground) ? 'civil' : ground; const have = this.clusters[key]; if (have) return have;
    const src: { s: Sprite; t: Take[] }[] = key === 'civil' ? [this.pool('civil', 'shoe'), this.pool('civil', 'heel')].filter((x): x is { s: Sprite; t: Take[] } => !!x) : [this.pool(ground)].filter((x): x is { s: Sprite; t: Take[] } => !!x);
    if (!src.length) return null;
    const c = this.c!, out: AudioBuffer[] = [], K = 6;
    for (let k = 0; k < NCL; k++) {
      const sr = src[0].s.b.sampleRate, len = Math.ceil(0.9 * sr), y = new Float32Array(len), used = new Set<string>();
      for (let m = 0; m < K; m++) {
        const p = src.length > 1 && Math.random() < women ? src[1] : src[0], x = p.s.b.getChannelData(0);
        let i = Math.floor(Math.random() * p.t.length); for (let tries = 0; used.has(`${p === src[0]}${i}`) && tries < p.t.length; tries++) i = (i + 1) % p.t.length; used.add(`${p === src[0]}${i}`);
        const tk = p.t[i], r = rnd(0.96, 1.04), g = db(rnd(-2.5, 2.5)) / Math.sqrt(K), o = Math.floor(rnd(0, 0.07) * sr), a = tk.at * sr, nn = Math.floor((tk.dur * sr) / r);
        for (let j = 0; j < nn && o + j < len; j++) { const s = a + j * r, s0 = Math.floor(s), f = s - s0; y[o + j] += g * (x[s0] * (1 - f) + x[s0 + 1] * f); }
      }
      const b = c.createBuffer(1, len, sr); b.copyToChannel(y, 0); out.push(b);
    }
    this.clusters[key] = out; return out;
  }

  /** horses: n 1..60, a gait, the ground under them, distance m */
  hooves(dt: number, n: number, gait: Gait, ground: Ground, distance: number, pan = 0, key = 'horses') {
    if (!this.c) return; this.sweep(); n = Math.round(clamp(n, 0, 80));
    if (n < 1) { const g = this.groups.get(key); if (g) g.bus.gain.setTargetAtTime(0, this.now(), 0.2); return; }
    if (!this.pool('hooves', 'shod')) return;
    const nv = Math.min(n, 8), per = n / nv, g = this.group(key, 'hoof', nv);
    const soft = SOFT.has(ground), lpG = { grass: 2600, mud: 2000, snow: 2800, dirt: 4500, gravel: 8000, wood: 9000, boards: 9000, cobble: 20000, stone: 20000 }[ground];
    // shod hooves ring on setts and stone: a brighter top
    this.place(g, distance, pan, lpG, HOOF, ground === 'cobble' || ground === 'stone' ? 4 : 0);
    // a stride: footfalls as fractions of it (walk 4-beat, trot 2-beat diagonal pairs, canter 3-beat, gallop 4-beat) and strides per second
    const G = { walk: { f: [0, 0.25, 0.5, 0.75], hz: 0.95, pair: 0 }, trot: { f: [0, 0.5], hz: 1.4, pair: 1 }, canter: { f: [0, 0.3, 0.42], hz: 1.65, pair: 0 }, gallop: { f: [0, 0.1, 0.27, 0.37], hz: 2.1, pair: 0 } }[gait];
    const fast = gait === 'canter' || gait === 'gallop', pool = (): string => (fast ? (soft || Math.random() < 0.5 ? 'gallop' : 'shod') : soft ? 'dirt' : 'shod');
    const width = clamp(0.1 + 0.25 * Math.log10(n + 1), 0, 0.6), now = this.now();
    for (const v of g.voices) {
      v.t -= dt; if (v.t > 0) continue;
      const late = -v.t; v.wander = clamp(v.wander * 0.85 + rnd(-0.03, 0.03), -0.07, 0.07); const stride = (1 / G.hz) * (1 + v.wander + rnd(-0.035, 0.035)); v.t += stride;
      const t0 = now + LOOK + rnd(0, 0.03) - late;
      G.f.forEach((f, k) => {
        const when = t0 + f * stride + rnd(-0.012, 0.012), acc = gait === 'canter' && k === 2 ? 1.3 : gait === 'gallop' && k === 0 ? 1.15 : 1;
        for (let h = 0; h < 1 + G.pair; h++) this.hoof(g, ground, pool(), when + h * rnd(0.008, 0.03), per, acc * (h ? 0.8 : 1), v.pan * width, key);
      });
    }
    // a charge: under many galloping horses, the rumble of the whole field (real racing gallops, overlapping grains, never a loop)
    if (fast && n >= 6 && this.pool('hooves', 'herd')) {
      g.herdT -= dt;
      if (g.herdT <= 0) { g.herdT += rnd(0.75, 1.0); const i = this.pick('hooves', 'herd'), hv = 0.5 * Math.sqrt(n / 6) * (gait === 'gallop' ? 1 : 0.7); this.play('hooves', 'herd', i, now + LOOK, { gain: hv, rate: rnd(0.94, 1.06), pan: rnd(-0.3, 0.3) * width, to: g.bus, att: 0.12 }); this.log({ t: now + LOOK, k: 'herd', g: ground, i, v: hv, key }); }
    }
  }

  private hoof(g: Group, ground: Ground, pool: string, when: number, per: number, acc: number, pan: number, key: string) {
    const k = Math.min(3, Math.ceil(per)), v0 = db(rnd(-2.5, 2)) * acc * Math.sqrt(per / k);
    for (let m = 0; m < k; m++) {
      const i = this.pick('hooves', pool), t = when + (m ? rnd(0.01, 0.06) : 0), rate = rnd(0.94, 1.06) * (ground === 'cobble' || ground === 'stone' ? 1.03 : 1);
      this.play('hooves', pool, i, t, { gain: v0, rate, pan: pan + rnd(-0.1, 0.1), to: g.bus }); this.log({ t, k: 'hoof', g: ground, i, v: v0, key, pool });
      // the ground answers: mud sucks, gravel crunches, snow squeaks, the planks thud
      if (ground !== 'cobble' && ground !== 'stone' && this.pool(ground) && Math.random() < 0.6) { const j = this.pick(ground, ground); this.play(ground, ground, j, t + rnd(0.005, 0.02), { gain: v0 * (ground === 'mud' ? 0.55 : 0.3), rate: rnd(0.85, 0.95), pan, to: g.bus }); }
    }
  }
}
