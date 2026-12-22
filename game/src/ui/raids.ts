// Echo Raids' front end: the raids screen (over the planet, views/timeline.ts), the card before a raid, the card after
// it, and the line on a won fight's end card that says which Echo it left behind.
import { overlay, close, esc } from './flow';
import * as D from '../fight/daily';
import { A, MAX_GUARDS, PTS, hpOf, style as styleOf, type Guard, type Life } from '../fight/echoes';
import * as X from '../fight/raids';
import { RAID_SECS, readResult, stakes } from '../fight/raidRules';
import * as N from '../net/raids';
import type { TimelineInfo } from './timeline';

const css = `
.gl{display:block;color:#c08bff}.gl.mine{color:#ffc56e}
.er h3{margin:0;font-size:15px;font-weight:700}
.er{position:fixed;inset:0;z-index:12;pointer-events:none;color:var(--ink);--pad:18px}
.er .top{position:absolute;left:calc(var(--sa-l) + var(--pad));right:calc(var(--sa-r) + var(--pad));top:calc(var(--sa-t) + 14px);display:flex;justify-content:space-between;align-items:center}
.er .top>*,.er .pan{pointer-events:auto}
.er .bk{display:grid;place-items:center;width:44px;height:44px;border-radius:50%;border:1px solid var(--line);background:var(--glass);color:var(--ink)}
.er .em{display:flex;align-items:center;gap:7px;height:44px;padding:0 16px;border-radius:999px;border:1px solid var(--line);background:var(--glass);font-size:15px;font-weight:750;color:#ffb45e;font-variant-numeric:tabular-nums}
.er .em::before,.er .cost::before,.fl .cost::before{content:"";width:9px;height:9px;border-radius:50%;background:radial-gradient(circle at 40% 35%,#ffe2a0,#ff8a2c 60%,#a83a0c);box-shadow:0 0 8px #ff8a2c}
.er .pan{position:absolute;left:0;right:0;bottom:0;max-height:76%;overflow-y:auto;touch-action:pan-y;scrollbar-width:none;padding:34px calc(var(--sa-r) + var(--pad)) calc(var(--sa-b) + 16px) calc(var(--sa-l) + var(--pad));background:linear-gradient(180deg,rgba(5,7,10,0),rgba(5,7,10,.88) 60px,rgba(5,7,10,.96))}
.er .pan{-webkit-mask:linear-gradient(180deg,transparent,#000 34px);mask:linear-gradient(180deg,transparent,#000 34px)}
.er .pan::-webkit-scrollbar{display:none}
.er .nm{font-size:clamp(28px,8vw,36px);line-height:1.1;font-weight:800;color:#fff6e4}
.er .wh{margin-top:6px;font-size:15px;line-height:1.4;color:#e3d9c6;text-wrap:pretty}
.er .wh.bad{color:#ffb39a}
.er .gs{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:14px}
.er .g{display:flex;flex-direction:column;align-items:center;min-width:0;padding:10px 6px 8px;border-radius:16px;border:1px solid rgba(255,200,120,.3);background:radial-gradient(circle at 50% 30%,rgba(214,150,80,.26),rgba(24,22,22,.82) 72%);text-align:center}
.er .g b{margin-top:4px;font-size:14px;font-weight:750;color:#fff6e4}.er .g small{font-size:12px;color:#cfc3ad;margin-top:1px}
.er .g.mt{justify-content:center;min-height:150px;border-style:dashed;border-color:rgba(255,255,255,.18);background:none;font-size:13px;line-height:1.35;color:var(--dim)}
.er .cost{display:flex;align-items:center;justify-content:center;gap:6px;width:100%;min-height:44px;margin-top:8px;border-radius:11px;border:1px solid var(--line);background:rgba(255,255,255,.07);color:var(--ink);font-size:13px;font-weight:700}
.er .cost[disabled]{opacity:.45}.er .cost.mx::before{display:none}
.er .go{display:flex;flex-direction:column;align-items:center;justify-content:center;width:100%;min-height:62px;margin-top:14px;border-radius:18px;border:0;text-decoration:none;color:#1b1307;background:linear-gradient(180deg,#f7dea6,#d9a95a);box-shadow:0 10px 30px rgba(217,169,90,.25)}
.er .go b{font-size:17px;font-weight:750}.er .go span{font-size:13px;font-weight:600;opacity:.75}
.er .go.sec{min-height:54px;margin-top:10px;color:var(--ink);background:var(--glass);border:1px solid var(--line);box-shadow:none}
.er .hd{display:flex;justify-content:space-between;align-items:baseline;margin-top:20px}.er .hd span{font-size:13px;font-weight:600;color:var(--dim)}
.er .ex{margin:2px 0 0;font-size:13px;line-height:1.4;color:#b9b09f}
.er .cs{display:flex;flex-direction:column;gap:7px;margin-top:9px}
.er .c{display:flex;align-items:center;gap:12px;min-height:56px;padding:6px 14px 6px 8px;border-radius:14px;border:1px solid rgba(255,255,255,.09);background:rgba(255,255,255,.05);color:var(--ink);text-decoration:none;text-align:left;font:inherit}
.er .c b{display:block;font-size:15px;font-weight:700}.er .c small{display:block;font-size:12.5px;color:#b9b09f}.er .c i{margin-left:auto;font-style:normal;font-size:15px;color:#ffcf7a;white-space:nowrap}.er .c.on{border-color:rgba(255,200,120,.5)}.er .c.on i{font-size:13px;font-weight:700}
.er .c.lk{opacity:.45}
.rd .eg{display:flex;justify-content:center;gap:10px;margin-top:18px}.rd .eg div{width:96px;padding:10px 4px;border-radius:16px;border:1px solid rgba(190,130,255,.35);background:radial-gradient(circle at 50% 35%,rgba(130,80,210,.34),rgba(16,14,24,.8) 75%);font-size:13px;font-weight:700;color:#efe4ff}.rd .eg .gl{margin:0 auto 4px}.rd .eg small{display:block;font-size:11.500px;font-weight:600;color:#bfaee0}
.rd .eg .sn{border-color:rgba(130,190,230,.3);background:radial-gradient(circle at 50% 35%,rgba(70,120,160,.3),rgba(12,16,22,.8) 75%)}.rd .eg .sn .gl{color:#8cc4e6}
.rd .stz{margin-top:12px;font-size:44px;letter-spacing:.1em;text-indent:.1em;color:#ffcf7a;text-shadow:0 0 26px rgba(255,170,70,.5)}.rd .stz u{text-decoration:none;color:rgba(255,255,255,.2);text-shadow:none}
.rd .ck{display:flex;flex-direction:column;gap:6px;margin-top:14px;width:min(84vw,320px)}.rd .ck div{display:flex;justify-content:space-between;font-size:15px;color:#cbbfa8}.rd .ck div.y{color:#fff6e4}.rd .ck div.y b{color:#ffcf7a}
.rd .cost{display:flex;align-items:center;gap:7px;margin-top:14px;font-size:16px;font-weight:750;color:#ffb45e}
.rd .b{margin-top:20px}.rd .b button.pri{color:#1b1307;background:linear-gradient(180deg,var(--gold2),var(--gold));border:0;font-size:16px;font-weight:700}
.fl .b .dr{border-color:rgba(190,130,255,.5);background:rgba(58,34,96,.72)}.fl .b .dr b{font-size:15px;font-weight:700}.fl .b .dr span{margin-top:2px;font-size:12px;font-weight:500;color:#d3bdf5}
@media (orientation:landscape) and (max-height:500px){#flEnd .cols .ec{margin-top:8px;padding:5px 12px 5px 6px;width:100%}#flEnd .cols .ec .gl{width:40px;height:40px}#flEnd .cols .ec span{display:none}#flEnd .cols .pz{padding-block:6px}}
.ec{display:flex;align-items:center;gap:12px;width:min(88vw,380px);margin-top:16px;padding:9px 14px 9px 9px;border-radius:16px;border:1px solid rgba(255,200,120,.35);background:rgba(40,28,14,.66);text-align:left;text-decoration:none;color:var(--ink)}
.ec small{display:block;font-size:12px;font-weight:650;color:var(--gold)}.ec b{display:block;font-size:16px;color:#fff6e4}.ec span{display:block;font-size:12.5px;line-height:1.35;color:#d8ccb4}
@media (orientation:landscape) and (max-height:620px){.er .pan{left:auto;top:0;max-height:none;width:min(56vw,480px);padding-top:16px;padding-left:44px;background:linear-gradient(90deg,rgba(5,7,10,0),rgba(5,7,10,.88) 40px,rgba(5,7,10,.96))}.er .top{right:auto;gap:12px}.rd{overflow:auto;justify-content:safe center}.rd .eg,.rd .stz{margin-top:8px}.rd .ck{margin-top:6px}.rd .b{margin-top:12px}}
@media (min-width:900px) and (min-height:621px){.er .pan{left:auto;top:0;max-height:none;width:500px;padding:60px 32px 32px 70px;background:linear-gradient(90deg,rgba(5,7,10,0),rgba(5,7,10,.88) 60px,rgba(5,7,10,.96))}.er .top{right:auto;gap:12px}}
/* raids between players (net/raids.ts) */
.er .top>div{display:flex;gap:8px}.cup{flex:none;width:15px;height:15px;color:#ffcf7a}
.er .tr{display:flex;align-items:center;gap:7px;height:44px;padding:0 14px;border-radius:999px;border:1px solid var(--line);background:var(--glass);font:inherit;font-size:15px;font-weight:750;color:#fff6e4;font-variant-numeric:tabular-nums}
.er button.go{font:inherit}.er .go[disabled]{opacity:.6}
.er .c .rv{margin-left:auto;min-height:44px;padding:0 16px;border-radius:12px;border:0;font:inherit;font-size:14px;font-weight:750;color:#1b1307;background:linear-gradient(180deg,#f7dea6,#d9a95a)}
.er .c.cm{padding-left:14px}.er .c u{text-decoration:none;font-size:13px;font-weight:700;white-space:nowrap}.er .c u.up{color:#a8e39a}.er .c u.dn{color:#ffb39a}
.er .lv{display:block;min-height:44px;margin:14px auto 0;padding:0 14px;border:0;background:none;font:inherit;font-size:13px;color:#b9b09f;text-decoration:underline;text-underline-offset:3px}
.fl.sh{background:rgba(5,7,11,.95)}
.rd .ls{display:flex;flex-direction:column;gap:9px;width:min(88vw,400px);margin-top:18px;max-height:56vh;overflow-y:auto;touch-action:pan-y;scrollbar-width:none;text-align:left}.rd .ls::-webkit-scrollbar{display:none}
.rd .fo{display:flex;align-items:center;gap:12px;flex:none;min-height:74px;padding:8px 14px 8px 8px;border-radius:16px;border:1px solid rgba(190,130,255,.35);background:rgba(40,26,64,.62);color:var(--ink);font:inherit;text-align:left}
.rd .fo b{display:block;font-size:17px;color:#fff6e4}.rd .fo small{display:flex;align-items:center;gap:5px;font-size:13px;color:#cbbfe0}.rd .fo .cup{width:12px;height:12px}.rd .fo i{margin-left:auto;font-style:normal;text-align:right;font-size:15px;font-weight:750;color:#ffcf7a;white-space:nowrap}.rd .fo i small{display:block;font-size:12px;font-weight:600}
.rd .pl{display:flex;align-items:center;gap:12px;flex:none;min-height:40px;padding:0 14px;border-radius:11px;font-size:15px;color:#e3d9c6}.rd .pl span{width:2.6em;color:#b9b09f;font-variant-numeric:tabular-nums}.rd .pl i{margin-left:auto;font-style:normal;font-weight:750;font-variant-numeric:tabular-nums}.rd .pl.me{background:rgba(217,169,90,.2);color:#fff6e4;font-weight:750}
.rd .tq{display:flex;align-items:center;gap:8px;margin-top:14px;min-height:24px;font-size:17px;font-weight:750;color:#ffcf7a}.rd .tq.dn{color:#ffb39a}.rd .tq.sm{font-size:14.5px;font-weight:600;color:#d8ccb4;max-width:24em}
`;
let styled = false;
function style() { if (styled) return; styled = true; const s = document.createElement('style'); s.textContent = css; document.head.append(s); }

/** an Echo's mark: the real paths its player took into every recorded attack, drawn round the one it was fighting */
export function mark(l: Life, size = 64, mine = false) {
  const far = Math.max(60, ...l.moves.flatMap((m) => m.path.filter((_, i) => i % 2 === 0)));
  const lines = l.moves.map((m, k) => { const turn = k / l.moves.length * Math.PI * 2, pts: string[] = [];
    for (let i = 0; i < PTS; i++) { const r = 5 + m.path[i * 2] / far * 25, a = turn + m.path[i * 2 + 1] / A; pts.push(`${(32 + Math.sin(a) * r).toFixed(1)} ${(32 + Math.cos(a) * r).toFixed(1)}`); }
    const end = pts[PTS - 1].split(' '); return `<path d="M${pts.join('L')}" stroke-width="${1 + m.combo * 0.55}"/><circle cx="${end[0]}" cy="${end[1]}" r="${1 + m.combo * 0.5}" fill="currentColor" stroke="none"/>`; }).join('');
  return `<svg class="gl${mine ? ' mine' : ''}" viewBox="0 0 64 64" width="${size}" height="${size}" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="32" cy="32" r="31" stroke-width=".6" opacity=".35"/>${lines}</svg>`;
}
const CUP = '<svg class="cup" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="M4.500 2h7v4.500a3.500 3.500 0 0 1-7 0zM4.500 3.200H2.200c0 2.300.8 3.600 2.500 3.900M11.500 3.200h2.300c0 2.300-.8 3.600-2.500 3.900M8 10v3M5.300 14h5.400"/></svg>';
const starRow = (n: number) => '\u2605'.repeat(n) + `<u>${'\u2606'.repeat(3 - n)}</u>`;
const many = (n: number, one: string, more = one + 's') => `${n} ${n === 1 ? one : more}`;

async function share(btn: HTMLElement, text: string, link: string) {
  const say = btn.querySelector('span') ?? btn, was = say.textContent!;
  try { if (navigator.share) { await navigator.share({ text, url: link }); return; } await navigator.clipboard.writeText(`${text} ${link}`); say.textContent = 'Link copied'; }
  catch (e) { if ((e as Error)?.name === 'AbortError') return; say.textContent = 'Couldn\u2019t share the link'; }
  setTimeout(() => { say.textContent = was; }, 2200);
}
const dare = (btn: HTMLElement) => { const c = X.myCamp(); if (c) void share(btn, `${many(c.guards.length, 'Echo guards', 'Echoes guard')} my fire in Turnwater, and they fight the way I do. Take it if you can.`, X.raidLink(c)); };

// ---------- the raids screen ----------
export function mountRaids(on: (i: TimelineInfo) => void) {
  style(); const root = document.createElement('div'); root.className = 'er'; document.body.append(root);
  const badLink = new URLSearchParams(location.search).has('bad'); let news = X.raids().news; if (news) X.clearNews();
  const rf = D.rift(); on({ state: rf.first === null ? 'none' : D.isHeld(rf) ? 'held' : 'here', lights: Math.max(1, rf.archive.length), left: (D.raidEnds(D.raidDay()) - Date.now()) / D.DAY_MS, news: null });
  let came: N.Raided[] = [], told = '', busy = false;   // raids between players: who came, and the line about it
  const draw = (keep = 0) => {
    const live = N.joined(), r = X.raids(), g = X.guards(r), nx = X.nextPractice(r), camp = X.PRACTICE[nx], won = X.starsWon(r);
    const line = badLink ? 'That raid link is broken or was cut short. Ask your friend to send it again.'
      : told ? told : news ? (news.held ? `The Hollow came for your fire last night. Your Echoes threw back ${news.held} of ${news.came} attacks and raked ${news.embers} embers from the ash.` : 'The Hollow came for your fire last night, and your Echoes could not hold them. Give them embers, or leave a better fight behind.')
      : g.length ? `${many(g.length, 'Echo guards', 'Echoes guard')} your fire. ${g.length === 1 ? 'It' : 'Each one'} fights the way you fought.` : 'Win a fight and it leaves an Echo of you behind. Echoes guard your fire, and fight the way you do.';
    root.innerHTML = `<div class="top"><a class="bk" href="?s=timeline" aria-label="Your timeline"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg></a><div>${live ? `<button class="tr" data-a="top" aria-label="${many(N.trophies(), 'trophy', 'trophies')}. The board">${CUP}${D.n0(N.trophies())}</button>` : ''}<div class="em" aria-label="${many(r.embers, 'ember')}">${D.n0(r.embers)}</div></div></div>
      <div class="pan"><div class="nm">${esc(X.campName(r.name))}</div><div class="wh${badLink ? ' bad' : ''}">${line}</div>
      ${g.length ? `<div class="gs">${Array.from({ length: MAX_GUARDS }, (_, i) => { const e = g[i]; if (!e) return '<div class="g mt">A sentry stands here. Win another fight to replace it</div>'; const c = X.tendCost(e);
        return `<div class="g">${mark(e.life, 68, true)}<b>${styleOf(e.life).name}</b><small>Level ${e.level}, ${hpOf(e)} health</small><button class="cost${c ? '' : ' mx'}" data-tend="${e.id}"${c && r.embers >= c ? '' : ' disabled'} aria-label="${c ? `Strengthen for ${c} embers` : 'Strongest'}">${c || 'Strongest'}</button></div>`; }).join('')}</div>` : ''}
      ${g.length ? '' : `<a class="go" href="?s=${D.isOpen() ? 'daily' : 'f1'}"><b>Fight and leave an Echo</b><span>${D.isOpen() ? 'Daily Rift' : 'The Hollow Night'}</span></a>`}
      ${live && g.length ? `<button class="go" data-a="find"${busy ? ' disabled' : ''}><b>${busy ? 'Looking for fires\u2026' : 'Raid another player'}</b><span>For trophies and embers</span></button>` : ''}
      ${came.length ? `<div class="hd"><h3>Who came for your fire</h3></div><div class="cs">${came.slice(0, 8).map((x, k) => `<div class="c cm"><div><b>${esc(X.campName(x.name))}</b><small>${x.stars ? `Took your fire, ${many(x.stars, 'star')}` : 'Your Echoes held'}, ${ago(x.at)}</small></div>${x.answer ? `<button class="rv" data-rev="${k}">Revenge</button>` : `<i>${x.delta ? `<u class="${x.delta < 0 ? 'dn' : 'up'}">${x.delta < 0 ? '\u2212' : '+'}${Math.abs(x.delta)}</u>` : ''}</i>`}</div>`).join('')}</div>` : ''}
      <a class="go${g.length && !live ? '' : ' sec'}" href="?s=raid&p=${nx}"><b>Raid ${esc(X.campName(camp.name))}</b><span>Practice camp, ${many(camp.guards.length, 'Echo', 'Echoes')}</span></a>
      ${g.length ? '<button class="go sec" data-a="dare"><b>Dare a friend to raid you</b><span>Sends them your camp as a link</span></button>' : ''}
      ${N.on && !live && g.length ? '<button class="go sec" data-a="open"><b>Open your fire to other players</b><span>Raid them, and be raided back</span></button>' : ''}
      <div class="hd"><h3>Practice camps</h3><span>${won} of ${X.PRACTICE.length * 3} stars</span></div><p class="ex">Built by us from recorded fights, not by other players. Every new star is worth 15 embers.</p>
      <div class="cs">${X.PRACTICE.map((c, k) => { const s = r.stars[k] ?? 0, open = k === 0 || (r.stars[k - 1] ?? 0) > 0 || s > 0; return open ? `<a class="c" href="?s=raid&p=${k}">${mark(c.guards[0].life, 42)}<div><b>${esc(X.campName(c.name))}</b><small>${many(c.guards.length, 'Echo', 'Echoes')}, level ${c.guards[0].level}</small></div><i>${'\u2605'.repeat(s)}${'\u2606'.repeat(3 - s)}</i></a>` : `<div class="c lk">${mark(c.guards[0].life, 42)}<div><b>${esc(X.campName(c.name))}</b><small>Take the fire before this one first</small></div></div>`; }).join('')}</div>
      ${r.roster.length > 1 ? `<div class="hd"><h3>Your Echoes</h3><span>${r.roster.length} of ${X.KEEP}</span></div><p class="ex">Tap one to put it on guard or stand it down. A better fight replaces your weakest spare.</p>
      <div class="cs">${[...r.roster].sort((a, b) => X.strength(b) - X.strength(a)).map((e) => `<button class="c${r.guard.includes(e.id) ? ' on' : ''}" data-guard="${e.id}">${mark(e.life, 42, true)}<div><b>${styleOf(e.life).name}</b><small>${esc(styleOf(e.life).line)}</small></div><i>${r.guard.includes(e.id) ? 'On guard' : ''}</i></button>`).join('')}</div>` : ''}${N.known() ? `<button class="lv" data-a="leave">${live ? 'Stop raiding with other players' : 'Delete my scores from the board'}</button>` : ''}</div>`;
    const pan = root.querySelector<HTMLElement>('.pan')!; pan.scrollTop = keep;
    pan.onclick = (e) => { const t = (e.target as HTMLElement).closest<HTMLElement>('[data-tend],[data-guard],[data-rev],[data-a]'); if (!t) return;
      if (t.dataset.tend) { if (X.tend(+t.dataset.tend)) { news = null; draw(pan.scrollTop); later(); } }
      else if (t.dataset.guard) { X.toggle(+t.dataset.guard); draw(pan.scrollTop); later(); }
      else if (t.dataset.rev) { const f = came[+t.dataset.rev].answer; if (f) location.href = X.setFoe(f); }
      else if (t.dataset.a === 'find') void look();
      else if (t.dataset.a === 'open') askOpen(fetchCame);
      else if (t.dataset.a === 'leave') askLeave(() => { came = []; told = ''; draw(); });
      else dare(t); };
    const cup = root.querySelector<HTMLElement>('.tr'); if (cup) cup.onclick = () => void board();
  };
  // others raid the camp as it now stands, once you have stopped changing it
  let wait = 0; const later = () => { clearTimeout(wait); wait = window.setTimeout(() => { if (N.joined()) void N.sync().catch(() => {}); }, 1500); };
  const look = async () => { busy = true; draw(); try { await N.sync(); choose(await N.find()); } catch (e) { notice('No fires in sight', N.why(e)); } busy = false; draw(); };
  const fetchCame = async () => { if (!N.joined()) { draw(); return; }
    try { came = await N.inbox(); const fresh = came.filter((x) => x.fresh);
      if (fresh.length) { const w = X.raided(fresh), took = fresh.length - w.held; told = `While you were away, ${many(fresh.length, 'player')} came for your fire. ${!took ? `Your Echoes held ${fresh.length === 1 ? 'it' : 'every time'}` : !w.held ? `They took it${took > 1 ? ' every time' : ''}` : `Your Echoes held ${many(w.held, 'time')}`}${w.lost ? `, and you lost ${many(w.lost, 'ember')}` : w.won ? ` and raked up ${many(w.won, 'ember')}` : ''}.`; }
      draw(root.querySelector('.pan')?.scrollTop); await N.sync(); }
    catch (e) { if ((e as N.NetError).why === 'who') { told = N.why(e); } draw(root.querySelector('.pan')?.scrollTop); } };
  draw(); if (N.joined()) { void fetchCame(); if (new URLSearchParams(location.search).has('find')) void look(); }
}
const ago = (t: number) => { const m = Math.max(0, Math.round((Date.now() - t) / 60e3)); return m < 2 ? 'just now' : m < 60 ? `${m} minutes ago` : m < 120 ? 'an hour ago' : m < 1440 ? `${Math.floor(m / 60)} hours ago` : m < 2880 ? 'yesterday' : `${Math.floor(m / 1440)} days ago`; };

// ---------- raids between players (net/raids.ts): shown only when the build has the service's address ----------
/** a sheet with a list or a message and buttons; tapping a button closes it first */
function sheet(html: string, on: Record<string, () => void> = {}) {
  style(); const o = overlay('rf rd sh'); o.innerHTML = html; o.addEventListener('click', (e) => { const b = (e.target as HTMLElement).closest<HTMLElement>('[data-b]'); if (!b) return; close(o); on[b.dataset.b!]?.(); }); return o;
}
const notice = (h: string, line: string) => sheet(`<h2>${h}</h2><p>${line}</p><div class="b"><button class="pri" data-b="ok">OK</button></div>`);
function choose(foes: X.Foe[]) {
  if (!foes.length) { notice('No fires in sight', 'There is no other player\u2019s camp to raid right now. Try again later, or take a practice camp.'); return; }
  const go: Record<string, () => void> = {}; foes.forEach((f, k) => { go[k] = () => { location.href = X.setFoe(f); }; });
  sheet(`<div class="k">Other players\u2019 fires</div><h2>Whose fire will you take?</h2><div class="ls">${foes.map((f, k) => { const c = N.campOf(f); return `<button class="fo" data-b="${k}">${mark(c.guards[0].life, 54)}<div><b>${esc(X.campName(c.name))}</b><small>${CUP}${D.n0(f.trophies)}</small><small>${many(c.guards.length, 'Echo', 'Echoes')}, level ${Math.max(...c.guards.map((g) => g.level))}</small></div><i>+${stakes(N.trophies(), f.trophies).win}<small>for 3 stars</small></i></button>`; }).join('')}</div><div class="b"><button data-b="no">Not now</button></div>`, go);
}
function askOpen(then: () => void) {
  sheet(`<h2>Open your fire</h2><p>Other players can raid your camp, and you can raid theirs, for trophies and embers. Your Echoes fight for you while you are away.</p><div class="n">They see your camp\u2019s name, your trophies and your Echoes, nothing else about you. You can stop at any time, and it is all deleted.</div><div class="b"><button class="pri" data-b="yes">Open my fire</button><button data-b="no">Not now</button></div>`,
    { yes: () => { void N.join().then(then, (e) => { then(); notice('Your fire is not open yet', N.why(e)); }); } });
}
function askLeave(then: () => void) {
  const live = N.joined();
  sheet(`<h2>${live ? 'Stop raiding with other players?' : 'Delete your scores?'}</h2><p>${live ? 'Your camp, your trophies and your Daily Rift scores are deleted from the game\u2019s server, and nobody can raid you.' : 'Your Daily Rift scores are deleted from the board.'} Your Echoes and embers stay on this device.</p><div class="b"><button class="pri" data-b="no">${live ? 'Keep my fire open' : 'Keep them'}</button><button data-b="yes">Stop and delete</button></div>`,
    { yes: () => { void N.leave().then(then, (e) => notice('That did not work', N.why(e))); } });
}
const places = (k: string, t: N.Place[]) => sheet(`<div class="k">${esc(k)}</div><h2>The board</h2><div class="ls">${t.map((x) => `<div class="pl${x.me ? ' me' : ''}"><span>${x.rank}</span>${esc(X.campName(x.name))}${x.me ? ' (you)' : ''}<i>${D.n0(x.n)}</i></div>`).join('')}</div><div class="b"><button class="pri" data-b="ok">Close</button></div>`);
/** the Daily Rift's board of the day (rift.ts) */
export const dayBoard = (night: string, t: N.Place[]) => { places(`Daily Rift \u00b7 ${night}`, t); };
export function askBoard(yes: () => void) {
  sheet(`<h2>Join today\u2019s board</h2><p>Your best score each day goes on a board that every player can see, as ${esc(X.campName(X.raids().name))}.</p><div class="n">They see that name and your score, nothing else about you. You can delete it all from the Echo Raids screen.</div><div class="b"><button class="pri" data-b="yes">Put my score up</button><button data-b="no">Not now</button></div>`, { yes });
}
async function board() {
  try { places('Echo Raids', await N.top()); }
  catch (e) { notice('The board is out of reach', N.why(e)); }
}

// ---------- before a raid ----------
export function rules(then: () => void) {
  style(); const t = X.target()!, s = t.kind === 'player' ? stakes(N.trophies(), t.camp.trophies) : null, o = overlay('rf rd'), mins = `${Math.floor(RAID_SECS / 60)}:${String(RAID_SECS % 60).padStart(2, '0')}`;
  const card = (g: Guard) => `<div>${mark(g.life, 60)}${styleOf(g.life).name}<small>Level ${g.level}</small></div>`;
  o.innerHTML = `<div class="k">${esc(t.label)}</div><h2>${esc(X.campName(t.camp.name))}</h2><p>${t.kind === 'friend' ? 'These Echoes were recorded from your friend\u2019s own fights.' : t.kind === 'player' ? 'These Echoes were recorded from that player\u2019s own fights.' : 'These Echoes were recorded from our own test fights.'} Take the fire and carry it into the dark within ${mins}.</p>
    <div class="eg">${t.camp.guards.map(card).join('')}${t.sentries.map((g) => `<div class="sn">${mark(g.life, 60)}Sentry<small>No powers</small></div>`).join('')}</div><div class="n">Every ${t.sentries.length ? 'guard' : 'Echo'} still standing makes the fire harder to lift. If you fall, your last life fights beside you.</div>${s ? `<div class="tq">${CUP}Up to +${s.win}${s.lose ? `, or \u2212${s.lose}` : ''}</div><div class="n">Leaving before the end counts as a loss.</div>` : ''}<div class="tap on">Tap to raid</div>`;
  let gone = false; const t0 = performance.now(); o.addEventListener('pointerup', () => { if (gone || performance.now() - t0 < 350) return; gone = true; if (!s) { close(o); then(); return; }
    // the service opens the raid; if it can't, nothing has been risked
    const tap = o.querySelector('.tap')!; tap.textContent = 'Crossing over\u2026';
    void N.start(X.foe()!).then(() => { close(o); then(); }, (e) => { o.innerHTML = `<h2>You can\u2019t raid this camp</h2><p>${N.why(e)}</p><div class="b"><a class="pri" href="?s=raids"><b>Your fire</b></a></div>`; }); });
}

// ---------- after a raid ----------
export function finish(outcome: string) {
  style(); const t = X.target()!, res = readResult(outcome), w = X.reward(t, res.stars), o = overlay('rf rd'); o.id = 'flEnd';
  const row = (ok: boolean, a: string, b: string) => `<div class="${ok ? 'y' : ''}">${a}<b>${ok ? '\u2605' : b}</b></div>`, mine = X.myCamp(), nx = X.nextPractice(), again = `?s=raid&${t.kind === 'friend' ? `c=${new URLSearchParams(location.search).get('c')}` : `p=${t.key}`}`, onward = t.kind === 'practice' && res.won && String(nx) !== t.key;
  const first = !mine ? `<a class="${res.won ? 'pri' : ''}" href="?s=${D.isOpen() ? 'daily' : 'f1'}"><b>Leave your own Echo</b><span>Win a fight and it guards your fire</span></a>` : '';
  o.innerHTML = `<div class="k">${esc(X.campName(t.camp.name))}</div><h2>${res.won ? 'You took the fire' : 'Their Echoes held'}</h2><div class="stz" aria-label="${res.stars} of 3 stars">${starRow(res.stars)}</div>
    <div class="ck">${row(res.won, 'Took the fire', 'No')}${row(res.won && res.broken === res.of, 'Broke every Echo', `${res.broken} of ${res.of}`)}${row(res.won && res.falls === 0, 'Never fell', many(res.falls, 'fall'))}</div>
    ${t.kind === 'player' ? '<div class="tq sm" role="status">Counting your trophies\u2026</div>' : ''}${w.embers ? `<div class="cost">${many(w.embers, 'ember')} won</div>` : ''}
    <div class="b">${res.won || t.kind === 'player' ? '' : `<a class="pri" href="${again}"><b>Try again</b></a>`}${t.kind === 'player' ? '<a class="pri" href="?s=raids&find=1"><b>Raid another player</b></a>' : ''}${t.kind === 'friend' && mine ? `<button class="${res.won ? 'pri' : ''}" data-a="back"><span>${res.won ? 'Tell them, and dare them back' : 'Send them your camp'}</span></button>` : ''}
      ${onward ? `<a class="pri" href="?s=raid&p=${nx}"><b>Next camp</b><span>${esc(X.campName(X.PRACTICE[nx].name))}</span></a>` : ''}${first}${res.won && res.stars < 3 && t.kind !== 'player' ? `<a href="${again}">Go for 3 stars</a>` : ''}<a href="?s=raids">Your fire</a></div>`;
  const q = o.querySelector<HTMLElement>('.tq'); if (q) { const line = (h: string) => { q.className = 'tq sm'; q.textContent = h; };
    void N.end(res).then((d) => { if (d === null) { line('No connection. Your trophies will be counted when you open your fire again, within half an hour.'); return; } q.className = `tq${d < 0 ? ' dn' : ''}`; q.innerHTML = `${CUP}${d < 0 ? '\u2212' : '+'}${Math.abs(d)} trophies, now ${D.n0(N.trophies())}`; }, (e) => line(N.why(e))); }
  o.querySelector<HTMLElement>('[data-a=back]')?.addEventListener('click', (e) => void share(e.currentTarget as HTMLElement, res.won ? `I took your fire in Turnwater, ${many(res.stars, 'star')}. Come and take mine.` : 'Your Echoes held me off in Turnwater. See if you can get past mine.', X.raidLink(mine!)));
}

/** a won fight's end card gains the Echo it left behind, and a dare to a friend: the camp goes in the link */
export function learned(e: X.Echo | null, won: boolean) {
  const b = document.querySelector('#flEnd .b'); if (!won || !b) return; style();
  if (X.myCamp()) { const d = document.createElement('button'); d.className = 'dr'; d.innerHTML = '<b>Dare a friend to raid your camp</b><span>Sends them a link to it</span>'; d.onclick = () => dare(d); b.firstElementChild!.after(d); }
  if (!e) return; const s = styleOf(e.life), on = X.raids().guard.includes(e.id), a = document.createElement('a'); a.className = 'ec'; a.href = '?s=raids';
  a.innerHTML = `${mark(e.life, 54, true)}<div><small>${on ? 'This fight left an Echo. It guards your fire' : 'This fight left an Echo'}</small><b>${s.name}</b><span>${esc(s.line)}</span></div>`; b.before(a);
}
