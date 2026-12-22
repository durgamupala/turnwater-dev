// The Daily Rift's front end: the card before the fight, the live score while it runs, and the card after it (score,
// what was won back, share picture). Listens to the fight's own 'tw:fx' events, so it never touches the fight code.
//   score  a Hollow down +100, shattered +250, times the chain (kills within 4 s of each other, up to x5); a blow on you
//          breaks the chain. A fall takes the score back to the wave's start, less 500. Holding the fire: +2,000, plus
//          speed and lives.
import * as Net from '../net/raids';
import type { Place } from '../net/raids';
import { askBoard, dayBoard } from './raids';
import { overlay, close, esc } from './flow';
import { local } from './settings';
import * as D from '../fight/daily';
import { audio } from '../audio/audio';

const css = `
.rf .chip{display:inline-flex;align-items:center;gap:7px;margin-top:14px;padding:7px 14px;border-radius:999px;border:1px solid var(--line);background:var(--glass);font-size:13px;font-weight:650;color:var(--gold2)}
.rf.fl{overflow:auto;justify-content:safe center}
.rf .sc{margin-top:10px;font-size:clamp(46px,14vw,68px);line-height:1;font-weight:800;letter-spacing:-.01em;color:#fff6e4;font-variant-numeric:tabular-nums;text-shadow:0 4px 30px rgba(233,150,60,.45)}
.rf .nb{margin-top:8px;font-size:13px;font-weight:700;letter-spacing:.06em;color:var(--dim)}.rf .nb.hot{color:#ffb45e}
.rf .cols>div{display:flex;flex-direction:column;align-items:center}
.rf .ws{display:flex;gap:8px;margin-top:16px;justify-content:center}
.rf .ws div{min-width:84px;padding:9px 10px;border-radius:12px;background:rgba(255,255,255,.06);font-size:12px;color:#d8ccb4;line-height:1.4}.rf .ws b{display:block;font-size:14px;color:#fff6e4}
.rf .pz{display:flex;align-items:center;gap:14px;width:min(88vw,380px);margin-top:16px;padding:10px 14px 10px 10px;border-radius:18px;text-align:left;background:radial-gradient(circle at 48px 50%,rgba(233,160,80,.34),rgba(20,20,24,.72) 62%);border:1px solid rgba(255,220,160,.26)}
.rf .pz img{width:76px;height:76px;object-fit:contain;flex:none}.rf .pz small{display:block;font-size:11px;font-weight:700;color:var(--gold)}.rf .pz b{display:block;font-size:18px;color:#fff6e4;margin-top:1px}.rf .pz span{display:block;font-size:12.5px;line-height:1.35;color:#d8ccb4;margin-top:2px}
.rf .pz i{display:inline-flex;vertical-align:-3px;margin-right:6px;color:#ffb45e}.rf .pz i svg{width:11px;height:15px}
.rf.pop .pz img{animation:rfpop .7s .5s cubic-bezier(.2,1.6,.4,1) both}@keyframes rfpop{from{transform:scale(.2);opacity:0}to{transform:none;opacity:1}}.calm .rf.pop .pz img{animation:none}
.rf .b{margin-top:18px}.rf .b button.pri{color:#1b1307;background:linear-gradient(180deg,var(--gold2),var(--gold));border:0;font-size:16px;font-weight:700}
.rf .two{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.rfhud{position:fixed;z-index:5;pointer-events:none;top:calc(var(--sa-t) + 12px);right:calc(var(--sa-r) + 70px);text-align:right;color:#fff;text-shadow:0 1px 4px #000,0 0 12px rgba(0,0,0,.6);font-variant-numeric:tabular-nums}
.rfhud b{display:block;font-size:22px;line-height:1.1;font-weight:800}.rfhud i{display:block;font-style:normal;font-size:12px;font-weight:700;color:#ffd98a;min-height:15px}
.rfhud u{display:block;height:3px;margin:3px 0 0 auto;border-radius:3px;background:#ffb45e;width:0}
.rfhud em{display:block;font-style:normal;font-size:12px;font-weight:700;color:#c9d6e6;margin-top:3px}
.rfhud b.up{animation:rfup .22s ease-out}@keyframes rfup{40%{transform:scale(1.18);color:#ffd98a}}.calm .rfhud b.up{animation:none}
@media (orientation:landscape) and (max-height:500px){.rf .sc{font-size:54px}.rf .cols{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:0 34px;align-items:center;width:min(92vw,780px)}.rf .cols .pz,.rf .cols .b{width:100%}.rf .cols .pz{margin-top:0}.rf .cols .n{margin-top:0}.rf .cols .b{margin-top:12px}}
.rf .bd{min-height:44px;max-width:min(88vw,340px);margin-top:12px;padding:8px 18px;border-radius:14px;border:1px solid rgba(255,200,120,.45);background:rgba(58,38,14,.72);color:#ffe3b8;font:inherit;font-size:14px;font-weight:650}
`;
let styled = false;
function style() { if (styled) return; styled = true; const s = document.createElement('style'); s.textContent = css; document.head.append(s); }
const flame = '<svg viewBox="4 1 16 22" width="13" height="18" fill="currentColor" aria-hidden="true"><path d="M13 1.500c.6 4-1.500 5.800-3.600 8.100C7.300 11.800 5 14 5 17c0 3.400 3 5.800 7 5.800s7-2.500 7-6.200c0-3-1.600-4.900-2.700-6.600-.3 1.600-1 2.600-2.100 3.200.7-4.200.2-8.200-1.200-11.700z"/></svg>';
export const streakText = (n: number) => `${n} ${n === 1 ? 'raid' : 'raids'} held in a row`;
export { flame };

/** before the fight: what kind of night it is, what is at stake, whose score to beat */
export function rules(then: () => void) {
  style(); const N = D.nightOf(D.runDay), r = D.rift(), p = D.prize(r), held = D.isHeld(r, D.runDay), o = overlay('rf');
  const stake = held ? 'You have held this raid. Fight it again for a better score.' : p ? `${r.taken.includes(p.id) ? 'He took your' : 'Hold the fire and win the'} ${esc(p.name.toLowerCase())}${r.taken.includes(p.id) ? '. Win it back' : ''}.` : 'Your Archive is whole. Keep it that way.';
  o.innerHTML = `<div class="k">Daily Rift \u00b7 ${esc(D.dayLabel(D.runDay))}</div><h2>${esc(N.name)}</h2><p>${esc(N.line)}</p>
    ${D.beat ? `<div class="chip">Score to beat: ${D.n0(D.beat)}</div>` : r.dayBest ? `<div class="chip">Your best in this raid: ${D.n0(r.dayBest)}</div>` : ''}
    <div class="n">${stake}</div>${r.first === null ? '<div class="n">Strike with the axe and dodge the blows. Freeze one, then hit it: it shatters. Rewind undoes your last 4 seconds. If you fall, your past life fights beside you.</div>' : local.get('rift_rules') === '1' ? '' : '<div class="n">Kills close together build a chain, up to 5 times the score. A blow breaks it. Shattering a frozen Hollow scores most.</div>'}<div class="tap on">Tap to fight</div>`;
  let gone = false; const t0 = performance.now();
  o.addEventListener('pointerup', () => { if (gone || performance.now() - t0 < 350) return; gone = true; if (r.first !== null) local.set('rift_rules', '1'); close(o); then(); });
}

export class RiftScore {
  score = 0; chain = 0; wave = 0; loops: number[] = [0, 0, 0]; shatters = 0; topChain = 0;
  private mark = 0; private left = 0; private shown = 0; private paused = false; private told = 0; private last = performance.now(); private el = document.createElement('div'); private ended = false;
  private target = D.beat || D.rift().best;
  constructor() {
    style(); this.el.className = 'rfhud'; this.el.innerHTML = '<b>0</b><i></i><u></u><em></em>'; document.body.append(this.el);
    addEventListener('tw:fx', (e) => this.on((e as CustomEvent).detail)); addEventListener('tw:pause', () => { this.paused = true; }); addEventListener('tw:resume', () => { this.paused = false; });
    const tick = (t: number) => { const dt = Math.min(0.1, (t - this.last) / 1000); this.last = t; if (!this.paused) this.draw(dt); if (!this.ended) requestAnimationFrame(tick); }; requestAnimationFrame(tick);
  }
  private on(d: { id: string; wave?: number }) {
    if (this.ended) return;
    if (d.id === 'f_wave' && d.wave && d.wave !== this.wave) { this.wave = d.wave; this.mark = this.score; }
    else if (d.id === 'f_loop') { this.score = Math.max(0, this.mark - 500); this.mark = this.score; this.chain = 0; this.left = 0; if (this.wave) this.loops[this.wave - 1]++; }
    else if (d.id === 'f_hurt') { this.chain = 0; this.left = 0; }
    else if (d.id === 'f_kill' || d.id === 'f_shatter') {
      this.chain = Math.min(5, this.left > 0 ? this.chain + 1 : 1); this.topChain = Math.max(this.topChain, this.chain); this.left = 4; if (d.id === 'f_shatter') this.shatters++;
      this.score += (d.id === 'f_shatter' ? 250 : 100) * this.chain;
      const b = this.el.querySelector('b')!; b.classList.remove('up'); void b.offsetWidth; b.classList.add('up');
      if (this.target && !this.told && this.score > this.target) { this.told = 1; void audio.sfx('power_echo', { bus: 'power', gain: 0.6 }); }
    }
  }
  private draw(dt: number) {
    this.left = Math.max(0, this.left - dt); if (this.left === 0) this.chain = 0;
    this.shown += (this.score - this.shown) * Math.min(1, dt * 12); if (Math.abs(this.score - this.shown) < 2) this.shown = this.score;
    const [b, i, u, em] = Array.from(this.el.children) as HTMLElement[];
    b.textContent = D.n0(this.shown); i.textContent = this.chain > 1 ? `Chain \u00d7${this.chain}` : ''; u.style.width = this.chain > 1 ? `${this.left / 4 * 64}px` : '0';
    em.textContent = !this.target ? '' : this.told ? (D.beat ? 'You beat their score' : 'New best') : `${D.beat ? 'Beat' : 'Best'} ${D.n0(this.target)}`; em.style.color = this.told ? '#ffb45e' : '';
  }
  /** the run is over: add what holding, speed and spare lives are worth */
  end(outcome: string) {
    this.ended = true; this.el.remove(); const [r, loops, secs] = outcome.split('-'); const kept = r === 'kept';
    return { kept, total: this.score + D.bonus(kept, Number(loops), Number(secs)), secs: Number(secs), loops: Number(loops) };
  }
}

// ---------- the share picture ----------
const img = (src: string) => new Promise<HTMLImageElement | null>((ok) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = src; });
async function shareCard(res: D.Result, rs: RiftScore, secs: number): Promise<Blob | null> {
  const W = 1080, H = 1350, c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d')!;
  const [bg, mark, pz] = await Promise.all([img('ui/art_daily.webp').then((i) => i ?? img('ui/keyart_portrait.webp')), img('ui/wordmark.webp'), res.prize ? img(`ui/relic_${res.prize.id}.webp`) : null]);
  g.fillStyle = '#000'; g.fillRect(0, 0, W, H);
  if (bg) { const k = Math.max(W / bg.width, H / bg.height); g.drawImage(bg, (W - bg.width * k) / 2, (H - bg.height * k) / 2 + 96, bg.width * k, bg.height * k); }
  const sh = g.createLinearGradient(0, 0, 0, H); sh.addColorStop(0, 'rgba(6,8,11,.5)'); sh.addColorStop(0.2, 'rgba(6,8,11,0)'); sh.addColorStop(0.42, 'rgba(6,8,11,.2)'); sh.addColorStop(0.58, 'rgba(6,8,11,.75)'); sh.addColorStop(1, 'rgba(6,8,11,.95)'); g.fillStyle = sh; g.fillRect(0, 0, W, H);
  const F = '-apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI",Roboto,system-ui,sans-serif';
  const T = (s: string, y: number, px: number, w: number, col: string, x = W / 2, al: CanvasTextAlign = 'center') => { g.font = `${w} ${px}px ${F}`; g.fillStyle = col; g.textAlign = al; g.fillText(s, x, y); };
  g.shadowColor = 'rgba(0,0,0,.8)'; g.shadowBlur = 24;
  if (mark) { const w = 560, h = w * mark.height / mark.width; g.drawImage(mark, (W - w) / 2, 84, w, h); }
  T(`Daily Rift, ${D.dayLabel(D.runDay)}`, 236, 38, 600, '#e9c98f');
  T(D.nightOf(D.runDay).name, 700, 74, 750, '#fff6e4');
  T(D.n0(res.score), 868, 168, 800, '#ffffff');
  T(res.kept ? `Fire held in ${Math.floor(secs / 60)}:${String(secs % 60).padStart(2, '0')}` : 'The Hollow took the fire', 936, 40, 600, '#ffd98a');
  g.shadowBlur = 0; const bw = 300, gap = 24, x0 = (W - bw * 3 - gap * 2) / 2;
  for (let k = 0; k < 3; k++) { const x = x0 + k * (bw + gap); g.fillStyle = 'rgba(255,255,255,.09)'; g.beginPath(); g.roundRect(x, 984, bw, 116, 22); g.fill();
    T(`Wave ${k + 1}`, 1032, 30, 600, '#d8ccb4', x + bw / 2); T(waveWord(rs, k, res.kept), 1076, 34, 700, '#fff6e4', x + bw / 2); }
  if (pz && res.prize) { g.drawImage(pz, x0, 1130, 150, 150); T(`Won back: ${res.prize.name}`, 1200, 38, 700, '#fff6e4', x0 + 178, 'left'); T(streakText(res.streak), 1250, 32, 600, '#ffb45e', x0 + 178, 'left'); }
  else T(res.streak ? streakText(res.streak) : 'Can you hold it?', 1215, 38, 650, '#ffb45e');
  T(location.host.includes('localhost') ? 'turnwater.app' : location.host, 1316, 30, 600, 'rgba(255,246,228,.7)');
  return new Promise((ok) => c.toBlob(ok, 'image/jpeg', 0.9));
}
const waveWord = (rs: RiftScore, k: number, kept: boolean) => { const n = rs.loops[k]; if (!kept && rs.wave === k + 1) return 'Fell'; if (rs.wave < k + 1) return 'Not reached'; return n === 0 ? 'Clean' : `${n} ${n === 1 ? 'life' : 'lives'} lost`; };

/** after the fight */
export function finish(rs: RiftScore, outcome: string) {
  style(); const e = rs.end(outcome), res = D.record(D.runDay, e.total, e.kept), N = D.nightOf(D.runDay), o = overlay('rf pop'); o.id = 'flEnd';
  const beatMsg = D.beat ? (e.total > D.beat ? `You beat ${D.n0(D.beat)}` : `${D.n0(D.beat - e.total)} short of ${D.n0(D.beat)}`) : res.newBest ? 'New best score' : `Your best: ${D.n0(D.rift().best)}`;
  const open = D.raidDay() === D.runDay;
  o.innerHTML = `<div class="cols"><div><div class="k">Daily Rift \u00b7 ${esc(N.name)}</div><h2>${e.kept ? 'The fire held' : 'He took the fire'}</h2>
    <div class="sc">0</div><div class="nb${(D.beat ? e.total > D.beat : res.newBest) ? ' hot' : ''}">${beatMsg}</div>
    <div class="ws">${[0, 1, 2].map((k) => `<div>Wave ${k + 1}<b>${waveWord(rs, k, e.kept)}</b></div>`).join('')}</div>${Net.on ? '<button class="bd" type="button">Put your score on today\u2019s board</button>' : ''}</div>
    <div>${res.prize ? `<div class="pz"><img src="ui/relic_${res.prize.id}.webp" alt=""><div><small>Won back for your Archive</small><b>${esc(res.prize.name)}</b><span><i>${flame}</i>${streakText(res.streak)}</span></div></div>`
      : res.firstHold ? `<div class="chip">${flame}${streakText(res.streak)}</div>`
      : !e.kept && open && !D.isHeld(D.rift()) ? `<div class="n">The raid is still open for <b class="tm">${D.until(D.raidEnds(D.runDay))}</b>. Hold the fire before then, or he takes something from your Archive.</div>` : ''}
    <div class="b"><button class="pri" data-a="${e.kept ? 'share' : 'again'}">${e.kept ? 'Share your score' : 'Try again'}</button>
      <div class="two"><button data-a="${e.kept ? 'again' : 'share'}">${e.kept ? 'Fight again' : 'Share'}</button><a href="?s=timeline">Your timeline</a></div></div></div></div>`;
  // the day's board (net/raids.ts): your first score goes up only when you say so, later ones by themselves
  const bd = o.querySelector<HTMLButtonElement>('.bd');
  if (bd) { let day: Place[] | null = null; const send = async () => { bd.textContent = 'Finding your place\u2026'; bd.disabled = true;
      try { day = await Net.score(D.runDay, e); const me = day.find((x) => x.me)!; bd.textContent = `Number ${D.n0(me.rank)} of ${D.n0(me.of)} today. See the board`; } catch (err) { bd.textContent = `${Net.why(err)} Tap to try again`; } bd.disabled = false; };
    if (Net.known()) void send();
    bd.addEventListener('click', () => { if (day) dayBoard(N.name, day); else if (Net.known()) void send(); else askBoard(() => void send()); }); }
  const sc = o.querySelector<HTMLElement>('.sc')!; const t0 = performance.now();
  const count = (t: number) => { const k = Math.min(1, (t - t0) / 1100), s = 1 - (1 - k) ** 3; sc.textContent = D.n0(e.total * s); if (k < 1) requestAnimationFrame(count); }; requestAnimationFrame(count);
  const tm = o.querySelector<HTMLElement>('.tm'); if (tm) setInterval(() => { tm.textContent = D.until(D.raidEnds(D.runDay)); }, 1000);
  o.querySelector('[data-a=again]')!.addEventListener('click', () => { location.href = `?s=daily${D.beat ? `&d=${D.runDay}&beat=${D.beat}` : ''}`; });
  // the picture is made now: phones only open the share sheet straight from the tap, with no waiting in between
  let file: File | null = null; void shareCard(res, rs, e.secs).then((b) => { if (b) file = new File([b], 'turnwater-daily-rift.jpg', { type: 'image/jpeg' }); (window as any).__shareFile = file; });
  const btn = o.querySelector<HTMLElement>('[data-a=share]')!; const label = btn.textContent!;
  btn.addEventListener('click', async () => {
    const text = `${N.name}: ${D.n0(e.total)} in today\u2019s Turnwater rift. Same waves for everyone. Beat me.`, link = D.shareUrl(e.total);
    const said = (s: string) => { btn.textContent = s; setTimeout(() => { btn.textContent = label; }, 2200); };
    try {
      if (file && navigator.canShare?.({ files: [file] })) { await navigator.share({ files: [file], text: `${text} ${link}` }); return; }
      if (navigator.share) { await navigator.share({ text, url: link }); return; }
      await navigator.clipboard.writeText(`${text} ${link}`); said('Link copied');
    } catch (err) { if ((err as Error)?.name !== 'AbortError') said('Couldn\u2019t share'); }
  });
}
