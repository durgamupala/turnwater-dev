import type * as THREE from 'three';
import type { Solids } from '../../foot/solids';
import type { Deed } from '../deeds';
import { SCENES, type SceneId } from '../scenes';
import type { Side } from '../thumbs';
import { Buttons, type Show } from './buttons';
import { Menu } from './menu';
import { begins, ended, prefs, learnt } from './save';
import { Talk } from './talk';
import { Title } from './title';
import { Way, type Here } from './way';
/* Everything that lies over the picture, in one hand. How the page uses it stands in README.md here. */
export interface Host { hold(on: boolean): void; start(at: SceneId): void; send(s: Side): void; deed(d: Deed): void; /** he whistles: the sound of it */ whistled?(): void }
export class Ui {
  buttons: Buttons; menu: Menu; talk = new Talk(); title = new Title(); way = new Way(); at: SceneId | null = null;
  constructor(scene: THREE.Object3D, private host: Host) {
    this.menu = new Menu({ hold: (on) => { this.buttons.hide(on); this.talk.hide(on); host.hold(on); }, scene: () => this.at, start: (s) => host.start(s) });
    this.buttons = new Buttons({ send: (s) => host.send(s), deed: (d) => host.deed(d), pause: () => this.menu.open(), whistle: () => { this.way.whistle(); host.whistled?.(); } }); scene.add(this.way.root); const up = () => { const a = this.buttons.spots; this.talk.above(innerHeight - Math.min(a.sendLeft.y - a.sendLeft.r, a.deed2.y - a.deed2.r) + 14, a.left.x + a.left.r + 14, innerWidth - a.whistle.x + a.whistle.r + 26 * a.k); }; up(); addEventListener('resize', up); addEventListener('tw:settings', up);
    /* a call, another app: time stops, and no hand opens */ document.addEventListener('visibilitychange', () => { if (document.hidden) this.pause(); });
  }
  /** a part begins: remembers it, says the goal, looks for the way */
  begin(at: SceneId, solids: Solids) { this.at = at; begins(at); this.talk.hush(); this.talk.high(['S2', 'S3', 'S5', 'S6'].includes(at)); this.talk.goal(SCENES[at].goal); this.way.begin(at, solids); }
  /** a part has been played to its end: its line never shows by itself again */ end(next: SceneId | null) { if (this.at) ended(this.at, next); this.talk.goal(null); }
  /** he stands, s; how far he has walked himself, m */ private still = 0; private gone = 0; private was = { x: 1e9, z: 0, x0: 1e9, z0: 0 };
  /** once for each picture */
  step(dt: number, s: Show, h: Here | null) { if (h) { const q = this.was, d = Math.hypot(h.you.x - q.x, h.you.z - q.z); if (s.stick && s.walk && d < 0.5) { this.gone += d; if (this.gone > 1.5) learnt('walked'); } q.x = h.you.x; q.z = h.you.z; /* who stands about for long is told again what to do, and how to walk */ if (Math.hypot(h.you.x - q.x0, h.you.z - q.z0) > 0.9) { q.x0 = h.you.x; q.z0 = h.you.z; this.still = 0; } else if (!h.busy) this.still += dt; if (this.still > 5) this.talk.again5(); s = { ...s, stuck: this.still > 6 && this.talk.aimed && !!this.at && ['S1', 'S2', 'S5', 'S6'].includes(this.at) }; } if (h) this.way.step(dt, h); this.buttons.step(dt, { ...s, whistle: s.whistle ?? this.way.offer, turn: s.turn ?? this.way.turn }); this.talk.step(dt); this.title.step(dt); }
  /** a call, another app, fingers taken away */ pause() { if (this.at && !this.menu.on && !this.title.on) this.menu.open(); }
  get oneTap() { return prefs().oneTap; } get shake() { return prefs().shake; }
}
export { front } from './front'; export { prefs } from './save'; export { lang, onLang, setLang, tr } from './words'; export { TITLE } from './title'; export type { HandShow, Show } from './buttons'; export type { Here } from './way';
