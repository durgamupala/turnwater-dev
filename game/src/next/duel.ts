import type { Plan } from './rival';
import { PERKS, TOP, type Perk } from './perks';
import { FULL, type Sent, type Strike } from './strike';

/* The two moments around a rival round, over the picture: who is attacking you, and the attack you send back.
   The rival is ours and says so. Nothing here touches the battle. */
const FACE = `'Deadstill','Barlow Condensed','Arial Narrow',sans-serif`, GOLD = '#ffd9a0';
const WORD: Record<Sent, string> = { jet: 'JET', charge: 'SOLDIERS', train: 'TRAIN', volley: 'GUNS', tower: 'TOWER' };
const man = (x: number) => `<circle cx="${x}" cy="9" r="4"/><path d="M${x - 5} 15h10l1 9h-3v7h-6v-7h-3z"/><path d="M${x + 5} 4h1.6v17h-1.6z"/>`;
const ICON: Record<Sent, string> = {
  jet: '<path d="M46 17 32 13.5 20 2h-5l5 11.5H9L4 9H1l3 8-3 8h3l5-4.500h11L15 32h5l12-11.500z"/>', charge: man(10) + man(24) + man(38),
  volley: '<path d="M2 24l26-13 4 8L8 31zM30 9l5-2 4 8-5 2z"/><circle cx="15" cy="27" r="6"/><circle cx="44" cy="5" r="3"/>',
  train: '<path d="M4 6h15v4h14V4h5v6h4c3 0 4 3 4 6v8H2V9zM8 10v6h8v-6z" fill-rule="evenodd"/><circle cx="11" cy="28" r="4"/><circle cx="23" cy="28" r="4"/><circle cx="36" cy="28" r="4"/>', tower: '<path d="M24 0l4 7v4h4v6h3v17H13V17h3v-6h4V7zM22 14v5h4v-5zM17 22v4h3v-4zM28 22v4h3v-4z" fill-rule="evenodd"/>',
};
const POWER: Record<Perk, string> = {
  twin: '<path d="M2 10h22V3l12 11-12 11v-7H2zM20 24h12v-5l12 9-12 9v-5H20z"/>', heavy: '<path d="M12 4h24v12H27v20h-6V16h-9z"/>', quake: '<path d="M24 14l3 6 7 2-7 2-3 6-3-6-7-2 7-2zM8 6l3 2C5 16 5 28 11 36l-3 2C0 28 0 16 8 6zM40 6l-3 2c6 8 6 20 0 28l3 2c8-10 8-22 0-32z"/>',
  shield: '<path d="M24 2l16 5v12c0 9-7 16-16 20C15 35 8 28 8 19V7z"/>', mend: '<path d="M19 4h10v11h11v10H29v11H19V25H8V15h11z"/>', cold: '<path d="M10 3h28v5c0 6-6 9-10 12 4 3 10 6 10 12v5H10v-5c0-6 6-9 10-12C16 17 10 14 10 8z"/>',
};
const el = (css: string, html = '', tag = 'div') => { const d = document.createElement(tag); d.style.cssText = css; d.innerHTML = html; return d; };
const big = `font:800 40px/1 ${FACE};letter-spacing:1px;color:#fff;text-shadow:0 2px 10px #000`, small = `font:600 19px/1.25 ${FACE};letter-spacing:.4px;color:#dfe9ef;text-shadow:0 1px 6px #000`;
const slant = 'clip-path:polygon(10px 0,100% 0,calc(100% - 10px) 100%,0 100%)';

export class Duel {
  open = false; private box: HTMLElement | null = null;
  clear() { this.close(); }
  private close() { this.box?.remove(); this.box = null; this.open = false; }
  /** his name over the battlefield as the round begins. It never blocks a touch */
  card({ rival: r, plan }: { rival: { name: string }; plan: Plan }, kick = 'ATTACKS YOU', /** his army is the one you sent him */ army?: Partial<Record<Sent, number>>) {
    this.close(); const b = this.box = el('position:fixed;left:0;right:0;top:13vh;z-index:20;pointer-events:none;text-align:center;padding:26px 16px;background:linear-gradient(transparent,rgba(6,10,16,.8) 25%,rgba(6,10,16,.8) 75%,transparent);transition:opacity .4s,transform .4s;opacity:0;transform:translateX(-30px)',
      `<div style="${small};color:#ff9a80">${kick}</div><div style="${big}">${r.name.toUpperCase()}</div><div style="${small}">${army ? 'You sent these. Now they are his' : plan.name}</div>${army ? `<div style="display:flex;gap:16px;justify-content:center;margin-top:12px">${(Object.keys(army) as Sent[]).map((k) => `<span style="display:flex;align-items:center;gap:5px;font:800 24px/1 ${FACE};color:#fff"><svg viewBox="0 0 48 34" width="42" height="30" fill="#ff9a80">${ICON[k]}</svg>${army[k]}</span>`).join('')}</div>` : ''}`);
    document.body.append(b); requestAnimationFrame(() => { b.style.opacity = '1'; b.style.transform = 'none'; const more = army ? 900 : 0; setTimeout(() => { b.style.opacity = '0'; }, 2300 + more); setTimeout(() => b.remove(), 2800 + more); });   // counted from the first picture, however long loading took
  }
  /** a line of words over the ride to the bridge */
  word(w: [string, string] | null) { const key = w ? w.join('|') : ''; if (key === this.said) return; this.said = key; this.line?.remove(); this.line = null; if (!w) return; this.line = el('position:fixed;left:0;right:0;bottom:max(40px,env(safe-area-inset-bottom));z-index:19;pointer-events:none;text-align:center;padding:40px 20px 0;', `<div style="${big};font-size:32px">${w[0]}</div><div style="${small};margin-top:10px;color:${GOLD}">${w[1]}</div>`); document.body.append(this.line); }
  private line: HTMLElement | null = null; private said = '';
  /** what you sent him, coming back: each sign counts down as it comes */
  tally(n: Partial<Record<Sent, number>> | null) {
    if (!n) { this.sum?.remove(); this.sum = null; this.was = ''; return; }
    const key = JSON.stringify(n); if (key === this.was) return; this.was = key; if (!this.sum) { this.sum = el('position:fixed;left:0;right:0;top:calc(env(safe-area-inset-top) + 84px);z-index:19;pointer-events:none;display:flex;flex-direction:column;align-items:center;gap:5px'); document.body.append(this.sum); }
    const K = Object.keys(n) as Sent[], any = K.some((k) => n[k]); /* one thin line under the two bars: the sky below it is where things come from */ this.sum.innerHTML = any ? `<div style="display:flex;gap:12px;padding:3px 10px;background:rgba(6,10,16,.5)">${K.map((k) => `<span style="display:flex;align-items:center;gap:3px;font:800 16px/1 ${FACE};color:#fff;opacity:${n[k] ? 1 : 0.3}"><svg viewBox="0 0 48 34" width="24" height="17" fill="#ff9a80">${ICON[k]}</svg>${n[k]}</span>`).join('')}</div>` : `<div style="font:800 16px/1 ${FACE};letter-spacing:1px;color:#ff9a80;background:rgba(6,10,16,.5);padding:4px 10px">AND ALL OF IT AGAIN</div>`;
  }
  private sum: HTMLElement | null = null; private was = '';
  /** the four things you can send, along the bottom, and the strength you spend on them */
  deck(strike: Strike, who: string, first: boolean, /** cards your people have just made */ fresh: Sent[] = []) {
    this.close(); this.open = false; const b = this.box = el('position:fixed;left:0;right:0;bottom:0;z-index:20;padding:26px 12px max(16px,env(safe-area-inset-bottom));background:linear-gradient(transparent,rgba(6,10,16,.78) 40%);touch-action:none;-webkit-user-select:none;user-select:none');
    const say = el(`${big};font-size:30px;text-align:center;margin-bottom:12px;transition:opacity .4s`, `BREAK ${who.toUpperCase()}'S BRIDGE`), pips = el('display:flex;gap:4px;margin:0 6px 10px;position:relative'), P = Array.from({ length: FULL }, () => { const q = el('flex:1;height:13px;background:rgba(255,217,160,.18);transform:skewX(-14deg);overflow:hidden', `<i style="display:block;height:100%;width:0;background:${GOLD}"></i>`); pips.append(q); return q.firstChild as HTMLElement; });
    const row = el('display:flex;gap:7px'), C = strike.deck.map((k) => {
      const word = k === 'jet' && strike.made.pairs ? 'JETS' : k === 'train' && strike.made.plated ? 'ARMOUR' : WORD[k]; const c = el('flex:1;min-width:0;border:0;border-radius:3px;padding:9px 0 8px;background:#1d2a36;color:#fff;position:relative;touch-action:none;transition:transform .08s,filter .15s,opacity .15s', `<svg viewBox="0 0 48 34" width="54" height="38" fill="#fff" style="display:block;margin:0 auto 4px">${ICON[k]}</svg><span style="font:800 17px/1 ${FACE};letter-spacing:.5px" class="w">${word}</span><b style="position:absolute;top:-9px;right:4px;width:25px;height:25px;border-radius:50%;background:${GOLD};color:#0b0f15;font:800 18px/25px ${FACE}">${strike.cost(k)}</b>${fresh.includes(k) ? `<em style="position:absolute;top:-9px;left:4px;padding:3px 6px;background:#fff;color:#0b0f15;font:800 14px/1 ${FACE};border-radius:2px">NEW</em>` : ''}<i class="r" style="position:absolute;inset:0;background:rgba(6,10,16,.72);transform-origin:bottom;transform:scaleY(0);border-radius:3px"></i>`, 'button');
      c.addEventListener('pointerdown', (e) => { e.preventDefault(); if (strike.send(k)) { c.style.transform = 'scale(.92)'; setTimeout(() => { c.style.transform = ''; }, 120); say.style.opacity = '0'; } else c.animate([{ transform: 'translateX(-4px)' }, { transform: 'translateX(4px)' }, { transform: 'none' }], 160); }); row.append(c); return { k, c, word };
    });
    b.append(say, pips, row); document.body.append(b);
    this.tick = () => { const e = strike.energy; P.forEach((q, i) => { q.style.width = `${Math.max(0, Math.min(1, e - i)) * 100}%`; }); const pulse = first && !strike.sent ? 0.5 + 0.5 * Math.sin(performance.now() / 160) : 0; for (const { k, c, word } of C) { const on = strike.can(k), w = strike.busy(k) ? k === 'charge' ? 'RUNNING' : 'FALLING' : word, t = c.querySelector('.w') as HTMLElement; if (t.textContent !== w) { t.textContent = w; t.style.fontSize = w === word ? (strike.deck.length > 4 ? '15px' : '17px') : '13px'; } (c.querySelector('.r') as HTMLElement).style.transform = `scaleY(${strike.wait[k] / strike.reload(k)})`; c.style.opacity = on || strike.wait[k] > 0 ? '1' : '0.45'; c.style.boxShadow = on ? `0 0 0 ${2 + (k === 'jet' ? pulse * 4 : 0)}px ${GOLD}` : 'none'; } };
  }
  /** called every frame while the deck is out */ tick: () => void = () => {};
  /** how it went */
  outcome(gone: number, broke: boolean, caught: boolean, who: string, next: () => void, on = 'NEXT BATTLE', sent: Partial<Record<Sent, number>> = {}) {
    this.close(); this.open = true; this.tick = () => {}; const b = this.box = el('position:fixed;inset:0;z-index:30;display:flex;flex-direction:column;justify-content:flex-end;gap:12px;padding:20px 20px max(40px,env(safe-area-inset-bottom));background:linear-gradient(transparent 30%,rgba(6,10,16,.9) 72%);text-align:center;pointer-events:none',
      `<div style="${big};color:${broke ? GOLD : '#fff'}">${broke ? 'HIS BRIDGE IS GONE' : caught ? 'YOUR GATE FELL' : `YOU BROKE ${gone} OF 9`}</div><div style="${small};margin-bottom:6px">${broke ? `${who} comes back tomorrow with everything you sent<div style="display:flex;gap:18px;justify-content:center;margin-top:12px">${(Object.keys(sent) as Sent[]).map((k) => `<span style="display:flex;align-items:center;gap:6px;font:800 22px/1 ${FACE};color:#ff9a80"><svg viewBox="0 0 48 34" width="40" height="28" fill="#ff9a80">${ICON[k]}</svg>${sent[k]}</span>`).join('')}</div>` : `${caught ? 'He threw it all back. Send things together' : 'Save up, then send things together'}<br>${who} comes back tomorrow with what you sent`}</div>`);
    const mk = (t: string, on: string, f: () => void) => { const go = el(`${slant};border:0;padding:16px;background:${on};color:${on === GOLD ? '#0b0f15' : '#fff'};font:800 26px/1 ${FACE};cursor:pointer`, t, 'button'); go.addEventListener('click', () => { this.close(); f(); }); b.append(go); };
    if (!broke) mk('TRY AGAIN', GOLD, this.again); mk(broke ? 'TAKE YOUR PRIZE' : on, broke ? GOLD : '#2a3a49', next); document.body.append(b); setTimeout(() => { b.style.pointerEvents = 'auto'; }, 500);
  }
  /** two powers side by side; one touch takes one */
  pick(two: Perk[], have: Partial<Record<Perk, number>>, done: (k: Perk) => void) {
    this.close(); this.open = true; this.tick = () => {}; const b = this.box = el('position:fixed;inset:0;z-index:30;display:flex;flex-direction:column;justify-content:center;gap:16px;padding:20px 16px max(28px,env(safe-area-inset-bottom));background:rgba(6,10,16,.8);text-align:center;pointer-events:none', `<div style="${big}">TAKE ONE</div>`);
    const row = el('display:flex;gap:12px'); let taken = false; for (const k of two) {
      const n = have[k] ?? 0, c = el(`flex:1;min-width:0;border:0;border-radius:4px;padding:22px 10px 18px;background:#1d2a36;box-shadow:0 0 0 2px ${GOLD};color:#fff;cursor:pointer;touch-action:manipulation;transition:transform .15s,opacity .2s`, `<svg viewBox="0 0 48 40" width="84" height="70" fill="${GOLD}" style="display:block;margin:0 auto 14px">${POWER[k]}</svg><div style="font:800 25px/1 ${FACE};letter-spacing:.5px">${PERKS[k].name}</div><div style="${small};min-height:72px;margin:10px 0 12px">${PERKS[k].does[n]}</div><div style="display:flex;gap:5px;justify-content:center">${Array.from({ length: TOP }, (_, i) => `<i style="width:22px;height:7px;transform:skewX(-14deg);background:${i <= n ? GOLD : 'rgba(255,217,160,.2)'}"></i>`).join('')}</div>`, 'button');
      c.addEventListener('click', () => { if (taken) return; taken = true; c.style.transform = 'scale(1.06)'; for (const o of Array.from(row.children) as HTMLElement[]) if (o !== c) o.style.opacity = '0'; setTimeout(() => { this.close(); done(k); }, 420); }); row.append(c); }
    b.append(row); document.body.append(b); setTimeout(() => { b.style.pointerEvents = 'auto'; }, 500);
  }
  again: () => void = () => {};
}
