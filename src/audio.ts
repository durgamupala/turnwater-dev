// All sound is made in the browser (no files to download): storm bed, swishes, thunder, catch and rescue chimes.
export class Audio {
  private ctx?: AudioContext;
  private storm?: GainNode;
  private stormFilter?: BiquadFilterNode;
  private noiseBuf?: AudioBuffer;
  private last = 0;
  private rumble?: GainNode; private pad?: GainNode; private padOsc: OscillatorNode[] = [];
  mute = false;

  start() {
    if (this.ctx) return;
    const C = (window as any).AudioContext || (window as any).webkitAudioContext;
    if (!C) return;
    const ctx = this.ctx = new C() as AudioContext;
    const len = ctx.sampleRate * 2, buf = ctx.createBuffer(1, len, ctx.sampleRate), d = buf.getChannelData(0);
    let b = 0; for (let i = 0; i < len; i++) { b = 0.985 * b + 0.15 * (Math.random() * 2 - 1); d[i] = b; }
    this.noiseBuf = buf;
    const src = ctx.createBufferSource(); src.buffer = buf; src.loop = true;
    const f = this.stormFilter = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 700;
    const g = this.storm = ctx.createGain(); g.gain.value = 0;
    src.connect(f).connect(g).connect(ctx.destination); src.start();
  }

  resume() { if (this.ctx && this.ctx.state !== 'running') this.ctx.resume().catch(() => {}); }

  update(level: number, flash: number) {
    if (!this.ctx || !this.storm || !this.stormFilter) return;
    const t = this.ctx.currentTime;
    this.storm.gain.setTargetAtTime(this.mute ? 0 : 0.32 * level + flash * 0.1, t, 0.4);
    this.stormFilter.frequency.setTargetAtTime(500 + 300 * Math.sin(t * 0.3) + flash * 600, t, 0.5);
  }

  private burst(dur: number, freq: number, gain: number, q = 1, type: BiquadFilterType = 'bandpass', slide = 1) {
    if (!this.ctx || !this.noiseBuf) return;
    const ctx = this.ctx, t = ctx.currentTime;
    const s = ctx.createBufferSource(); s.buffer = this.noiseBuf; s.playbackRate.value = 1.5;
    const f = ctx.createBiquadFilter(); f.type = type; f.frequency.setValueAtTime(freq, t); f.frequency.exponentialRampToValueAtTime(freq * slide, t + dur); f.Q.value = q;
    const g = ctx.createGain(); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(gain, t + 0.03); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    s.connect(f).connect(g).connect(ctx.destination); s.start(t, Math.random()); s.stop(t + dur + 0.05);
  }
  private tone(freq: number, at: number, dur: number, gain: number) {
    if (!this.ctx) return;
    const ctx = this.ctx, t = ctx.currentTime + at;
    const o = ctx.createOscillator(); o.type = 'sine'; o.frequency.value = freq;
    const g = ctx.createGain(); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(gain, t + 0.02); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g).connect(ctx.destination); o.start(t); o.stop(t + dur + 0.05);
  }

  swish(power: number) {
    if (!this.ctx) return;
    const now = this.ctx.currentTime; if (now - this.last < 0.07) return; this.last = now;
    this.burst(0.35, 500 + power * 900, 0.12 + power * 0.18, 1.2, 'bandpass', 2.2);
  }
  thunder(k: number) { this.burst(2.6, 180, 0.5 * k, 0.7, 'lowpass', 0.35); }
  catch() { this.burst(0.8, 900, 0.35, 0.8, 'lowpass', 0.4); this.tone(523.25, 0.05, 0.9, 0.12); this.tone(783.99, 0.18, 1.1, 0.1); }
  miss() { this.burst(1.0, 400, 0.4, 0.6, 'lowpass', 0.3); this.tone(196, 0, 0.6, 0.08); }
  stone() { [392, 466.16, 587.33].forEach((f, i) => this.tone(f, i * 0.22, 2.2, 0.06)); }
  freeze() { if (this.storm && this.ctx) this.storm.gain.setTargetAtTime(0.0, this.ctx.currentTime, 0.08); this.tone(110, 0, 2.6, 0.12); this.tone(164.81, 0.1, 2.6, 0.06); }
  reverse() { this.burst(2.6, 300, 0.45, 0.8, 'bandpass', 8); this.tone(220, 0, 2.6, 0.06); }
  /** Year 0 bed: a low rumble that follows the incoming surge, a slow pad that rises with danger, fire crackle. */
  year0() {
    if (!this.ctx || !this.noiseBuf || this.rumble) return;
    const ctx = this.ctx;
    const src = ctx.createBufferSource(); src.buffer = this.noiseBuf; src.loop = true; src.playbackRate.value = 0.5;
    const f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 160;
    this.rumble = ctx.createGain(); this.rumble.gain.value = 0; src.connect(f).connect(this.rumble).connect(ctx.destination); src.start();
    this.pad = ctx.createGain(); this.pad.gain.value = 0; const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 900;
    this.pad.connect(lp).connect(ctx.destination);
    for (const fr of [110, 164.81, 220.5, 261.63, 329.6]) { const o = ctx.createOscillator(); o.type = 'triangle'; o.frequency.value = fr; o.detune.value = (Math.random() - 0.5) * 12; o.connect(this.pad); o.start(); this.padOsc.push(o); }
  }
  year0Update(danger: number, calm: boolean) {
    if (!this.ctx || !this.rumble || !this.pad) return;
    const t = this.ctx.currentTime;
    this.rumble.gain.setTargetAtTime(this.mute ? 0 : danger * 0.55, t, 0.3);
    this.pad.gain.setTargetAtTime(this.mute ? 0 : 0.012 + danger * 0.03, t, 1.2);
    // the chord leans darker as the wave comes (the third drops)
    this.padOsc[3]?.frequency.setTargetAtTime(danger > 0.5 ? 246.94 : 261.63, t, 0.8);
    if (calm && Math.random() < 0.06) this.burst(0.05 + Math.random() * 0.06, 2500 + Math.random() * 2500, 0.02 + Math.random() * 0.03, 2, 'bandpass', 0.8);
  }
  rescue() { [523.25, 659.25, 783.99, 1046.5].forEach((f, i) => this.tone(f, i * 0.14, 1.4, 0.09)); }
}
