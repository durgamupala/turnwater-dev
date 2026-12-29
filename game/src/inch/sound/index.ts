import { lang as chosen } from '../ui/words';
import type * as THREE from 'three';
import type { Sound, Who } from '../contract';
import { LINES } from '../lines';
import { settings } from '../../ui/settings';
/* Talk and sound of An Inch (contract.ts, Sound). Two packed files: sounds.mp3 (every sound) and talk/<code>.mp3 (every line of the chosen language), each with
   a small .json that says where what begins. They lie in memory as they came; a piece is unpacked when it is needed and let go again.
   Ways to the ear:  things and people -> world (goes silent in S5) -> all      own breath -> all      voices, music and effects have the volumes of the settings. */
type V3 = THREE.Vector3;
interface Talk { [line: string]: { t: string; a?: number; n?: number; d: number; e?: string; /** in the second pack */ q?: 1 } }
interface Pack { pad: number; s: Record<string, [at: number, bytes: number, kind: 'loop' | 'shot', meta: any[], later?: 1]> }
const MUSIC = new Set(['fiddle']);
/** m at which a sound is as loud as recorded. Past that it falls as 1/d */
const REF: Record<string, number> = { radio: 1.6, radio_clear: 1.6, train: 6, murmur: 12, sea: 15, airship: 60, flap: 5, gate_hit: 15, train_pass: 20, train_whistle: 80, rope: 5, set_down: 10, spade: 4, belt: 2.5, avalanche: 80, step_snow: 2.5, knock: 2, peg: 6, bell: 26, crowd: 60, town: 8, bang: 200, shot_far: 200, fiddle: 9, hammer: 9, glass: 4, glass_far: 14, rifles: 12, shot: 12, bucket: 5, river: 30, wind: 30, morning: 20, dog: 4, whistle: 5, door_shut: 3 };
/** a loop whose first time is a piece of its own: [that piece, how long before its end the loop comes in] */
const FIRST: Record<string, [string, number]> = { kettle: ['kettle_on', .5] };
/** other names the scenes use for the same thing */
const SAME: Record<string, string> = { thud: 'ball_head', bounce: 'ball_floor', wood: 'plank', door: 'door_open' };
const url = (f: string) => new URL(`inch/${f}`, document.baseURI).href;
const LANGS = ['en', 'ar', 'zh', 'es', 'fr', 'pt', 'hi', 'bn', 'mr', 'te', 'ta', 'gu'];
/** the language chosen on the page: one place knows it, also when nothing can be kept (private window) */ export const lang = () => { const l = chosen(); return LANGS.includes(l) ? l : 'en'; };

export interface InchSound extends Sound { /** the words of a line in the chosen language, for the captions */ words: (line: string) => string; /** call it inside the first tap: iPhones open their ears only then */ wake: () => void; /** both files are here */ ready: Promise<void>; ctx: AudioContext | null; /** what was said and played, for the checks */ log: [t: number, what: string][] }

export function makeSound(o: { ctx?: BaseAudioContext } = {}): InchSound {
  let ac = (o.ctx ?? null) as AudioContext | null, all: GainNode, veil: BiquadFilterNode, world: GainNode, own: GainNode, bus: Record<'voices' | 'effects' | 'music', GainNode>, duck: GainNode, ears: AudioListener;
  let pack: Pack | null = null, blob: ArrayBuffer | null = null, blob2: ArrayBuffer | null = null, voice2: ArrayBuffer | null = null, talk: Talk = {}, voice: ArrayBuffer | null = null, turn = 0, gone = false, k0 = 1;
  const log: InchSound['log'] = [], open = new Map<string, Promise<AudioBuffer | null>>(), last = new Map<string, number>(), kept: [string, number][] = [];
  type Say = { who: Who; line: string; from: () => V3; t0: number; d: number; e: string; pan?: PannerNode; src?: AudioBufferSourceNode; g?: GainNode; end: number };
  const saying = new Map<Who, Say>(); type Keep = { v: number; at?: V3; g: GainNode; pan?: PannerNode; src: AudioBufferSourceNode[]; trem?: GainNode; off?: number }; const keeps = new Map<string, Keep>(), want = new Map<string, { v: number; at?: V3 }>();
  const real = () => performance.now() / 1000;

  function build() {
    const c = ac!; ears = c.listener; all = c.createGain(); const lim = c.createDynamicsCompressor(); lim.threshold.value = -8; lim.knee.value = 6; lim.ratio.value = 12; lim.attack.value = .002; lim.release.value = .18; all.connect(lim); lim.connect(c.destination);
    veil = c.createBiquadFilter(); veil.type = 'lowpass'; veil.frequency.value = 20000; veil.Q.value = .4; world = c.createGain(); world.connect(veil); veil.connect(all); own = c.createGain(); own.gain.value = .45; own.connect(all); duck = c.createGain(); duck.connect(world);
    bus = { voices: c.createGain(), effects: c.createGain(), music: c.createGain() }; bus.voices.connect(world); bus.effects.connect(duck); bus.music.connect(duck); levels(0);
    if (pack) for (const [n, w] of want) keep(n, w.v, w.at);
  }
  function levels(t = .1) { if (!ac || !bus) return; const s = settings(), n = ac.currentTime; all.gain.setTargetAtTime(s.master, n, t + .001); bus.voices.gain.setTargetAtTime(s.voices * 1.15, n, t + .001); bus.effects.gain.setTargetAtTime(s.effects, n, t + .001); bus.music.gain.setTargetAtTime(s.music, n, t + .001); }
  function wake() {
    if (gone) return; if (!ac) { const A = window.AudioContext ?? (window as any).webkitAudioContext; if (!A) return;
      // the switch at the side of an iPhone silences a page unless it says that it plays
      try { (navigator as any).audioSession && ((navigator as any).audioSession.type = 'playback'); } catch { /* older */ }
      ac = new A({ latencyHint: 'interactive' }); build(); const b = ac.createBufferSource(); b.buffer = ac.createBuffer(1, 1, 22050); b.connect(ac.destination); b.start(); }
    if (ac.state !== 'running' && ac.state !== 'closed') void ac.resume?.().catch(() => { /* the next tap */ });
  }
  const tap = () => wake(), seen = () => { if (!ac) return; if (document.hidden) void ac.suspend().catch(() => { }); else wake(); }, set = () => levels(), tongue = () => void load();
  if (ac) build(); else { for (const e of ['pointerup', 'touchend', 'keydown']) addEventListener(e, tap, { passive: true, capture: true }); document.addEventListener('visibilitychange', seen); addEventListener('tw:settings', set); addEventListener('tw:lang', tongue); }

  async function get(f: string) { for (let i = 0; ; i++) try { const r = await fetch(url(f)); if (!r.ok) throw Error(`${f} ${r.status}`); return r; } catch (e) { if (i > 2) throw e; await new Promise((g) => setTimeout(g, 700 * (i + 1))); } }
  /** the scenes after S7 join the game a moment after the page began; without them nothing more is fetched */
  const more = (async () => { for (let i = 0; i < 40 && !gone; i++) { if ('S8.adam.1' in LINES) return true; await new Promise((g) => setTimeout(g, 250)); } return false; })();
  async function load1() { const a = load(); await Promise.race([a, new Promise<void>((g) => addEventListener('inch:voices', () => g(), { once: true }))]); }
  async function load() {
    const me = ++turn, l = lang(); talk = {}; voice = null; voice2 = null; for (const n of [...open.keys()]) if (n in LINES) open.delete(n);
    try { const j = await (await get(`talk/${l}.json`)).json(); if (me !== turn) return; talk = j; dispatchEvent(new Event('inch:words')); const v = await (await get(`talk/${l}.mp3`)).arrayBuffer(); if (me === turn) voice = v; dispatchEvent(new Event('inch:voices')); } catch { /* the words in LINES and their guessed lengths go on */ }
    // the scenes after S7 bring their voices in a second pack, fetched only where those scenes are in the game
    if (await more && me === turn) try { const j = await (await get(`talk/later/${l}.json`)).json(), v = await (await get(`talk/later/${l}.mp3`)).arrayBuffer(); if (me !== turn) return; for (const k in j) if (!talk[k]) talk[k] = { ...j[k], q: 1 }; voice2 = v; } catch { /* words only */ }
  }
  const first = (async () => { try { const [j, b] = await Promise.all([get('sound/sounds.json').then((r) => r.json()), get('sound/sounds.mp3').then((r) => r.arrayBuffer())]); pack = j; blob = b; void later(); if (ac) for (const [n, w] of want) keep(n, w.v, w.at); } catch { /* silent, but nothing stops */ } })();
  /** the sounds of the scenes after S7, only where those scenes are in the game */
  async function later() { if (!await more) return; try { const [j, b] = await Promise.all([get('sound/sounds_later.json').then((r) => r.json()), get('sound/sounds_later.mp3').then((r) => r.arrayBuffer())]); for (const n in j.s) { const q = j.s[n]; q[4] = 1; pack!.s[n] ??= q; } blob2 = b; if (ac) for (const [n, w] of want) if (j.s[n]) keep(n, w.v, w.at); } catch { /* without them */ } }
  const ready = Promise.all([first, load1()]).then(() => { });

  /** unpacks one piece, once. Lines are let go after they were said, loops when they end; of the short sounds the latest 14 MB stay */
  function piece(name: string): Promise<AudioBuffer | null> {
    let p = open.get(name); if (p) { const i = kept.findIndex((k) => k[0] === name); if (i >= 0) kept.push(...kept.splice(i, 1)); return p; } const L = talk[name], S = pack?.s[name], src = L?.n ? (L.q ? voice2 : voice) : S ? (S[4] ? blob2 : blob) : null, a = L?.n ? L.a! : S?.[0] ?? 0, n = L?.n ?? S?.[1] ?? 0; if (!src || !ac) return Promise.resolve(null);
    p = ac.decodeAudioData(src.slice(a, a + n)).catch(() => null); open.set(name, p);
    if (S?.[2] === 'shot') void p.then((b) => { if (!b) return; kept.push([name, b.length * 4]); let sum = 0; for (let i = kept.length - 1; i >= 0; i--) if ((sum += kept[i][1]) > 14e6) { for (const [q] of kept.splice(0, i + 1)) open.delete(q); break; } });
    return p;
  }
  function panner(at: V3, ref: number) { const p = ac!.createPanner(); p.panningModel = 'equalpower'; p.distanceModel = 'inverse'; p.refDistance = ref; p.rolloffFactor = 1; p.maxDistance = 1e4; put(p, at, true); return p; }
  function put(p: PannerNode, v: V3, now = false) { const t = ac!.currentTime; if (p.positionX) { if (now) { p.positionX.value = v.x; p.positionY.value = v.y; p.positionZ.value = v.z; } else { p.positionX.setTargetAtTime(v.x, t, .03); p.positionY.setTargetAtTime(v.y, t, .03); p.positionZ.setTargetAtTime(v.z, t, .03); } } else (p as any).setPosition(v.x, v.y, v.z); }

  const guess = (s: string) => .5 + s.length * .062;
  function hush(who?: Who) { for (const [w, s] of [...saying]) if (!who || w === who) { saying.delete(w); s.end = 0; if (s.src && ac) { s.g!.gain.setTargetAtTime(0, ac.currentTime, .025); try { s.src.stop(ac.currentTime + .15); } catch { /* over */ } } } }
  function say(line: string, from: () => V3) {
    const L = LINES[line]; if (!L) { console.warn('no such line', line); return 0; } hush(L.who); const T = talk[line], d = T?.d ?? guess(T?.t ?? L.en), s: Say = { who: L.who, line, from, t0: real(), d, e: T?.e ?? '', end: real() + d }; saying.set(L.who, s); log.push([Math.round(s.t0 * 100) / 100, line]); if (log.length > 400) log.shift();
    if (ac) void piece(line).then((b) => {
      open.delete(line); if (!b || !ac || saying.get(L.who) !== s) return; const late = real() - s.t0; if (late > .6) { s.t0 += late; s.end += late; }
      const x = ac.createBufferSource(), g = ac.createGain(); x.buffer = b; x.connect(g);
      if (L.who === 'you') g.connect(bus.voices); else { s.pan = panner(from(), L.far ?? 1.8); g.connect(s.pan); s.pan.connect(bus.voices); } s.src = x; s.g = g; x.start(); });
    return d;
  }
  /** how far the mouth is open now, 0..1: thirty marks a second, worked out when the line was packed */
  function loud(who: Who) { const s = saying.get(who); if (!s) return 0; const t = real() - s.t0; if (t > s.d) { saying.delete(who); return 0; } if (!s.e) return ac && t > .1 ? .35 + .3 * Math.sin(t * 19) * Math.sin(t * 7.3) : 0; const q = t * 30, i = Math.floor(q), a = +(s.e[i] ?? 0), b = +(s.e[i + 1] ?? 0); return (a + (b - a) * (q - i)) / 9; }

  function play(name: string, at?: V3, volume = 1) {
    name = SAME[name] ?? name;    log.push([Math.round(real() * 100) / 100, name]); if (log.length > 400) log.shift(); if (!ac) return; const S = pack?.s[name]; if (!S) { if (pack) console.warn('no such sound', name); return; } const spot = at?.clone(), t0 = real();
    void piece(name).then((b) => {
      if (!b || !ac || real() - t0 > .5) return; const takes = S[3] as [number, number][]; let i = 0; if (S[2] === 'shot' && takes.length > 1) { const was = last.get(name) ?? -1; do i = Math.floor(Math.random() * takes.length); while (i === was); last.set(name, i); }
      const x = ac.createBufferSource(), g = ac.createGain(); x.buffer = b; g.gain.value = volume; if (takes.length > 1) x.playbackRate.value = .96 + Math.random() * .08; x.connect(g); out(name, g, spot); S[2] === 'shot' ? x.start(0, Math.max(0, takes[i][0] - .01), takes[i][1] + .06) : x.start(0, pack!.pad, S[3][0]); });
  }
  function out(name: string, g: GainNode, at?: V3) { const to = name === 'breath' ? own : MUSIC.has(name) ? bus.music : bus.effects; if (!at) { g.connect(to); return undefined; } const p = panner(at, REF[name] ?? 2); g.connect(p); p.connect(to); return p; }
  function keep(name: string, volume: number, at?: V3) {
    if (volume > 0) want.set(name, { v: volume, at }); else want.delete(name); if (!ac || !pack) return; let q = keeps.get(name); const n = ac.currentTime;
    if (volume <= 0) { if (!q) return; keeps.delete(name); q.g.gain.cancelScheduledValues(n); q.g.gain.setTargetAtTime(0, n, .12); for (const s of q.src) try { s.stop(n + .8); } catch { /* not begun */ } q.off = 1; open.delete(name); return; }
    if (q) { if (q.v !== volume) { q.v = volume; q.g.gain.setTargetAtTime(volume, n, .08); if (q.trem) q.trem.gain.setTargetAtTime(volume * .3, n, .1); } if (at && q.pan) put(q.pan, at); return; }
    const S = pack.s[name]; if (!S || S[2] !== 'loop') { console.warn('not a lasting sound', name); return; } const g = ac.createGain(); g.gain.value = 0; q = { v: volume, at, g, src: [] }; q.pan = out(name, g, at?.clone()); keeps.set(name, q); const me = q, f = FIRST[name]; log.push([Math.round(real() * 100) / 100, name + ' on']);
    void Promise.all([piece(name), f ? piece(f[0]) : null]).then(([b, a]) => {
      if (!b || !ac || me.off) return; const t = ac.currentTime + .02, L = S[3][0] as number, x = ac.createBufferSource(), into = ac.createGain(); x.buffer = b; x.loop = true; x.loopStart = pack!.pad; x.loopEnd = pack!.pad + L; x.connect(into); me.src.push(x); let t1 = t;
      if (f && a) { const [s0, len] = pack!.s[f[0]][3][0], y = ac.createBufferSource(); y.buffer = a; y.connect(g); y.start(t, s0, len); y.onended = () => open.delete(f[0]); me.src.push(y); t1 = t + len - f[1]; into.gain.setValueAtTime(0, t); into.gain.setValueAtTime(0, t1); into.gain.linearRampToValueAtTime(1, t1 + f[1]); }
      if (name === 'hum') { // it still wants to fly: a tremble, about nine times a second and never quite even
        const am = ac.createGain(), lfo = ac.createOscillator(), slow = ac.createOscillator(), sg = ac.createGain(), deep = ac.createGain(); am.gain.value = .8; lfo.frequency.value = 8.7; slow.frequency.value = .43; sg.gain.value = 1.6; slow.connect(sg); sg.connect(lfo.frequency); deep.gain.value = me.v * .3; lfo.connect(deep); deep.connect(am.gain); into.connect(am); am.connect(g); lfo.start(); slow.start(); me.trem = deep; me.src.push(lfo as any, slow as any);
      } else into.connect(g);
      g.gain.setTargetAtTime(me.v, t, f ? .02 : .12); x.start(t1, pack!.pad + (f ? 0 : Math.random() * L * .9)); });
  }
  /** 1 = as usual, 0 = nothing but your own breath. In between the world goes dull first, then quiet */
  function setWorld(k: number) {
    k = Math.min(1, Math.max(0, k)); if (k === k0) return; k0 = k; if (ac) { const n = ac.currentTime; world.gain.setTargetAtTime(k * k, n, .04); veil.frequency.setTargetAtTime(k > .99 ? 20000 : 250 * 80 ** k, n, .04); }
    keep('breath', k < .98 ? 1 - k : 0);
  }
  const f = { x: 0, y: 0, z: -1 }, u = { x: 0, y: 1, z: 0 };
  function listen(cam: THREE.Camera) {
    const now = real(); let talks = false; for (const [w, s] of saying) { if (now > s.end + .1) { saying.delete(w); continue; } if (now < s.end) talks ||= !LINES[s.line].far; if (s.pan && ac) put(s.pan, s.from()); }
    if (!ac) return; const e = cam.matrixWorld.elements, t = ac.currentTime; f.x = -e[8]; f.y = -e[9]; f.z = -e[10]; u.x = e[4]; u.y = e[5]; u.z = e[6];
    if (ears.positionX) { const q = [[ears.positionX, e[12]], [ears.positionY, e[13]], [ears.positionZ, e[14]], [ears.forwardX, f.x], [ears.forwardY, f.y], [ears.forwardZ, f.z], [ears.upX, u.x], [ears.upY, u.y], [ears.upZ, u.z]] as [AudioParam, number][]; for (const [p, v] of q) p.setTargetAtTime(v, t, .02); } else { (ears as any).setPosition(e[12], e[13], e[14]); (ears as any).setOrientation(f.x, f.y, f.z, u.x, u.y, u.z); }
    duck.gain.setTargetAtTime(talks ? .6 : 1, t, talks ? .08 : .4); // what is said close by is always understood
  }
  function free() { gone = true; turn++; hush(); for (const n of [...keeps.keys()]) keep(n, 0); want.clear(); for (const e of ['pointerup', 'touchend', 'keydown']) removeEventListener(e, tap, { capture: true }); document.removeEventListener('visibilitychange', seen); removeEventListener('tw:settings', set); removeEventListener('tw:lang', tongue); open.clear(); blob = voice = null; if (!o.ctx) void ac?.close?.().catch(() => { }); }
  return { say, loud, hush, play, keep, world: setWorld, listen, free, wake, ready, log, words: (l) => talk[l]?.t ?? LINES[l]?.in?.[lang()] ?? LINES[l]?.en ?? '', get ctx() { return ac; } };
}
