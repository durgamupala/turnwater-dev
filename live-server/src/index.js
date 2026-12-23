import { DurableObject } from 'cloudflare:workers';
import { AGAIN, BURST, DEAD, FULL, MAX_PHONES, MAX_TEXT, NOISY, ON_THE_WAY, PATIENCE, PER_SECOND, STUCK } from './limits.js';

/* One street is one room. A phone says what it has to say, and everybody else in that street hears it. That is all.
   The game decides what is true (game/src/next/livefight.ts); here nothing is read, kept or written down.

   GET /s/<street>?k=<secret of this visit>   opens the line (WebSocket)
   from the server:  "=<you> <other> <other>"  who you are and who is here
                     "+<id>"  somebody came     "-<id>"  somebody went
                     "<id> <n>\n<message>"      what somebody said; <n> letters of yours have arrived here so far
   from the phone:   "<n>{...}"  what it has to say, at most MAX_TEXT long; <n> letters of the others have arrived there so far
                     "<n>"       only that, when much has arrived since it last spoke
                     "p"         is the line alive? The answer is "p"
   Every message holds everything its sender has to say, so a newer one replaces an older one that is still waiting. */
const STREET = /^\/s\/(f-[a-z0-9]{1,12})$/, SECRET = /^[a-z0-9]{16,40}$/;

const allowed = (origin, env) => (env.ALLOWED_ORIGINS ?? '').split(',').map((s) => s.trim()).filter(Boolean).includes(origin);

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (url.pathname === '/') return new Response('Turnwater live 1\n', { headers: { 'Cache-Control': 'no-store' } });
    const street = STREET.exec(url.pathname)?.[1];
    if (!street) return new Response('Not found', { status: 404 });
    if (req.headers.get('Upgrade')?.toLowerCase() !== 'websocket') return new Response('This address is for the game', { status: 426 });
    if (!allowed(req.headers.get('Origin') ?? '', env)) return new Response('Only from the game', { status: 403 });
    if (!SECRET.test(url.searchParams.get('k') ?? '')) return new Response('Bad request', { status: 400 });
    if (env.OPENS && !(await env.OPENS.limit({ key: req.headers.get('CF-Connecting-IP') ?? 'none' })).success) return new Response('Too many', { status: 429 });
    return env.STREET.getByName(street).fetch(req);
  },
};

/** the same visit gets the same name when its line breaks and comes back; nobody else can take it, as only the phone knows the secret */
async function nameOf(secret) {
  const b = new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(secret)));
  return Array.from(b.subarray(0, 10), (v) => (v % 36).toString(36)).join('');
}

export class Street extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    /** each line: how much it may still say, and what is on its way to it. Gone after a sleep, and then everybody starts afresh */
    this.lines = new Map();
    this.swept = 0;
    ctx.setWebSocketAutoResponse(new WebSocketRequestResponsePair('p', 'p'));
  }

  /** everybody with a living line, but not this one */
  others(not) { return this.ctx.getWebSockets().filter((w) => w !== not && w.readyState === WebSocket.OPEN && !w.deserializeAttachment()?.gone); }
  tell(list, text) { for (const w of list) try { w.send(text); } catch { /* his line broke just now; its close follows */ } }
  /** phones that vanished make room, and nobody goes on talking to them */
  sweep() {
    const now = Date.now(); if (now - this.swept < 10000) return; this.swept = now;
    for (const w of this.others(null)) if (now - Math.max(this.line(w).heard, this.ctx.getWebSocketAutoResponseTimestamp(w)?.getTime() ?? 0) > DEAD) { const { id } = w.deserializeAttachment(); this.shut(w, 1001, 'silent'); this.gone(w, id); }
  }
  line(w) { let l = this.lines.get(w); if (!l) this.lines.set(w, l = { n: BURST, t: Date.now(), bad: 0, heard: Date.now(), came: 0, sent: 0, got: 0, at: 0, wait: new Map() }); return l; }
  /** hand on what waits, as far as his line can take it */
  pass(w) {
    const l = this.line(w), now = Date.now();
    for (const [from, text] of l.wait) {
      if (l.sent - l.got > ON_THE_WAY && now - l.at < STUCK) return;
      l.wait.delete(from); l.at = now; l.sent += text.length; this.tell([w], `${from} ${l.came}\n${text}`);
    }
  }
  /** closed by us: nobody hears from it again, also if its close takes long to arrive */
  shut(w, code, why) { const a = w.deserializeAttachment(); w.serializeAttachment({ ...a, gone: true }); this.lines.delete(w); try { w.close(code, why); } catch { /* already closed */ } }

  async fetch(req) {
    const id = await nameOf(new URL(req.url).searchParams.get('k')), { 0: client, 1: mine } = new WebSocketPair();
    this.sweep();
    let here = this.others(null);
    const before = here.filter((w) => w.deserializeAttachment()?.id === id);
    for (const w of before) this.shut(w, AGAIN, 'came back');
    here = here.filter((w) => !before.includes(w));
    if (here.length >= MAX_PHONES) { mine.accept(); mine.close(FULL, 'full'); return new Response(null, { status: 101, webSocket: client }); }
    this.ctx.acceptWebSocket(mine);
    mine.serializeAttachment({ id });
    mine.send('=' + [id, ...here.map((w) => w.deserializeAttachment().id)].join(' '));
    if (!before.length) this.tell(here, '+' + id);
    return new Response(null, { status: 101, webSocket: client });
  }

  webSocketMessage(w, text) {
    const a = w.deserializeAttachment();
    if (!a || a.gone) return;
    const now = Date.now(), b = this.line(w);
    b.n = Math.min(BURST, b.n + ((now - b.t) / 1000) * PER_SECOND); b.t = b.heard = now;
    this.sweep();
    /* too much, too long or not from the game: not passed on, and after a while the line is closed */
    const cut = typeof text === 'string' && text.length <= MAX_TEXT ? /^[0-9]{1,12}(?=\{|$)/.exec(text)?.[0].length ?? -1 : -1;
    if (cut > 0) { /* counted also when it is not passed on, or the two ends would disagree for good */ b.came += text.length; b.got = Math.max(b.got, Number(text.slice(0, cut))); if (b.got > b.sent) b.sent = b.got; /* we slept and forgot */ }
    if (b.n < 1 || cut < 1) {
      if (++b.bad > PATIENCE) { this.shut(w, NOISY, 'too much'); this.gone(w, a.id); }
      return;
    }
    b.n--;
    const said = text.slice(cut);
    this.pass(w); if (!said) return;
    for (const o of this.others(w)) { this.line(o).wait.set(a.id, said); /* a newer word keeps the place of the older one in the queue: whoever talks most must not wait longest */ this.pass(o); }
  }

  gone(w, id) { for (const o of this.others(w)) { this.line(o).wait.delete(id); this.tell([o], '-' + id); } }
  webSocketClose(w) { this.went(w); }
  webSocketError(w) { this.went(w); }
  went(w) {
    const a = w.deserializeAttachment();
    this.lines.delete(w);
    if (!a || a.gone) return;
    this.shut(w, 1000, 'bye');
    this.gone(w, a.id);
  }
}
