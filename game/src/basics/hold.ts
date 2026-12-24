/* PAUSE THAT STOPS EVERYTHING. Runs before anything else in a page (the joined page puts it first in every <head> as hold.js; the 3D world imports it first).
   It gives the page a clock of its own: while held, no picture is asked for, performance.now stands still, timers wait (and wait their full rest afterwards),
   sounds, films and CSS animations stop where they are. Nobody's rules have to know about it.
     window.__basics.hold(true)   … everything stands still        window.__basics.hold(false) … and goes on as if no time had passed
   It also carries the player's "Sounds" level: all sound a page makes goes through one more volume knob. The save's clock (Date) runs on. */
import { settings } from '../ui/settings';

export interface Basics { hold(on: boolean): void; readonly held: boolean; /** the real ones, for a menu that lives in the same page */ raf: typeof requestAnimationFrame; now: () => number }
type W = Window & typeof globalThis & { __basics?: Basics; webkitAudioContext?: typeof AudioContext };

export function install(w: W = window as W): Basics {
  if (w.__basics) return w.__basics;
  const perf = w.performance, now = perf.now.bind(perf), raf = w.requestAnimationFrame.bind(w), caf = w.cancelAnimationFrame.bind(w), sto = w.setTimeout.bind(w) as (f: () => void, ms?: number) => number, cto = w.clearTimeout.bind(w);
  let held = false, since = 0, lost = 0; const clock = () => (held ? since : now()) - lost;
  perf.now = clock;
  /* pictures: those asked for while held are asked for again afterwards */
  let n = 1; const asked = new Map<number, { f: FrameRequestCallback; id: number }>();
  const ask = (k: number, q: { f: FrameRequestCallback; id: number }) => { q.id = raf((t) => { if (!asked.has(k)) return; if (held) { q.id = 0; return; } asked.delete(k); q.f(t - lost); }); };
  w.requestAnimationFrame = (f) => { const k = n++, q = { f, id: 0 }; asked.set(k, q); if (!held) ask(k, q); return k; };
  w.cancelAnimationFrame = (k) => { const q = asked.get(k); if (q) { asked.delete(k); caf(q.id); } };
  /* timers: due by the page's own clock */
  interface Timer { f: () => void; due: number; every: number; id: number; waits: boolean } const timers = new Map<number, Timer>();
  const wind = (k: number, q: Timer) => { q.waits = false; q.id = sto(() => { if (!timers.has(k)) return; if (held) { q.waits = true; return; } if (q.due - clock() > 2) { wind(k, q); return; } if (q.every >= 0) { q.due = clock() + q.every; wind(k, q); } else timers.delete(k); q.f(); }, Math.max(0, q.due - clock())); };
  const timer = (every: boolean) => ((f: TimerHandler, ms = 0, ...a: unknown[]) => { const k = n++, d = Math.max(0, Number(ms) || 0), q: Timer = { f: typeof f === 'function' ? () => { (f as (...x: unknown[]) => void)(...a); } : () => undefined, due: clock() + d, every: every ? Math.max(4, d) : -1, id: 0, waits: held }; timers.set(k, q); if (!held) wind(k, q); return k; });
  const stop = (k?: number) => { const q = k === undefined ? undefined : timers.get(k); if (q) { timers.delete(k!); cto(q.id); } };
  w.setTimeout = timer(false) as unknown as typeof w.setTimeout; w.setInterval = timer(true) as unknown as typeof w.setInterval; w.clearTimeout = stop as typeof w.clearTimeout; w.clearInterval = stop as typeof w.clearInterval;
  /* sound: one knob between everything and the loudspeaker */
  const all = new Set<{ c: AudioContext; g: GainNode; on: boolean }>(), knob = new WeakMap<BaseAudioContext, GainNode>(), level = () => settings().master / .9 * settings().effects / .9; // the older screen's defaults (.9) are "full"
  const AC = w.AudioContext ?? w.webkitAudioContext;
  if (AC) {
    const join = w.AudioNode.prototype.connect as (this: AudioNode, ...a: unknown[]) => unknown, off = w.AudioNode.prototype.disconnect as (this: AudioNode, ...a: unknown[]) => unknown, wake = AC.prototype.resume;
    const via = (a: unknown[]) => { const d = a[0] as AudioNode, g = d && knob.get(d.context); if (g && d === d.context.destination) a[0] = g; return a; };
    w.AudioNode.prototype.connect = function (this: AudioNode, ...a: unknown[]) { const d = a[0]; if (this === knob.get(this.context)) return join.apply(this, a); join.apply(this, via(a)); return d; } as typeof w.AudioNode.prototype.connect;
    w.AudioNode.prototype.disconnect = function (this: AudioNode, ...a: unknown[]) { return off.apply(this, via(a)); } as typeof w.AudioNode.prototype.disconnect;
    const mine = new Set<AudioContext>(); AC.prototype.resume = function (this: AudioContext) { if (held && mine.has(this)) { for (const x of all) if (x.c === this) x.on = true; return Promise.resolve(); } return wake.call(this); };
    const Own = function (o?: AudioContextOptions) { const c = new AC(o), g = c.createGain(); g.gain.value = level(); knob.set(c, g); join.call(g, c.destination); mine.add(c); const x = { c, g, on: true }; all.add(x); if (held) void c.suspend(); return c; } as unknown as typeof AudioContext; Own.prototype = AC.prototype; w.AudioContext = Own; if (w.webkitAudioContext) w.webkitAudioContext = Own;
  }
  /* 3D that will not start, or is gone and does not come back: the joined page says so in plain words and offers to try again */
  const C = w.HTMLCanvasElement.prototype, get = C.getContext as (this: HTMLCanvasElement, k: string, o?: unknown) => RenderingContext | null, tell = () => { if (w.parent !== w) w.parent.postMessage({ town: 'no3d' }, '*'); }, seen = new WeakSet<HTMLCanvasElement>();
  C.getContext = function (this: HTMLCanvasElement, k: string, o?: unknown) { const c = get.call(this, k, o); if (k !== 'webgl2') return c; if (!c) { tell(); return c; } if (!seen.has(this)) { seen.add(this); let back = false; this.addEventListener('webglcontextrestored', () => { back = true; }); this.addEventListener('webglcontextlost', () => { back = false; w.setTimeout(() => { if (!back && this.isConnected) tell(); }, 4000); }); } return c; } as typeof C.getContext;
  const tune = () => { for (const { c, g } of all) g.gain.setTargetAtTime(level(), c.currentTime, .03); }; w.addEventListener('tw:settings', tune);
  /* a left-handed player: pages mirror what stands under the thumb by the class `left` */ const hand = () => w.document.documentElement.classList.toggle('left', settings().leftHanded); hand(); w.addEventListener('tw:settings', hand);
  let films: HTMLMediaElement[] = [], moves: Animation[] = [];
  const b: Basics = {
    raf, now, get held() { return held; },
    hold(on) {
      if (on === held) return; const d = w.document;
      if (on) { since = now(); held = true; for (const x of all) { x.on = x.c.state === 'running'; if (x.on) void x.c.suspend(); }
        films = Array.from(d.querySelectorAll('video,audio')).filter((m) => !(m as HTMLMediaElement).paused) as HTMLMediaElement[]; for (const m of films) m.pause();
        moves = (d.getAnimations?.() ?? []).filter((a) => a.playState === 'running'); for (const a of moves) a.pause(); return; }
      lost += now() - since; held = false; for (const x of all) if (x.on && x.c.state !== 'closed') void x.c.resume(); for (const m of films) void m.play().catch(() => undefined); for (const a of moves) if (a.playState === 'paused') a.play(); films = []; moves = [];
      for (const [k, q] of asked) ask(k, q); for (const [k, q] of timers) if (q.waits) wind(k, q);
    },
  };
  return (w.__basics = b);
}
install();
