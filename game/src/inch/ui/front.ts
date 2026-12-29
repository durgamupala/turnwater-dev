import { ORDER, SCENES, type SceneId } from '../scenes';
import { INK, layer } from './look';
import { Menu } from './menu';
import { fresh, save } from './save';
import { lang, NAME, NAMES, onLang, say, setLang, w } from './words';
/* The first thing on the glass: black, one thin line that grows as the game comes in, and for somebody new four quiet pages that say who he is and that his two thumbs are his two hands.
   Small, and loaded before everything else. The name of the game is not shown to a newcomer: it comes at the end of the letter. Whoever comes back finds it here with "Go on".
     const at = await front.choose();   which part (a newcomer: S1 at once)
     front.progress(0.4); await front.ready();   resolves when the world may begin; a touch has happened, so sound may start
     front.fail('memory')   front.between(true)   front.end() */
const S = (d: string, more = '') => `<svg viewBox="0 0 150 124" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${d}${more}</svg>`;
/* the phone upright, two thumbs low */
const PHONE = '<rect x="43" y="4" width="64" height="108" rx="10" opacity=".55"/>', T = (l: boolean, cls = '') => `<g class="${cls}"><g transform="translate(${l ? 59 : 91} 86) rotate(${l ? 34 : -34})"><path d="M-8.500 46V0A8.500 8.500 0 0 1 8.500 0V46" fill="#07090c"/><path d="M-4.500 3V-.5A4.500 4.500 0 0 1 4.500-.5V3Q0 5-4.500 3Z" opacity=".6"/></g></g>`;
const HALF = '<path d="M75 12V104" stroke-dasharray="2 6" opacity=".4"/>', RING = (x: number, c = '') => `<circle class="${c}" cx="${x}" cy="86" r="17"/>`, BALL = (c: string) => `<g class="${c}"><circle cx="91" cy="38" r="6.500" fill="currentColor" stroke="none"/><path d="M91 26V14M85 27 83 19M97 27 99 19" opacity=".6"/></g>`;
const CARDS: [string, string[]][] = [
  ['', ['You live in Belmar, a small town beside a gorge, with your little sister Maia.']],
  [S(PHONE + HALF + T(true) + T(false)), ['Your two thumbs are your two hands.']],
  [S(PHONE + RING(91, 'fr') + BALL('fb') + T(false, 'fp')), ['Something flies at you: press and stay down. That hand holds it.', 'Lift your thumb, and it flies on.']],
  [S(PHONE + '<path d="M59 74V58M55 62 59 57 63 62M80 86H76M102 86H106" opacity=".6"/>' + T(true, 'fu') + T(false, 'fs')), ['Hands empty: the left thumb walks, the right one looks round.']],
];
const CSS = `.fr0{position:fixed;inset:0;z-index:40;background:#07090c;touch-action:manipulation;transition:opacity .9s;overflow:hidden}.fr0.gone{opacity:0;pointer-events:none}.fr0.off{display:none}
.fr0 .mid{position:absolute;left:max(28px,env(safe-area-inset-left));right:max(28px,env(safe-area-inset-right));top:calc(env(safe-area-inset-top) + 64px);bottom:calc(env(safe-area-inset-bottom) + 128px);display:flex;flex-direction:column;align-items:center;justify-content:center}
.fr0 .card{width:100%;max-width:340px;animation:fin 1.1s ease-out}.fr0 .card svg{display:block;height:min(190px,30vh);margin:0 auto 26px}.fr0 .card p{margin:0;font-size:calc(23px*var(--s));line-height:1.28;text-wrap:balance;text-align:center}.fr0 .card p+p{margin-top:12px;color:#b9c3cb}@keyframes fin{from{opacity:0}}
.fr0 .dots{position:absolute;left:0;right:0;bottom:calc(env(safe-area-inset-bottom) + 104px);display:flex;justify-content:center;gap:7px}.fr0 .dots i{width:16px;height:2px;background:rgba(242,246,248,.24)}.fr0 .dots i.on{background:${INK}}
.fr0 .low{position:absolute;left:28px;right:28px;bottom:calc(env(safe-area-inset-bottom) + 30px);text-align:center}.fr0 .bar{height:1.5px;max-width:340px;margin:0 auto 10px;background:rgba(242,246,248,.14)}.fr0 .bar i{display:block;height:100%;width:100%;background:${INK};transform:scaleX(0);transition:transform .5s}.fr0 .low small{display:block;min-height:2.5em;font-size:calc(15px*var(--s));line-height:1.25;color:#a9b4bc}
.fr0 .go{display:none;min-height:56px;padding:6px 26px;font-size:calc(25px*var(--s));line-height:1.15}.fr0.may .go{display:inline-block;animation:fgo 2.6s ease-in-out infinite}.fr0.may .bar,.fr0.may small{display:none}@keyframes fgo{50%{opacity:.55}}
.fr0 .lang{position:absolute;z-index:2;right:calc(env(safe-area-inset-right) + 16px);top:calc(env(safe-area-inset-top) + 12px);height:44px;padding:0 8px;font:inherit;font-size:calc(17px*var(--s));color:#c6cfd6;background:transparent;border:0;text-align:end;-webkit-appearance:none;appearance:none;max-width:50vw}.fr0 .lang option{color:#11171d;background:#fff}
.fr0 .home{width:100%;max-width:340px;animation:fin .8s ease-out}.fr0 h1{margin:0 0 34px;font-weight:600;font-size:calc(52px*var(--s));line-height:1;letter-spacing:.05em;text-align:center}.fr0 h1:empty{display:none}.fr0 .t{display:flex;flex-direction:column;justify-content:center;width:100%;min-height:56px;padding:8px 0;text-align:center;font-size:calc(23px*var(--s));line-height:1.15;border-top:1px solid rgba(242,246,248,.14)}.fr0 .t small{font-size:calc(15px*var(--s));color:#a9b4bc;margin-top:3px}.fr0 .bad{margin:0 0 24px;text-align:center;font-size:calc(19px*var(--s));color:#d6dde2;text-wrap:balance}
.fr0 .fb{animation:ffb 3.4s ease-out infinite}.fr0 .fp{animation:ffp 3.4s ease-in-out infinite}.fr0 .fr{animation:ffr 3.4s linear infinite;transform-origin:91px 86px}.fr0 .fu{animation:ffu 2.8s ease-in-out infinite}.fr0 .fs{animation:ffs 3.2s ease-in-out infinite}
@keyframes ffb{0%{transform:translateY(-34px);opacity:0}8%{opacity:1}24%,72%{transform:translateY(12px)}84%{transform:translateY(60px);opacity:1}90%,100%{transform:translateY(66px);opacity:0}}@keyframes ffp{0%,14%{transform:translateY(16px)}22%,68%{transform:none}78%,100%{transform:translateY(16px)}}@keyframes ffr{0%{opacity:.2;transform:scale(1.3)}22%,68%{opacity:1;transform:none}78%,100%{opacity:.2}}@keyframes ffu{0%,15%{transform:translateY(8px)}60%,80%{transform:translateY(-7px)}100%{transform:translateY(8px)}}@keyframes ffs{0%,100%{transform:translateX(5px)}50%{transform:translateX(-6px)}}
@media(max-height:480px){.fr0 .mid{top:calc(env(safe-area-inset-top) + 14px);bottom:calc(env(safe-area-inset-bottom) + 100px)}.fr0 .card:has(svg){max-width:620px;display:grid;grid-template-columns:auto 1fr;align-items:center;gap:0 34px}.fr0 .card svg{height:min(170px,46vh);margin:0}.fr0 .card p{text-align:start}.fr0 .low{bottom:calc(env(safe-area-inset-bottom) + 14px)}.fr0 .dots{bottom:calc(env(safe-area-inset-bottom) + 84px)}.fr0 h1{margin-bottom:10px;font-size:calc(38px*var(--s))}.fr0 .home{max-width:560px}.fr0 .t{min-height:46px;padding:4px 0}}
@media(max-height:600px) and (max-width:360px){.fr0 .card p{font-size:calc(20px*var(--s))}.fr0 .card svg{height:130px;margin-bottom:16px}.fr0 h1{margin-bottom:18px}}[lang=ar] .fr0 p,[lang=ar] .fr0 small,[lang=ar] .fr0 .t{direction:rtl}`;
const RUN = 'inch.run', note = (v: string | null) => { try { if (v) sessionStorage.setItem(RUN, v); else sessionStorage.removeItem(RUN); } catch { /* private window */ } };
class Front {
  el = layer('fr0', CSS); menu: Menu; private mid: HTMLElement; private low: HTMLElement; private dots: HTMLElement; private card = -1; private timer = 0; private pick: ((s: SceneId) => void) | null = null; private got = 0; private last = 0; private touched = false; private running = false;
  /** started from a link with ?scene=S3 (or by a check, ?manual): no questions, no touch needed */ readonly direct: SceneId | null;
  private manual = new URLSearchParams(location.search).has('manual');
  constructor() {
    const q = new URLSearchParams(location.search), s = q.get('scene') as SceneId | null; this.direct = s && ORDER.includes(s) ? s : q.has('manual') ? 'S1' : null;
    this.el.innerHTML = `<select class="lang" aria-label="Language">${Object.entries(NAMES).map(([k, n]) => `<option value="${k}">${n}</option>`).join('')}</select><div class="mid"></div><div class="dots"></div><div class="low"><div class="bar"><i></i></div><small></small><button class="go" type="button">${w('Tap to begin')}</button></div>`;
    this.mid = this.el.querySelector('.mid')!; this.low = this.el.querySelector('.low')!; this.dots = this.el.querySelector('.dots')!; const l = this.el.querySelector<HTMLSelectElement>('.lang')!; l.value = lang(); l.onchange = () => setLang(l.value); onLang(() => { l.value = lang(); });
    this.menu = new Menu({ hold: () => undefined, scene: () => null, start: (at) => this.choice(at) });
    this.mid.addEventListener('click', () => { /* the last page stays; when the game is there, a tap on it begins */ if (this.card >= 0 && this.card < CARDS.length - 1) this.turn(this.card + 1); else if (this.card >= 0 && this.el.classList.contains('may')) this.low.querySelector<HTMLElement>('.go')!.click(); }); setInterval(() => this.watch(), 1000);
    /* the phone ended the page while he played (no memory): say so once, his place is kept */ let was: string | null = null; try { was = sessionStorage.getItem(RUN); } catch { /* private window */ } this.fell = !!was; note(null);
    addEventListener('pagehide', () => note(null)); document.addEventListener('visibilitychange', () => note(document.hidden || !this.running ? null : '1'));
  }
  private fell: boolean;
  /** which part does he want? */
  choose(): Promise<SceneId> { if (this.direct) { this.bar(); return Promise.resolve(this.direct); } if (fresh()) { this.bar(); this.turn(0); return Promise.resolve('S1'); } return this.home(); }
  private home(): Promise<SceneId> {
    this.running = false; note(null); this.el.classList.remove('gone', 'off', 'may'); this.low.style.display = 'none'; this.cards(false); const v = save(), end = v.whole > 0 && v.at === 'S1';
    this.mid.innerHTML = `<div class="home"><h1>${v.whole ? NAME : ''}</h1>${this.fell ? w('Something went wrong. Your place in the story is saved.', 'p', 'bad') : ''}${end ? '' : `<button class="t" id="on">${w('Go on')}${w(SCENES[v.at].name, 'small')}</button>`}<button class="t" id="new">${w('From the beginning')}</button>${v.done.length ? `<button class="t" id="parts">${w('Choose a part')}</button>` : ''}<button class="t" id="set">${w('Settings')}</button></div>`; this.fell = false;
    const tap = (id: string, f: () => void) => this.mid.querySelector('#' + id)?.addEventListener('click', f); tap('on', () => this.choice(v.at)); tap('new', () => this.choice('S1')); tap('parts', () => this.menu.open('parts')); tap('set', () => this.menu.open('set')); return new Promise((y) => { this.pick = y; });
  }
  private choice(at: SceneId) { this.touched = true; this.mid.innerHTML = ''; this.bar(); this.pick?.(at); this.pick = null; }
  private bar() { this.low.style.display = ''; this.got = 0; this.last = Date.now(); this.line(0); say(this.low.querySelector('small')!, 'Loading. The first time takes a little longer.'); }
  private line(k: number) { this.low.querySelector<HTMLElement>('.bar i')!.style.transform = `scaleX(${k})`; }
  private cards(on: boolean) { clearTimeout(this.timer); if (!on) { this.card = -1; this.dots.innerHTML = ''; } }
  private turn(i: number) { this.cards(true); const n = this.card = i; this.mid.innerHTML = `<div class="card">${CARDS[n][0]}<div>${CARDS[n][1].map((t) => w(t, 'p')).join('')}</div></div>`; this.dots.innerHTML = CARDS.map((_, k) => `<i${k === n ? ' class="on"' : ''}></i>`).join(''); clearTimeout(this.timer); if (n < CARDS.length - 1) this.timer = window.setTimeout(() => this.turn(n + 1), 8500); }
  /** how much has come in, 0..1; never goes back */
  progress(k: number) { if (k <= this.got) return; this.got = Math.min(1, k); this.last = Date.now(); this.line(this.got); const s = this.low.querySelector<HTMLElement>('small')!; if (s.dataset.w !== 'Loading. The first time takes a little longer.') say(s, 'Loading. The first time takes a little longer.'); }
  private watch() { if (this.running || this.low.style.display === 'none' || this.el.classList.contains('may') || Date.now() - this.last < 25e3) return; say(this.low.querySelector('small')!, 'Nothing has come in for a while. Check your connection.'); }
  /** everything is there. Resolves when the world may begin */
  async ready() { if (this.manual) { this.running = true; this.el.classList.add('off'); return; } this.line(1); if (!this.direct && !this.touched) { this.el.classList.add('may'); await new Promise<void>((y) => { this.low.querySelector('.go')!.addEventListener('click', () => y(), { once: true }); }); this.touched = true; } this.cards(false); this.running = true; if (!this.direct) note('1'); this.el.classList.add('gone'); setTimeout(() => { if (this.running) { this.el.classList.add('off'); this.el.classList.remove('may'); this.mid.innerHTML = ''; } }, 950); }
  /** black between two parts. The thin line comes only when it takes long */
  private late = 0; between(on: boolean) { clearTimeout(this.late); this.el.classList.toggle('gone', !on); if (on) { this.el.classList.remove('off', 'may'); this.mid.innerHTML = ''; this.low.style.display = 'none'; this.late = window.setTimeout(() => this.bar(), 2600); } else setTimeout(() => { if (this.el.classList.contains('gone')) this.el.classList.add('off'); }, 950); }
  /** it cannot go on. "Try again" loads the page anew */
  fail(why: 'memory' | 'net' | 'other') { this.running = false; note(null); this.cards(false); this.el.classList.remove('gone', 'off', 'may'); this.low.style.display = 'none'; this.mid.innerHTML = `<div class="home">${w(why === 'memory' ? 'Your phone ran short of memory. Close other apps, then try again.' : why === 'net' ? 'Nothing has come in for a while. Check your connection.' : 'Something went wrong. Your place in the story is saved.', 'p', 'bad')}<button class="t" id="again">${w('Try again')}</button></div>`; this.mid.querySelector('#again')!.addEventListener('click', () => location.reload()); }
  /** after the title: the front page, now with the name */ end(): Promise<SceneId> { return this.home(); }
}
export const front = new Front();
