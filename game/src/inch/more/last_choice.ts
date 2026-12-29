import type { Game } from '../game';
import { layer } from '../ui/look';
import { onLang } from '../ui/words';
/* Sentences to choose from, taken over from hut21.ts (scenes S21 to S28), and what earlier scenes have kept on this phone */
const CSS = `.qs{position:fixed;z-index:21;left:14px;right:14px;bottom:calc(env(safe-area-inset-bottom) + 236px);display:flex;flex-direction:column;align-items:flex-end;gap:9px;pointer-events:none}.qs button{pointer-events:auto;max-width:min(330px,84vw);padding:12px 17px!important;border-radius:21px;background:rgba(14,19,25,.66)!important;box-shadow:inset 0 0 0 1.4px rgba(242,246,248,.6);text-align:start;font-size:calc(17px*var(--s));line-height:1.2}.qs button:active{background:rgba(242,246,248,.3)!important}@media(max-height:500px){.qs{bottom:16px;right:150px}}`;
export class Choices { private el = layer('qs', CSS); now: string[] = []; private words: (l: string) => string; private again = () => this.draw(); pick: (line: string) => void = () => undefined;
  constructor(g: Game) { const S = g.sound as unknown as { words?: (l: string) => string }; this.words = (l) => S.words?.(l) ?? l; onLang(this.again); addEventListener('inch:words', this.again); }
  show(l: string[]) { if (l.join() === this.now.join()) return; this.now = l; this.draw(); }
  private draw() { this.el.innerHTML = ''; for (const l of this.now) { const b = document.createElement('button'); b.type = 'button'; b.textContent = this.words(l); b.dataset.line = l; b.addEventListener('pointerdown', (e) => { e.stopPropagation(); e.preventDefault(); this.take(l); }); b.addEventListener('click', (e) => { e.stopPropagation(); if (this.now.includes(l)) this.take(l); }); this.el.append(b); } }
  take(l: string) { this.show([]); this.pick(l); }
  free() { this.el.remove(); removeEventListener('inch:words', this.again); removeEventListener('tw:lang', this.again); } }
/** `horses`: what they dream of (S10); `scrap`: the red scrap of the kite is on the shelf (S12) */
export const told = (k: string): unknown => { try { return JSON.parse(localStorage.getItem('inch.story') ?? '{}')[k] ?? JSON.parse(localStorage.getItem('inch.flags') ?? '{}')[k]; } catch { return undefined; } };
