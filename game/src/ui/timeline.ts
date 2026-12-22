// The timeline screen's panel (views/timeline.ts draws the planet behind it): the raid and its clock, the Archive of
// things won back, and the way on into the story.
import * as D from '../fight/daily';
import { esc, nextScene } from './flow';
import { flame, streakText } from './rift';
import { SCENES } from './scenes';
import * as X from '../fight/raids';

const css = `
.tl{position:fixed;inset:0;z-index:12;pointer-events:none;color:var(--ink);--pad:18px}
.tl>*{pointer-events:auto}
.tl .top{position:absolute;left:calc(var(--sa-l) + var(--pad));right:calc(var(--sa-r) + var(--pad));top:calc(var(--sa-t) + 14px);display:flex;justify-content:space-between;align-items:center;pointer-events:none}
.tl .top>*{pointer-events:auto}
.tl .bk{display:grid;place-items:center;width:44px;height:44px;border-radius:50%;border:1px solid var(--line);background:var(--glass);color:var(--ink)}
.tl .stk{display:flex;align-items:center;gap:6px;height:44px;padding:0 16px 0 12px;border-radius:999px;border:1px solid var(--line);background:var(--glass);font-size:14px;font-weight:700;color:#ffb45e}
.tl .stk.off{color:var(--dim)}
.tl .pan{position:absolute;left:0;right:0;bottom:0;padding:0 calc(var(--sa-r) + var(--pad)) calc(var(--sa-b) + 14px) calc(var(--sa-l) + var(--pad));background:linear-gradient(180deg,rgba(5,7,10,0),rgba(5,7,10,.82) 16%,rgba(5,7,10,.95))}
.tl .st{font-size:15px;font-weight:650;color:#cbbfe8}.tl .here .st{color:#c79bff}
.tl .tm{margin-top:2px;font-size:clamp(44px,13.500vw,58px);line-height:1;font-weight:800;letter-spacing:-.01em;font-variant-numeric:tabular-nums;color:#fff6e4}
.tl .wh{margin-top:8px;font-size:15px;line-height:1.4;color:#e3d9c6;min-height:42px;text-wrap:pretty}
.tl .go{display:flex;align-items:center;gap:12px;margin-top:12px;min-height:72px;padding:8px 20px 8px 10px;border-radius:18px;text-decoration:none;color:#1b1307;background:linear-gradient(180deg,#f7dea6,#d9a95a);box-shadow:0 10px 30px rgba(217,169,90,.25),inset 0 1px 0 rgba(255,255,255,.6)}
.tl .go:active{transform:scale(.98)}
.tl .go i{flex:none;width:56px;height:56px;border-radius:13px;background:radial-gradient(circle,#4a3a26,#1c1712);display:grid;place-items:center}.tl .go img{width:50px;height:50px;object-fit:contain}
.tl .go b{display:block;font-size:18px;font-weight:750}.tl .go span{display:block;font-size:13px;font-weight:600;opacity:.75;margin-top:1px}
.tl .go.sec{color:var(--ink);background:var(--glass);border:1px solid var(--line);box-shadow:none}
.tl .ah{display:flex;justify-content:space-between;align-items:baseline;margin-top:16px;font-size:15px;font-weight:700}.tl .ah span{font-size:13px;font-weight:600;color:var(--dim);font-variant-numeric:tabular-nums}
.tl .sh{display:flex;gap:8px;margin:8px calc(var(--pad) * -1) 0;padding:0 var(--pad) 2px;overflow-x:auto;scrollbar-width:none;touch-action:pan-x;-webkit-overflow-scrolling:touch}.tl .sh::-webkit-scrollbar{display:none}
.tl .it{position:relative;flex:none;width:70px;height:70px;padding:5px;border-radius:15px;border:1px solid rgba(255,220,160,.22);background:radial-gradient(circle at 50% 42%,rgba(214,150,80,.36),rgba(24,22,22,.8) 75%)}
.tl .it img{width:100%;height:100%;object-fit:contain;display:block}
.tl .it.no{border-color:rgba(255,255,255,.08);background:rgba(255,255,255,.045)}.tl .it.no img{filter:brightness(0) invert(.34)}
.tl .it.nx{border:1.500px solid #e9c98f}.tl .it.nx img{filter:brightness(0) invert(.55) sepia(.6)}
.tl .it.tk{border-color:#8d62d6;background:radial-gradient(circle at 50% 42%,rgba(130,80,210,.4),rgba(20,16,30,.8) 75%)}.tl .it.tk img{filter:brightness(0) invert(.45) sepia(1) hue-rotate(215deg) saturate(3)}
.tl .it.new{animation:tlnew 1.1s 1.2s cubic-bezier(.2,1.5,.4,1) both}@keyframes tlnew{from{transform:scale(.3);opacity:0}}.calm .tl .it.new{animation:none}
.tl .cont{display:flex;justify-content:space-between;align-items:center;margin-top:12px;min-height:50px;padding:0 16px;border-radius:14px;border:1px solid var(--line);background:rgba(255,255,255,.05);color:var(--ink);text-decoration:none;font-size:15px;font-weight:650}.tl .cont span{color:var(--dim);font-size:13px;font-weight:600}
.tl .dt{position:absolute;left:calc(var(--sa-l) + 14px);right:calc(var(--sa-r) + 14px);bottom:calc(var(--sa-b) + 14px);display:flex;gap:16px;align-items:center;padding:16px;border-radius:22px;background:rgba(20,20,25,.97);border:1px solid rgba(255,220,160,.26);box-shadow:0 20px 60px #000;opacity:0;transform:translateY(14px);transition:opacity .2s,transform .24s;pointer-events:none}
.tl .dt.on{opacity:1;transform:none;pointer-events:auto}
.tl .dt img{width:112px;height:112px;object-fit:contain;flex:none}.tl .dt small{font-size:13px;font-weight:650;color:var(--gold)}.tl .dt b{display:block;font-size:20px;color:#fff6e4}.tl .dt p{margin:4px 0 0;font-size:14px;line-height:1.42;color:#d8ccb4}
.tl .dt.lock img{filter:brightness(0) invert(.4)}
@media (orientation:landscape) and (max-height:620px){.tl .pan{left:auto;top:0;width:min(50vw,440px);display:flex;flex-direction:column;justify-content:center;padding-top:calc(var(--sa-t) + 10px);background:linear-gradient(90deg,rgba(5,7,10,0),rgba(5,7,10,.86) 22%,rgba(5,7,10,.95));padding-left:46px}
 .tl .top{right:auto;gap:12px}.tl .tm{font-size:36px}.tl .wh{min-height:0;margin-top:4px;font-size:13.500px}.tl .go{min-height:56px;margin-top:8px}.tl .go i{width:44px;height:44px}.tl .go img{width:38px;height:38px}.tl .go b{font-size:16px}.tl .ah{margin-top:8px}.tl .it{width:54px;height:54px}.tl .sh{margin:6px 0 0;padding:0}.tl .cont{min-height:42px;margin-top:8px}
 .tl .dt{left:auto;width:min(46vw,410px)}}
@media (min-width:900px) and (min-height:621px){.tl .pan{left:auto;top:0;width:480px;display:flex;flex-direction:column;justify-content:center;background:linear-gradient(90deg,rgba(5,7,10,0),rgba(5,7,10,.84) 20%,rgba(5,7,10,.95));padding-left:70px;--pad:28px}.tl .top{right:auto;gap:12px}.tl .sh{flex-wrap:wrap;margin:10px 0 0;padding:0}.tl .it{width:60px;height:60px}.tl .dt{left:auto;width:440px}}
@media (max-height:700px) and (orientation:portrait){.tl .wh{min-height:0;font-size:14px;margin-top:5px}.tl .go{min-height:60px;margin-top:8px}.tl .go i{width:46px;height:46px}.tl .go img{width:40px;height:40px}.tl .ah{margin-top:10px}.tl .it{width:58px;height:58px}.tl .cont{min-height:44px;margin-top:9px}}
`;

/** why to open the raids screen now */
function raidLine() { const r = X.raids(), g = X.guards(r).length; return r.news ? 'News from last night' : g ? `${g} on guard, ${X.starsWon(r)} \u2605` : 'Take other fires'; }

export type RaidState = 'here' | 'held' | 'none';
export interface TimelineInfo { state: RaidState; lights: number; left: number; news: D.News | null }

/** builds the panel; `on` hears what the planet should show, now and whenever the raid turns over */
export function mountTimeline(on: (i: TimelineInfo) => void) {
  const s = document.createElement('style'); s.textContent = css; document.head.append(s);
  if (!D.isOpen() && (localStorage.getItem('tw.choices') ?? '').includes('"f1":"kept')) D.openArchive();   // held the first fire before this screen existed
  const root = document.createElement('div'); root.className = 'tl'; document.body.append(root);
  let news = D.takeNews(), day = -1;
  const info = (): TimelineInfo => { const r = D.rift(); return { state: r.first === null ? 'none' : D.isHeld(r) ? 'held' : 'here', lights: Math.max(1, r.archive.length), left: (D.raidEnds(D.raidDay()) - Date.now()) / D.DAY_MS, news }; };
  function draw() {
    day = D.raidDay(); const r = D.rift(day); if (!news) news = D.takeNews(); const i = info(), N = D.nightOf(day), nxN = D.nightOf(day + 1), p = D.prize(r), nx = nextScene(), S = SCENES[nx];
    const goto = i.state === 'none' ? { href: '?s=f1', b: 'Fight for the first fire', s: 'Win it to open your Archive', id: 'hand_axe' }
      : i.state === 'here' ? { href: '?s=daily', b: 'Defend your fire', s: p ? `Wins ${r.taken.includes(p.id) ? 'back your' : 'the'} ${p.name.toLowerCase()}` : 'Your Archive is whole', id: p?.id }
      : { href: '?s=daily', b: 'Fight it again', s: `Your best: ${D.n0(r.dayBest)}`, id: undefined };
    const line = news?.kind === 'taken' ? `The Unturner came while you were gone${news.id ? ` and took your ${esc(D.relic(news.id)?.name.toLowerCase() ?? 'things')}` : ''}. ${i.state === 'here' ? `He is back: ${esc(N.name)}.` : ''}`
      : i.state === 'here' ? `<b>${esc(N.name)}.</b> ${esc(N.line)}` : i.state === 'held' ? `You held ${esc(N.name)}. Next: <b>${esc(nxN.name)}</b>${p ? `, for the ${esc(p.name.toLowerCase())}` : ''}.` : 'One fire, in the dark, nine thousand years before Highward. The Unturner wants it out.';
    root.innerHTML = `<div class="top"><a class="bk" href="${location.pathname}" aria-label="Title"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg></a>
      <div class="stk${r.streak ? '' : ' off'}" aria-label="${streakText(r.streak)}">${flame}${r.streak ? streakText(r.streak) : 'No streak yet'}</div></div>
      <div class="pan ${i.state}">${i.state === 'none' ? '<div class="st">Veyra, era I</div>' : `<div class="st">${i.state === 'here' ? 'The Unturner is raiding. Time left' : 'Next raid in'}</div><div class="tm" role="timer"></div>`}
        <div class="wh">${line}</div>
        <a class="go${i.state === 'held' ? ' sec' : ''}" href="${goto.href}">${goto.id ? `<i><img src="ui/relic_${goto.id}.webp" alt=""></i>` : ''}<div${goto.id ? '' : ' style="padding-left:8px"'}><b>${goto.b}</b><span>${esc(goto.s)}</span></div></a>
        <div class="ah">Archive<span>${r.archive.length} of ${D.RELICS.length}</span></div>
        <div class="sh">${D.RELICS.map((x) => { const has = r.archive.includes(x.id), tk = r.taken.includes(x.id); return `<button class="it ${has ? '' : tk ? 'tk' : x.id === p?.id ? 'nx' : 'no'}${news?.kind === 'won' && news.id === x.id ? ' new' : ''}" data-id="${x.id}" aria-label="${has || tk || x.id === p?.id ? esc(x.name) : 'Not won yet'}"><img src="ui/relic_${x.id}.webp" alt=""></button>`; }).join('')}</div>
        <a class="cont" href="?s=raids">Echo Raids<span>${raidLine()}</span></a>
        ${nx === 'timeline' ? '' : `<a class="cont" href="?s=${nx}">Continue the story<span>${esc(S.kicker)}</span></a>`}</div>
      <div class="dt"></div>`;
    tick(); on(i);
    const sh = root.querySelector<HTMLElement>('.sh')!, focus = root.querySelector<HTMLElement>('.it.new') ?? root.querySelector<HTMLElement>('.it.tk') ?? root.querySelector<HTMLElement>('.it.nx'); if (focus) sh.scrollLeft = focus.offsetLeft - sh.clientWidth / 2 + 35;
    const dt = root.querySelector<HTMLElement>('.dt')!;
    sh.addEventListener('click', (e) => { const b = (e.target as HTMLElement).closest<HTMLElement>('.it'); if (!b) return; const x = D.relic(b.dataset.id!)!, has = r.archive.includes(x.id), tk = r.taken.includes(x.id), nxt = p?.id === x.id;
      dt.className = 'dt on' + (has ? '' : ' lock');
      dt.innerHTML = `<img src="ui/relic_${x.id}.webp" alt=""><div><small>${x.era}</small><b>${has || tk || nxt ? esc(x.name) : 'Still cut from history'}</b><p>${has ? esc(x.line) : tk ? 'The Unturner has it. Hold a raid to win it back.' : nxt ? 'Hold the next raid and it is yours.' : 'Win back what came before it first.'}</p></div>`; e.stopPropagation(); });
    root.onclick = (e) => { if (!(e.target as HTMLElement).closest('.dt')) dt.classList.remove('on'); }; dt.onclick = () => dt.classList.remove('on');
  }
  function tick() { if (document.hidden) return;   // a background tab must not use up the news nobody saw
    if (D.raidDay() !== day) { news = null; draw(); return; } const t = root.querySelector('.tm'); if (t) t.textContent = D.until(D.raidEnds(day)); }
  draw(); setInterval(tick, 250); document.addEventListener('visibilitychange', () => { if (!document.hidden) tick(); });
  return { info };
}
