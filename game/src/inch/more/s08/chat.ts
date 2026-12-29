import type { Use } from '../../contract';
import type { Game } from '../../game';
import { V } from './stage';
import { Choice } from './glass';
/* Something said, one after the other; now and then you choose what to say. A step is a line, a pause, a choice, a button or something that happens. */
export type Step = string | { wait: number } | { ask: string[]; then: (i: number) => Step[] } | { deed: 'ASK' | 'TURN' | 'TALK'; /** goes on by itself after so many seconds */ or?: number } | { do: () => void };
export class Chat {
  private list: Step[] = []; private t = 0; private box = new Choice(); private pressed = false; uses: Use[]; /** where her voice comes from */ from: { x: number; y: number; z: number } | null = null;
  constructor(readonly g: Game) { this.uses = (['ASK', 'TURN', 'TALK'] as const).map((d) => ({ id: 'chat_' + d.toLowerCase(), deed: d, at: g.you.pos, reach: 99, on: () => { const s = this.list[0]; return typeof s === 'object' && 'deed' in s && s.deed === d && g.quiet; }, act: () => { this.pressed = true; } })); void V; }
  begin(list: Step[]) { this.list = [...list]; this.t = 0; }
  get done() { return !this.list.length && this.g.quiet; }
  get waiting() { const s = this.list[0]; return typeof s === 'object' && ('ask' in s || 'deed' in s); }
  private next(more: Step[] = []) { this.list = [...more, ...this.list.slice(1)]; this.t = 0; this.pressed = false; }
  step(dt: number) { const g = this.g, s = this.list[0]; if (s === undefined) return; this.t += dt;
    if (typeof s === 'string') { if (g.said.has(s) && g.quiet) this.next(); else g.talk(s); return; } if (!g.quiet) return;
    if ('wait' in s) { if (this.t > s.wait) this.next(); } else if ('do' in s) { s.do(); this.next(); } else if ('ask' in s) { if (!this.box.open && this.box.picked === null) this.box.ask(s.ask); if (this.box.picked !== null) { const i = this.box.picked; this.box.picked = null; this.next(s.then(i)); } } else if (this.pressed || s.or && this.t > s.or) this.next(); }
  /** the checks answer too */ robot(i = 0) { if (this.box.open && this.t > 1) this.box.pick(i); const u = this.uses.find((q) => q.on()); if (u && this.t > 1) u.act(); }
  free() { this.box.close(); this.list = []; }
}
