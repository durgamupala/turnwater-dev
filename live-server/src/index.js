import { DurableObject } from 'cloudflare:workers';
import { AGAIN, BURST, FULL, MAX_PHONES, MAX_TEXT, NOISY, PATIENCE, PER_SECOND } from './limits.js';

/* One street is one room. A phone says what it has to say, and everybody else in that street hears it. That is all.
   The game decides what is true (game/src/next/livefight.ts); here nothing is read, kept or written down.

   GET /s/<street>?k=<secret of this visit>   opens the line (WebSocket)
   from the server:  "=<you> <other> <other>"  who you are and who is here
                     "+<id>"  somebody came     "-<id>"  somebody went
                     "<id>\n<message>"          what somebody said
   from the phone:   any text that begins with "{", at most MAX_TEXT long. "p" is answered with "p" (is the line alive?) */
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
    /** how much each line may still say; gone after a sleep, and then everybody starts full again */
    this.left = new Map();
    ctx.setWebSocketAutoResponse(new WebSocketRequestResponsePair('p', 'p'));
  }

  /** everybody with a living line, but not this one */
  others(not) { return this.ctx.getWebSockets().filter((w) => w !== not && w.readyState === WebSocket.OPEN && !w.deserializeAttachment()?.gone); }
  tell(list, text) { for (const w of list) try { w.send(text); } catch { /* his line broke just now; its close follows */ } }
  /** closed by us: nobody hears from it again, also if its close takes long to arrive */
  shut(w, code, why) { const a = w.deserializeAttachment(); w.serializeAttachment({ ...a, gone: true }); this.left.delete(w); try { w.close(code, why); } catch { /* already closed */ } }

  async fetch(req) {
    const id = await nameOf(new URL(req.url).searchParams.get('k')), { 0: client, 1: mine } = new WebSocketPair();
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
    const now = Date.now(), b = this.left.get(w) ?? { n: BURST, t: now, bad: 0 };
    b.n = Math.min(BURST, b.n + ((now - b.t) / 1000) * PER_SECOND); b.t = now;
    this.left.set(w, b);
    /* too much, too long or not from the game: not passed on, and after a while the line is closed */
    if (b.n < 1 || typeof text !== 'string' || text.length > MAX_TEXT || text[0] !== '{') {
      if (++b.bad > PATIENCE) { this.shut(w, NOISY, 'too much'); this.tell(this.others(w), '-' + a.id); }
      return;
    }
    b.n--;
    this.tell(this.others(w), a.id + '\n' + text);
  }

  webSocketClose(w) { this.went(w); }
  webSocketError(w) { this.went(w); }
  went(w) {
    const a = w.deserializeAttachment();
    this.left.delete(w);
    if (!a || a.gone) return;
    this.shut(w, 1000, 'bye');
    this.tell(this.others(w), '-' + a.id);
  }
}
