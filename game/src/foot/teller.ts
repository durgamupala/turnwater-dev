import { onLang, slug } from '../ui/lang';
import { settings } from '../ui/settings';
import { floor, VoiceBank } from './voicebank';
/* The teller reads what the mission line says (mission.ts), for whoever would rather listen than read. The story pages before the game are read by
   the short script in foot.html, with the same voice. He is nobody in the street: no place, no face. He comes last: he waits until the people have
   said what they had to say and no shot falls, and what is old by then he leaves out. "Spoken instructions" in the settings turns him off. */
export class Teller {
  audio: () => AudioContext | null = () => null; muted: () => boolean = () => false; /** somebody is about to speak */ others: () => boolean = () => false;
  private bank = new VoiceBank('teller'); private next: { en: string; wait: number; until: number } | null = null; private now: { id: string; src: AudioBufferSourceNode; vol: GainNode } | null = null; private told = new Map<string, number>();
  constructor(private lines: string[]) { onLang(() => this.hush()); }
  private get on() { return settings().spoken && !this.muted() && settings().master * settings().effects > 0; }
  /** wants this read. Each line is read twice at most: after that he knows it */
  tell(en: string) { if (!this.lines.includes(en) || (this.told.get(en) ?? 0) > 1) return; this.next = { en, wait: 1.6, until: 14 }; }
  hush() { this.next = null; try { this.now?.src.stop(); } catch { /* it had ended */ } this.now = null; floor.leave(this); }
  /** `held`: a film, a talk, the dark or shots have the floor */
  update(dt: number, held: boolean) {
    const ac = this.audio(); if (!ac || !this.on) { if (this.now) this.hush(); this.next = null; return; } void this.bank.fetch(this.lines.map(slug));
    if (this.now) this.now.vol.gain.value = 0.85 * Math.min(1, settings().voices / 0.9);
    const n = this.next; if (!n || this.now) return; n.wait -= dt; n.until -= dt; if (n.until < 0) { this.next = null; return; }
    if (n.wait > 0 || held || ac.state !== 'running' || this.others() || floor.who || floor.quiet < 0.7) return;
    const id = slug(n.en), b = this.bank.get(ac, id); if (b === undefined) return; this.next = null; if (!b) return;
    const src = ac.createBufferSource(), vol = ac.createGain(); src.buffer = b; vol.gain.value = 0.85 * Math.min(1, settings().voices / 0.9); src.connect(vol).connect(ac.destination); const me = this.now = { id, src, vol }; floor.take(this, `Teller: ${n.en} [voice]`); this.told.set(n.en, (this.told.get(n.en) ?? 0) + 1);
    src.onended = () => { if (this.now !== me) return; this.now = null; this.bank.drop(id); floor.leave(this); }; src.start();
  }
}
