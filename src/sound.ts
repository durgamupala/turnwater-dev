// All sound is made in the browser: a wind-and-birds bed for the valley, the rumble of the slide, impacts, and the
// sounds of time itself (the hush of Freeze, the reversed sweep of Rewind, the ring of a turned stone).
type Mood = 'none' | 'silence' | 'title' | 'calm' | 'tension' | 'action' | 'wonder';
const BPM: Record<Mood, number> = { none: 60, silence: 60, title: 66, calm: 76, tension: 84, action: 132, wonder: 70 };
// D minor: i - VI - VII - V (Dm, Bb, C, A), semitones above D3
const PROG = [[0, 3, 7], [-4, 0, 3], [-2, 2, 5], [-5, -1, 2]];
export class Sound {
  ctx?: AudioContext; private noise?: AudioBuffer; private bed?: GainNode; private rum?: GainNode; private rumF?: BiquadFilterNode;
  private hush?: GainNode; private master?: GainNode;
  start() {
    if (this.ctx) return;
    const C = (window as any).AudioContext || (window as any).webkitAudioContext; if (!C) return;
    const ctx = this.ctx = new C() as AudioContext;
    const len = ctx.sampleRate * 3, buf = ctx.createBuffer(1, len, ctx.sampleRate), d = buf.getChannelData(0);
    let b = 0; for (let i = 0; i < len; i++) { b = 0.97 * b + 0.25 * (Math.random() * 2 - 1); d[i] = b; } this.noise = buf;
    this.master = ctx.createGain(); this.master.gain.value = 0.9;
    this.hush = ctx.createBiquadFilter() as unknown as GainNode; // replaced below: a lowpass that closes on Freeze
    const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 18000; this.hush = lp as unknown as GainNode;
    lp.connect(this.master).connect(ctx.destination);
    // wind bed
    const w = ctx.createBufferSource(); w.buffer = buf; w.loop = true; w.playbackRate.value = 0.6;
    const wf = ctx.createBiquadFilter(); wf.type = 'bandpass'; wf.frequency.value = 500; wf.Q.value = 0.5;
    this.bed = ctx.createGain(); this.bed.gain.value = 0.05; w.connect(wf).connect(this.bed).connect(lp); w.start();
    // rumble of the slide
    const r = ctx.createBufferSource(); r.buffer = buf; r.loop = true; r.playbackRate.value = 0.35;
    this.rumF = ctx.createBiquadFilter(); this.rumF.type = 'lowpass'; this.rumF.frequency.value = 120;
    this.rum = ctx.createGain(); this.rum.gain.value = 0; r.connect(this.rumF).connect(this.rum).connect(lp); r.start();
    setInterval(() => this.bird(), 2600);
    if (this.next !== 'none') this.startMusic();
  }
  resume() { if (this.ctx && this.ctx.state !== 'running') this.ctx.resume().catch(() => {}); }
  private tone(freq: number, at: number, dur: number, gain: number, type: OscillatorType = 'sine', slide = 1) {
    if (!this.ctx || !this.hush) return; const t = this.ctx.currentTime + at;
    const o = this.ctx.createOscillator(); o.type = type; o.frequency.setValueAtTime(freq, t); if (slide !== 1) o.frequency.exponentialRampToValueAtTime(freq * slide, t + dur);
    const g = this.ctx.createGain(); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(gain, t + 0.02); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g).connect(this.hush as unknown as AudioNode); o.start(t); o.stop(t + dur + 0.05);
  }
  private burst(dur: number, freq: number, gain: number, type: BiquadFilterType = 'lowpass', slide = 1, rate = 1) {
    if (!this.ctx || !this.noise || !this.hush) return; const t = this.ctx.currentTime;
    const s = this.ctx.createBufferSource(); s.buffer = this.noise; s.playbackRate.value = rate;
    const f = this.ctx.createBiquadFilter(); f.type = type; f.frequency.setValueAtTime(freq, t); f.frequency.exponentialRampToValueAtTime(Math.max(20, freq * slide), t + dur);
    const g = this.ctx.createGain(); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(gain, t + 0.015); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    s.connect(f).connect(g).connect(this.hush as unknown as AudioNode); s.start(t, Math.random() * 2); s.stop(t + dur + 0.05);
  }

  // ---------- the score: made live in the browser, it follows the moment ----------
  // Moods cross-fade on the bar. One harmonic world for the chapter (D minor, Dorian lift), so every cue belongs together:
  // title/wonder = bells over open pads, calm = soft pads and a plucked figure, tension = drone, heartbeat, high strings,
  // action = driving toms and an ostinato. Freeze closes the same lowpass as everything else, so time stopping is heard.
  private mood: Mood = 'none'; private next: Mood = 'none'; private beat = 0; private nextT = 0; private mus?: GainNode; private timer?: number;
  music(m: Mood) { this.next = m; if (!this.ctx || this.timer) return; this.startMusic(); }
  private startMusic() {
    const ctx = this.ctx!; this.mus = ctx.createGain(); this.mus.gain.value = 0.55; this.mus.connect(this.hush as unknown as AudioNode);
    this.nextT = ctx.currentTime + 0.1;
    this.timer = window.setInterval(() => { while (this.nextT < ctx.currentTime + 0.25) { this.step(this.nextT); this.nextT += 60 / BPM[this.mood === 'none' ? this.next : this.mood] / 2; } }, 60);
  }
  private voice(freq: number, t: number, dur: number, gain: number, type: OscillatorType, cutoff: number, attack = 0.02, detune = 0) {
    const ctx = this.ctx!; const o = ctx.createOscillator(); o.type = type; o.frequency.value = freq; o.detune.value = detune;
    const f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = cutoff; f.Q.value = 0.7;
    const g = ctx.createGain(); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(gain, t + attack); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(f).connect(g).connect(this.mus!); o.start(t); o.stop(t + dur + 0.05);
  }
  private drum(t: number, f0: number, gain: number, dur = 0.35) {
    const ctx = this.ctx!; const o = ctx.createOscillator(); o.frequency.setValueAtTime(f0 * 2.2, t); o.frequency.exponentialRampToValueAtTime(f0, t + 0.08);
    const g = ctx.createGain(); g.gain.setValueAtTime(gain, t); g.gain.exponentialRampToValueAtTime(0.0001, t + dur); o.connect(g).connect(this.mus!); o.start(t); o.stop(t + dur + 0.05);
  }
  private step(t: number) {
    // a half-beat clock; moods change on the bar (8 half-beats)
    if (this.beat % 8 === 0 && this.next !== this.mood) { this.mood = this.next; }
    const b = this.beat++, m = this.mood, bar = Math.floor(b / 8), chord = PROG[bar % PROG.length], hz = (n: number) => 146.83 * Math.pow(2, n / 12);
    if (m === 'none' || m === 'silence') return;
    const pad = (g: number, cut: number) => { if (b % 8 === 0) for (const n of chord) { this.voice(hz(n), t, 60 / BPM[m] * 4.4, g, 'sawtooth', cut, 0.9, -7); this.voice(hz(n), t, 60 / BPM[m] * 4.4, g, 'sawtooth', cut, 0.9, 7); } };
    if (m === 'title' || m === 'wonder') {
      pad(0.018, 900);
      if (b % 2 === 0 && Math.random() < (m === 'wonder' ? 0.8 : 0.55)) { const n = chord[Math.floor(Math.random() * 3)] + 24 + (Math.random() < 0.3 ? 12 : 0); this.voice(hz(n), t, 2.4, 0.03, 'sine', 8000, 0.005); this.voice(hz(n) * 2.76, t, 0.8, 0.008, 'sine', 9000, 0.005); }
      if (b % 8 === 0) this.voice(hz(chord[0] - 12), t, 4, 0.05, 'triangle', 400, 0.6);
    } else if (m === 'calm') {
      pad(0.012, 700);
      const fig = [0, 2, 1, 2, 0, 2, 1, 3], n = chord[fig[b % 8] % 3] + (fig[b % 8] === 3 ? 12 : 12);
      if (Math.random() < 0.8) this.voice(hz(n), t, 0.9, 0.022, 'triangle', 2400, 0.004);
      if (b % 8 === 0) this.voice(hz(chord[0] - 12), t, 3.5, 0.04, 'sine', 300, 0.3);
    } else if (m === 'tension') {
      if (b % 8 === 0) { this.voice(hz(-12), t, 4.5, 0.06, 'sawtooth', 220, 1.2); this.voice(hz(-11), t, 4.5, 0.02, 'sawtooth', 260, 1.2); }
      if (b % 4 === 0) { this.drum(t, 48, 0.35, 0.25); this.drum(t + 0.18, 46, 0.22, 0.25); }   // heartbeat
      if (b % 2 === 1) this.voice(hz(chord[1] + 36), t, 0.3, 0.006, 'sawtooth', 5000, 0.01);       // high string tremolo
    } else if (m === 'action') {
      pad(0.01, 1400);
      const k = b % 8; if (k === 0 || k === 3 || k === 6) this.drum(t, 55, 0.55); if (k === 4) this.drum(t, 80, 0.35, 0.2);
      if (b % 2 === 0) this.burst2(t);
      const ost = [0, 12, 7, 12, 3, 12, 7, 10]; this.voice(hz(chord[0] + ost[k]), t, 0.22, 0.03, 'square', 1800, 0.003);
      if (k === 0) this.voice(hz(chord[0] - 24), t, 1.6, 0.08, 'sawtooth', 180, 0.02);
    }
  }
  private burst2(t: number) {
    const ctx = this.ctx!; if (!this.noise) return; const s = ctx.createBufferSource(); s.buffer = this.noise; const f = ctx.createBiquadFilter(); f.type = 'highpass'; f.frequency.value = 7000;
    const g = ctx.createGain(); g.gain.setValueAtTime(0.05, t); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.06); s.connect(f).connect(g).connect(this.mus!); s.start(t, Math.random() * 2); s.stop(t + 0.08);
  }
  bird() {
    if (!this.ctx || this.timeFrozen || Math.random() < 0.4) return;
    const base = 2200 + Math.random() * 1800, n = 2 + Math.floor(Math.random() * 4);
    for (let i = 0; i < n; i++) this.tone(base * (1 + (Math.random() - 0.5) * 0.2), i * 0.11, 0.09, 0.012, 'sine', 1.3);
  }
  timeFrozen = false;
  /** world: 1 running, 0 stopped; slide: rumble amount 0..1 */
  update(world: number, slide: number) {
    if (!this.ctx || !this.rum || !this.hush || !this.bed) return; const t = this.ctx.currentTime;
    (this.hush as unknown as BiquadFilterNode).frequency.setTargetAtTime(300 + 17000 * world * world, t, 0.08);
    this.rum.gain.setTargetAtTime(slide * 0.9 * (0.3 + 0.7 * world), t, 0.15);
    this.bed.gain.setTargetAtTime(0.05, t, 0.5);
    this.timeFrozen = world < 0.3;
  }
  crack() { this.burst(1.6, 2400, 0.5, 'lowpass', 0.05); this.burst(2.5, 200, 0.6, 'lowpass', 0.5, 0.5); }
  impact(k: number) { this.burst(0.5 + k * 0.4, 260, Math.min(0.6, 0.15 + k * 0.3), 'lowpass', 0.3, 0.6); }
  freeze() { this.tone(880, 0, 1.6, 0.05, 'sine', 0.5); this.tone(1320, 0.04, 1.4, 0.03, 'sine', 0.5); this.burst(0.6, 6000, 0.08, 'highpass', 0.2); }
  unfreeze() { this.tone(440, 0, 0.5, 0.04, 'sine', 2); this.burst(0.4, 300, 0.12, 'bandpass', 8); }
  rewind() { this.burst(1.6, 200, 0.3, 'bandpass', 12, 1.6); this.tone(330, 0, 1.6, 0.05, 'sawtooth', 0.5); }
  turn() { this.tone(660, 0, 0.7, 0.07); this.tone(990, 0.06, 0.9, 0.05); this.burst(0.3, 900, 0.1, 'bandpass', 3); }
  fail() { this.tone(196, 0, 1.4, 0.08, 'triangle', 0.7); }
  win() { [523.25, 659.25, 783.99, 1046.5].forEach((f, i) => this.tone(f, i * 0.14, 1.6, 0.07)); }
  arrive() { this.burst(1.8, 120, 0.4, 'lowpass', 6); this.tone(220, 0.1, 2.2, 0.06, 'triangle', 2); this.tone(330, 0.3, 2.2, 0.04, 'sine', 1.5); }
}
