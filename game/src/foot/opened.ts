/* A phone that runs out of memory closes the page without a word. So the page leaves a note of what it is doing, and takes it away when it is left
   in the ordinary way. A note that is still there when the page opens tells what went wrong the last time: it is said on the waiting picture, and the game starts lighter. */
import type * as THREE from 'three';
import { lang, tr } from '../ui/lang';
const KEY = 'tw.doing'; interface Note { what: string; pct: number; at: number }
const get = (): Note | null => { try { return JSON.parse(localStorage.getItem(KEY) ?? 'null') as Note | null; } catch { return null; } }, put = (n: Note | null) => { try { if (n) localStorage.setItem(KEY, JSON.stringify(n)); else localStorage.removeItem(KEY); } catch { /* private window */ } };
const quiet = new URLSearchParams(location.search).has('manual') && !new URLSearchParams(location.search).has('note'), was = quiet ? null : get(), bytes = () => (window as unknown as { __bytes?: { got: number; all: number; open: Set<string>; failed?: string } }).__bytes;
/** the last visit ended without a goodbye, within the last day */ export const crashed: Note | null = was && Date.now() - was.at < 864e5 ? was : null;
let now = 'fetching the files', open = false; const pct = () => { const n = bytes(); return open ? 100 : n ? Math.min(97, Math.round(n.got / n.all * 100)) : 0; }, note = () => { if (!quiet && !document.hidden) put({ what: now, pct: pct(), at: Date.now() }); };
const line = (t: string) => { const w = document.getElementById('wait'); if (!w) return; let e = w.querySelector<HTMLElement>('em'); if (!e) { e = document.createElement('em'); e.style.cssText = 'display:block;font-style:normal;font-size:14px;line-height:1.35;margin-top:14px;opacity:.85'; w.querySelector('div')!.append(e); } e.textContent = t; };
/* the exact words help whoever mends it and are English; in other languages it is said more simply */ const say = (exact: string, plain: string) => (lang() === 'en' ? exact : tr(plain));
if (crashed) line(say(crashed.pct >= 100 ? `Last time the game stopped while you were playing (${crashed.what}). It now runs in a lighter way.` : `Last time it stopped at ${crashed.pct}% (${crashed.what}). It now starts in a lighter way.`, 'The game stopped last time. It now runs in a lighter way.'));
note(); addEventListener('pagehide', () => { if (!quiet) put(null); }); document.addEventListener('visibilitychange', () => { if (quiet) return; if (document.hidden) put(null); else note(); });
/** what is being done now, in plain words */ export function doing(what: string, done = false) { now = what; open ||= done; at = performance.now(); note(); step(); }
/** for a message when it did not work */ export const failed = (why: string) => say(`The town did not load. ${stoppedAt()}${why ? ` ${why.replace(/[.]?$/, '.')}` : ''} Check your connection and try again.`, 'The town did not load. Check your connection and try again.');
export const stoppedAt = () => { const n = bytes(), f = n?.failed ?? [...n?.open ?? []].join(', '); return `It stopped at ${pct()}%, ${now}${f ? ` (${f})` : ''}.`; };
{ /* nothing comes in any more: say what is missing */ let got = -1, since = Date.now(); const t = setInterval(() => { if (open) { clearInterval(t); return; } const n = bytes(); if (!n) return; note(); if (n.got !== got) { got = n.got; since = Date.now(); } else if (Date.now() - since > 40000 && n.open.size) out(say(`Nothing has come in for a while. Still waiting for: ${[...n.open].join(', ')}.`, 'Nothing has come in for a while. Check your connection.')); }, 2000); }

/* From the last file to the first picture a phone builds for up to a minute, and nothing on the glass moved: it stood at 97% and looked broken. Each step now has its own share and its own words. */
const STEPS: Record<string, [number, string]> = { 'fetching the files': [0.8, 'Unpacking the town'], 'furnishing the house': [0.84, 'Furnishing the house'], 'building the street': [0.88, 'Building the street'], 'getting the first picture ready': [0.93, 'Getting the first picture ready'] };
let at = performance.now(), full = 0, /** of the programs of the first picture, 0 to 1 */ done = 0;
/** 0 to 1 for the bar: the files are four fifths of it, then each step, creeping towards the next */ export function far(got: number) { if (halt) return 0; if (got < 0.999) return got * 0.8; const all = Object.values(STEPS).map((q) => q[0]), k = STEPS[now]?.[0] ?? 0.8, to = all.find((q) => q > k) ?? 0.99; if (k === 0.93) return k + 0.05 * Math.min(1, done); return k + (to - k) * (1 - Math.exp(-(performance.now() - at) / 12000)) * 0.95; }
const come = () => { const n = bytes(); return !!n && n.got > 0.999 * n.all; /* an empty pack is counted but never fetched */ };
let halt = false;
function step() { if (halt) return; const e = document.querySelector('#wait span'); if (e && come() && !open) e.textContent = `${tr(STEPS[now]?.[1] ?? 'Nearly there')}${lang() === 'zh' ? '\u3002' : lang() === 'hi' || lang() === 'bn' ? '\u0964 ' : '. '}${tr('This can take up to a minute.')}`; }
/** the button out of a wait that does not end */
function out(t: string) { line(t); const d = document.querySelector('#wait div'); if (!d || d.querySelector('button')) return; const b = document.createElement('button'); b.textContent = tr('Try again'); b.style.cssText = 'pointer-events:auto;margin-top:14px;padding:12px 28px;border:0;border-radius:24px;background:#f2efe8;color:#15181c;font-size:18px;font-weight:600;font-family:inherit'; b.onclick = () => again(); d.append(b); }
const TRIES = 'tw.again', tries = () => { try { return Number(sessionStorage.getItem(TRIES)); } catch { return 9; } };
/** opened again after it broke off on this phone: start with less from the first picture on */ export const second = tries() > 0;
function again() { try { sessionStorage.setItem(TRIES, String(tries() + 1)); localStorage.setItem('tw.lite3', '3'); } catch { /* private window */ } location.reload(); }
/** A phone short of memory can take the drawing away without closing the page. Nothing says so: every wait for the graphics chip then lasts for ever. The first time it starts again by itself, lighter; after that he is asked */
export function guard(c: HTMLCanvasElement, /** the game holds still and says nothing more */ hush: () => void) {
  still = hush;
  /* The chip's memory comes back empty, and the page has long let go of its own copies (late.ts): drawing on would show black walls and pink people (Raju's iPhone, 28 Dec).
     So nothing is drawn after a loss: a dark screen at once, and three.js never hears that the memory is back. On the front page the game opens again by itself, in play he is asked. */
  let gone = 0; c.addEventListener('webglcontextlost', () => { gone ||= performance.now(); if (open) lost(); }); c.addEventListener('webglcontextrestored', (e) => e.stopImmediatePropagation(), true);
  const t = setInterval(() => {
    if (document.hidden) { if (gone) gone = performance.now(); at += 1000; if (full) full += 1000; return; }
    step(); if (come() && !full) full = performance.now();
    if (gone && !open) { clearInterval(t); if (tries() < 1) again(); else { halt = true; const e = document.querySelector('#wait span'); if (e) e.textContent = ''; } if (halt) out(say('Your phone ran short of memory while building the town. Close other apps, then try again.', 'Your phone ran short of memory. Close other apps, then try again.')); return; }
    if (open) { if (gone) { clearInterval(t); lost(); } if (!gone && performance.now() - at > 60000) try { sessionStorage.removeItem(TRIES); } catch { /* private window */ } return; }
    if (full && performance.now() - full > 75000) out(tr('This is taking longer than it should. You can wait, or try again.'));
  }, 1000);
}
/** the drawing went after the front page had come */
let dark = false, still = () => { /* set by guard */ };
function lost() {
  if (dark) return; dark = true; still(); const e = document.createElement('div'); e.className = 'lost'; e.style.cssText = 'position:fixed;inset:0;z-index:99;background:#0b0d10;color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:0 32px;font:600 18px/1.4 BC,"Arial Narrow",system-ui,sans-serif'; document.body.append(e);
  /* nothing is lost on the front page */ if (document.querySelector('.ttl.on') && tries() < 1) { e.textContent = tr('One moment.'); const go = () => { if (!document.hidden) again(); }; document.addEventListener('visibilitychange', go); go(); return; }
  e.textContent = say('Your phone needed its memory for something else, so the game has to open again. Closing other tabs and apps helps.', 'Your phone ran short of memory. Close other apps, then try again.'); const b = document.createElement('button'); b.textContent = say('Open again', 'Try again'); b.style.cssText = 'margin-top:18px;padding:12px 28px;border:0;border-radius:24px;background:#f2efe8;color:#15181c;font:inherit'; b.onclick = () => again(); e.append(b);
}
/** waits, but not for ever */ export const atMost = <T>(p: Promise<T>, sec: number) => Promise.race([p, new Promise<void>((y) => setTimeout(y, sec * 1000))]);
/** Makes ready the programs for the first picture a few things at a time. All in one go, a phone builds a hundred programs at once: that costs it the most memory of the whole start, and the page asks after each of them every hundredth of a second */
export async function inParts(gl: THREE.WebGLRenderer, scene: THREE.Scene, cam: THREE.Camera, most = 60) {
  const all: THREE.Object3D[] = [], seen = new Set<string>(), T = performance.now(); scene.traverse((o) => { const m = (o as THREE.Mesh).material; if (!m) return; const k = [m].flat().map((q) => q.uuid).join() + (o as THREE.Mesh).geometry?.id + o.receiveShadow; if (!seen.has(k)) { seen.add(k); all.push(o); } });
  const size = 24; let late = 0; for (let i = 0; i < all.length; i += size) {
    if (gl.getContext().isContextLost() || performance.now() - T > most * 1000) return; const some = all.slice(i, i + size), part = { traverse: (f: (o: THREE.Object3D) => void) => some.forEach(f), traverseVisible: () => { /* its lamps are counted with the scene */ } } as unknown as THREE.Object3D;
    const from = performance.now(); await atMost(gl.compileAsync(part, cam, scene).catch(() => { /* compiles as it draws */ }), 12); if (performance.now() - from > 11900 && ++late > 1) return; /* no answer any more: the rest compiles as it draws */ done = (i + size) / all.length; at = performance.now(); await new Promise((y) => setTimeout(y, 0));
  }
}
