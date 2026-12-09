// The Walker's three powers over time. The world runs on worldDt; the Walker always runs on real dt.
//  Freeze: the world stops (energy drains while held; refills while time runs). Frozen things can be turned.
//  Echo:   the world slows to a crawl and shows where everything is about to go.
//  Rewind: the world (and the Walker) run backwards through the last seconds. Scarce: a few turns per moment.
export interface Rewindable { save(): unknown; load(s: unknown): void }

export class TimeCtl {
  scale = 1;                 // world time scale right now
  freeze = 0;                // 0..1 visual amount
  echo = 0;
  rewind = 0;
  energy = 1;                // freeze energy
  turns = 3;                 // rewinds left in this moment
  mode: 'run' | 'freeze' | 'echo' | 'rewind' = 'run';
  private frames: unknown[][] = [];
  private acc = 0;
  private actors: Rewindable[] = [];
  readonly HZ = 20; readonly KEEP = 10; // seconds kept for rewind
  onEmpty?: () => void;

  track(a: Rewindable) { this.actors.push(a); }
  clearTrack() { this.actors = []; this.frames = []; }
  reset(turns = 3) { this.turns = turns; this.energy = 1; this.frames = []; this.mode = 'run'; }
  canRewind() { return this.turns > 0 && this.frames.length > this.HZ * 0.5; }

  setFreeze(on: boolean) {
    if (this.mode === 'rewind') return;
    if (on && this.energy > 0.05) this.mode = 'freeze'; else if (!on && this.mode === 'freeze') this.mode = 'run';
  }
  setEcho(on: boolean) { if (this.mode === 'rewind') return; if (on) this.mode = 'echo'; else if (this.mode === 'echo') this.mode = 'run'; }
  startRewind() { if (!this.canRewind() || this.mode === 'rewind') return false; this.turns--; this.mode = 'rewind'; return true; }
  stopRewind() { if (this.mode === 'rewind') this.mode = 'run'; }

  /** Returns the world dt for this frame (0 when frozen or rewinding). */
  step(dt: number) {
    const target = this.mode === 'freeze' ? 0 : this.mode === 'echo' ? 0.12 : this.mode === 'rewind' ? 0 : 1;
    this.scale += (target - this.scale) * Math.min(1, dt * (target < this.scale ? 10 : 4));
    if (this.mode === 'freeze') { this.energy -= dt / 7; if (this.energy <= 0) { this.energy = 0; this.mode = 'run'; this.onEmpty?.(); } }
    else this.energy = Math.min(1, this.energy + dt / 9);
    const k = Math.min(1, dt * 6);
    this.freeze += ((this.mode === 'freeze' ? 1 : 0) - this.freeze) * k;
    this.echo += ((this.mode === 'echo' ? 1 : 0) - this.echo) * k;
    this.rewind += ((this.mode === 'rewind' ? 1 : 0) - this.rewind) * k;
    if (this.mode === 'rewind') {
      // two recorded frames back per rendered frame at 60 fps: about 2.5x speed
      this.acc += dt * this.HZ * 2.5;
      while (this.acc >= 1) { this.acc -= 1; const f = this.frames.pop(); if (!f) { this.mode = 'run'; break; } this.actors.forEach((a, i) => a.load(f[i])); }
      return 0;
    }
    const w = dt * this.scale;
    if (w > 0) {
      this.acc += w * this.HZ;
      while (this.acc >= 1) { this.acc -= 1; this.frames.push(this.actors.map((a) => a.save())); if (this.frames.length > this.HZ * this.KEEP) this.frames.shift(); }
    }
    return w;
  }
}
