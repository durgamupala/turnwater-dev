import type { Hud } from './hud';
import { num } from './hud';
import type { Sim } from './sim';
/* NEVER WITHOUT A WORD ON WHAT TO DO (Raju, 2 Jan, at the bell of mission 2: "I don't know what to do"). For every mission, by itself:
   - goal.how, one more line under the order, stays as long as the order does.
   - whoever stands still for 8 seconds without a fight is told once more, large and in the middle: goal.how; or the button that's there; or where to go and how far.
   It goes as soon as he does something. */
export class Howto { private t = 0; private on = ''; private was = { x: 0, z: 0 }; constructor(private S: Sim, private hud: Hud) {}
  step(dt: number) { const { S, hud } = this, y = S.you, g = S.goal, how = g.how ?? ''; hud.how(how); const moved = Math.hypot(y.x - this.was.x, y.z - this.was.z); this.was.x = y.x; this.was.z = y.z;
    const fight = y.hurtT < 5 || y.cool > 0 || y.load > 0 || y.holding || S.shots.length > 0 || S.foes.some((f) => f.side !== 0 && f.st !== 'dead' && f.st !== 'yield' && f.zone !== 'field' && Math.hypot(f.x - y.x, f.z - y.z) < 26), busy = S.lead || S.dead || S.meal || S.busy || y.climb || !!S.hint || !hud.playing;
    if (moved > 0.02 || fight || busy || !g.s) { this.t = 0; if (this.on) { hud.tip(S.hint); this.on = ''; } return; } this.t += dt; if (this.t < 8) return; const s = this.words(); if (s && s !== this.on) { this.on = s; hud.tip(s); } }
  /** what to say to him now */ words(): string { const S = this.S, g = S.goal, y = S.you; if (g.how) return g.how; if (S.offers.length && S.offer?.k === 'part') return `Tap ${S.offers[0].s.replace(/\s+/g, ' ')}`; if (S.offer) return `Tap ${S.offer.s}`;
    if (!g.at) return ''; const x = g.at.x - y.x, z = g.at.z - y.z, m = Math.hypot(x, z); if (m < 2.4) return g.s; let a = Math.atan2(x, z) - y.yaw; a = Math.atan2(Math.sin(a), Math.cos(a)); const side = Math.abs(a) < 0.5 ? 'straight ahead' : Math.abs(a) > 2.3 ? 'behind you' : a > 0 ? 'to your left' : 'to your right'; return `${g.s}. ${g.name && !g.s.toLowerCase().includes(g.name.toLowerCase()) ? g.name + ': ' : ''}${num(m)} metres, ${side}`.replace('?.', '?').replace('!.', '!'); } }
