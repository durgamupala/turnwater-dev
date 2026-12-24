/* FOOTSTEPS (foley): the hero's boots, the squad and marching lines (1..500 men), civilians, and horses.
   Every sound is a real recorded step, hoof, buckle or drum hit (CC0, game/public/audio/steps/credits.json), packed one mp3 sprite per ground
   (tools/audio/steps_build.py). Nothing loops and nothing ticks like a metronome: each footfall picks a take it has not just played
   (>= 10 per ground), pitch +-4%, level +-2 dB, timing +-25 ms, left and right feet a shade apart, the stride drifting and now and then
   adjusted (uneven stones); a running man's sling, buckles and canteen rattle after each footfall; a walk rolls heel to toe.
   Groups are a few "files" of men, each playing a cluster of many real steps baked at load, phased against each other: the texture
   thickens with the number of men, smears and darkens with distance (6 dB per doubling past 10 m, air absorbs the top), clinks of
   gear among them, and a side drum when they march in step.

   How a page uses it (each page has its own AudioContext):
     const steps = new Steps(); steps.build(ctx, someGainNode);                      // loads all grounds; or build(ctx, dest, { grounds: ['cobble'] })
     every frame:  steps.walk(dt, heroSpeed, 'cobble', heroPan);                   // 0 = standing; ~1.4 walk; ~4 run (m/s). Stopping scuffs by itself.
                   steps.march(dt, 300, 1.4, 'mud', 35, -0.2, { key: 'foe', inStep: true });   // a column marching in step at 35 m, a little left
                   steps.march(dt, 12, 2.5, 'cobble', 8, 0.3, { key: 'squad' });              // your squad advancing (out of step)
                   steps.crowd(dt, 40, 1.0, 'cobble', 25, 0, 'square');                         // civilians (soft shoes, no gear, never in step)
                   steps.hooves(dt, 6, 'trot', 'cobble', 30, 0.4, 'riders');
     events:       steps.land('mud', 1); steps.turn('gravel'); steps.stop('wood');
   A group that is not called for 1.5 s fades out and is freed. dt is in seconds (cap it, as pages do, at 0.05).
   Levels (into dest at unity, phone-voiced): the hero walking -25..-27 LUFS on setts, stone, wood, gravel (mud -28, grass and snow -30), running -21;
   300 men at 20 m -21.5; six trotting horses at 20 m -25. True peak stays under -1.8 dBTP. steps.vol scales all.
   Gate: tools/audio/gate_steps.py on renders from tools/audio/steps_render.mjs (assets: tools/audio/steps_fetch.py, steps_build.py). */

export type Ground = 'cobble' | 'mud' | 'gravel' | 'grass' | 'wood' | 'stone' | 'snow';
export type Gait = 'walk' | 'trot' | 'canter' | 'gallop';
export const GROUNDS: Ground[] = ['cobble', 'mud', 'gravel', 'grass', 'wood', 'stone', 'snow'];
export type MarchOpts = { key?: string; /** all on the same foot, to the drum */ inStep?: boolean; /** the side drum (default: in step and >= 20 men) */ drum?: boolean; /** 0..1 gear clinks (default 1) */ gear?: number; /** civilians' shoes: softer, lighter, no gear */ soft?: boolean; /** stereo spread of the group, 0..1 (default grows with n) */ width?: number };
/** what was scheduled (for the gate): set steps.trace = [] to record */
export type StepEv = { t: number; k: string; g: string; i: number; v: number; key?: string; foot?: string; /** which file of the group */ f?: number };

type Take = { at: number; dur: number; foot: string; ref: number };
type Sprite = { b: AudioBuffer; pools: Record<string, Take[]> };
type Play = { gain: number; rate?: number; pan?: number; to?: AudioNode; off?: number; att?: number; dur?: number };
type Hero = { t: number; moving: boolean; top: number; foot: number; wander: number; since: number; g: Ground };
type Voice = { off: number; t: number; wander: number; pan: number; foot: number };
type Group = { kind: 'march' | 'hoof'; t: number; beat: number; voices: Voice[]; bus: GainNode; lp: BiquadFilterNode; pan: StereoPannerNode; seen: number; gearT: number; wander: number; gait?: Gait };

const META = 'steps.json';
const FILES = [...GROUNDS, 'hooves', 'kit'] as const;
/** the natural loudness of each ground (a heel on setts is loud, grass and snow are soft) */
const GROUND_VOL: Record<Ground, number> = { cobble: 1, stone: 0.97, wood: 1.69, gravel: 0.76, grass: 0.67, mud: 0.82, snow: 0.59 };
// ---------- the mix (linear, into dest) ----------
const HERO = 0.45;       // the hero walking on cobble: ~-26 LUFS phone
const RUN = 1.35;        // a running footfall is heavier
const MARCH = 0.11;      // one man in a group at 10 m
const HOOF = 0.45;       // one horse at 10 m: six trotting on setts at 20 m ~-25 LUFS phone, louder than a squad
const LOOK = 0.03;       // schedule this far ahead of the clock (a frame is <= 50 ms; jitter is +-25 ms)
const JIT = 0.025;
const REF_D = 10;

const rnd = (a: number, b: number) => a + Math.random() * (b - a);
const clamp = (x: number, a: number, b: number) => Math.max(a, Math.min(b, x));
const db = (x: number) => Math.pow(10, x / 20);
/** steps per second from speed (m/s): a walk ~1.8, a run ~2.85 */
export const cadence = (speed: number) => clamp(1.25 + 0.4 * speed, 1.3, 3.3);

export class Steps {
  vol = 1;
  muted = false;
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
  private clusters: Partial<Record<Ground, AudioBuffer[]>> = {};
  private last: Record<string, number[]> = {};
  private hero: Hero = { t: 0, moving: false, top: 0, foot: 0, wander: 0, since: 0, g: 'cobble' };
  private groups = new Map<string, Group>();

  build(c: BaseAudioContext, dest: AudioNode, o: { base?: string; grounds?: Ground[] } = {}) {
    this.c = c; if (o.base) this.base = o.base;
    this.master = c.createGain(); this.master.gain.value = this.vol; this.master.connect(dest);
    this.heroBus = c.createGain(); this.heroBus.connect(this.master);
    // the crowd's own soft ceiling: hundreds of men thicken, never clip
    this.crowdBus = c.createDynamicsCompressor(); this.crowdBus.threshold.value = -14; this.crowdBus.knee.value = 8; this.crowdBus.ratio.value = 4; this.crowdBus.attack.value = 0.004; this.crowdBus.release.value = 0.25;
    this.crowdBus.connect(this.master);
    const want = [...(o.grounds ?? GROUNDS), 'hooves', 'kit'];
    this.loaded = Promise.all(want.map((f) => this.need(f))).then(() => undefined);
    return this.loaded;
  }

  private now() { return this.clock ? this.clock() : this.c!.currentTime; }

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
    const c = this.c, p = this.pool(file, pool); if (!c || !p || this.muted) return;
    const tk = p.t[i], src = c.createBufferSource(), g = c.createGain(); src.buffer = p.s.b; const r = o.rate ?? 1; src.playbackRate.value = r;
    const off = o.off ?? 0, dur = Math.min(o.dur ?? tk.dur, tk.dur - off), t0 = Math.max(when, c.currentTime);
    if (o.att || off) { g.gain.setValueAtTime(0, t0); g.gain.linearRampToValueAtTime(o.gain, t0 + Math.max(o.att ?? 0, 0.004)); } else g.gain.value = o.gain;
    if (off) { g.gain.setValueAtTime(o.gain, t0 + dur / r - 0.02); g.gain.linearRampToValueAtTime(0, t0 + dur / r); }
    src.connect(g);
    if (o.pan) { const pn = c.createStereoPanner(); pn.pan.value = clamp(o.pan, -1, 1); g.connect(pn).connect(o.to ?? this.heroBus); } else g.connect(o.to ?? this.heroBus);
    src.start(t0, tk.at + off, dur); src.onended = () => { src.disconnect(); g.disconnect(); };
  }

  private log(e: StepEv) { if (this.trace) this.trace.push(e); }

  // ---------------- the hero ----------------
  /** call every frame: speed in m/s (0 standing), the ground under the boots, pan -1..1 */
  walk(dt: number, speed: number, ground: Ground, pan = 0) {
    if (!this.c) return; this.master.gain.value = this.vol; const h = this.hero; h.g = ground;
    const moving = speed > 0.25;
    if (!moving) {
      if (h.moving && h.top > 0.9) this.stop(ground, pan, h.top > 2.6 ? 1 : 0.6);
      h.moving = false; h.top = 0; h.t = 0.11; return;
    }
    if (!h.moving) { h.moving = true; h.t = Math.min(h.t, 0.11); h.since = 0; }
    h.top = Math.max(h.top * Math.exp(-dt / 0.6), speed); h.since += dt;
    const cad = cadence(speed); if (h.t > 1.4 / cad) h.t = 1 / cad;
    h.t -= dt;
    if (h.t > 0) return;
    const late = -h.t; h.foot ^= 1;
    // the next stride: left and right a shade apart, a slow drift, sometimes a short or long one (uneven setts, a puddle)
    h.wander = clamp(h.wander * 0.8 + rnd(-0.035, 0.035), -0.07, 0.07);
    const adj = Math.random() < 0.25 ? rnd(0.07, 0.14) * (Math.random() < 0.5 ? -1 : 1) : 0;
    h.t += (1 / cad) * (1 + (h.foot ? 0.07 : -0.07) + h.wander + adj);
    this.footfall(ground, this.now() + LOOK - late + rnd(-JIT, JIT), speed, pan, h.foot ? 'L' : 'R');
  }

  /** one of the hero's footfalls at `when` */
  private footfall(ground: Ground, when: number, speed: number, pan: number, foot: string) {
    if (!this.pool(ground)) return;
    const run = clamp((speed - 2) / 1.6, 0, 1), i = this.pick(ground, ground, foot);
    const v = HERO * GROUND_VOL[ground] * (1 + (RUN - 1) * run) * db(rnd(-2, 2)) * (foot === 'L' ? 0.93 : 1);
    const rate = rnd(0.96, 1.04) * (foot === 'L' ? 0.985 : 1.015) * (1 + 0.02 * run);
    this.play(ground, ground, i, when, { gain: v, rate, pan });
    this.log({ t: when, k: 'hero', g: ground, i, v, foot });
    // the toe rolling down after the heel (a walk only), from another take, without its heel
    if (run < 0.5 && ground !== 'snow' && ground !== 'mud') { const j = this.pick(ground, ground); this.play(ground, ground, j, when + rnd(0.05, 0.085), { gain: v * db(-12) * (1 - run), rate: rate * rnd(0.97, 1.03), pan, off: 0.035, att: 0.006, dur: 0.14 }); }
    if (ground === 'wood' && Math.random() < 0.2) this.kit('creak', when + rnd(0.02, 0.07), v * db(-9), pan, rnd(0.9, 1.12));
    // gear: when running, the sling, belt and canteen rattle after each footfall; walking, now and then
    if (Math.random() < 0.12 + 0.68 * run) {
      const r = Math.random(), pool = r < 0.55 ? 'buckle' : r < 0.82 ? 'leather' : 'clink';
      this.kit(pool, when + rnd(0.025, 0.07), v * db(rnd(-12, -8)) * (0.5 + 0.5 * run), pan + rnd(-0.1, 0.1));
      if (run > 0.6 && Math.random() < 0.35) this.kit(Math.random() < 0.5 ? 'clink' : 'buckle', when + rnd(0.09, 0.16), v * db(-15), pan);
    }
  }

  private kit(pool: string, when: number, gain: number, pan = 0, rate = rnd(0.94, 1.06), to?: AudioNode) {
    if (!this.pool('kit', pool)) return; const i = this.pick('kit', pool); this.play('kit', pool, i, when, { gain, rate, pan, to }); this.log({ t: when, k: pool, g: 'kit', i, v: gain });
  }

  /** a stop: the last foot drags in and the gear settles (walk() calls it by itself when the hero stops) */
  stop(ground: Ground = this.hero.g, pan = 0, power = 0.7) {
    if (!this.c || !this.pool(ground)) return; const t = this.now() + LOOK + rnd(0.08, 0.14), v = HERO * GROUND_VOL[ground] * power;
    const i = this.pick(ground, ground); this.play(ground, ground, i, t, { gain: v * 0.8, rate: rnd(0.8, 0.86), pan, att: 0.025 });
    const j = this.pick(ground, ground); this.play(ground, ground, j, t + rnd(0.16, 0.24), { gain: v * 0.45, rate: rnd(0.94, 1.02), pan, off: 0.02, att: 0.01 });
    this.kit('leather', t + 0.05, v * db(-9), pan); if (power > 0.8) this.kit('buckle', t + 0.12, v * db(-10), pan);
    this.log({ t, k: 'stop', g: ground, i, v });
  }

  /** a quick turn on the spot: a twist of the sole */
  turn(ground: Ground = this.hero.g, pan = 0) {
    if (!this.c || !this.pool(ground)) return; const t = this.now() + LOOK, v = HERO * GROUND_VOL[ground] * 0.5;
    const i = this.pick(ground, ground); this.play(ground, ground, i, t, { gain: v, rate: rnd(0.84, 0.9), pan, off: 0.015, att: 0.02, dur: 0.22 });
    this.kit('leather', t + 0.03, v * db(-6), pan); this.log({ t, k: 'turn', g: ground, i, v });
  }

  /** landing from a jump or a dive: boots, the ground, the kit (power 0..1.5) */
  land(ground: Ground = this.hero.g, power = 1, pan = 0) {
    if (!this.c || !this.pool(ground)) return; const t = this.now() + LOOK, v = HERO * GROUND_VOL[ground] * (0.9 + 0.5 * power);
    const i = this.pick(ground, ground); this.play(ground, ground, i, t, { gain: v, rate: rnd(0.9, 0.95), pan });
    this.play(ground, ground, this.pick(ground, ground), t + rnd(0.02, 0.04), { gain: v * 0.6, rate: rnd(0.95, 1.02), pan });
    this.kit('land', t, v * 0.8, pan); this.kit('buckle', t + rnd(0.04, 0.08), v * db(-7), pan); this.kit('clink', t + rnd(0.1, 0.16), v * db(-12), pan);
    this.log({ t, k: 'land', g: ground, i, v });
  }

  // ---------------- groups ----------------
  private group(key: string, kind: Group['kind'], nv: number): Group {
    let g = this.groups.get(key);
    if (!g) {
      const c = this.c!, bus = c.createGain(), lp = c.createBiquadFilter(), pan = c.createStereoPanner(); lp.type = 'lowpass'; lp.Q.value = 0.5; lp.frequency.value = 9000; bus.gain.value = 0;
      bus.connect(lp).connect(pan).connect(this.crowdBus);
      g = { kind, t: rnd(0, 0.3), beat: 0, voices: [], bus, lp, pan, seen: this.now(), gearT: rnd(0.2, 1), wander: 0 }; this.groups.set(key, g);
    }
    while (g.voices.length < nv) g.voices.push({ off: 0, t: rnd(0, 0.5), wander: 0, pan: rnd(-1, 1), foot: Math.random() < 0.5 ? 1 : 0 });
    if (g.voices.length > nv) g.voices.length = nv;
    g.seen = this.now(); return g;
  }

  /** where the group is: the level falls 6 dB per doubling past 10 m (less steeply inside), the air takes the top off with distance */
  private place(g: Group, distance: number, pan: number, extraLp = 20000, gain = 1) {
    const d = Math.max(1, distance), t = this.now(), lvl = d > REF_D ? REF_D / d : Math.sqrt(REF_D / d);
    g.bus.gain.setTargetAtTime(lvl * gain, t, 0.12);
    g.lp.frequency.setTargetAtTime(Math.min(extraLp, 15000 * Math.pow(REF_D / (d + 6), 0.9) + 1200), t, 0.12);
    g.pan.pan.setTargetAtTime(clamp(pan, -1, 1), t, 0.12);
  }

  private sweep() { const t = this.now(); for (const [k, g] of this.groups) if (t - g.seen > 1.5) { g.bus.gain.setTargetAtTime(0, t, 0.15); if (t - g.seen > 3 && !this.clock) { g.bus.disconnect(); this.groups.delete(k); } } }   // (an offline render schedules ahead of its audio: it keeps the silent bus)

  /** a group of men walking or marching: n 1..500, speed m/s, distance m. Out of step unless o.inStep (then a side drum too) */
  march(dt: number, n: number, speed: number, ground: Ground, distance: number, pan = 0, o: MarchOpts = {}) {
    if (!this.c) return; this.master.gain.value = this.vol; this.sweep();
    n = Math.round(clamp(n, 0, 600)); const key = o.key ?? 'march';
    if (n < 1 || speed < 0.25) { const g = this.groups.get(key); if (g) g.bus.gain.setTargetAtTime(0, this.now(), 0.2); return; }
    if (!this.pool(ground)) return;
    const nv = n <= 4 ? n : Math.min(14, Math.round(3 + 1.6 * Math.sqrt(n))), per = n / nv, cl = per > 1.6;
    const g = this.group(key, 'march', nv), width = o.width ?? clamp(0.12 + 0.5 * Math.log10(n) / 2.7, 0, 0.7);
    // mass: power grows with n up to a section (30 men), then more slowly: a battalion is a wall of sound, not 20 x louder than a section
    const mass = (n <= 30 ? Math.sqrt(n) : Math.sqrt(30) * Math.pow(n / 30, 0.3)) / Math.sqrt(n);
    const soft = o.soft ? 0.55 : 1;
    this.place(g, distance, pan, o.soft ? 7000 : 20000, MARCH * GROUND_VOL[ground] * soft);
    const cad = cadence(speed) * (o.soft ? 1.05 : 1), now = this.now(), smear = 0.008 + 0.03 * clamp(Math.log10(n) / 2.7, 0, 1) + distance * 0.0004;
    if (o.inStep) {
      g.t -= dt;
      if (g.t <= 0) {
        const late = -g.t; g.wander = clamp(g.wander * 0.85 + rnd(-0.02, 0.02), -0.04, 0.04); g.t += (1 / cad) * (1 + g.wander + rnd(-0.03, 0.03)); g.beat++;
        const when = now + LOOK + 0.03 - late, foot = g.beat & 1 ? 'L' : 'R';
        g.voices.forEach((v, f) => { if (!v.off) v.off = rnd(-1, 1) * smear; this.groupStep(g, ground, when + v.off + rnd(-0.6, 0.6) * smear, cl, per, mass, v.pan * width, foot, key, soft, f); });
        if (o.drum ?? n >= 20) this.drum(g, when, foot, distance);
      }
    } else {
      g.voices.forEach((v, f) => {
        v.t -= dt; if (v.t > 0) return;
        const late = -v.t; v.foot ^= 1; v.wander = clamp(v.wander * 0.8 + rnd(-0.035, 0.035), -0.08, 0.08);
        v.t += (1 / cad) * (1 + (v.foot ? 0.07 : -0.07) + v.wander + (Math.random() < 0.25 ? rnd(-0.14, 0.14) : rnd(-0.07, 0.07)));
        this.groupStep(g, ground, now + LOOK + rnd(0, 0.04) - late, cl, per, mass, v.pan * width, v.foot ? 'L' : 'R', key, soft, f);
      });
    }
    // gear among them: buckles, a canteen, a bayonet against a rifle
    const gear = o.soft ? 0 : (o.gear ?? 1);
    if (gear > 0) {
      g.gearT -= dt * Math.min(9, 0.15 * n) * gear * (speed > 2.2 ? 1.6 : 1);
      if (g.gearT <= 0) { g.gearT += rnd(0.4, 1.6); const r = Math.random(); this.kit(r < 0.45 ? 'buckle' : r < 0.8 ? 'clink' : 'leather', now + LOOK + rnd(0, 0.1), db(rnd(-14, -8)), rnd(-1, 1) * width, rnd(0.9, 1.1), g.bus); }
    }
  }

  /** civilians on foot: never in step, softer shoes, no gear */
  crowd(dt: number, n: number, speed: number, ground: Ground, distance: number, pan = 0, key = 'crowd') { this.march(dt, n, speed, ground, distance, pan, { key, soft: true, inStep: false, gear: 0 }); }

  private groupStep(g: Group, ground: Ground, when: number, cl: boolean, per: number, mass: number, pan: number, foot: string, key: string, soft: number, f: number) {
    let i: number, v: number;
    if (cl) {
      const cs = this.cluster(ground); if (!cs) return; const c = this.c!; i = Math.floor(Math.random() * cs.length);
      // one file of men: a baked cluster of 6 real steps (the power of one step), standing for `per` men; a big file is two clusters a beat apart
      const two = per > 12; v = db(rnd(-2, 2)) * mass * Math.sqrt(per / (two ? 2 : 1));
      for (let k = 0; k < (two ? 2 : 1); k++) {
        const src = c.createBufferSource(), ga = c.createGain(), pn = c.createStereoPanner(), j = k ? (i + 1 + Math.floor(Math.random() * (cs.length - 1))) % cs.length : i; src.buffer = cs[j]; src.playbackRate.value = rnd(0.96, 1.04) * (soft < 1 ? 1.06 : 1) * (foot === 'L' ? 0.99 : 1.01);
        ga.gain.value = v; pn.pan.value = clamp(pan + (k ? rnd(-0.15, 0.15) : 0), -1, 1); src.connect(ga).connect(pn).connect(g.bus); src.start(Math.max(when + (k ? rnd(0.03, 0.1) : 0), c.currentTime)); src.onended = () => { src.disconnect(); ga.disconnect(); pn.disconnect(); };
      }
    } else {
      i = this.pick(ground, ground, foot); v = db(rnd(-2, 2)) * mass * Math.sqrt(per);
      this.play(ground, ground, i, when, { gain: v, rate: rnd(0.96, 1.04) * (soft < 1 ? 1.06 : 1) * (foot === 'L' ? 0.985 : 1.015), pan, to: g.bus });
    }
    this.log({ t: when, k: cl ? 'cluster' : 'man', g: ground, i, v, key, foot, f });
  }

  /** the side drum in front of a marching column: the left foot on the drum, flams and ruffs now and then, an accent every fourth */
  private drum(g: Group, when: number, foot: string, distance: number) {
    if (!this.pool('kit', 'drum')) return; const b = g.beat >> 1, v = 0.06 * clamp(Math.sqrt(distance / REF_D), 1, 2);   // the drum carries further than the feet
    if (foot === 'L') {
      const acc = b % 4 === 0 ? 1.35 : 1;
      if (b % 8 === 7) { for (let k = 0; k < 3; k++) this.kit('drum', when - 0.12 + k * 0.04, v * (0.45 + 0.2 * k), 0, rnd(0.97, 1.03), g.bus); }
      else if (Math.random() < 0.25) this.kit('drum', when - rnd(0.02, 0.035), v * 0.35, 0, rnd(0.97, 1.03), g.bus);
      this.kit('drum', when, v * acc * db(rnd(-1.5, 1.5)), 0, rnd(0.97, 1.03), g.bus);
    } else if (Math.random() < 0.5) this.kit('rim', when, v * 0.5 * db(rnd(-2, 2)), 0, rnd(0.95, 1.05), g.bus);
  }

  /** a ground's clusters: 10 buffers, each 6 different real steps (+-4% pitch, +-2.5 dB, 0..70 ms apart), baked once */
  private cluster(ground: Ground): AudioBuffer[] | null {
    const have = this.clusters[ground]; if (have) return have; const p = this.pool(ground); if (!p) return null;
    const c = this.c!, x = p.s.b.getChannelData(0), sr = p.s.b.sampleRate, out: AudioBuffer[] = [], K = 6;
    for (let k = 0; k < 10; k++) {
      const len = Math.ceil(0.9 * sr), y = new Float32Array(len), used = new Set<number>();
      for (let m = 0; m < K; m++) {
        let i = Math.floor(Math.random() * p.t.length); while (used.has(i) && used.size < p.t.length) i = (i + 1) % p.t.length; used.add(i);
        const tk = p.t[i], r = rnd(0.96, 1.04), g = db(rnd(-2.5, 2.5)) / Math.sqrt(K), o = Math.floor(rnd(0, 0.07) * sr) + (m ? 0 : 0), a = tk.at * sr, nn = Math.floor((tk.dur * sr) / r);
        for (let j = 0; j < nn && o + j < len; j++) { const s = a + j * r, s0 = Math.floor(s), f = s - s0; y[o + j] += g * (x[s0] * (1 - f) + x[s0 + 1] * f); }
      }
      const b = c.createBuffer(1, len, sr); b.copyToChannel(y, 0); out.push(b);
    }
    this.clusters[ground] = out; return out;
  }

  /** horses: n 1..60, a gait, the ground under them, distance m */
  hooves(dt: number, n: number, gait: Gait, ground: Ground, distance: number, pan = 0, key = 'horses') {
    if (!this.c) return; this.sweep(); n = Math.round(clamp(n, 0, 80));
    if (n < 1) { const g = this.groups.get(key); if (g) g.bus.gain.setTargetAtTime(0, this.now(), 0.2); return; }
    if (!this.pool('hooves')) return;
    const nv = Math.min(n, 8), per = n / nv, g = this.group(key, 'hoof', nv); g.gait = gait;
    const soft = ground === 'grass' || ground === 'mud' || ground === 'snow', lpG = { grass: 2400, mud: 1900, snow: 2600, gravel: 7000, wood: 6000, cobble: 20000, stone: 20000 }[ground];
    this.place(g, distance, pan, lpG, HOOF * (soft ? 0.7 : 1));
    // a stride: footfalls as fractions of it (walk 4-beat, trot 2-beat diagonal pairs, canter 3-beat, gallop 4-beat) and strides per second
    const G = { walk: { f: [0, 0.25, 0.5, 0.75], hz: 0.95, pair: 0 }, trot: { f: [0, 0.5], hz: 1.4, pair: 1 }, canter: { f: [0, 0.3, 0.42], hz: 1.65, pair: 0 }, gallop: { f: [0, 0.1, 0.27, 0.37], hz: 2.1, pair: 0 } }[gait];
    const width = clamp(0.1 + 0.25 * Math.log10(n + 1), 0, 0.6), now = this.now();
    for (const v of g.voices) {
      v.t -= dt; if (v.t > 0) continue;
      const late = -v.t; v.wander = clamp(v.wander * 0.85 + rnd(-0.03, 0.03), -0.07, 0.07); const stride = (1 / G.hz) * (1 + v.wander + rnd(-0.035, 0.035)); v.t += stride;
      const t0 = now + LOOK + rnd(0, 0.03) - late;
      G.f.forEach((f, k) => {
        const when = t0 + f * stride + rnd(-0.012, 0.012), acc = gait === 'canter' && k === 2 ? 1.3 : gait === 'gallop' && k === 0 ? 1.15 : 1;
        for (let h = 0; h < 1 + G.pair; h++) this.hoof(g, ground, when + h * rnd(0.008, 0.03), per, acc * (h ? 0.8 : 1), v.pan * width, key);
      });
    }
  }

  private hoof(g: Group, ground: Ground, when: number, per: number, acc: number, pan: number, key: string) {
    const k = Math.min(3, Math.ceil(per)), v0 = db(rnd(-2.5, 2)) * acc * Math.sqrt(per / k);
    for (let m = 0; m < k; m++) {
      const i = this.pick('hooves', 'hooves'), t = when + (m ? rnd(0.01, 0.06) : 0), rate = rnd(0.94, 1.06) * (ground === 'cobble' || ground === 'stone' ? 1.04 : 1);
      this.play('hooves', 'hooves', i, t, { gain: v0, rate, pan: pan + rnd(-0.1, 0.1), to: g.bus }); this.log({ t, k: 'hoof', g: ground, i, v: v0, key });
      // the ground answers: mud sucks, gravel crunches, snow squeaks, the bridge planks thud
      if (ground !== 'cobble' && ground !== 'stone' && this.pool(ground) && Math.random() < 0.7) { const j = this.pick(ground, ground); this.play(ground, ground, j, t + rnd(0.005, 0.02), { gain: v0 * (ground === 'mud' ? 0.6 : 0.35), rate: rnd(0.85, 0.95), pan, to: g.bus }); }
    }
  }
}
