import { audio } from '../audio/audio';

// Launch sound, synthesised (no rocket recording in the library): a deep brown-noise roar, a ragged crackle on top
// (the "tearing paper" of a big engine heard from far off) and countdown pips. Light is instant, sound is not: the
// roar reaches the blockhouse ~0.9 s after the flame (300 m at 343 m/s). Runs on the world bus, so Hold muffles it.
export class LaunchSound {
  private roar: GainNode | null = null; private crack: GainNode | null = null; private lp: BiquadFilterNode | null = null; private built = false;
  private build() {
    const c = audio.ctx; if (!c || !audio.ready || this.built) return !!this.roar; this.built = true;
    const n = c.sampleRate * 4, mk = (f: (i: number, last: number) => number) => { const b = c.createBuffer(2, n, c.sampleRate); for (let ch = 0; ch < 2; ch++) { const d = b.getChannelData(ch); let last = 0; for (let i = 0; i < n; i++) { last = f(i, last); d[i] = last; } } return b; };
    const brown = mk((_i, l) => Math.max(-1, Math.min(1, (l + (Math.random() * 2 - 1) * 0.04) * 0.995)) );
    let burst = 0; const crackle = mk(() => { if (Math.random() < 0.0016) burst = 0.6 + Math.random() * 0.4; burst *= 0.993; return (Math.random() * 2 - 1) * burst; });
    const src = (b: AudioBuffer) => { const s = c.createBufferSource(); s.buffer = b; s.loop = true; s.start(); return s; };
    this.lp = c.createBiquadFilter(); this.lp.type = 'lowpass'; this.lp.frequency.value = 420; this.lp.Q.value = 0.3;
    this.roar = c.createGain(); this.roar.gain.value = 0; src(brown).connect(this.lp).connect(this.roar).connect(audio.out('world'));
    const hp = c.createBiquadFilter(); hp.type = 'bandpass'; hp.frequency.value = 1400; hp.Q.value = 0.5;
    this.crack = c.createGain(); this.crack.gain.value = 0; src(crackle).connect(hp).connect(this.crack).connect(audio.out('world'));
    return true;
  }
  /** level 0..1 of the roar heard now (call every frame; delay applied by the caller's timeline), bright 0..1 = how close / open */
  set(level: number, bright: number) {
    if (!this.build() || !this.roar || !audio.ctx) return; const t = audio.ctx.currentTime;
    this.roar.gain.setTargetAtTime(level * 2.6, t, 0.12); this.crack!.gain.setTargetAtTime(level * (0.6 + 1.6 * bright), t, 0.08);
    this.lp!.frequency.setTargetAtTime(260 + 900 * bright, t, 0.2);
  }
  pip(high = false) {
    const c = audio.ctx; if (!c || !audio.ready) return; const o = c.createOscillator(), g = c.createGain(); o.type = 'sine'; o.frequency.value = high ? 1320 : 880;
    const t = c.currentTime; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.16, t + 0.01); g.gain.exponentialRampToValueAtTime(0.0001, t + (high ? 0.5 : 0.16));
    o.connect(g).connect(audio.out('power')); o.start(t); o.stop(t + 0.6);
  }
  stop() { this.set(0, 0); }
}
