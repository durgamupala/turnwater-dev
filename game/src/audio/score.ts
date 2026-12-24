/* THE SCORE: music that follows the story and the danger. It lives in the outer page (lab/preview/town_shell.html, built to score.js), so it
   carries across page changes; a page only says what is happening, with src/audio/scorecue.ts (one import, one-line calls) or by posting:
     window.parent.postMessage({ town: 'score', mood: 'battle', danger: 0.7 }, '*')   danger alone keeps the mood; a mood alone keeps the danger
     window.parent.postMessage({ town: 'score', duck: -9, ms: 600 }, '*')             speech, a shot, the bell: the music steps back
     window.parent.postMessage({ town: 'score', sound: false }, '*')                  the player's setting, kept in localStorage 'tw.sound'
   A page may instead keep window.__score = { mood, danger } up to date: the shell reads it twice a second. And while a fight is shown, a new
   report in the save (src/town/save.ts, 'tw.town') plays the win or the loss by itself, so fights end with music before any page is wired.
   Moods: calm (the square, the bakery), mystery (Old Tove), kitchen (the opening, suspended), tension (the valley map, the night camp), battle
   (danger 0..1: the bed, then the drive of strings and snare, then the brass call), win / loss (a stinger on the war's next beat; after a win
   the town's music comes back), evening (home, the radio, sleep). A page that says nothing gets its place's mood (PAGE_MOOD).
   Music: original, composed for the game and played by recorded acoustic instruments (VSCO 2 CE, CC0), public/audio/score/ (credits.json).
   Each mood is a group of 4-bar phrases, each phrase in stems (layers), each stem in variants. The engine strings phrases by their `next` rules
   and picks for each the variant of every stem it has gone longest without (among the stems that can be heard), so nothing comes round for
   minutes. A phrase's file is its bars plus its own ring-out, and the next phrase starts on the bar line over it. A mood inside the same group
   only moves layer gains (the music goes on); another group crossfades in on the old one's next beat. Files load per phrase when they are first
   due and are decoded only shortly before they play, and let go after: memory stays at a few phrases. No imports: the shell bundles this alone. */

export type Mood = 'calm' | 'mystery' | 'kitchen' | 'tension' | 'battle' | 'win' | 'loss' | 'evening';
export const MOODS: readonly Mood[] = ['calm', 'mystery', 'kitchen', 'tension', 'battle', 'win', 'loss', 'evening'];
export interface ScoreMessage { town: 'score'; mood?: Mood; danger?: number; duck?: number; ms?: number; sound?: boolean }
interface Section { len: number; next: string[]; stems: Record<string, string[]> }
interface Group { bpm: number; meter: number; bar: number; tail: number; first: string; rest: string[]; /** dB the other stems rise while this one rests */ lift?: Record<string, number>; sections: Record<string, Section>; files: string[] }
export interface Manifest { v: 2; rate?: number; groups: Record<string, Group>; stingers: Record<string, { file: string; len: number }>; trim: Partial<Record<Mood | 'hit', number>>; curve?: { battle?: number[] }; /** a built page: which pack holds a file */ pack?: Record<string, string> }

/** each place's mood until its page says otherwise (keys of PAGES in town_shell.html). Fights start where the war call is heard */
export const PAGE_MOOD: Record<string, [Mood, number?]> = { home: ['calm'], bram: ['calm'], tove: ['mystery'], house: ['mystery'], open: ['kitchen'], evening: ['evening'],
  wall: ['battle', 0.6], street: ['battle', 0.6], planes: ['battle', 0.6], landship: ['battle', 0.8], map: ['tension'], day2: ['tension'], camp: ['tension'] };
const FIGHTS = new Set(['wall', 'street', 'planes', 'landship', 'camp', 'map', 'day2']);

const XF = 1.6, XF_CUT = 0.6, TAU = 0.35, KEY = 'tw.sound', LEAD = 3, RESUME = new Set(['home', 'evening', 'mystery']);
const ss = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
/** which group a mood plays, and each stem's gain in it. The same table is in tools/audio/score_build.py (it measures loudness with it) */
export function layers(mood: Mood, d = 0): { group: string | null; gains: Record<string, number> } {
  switch (mood) {
    case 'calm': case 'win': return { group: 'home', gains: { bed: 1, top: 1 } };
    case 'mystery': return { group: 'mystery', gains: { box: 1, voice: 1 } };
    case 'evening': return { group: 'evening', gains: { bed: 1, top: 1 } };
    case 'kitchen': return { group: 'kitchen', gains: { kitchen: 1 } };
    case 'tension': return { group: 'war', gains: { low: 1, drive: 0.4, brass: 0 } };
    case 'battle': return { group: 'war', gains: { low: 1, drive: ss(0.05, 0.45, d) * (0.75 + 0.25 * d), brass: ss(0.3, 0.75, d) } };
    case 'loss': return { group: null, gains: {} };
  }
}
const db = (x: number) => Math.pow(10, x / 20);
/** a mood's trim in dB (score.json): the battle's follows the danger along its measured curve */
export function trimOf(M: Manifest, mood: Mood, d: number) {
  const c = mood === 'battle' ? M.curve?.battle : undefined; if (!c || c.length < 2) return M.trim[mood] ?? 0;
  const x = Math.min(1, Math.max(0, d)) * (c.length - 1), i = Math.min(c.length - 2, Math.floor(x)); return c[i] + (c[i + 1] - c[i]) * (x - i);
}

/** one playing of a group */
interface Play { group: string; G: Group; g: GainNode; f: GainNode; stems: Map<string, GainNode>; ph: Map<string, GainNode>; t: number; sec: string; alive: boolean; end: number; srcs: Set<AudioBufferSourceNode>; lastPick: Record<string, number>; busy: boolean }
/** what happened, for tests */ export interface ScoreEvent { t: number; what: string; group?: string; sec?: string; picks?: Record<string, number>; len?: number }

export class Score {
  readonly ctx: BaseAudioContext; readonly out: GainNode; private duckG: GainNode; private M: Manifest | null = null; private manifest: Promise<Manifest | null> | null = null;
  private raw = new Map<string, Promise<Uint8Array | null>>(); private dec = new Map<string, Promise<AudioBuffer | null>>(); private got = new Map<string, AudioBuffer>(); private uses = new Map<string, number>();
  private live: Play | null = null; private old: Play[] = []; private pending = new Set<Promise<unknown>>();
  private resume = new Map<string, string>(); private hist = new Map<string, number>(); private duckTo = 0; private duckDepth = 0; private allowed = false; private rnd: () => number;
  mood: Mood = 'calm'; danger = 0; on = true; readonly log: ScoreEvent[] = []; private sting0: number | null = null; private stingAt = 0;
  constructor(private o: { base?: string; ctx?: BaseAudioContext; dest?: AudioNode; manifest?: Manifest; load?: boolean; seed?: number } = {}) {
    const AC = (globalThis as unknown as { AudioContext?: typeof AudioContext; webkitAudioContext?: typeof AudioContext }), C = AC.AudioContext ?? AC.webkitAudioContext!;
    let c = o.ctx; if (!c) { try { c = new C({ latencyHint: 'playback', sampleRate: 32000 }); } catch { c = new C({ latencyHint: 'playback' }); } } this.ctx = c;  // the files' own rate: half the memory of 48 kHz
    this.duckG = this.ctx.createGain(); this.out = this.ctx.createGain(); this.duckG.connect(this.out); this.out.connect(o.dest ?? this.ctx.destination);
    if (o.manifest) { this.M = o.manifest; this.manifest = Promise.resolve(o.manifest); }
    let s = (o.seed ?? Math.floor(Math.random() * 2 ** 31)) >>> 0; this.rnd = () => { s = (s + 0x6d2b79f5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    try { this.on = localStorage.getItem(KEY) !== '0'; } catch { /* private: on */ }
    this.out.gain.value = this.on ? 1 : 0; if (o.load) this.allow();
  }
  private get now() { return this.ctx.currentTime; }
  private base() { return this.o.base ?? 'audio/score/'; }
  private track<T>(p: Promise<T>) { this.pending.add(p); void p.finally(() => this.pending.delete(p)); return p; }
  /** resolves when nothing is loading or being scheduled (tests step the audio clock with it) */
  async idle() { while (this.pending.size) await Promise.allSettled([...this.pending]); }
  /** bytes held decoded now */
  memory() { let n = 0; for (const b of this.got.values()) n += b.length * b.numberOfChannels * 4; return n; }

  /** loading may begin (the first screen is drawn, or the first tap) */
  allow() { if (this.allowed) return; this.allowed = true; void this.track(this.man().then(() => this.apply())); }
  private async man() { this.manifest ??= fetch(this.base() + 'score.json').then((r) => r.json() as Promise<Manifest>).catch(() => null); this.M = await this.manifest; return this.M; }
  private packs = new Map<string, Promise<Record<string, Uint8Array>>>();
  private bytes(file: string): Promise<Uint8Array | null> {
    let p = this.raw.get(file);
    if (!p) {
      const k = this.M?.pack?.[file];
      if (!k) p = fetch(this.base() + file).then((r) => (r.ok ? r.arrayBuffer() : Promise.reject(new Error(file)))).then((a) => new Uint8Array(a), () => null);
      else {
        let q = this.packs.get(k); if (!q) { q = fetch(this.base() + k).then((r) => (r.ok ? r.json() : Promise.reject(new Error(k)))).then((j: Record<string, string>) => { const o: Record<string, Uint8Array> = {}; for (const [f, s] of Object.entries(j)) { const t = atob(s), b = new Uint8Array(t.length); for (let i = 0; i < t.length; i++) b[i] = t.charCodeAt(i); o[f] = b; } return o; }); this.packs.set(k, q); }  // the text is let go once turned into bytes
        p = q.then((o) => o[file] ?? null, () => null);
      }
      this.raw.set(file, p);
    }
    return p;
  }
  /** a file decoded, kept while something scheduled uses it */
  private buf(file: string) {
    let p = this.dec.get(file);
    if (!p) { p = this.bytes(file).then((b) => (b ? new Promise<AudioBuffer>((ok, no) => { void this.ctx.decodeAudioData(b.slice().buffer, ok, no); }) : null)).then((b) => { if (b) this.got.set(file, b); return b; }, () => null); this.dec.set(file, p); }
    return p;
  }
  private hold_(file: string) { this.uses.set(file, (this.uses.get(file) ?? 0) + 1); }
  private free(file: string) { const n = (this.uses.get(file) ?? 1) - 1; this.uses.set(file, n); if (n <= 0 && !this.keep.has(file)) { this.uses.delete(file); this.got.delete(file); this.dec.delete(file); } }
  private keep = new Set<string>();  // decoded files kept beyond use (none yet)
  /** fetch (not decode) a group's files, and decode what must start at once */
  async load(...groups: string[]) {
    const M = await this.man(); if (!M) return false; const r: Promise<unknown>[] = [];
    for (const g of groups) { const G = M.groups[g]; if (!G) return false; for (const f of G.files) r.push(this.bytes(f)); }
    await Promise.all(r); return true;
  }

  /** what is happening now. Unchanged mood: only the danger moves the layers; nothing restarts */
  set(mood: Mood, danger = this.danger) {
    if (!MOODS.includes(mood)) return; const d = Math.min(1, Math.max(0, +danger || 0)), was = this.mood; this.mood = mood; this.danger = d;
    if (mood === was && (mood === 'win' || mood === 'loss')) return;
    if ((mood === 'win' || mood === 'loss') && mood !== was) this.sting(mood);
    this.apply(was);
  }
  /** the page of a place is shown: its own mood until it says otherwise */
  page(key: string) { const [m, d] = PAGE_MOOD[key] ?? ['calm']; if (m === this.mood && m === 'battle') return; this.set(m, d ?? 0); }
  /** the next beat of what plays now (a change lands on it) */
  private beat(t: number) { const p = this.live; if (!p || !p.alive || !p.sec) return t; const b = 60 / p.G.bpm, s = p.t - p.G.sections[p.sec].len; return s + Math.ceil((t - s) / b - 1e-6) * b; }
  private apply(was?: Mood) {
    if (!this.allowed) return; const M = this.M; if (!M) return; const { group, gains } = layers(this.mood, this.danger), t = this.now;
    if (!group) { this.fadeLive(XF_CUT, this.mood === 'loss' ? this.stingAt : t); return; }
    const trim = db(trimOf(M, this.mood, this.danger) + (this.mood === 'win' ? -3 : 0));
    if (this.live && this.live.group === group) { this.ramp(this.live.g.gain, trim, t, TAU); for (const [k, g] of this.live.stems) this.ramp(g.gain, gains[k] ?? 0, t, TAU); return; }
    const back = this.old.find((p) => p.group === group && p.end > t + 0.05 && p.alive === false);
    if (back) { this.fadeLive(XF); this.old = this.old.filter((p) => p !== back); back.alive = true; back.end = Infinity; this.hold(back.f.gain, t); back.f.gain.linearRampToValueAtTime(1, t + XF * 0.5); this.ramp(back.g.gain, trim, t, TAU); for (const [k, g] of back.stems) this.ramp(g.gain, gains[k] ?? 0, t, TAU); this.live = back; void this.track(this.fill(back)); return; }
    const at = this.mood === 'win' && this.sting0 ? this.sting0 : this.live ? this.beat(t + 0.03) : t + 0.03, cut = this.mood === 'win';
    const fromWar = this.live?.group !== 'war' && was !== 'tension' && was !== 'battle';
    this.fadeLive(cut ? XF_CUT : XF, cut ? this.stingAt : at);
    const p = this.startGroup(group, gains, trim, at, cut ? 2.5 : XF);
    if (group === 'war' && this.mood === 'battle' && this.danger >= 0.3 && fromWar) this.oneShot('hit', at);  // a fight opens with the band striking
    this.live = p;
  }
  private oneShot(k: string, at: number) {
    const S = this.M?.stingers[k]; if (!S) return; void this.track(this.buf(S.file).then((b) => {
      if (!b) return; const s = this.ctx.createBufferSource(), g = this.ctx.createGain(); s.buffer = b; g.gain.value = db(this.M!.trim[k as Mood] ?? 0); s.connect(g).connect(this.duckG);
      const when = Math.max(at, this.now); s.start(when); this.hold_(S.file); s.onended = () => { g.disconnect(); this.free(S.file); }; this.log.push({ t: when, what: 'sting', sec: k, len: S.len });
    }));
  }
  private sting(k: 'win' | 'loss') { const S = this.M?.stingers[k]; if (!S) return; const at = this.beat(this.now + 0.03); this.stingAt = at; this.sting0 = at + Math.min(2.5, S.len); this.oneShot(k, at); }
  private startGroup(group: string, gains: Record<string, number>, trim: number, at: number, fade: number): Play {
    const G = this.M!.groups[group]; const g = this.ctx.createGain(), f = this.ctx.createGain(); g.connect(f).connect(this.duckG); g.gain.value = 0; g.gain.setValueAtTime(0, this.now); g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(trim, at + fade * 0.6);
    const p: Play = { group, G, g, f, stems: new Map(), ph: new Map(), t: at, sec: '', alive: true, end: Infinity, srcs: new Set(), lastPick: {}, busy: false };
    const all = new Set(Object.values(G.sections).flatMap((s) => Object.keys(s.stems))); for (const k of all) { const sg = this.ctx.createGain(), ph = this.ctx.createGain(); sg.gain.value = gains[k] ?? 0; ph.connect(sg).connect(g); p.stems.set(k, sg); p.ph.set(k, ph); }
    const r = this.resume.get(group); p.sec = r && G.sections[r] && RESUME.has(group) && this.mood !== 'win' ? r : ''; this.log.push({ t: at, what: 'start', group });
    for (const n of p.sec ? G.sections[p.sec].next : [G.first]) for (const f of Object.values(G.sections[n].stems).flat()) void this.bytes(f);  // the first phrase's files (each later one fetches what may follow it); decoded only when due
    if (group === 'war') for (const S of Object.values(this.M!.stingers)) void this.bytes(S.file);  // a win, a loss, the hit: ready on the beat
    void this.track(this.fill(p)); return p;
  }
  /** the next phrase and its variants: by the `next` rules, and for each stem that can be heard the variant combination unheard longest */
  private choose(p: Play) {
    const G = p.G, nx = [...new Set(p.sec ? G.sections[p.sec].next : [G.first])];
    let best: number[] = [], bestAt = Infinity, bestName = nx[0], n = 0;
    const keyOf = (name: string, stems: string[], cur: number[]) => p.group + '/' + name + '/' + cur.map((v, j) => ((p.stems.get(stems[j])?.gain.value ?? 0) > 0.05 ? v : '*')).join(',');
    for (const name of nx) {
      const S = G.sections[name], stems = Object.keys(S.stems);
      const opts = stems.map((k) => [...S.stems[k].map((_, i) => i), ...(G.rest.includes(k) && p.lastPick[k] !== -1 ? [-1] : [])]);
      const walk = (i: number, cur: number[]) => {
        if (i === stems.length) { if (cur.every((v) => v === -1)) return; const at = this.hist.get(keyOf(name, stems, cur)) ?? -Infinity; n++; if (at < bestAt || (at === bestAt && this.rnd() < 1 / n)) { bestAt = at; best = [...cur]; bestName = name; } return; }
        for (const v of opts[i]) walk(i + 1, [...cur, v]);
      };
      walk(0, []);
    }
    const name = bestName, S = G.sections[name], stems = Object.keys(S.stems); this.hist.set(keyOf(name, stems, best), p.t);
    const picks: Record<string, number> = {}; stems.forEach((k, j) => { picks[k] = best[j]; p.lastPick[k] = best[j]; }); return { name, S, picks };
  }
  /** keep the next phrase scheduled: each phrase, once its files are decoded, starts on the bar line where the last one ends */
  private async fill(p: Play) {
    if (p.busy) return; p.busy = true; try { await this.fill_(p); } finally { p.busy = false; }
  }
  private async fill_(p: Play) {
    while (p.alive && p.t - this.now < LEAD + 0.5) {
      const { name, S, picks } = this.choose(p), files = Object.entries(picks).filter(([, v]) => v >= 0).map(([k, v]) => [k, S.stems[k][v]] as const);
      for (const [, f] of files) this.hold_(f);
      const bufs = await Promise.all(files.map(([, f]) => this.buf(f))); if (!p.alive) { for (const [, f] of files) this.free(f); return; }
      const sr = this.ctx.sampleRate, at = Math.round(Math.max(p.t, this.now + 0.02) * sr) / sr; let first: AudioBufferSourceNode | null = null;
      files.forEach(([k, f], i) => { const b = bufs[i]; if (!b) { this.free(f); return; } const s = this.ctx.createBufferSource(); s.buffer = b; s.connect(p.ph.get(k)!); s.start(at); p.srcs.add(s); first ??= s; s.onended = () => { p.srcs.delete(s); this.free(f); if (!p.alive && !p.srcs.size) p.f.disconnect(); }; });
      this.log.push({ t: at, what: 'phrase', group: p.group, sec: name, picks, len: S.len }); p.sec = name; this.resume.set(p.group, name); p.t = Math.round((at + S.len) * sr) / sr;
      this.lift(p, picks, at);
      const nextFiles = S.next.flatMap((n) => Object.values(p.G.sections[n].stems).flat()); for (const f of nextFiles) void this.bytes(f);  // fetch ahead what may come next
      // wake when this phrase begins, to schedule the one after it (a silent tick on the audio clock: works the same offline)
      const tick = this.ctx.createBufferSource(); tick.buffer = this.ctx.createBuffer(1, 1, this.ctx.sampleRate); tick.connect(this.ctx.destination);
      tick.onended = () => { if (p.alive) void this.track(this.fill(p)); }; tick.start(Math.max(this.now, p.t - LEAD));
    }
  }
  /** a resting stem leaves room: the others come up by the group's lift, eased in over the bar line */
  private lift(p: Play, picks: Record<string, number>, at: number) {
    const L = p.G.lift ?? {}; let up = 0; for (const [k, v] of Object.entries(picks)) if (v === -1) up = Math.max(up, L[k] ?? 0);
    for (const [k, ph] of p.ph) { const v = picks[k] === -1 ? 1 : db(up), t = Math.max(this.now, at - 0.5); ph.gain.cancelScheduledValues(t); ph.gain.setTargetAtTime(v, t, 0.3); }
  }
  private fadeLive(fade: number, at = this.now) {
    const p = this.live; if (!p) return; this.live = null; const t = Math.max(this.now, at); p.f.gain.setValueAtTime(1, t); p.f.gain.linearRampToValueAtTime(0, t + fade);
    p.alive = false; p.end = t + fade; this.old = [...this.old.filter((q) => q.end > this.now), p];
    const s = this.ctx.createBufferSource(); s.buffer = this.ctx.createBuffer(1, 1, this.ctx.sampleRate); s.connect(this.ctx.destination); s.onended = () => { if (!p.alive) for (const x of p.srcs) { try { x.stop(); } catch { /* ended */ } } }; s.start(t + fade + 0.05);
  }
  /** keep a param where its automation has it at t, and drop what was planned after (.value can lag the automation by a render quantum) */
  private hold(a: AudioParam, t: number) { const h = (a as AudioParam & { cancelAndHoldAtTime?: (t: number) => AudioParam }).cancelAndHoldAtTime; if (h) { h.call(a, t); return; } const v = a.value; a.cancelScheduledValues(t); a.setValueAtTime(v, t); }
  private ramp(a: AudioParam, v: number, t: number, tau: number) { this.hold(a, t); a.setTargetAtTime(v, t, tau); }

  /** speech, a shot, the bell: the music steps back by `dB` (negative) for `ms`, and comes back */
  duck(dB: number, ms: number) {
    const t = this.now, depth = Math.min(0, Math.max(-40, +dB || 0)), until = t + Math.max(0, +ms || 0) / 1000; if (!depth) return;
    const d = this.duckTo > t ? Math.min(depth, this.duckDepth) : depth, to = Math.max(until, this.duckTo); this.duckDepth = d; this.duckTo = to;
    const a = this.duckG.gain; this.hold(a, t); a.setTargetAtTime(db(d), t, 0.025); a.setTargetAtTime(1, to, 0.2);
  }
  /** the player's sound setting, kept in localStorage 'tw.sound' ('0' off) */
  sound(on: boolean) {
    this.on = on; try { localStorage.setItem(KEY, on ? '1' : '0'); } catch { /* private */ } this.ramp(this.out.gain, on ? this.vol * this.back : 0, this.now, 0.08);
    const c = this.ctx as AudioContext; if (on) { this.unlock(); } else if ('close' in c) setTimeout(() => { if (!this.on) void c.suspend(); }, 400);
  }
  private vol = 1; private back = 1;
  /** how loud the player wants the music, 0..1 */ level(v: number) { this.vol = Math.max(0, Math.min(1, v)); if (this.on) this.ramp(this.out.gain, this.vol * this.back, this.now, 0.05); }
  /** the game is paused: the music steps back and waits with you */ far(on: boolean) { this.back = on ? 0.4 : 1; if (this.on) this.ramp(this.out.gain, this.vol * this.back, this.now, 0.25); }
  /** inside a tap (iPhone): the context may only start there */
  unlock() {
    const c = this.ctx as AudioContext; if (!('close' in c) || !this.on) return; this.allow();  // never an offline context (resume would run it)
    if (c.state !== 'running') { void c.resume(); try { const s = c.createBufferSource(); s.buffer = c.createBuffer(1, 1, c.sampleRate); s.connect(c.destination); s.start(); } catch { /* fine */ } }
  }
  /** a message from the shown page: { town: 'score', ... }; the shell also passes 'ready' (loading may begin), 'home' and 'go' (the crossfade starts with the flight) */
  message(d: unknown) {
    if (!d || typeof d !== 'object') return; const m = d as Omit<Partial<ScoreMessage>, 'town'> & { town?: string; to?: string };
    if (m.town === 'ready') this.allow(); else if (m.town === 'home') this.page('home'); else if (m.town === 'go' && typeof m.to === 'string') this.page(m.to);
    if (m.town !== 'score') return; if (typeof m.sound === 'boolean') this.sound(m.sound);
    if (typeof m.duck === 'number') this.duck(m.duck, typeof m.ms === 'number' ? m.ms : 400);
    if (typeof m.mood === 'string') this.set(m.mood, typeof m.danger === 'number' ? m.danger : this.danger); else if (typeof m.danger === 'number' && (this.mood === 'battle' || this.mood === 'tension')) this.set(this.mood, m.danger);
  }
}

/** the shell's score: an AudioContext of its own, resumed by the first tap on the shell or inside any shown page (same origin, hooked as soon as
 *  the page's document exists), suspended while hidden. page(key, frame) when a place is shown; message(data) for what the shown page posts */
export function mountShell(o: { base?: string } = {}) {
  let s: Score; try { s = new Score({ base: o.base }); } catch { return null; }
  const tap = () => s.unlock(), opts = { capture: true, passive: true }, EV = ['pointerdown', 'pointerup', 'touchend', 'keydown'];
  for (const e of EV) addEventListener(e, tap, opts);
  document.addEventListener('visibilitychange', () => { const c = s.ctx as AudioContext; if (document.hidden) void c.suspend?.(); else if (s.on && c.state === 'suspended') void c.resume?.(); });
  let frame: HTMLIFrameElement | null = null, key = '', seenReport = '', lastState = '';
  const lastReport = () => { try { const t = JSON.parse(localStorage.getItem('tw.town') ?? 'null'); const r = t?.log?.[t.log.length - 1]; return r ? `${r.id}:${r.won ? 1 : 0}` : ''; } catch { return ''; } };
  setInterval(() => {
    const w = frame?.contentWindow as (Window & { __score?: { mood?: Mood; danger?: number } }) | null | undefined; let st: { mood?: Mood; danger?: number } | undefined;
    try { const d = frame?.contentDocument; if (d && !(d as unknown as { __scored?: boolean }).__scored) { (d as unknown as { __scored?: boolean }).__scored = true; for (const e of EV) d.addEventListener(e, tap, opts); } st = w?.__score; } catch { /* another site */ }
    if (st && typeof st === 'object') { const k = `${st.mood}:${Math.round((st.danger ?? 0) * 50)}`; if (k !== lastState) { lastState = k; s.message({ town: 'score', ...st }); } }
    if (FIGHTS.has(key)) { const r = lastReport(); if (r && r !== seenReport) { seenReport = r; if (s.mood === 'battle' || s.mood === 'tension') s.set(r.endsWith(':1') ? 'win' : 'loss'); } }
  }, 250);
  return {
    score: s,
    page(k: string, f?: HTMLIFrameElement) { key = k; frame = f ?? null; lastState = ''; seenReport = lastReport(); s.page(k); },
    message: (d: unknown) => s.message(d), sound: (on: boolean) => s.sound(on), level: (v: number) => s.level(v), far: (on: boolean) => s.far(on), get on() { return s.on; },
  };
}
