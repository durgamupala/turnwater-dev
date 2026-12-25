import * as THREE from 'three';
import { airOn } from '../next/cine';
import type { Use } from '../next/home';
import type { Bram } from './bram';
import { SAID, type Line } from './bramlines';
import type { Bridge } from './bridge';
import type { Folk } from './folk';
import type { Hero } from './hero';
import type { Pair } from './pair';
import type { ThreeBall } from './threeball';
import { wx, wz, Y } from './town';
/* Everybody in the street has a thing or two to say, each only once; and three small things lie about for whoever looks. The words are
   from story_script/street_lines_day1_2.md. Nobody but you remembers numbers 7 and 8, so nobody may say that a house is gone. */
type Who = 'Bram' | 'Tam' | 'Corin' | 'old' | 'window' | 'bucket' | 'girl' | 'basket'; type When = 'first' | 'second' | 'men' | 'gun';
const LINES: Record<When, Partial<Record<Who, string[]>>> = {
  first: { Bram: ['I dropped a whole tray. First time in thirty years.'], Tam: ['Do the rifle again. Slower. I want to see your fingers.'], Corin: ['He\u2019s had my coat since Tuesday. He can\u2019t count.', 'You could have been killed. Tam thinks it was a trick.'], old: ['They shared our soup on Sunday. The same boys.'], window: ['Something red blew over the mountains. Washing, I suppose.'], bucket: ['My window\u2019s gone. Better the window than me. Thank you.'], girl: ['Can you stop rain too?'] },
  second: { Bram: ['Four o\u2019clock, as always. War or no war, dough gets up.', 'Children in your shell holes already. Best thing they\u2019re good for.'], Tam: ['I dreamed I caught one. Woke up holding Corin\u2019s nose.', 'We\u2019re making a sign. My name goes first.'], Corin: ['Alphabet, Tam. C comes before T.', 'That whistle hasn\u2019t stopped. Nobody\u2019s driving that train.'], old: ['I keep walking round that grass. No idea why.'], window: ['The lane\u2019s so bright this morning. Was it always?'], bucket: ['The postman\u2019s lost again. Number seven! There\u2019s no number seven.'], girl: ['I found a marble in the grass. You can look.'], basket: ['Wick writes in a book every night. Fourth lamp.'] },
  men: { Bram: ['Six more for breakfast. I\u2019ll need a bigger bowl.', 'One of them cried over a bun. I looked away.', 'Enemies eat the same as us. Quicker, if anything.'], Tam: ['One of them knows our song. Same tune! Different last word.', 'I lent a prisoner the coat. Don\u2019t tell Corin.'], Corin: ['You had that cannon in your hand. I\u2019d have hesitated.', 'Tam gave away the coat, didn\u2019t he?'], old: ['I took them blankets. I didn\u2019t say anything. Neither did they.'], window: ['My brother\u2019s on that wall. Will six men guard him?'], girl: ['The tall one can walk on his hands.'], basket: ['That gun would have let me sleep. But go on.'] },
  gun: { Bram: ['I baked six too many. I don\u2019t know what I was thinking.'], Tam: ['I sat on it. Then I got down again.', 'One of them was whistling when he jumped. Our song.'], Corin: ['It\u2019ll keep people alive when Osk comes. I keep saying that.', 'Tam won\u2019t talk to me. I said you were right.'], old: ['I\u2019ll sleep better tonight. I\u2019m not proud of it.'], window: ['My brother\u2019s on that wall. Thank you. Truly.'], bucket: ['I heard them land. I was only fetching water.'], girl: ['Is it ours now? Does it know?'] },
};
const NAME: Record<Who, string> = { Bram: 'Bram', Tam: 'Tam', Corin: 'Corin', old: 'An old man', window: 'A woman', bucket: 'A man', girl: 'A girl', basket: 'A woman with a basket' };
/** which of the people on their errands says what (their place in folk.ts) */ const FIVE: Who[] = ['old', 'window', 'bucket', 'girl', 'basket'];
interface W { /** you turn to who speaks */ face?: (p: { x: number; z: number }) => void; folk: Folk; bram: Bram; game: ThreeBall; bridge: Bridge; pair: Pair; hero: Hero; say: (s: string, d: number) => void; dusk: () => boolean; /** the street is free to walk in */ free: () => boolean }
export class Talk {
  root = new THREE.Group(); uses: Use[]; day = 1; /** what you have found: card, marble, book */ found = new Set<string>(); private said = new Set<string>(); private near: { who: Who; x: number; y: number; z: number; hail: () => void } | null = null; private card!: THREE.Mesh; private book!: THREE.Group; private wait = 0;
  constructor(private w: W) {
    const at = (s: number, h: number, ww: number) => new THREE.Vector3(wx(s), Y + h, wz(ww)), get = (id: string, line: string, d: number) => async () => { this.found.add(id); try { localStorage.setItem('tw.foot.found', [...this.found].join()); } catch { /* private window */ } this.w.say(line, d); this.show(); };
    this.uses = [
      { id: 'talk', quick: true, say: () => (this.near && this.near.who.length > 2 && NAME[this.near.who] === this.near.who ? `Talk to ${this.near.who}` : 'Talk'), p: () => new THREE.Vector3(this.near?.x ?? 0, this.near?.y ?? -99, this.near?.z ?? 0), near: 2.1, on: () => !!this.near && this.w.free() && this.wait <= 0, run: async () => this.speak() },
      { id: 'card', quick: true, say: () => 'Pick up the card', p: () => at(60.6, 0.02, 19.3), near: 1.8, on: () => this.day === 1 && !this.w.dusk() && this.w.free() && !this.found.has('card'), run: get('card', 'A playing card, a winning one. The woman at the gate is picking up the rest.', 5) },
      { id: 'give', quick: true, say: () => 'Give her the card', p: () => { const b = this.w.bridge.berrit; return new THREE.Vector3(b.x, Y + 1.3, b.z); }, near: 2.1, on: () => this.day === 1 && this.w.free() && this.found.has('card') && !this.found.has('given'), run: get('given', 'Berrit: \u201cYou\u2019re the first here to give me something back.\u201d', 5) },
      { id: 'marble', quick: true, say: () => 'Pick up the marble', p: () => this.w.pair.marble.clone(), near: 1.8, on: () => this.day > 1 && this.w.free() && !this.found.has('marble'), run: async () => { this.w.pair.marbleGone(); await get('marble', 'A child\u2019s marble, still warm. Nobody has lost one.', 5)(); } },
      { id: 'book', quick: true, say: () => 'Read the book', p: () => at(59.4, 0.05, -5.75), near: 1.9, on: () => this.day > 1 && this.w.free(), run: get('book', 'The lamplighter\u2019s book. One word for every night: \u201cAnswered. Answered. Answered.\u201d', 6) },
    ];
  }
  load() {
    const paper = new THREE.MeshStandardMaterial({ color: 0xe9e2cf, roughness: 0.7 }), red = new THREE.MeshStandardMaterial({ color: 0x23211d, roughness: 0.7 }); this.card = new THREE.Mesh(new THREE.BoxGeometry(0.13, 0.004, 0.19), paper); { const c = document.createElement('canvas'); c.width = 64; c.height = 96; const x = c.getContext('2d')!; x.fillStyle = '#ece5d3'; x.fillRect(0, 0, 64, 96); x.fillStyle = '#23211d'; x.font = '700 24px Georgia,serif'; x.fillText('A', 6, 25); x.font = '46px Georgia,serif'; x.textAlign = 'center'; x.fillText('\u2660', 32, 66); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; const f = new THREE.Mesh(new THREE.PlaneGeometry(0.12, 0.18), new THREE.MeshStandardMaterial({ map: t, roughness: 0.6 })); f.rotation.x = -Math.PI / 2; f.position.y = 0.003; this.card.add(f); } this.card.position.set(wx(60.6), Y + 0.012, wz(19.3)); this.card.rotation.y = 0.7;
    this.book = new THREE.Group(); const cover = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.012, 0.28), red), leaves = new THREE.Mesh(new THREE.BoxGeometry(0.185, 0.03, 0.265), paper), top = cover.clone(); leaves.position.y = 0.021; top.position.y = 0.042; this.book.add(cover, leaves, top); this.book.position.set(wx(59.4), Y + 0.13, wz(-5.75)); this.book.rotation.y = 0.4; for (const o of [cover, leaves, top]) o.castShadow = true; this.root.add(this.card, this.book); airOn(this.root); this.show();
  }
  begin(day: number) { this.day = day; if (this.card) this.show(); }
  private show() { this.card.visible = this.day === 1 && !this.found.has('card'); this.book.visible = this.day > 1; }
  private get when(): When { return this.day === 1 ? 'first' : !this.w.dusk() ? 'second' : this.w.bridge.kept ?? 'men'; }
  private next(who: Who) { if (who === 'Bram' && this.day === 1) return this.w.bram.life.speaking ? undefined : this.w.bram.life.more; return this.day > 2 ? undefined : LINES[this.when][who]?.find((l) => !this.said.has(this.when + l)); }
  private speak() { const n = this.near; if (!n) return; const l = this.next(n.who); if (!l) return; this.said.add(this.when + l); this.wait = 2.2; n.hail(); /* he has a voice of his own */ if (n.who === 'Bram' && l in SAID) { this.w.bram.life.speak(l as Line); return; } this.w.say(`${NAME[n.who]}: \u201c${l}\u201d`, 4.5); }
  /** who is close enough to talk to and has not said it all */
  update(dt: number) {
    this.wait -= dt; this.near = null; const p = this.w.hero.pos; if (!this.w.free()) return; let best = 2.5; const see = (who: Who, x: number, z: number, y: number, hail: () => void) => { const d = Math.hypot(p.x - x, p.z - z); if (d < best && this.next(who)) { best = d; this.near = { who, x, y: y + 1.35, z, hail }; } }, none = () => { /* already looks at you */ };
    for (const [i, f] of this.w.folk.all.entries()) if (FIVE[i] && !this.w.folk.empty) see(FIVE[i], f.x, f.z, Y, () => { f.hail = 5; f.seen = 25; }); if (this.w.bram.up) see('Bram', this.w.bram.at.x, this.w.bram.at.z, Y, () => this.w.face?.(this.w.bram.at)); if (!this.w.game.on && !this.w.folk.empty) for (const b of this.w.game.bros) see(b.name as Who, b.x, b.z, Y, none);
  }
}
