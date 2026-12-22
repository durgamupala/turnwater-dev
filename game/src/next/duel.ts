import { type Plan, type Rival } from './rival';
import { COST, FULL, type Sent, type Strike } from './strike';

/* The two moments around a rival round, over the picture: who is attacking you, and the attack you send back.
   The rival is ours and says so. Nothing here touches the battle. */
const FACE = `'Deadstill','Barlow Condensed','Arial Narrow',sans-serif`, GOLD = '#ffd9a0';
const WORD: Record<Sent, string> = { jet: 'JET', charge: 'SOLDIERS', train: 'TRAIN', tower: 'TOWER' };
const man = (x: number) => `<circle cx="${x}" cy="9" r="4"/><path d="M${x - 5} 15h10l1 9h-3v7h-6v-7h-3z"/><path d="M${x + 5} 4h1.6v17h-1.6z"/>`;
const ICON: Record<Sent, string> = {
  jet: '<path d="M46 17 32 13.5 20 2h-5l5 11.5H9L4 9H1l3 8-3 8h3l5-4.500h11L15 32h5l12-11.500z"/>', charge: man(10) + man(24) + man(38),
  train: '<path d="M4 6h15v4h14V4h5v6h4c3 0 4 3 4 6v8H2V9zM8 10v6h8v-6z" fill-rule="evenodd"/><circle cx="11" cy="28" r="4"/><circle cx="23" cy="28" r="4"/><circle cx="36" cy="28" r="4"/>', tower: '<path d="M24 0l4 7v4h4v6h3v17H13V17h3v-6h4V7zM22 14v5h4v-5zM17 22v4h3v-4zM28 22v4h3v-4z" fill-rule="evenodd"/>',
};
const el = (css: string, html = '', tag = 'div') => { const d = document.createElement(tag); d.style.cssText = css; d.innerHTML = html; return d; };
const big = `font:800 40px/1 ${FACE};letter-spacing:1px;color:#fff;text-shadow:0 2px 10px #000`, small = `font:600 19px/1.25 ${FACE};letter-spacing:.4px;color:#dfe9ef;text-shadow:0 1px 6px #000`;
const slant = 'clip-path:polygon(10px 0,100% 0,calc(100% - 10px) 100%,0 100%)';

export class Duel {
  open = false; private box: HTMLElement | null = null;
  clear() { this.close(); }
  private close() { this.box?.remove(); this.box = null; this.open = false; }
  /** his name over the battlefield as the round begins. It never blocks a touch */
  card({ rival: r, plan }: { rival: Rival; plan: Plan }) {
    this.close(); const b = this.box = el('position:fixed;left:0;right:0;bottom:16vh;z-index:20;pointer-events:none;text-align:center;padding:26px 16px;background:linear-gradient(transparent,rgba(6,10,16,.8) 25%,rgba(6,10,16,.8) 75%,transparent);transition:opacity .4s,transform .4s;opacity:0;transform:translateX(-30px)',
      `<div style="${small};color:#ff9a80">ATTACKS YOU</div><div style="${big}">${r.name.toUpperCase()}</div><div style="${small}">${plan.name}</div>`);
    document.body.append(b); requestAnimationFrame(() => { b.style.opacity = '1'; b.style.transform = 'none'; }); setTimeout(() => { b.style.opacity = '0'; }, 2300); setTimeout(() => b.remove(), 2800);
  }
  /** the four things you can send, along the bottom, and the strength you spend on them */
  deck(strike: Strike, who: string, first: boolean) {
    this.close(); this.open = false; const b = this.box = el('position:fixed;left:0;right:0;bottom:0;z-index:20;padding:26px 12px max(16px,env(safe-area-inset-bottom));background:linear-gradient(transparent,rgba(6,10,16,.78) 40%);touch-action:none;-webkit-user-select:none;user-select:none');
    const say = el(`${big};font-size:30px;text-align:center;margin-bottom:12px;transition:opacity .4s`, `BREAK ${who.toUpperCase()}'S BRIDGE`), pips = el('display:flex;gap:4px;margin:0 6px 10px;position:relative'), P = Array.from({ length: FULL }, () => { const q = el('flex:1;height:13px;background:rgba(255,217,160,.18);transform:skewX(-14deg);overflow:hidden', `<i style="display:block;height:100%;width:0;background:${GOLD}"></i>`); pips.append(q); return q.firstChild as HTMLElement; });
    const row = el('display:flex;gap:7px'), C = (Object.keys(COST) as Sent[]).map((k) => {
      const c = el('flex:1;border:0;border-radius:3px;padding:9px 0 8px;background:#1d2a36;color:#fff;position:relative;touch-action:none;transition:transform .08s,filter .15s,opacity .15s', `<svg viewBox="0 0 48 34" width="54" height="38" fill="#fff" style="display:block;margin:0 auto 4px">${ICON[k]}</svg><span style="font:800 17px/1 ${FACE};letter-spacing:.5px" class="w">${WORD[k]}</span><b style="position:absolute;top:-9px;right:4px;width:25px;height:25px;border-radius:50%;background:${GOLD};color:#0b0f15;font:800 18px/25px ${FACE}">${COST[k]}</b>`, 'button');
      c.addEventListener('pointerdown', (e) => { e.preventDefault(); if (strike.send(k)) { c.style.transform = 'scale(.92)'; setTimeout(() => { c.style.transform = ''; }, 120); say.style.opacity = '0'; } else c.animate([{ transform: 'translateX(-4px)' }, { transform: 'translateX(4px)' }, { transform: 'none' }], 160); }); row.append(c); return { k, c };
    });
    b.append(say, pips, row); document.body.append(b);
    this.tick = () => { const e = strike.energy; P.forEach((q, i) => { q.style.width = `${Math.max(0, Math.min(1, e - i)) * 100}%`; }); const pulse = first && !strike.sent ? 0.5 + 0.5 * Math.sin(performance.now() / 160) : 0; for (const { k, c } of C) { const on = strike.can(k), w = strike.busy(k) ? k === 'charge' ? 'RUNNING' : 'FALLING' : WORD[k], t = c.querySelector('.w') as HTMLElement; if (t.textContent !== w) { t.textContent = w; t.style.fontSize = w === WORD[k] ? '17px' : '13px'; } c.style.opacity = on ? '1' : '0.45'; c.style.boxShadow = on ? `0 0 0 ${2 + (k === 'jet' ? pulse * 4 : 0)}px ${GOLD}` : 'none'; } };
  }
  /** called every frame while the deck is out */ tick: () => void = () => {};
  /** how it went */
  outcome(gone: number, broke: boolean, caught: boolean, who: string, next: () => void) {
    this.close(); this.open = true; this.tick = () => {}; const b = this.box = el('position:fixed;inset:0;z-index:30;display:flex;flex-direction:column;justify-content:flex-end;gap:12px;padding:20px 20px max(40px,env(safe-area-inset-bottom));background:linear-gradient(transparent 30%,rgba(6,10,16,.9) 72%);text-align:center;pointer-events:none',
      `<div style="${big};color:${broke ? GOLD : '#fff'}">${broke ? 'HIS BRIDGE IS GONE' : caught ? 'YOUR GATE FELL' : `YOU BROKE ${gone} OF 9`}</div><div style="${small};margin-bottom:6px">${broke ? `${who} will want revenge` : caught ? 'He threw it all back. Send things together' : 'Save up, then send things together'}</div>`);
    const mk = (t: string, on: string, f: () => void) => { const go = el(`${slant};border:0;padding:16px;background:${on};color:${on === GOLD ? '#0b0f15' : '#fff'};font:800 26px/1 ${FACE};cursor:pointer`, t, 'button'); go.addEventListener('click', () => { this.close(); f(); }); b.append(go); };
    if (!broke) mk('TRY AGAIN', GOLD, this.again); mk('NEXT BATTLE', broke ? GOLD : '#2a3a49', next); document.body.append(b); setTimeout(() => { b.style.pointerEvents = 'auto'; }, 500);
  }
  again: () => void = () => {};
}
