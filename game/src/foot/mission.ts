/* What he must do now, in one plain line, for somebody who has never seen this game. The gold mark says where, this says what. It is said in full when it
   changes, then stands small in the corner, and it comes back, with what his thumbs can do about it, when he stands still or gets no nearer.
   The pause page shows it with the reason (menu.ts). Nothing here changes the game: walk.ts tells it which step it is. */
import { lang, onLang, tr } from '../ui/lang';
export type StepId = 'shell' | 'door' | 'fight' | 'bakery' | 'loaf' | 'home' | 'bed' | 'gone' | 'pia' | 'tove' | 'bed2';
interface Step { /** in full */ say: string; /** what stays in the corner */ short: string; /** for the pause page */ why: string; /** when he is stuck */ help: string }
/** help in the fight, when his thumbs have done nothing for a while */ const IN_FIGHT = { far: 'Slide your left thumb to walk to the soldiers. The white arrow points at them.', gun: 'Tap SHOOT to fire. Slide on it to aim yourself.', hand: 'When the hand glows, tap it: it stops their bullets. Tap again to send them back.' };
const WALK = 'Slide your left thumb to walk. Follow the arrows.';
export const STEPS: Record<StepId, Step> = {
  shell: { say: 'You stopped the shell. Tap Send to throw it back.', short: 'Tap Send', why: 'It would have hit your kitchen.', help: 'Tap the round Send button.' },
  door: { say: 'Soldiers are in your street. Go out and drive them off.', short: 'Go out of the green door', why: 'Your sister Pia hides in the cellar next door.', help: 'Slide your left thumb up to walk to the door.' },
  fight: { say: 'Drive the soldiers out of your street.', short: 'Drive the soldiers out', why: 'Your sister Pia hides in the cellar next door.', help: '' },
  bakery: { say: 'The street is safe. Pia needs to eat: get bread at Leo\u2019s bakery.', short: 'Get bread at Leo\u2019s bakery', why: 'There is no food left at home.', help: WALK },
  loaf: { say: 'Take a loaf for Pia. Leo is at the counter, on your left.', short: 'Take the loaf at the counter', why: 'There is no food left at home.', help: 'Go back to Leo, at the front of the shop.' },
  home: { say: 'Take the bread home.', short: 'Take the bread home', why: 'There is no other food for Pia.', help: WALK },
  bed: { say: 'Pia is asleep. Go to bed, and keep the loaf by you for her breakfast.', short: 'Go to bed', why: 'It is the only food you have.', help: 'Walk up to your bed and stop beside it.' },
  gone: { say: 'Morning. Go and see Leo at his bakery.', short: 'Go to Leo\u2019s bakery', why: 'You want to thank him for the bread.', help: WALK },
  pia: { say: 'The bakery is gone. Ask Pia what happened.', short: 'Ask Pia about the bakery', why: 'It stood there yesterday.', help: WALK },
  tove: { say: 'Pia has never heard of a bakery. Ask the old woman next door.', short: 'Ask the old woman next door', why: 'Nobody but you remembers the bakery.', help: WALK },
  bed2: { say: 'It is late. Go home and go to bed.', short: 'Go home and go to bed', why: 'What you hold while you sleep stays with you.', help: WALK },
};
/** what the page knows in this step */ export interface Now { /** null: a scene, a talk or a film has the floor */ step: StepId | null; /** metres still to go */ far: number; walks: boolean; turned: boolean; /** in the fight: how often he shot, stopped, sent and leapt; whether he has a gun; how far the nearest of them is (m) */ fight?: { did: number; gun: boolean; near: number } | null }
/** every line that is worth reading aloud */ export const TOLD = [...Object.values(STEPS).flatMap((s) => [s.say, s.help]), ...Object.values(IN_FIGHT), 'What you hold while you sleep is still there in the morning.'].filter(Boolean);
/** large for so long; stuck after so long without getting nearer (s) */ const LARGE = 7, STUCK = 11;
export class Mission {
  /** a line to be read aloud (teller.ts) */ tell: (en: string) => void = () => undefined;
  /** the step he is in; it stays while a scene has the floor */ step: StepId | null = null;
  private o = document.createElement('div'); private text = document.createElement('span'); private thumb = document.createElement('i'); private cap = document.createElement('em');
  private big = 0; private still = 0; private best = 1e9; private mode = ''; private walked = 0; private looked = 0; private asked = 0; private hold = 0; private hand = ''; private did = 0;
  constructor() {
    const css = document.createElement('style'); css.textContent = `.mis{position:fixed;z-index:19;left:calc(18px + env(safe-area-inset-left));right:calc(78px + env(safe-area-inset-right));top:calc(18px + env(safe-area-inset-top));pointer-events:none;font-family:BC,system-ui,sans-serif;font-weight:600;color:#ece7dc;opacity:0;transition:opacity .6s}.mis.on{opacity:1}.mis::before{content:"";position:absolute;inset:-18px -78px -26px -18px;background:linear-gradient(100deg,rgba(7,9,12,.72),rgba(7,9,12,.42) 55%,rgba(7,9,12,0) 92%);-webkit-mask:linear-gradient(#000 55%,transparent);mask:linear-gradient(#000 55%,transparent);z-index:-1;opacity:.65}.mis p{margin:0;max-width:400px;font-size:calc(16px*var(--words,1));line-height:1.25;opacity:.94;text-shadow:0 1px 5px rgba(0,0,0,.85);text-wrap:pretty}.mis.big::before{opacity:1}.mis.big p{font-size:calc(19px*var(--words,1));opacity:1;animation:min .9s ease-out}@keyframes min{from{opacity:0}}.mis.mid{top:calc(140px + env(safe-area-inset-top))}.misbig .lv .say{top:calc(env(safe-area-inset-top) + 34px + var(--mis,0px))}
.lv .say{font:600 19px/1.25 BC,system-ui,sans-serif;color:#ece7dc}
.mth{position:fixed;z-index:19;pointer-events:none;width:44px;height:44px;margin:-22px 0 0 -22px;border-radius:50%;border:1.5px solid rgba(236,231,220,.9);background:rgba(236,231,220,.28);box-shadow:0 0 10px rgba(0,0,0,.45);opacity:0;transition:opacity .5s}.mth.on{opacity:1}.mth.walk{left:24vw;top:74%;animation:mw 3s ease-in-out infinite}.mth.look{left:72vw;top:50%;animation:ml 3.6s ease-in-out infinite}@keyframes mw{0%,15%{transform:translateY(18px)}60%,85%{transform:translateY(-34px)}100%{transform:translateY(18px)}}@keyframes ml{0%,100%{transform:translateX(-34px)}50%{transform:translateX(24px)}}
.mcap{position:fixed;z-index:19;pointer-events:none;transform:translateX(-50%);font:600 calc(16px*var(--words,1))/1.1 BC,system-ui,sans-serif;color:#ece7dc;text-shadow:0 1px 5px #000,0 0 2px #000;white-space:nowrap;opacity:0;transition:opacity .5s}.mcap.on{opacity:1}.mcap.walk{left:max(24vw,60px);top:calc(74% + 50px)}.mcap.look{left:min(72vw,100vw - 80px);top:calc(50% + 34px)}`; document.head.append(css);
    this.o.className = 'mis'; this.o.setAttribute('role', 'status'); const p = document.createElement('p'); p.append(this.text); this.o.append(p); this.thumb.className = 'mth'; this.cap.className = 'mcap'; document.body.append(this.o, this.thumb, this.cap); onLang(() => { this.mode = this.hand = '\u2014'; });
  }
  /** the opening's own lines that say the same in fewer words */ says(t: string) { return /^Push it back|thumb to (walk|look)/.test(t); }
  /** for the pause page */ page() { const s = this.step && STEPS[this.step]; return s ? { say: tr(s.say), why: tr(s.why) } : null; }
  private put(mode: string, text = '') { const k = mode + text; if (k === this.mode) return; this.mode = k; this.o.className = 'mis' + (mode ? ' on ' + mode : ''); if (mode) { const w = tr(text); this.text.textContent = mode === 'small' ? tr('Next: {n}').replace('{n}', /^(en|es|fr|pt)$/.test(lang()) ? w[0].toLowerCase() + w.slice(1) : w) : w; } const L = mode.startsWith('big'); document.body.classList.toggle('misbig', L); if (L) document.documentElement.style.setProperty('--mis', this.o.offsetHeight + 'px'); }
  /** a thumb that shows the movement on the glass itself */ private show(k: '' | 'walk' | 'look') { if (k === this.hand) return; this.hand = k; this.thumb.className = 'mth' + (k ? ` ${k} on` : ''); this.cap.className = 'mcap' + (k ? ` ${k} on` : ''); if (k) this.cap.textContent = tr(k === 'walk' ? 'Left thumb to walk' : 'Right thumb to look'); }
  update(dt: number, n: Now) {
    if (n.walks) this.walked += dt; if (n.turned) this.looked += dt;
    if (n.step && n.step !== this.step) { this.step = n.step; this.big = LARGE; this.still = 0; this.best = 1e9; this.hold = 0; this.tell(STEPS[n.step].say); }
    if (!n.step) { this.put(''); this.show(''); this.still = 0; return; }
    const s = STEPS[n.step]; /* nearer than ever by half a metre: he is on his way */ if (n.far < this.best - 0.5) { this.best = n.far; this.still = Math.min(this.still, 0); } else this.still += dt;
    if (n.step === 'fight') { /* the fight has its own words and marks: only when his thumbs have done nothing for a while */ const f = n.fight; this.big = 0; this.hold -= dt; if (!f) { this.put(''); this.show(''); return; } if (f.did !== this.did || n.walks) { if (f.did !== this.did) this.hold = 0; this.did = f.did; this.still = Math.min(0, this.still); } const help = f.near > 30 ? IN_FIGHT.far : f.gun ? IN_FIGHT.gun : IN_FIGHT.hand; if (this.still > 7) { this.still = -9; this.hold = 6; this.tell(help); }
      if (this.hold > 0) this.put('big mid', help); else this.put(''); this.show(this.hold > 0 && f.near > 30 && !n.walks ? 'walk' : ''); return; }
    if (this.still > STUCK && s.help) { this.still = -STUCK; this.best = 1e9; this.hold = LARGE; this.tell(s.help); } this.big -= dt; this.hold -= dt; if (this.hand === 'look') this.asked += dt;
    if (this.hold > 0 && this.big <= 0) this.put('big', s.help); else if (this.big > 0) this.put('big', s.say); else this.put('small', s.short);
    /* the first time he can walk, until he has; then the first time he could look about */ this.show(n.step === 'shell' ? '' : this.walked < 0.7 ? (n.step === 'door' || this.hold > 0 ? 'walk' : '') : this.looked < 0.25 && this.walked > 1.2 && this.asked < 7 && n.step !== 'door' ? 'look' : this.hold > 0 && !n.walks ? 'walk' : '');
  }
}
