import { BUILD, type Link, type Msg } from './livefight';

/* How the phones hear each other. The fight only knows `Link`: "this is what I have to say now" and "this is what the others last said".
   In a claude.ai page that is the page's own room (free, signed-in people the page is shared with). On our own site it is the small relay in live-server/. */
type Peer = { peer: string; sameTab: boolean; presence: Record<string, unknown> };
interface Room { presence(p: Record<string, unknown>): Promise<void>; peers(): readonly Peer[]; connected(): boolean; leave?(): Promise<void> }
interface Lobby extends Room { join(name: string): Promise<Room> }
declare global { interface Window { claude?: { use(n: string): Promise<unknown> } } }

export interface Found { fight: string; link: Link; /** nobody was there: open the street at once */ mine: boolean; leave(): void }
export interface Meeting { /** a friend already in a street with room in it */ open(): { fight: string; n: number; nm: string } | null; /** go in: his street if there is one, else a new one */ /** 'new': a street of his own */ enter(fight?: string): Promise<Found>; tell(fight: string, n: number, /** the street I am about to go to */ to?: string): void; /** is the player in that street on his way to mine? */ coming(from: string, to: string): boolean; readonly ready: boolean; name: string; /** our own site: you say yourself how you are called, and a link brings friends */ site?: boolean; call?(name: string): void; address?(fight: string): string }
const word = () => 'f-' + Array.from(crypto.getRandomValues(new Uint8Array(5)), (b) => (b % 36).toString(36)).join('');
const quiet = (p: Promise<unknown> | undefined) => { p?.catch(() => { /* the next message holds everything again */ }); };
export const clean = (s: string) => s.replace(/[^\p{L}\p{N} .'-]/gu, '').trim().split(/\s+/)[0]?.slice(0, 12) ?? '';

/** nobody else: the street runs on this phone, and is ready the moment friends can be reached */
export class Alone implements Link { me() { return 'me'; } connected() { return true; } send() { /* nobody listens */ } peers() { return []; } }
class InRoom implements Link { constructor(private r: Room, private key: string) {} me() { return this.r.peers().find((p) => p.sameTab)?.peer ?? ''; } connected() { return this.r.connected(); } send(m: Msg) { quiet(this.r.presence({ [this.key]: m })); } peers() { const o: { id: string; msg: unknown }[] = []; for (const p of this.r.peers()) if (!p.sameTab && p.presence[this.key]) o.push({ id: p.peer, msg: p.presence[this.key] }); return o; } }

/** the page's own room; on our own site the server that the page was built with (VITE_LIVE_API=wss://...) */
export async function meetHere(): Promise<Meeting | null> {
  const c = window.claude; if (!c?.use) { const api = import.meta.env.VITE_LIVE_API as string | undefined; return api ? (await import('./livesite')).meetOnSite(api) : null; } const [room, user] = await Promise.all([c.use('room') as Promise<Lobby | null>, (c.use('user') as Promise<{ me(): Promise<{ name?: string }> } | null>).catch(() => null)]); if (!room) return null;
  const M = { name: '', get ready() { return room.connected(); },
    open() { let b: { fight: string; n: number; nm: string } | null = null; for (const p of room.peers()) { const l = p.presence.at as Record<string, unknown> | undefined; if (p.sameTab || !l || l.v !== BUILD || typeof l.fight !== 'string' || !/^f-[a-z0-9]{1,12}$/.test(l.fight) || typeof l.n !== 'number' || l.n < 1 || l.n > 3) continue; if (!b || l.n > b.n || (l.n === b.n && l.fight < b.fight)) b = { fight: l.fight, n: l.n, nm: typeof l.nm === 'string' ? clean(l.nm) : '' }; } return b; },
    async enter(want?: string) { const own = want === 'new'; const t = performance.now(); if (want === 'new') want = undefined; else if (!want) while (performance.now() - t < 2600 && !(room.connected() && room.peers().some((p) => p.sameTab) && performance.now() - t > 900)) { if (this.open()) break; await new Promise((r) => setTimeout(r, 60)); }
      const o = own ? undefined : want ?? this.open()?.fight, fight = o ?? word(); try { /* a hiccup is tried again; only a plain no means that there are no such rooms */ const r = await (async () => { for (let i = 0; ; i++) try { return await room.join(fight); } catch (e) { if (i >= 2 || (e as { code?: string })?.code === 'not_permitted') throw e; await new Promise((ok) => setTimeout(ok, 500)); } })(); return { fight, link: new InRoom(r, 'd'), mine: !o, leave: () => { setTimeout(() => quiet(r.leave?.()), 150); } }; } catch { /* no rooms within the room here: everybody meets in the one there is */ return { fight: 'f-all', link: new InRoom(room, 'd'), mine: false, leave: () => { quiet(room.presence({ d: null })); } }; } },
    tell(fight: string, n: number, to = '') { quiet(room.presence({ at: { v: BUILD, fight, n, nm: M.name, to } })); },
    coming(from: string, to: string) { return room.peers().some((p) => { const l = p.presence.at as Record<string, unknown> | undefined; return !p.sameTab && !!l && l.fight === from && l.to === to; }); } };
  if (user) user.me().then((u) => { M.name = clean(u.name ?? ''); }).catch(() => { /* nameless is fine */ }); return M; }
