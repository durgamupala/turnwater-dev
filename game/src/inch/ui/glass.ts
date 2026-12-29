import type * as THREE from 'three';
import type { Solids } from '../../foot/solids';
import { GREY, speaker } from '../lines_grey';
import type { SceneId } from '../scenes';
import type { Side } from '../thumbs';
import type { Glass, HandGlass } from '../ui_grey';
import { Ui, type Here } from './index';
import { layer } from './look';
import { onLang, tr } from './words';
/* What the glass shows, finished: the same two hands of the page as GreyGlass (draw, say, title, onSend, onDeed), and with them the way, the pause, the whistle and the saved place. */
const CSS = `.dk0{position:fixed;inset:0;z-index:4;background:#000;opacity:0;pointer-events:none}.sc0{position:fixed;z-index:19;left:80px;right:80px;top:calc(env(safe-area-inset-top) + 20px);display:flex;justify-content:center;gap:12px;pointer-events:none;font-size:calc(17px*var(--s));text-shadow:0 0 3px #05080c,0 1px 8px rgba(5,8,12,.95);opacity:0;transition:opacity .4s}.sc0.on{opacity:1}.sc0 span{flex:1;text-align:end}.sc0 span:last-child{text-align:start}.sc0 b{font-weight:800;font-size:calc(24px*var(--s));line-height:.95;direction:ltr}`;
/** who speaks. A voice whose name you cannot know yet has none */ export const WHO: Record<string, string> = { you: 'You', maia: 'Maia', adam: 'Adam', theo: 'Theo', jonas: 'Jonas', leo: 'Leo', lina: 'Lina', brandt: 'Mr Brandt' };
export class PlayGlass {
  ui: Ui; onSend: (s: Side) => void = () => undefined; onDeed: () => void = () => undefined; onWhistle: () => void = () => undefined; /** the pause page opened or closed: the world stops or goes on */ onPause: (on: boolean) => void = () => undefined; /** a part was chosen on the pause page */ onStart: (at: SceneId) => void = () => undefined;
  /** the words of a line in his language: the talk thread's list takes the place of the grey one */ words: (line: string) => string = (l) => GREY[l] ?? '';
  private dk = layer('dk0', CSS); private sc = layer('sc0'); private was: Record<string, string> = {};
  constructor(scene: THREE.Object3D) { this.ui = new Ui(scene, { hold: (on) => { this.sc.style.display = on ? 'none' : ''; this.onPause(on); }, start: (at) => this.onStart(at), send: (s) => this.onSend(s), deed: () => this.onDeed(), whistled: () => this.onWhistle() }); /* another language in the middle of a line: name and words change at once */ const again = () => { if (this.line) this.ui.talk.again(tr(WHO[speaker(this.line)] ?? ''), this.words(this.line)); }; onLang(again); /* and once more when the words have come over the line */ addEventListener('inch:words', again); }
  /** a part begins */ begin(at: SceneId, solids: Solids) { this.was = {}; this.dk.style.opacity = '0'; this.sc.classList.remove('on'); this.ui.title.stop(); this.ui.begin(at, solids); }
  /** it was played to its end */ end(next: SceneId | null) { this.ui.end(next); }
  private line = '';
  say(line: string, s: number) { this.line = line; this.ui.talk.say(tr(WHO[speaker(line)] ?? ''), this.words(line), s); }
  /** what he should do, once more */ again() { this.ui.talk.again5(5); }
  title(on: boolean) { if (on) this.ui.title.start(); else this.ui.title.stop(); this.ui.buttons.hide(on); this.ui.talk.el.style.zIndex = on ? '39' : ''; }
  private set(k: string, v: string, f: (v: string) => void) { if (this.was[k] !== v) { this.was[k] = v; f(v); } }
  draw(g: Glass, dt: number, here?: Here & { walk?: boolean; turned?: boolean }) {
    const h = (q: HandGlass) => ({ glow: q.is === 'off' ? 0 : q.is === 'now' ? 1 : Math.min(0.95, q.glow), held: q.is === 'held', late: q.late, send: q.send, power: q.power }), talk = g.left.is !== 'off' || g.right.is !== 'off';
    this.ui.step(dt, { left: h(g.left), right: h(g.right), deed: g.deed, stick: g.stick, walk: here?.walk, turned: here?.turned, pause: g.dark < 0.5 && !this.ui.title.on }, here ? { ...here, busy: here.busy || talk } : null);
    this.set('dark', Math.max(g.dark, g.blink > 0.75 ? 0.92 : g.blink * 0.5).toFixed(2), (v) => { this.dk.style.opacity = v; }); this.set('goal', g.goal ?? '', (v) => this.ui.talk.goal(v || null)); this.set('score', g.score ? g.score.join() + tr('You') : '', (v) => { this.sc.classList.toggle('on', !!v); /* the goal moves below the score */ this.ui.talk.scored(!!v); if (g.score) { this.sc.innerHTML = '<span></span><b></b><span></span>'; const e = this.sc.children; e[0].textContent = tr('You'); e[1].textContent = `${g.score[0]} : ${g.score[1]}`; e[2].textContent = tr('Brothers'); } });
  }
}
