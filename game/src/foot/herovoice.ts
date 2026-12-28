import * as THREE from 'three';
import { SAID, type Line } from './herolines';
import { Speaker, type Mood } from './speaker';
import { floor } from './voicebank';
/* The hero speaks: he answers Bram, Pia and Old Tove, and says to himself what he is going to do, in step with the mission text (mission.ts).
   Every line once. He only reads what happens in the story and changes none of it. He waits until nobody speaks and no shot falls; what
   has become old by then stays unsaid. */
/* a dry man: he smiles little */ const MOOD: Partial<Record<Line, Mood>> = { hang: [0, 0.3, 0, 0.7], safe: [0.11, 0.1, 0, 0.3], back: [0.14, 0, 0, 0.4], door: [0, 0.2, 0.55, 0], street: [0, 0, 0.9, 0], won: [0.05, 0.2, 0, 0.1], hungry: [0.07, 0.2, 0, 0.3], bread: [0.25, 0, 0, 0.35], thanks: [0.27, 0, 0, 0.3], ghost: [0.16, 0.15, 0, 0.2], saw: [0.09, 0.2, 0, 0.35], tray: [0.27, 0, 0, 0.3], boys: [0, 0.6, 0.1, 0], sister: [0.2, 0.25, 0, 0.3], four: [0.2, 0, 0, 0.35], home: [0.23, 0, 0, 0.2], night: [0.09, 0.1, 0, 0.1], gone: [0.18, 0, 0, 0.2], where: [0, 0.5, 0.1, 0.8], stood: [0, 0.6, 0.1, 0.4], holding: [0.07, 0.35, 0, 0.4], ask: [0.02, 0.4, 0.15, 0.3], step: [0, 0.6, 0, 0.3], held: [0.14, 0.2, 0, 0.3], why: [0.07, 0.45, 0, 0.3], bed: [0.05, 0.2, 0.3, 0] };
/** what he says to whom after which of their lines */ const ANSWER: Record<string, Line> = { take: 'thanks', eat: 'ghost', saw: 'saw', tray: 'tray', boys: 'boys', sister: 'sister', four: 'four' };
/** the words others wrote for him in their talks */ const WRITTEN: Record<string, Line> = Object.fromEntries((['stood', 'holding', 'step', 'held', 'why'] as Line[]).map((l) => [SAID[l].say, l]));
export interface Now { /** opening.ts */ beat: string; /** seconds in that beat */ t: number; day: number; last: number; /** in his own house */ room: boolean; /** in the bakery */ shop: boolean; fight: boolean; loaf: boolean; dusk: boolean; /** something else holds the picture: a film, the dark, sleep */ held: boolean; /** he asked for the bakery */ asked: number; /** since Pia had her say; below 0 before */ pia: number; tove: boolean; speed: number }
export class HeroVoice extends Speaker<Line> {
  private said = new Set<Line>(); /** something he means to say: until when it still fits */ private plan: { id: Line; wait: number; until: number } | null = null; private since: Record<string, number> = {}; private day = 0;
  constructor() { super('You', 'hero', SAID, MOOD); this.calm = [0.05, 0, 0, 0]; }
  /** he means to say something */ get waiting() { return this.plan !== null || this.busy; }
  /** a new game */ fresh() { this.said.clear(); this.plan = null; this.since = {}; this.silence(); }
  /** `wait` seconds from now, but not later than `until` */
  mean(id: Line, wait = 0, until = 6) { if (this.said.has(id) || this.plan?.id === id) return; this.plan = { id, wait, until: wait + until }; }
  /** his part in a talk, as it stands written there; false if he has no such line */
  part(words: string) { const id = WRITTEN[words.replace(/'/g, '\u2019')]; if (!id) return false; this.plan = null; this.said.add(id); this.speak(id); return true; }
  /** Bram has said this */ heard(id: string, near: boolean) { const a = ANSWER[id]; if (a && near) this.mean(a, 0.25, 3); }
  think(dt: number, n: Now, bramSpeaks: boolean) {
    if (n.day !== this.day) { this.day = n.day; this.since = {}; this.plan = null; }
    /** seconds since this began to be so */ const at = (k: string, on: boolean) => (this.since[k] = on ? (this.since[k] ?? 0) + dt : 0), first = n.day === 1, free = !n.held && !n.fight;
    if (first && n.beat === 'hang' && n.t > 0.9) this.mean('hang', 0, 1.2);
    if (first && n.beat === 'call' && n.room && n.t > 0.2) this.mean('door', 0, 4);
    if (first && n.beat === 'none' && free && at('after', !n.loaf && !n.room && !n.shop && !n.dusk && !bramSpeaks) > 1) this.mean('hungry', 0, 12);
    if (first && free && at('shop', n.shop && !n.loaf && !bramSpeaks) > 0.7) this.mean('bread', 0, 5);
    if (first && free && at('out', n.loaf && n.dusk && !n.room && !n.shop) > 1.8) this.mean('home', 0, 8);
    if (first && free && at('in', n.loaf && n.dusk && n.room) > 1.2) this.mean('night', 0, 8);
    if (n.day === n.last && free) {
      if (n.asked === 0 && at('up', n.room && !n.dusk && n.speed > 0.4) > 0.6) this.mean('gone', 0, 6);
      if (n.asked > 0) this.mean('where', 0, 2);
      if (at('left', n.pia > 3 && !n.tove && !n.room && !n.dusk) > 3.2) this.mean('ask', 0, 10);
      if (at('late', n.tove && n.dusk && !n.room) > 1.8) this.mean('bed', 0, 10);
    }
    const p = this.plan; if (!p) return; p.wait -= dt; p.until -= dt; if (p.until < 0) { this.plan = null; return; }
    if (p.wait <= 0 && !this.busy && !bramSpeaks && floor.free(this) && (!floor.who ? floor.quiet > 0.2 : true) && (!n.fight || p.id === 'street' || p.id === 'won')) { this.plan = null; this.said.add(p.id); this.speak(p.id); }
  }
  /** `mouth`: where his mouth is */ talk(dt: number, mouth: THREE.Vector3, cam: THREE.Vector3, camYaw: number, face: THREE.Mesh[]) { this.update(dt, mouth, cam, camYaw, face); }
}
