// Turnwater audio engine (Web Audio). Small and three-free so the title screen can use it.
// - iPhone/Safari: nothing sounds until the first tap/key (unlock() runs inside that gesture, plays a silent buffer).
// - Buses: music, world (ambience + world sounds, muffled while time is held), power (time powers + UI, never muffled).
//   Levels follow settings().master/.music/.effects live ('tw:settings'); 'tw:pause' fades out and suspends, 'tw:resume' back.
// - Files are lazy: each scene loads only what it asks for (public/audio/{music,amb,sfx}/*.mp3).
// - Loops: ambience files carry 2 s equal-power (sin/cos) fades at both ends and are chained with a 2 s overlap (no seam, any decoder padding);
//   music (and the Hold bed) loops sample-exact: the files carry LOOP_PRE s of pre-roll (= the loop's end) and post-roll (= its start), so
//   the loop runs off+LOOP_PRE .. +MUSIC_LEN and stays seamless even if the MP3 decoder delay (measured, not assumed) is read a little off.
const url = (p: string) => import.meta.env.BASE_URL + p;   // not from assets.ts: that pulls three into the title page
import { settings, Settings } from '../ui/settings';

type Bus = 'music' | 'world' | 'power';
const MUSIC_LEN: Record<string, number> = { theme: 106.6667, valley: 123.8710, root: 116.3636, lesson: 132.4138, spark: 91.4286 };   // s, loop length of each piece
// phone speakers lose the lows (measured with a 550 Hz high-pass speaker model): these sounds get lifted on touch devices
const PHONE = typeof matchMedia !== 'undefined' && matchMedia('(pointer: coarse)').matches;
const PHONE_TRIM: Record<string, number> = { thunder_close: 1.9, thunder_far: 1.7, highward_wind: 1.45, campfire: 1.45, highward_city: 1.3, boom: 1.5, theme: 1.15, valley: 1.2, spark: 1.15, f_heart: 1.6, f_freeze: 1.15 };
const trim = (id: string) => (PHONE ? PHONE_TRIM[id] ?? 1 : 1);
const VARIANTS: Record<string, number> = { flint: 3, goat: 4, ox: 4, horse: 4, call_man: 3, call_woman: 3, laugh: 2,
  // The Hollow Night (f1) combat set, tools/audio/fight_sfx.py
  f_swing: 5, f_swingh: 4, f_hit: 6, f_fin: 3, f_kill: 4, f_shatter: 4, f_freeze: 3, f_thaw: 3, f_rewind: 3, f_loop: 3, f_hurt: 5, f_hiss: 4, f_shriek: 5, f_death: 4, f_wave: 3, f_snatch: 3, f_heart: 3 };                            // fs_<surface> have 6
const XF = 2;   // s, ambience overlap (= the equal-power fades baked into the files)
const LOOP_PRE = 0.5;   // s, pre/post-roll in sample-exact loop files (tools/audio/fix_sound.py rolls())
/** loop points of a periodic file: first sound (decoder delay) + pre-roll .. + len */
function loopAt(b: AudioBuffer, len: number) {
  const d = b.getChannelData(0); let i = 0; while (i < d.length && Math.abs(d[i]) < 1e-4) i++;
  const start = Math.min(i / b.sampleRate + LOOP_PRE, Math.max(0, b.duration - len)); return { start, end: Math.min(b.duration, start + len) };
}

class Engine {
  ctx: AudioContext | null = null;
  private master!: GainNode; private bus = {} as Record<Bus, GainNode>; private duckM!: GainNode; private duckW!: GainNode; private lastVar = new Map<string, number>(); private holdLP!: BiquadFilterNode; private musicLP!: BiquadFilterNode;
  private bufs = new Map<string, Promise<AudioBuffer | null>>();
  private beds = new Map<string, Bed>(); private musicNow: { id: string; src: AudioBufferSourceNode; g: GainNode } | null = null;
  private wantMusic: { id: string; gain: number } | null = null;
  private unlocked = false; private paused = false; private holding = false; private dropped = false; private dropT = 0;
  listener = { x: 0, y: 0, z: 0, yaw: 0 };   // set by the scene each frame (yaw: three's camera yaw, 0 = looking -z)

  constructor() {
    const once = () => this.unlock();
    for (const ev of ['pointerdown', 'touchend', 'keydown', 'click']) addEventListener(ev, once, { capture: true, passive: true } as any);
    addEventListener('tw:settings', (e) => this.levels((e as CustomEvent).detail));
    addEventListener('tw:pause', () => this.pause(true)); addEventListener('tw:resume', () => this.pause(false));
    // iOS suspends ('interrupted') the context on calls/app switch; bring it back when the page is visible again
    document.addEventListener('visibilitychange', () => { if (!document.hidden && this.ctx && !this.paused) void this.ctx.resume().catch(() => {}); });
    addEventListener('tw:fx', (e) => this.fx((e as CustomEvent).detail));
  }
  /** first gesture: create/resume the context inside the gesture (iOS rule) and play one silent sample */
  unlock() {
    if (this.unlocked && this.ctx?.state === 'running') return;
    try {
      if (!this.ctx) this.build();
      const c = this.ctx!; void c.resume().catch(() => {});
      const b = c.createBuffer(1, 1, 22050), s = c.createBufferSource(); s.buffer = b; s.connect(c.destination); s.start(0);
      this.unlocked = true;
      if (this.wantMusic) { const w = this.wantMusic; this.wantMusic = null; void this.music(w.id, w.gain); }
      this.beds.forEach((b) => b.kick());
    } catch { /* no Web Audio: the game stays silent */ }
  }
  private build() {
    const AC = (window as any).AudioContext ?? (window as any).webkitAudioContext; const c: AudioContext = new AC({ latencyHint: 'interactive' }); this.ctx = c;
    this.master = c.createGain(); this.master.connect(c.destination);
    // a gentle glue limiter on the master: loud moments (thunder over music) never clip on phone speakers
    const lim = c.createDynamicsCompressor(); lim.threshold.value = -6; lim.knee.value = 6; lim.ratio.value = 8; lim.attack.value = 0.003; lim.release.value = 0.25;
    lim.connect(this.master);
    let into: AudioNode = lim;
    if (PHONE) { const ls = c.createBiquadFilter(); ls.type = 'lowshelf'; ls.frequency.value = 140; ls.gain.value = -6; const pk = c.createBiquadFilter(); pk.type = 'peaking'; pk.frequency.value = 900; pk.Q.value = 0.8; pk.gain.value = 3; ls.connect(pk).connect(lim); into = ls; }
    this.holdLP = c.createBiquadFilter(); this.holdLP.type = 'lowpass'; this.holdLP.frequency.value = 20000; this.holdLP.Q.value = 0.5; this.holdLP.connect(into);
    this.musicLP = c.createBiquadFilter(); this.musicLP.type = 'lowpass'; this.musicLP.frequency.value = 20000; this.musicLP.connect(into);
    for (const b of ['music', 'world', 'power'] as Bus[]) { this.bus[b] = c.createGain(); }
    this.duckM = c.createGain(); this.duckW = c.createGain();   // combat ducking (hits dip the score and ambience), after the user's levels
    this.bus.music.connect(this.duckM).connect(this.musicLP); this.bus.world.connect(this.duckW).connect(this.holdLP); this.bus.power.connect(into);
    this.levels(settings(), 0);
  }
  private levels(s: Settings, ramp = 0.15) {
    if (!this.ctx) return; const t = this.ctx.currentTime, sq = (v: number) => v * v;   // squared: the slider feels even
    this.master.gain.setTargetAtTime(this.paused ? 0 : sq(s.master), t, ramp || 0.001);
    this.bus.music.gain.setTargetAtTime(this.dropped ? 0 : sq(s.music) * (this.holding ? 0.45 : 1), t, this.dropped ? 0.05 : ramp || 0.001);
    this.bus.world.gain.setTargetAtTime(sq(s.effects) * (this.holding ? 0.55 : 1), t, ramp || 0.001);
    this.bus.power.gain.setTargetAtTime(sq(s.effects), t, ramp || 0.001);
  }
  private pause(on: boolean) {
    this.paused = on; const c = this.ctx; if (!c) return;
    if (on) { this.master.gain.setTargetAtTime(0, c.currentTime, 0.08); setTimeout(() => { if (this.paused) void c.suspend().catch(() => {}); }, 400); }
    else { void c.resume().catch(() => {}); this.levels(settings(), 0.2); }
  }
  load(path: string) {
    let p = this.bufs.get(path);
    if (!p) {
      p = (async () => {
        try { const r = await fetch(url('audio/' + path + '.mp3')); if (!r.ok) throw new Error(String(r.status)); const data = await r.arrayBuffer();
          const c = this.ctx ?? new ((window as any).OfflineAudioContext ?? (window as any).webkitOfflineAudioContext)(2, 44100, 44100);
          return await new Promise<AudioBuffer>((res, rej) => { const q = c.decodeAudioData(data, res, rej); if (q && q.catch) q.catch(rej); });
        } catch (e) { console.warn('[audio] could not load', path, e); return null; }
      })();
      this.bufs.set(path, p);
    }
    return p;
  }
  preload(paths: string[]) { for (const p of paths) void this.load(p); }

  /** music: one piece at a time, crossfaded; asked before the first tap it starts on that tap */
  async music(id: string | null, gain = 1, fade = 2.5) {
    if (!this.ctx || !this.unlocked) { this.wantMusic = id ? { id, gain } : null; if (id) void this.load('music/' + id); return; }
    const c = this.ctx, t = c.currentTime;
    gain *= id ? trim(id) : 1;
    if (this.musicNow && this.musicNow.id === id) { this.musicNow.g.gain.setTargetAtTime(gain, t, fade / 3); return; }
    if (this.musicNow) { const o = this.musicNow; o.g.gain.setTargetAtTime(0, t, fade / 3); setTimeout(() => { try { o.src.stop(); } catch { /* */ } }, fade * 2000); this.musicNow = null; }
    if (!id) return;
    const b = await this.load('music/' + id); if (!b || !this.ctx) return;
    const src = c.createBufferSource(); src.buffer = b; const g = c.createGain(); g.gain.value = 0; src.connect(g).connect(this.bus.music);
    const lp = loopAt(b, MUSIC_LEN[id] ?? b.duration - 2 * LOOP_PRE); src.loop = true; src.loopStart = lp.start; src.loopEnd = lp.end;
    src.start(c.currentTime + 0.02, lp.start); g.gain.setTargetAtTime(gain, c.currentTime, fade / 3); this.musicNow = { id, src, g };
  }
  /** ambience bed: keeps looping; gain 0 fades it out (and stops it after a while) */
  bed(id: string, gain: number, fade = 1.5) {
    let b = this.beds.get(id); if (!b) { if (gain <= 0.0005) return; b = new Bed(this, id); this.beds.set(id, b); }
    b.set(gain, fade);
  }
  stopBeds(fade = 1.5) { this.beds.forEach((b) => b.set(0, fade)); }
  /** a bed rises by factor k for sec seconds (a gust through the storm), then settles */
  swell(id: string, k: number, sec: number) { const b = this.beds.get(id); if (!b) return; b.boost = k; b.set(b.target, 0.4); setTimeout(() => { b.boost = 1; b.set(b.target, 2.5); }, sec * 1000); }
  out(bus: Bus) { return this.bus[bus]; }
  get ready() { return !!this.ctx && this.unlocked; }

  /** one-shot; name may be a family ('fs_grass', 'flint') picked at random; pan -1..1 */
  async sfx(name: string, o: { gain?: number; rate?: number; pan?: number; bus?: Bus; delay?: number; vary?: boolean; /** play only this many seconds, then fade out over 0.3 s */ dur?: number } = {}): Promise<GainNode | void> {
    if (!this.ctx || !this.unlocked || this.paused) return;
    const n = VARIANTS[name] ?? (name.startsWith('fs_') ? 6 : 0);
    let k = n ? 1 + Math.floor(Math.random() * n) : 0;
    if (n > 2 && k === this.lastVar.get(name)) k = 1 + (k % n);   // never the same take twice in a row
    if (n) this.lastVar.set(name, k);
    const file = n ? `${name}_${k}` : name;
    const b = await this.load('sfx/' + file); if (!b || !this.ctx) return;
    const c = this.ctx, s = c.createBufferSource(); s.buffer = b;
    const vary = o.vary ?? n > 0; s.playbackRate.value = (o.rate ?? 1) * (vary ? 0.94 + Math.random() * 0.12 : 1);
    const g = c.createGain(); g.gain.value = (o.gain ?? 1) * trim(name) * (vary ? 0.8 + Math.random() * 0.2 : 1);
    let node: AudioNode = s.connect(g);
    if (o.pan && (c as any).createStereoPanner) { const p = c.createStereoPanner(); p.pan.value = Math.max(-1, Math.min(1, o.pan)); node = node.connect(p); }
    node.connect(this.bus[o.bus ?? 'world']); s.start(c.currentTime + (o.delay ?? 0));
    if (o.dur) { const end = c.currentTime + (o.delay ?? 0) + o.dur; g.gain.setValueAtTime(g.gain.value, end - 0.3); g.gain.linearRampToValueAtTime(0, end); s.stop(end + 0.02); }
    return g;
  }
  /** one-shot at a world point: distance fall-off, pan from the listener's yaw, sound travel delay for far sources */
  at(name: string, x: number, y: number, z: number, o: { gain?: number; ref?: number; delay?: boolean } = {}) {
    const L = this.listener, dx = x - L.x, dy = y - L.y, dz = z - L.z, d = Math.hypot(dx, dy, dz), ref = o.ref ?? 8;
    const gain = (o.gain ?? 1) * Math.min(1, ref / Math.max(ref, d));
    const ang = Math.atan2(dx, -dz) + L.yaw;   // 0 = straight ahead
    void this.sfx(name, { gain, pan: Math.sin(ang) * Math.min(1, d / 6) * 0.8, delay: o.delay ? Math.min(6, d / 343) : 0 });
    return d;
  }
  /** Hold (time stopped): the world drops to a low hum; the freeze sound and a frozen-time bed on the power bus */
  hold(on: boolean) {
    if (on === this.holding) return; this.holding = on; if (!this.ctx) return; const c = this.ctx, t = c.currentTime;
    this.holdLP.frequency.cancelScheduledValues(t); this.holdLP.frequency.setValueAtTime(this.holdLP.frequency.value, t);
    this.holdLP.frequency.exponentialRampToValueAtTime(on ? 320 : 20000, t + (on ? 0.35 : 0.5));
    this.musicLP.frequency.cancelScheduledValues(t); this.musicLP.frequency.setValueAtTime(this.musicLP.frequency.value, t);
    this.musicLP.frequency.exponentialRampToValueAtTime(on ? 900 : 20000, t + (on ? 0.35 : 0.6));
    this.levels(settings(), 0.12);
    void this.sfx(on ? 'power_hold' : 'power_release', { bus: 'power', gain: on ? 0.75 : 0.6 });
    const b = this.beds.get('hold') ?? (this.beds.set('hold', new Bed(this, 'hold', 'sfx/power_hold_loop', 'power', 0, 20)), this.beds.get('hold')!);
    b.set(on ? 0.5 : 0, on ? 0.6 : 0.3);
  }
  /** silence before a big beat: the score drops out now and returns (with a low hit) after `sec` */
  drop(sec: number, hit = true) {
    if (!this.ctx) return; this.dropped = true; this.levels(settings(), 0.05); clearTimeout(this.dropT);
    this.dropT = setTimeout(() => { this.dropped = false; this.levels(settings(), 0.25); if (hit) void this.sfx('boom', { bus: 'power', gain: 0.7 }); }, sec * 1000) as any;
  }
  /** fight: duck the score and ambience by `dB` for `hold` s (hits, rewinds); the combat itself is on the power bus */
  private duck(dB: number, hold: number) {
    if (!this.ctx) return; const t = this.ctx.currentTime, g = Math.pow(10, -dB / 20);
    for (const n of [this.duckM, this.duckW]) { n.gain.cancelScheduledValues(t); n.gain.setTargetAtTime(Math.min(g, n.gain.value), t, 0.006); n.gain.setTargetAtTime(1, t + hold, 0.15); }
  }
  /** fight: a one-shot at a Hollow, placed against the player (third-person: the fighter, not the camera, is the ear) */
  private fat(name: string, p: { x: number; z: number }, gain: number, ref: number, delay = 0) {
    const f1 = (window as any).__f1 as { pos?: { x: number; z: number }; ctl?: { yaw: number } } | undefined;
    if (!f1?.pos || !f1.ctl) { this.at(name, p.x, 0, p.z, { gain }); return; }
    const dx = p.x - f1.pos.x, dz = p.z - f1.pos.z, d = Math.hypot(dx, dz), ang = Math.atan2(dx, -dz) + f1.ctl.yaw;
    void this.sfx(name, { bus: 'power', gain: gain * Math.min(1, ref / Math.max(ref, d)), pan: Math.sin(ang) * Math.min(1, d / 4) * 0.7, delay });
  }
  /** fight: low health (< 35) beats a heart, faster as it falls; stops itself when health is back or the fight is over */
  private heart() {
    if (this.heartT) return;
    const beat = () => { const f1 = (window as any).__f1 as { hp?: number; done?: boolean } | undefined, hp = f1?.hp ?? 100;
      if (!f1 || f1.done || hp >= 35 || hp <= 0) { this.heartT = 0; return; }
      const k = 1 - hp / 35; void this.sfx('f_heart', { bus: 'power', gain: 0.45 + 0.35 * k, vary: false }); this.heartT = setTimeout(beat, (0.95 - 0.4 * k) * 1000) as any; };
    this.heartT = setTimeout(beat, 350) as any;
  }
  private swingG: Promise<GainNode | void> | null = null; private thaws: { x: number; z: number; id: number }[] = []; private heartT = 0;
  ui(kind: 'click' | 'confirm' | 'back' = 'click') { void this.sfx('ui_' + kind, { bus: 'power', gain: 0.35 }); }
  /** world events raised by game code as window 'tw:fx' {id, x, y, z} (flipbooks, the Unmaking) */
  private unmakes = 0;
  private fx(e: { id: string; kind?: string; x: number; y: number; z: number }) {
    if (!e) return;
    if (e.id === 'bolt_lands') {   // ch4 release: the bolt lands where aimed; the score falls silent under the roll, returns on the hit
      this.at('lightning_crack', e.x, e.y, e.z, { gain: 1, ref: 80 }); this.at('thunder_close', e.x, e.y, e.z, { gain: 1, ref: 150 });
      this.drop(2.2); if (e.kind !== 'clay_pit') setTimeout(() => this.at('fire_ignite', e.x, e.y, e.z, { gain: 1, ref: 40 }), 900);
      return;
    }
    if (e.id === 'ripple_stone') { void this.sfx('boom', { bus: 'power', gain: 0.45 }); void this.sfx('fire_ignite', { bus: 'power', gain: 0.6, delay: 0.4 }); return; }   // Ripple: the stone is set, fifty years begin
    if (e.id === 'ripple_rewind') { void this.sfx('power_echo', { bus: 'power', gain: 0.7 }); return; }
    if (e.id === 'thunder_far') {   // storm sheet lightning: far thunder 0.6-3.5 s after the flash (farther = later, quieter, darker), from one side
      const dl = 0.6 + Math.random() * 2.9; void this.sfx('thunder_far', { gain: 0.95 - dl * 0.12, delay: dl, rate: 1.04 - dl * 0.03 + Math.random() * 0.04, pan: Math.random() * 1.2 - 0.6, vary: false });
      return;
    }
    if (e.id === 'gust') {   // the storm tears the windbreak loose: a hard gust and the storm bed swells with it
      void this.sfx('gust', { gain: 0.9, pan: Math.random() * 0.6 - 0.3, rate: 0.92 + Math.random() * 0.08 }); this.swell('storm', 1.5, 2.5); return;
    }
    // The Forgetting (ch5) and First Fires (ch6) beats
    const beat: Record<string, () => void> = {
      memory_kept: () => void this.sfx('power_echo', { bus: 'power', gain: 0.7 }), memory_lost: () => void this.sfx('unmake', { gain: 0.6 }),
      forget_wave: () => void this.sfx('gust', { gain: 0.6 }), need_marked: () => this.ui('click'),
      built: () => void this.sfx('fire_ignite', { bus: 'power', gain: 0.4 }), first_snow: () => void this.sfx('thunder_far', { gain: 0.7 }) };
    if (beat[e.id]) { beat[e.id](); return; }
    // Weather of Ages (ch7) and Green Fire (ch8)
    if (e.id === 'thing_caught') { void this.sfx('power_echo', { bus: 'power', gain: 0.5 }); return; }
    if (e.id === 'copper') { void this.sfx('boom', { bus: 'power', gain: 0.55 }); void this.sfx('fire_ignite', { bus: 'power', gain: 0.7, delay: 0.3 }); return; }
    if (e.id === 'breath') { void this.sfx('gust', { gain: (e as { good?: boolean }).good ? 0.5 : 0.2 }); return; }
    // The Highward deck (fight/highwardArena.ts h_*): the tram and the Unturner, layered from the recorded set at other speeds, so they weigh more than a Hollow
    const P = (n: string, gain: number, rate = 1, delay = 0, dur?: number) => void this.sfx(n, { bus: 'power', gain, rate, delay, dur }), man = () => 'call_' + (Math.random() < 0.5 ? 'man' : 'woman'), near1 = () => 0.95 + Math.random() * 0.1;
    /* levels from the effects thread's offline render (22 Dec): summed peaks under 0 dBFS, booms staggered, a phone-audible top layer on low cues, voices at natural pitch */
    const h: Record<string, () => void> = {
      h_snap: () => { this.duck(6, 0.7); P('lightning_crack', 0.8, 0.75); P('fs_metal', 0.9, 0.45, 0.05); P('tram_pass', 0.6, 0.6, 0.15, 1.8); for (let i = 0; i < 4; i++) P(i % 2 ? 'call_woman' : 'call_man', 0.4, near1(), 0.35 + i * 0.22); },   // the rope goes; the crowd sees it
      h_slip: () => { P('fs_metal', 0.8, 0.4); P('tram_pass', 0.4, 0.5, 0, 1.6); P(man(), 0.35, near1(), 0.2); },
      h_clear: () => P('call_woman', 0.18, 1, 0.2, 1.2),   /* a relieved breath, not a laugh */
      h_crash: () => { this.duck(9, 0.9); P('boom', 0.65, 0.8, 0.05); P('thunder_close', 0.4, 1.3); P('f_shatter', 0.45, 0.6, 0.03); P('fs_metal', 0.65, 0.35, 0.1); P('fs_metal', 0.4, 0.5, 0.34); P('fs_metal', 0.3, 0.6, 0.62); },
      h_name: () => { this.duck(12, 1.4); P('boom', 1, 0.55); P('unmake', 0.6, 0.7); P('f_wave', 0.6, 0.6, 0.1); P('lightning_crack', 0.45, 1, 0.02); },
      h_blink: () => this.fat('f_rewind', e, 0.45, 10),
      h_draw: () => { this.fat('f_swingh', e, 0.6, 12); P('power_hold', 0.35, 1.5); },        // his blade, not a Hollow's hiss
      h_cut: () => { this.fat('f_swingh', e, 1, 14); P('f_freeze', 0.3, 1.6); P('fs_metal', 0.5, 1); },
      h_long: () => { this.duck(6, 0.5); P('f_swingh', 1, 0.6); P('lightning_crack', 0.6, 0.9, 0.04); P('boom', 0.6, 0.9, 0.05); },
      h_floor: () => { this.duck(5, 0.35); P('boom', 0.5, 1.1, 0.05); P('f_shatter', 0.55, 0.75); P('fs_glass', 0.6, 0.5, 0.05); },
      h_turn: () => { this.duck(9, 1.8); P('f_rewind', 1, 0.6); P('power_hold', 0.5, 0.7, 0.1); },
      h_caught: () => { this.duck(8, 0.8); P('f_freeze', 1, 0.7); P('boom', 0.6, 0.7, 0.05); P('lightning_crack', 0.4, 1.1, 0.02); },
      h_end: () => { this.duck(12, 2); P('f_fin', 0.65, 0.7); P('f_shatter', 0.55, 0.6, 0.05); P('boom', 0.6, 0.6, 0.15); } };
    if (h[e.id]) { h[e.id](); return; }
    if ((e as { mute?: boolean }).mute) return;   // drawn by the effects, already sounded by an h_* cue
    // The Hollow Night (fight/fight.ts): own combat set (f_*_N.mp3), read-only peeks at the fight (window.__f1) for dodge/combo/health
    const f1 = (window as any).__f1 as { dodgeT?: number; combo?: number; comboT?: number; hp?: number; done?: boolean } | undefined, x = e as typeof e & { n?: number; echo?: boolean };
    const f: Record<string, () => void> = {
      f_swing: () => {
        if (f1?.dodgeT === 0) { void this.sfx('f_swing', { bus: 'power', gain: 0.45, rate: 0.7 }); void this.sfx('fs_dirt', { bus: 'power', gain: 0.5 }); return; }   // dodge: a low body whoosh and a scuff
        const heavy = (f1?.combo ?? 0) >= 2 && (f1?.comboT ?? 9) < 2.2;   // mid-combo swings are the heavy ones
        this.swingG = this.sfx(heavy ? 'f_swingh' : 'f_swing', { bus: 'power', gain: heavy ? 0.8 : 0.7 }); },
      f_hit: () => {
        if (x.echo) { void this.sfx('f_hit', { bus: 'power', gain: 0.35, rate: 0.88 }); return; }   // an Echo's blow: farther, duller
        const fin = (x.n ?? 1) >= 2 || ((f1?.combo ?? 0) >= 3 && (f1?.combo ?? 0) % 3 === 0);
        void this.swingG?.then((g) => { if (g && this.ctx) g.gain.setTargetAtTime(0, this.ctx.currentTime, 0.004); });   // hit-stop: the whoosh stops dead...
        this.duck(fin ? 4.5 : 3, fin ? 0.35 : 0.2);
        void this.sfx(fin ? 'f_fin' : 'f_hit', { bus: 'power', gain: fin ? 0.95 : 0.85, delay: 0.025 }); },   // ...a beat of silence, then the impact
      f_kill: () => { this.fat('f_kill', e, 0.85, 12); this.fat('f_death', e, 0.7, 10, 0.06); },
      f_shatter: () => { this.thaws = this.thaws.filter((t) => Math.hypot(t.x - e.x, t.z - e.z) > 1.5 || (clearTimeout(t.id), false)); this.duck(4, 0.3); this.fat('f_shatter', e, 0.95, 14); },
      f_freeze: () => { this.fat('f_freeze', e, 0.9, 20); const t = { x: e.x, z: e.z, id: 0 };   // the Hollow thaws when its 3 s are up, unless it shattered first
        t.id = setTimeout(() => { this.thaws = this.thaws.filter((q) => q !== t); this.fat('f_thaw', e, 0.8, 12); }, 3000) as any; this.thaws.push(t); },
      f_rewind: () => { this.duck(5, 0.6); void this.sfx('f_rewind', { bus: 'power', gain: 0.9, vary: false }); },
      f_loop: () => { this.duck(8, 1.6); void this.sfx('f_loop', { bus: 'power', gain: 1, vary: false }); },
      f_hurt: () => { this.duck(3, 0.25); void this.sfx('f_hurt', { bus: 'power', gain: 0.9 }); this.heart(); },
      f_windup: () => this.fat('f_hiss', e, 0.9, 7), f_blow: () => this.fat('f_shriek', e, 0.85, 8),
      f_wave: () => { this.preload(Object.keys(VARIANTS).filter((k) => k.startsWith('f_')).flatMap((k) => Array.from({ length: VARIANTS[k] }, (_, i) => `sfx/${k}_${i + 1}`)));
        void this.sfx('f_wave', { bus: 'power', gain: 0.8, delay: 0.1 }); },
      f_clang: () => { void this.sfx('flint_' + (1 + Math.floor(Math.random() * 3)), { gain: 0.9, rate: 1.4 }); void this.sfx('ui_back', { bus: 'power', gain: 0.35, rate: 0.7 }); },
      f_held: () => void this.sfx('fire_ignite', { bus: 'power', gain: 0.6 }),
      f_snatch: () => this.fat('f_snatch', e, 0.9, 12) };
    if (f[e.id]) { f[e.id](); return; }
    if (e.id === 'fire_ignite') { void this.sfx('fire_ignite', { bus: 'power', gain: 0.7 }); return; }
    if (e.id === 'unmake' && this.unmakes++ === 0) this.drop(1.1);   // the first cut: silence, then the score lands with it
    if (e.id === 'lightning_strike') {
      const d = Math.hypot(e.x - this.listener.x, e.z - this.listener.z);
      if (d < 250) this.at('lightning_crack', e.x, e.y, e.z, { gain: 1, ref: 60 });
      this.at(d < 600 ? 'thunder_close' : 'thunder_far', e.x, e.y, e.z, { gain: 1, ref: 120, delay: true });
    } else if (e.id === 'flint_sparks') this.at('flint', e.x, e.y, e.z, { gain: 0.9, ref: 3 });
    else if (e.id === 'unmake') this.at('unmake', e.x, e.y, e.z, { gain: 1, ref: 12 });
    else if (e.id === 'fire_ignite') this.at('fire_ignite', e.x, e.y, e.z, { gain: 1, ref: 15 });
  }
}

/** a looping bed, chained copies overlapping by XF (files carry XF fades at both ends) */
class Bed {
  private g: GainNode | null = null; target = 0; boost = 1; private next = 0; private timer = 0; private live: AudioBufferSourceNode[] = []; private off = 0;
  /** xf = 0: one sample-exact looping source over a periodic file of loop length len (pre/post-roll, see loopAt) */
  constructor(private e: Engine, private id: string, private path = 'amb/' + id, private bus: Bus = 'world', private xf = XF, private len = 0) {}
  set(gain: number, fade: number) {
    this.target = gain; const c = this.e.ctx; if (!c) return;
    if (!this.g) { this.g = c.createGain(); this.g.gain.value = 0; this.g.connect(this.e.out(this.bus)); }
    this.g.gain.setTargetAtTime(gain * trim(this.id) * this.boost, c.currentTime, Math.max(0.01, fade / 3));
    if (gain > 0.0005) this.kick(); else { clearTimeout(this.off); this.off = setTimeout(() => { if (this.target <= 0.0005) this.stop(); }, fade * 3000 + 500) as any; }
  }
  async kick() {
    if (this.timer || this.target <= 0.0005 || !this.e.ready) return; if (!this.g) { this.set(this.target, 1.5); return; }
    this.timer = -1; const b = await this.e.load(this.path); const c = this.e.ctx;
    if (!b || !c || this.target <= 0.0005) { this.timer = 0; return; }
    this.next = c.currentTime + 0.05; this.timer = 0; this.chain(b);
  }
  private chain(b: AudioBuffer) {
    const c = this.e.ctx!; if (this.target <= 0.0005 && !this.live.length) return;
    if (!this.xf) {   // sample-exact loop: one source, nothing to chain
      if (this.live.length) return;
      const s = c.createBufferSource(); s.buffer = b; const lp = loopAt(b, this.len || b.duration - 2 * LOOP_PRE);
      s.loop = true; s.loopStart = lp.start; s.loopEnd = lp.end; s.connect(this.g!); s.start(this.next, lp.start); this.live.push(s); this.timer = -2; return;   // timer -2: running, kick() is a no-op
    }
    while (this.next < c.currentTime + 4) {   // keep ~4 s scheduled ahead
      const s = c.createBufferSource(); s.buffer = b; s.connect(this.g!); s.start(this.next);
      s.onended = () => { this.live = this.live.filter((x) => x !== s); }; this.live.push(s);
      this.next += Math.max(1, b.duration - this.xf);
    }
    this.timer = setTimeout(() => this.chain(b), 1000) as any;
  }
  stop() { clearTimeout(this.timer); this.timer = 0; for (const s of this.live) { try { s.stop(); } catch { /* */ } } this.live = []; }
}

export const audio = new Engine();
(window as any).__audio = audio;
