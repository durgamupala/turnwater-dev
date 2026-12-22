// Echo Raids' front end: the raids screen (over the planet, views/timeline.ts), the card before a raid, the card after
// it, and the line on a won fight's end card that says which Echo it left behind.
import { overlay, close, esc } from './flow';
import * as D from '../fight/daily';
import { A, MAX_GUARDS, PTS, hpOf, style as styleOf, type Guard, type Life } from '../fight/echoes';
import * as X from '../fight/raids';
import { RAID_SECS, readResult } from '../fight/raidRules';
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
.rd .stz{margin-top:12px;font-size:44px;letter-spacing:.1em;text-indent:.1em;color:#ffcf7a;text-shadow:0 0 26px rgba(255,170,70,.5)}.rd .stz u{text-decoration:none;color:rgba(255,255,255,.2);text-shadow:none}
.rd .ck{display:flex;flex-direction:column;gap:6px;margin-top:14px;width:min(84vw,320px)}.rd .ck div{display:flex;justify-content:space-between;font-size:15px;color:#cbbfa8}.rd .ck div.y{color:#fff6e4}.rd .ck div.y b{color:#ffcf7a}
.rd .cost{display:flex;align-items:center;gap:7px;margin-top:14px;font-size:16px;font-weight:750;color:#ffb45e}
.rd .b{margin-top:20px}.rd .b button.pri{color:#1b1307;background:linear-gradient(180deg,var(--gold2),var(--gold));border:0;font-size:16px;font-weight:700}
.ec{display:flex;align-items:center;gap:12px;width:min(88vw,380px);margin-top:16px;padding:9px 14px 9px 9px;border-radius:16px;border:1px solid rgba(255,200,120,.35);background:rgba(40,28,14,.66);text-align:left;text-decoration:none;color:var(--ink)}
.ec small{display:block;font-size:12px;font-weight:650;color:var(--gold)}.ec b{display:block;font-size:16px;color:#fff6e4}.ec span{display:block;font-size:12.5px;line-height:1.35;color:#d8ccb4}
@media (orientation:landscape) and (max-height:620px){.er .pan{left:auto;top:0;max-height:none;width:min(56vw,480px);padding-top:16px;padding-left:44px;background:linear-gradient(90deg,rgba(5,7,10,0),rgba(5,7,10,.88) 40px,rgba(5,7,10,.96))}.er .top{right:auto;gap:12px}.rd{overflow:auto;justify-content:safe center}.rd .eg,.rd .stz{margin-top:8px}.rd .ck{margin-top:6px}.rd .b{margin-top:12px}}
@media (min-width:900px) and (min-height:621px){.er .pan{left:auto;top:0;max-height:none;width:500px;padding:60px 32px 32px 70px;background:linear-gradient(90deg,rgba(5,7,10,0),rgba(5,7,10,.88) 60px,rgba(5,7,10,.96))}.er .top{right:auto;gap:12px}}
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
  const draw = (keep = 0) => {
    const r = X.raids(), g = X.guards(r), nx = X.nextPractice(r), camp = X.PRACTICE[nx], won = X.starsWon(r);
    const line = badLink ? 'That raid link is broken or was cut short. Ask your friend to send it again.'
      : news ? (news.held ? `The Hollow came for your fire last night. Your Echoes threw back ${news.held} of ${news.came} attacks and raked ${news.embers} embers from the ash.` : 'The Hollow came for your fire last night, and your Echoes could not hold them. Give them embers, or leave a better fight behind.')
      : g.length ? `${many(g.length, 'Echo guards', 'Echoes guard')} your fire. Each one fights the way you fought.` : 'Win a fight and it leaves an Echo of you behind. Echoes guard your fire, and fight the way you do.';
    root.innerHTML = `<div class="top"><a class="bk" href="?s=timeline" aria-label="Your timeline"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg></a><div class="em" aria-label="${many(r.embers, 'ember')}">${D.n0(r.embers)}</div></div>
      <div class="pan"><div class="nm">${esc(X.campName(r.name))}</div><div class="wh${badLink ? ' bad' : ''}">${line}</div>
      ${g.length ? `<div class="gs">${Array.from({ length: MAX_GUARDS }, (_, i) => { const e = g[i]; if (!e) return '<div class="g mt">Win another fight to fill this place</div>'; const c = X.tendCost(e);
        return `<div class="g">${mark(e.life, 68, true)}<b>${styleOf(e.life).name}</b><small>Level ${e.level}, ${hpOf(e)} health</small><button class="cost${c ? '' : ' mx'}" data-tend="${e.id}"${c && r.embers >= c ? '' : ' disabled'} aria-label="${c ? `Strengthen for ${c} embers` : 'Strongest'}">${c || 'Strongest'}</button></div>`; }).join('')}</div>` : ''}
      ${g.length ? '' : `<a class="go" href="?s=${D.isOpen() ? 'daily' : 'f1'}"><b>Fight and leave an Echo</b><span>${D.isOpen() ? 'Daily Rift' : 'The Hollow Night'}</span></a>`}
      <a class="go${g.length ? '' : ' sec'}" href="?s=raid&p=${nx}"><b>Raid ${esc(X.campName(camp.name))}</b><span>Practice camp, ${many(camp.guards.length, 'Echo', 'Echoes')}</span></a>
      ${g.length ? '<button class="go sec" data-a="dare"><b>Dare a friend to raid you</b><span>Sends them your camp as a link</span></button>' : ''}
      <div class="hd"><h3>Practice camps</h3><span>${won} of ${X.PRACTICE.length * 3} stars</span></div><p class="ex">Built by us from recorded fights, not by other players. Every new star is worth 15 embers.</p>
      <div class="cs">${X.PRACTICE.map((c, k) => { const s = r.stars[k] ?? 0, open = k === 0 || (r.stars[k - 1] ?? 0) > 0 || s > 0; return open ? `<a class="c" href="?s=raid&p=${k}">${mark(c.guards[0].life, 42)}<div><b>${esc(X.campName(c.name))}</b><small>${many(c.guards.length, 'Echo', 'Echoes')}, level ${c.guards[0].level}</small></div><i>${'\u2605'.repeat(s)}${'\u2606'.repeat(3 - s)}</i></a>` : `<div class="c lk">${mark(c.guards[0].life, 42)}<div><b>${esc(X.campName(c.name))}</b><small>Take the fire before this one first</small></div></div>`; }).join('')}</div>
      ${r.roster.length > 1 ? `<div class="hd"><h3>Your Echoes</h3><span>${r.roster.length} of ${X.KEEP}</span></div><p class="ex">Tap one to put it on guard or stand it down. A better fight replaces your weakest spare.</p>
      <div class="cs">${[...r.roster].sort((a, b) => X.strength(b) - X.strength(a)).map((e) => `<button class="c${r.guard.includes(e.id) ? ' on' : ''}" data-guard="${e.id}">${mark(e.life, 42, true)}<div><b>${styleOf(e.life).name}</b><small>${esc(styleOf(e.life).line)}</small></div><i>${r.guard.includes(e.id) ? 'On guard' : ''}</i></button>`).join('')}</div>` : ''}</div>`;
    const pan = root.querySelector<HTMLElement>('.pan')!; pan.scrollTop = keep;
    pan.onclick = (e) => { const t = (e.target as HTMLElement).closest<HTMLElement>('[data-tend],[data-guard],[data-a]'); if (!t) return;
      if (t.dataset.tend) { if (X.tend(+t.dataset.tend)) { news = null; draw(pan.scrollTop); } }
      else if (t.dataset.guard) { X.toggle(+t.dataset.guard); draw(pan.scrollTop); }
      else dare(t); };
  };
  draw();
}

// ---------- before a raid ----------
export function rules(then: () => void) {
  style(); const t = X.target()!, o = overlay('rf rd'), mins = `${Math.floor(RAID_SECS / 60)}:${String(RAID_SECS % 60).padStart(2, '0')}`;
  const card = (g: Guard) => `<div>${mark(g.life, 60)}${styleOf(g.life).name}<small>Level ${g.level}</small></div>`;
  o.innerHTML = `<div class="k">${esc(t.label)}</div><h2>${esc(X.campName(t.camp.name))}</h2><p>${t.kind === 'friend' ? 'These Echoes were recorded from your friend\u2019s own fights.' : 'These Echoes were recorded from our own test fights.'} Take the fire and carry it into the dark within ${mins}.</p>
    <div class="eg">${t.camp.guards.map(card).join('')}</div><div class="n">Every Echo still standing makes the fire harder to lift. If you fall, your last life fights beside you.</div><div class="tap on">Tap to raid</div>`;
  let gone = false; const t0 = performance.now(); o.addEventListener('pointerup', () => { if (gone || performance.now() - t0 < 350) return; gone = true; close(o); then(); });
}

// ---------- after a raid ----------
export function finish(outcome: string) {
  style(); const t = X.target()!, res = readResult(outcome), w = X.reward(t, res.stars), o = overlay('rf rd'); o.id = 'flEnd';
  const row = (ok: boolean, a: string, b: string) => `<div class="${ok ? 'y' : ''}">${a}<b>${ok ? '\u2605' : b}</b></div>`, mine = X.myCamp(), nx = X.nextPractice(), again = `?s=raid&${t.kind === 'friend' ? `c=${new URLSearchParams(location.search).get('c')}` : `p=${t.key}`}`, onward = t.kind === 'practice' && res.won && String(nx) !== t.key;
  const first = !mine ? `<a class="${res.won ? 'pri' : ''}" href="?s=${D.isOpen() ? 'daily' : 'f1'}"><b>Leave your own Echo</b><span>Win a fight and it guards your fire</span></a>` : '';
  o.innerHTML = `<div class="k">${esc(X.campName(t.camp.name))}</div><h2>${res.won ? 'You took the fire' : 'Their Echoes held'}</h2><div class="stz" aria-label="${res.stars} of 3 stars">${starRow(res.stars)}</div>
    <div class="ck">${row(res.won, 'Took the fire', 'No')}${row(res.won && res.broken === res.of, 'Broke every Echo', `${res.broken} of ${res.of}`)}${row(res.won && res.falls === 0, 'Never fell', many(res.falls, 'fall'))}</div>
    ${w.embers ? `<div class="cost">${many(w.embers, 'ember')} won</div>` : ''}
    <div class="b">${res.won ? '' : `<a class="pri" href="${again}"><b>Try again</b></a>`}${t.kind === 'friend' && mine ? `<button class="${res.won ? 'pri' : ''}" data-a="back"><span>${res.won ? 'Tell them, and dare them back' : 'Send them your camp'}</span></button>` : ''}
      ${onward ? `<a class="pri" href="?s=raid&p=${nx}"><b>Next camp</b><span>${esc(X.campName(X.PRACTICE[nx].name))}</span></a>` : ''}${first}${res.won && res.stars < 3 ? `<a href="${again}">Go for 3 stars</a>` : ''}<a href="?s=raids">Your fire</a></div>`;
  o.querySelector<HTMLElement>('[data-a=back]')?.addEventListener('click', (e) => void share(e.currentTarget as HTMLElement, res.won ? `I took your fire in Turnwater, ${many(res.stars, 'star')}. Come and take mine.` : 'Your Echoes held me off in Turnwater. See if you can get past mine.', X.raidLink(mine!)));
}

/** a won fight's end card gains a line: the Echo it left behind */
export function learned(e: X.Echo | null) {
  const b = document.querySelector('#flEnd .b'); if (!e || !b) return; style(); const s = styleOf(e.life), on = X.raids().guard.includes(e.id), a = document.createElement('a'); a.className = 'ec'; a.href = '?s=raids';
  a.innerHTML = `${mark(e.life, 54, true)}<div><small>${on ? 'This fight left an Echo. It guards your fire' : 'This fight left an Echo'}</small><b>${s.name}</b><span>${esc(s.line)}</span></div>`; b.before(a);
}
