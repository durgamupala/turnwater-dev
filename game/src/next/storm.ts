import { Advance, RUN, STANDS, type Road } from './advance';
import type { Foe } from './gunsim';

/* The road up to their gun: day 4, Osk and his cannon, and day 6, the iron machine gun, both at the mill. It stands at the far end and has you in its sights
   from the first barricade. Every barricade asks one hit on it: send a shell back, or strike the iron while it is open. That throws them off long enough to run. */

/** how far up the road their gun stands, metres from the first barricade */ export const GUN_AT = 71;
export const MILL: Road = { at: [0, 1, 2, 2], side: 6.2, end: GUN_AT + 4,
  spots: [
    [[-3.4, 16.5], [2.8, 15.2], [-0.8, 13.6], [4.6, 18.2], [-4.7, 19]],
    [[3.5, 16.8], [-2.7, 15], [1.2, 13.4], [-4.6, 18.6], [4.7, 12.8]],
    [[-3.7, 17], [3.1, 15.2], [-1.6, 13.2], [4.7, 19], [-4.7, 12.8]]],
  /* no doors here: they come over the field walls on both sides */
  doors: [[[0.7, 1, 18.5, false], [1.2, -1, 23, false], [1.7, 1, 29, true], [2.4, -1, 30, false]], [[0.6, -1, 38.5, false], [1.0, 1, 40, true], [1.5, -1, 47, false], [2.0, 1, 48, false], [2.5, -1, 50, false]]] };

/** the river quay on day 5: houses on one side, boats on the other */
export const QUAY: Road = { at: [0, 0, 1, 1, 2, 2], side: 5.9, /* they come out from under the bridge */ end: 90, spots: MILL.spots,
  doors: [[[0.7, -1, 18.5, false], [1.2, -1, 18.5, false], [1.8, 1, 29, true], [2.5, -1, 31, false]], [[0.6, -1, 38.5, false], [1.1, 1, 41, true], [1.6, -1, 48, false], [2.2, -1, 48, false]]] };

/** how fast they come at each barricade */ const PACE = [0.75, 0.8, 0.85];

/** men who climb over in the same breath count as one: you see the number fall, and have time to answer. At = when it last fell */
function counted(S: Advance, was: number, at: number, breath: number): number { if (S.broke === was) return at; if (S.t - at < breath) { S.broke = was; return at; } return S.t; }

export class Storm extends Advance {
  private overAt = -9; protected breach(f: Foe) { const was = this.broke; super.breach(f); this.overAt = counted(this, was, this.overAt, 0.9); }
  protected get road() { return MILL; }
  /** these days bring many more men than the first street, so they need no haste */ protected get haste() { return PACE; }
  /** by now you know all three guns */ locked(_i: number) { return this.running; }
  /** the shells that fall beside the road while you run: seconds into the run, side */ private falls: [number, number][] = [];
  protected set() { super.set(); for (const g of [this.cannon, this.nest]) if (g) g.z = GUN_AT - (this.nest ? 2 : 0); for (const f of this.foes) if (f.kind === 'gunner') f.z = f.tz = GUN_AT - 1.4; }
  private get big() { return this.cannon ?? this.nest; }
  /** hits it must have taken before you can go on from here */ protected get asked() { return Math.max(0, Math.min(this.stand + 1, (this.big?.max ?? 0) - 1)); }
  protected get passed() { const b = this.big; return !b || b.max - b.hp >= this.asked; }
  /** has this barricade still to strike it? */ get owed() { return !this.running && !this.ready && !this.passed; }
  protected lure() { this.falls = [[0.8, 1], [1.7, -1], [2.7, 1]]; if (this.cannon) this.cannon.t = RUN.dur + 3.5; if (this.nest) { this.nest.state = 'open'; this.nest.t = RUN.dur + 1.5; this.nest.got = 9; } }
  protected arrive() { super.arrive(); /* the watch is wound: a shell is on its way */ this.watch = 1; /* whoever got past you is behind you now */ this.broke = 0; if (this.nest) this.nest.got = 0; }
  protected shift(d: number) { super.shift(d); for (const g of [this.cannon, this.nest]) if (g) g.z -= d; }
  step(dt: number) { super.step(dt); const b = this.big;
    if (this.running && this.cannon) while (this.falls.length && this.runT >= this.falls[0][0]) { const s = this.falls.shift()![1]; this.ev.push({ k: 'cannonfire', x: this.cannon.x, z: this.cannon.z - 2 }); this.blast(s * 4.4, 9.5, 0, false); }
    /* the way is open while they load: no warning to stay down and to go in one breath */ if (this.ready && this.nest) { this.nest.state = 'open'; this.nest.t = 2; this.nest.got = 9; }
    /* it cannot be broken from afar: only from the last barricade */ if (b && this.stand < STANDS.length - 1 && !this.over) b.hp = Math.max(b.hp, b.max - this.asked); }
}

/** Day 5: they drag four people away by name, and you go after them. Every run brings you 20 metres closer to whoever still holds one of yours */
export class Hunt extends Advance {
  private overAt = -9; protected breach(f: Foe) { const was = this.broke; super.breach(f); this.overAt = counted(this, was, this.overAt, 0.5); }
  protected get road() { return QUAY; } protected get haste() { return PACE; }
  locked(_i: number) { return this.running; }
  protected lure() { /* they are why you run already */ }
  protected settled() { return this.saved + this.taken >= 4; }
  /** whoever you run down lets go */ private overtake(z: number) { for (const f of this.foes) if (f.kind === 'taker' && f.state !== 'dead' && f.z < z) this.kill(f, 'shot'); }
  step(dt: number) { super.step(dt); if (this.running) this.overtake(2.5); }
  protected arrive() { this.overtake(6.5); super.arrive(); }
}
