import { layer } from './look';
import { prefs } from './save';
import { say } from './words';
/* What people say, written small at the lower middle, and the one line that says what to do. Both are page text and keep clear of the thumbs. */
const CSS = `.it{position:fixed;inset:0;z-index:18;pointer-events:none}.it p{position:absolute;margin:0 auto;left:max(26px,env(safe-area-inset-left));right:max(26px,env(safe-area-inset-right));text-align:center;text-wrap:balance;text-shadow:0 0 3px #05080c,0 1px 8px rgba(5,8,12,.95),0 0 18px rgba(5,8,12,.6);opacity:0;transition:opacity .25s}.it p.on{opacity:1}
.it .cap{bottom:var(--up,300px);max-width:360px;font-size:calc(19px*var(--s));line-height:1.25}.it .cap b{display:block;font-weight:600;font-size:calc(14px*var(--s));color:#c1ccd4}
.it .goal{top:calc(env(safe-area-inset-top) + 22px);right:70px;left:70px;max-width:300px;font-size:calc(20px*var(--s));transition:opacity .9s}.it.scored .goal{top:calc(env(safe-area-inset-top) + 58px)}@media(orientation:portrait){.it.high .cap{bottom:auto;top:var(--top,120px)}}@media(orientation:landscape){.it .cap{bottom:calc(env(safe-area-inset-bottom) + 20px);left:var(--from,24vw);right:var(--to,24vw);max-width:none}}@media(max-height:600px) and (orientation:portrait){.it .cap{font-size:calc(15.5px*var(--s));line-height:1.15;left:14px;right:14px}.it .goal{font-size:calc(16px*var(--s));line-height:1.15;left:58px;right:58px}}[lang=ar] .it p{direction:rtl}`;
export class Talk {
  el = layer('it', CSS); private cap: HTMLElement; private aim: HTMLElement; /** how long the caption still stands, s */ left = 0; private goalLeft = 0; aimed = false; /** the goal once more, small, for as long as he stands there */ again5(least = 1) { if (!this.aimed) return; if (this.goalLeft <= 0) { this.aim.classList.add('on'); this.goalLeft = 1; this.under(); } this.goalLeft = Math.max(this.goalLeft, least); }
  constructor() { this.el.innerHTML = '<p class="goal"></p><p class="cap" aria-live="off"><b></b><span></span></p>'; this.aim = this.el.children[0] as HTMLElement; this.cap = this.el.children[1] as HTMLElement; }
  /** `text` is already in his language (lines.ts); who = '' for a voice nobody sees. A new line takes the place of the old one */
  say(who: string, text: string, seconds: number) { if (!prefs().captions || !text) return; this.cap.children[0].textContent = who; this.cap.children[1].textContent = text; this.left = Math.max(1.4, seconds + 0.5); this.cap.classList.add('on'); this.under(); }
  /** the same line in other words, also while it fades */ again(who: string, text: string) { this.cap.children[0].textContent = who; this.cap.children[1].textContent = text; this.under(); }
  hush() { this.left = 0; this.cap.classList.remove('on'); }
  /** what to do: there for six seconds, then only on the pause page */ goal(en: string | null) { this.aimed = !!en; if (!en) { this.goalLeft = 0; this.aim.classList.remove('on'); return; } say(this.aim, en); this.goalLeft = 6; this.aim.classList.add('on'); this.under(); }
  /** on foot you see yourself in the middle: there the captions stand up in the sky, below the goal and the score */ high(on: boolean) { this.el.classList.toggle('high', on); }
  /** a score stands at the top: the goal goes below it, the caption below that */ scored(on: boolean) { this.el.classList.toggle('scored', on); this.under(); }
  private under() { if (!this.el.classList.contains('high')) return; const a = this.aim, o = a.offsetTop + (this.goalLeft > 0 ? a.offsetHeight + 8 : 0); this.el.style.setProperty('--top', `${Math.max(o, a.offsetTop + 34)}px`); }
  step(dt: number) { if (this.left > 0 && (this.left -= dt) <= 0) this.cap.classList.remove('on'); if (this.goalLeft > 0 && (this.goalLeft -= dt) <= 0) this.aim.classList.remove('on'); }
  /** above the highest button, page pixels from the bottom */ above(px: number, from: number, to: number) { /* the phone on its side: between the two thumbs */ this.el.style.setProperty('--from', `${Math.round(from)}px`); this.el.style.setProperty('--to', `${Math.round(to)}px`); this.el.style.setProperty('--up', `${Math.round(px)}px`); }
  hide(off: boolean) { this.el.style.display = off ? 'none' : ''; }
}
