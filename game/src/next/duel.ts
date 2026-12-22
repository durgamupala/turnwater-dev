import { playSimple } from './bot';
import { RIVALS, TAP_SEND, type Plan } from './rival';

/* The two moments around a rival round, over the picture: who is attacking you, and the attack you send back.
   The rival is ours and says so. Nothing here touches the battle. */
const FACE = `'Deadstill','Barlow Condensed','Arial Narrow',sans-serif`, GOLD = '#ffd9a0', WHY: Record<string, string> = {
  'All the jets': 'More and more of them, faster and faster', 'Battalion waves': 'Soldiers at a run, under the jets', 'Tower gamble': 'Two whole towers. If he catches one, it is his',
};
const el = (css: string, html = '', tag = 'div') => { const d = document.createElement(tag); d.style.cssText = css; d.innerHTML = html; return d; };
const big = `font:800 40px/1 ${FACE};letter-spacing:1px;color:#fff;text-shadow:0 2px 10px #000`, small = `font:600 19px/1.25 ${FACE};letter-spacing:.4px;color:#dfe9ef;text-shadow:0 1px 6px #000`;
const slant = 'clip-path:polygon(10px 0,100% 0,calc(100% - 10px) 100%,0 100%)';

export class Duel {
  open = false; private box: HTMLElement | null = null;
  private close() { this.box?.remove(); this.box = null; this.open = false; }
  /** his name over the battlefield as the round begins. It never blocks a touch */
  card(plan: Plan) {
    this.close(); const r = RIVALS[0], b = this.box = el('position:fixed;left:0;right:0;bottom:16vh;z-index:20;pointer-events:none;text-align:center;padding:26px 16px;background:linear-gradient(transparent,rgba(6,10,16,.8) 25%,rgba(6,10,16,.8) 75%,transparent);transition:opacity .4s,transform .4s;opacity:0;transform:translateX(-30px)',
      `<div style="${small};color:#ff9a80">ATTACKS YOU</div><div style="${big}">${r.name.toUpperCase()}</div><div style="${small}">${plan.name}</div>`);
    document.body.append(b); requestAnimationFrame(() => { b.style.opacity = '1'; b.style.transform = 'none'; }); setTimeout(() => { b.style.opacity = '0'; }, 2300); setTimeout(() => b.remove(), 2800);
  }
  /** pick an attack, watch what it does to his bridge, go on */
  strike(round: number, next: () => void) {
    this.close(); this.open = true; const b = this.box = el('position:fixed;inset:0;z-index:30;display:flex;flex-direction:column;justify-content:flex-end;gap:12px;padding:20px 20px max(28px,env(safe-area-inset-bottom));background:linear-gradient(rgba(6,10,16,.25),rgba(6,10,16,.9) 45%);touch-action:manipulation',
      `<div style="${big};text-align:center">YOUR TURN</div><div style="${small};text-align:center;margin-bottom:6px">What do you throw at his bridge?</div>`);
    for (const p of TAP_SEND) {
      const c = el(`${slant};border:0;padding:15px 22px;text-align:left;background:#1d2a36;color:#fff;cursor:pointer`, `<span style="font:800 25px/1.05 ${FACE};color:${GOLD};display:block">${p.name.toUpperCase()}</span><span style="font:600 17px/1.25 ${FACE};color:#dfe9ef">${WHY[p.name]}</span>`, 'button');
      c.addEventListener('click', () => this.result(p, round, next)); b.append(c);
    }
    b.style.pointerEvents = 'none'; setTimeout(() => { b.style.pointerEvents = 'auto'; }, 450);   // the touch that opened this must not also choose
    document.body.append(b);
  }
  private result(p: Plan, round: number, next: () => void) {
    // his robot really plays your attack out. He learns: the same one twice in a row finds him ready
    let last = ''; try { last = localStorage.getItem('deadstill.sent') ?? ''; localStorage.setItem('deadstill.sent', p.name); } catch { /* private window */ }
    const knew = last === p.name, r = playSimple(Math.min(0.9, 0.24 + round * 0.05 + (knew ? 0.35 : 0)), round * 7 + p.name.length, { plan: p }), gone = r.lost ? 12 : 12 - r.panes; this.close(); this.open = true;
    const b = this.box = el('position:fixed;inset:0;z-index:30;display:flex;flex-direction:column;justify-content:flex-end;gap:14px;padding:20px 20px max(28px,env(safe-area-inset-bottom));background:linear-gradient(rgba(6,10,16,.25),rgba(6,10,16,.9) 45%);text-align:center', `<div style="${small};color:#ff9a80">HIS BRIDGE</div>`);
    const row = el('display:flex;gap:4px;justify-content:center'), bars = Array.from({ length: 12 }, () => el('flex:1;max-width:26px;height:34px;background:#bff0f3;transform:skewX(-10deg);transition:background .15s,transform .35s,opacity .35s')); row.append(...bars); b.append(row);
    const line = el(`${big};font-size:34px;min-height:70px;opacity:0;transition:opacity .3s`, r.lost ? 'YOU BROKE HIS BRIDGE' : (gone ? `YOU BROKE ${gone} OF 12` : 'HE STOPPED IT ALL') + (knew ? `<div style="${small};margin-top:6px">He expected it. Try another</div>` : '')); b.append(line);
    const go = el(`${slant};border:0;padding:16px;background:${GOLD};color:#0b0f15;font:800 27px/1 ${FACE};cursor:pointer;opacity:0;pointer-events:none;transition:opacity .3s`, 'NEXT BATTLE', 'button'); go.addEventListener('click', () => { this.close(); next(); }); b.append(go); document.body.append(b);
    const order = [5, 6, 4, 8, 2, 9, 7, 3, 10, 1, 11, 0], n = gone, each = Math.min(320, 1800 / Math.max(1, n));
    for (let i = 0; i < n; i++) setTimeout(() => { const q = bars[order[i]]; q.style.background = '#ff6a4a'; setTimeout(() => { q.style.opacity = '0.12'; q.style.transform = 'translateY(16px) skewX(-10deg)'; }, 130); }, 500 + i * each);
    setTimeout(() => { line.style.opacity = '1'; go.style.opacity = '1'; go.style.pointerEvents = 'auto'; }, 800 + n * each);
  }
}
