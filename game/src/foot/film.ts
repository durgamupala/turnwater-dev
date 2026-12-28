import { tr } from '../ui/lang';
import type { Basics } from '../basics/hold';
import { settings } from '../ui/settings';
/* THE SPEAKING FILMS: a neighbour's face close by, for eight or nine seconds, while the town holds its breath.
     film.want('pia');                      … fetch it early, quietly
     if (!(await film.play('pia'))) say(…); … true = it was seen or skipped; false = it could not be shown, so say the line instead
   No words under the picture (the owner's wish: this is a game), unless the player has switched captions on or no sound
   can be heard. They are drawn here and not in the film, so they follow the player's text size. The town is held by the pause's own clock
   (basics/hold.ts), which is why everything in here runs on the real one. Pictures and voices are made with AI: see ui/credits_films.ts. */
type W = Window & { __basics?: Basics };
export type FilmName = 'pia' | 'tove' | 'bram';
/** the words: from, to, in seconds of the film */
export const CUES: Record<FilmName, [number, number, string][]> = {
  pia: [[0.4, 2.2, 'What\u2019s a bakery?'], [3.35, 4.4, 'Who is Bram?'], [4.5, 6.8, 'I\u2019ve written his name forty times.']],
  tove: [[0.4, 2.9, 'You held on to that loaf all night?'], [3.1, 4.4, 'I sleep like that.'], [4.6, 5.9, 'One hand closed.'], [6.4, 8.2, 'And I couldn\u2019t tell you why.']],
  bram: [[1.5, 3.2, 'I don\u2019t know why I\u2019m here.'], [5.45, 7.2, 'Your flour is terrible.']],
};
const CSS = `.film{position:fixed;inset:0;z-index:45;background:#000;opacity:0;display:none;overflow:hidden;touch-action:manipulation;-webkit-tap-highlight-color:transparent;font-family:BC,Deadstill,'Arial Narrow',system-ui,sans-serif;color:#fff}.film.on{display:block}
.film video,.film canvas{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}.film canvas{display:none;filter:blur(26px) brightness(.42);transform:scale(1.15)}.film.wide video{object-fit:contain}.film.wide canvas{display:block}
.film p{position:absolute;left:50%;bottom:calc(env(safe-area-inset-bottom) + 15vh);transform:translateX(-50%);margin:0;box-sizing:border-box;width:max-content;max-width:min(86vw,560px);padding:7px 16px 8px;border-radius:12px;background:rgba(8,10,14,.62);font-weight:600;font-size:calc(25px*var(--words,1));line-height:1.2;text-align:center;text-wrap:balance}.film p:empty{display:none}.film.wide p{bottom:calc(env(safe-area-inset-bottom) + 14px)}
.film button{position:absolute;right:calc(env(safe-area-inset-right) + 14px);top:calc(env(safe-area-inset-top) + 12px);min-width:76px;min-height:48px;padding:0 18px;border:0;border-radius:24px;background:rgba(8,10,14,.62);box-shadow:inset 0 0 0 1.5px rgba(255,255,255,.5);color:#fff;font:800 calc(19px*var(--words,1))/1 BC,Deadstill,'Arial Narrow',system-ui,sans-serif;touch-action:manipulation}.film button:focus-visible{outline:3px solid #7fe3ff;outline-offset:2px}
.film button.snd{right:auto;left:calc(env(safe-area-inset-left) + 14px);display:none;background:#f4b63f;color:#1b1305;box-shadow:none}.film.mute button.snd{display:block}`;

export class Film {
  /** a film is on the screen */ on = false;
  private o = document.createElement('div'); private v = document.createElement('video'); private soft = document.createElement('canvas'); private p = document.createElement('p'); private bye = document.createElement('button'); private snd = document.createElement('button');
  private got = new Map<FilmName, string>(); private asked = new Map<FilmName, Promise<string | null>>(); private end: (() => void) | null = null; private touched = false;
  constructor(private base = 'foot/film/') {
    const css = document.createElement('style'); css.textContent = CSS; document.head.append(css); const { o, v, soft, p, bye, snd } = this;
    o.className = 'film'; o.setAttribute('role', 'dialog'); o.setAttribute('aria-label', 'A short scene'); v.playsInline = true; v.setAttribute('playsinline', ''); v.setAttribute('webkit-playsinline', ''); v.disablePictureInPicture = true; v.controls = false; v.preload = 'auto'; soft.width = 18; soft.height = 32; p.setAttribute('aria-live', 'polite');
    bye.textContent = tr('Skip'); bye.onclick = () => this.skip(); snd.className = 'snd'; snd.textContent = tr('Sound on'); snd.onclick = () => { v.muted = false; o.classList.remove('mute'); void v.play().catch(() => { v.muted = true; o.classList.add('mute'); void v.play().catch(() => undefined); }); };
    o.append(soft, v, p, snd, bye); document.body.append(o);
    /* iPhone lets a film speak only if a finger has started this very element once: the first touch of the page does that, silently */
    const first = () => { if (this.touched || this.on) return; this.touched = true; removeEventListener('pointerup', first, true); removeEventListener('click', first, true); if (!v.src) { v.muted = false; v.play().catch(() => undefined); } }; addEventListener('pointerup', first, true); addEventListener('click', first, true);
    /* the keys: the town must not hear them meanwhile */ addEventListener('keydown', (e) => { if (!this.on) return; if (e.key === 'Tab' || (e.key === 'Enter' || e.key === ' ') && document.activeElement === snd) return; e.stopImmediatePropagation(); e.preventDefault(); if (e.key === 'Escape' || e.key === 'Enter' || e.key === ' ') this.skip(); }, true);
    /* another app in front: wait, and go on when the player is back */ document.addEventListener('visibilitychange', () => { if (!this.on) return; if (document.hidden) v.pause(); else void v.play().catch(() => undefined); });
  }
  /** what became of each film (for the tests) */ log: string[] = [];
  /** fetch it now, for later */
  want(n: FilmName): Promise<string | null> {
    let a = this.asked.get(n); if (!a) { a = fetch(`${this.base}${n}.mp4`).then(async (r) => { if (!r.ok) throw Error(String(r.status)); const u = URL.createObjectURL(new Blob([await r.arrayBuffer()], { type: 'video/mp4' })); this.got.set(n, u); return u; }).catch(() => { this.asked.delete(n); return null; }); this.asked.set(n, a); } return a;
  }
  /** called while the screen is black at the end: the world may change now */ dark: (() => void) | null = null;
  /** end it now, from the button or from code */ skip() { this.end?.(); }
  /** show it. The town stands still until it is over */
  async play(n: FilmName): Promise<boolean> {
    if (this.on) return false; let url = this.got.get(n) ?? null; if (!url) { /* still on its way over a slow line: you play on for a few seconds, then it comes */ url = await Promise.race([this.want(n), new Promise<null>((r) => { setTimeout(() => r(null), 5000); })]); if (!url || this.on) { this.log.push(n + ' late'); return false; } }
    const { o, v, p, soft } = this, b = (window as W).__basics, raf = b ? b.raf : requestAnimationFrame.bind(window), now = b ? b.now : () => performance.now(), hold = !!b && !b.held, back = document.activeElement as HTMLElement | null;
    this.on = true; document.documentElement.classList.add('filming'); const lay = () => o.classList.toggle('wide', innerWidth / innerHeight > 0.8); lay(); addEventListener('resize', lay); p.textContent = ''; o.classList.remove('mute'); o.style.opacity = '0'; o.classList.add('on'); if (hold) b!.hold(true); this.bye.focus({ preventScroll: true });
    const s = settings(), loud = Math.min(1, s.master / 0.9 * s.effects / 0.9); v.src = url; v.muted = loud <= 0; v.volume = loud; let over = false, bad = false; this.end = () => { over = true; };
    const start = async () => { try { await v.play(); } catch { if (over) return; v.muted = true; try { await v.play(); if (loud > 0) o.classList.add('mute'); } catch { bad = over = true; } } }; void start(); v.onended = () => { over = true; }; v.onerror = () => { bad = over = true; };
    const x = soft.getContext('2d'), cues = CUES[n]; let k = 0, last = now(), at = 0, still = 0, frame = 0, seen = false;
    await new Promise<void>((done) => {
      const step = () => {
        const t = now(), dt = Math.min(0.1, (t - last) / 1000); last = t; const c = v.currentTime; if (c > 0.02) seen = true;
        /* never a stuck picture: three seconds without a new one is the end of it */ if (c !== at || document.hidden) { at = c; still = 0; } else if (!over) { still += dt; if (still > (seen ? 3 : 6)) { over = true; if (!seen) bad = true; } }
        /* a cut through black, as in a film: first the street goes dark, then the face comes; a see-through giant over the houses looked like a ghost */ k = Math.max(0, Math.min(2, k + (over ? -dt / 0.28 : seen ? dt / 0.28 : 0))); o.style.opacity = Math.min(1, k).toFixed(3); v.style.opacity = soft.style.opacity = Math.max(0, k - 1).toFixed(3); if (over && k <= 1) this.dark?.(); const w = over || !(settings().captions || v.muted) ? '' : cues.find(([a, z]) => c >= a && c < z)?.[2] ?? ''; if (p.textContent !== w) p.textContent = w;
        if (over) v.volume = Math.min(v.volume, loud * Math.max(0, k - 1)); if (x && seen && frame++ % 5 === 0 && o.classList.contains('wide')) try { x.drawImage(v, 0, 0, 18, 32); } catch { /* without it */ }
        if (over && k <= 0) done(); else raf(step);
      }; raf(step);
    });
    v.onended = v.onerror = null; v.pause(); v.removeAttribute('src'); v.load(); o.classList.remove('on', 'mute'); removeEventListener('resize', lay); this.end = null; this.on = false; document.documentElement.classList.remove('filming'); if (hold) b!.hold(false); back?.focus?.({ preventScroll: true }); this.log.push(n + (bad ? ' bad' : ' shown')); return !bad;
  }
}
