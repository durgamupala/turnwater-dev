import { onLang, sound } from '../ui/lang';
/* Voices lie in memory as the small files they came in. A line is unpacked when somebody is about to say it and let go when it is said:
   all lines unpacked would be 30 MB, more than the page has left. */
export class VoiceBank {
  private files = new Map<string, ArrayBuffer>(); private open = new Map<string, AudioBuffer | null | 'soon'>(); private ids: readonly string[] | null = null; private turn = 0;
  constructor(private who: string) { onLang(() => { const ids = this.ids; this.files.clear(); this.open.clear(); this.turn++; this.ids = null; if (ids) void this.fetch(ids); }); }
  /** all of somebody's lines, before they are needed */
  async fetch(ids: readonly string[]) { if (this.ids) return; this.ids = ids; const turn = this.turn; for (const id of ids) try { const b = await sound(`${this.who}_${id}`); if (turn !== this.turn) return; this.files.set(id, b); } catch { /* then it is shown as words */ } }
  /** the line's sound; undefined: a moment still; null: there is none */
  get(ac: AudioContext, id: string): AudioBuffer | null | undefined {
    const o = this.open.get(id); if (o === 'soon') return undefined; if (o !== undefined) return o; const f = this.files.get(id); if (!f) return null;
    this.open.set(id, 'soon'); void ac.decodeAudioData(f.slice(0)).then((b) => { if (this.open.get(id) === 'soon') this.open.set(id, b); }, () => { this.open.set(id, null); }); return undefined;
  }
  drop(id: string) { this.open.delete(id); }
}
/** One speaks at a time, in the whole street. Whoever has something to say waits until the other is done, and a breath longer. */
export const floor = {
  who: null as object | null, quiet: 0, tick(dt: number) { if (!this.who) this.quiet += dt; },
  free(me: object) { return !this.who || this.who === me; }, take(me: object, what = '') { this.who = me; this.quiet = 0; this.heard.push([what, Math.round(performance.now()) / 1000]); if (this.heard.length > 90) this.heard.shift(); }, /** what was said, and when (for the tests) */ heard: [] as [string, number][], leave(me: object) { if (this.who === me) { this.who = null; this.quiet = 0; } },
};
