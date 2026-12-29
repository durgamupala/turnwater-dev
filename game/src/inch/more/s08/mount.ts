import type { Game } from '../../game';
import { playBattle, type BattleId } from '../../duel/mount';
/* A short battle over the scene. While it runs the scene behind it is not drawn */
export class Fight { won: boolean | null = null; private h = document.createElement('div'); private b: ReturnType<typeof playBattle>; private manual = new URLSearchParams(location.search).has('manual'); private auto = false;
  constructor(readonly g: Game, id: BattleId, lost = 0) { this.h.style.cssText = 'position:fixed;inset:0;z-index:60;background:#0b0d10'; document.body.append(this.h); g.world.visible = false; this.b = playBattle(this.h, id, { lost, manual: this.manual }); void this.b.done.then((r) => { this.won = r.won; }); }
  step(dt: number) { if (this.manual && !this.auto) this.b.step(dt, true); } robot() { if (!this.auto) { this.auto = true; this.b.robot(); } if (this.won === null) this.b.step(1, false); }
  free() { this.b.free(); this.h.remove(); this.g.world.visible = true; } }
