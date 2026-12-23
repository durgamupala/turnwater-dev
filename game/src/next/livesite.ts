import type { Link, Msg } from './livefight';
import { clean, type Found, type Meeting } from './livelink';

/* Meeting on our own site: no sign-in. Your street has its own address, page#f-xxxxxxxxxx/Sam ; whoever opens it stands beside you.
   The words travel through the small server in live-server/ (its comments say what is sent). It is told only while somebody else is in the street, so playing alone costs nothing. */
const ON_THE_WAY = 6000, FULL = 4003, NOISY = 4008, STREET = /^f-[a-z0-9]{1,12}$/;
const letters = (n: number) => { let s = ''; while (s.length < n) for (const b of crypto.getRandomValues(new Uint8Array(n))) if (b < 252 && s.length < n) s += (b % 36).toString(36); return s; };
const keep = (k: string, v?: string) => { try { if (v !== undefined) localStorage.setItem(k, v); return localStorage.getItem(k) ?? ''; } catch { return ''; /* private window */ } };

/** one line to one street, which mends itself */
export class Line implements Link {
  /** no more room in this street */ full = false; private ws: WebSocket | null = null; private open = false; private id = ''; private here = new Set<string>(); private got = new Map<string, { id: string; msg: unknown }>(); private list: { id: string; msg: unknown }[] | null = null;
  private next: Msg | null = null; private later = 0; /** letters: sent, of those arrived at the server, and received here */ private sent = 0; private there = 0; private came = 0; private at = 0; private heard = 0; private asked = 0; private tries = 0; private again = 0; private shut = false; private secret = letters(24); private beat: number; private late: number;
  constructor(private api: string, readonly street: string) { this.beat = window.setInterval(() => this.check(), 500); this.late = window.setTimeout(() => { /* no server for now: the street opens on this phone, and friends are found when the line comes up */ this.id ||= 'me'; }, 3000); document.addEventListener('visibilitychange', this.woke); addEventListener('online', this.woke); addEventListener('pageshow', this.woke); this.dial(); }
  me() { return this.id; } /** has the server said who is here? */ get known() { return this.id !== '' && this.id !== 'me'; } get alone() { return !this.here.size; }
  connected() { return this.open && performance.now() - this.heard < (this.here.size ? 6000 : 45000); }
  peers() { return this.list ??= [...this.got.values()]; }
  send(m: Msg) { if (!this.open || !this.here.size) { this.next = null; return; } this.next = m; this.flush(); }
  close() { if (this.shut) return; this.shut = true; clearInterval(this.beat); clearTimeout(this.late); clearTimeout(this.again); document.removeEventListener('visibilitychange', this.woke); removeEventListener('online', this.woke); removeEventListener('pageshow', this.woke); /* the last word may still be on its way */ setTimeout(() => this.drop(), 150); }
  /** a message holds everything, so on a slow line only the newest one waits, never a queue. What is on its way counts too: the phone itself also keeps a queue that a page can't see */
  private flush() { if (!this.next || !this.open || !this.ws) return; const now = performance.now(); if (this.ws.bufferedAmount > 0 || (this.sent - this.there > ON_THE_WAY && now - this.at < 1000)) { if (!this.later) this.later = window.setTimeout(() => { this.later = 0; this.flush(); }, 25); return; } this.at = now; this.put(JSON.stringify(this.next)); this.next = null; }
  private told = 0; private toldAt = 0; private put(m: string) { const s = this.came + m; this.told = this.came; this.toldAt = performance.now(); this.sent += s.length; this.ws!.send(s); }
  private drop() { const w = this.ws; this.ws = null; this.open = false; if (w) { w.onopen = w.onmessage = w.onclose = w.onerror = null; try { w.close(); } catch { /* never opened */ } } }
  private dial() {
    if (this.shut || document.hidden) return; /* asleep: woke() dials */ clearTimeout(this.again); this.drop(); this.heard = performance.now(); this.asked = this.sent = this.there = this.came = this.told = 0;
    let w: WebSocket; try { w = new WebSocket(`${this.api}/s/${this.street}?k=${this.secret}`); } catch { this.redial(); return; } this.ws = w; w.onmessage = (e) => { if (typeof e.data === 'string') this.read(e.data); };
    w.onclose = (e) => { this.drop(); if (e.code === FULL) { this.full = true; return; } this.redial(e.code === NOISY ? 10000 : 0); }; }
  private redial(least = 0) { if (this.shut || this.full) return; const wait = Math.max(least, Math.min(8000, 250 * 2 ** this.tries++) * (0.7 + Math.random() * 0.6)); clearTimeout(this.again); this.again = window.setTimeout(() => this.dial(), wait); }
  /** back from sleep, or the network is back: do not wait for the clock */ private woke = () => { if (this.shut || this.full || document.hidden) return; if (!this.open) { this.tries = 0; this.dial(); } else this.ask(); };
  private ask() { if (this.asked || !this.ws) return; this.asked = performance.now(); this.ws.send('p'); }
  private check() { const now = performance.now(); if (!this.ws) return; if (!this.open) { if (now - this.heard > 7000) { this.drop(); this.redial(); } return; } if (this.asked) { if (now - this.asked > 4000) { /* it looks open, but nothing comes back */ this.dial(); } } else if (now - this.heard > (this.here.size ? 2200 : 25000)) this.ask(); }
  private read(s: string) {
    this.heard = performance.now(); this.asked = 0; if (s === 'p' || s.length > 6000) return; const k = s[0], id = s.slice(1);
    if (k === '=') { const [me, ...others] = id.split(' '); clearTimeout(this.late); this.id = me; this.here = new Set(others); for (const o of this.got.keys()) if (!this.here.has(o)) this.got.delete(o); this.list = null; this.open = true; this.tries = 0; return; }
    if (k === '+') { this.here.add(id); return; } if (k === '-') { this.here.delete(id); this.got.delete(id); this.list = null; return; }
    const i = s.indexOf('\n'); if (i < 1) return; const [from, n] = s.slice(0, i).split(' '); this.came += s.length - i - 1; const there = Number(n) || 0; if (there < this.there) this.sent = there; /* the server slept while we were alone, and counts from the start again */ this.there = there; if (this.came > this.told + 2500 && this.heard - this.toldAt > 60 && this.ws?.bufferedAmount === 0) this.put(''); /* say at once what arrived: the server holds the next words back until it knows */ if (!this.here.has(from)) return; try { this.got.set(from, { id: from, msg: JSON.parse(s.slice(i + 1)) }); this.list = null; } catch { /* rubbish */ } }
}

/** on our own site: the street in the address, or a new one */
export function meetOnSite(api: string): Meeting {
  const read = () => { const [f, n] = location.hash.slice(1).split('/'); let nm = ''; try { nm = clean(decodeURIComponent(n ?? '')); } catch { /* a cut link */ } return STREET.test(f) ? { fight: f, n: 1, nm } : null; };
  /** the street in a link that he has not entered yet */ let asked = read(), last = ''; try { /* this page again: his own street, no friend's */ last = sessionStorage.getItem('live.street') ?? ''; } catch { /* private window */ } if (asked?.fight === last) asked = null; else if (asked) last = '';
  addEventListener('hashchange', () => { const r = read(); if (r && r.fight !== last) asked = r; });
  return { name: keep('live.name'), ready: true, site: true, open: () => asked, tell() { /* nobody looks for streets here */ }, coming: () => false,
    call(nm: string) { this.name = clean(nm) || 'Friend'; keep('live.name', this.name); },
    address(fight: string) { return location.href.split('#')[0] + '#' + fight + (this.name ? '/' + encodeURIComponent(this.name) : ''); },
    async enter(want?: string): Promise<Found> {
      for (let fight = want === 'new' ? '' : want ?? (asked?.fight || last); ; fight = '') { fight ||= 'f-' + letters(10); asked = null; last = fight; try { sessionStorage.setItem('live.street', fight); } catch { /* private window */ } history.replaceState(null, '', location.pathname + location.search + '#' + fight);
        const line = new Line(api, fight); while (!line.me() && !line.full) await new Promise((r) => setTimeout(r, 30)); if (line.full) { line.close(); continue; } return { fight, link: line, mine: !line.known || line.alone, leave: () => line.close() }; } } };
}
