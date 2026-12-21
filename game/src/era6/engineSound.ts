import { audio } from '../audio/audio';

// The prototype's engine, synthesised (no recorded jet in the audio set, and this engine never existed): a filtered
// noise roar (intake and exhaust) under a soft turbine whine whose pitch follows the spool. It plays on the world bus,
// so Hold muffles it with everything else. Starts on the first gesture (iOS rule), silent before.
export class EngineSound {
  private ctx: AudioContext | null = null; private g!: GainNode; private bp!: BiquadFilterNode; private lp!: BiquadFilterNode; private whine!: OscillatorNode; private wg!: GainNode;
  private tryStart() {
    if (this.ctx || !audio.ready || !audio.ctx) return; const c = audio.ctx; this.ctx = c;
    const n = c.sampleRate * 2, buf = c.createBuffer(1, n, c.sampleRate), d = buf.getChannelData(0); let b = 0;
    for (let i = 0; i < n; i++) { const w = Math.random() * 2 - 1; b = (b + 0.02 * w) / 1.02; d[i] = b * 3.5 + w * 0.12; }   // brown-ish noise with a little hiss
    const src = c.createBufferSource(); src.buffer = buf; src.loop = true;
    this.bp = c.createBiquadFilter(); this.bp.type = 'bandpass'; this.bp.Q.value = 0.7; this.bp.frequency.value = 500;
    this.lp = c.createBiquadFilter(); this.lp.type = 'lowpass'; this.lp.frequency.value = 2200;
    this.g = c.createGain(); this.g.gain.value = 0;
    src.connect(this.bp).connect(this.lp).connect(this.g).connect(audio.out('world'));
    this.whine = c.createOscillator(); this.whine.type = 'triangle'; this.whine.frequency.value = 900; this.wg = c.createGain(); this.wg.gain.value = 0;
    this.whine.connect(this.wg).connect(this.lp);
    src.start(); this.whine.start();
  }
  /** spool 0..1 (cruise ~0.55, boost 1), level 0..1 (0 = silent) */
  update(spool: number, level: number) {
    this.tryStart(); if (!this.ctx) return; const t = this.ctx.currentTime;
    this.bp.frequency.setTargetAtTime(260 + spool * 700, t, 0.15); this.lp.frequency.setTargetAtTime(1400 + spool * 2600, t, 0.15);
    this.whine.frequency.setTargetAtTime(700 + spool * 1100, t, 0.2); this.wg.gain.setTargetAtTime(0.012 + spool * 0.02, t, 0.2);
    this.g.gain.setTargetAtTime(level * (0.22 + spool * 0.28), t, 0.12);
  }
  stop() { if (this.ctx) this.g.gain.setTargetAtTime(0, this.ctx.currentTime, 0.4); }
}
