// The fight HUD (scrim, wave line, health, message, markers, buttons). Owned by the art director thread; fight.ts reads
// and writes f.el.* by these names every frame, so keep the names and the button actions.
import type { FightChapter } from './fight';
export function hud(css: Partial<CSSStyleDeclaration>, html = '', tag = 'div') { const d = document.createElement(tag); Object.assign(d.style, css); d.classList.add('fhud');
  /* the fight's HUD never shows through a card, even while the fight is paused under it (launch gate 22 Dec: the raid card) */
  if (!document.getElementById('fhud-css')) { const st = document.createElement('style'); st.id = 'fhud-css'; st.textContent = 'body:has(.fl:not(.white)) .fhud{visibility:hidden!important}'; document.head.append(st); } d.innerHTML = html; document.body.append(d); return d; }
export function buildHud(f: FightChapter) {
    const top = 'calc(env(safe-area-inset-top, 0px) + 14px)';
    f.el.scrim = hud({ position: 'fixed', left: '0', right: '0', top: '0', height: 'calc(env(safe-area-inset-top, 0px) + 130px)', background: 'linear-gradient(rgba(0,0,0,.55),rgba(0,0,0,0))', pointerEvents: 'none', zIndex: '4' });
    f.el.wave = hud({ position: 'fixed', left: '18px', top, color: '#fff', font: '700 15px system-ui', letterSpacing: '.02em', zIndex: '5', pointerEvents: 'none', textShadow: '0 1px 4px #000' });
    f.el.hpw = hud({ position: 'fixed', left: '18px', top: 'calc(env(safe-area-inset-top, 0px) + 40px)', width: '150px', height: '8px', borderRadius: '4px', background: 'rgba(255,255,255,.2)', zIndex: '5', pointerEvents: 'none', overflow: 'hidden' });
    f.el.hp = document.createElement('div'); Object.assign(f.el.hp.style, { height: '100%', width: '100%', background: '#ff5a36', transition: 'width .15s' }); f.el.hpw.append(f.el.hp);
    f.el.loops = hud({ position: 'fixed', left: '18px', top: 'calc(env(safe-area-inset-top, 0px) + 56px)', color: '#ffd98a', font: '600 13px system-ui', zIndex: '5', pointerEvents: 'none', textShadow: '0 1px 4px #000' });
    f.el.msg = hud({ position: 'fixed', left: '0', right: '0', top: '30%', textAlign: 'center', color: '#fff', font: '800 22px system-ui', letterSpacing: '.03em', zIndex: '5', pointerEvents: 'none', textShadow: '0 0 18px rgba(0,0,0,.9), 0 2px 4px #000', opacity: '0', transition: 'opacity .25s', padding: '0 18px' });
    f.el.arrow = hud({ position: 'fixed', left: '50%', top: '50%', width: '0', height: '0', borderLeft: '14px solid transparent', borderRight: '14px solid transparent', borderBottom: '26px solid #ff5a36', zIndex: '5', pointerEvents: 'none', display: 'none', filter: 'drop-shadow(0 0 6px #000)' });
    f.el.mark = hud({ position: 'fixed', left: '0', top: '0', width: '34px', height: '34px', marginLeft: '-17px', marginTop: '-17px', borderRadius: '50%', border: '2px solid rgba(150,200,255,.9)', boxShadow: '0 0 10px rgba(120,180,255,.8)', zIndex: '5', pointerEvents: 'none', display: 'none' });
    f.el.vig = hud({ position: 'fixed', inset: '0', pointerEvents: 'none', zIndex: '4', opacity: '0', background: 'radial-gradient(ellipse at center, rgba(0,0,0,0) 45%, rgba(150,10,0,.75) 100%)' });
    f.el.tint = hud({ position: 'fixed', inset: '0', pointerEvents: 'none', zIndex: '4', opacity: '0', background: 'rgba(120,170,255,.28)', mixBlendMode: 'screen' });
    const btn = (label: string, size: number, right: number, bottom: number, col: string) => { const b = hud({ position: 'fixed', right: `calc(env(safe-area-inset-right, 0px) + ${right}px)`, bottom: `calc(env(safe-area-inset-bottom, 0px) + ${bottom}px)`, width: `${size}px`, height: `${size}px`, borderRadius: '50%',
      border: `2px solid ${col}`, background: 'rgba(10,20,28,.45)', color: '#fff', font: `700 ${size > 80 ? 15 : 12}px system-ui`, zIndex: '6', touchAction: 'none', display: 'grid', placeItems: 'center', userSelect: 'none', webkitUserSelect: 'none' } as Partial<CSSStyleDeclaration>, label, 'button'); return b; };
    f.el.strike = btn('STRIKE', 96, 22, 26, 'rgba(255,255,255,.8)');
    f.el.freeze = btn('FREEZE', 70, 128, 34, 'rgba(150,200,255,.9)');
    f.el.rewind = btn('REWIND', 70, 40, 134, 'rgba(255,217,138,.9)');
    f.el.dodge = btn('DODGE', 62, 136, 124, 'rgba(255,255,255,.6)');
    f.el.combo = hud({ position: 'fixed', right: '24px', top: 'calc(env(safe-area-inset-top, 0px) + 66px)', color: '#ffd98a', font: '800 26px system-ui', zIndex: '5', pointerEvents: 'none', textShadow: '0 2px 6px #000', opacity: '0', transition: 'opacity .2s' });
    const on = (b: HTMLElement, f: () => void) => b.addEventListener('pointerdown', (e) => { e.stopPropagation(); e.preventDefault(); f(); });
    on(f.el.strike, () => f.strike()); on(f.el.freeze, () => f.freeze()); on(f.el.rewind, () => f.rewind()); on(f.el.dodge, () => f.dodge());
    addEventListener('keydown', (e) => { if (e.repeat) return; if (e.code === 'KeyF' || e.code === 'KeyJ') f.strike(); if (e.code === 'KeyG' || e.code === 'KeyK') f.freeze(); if (e.code === 'KeyR' || e.code === 'KeyL') f.rewind(); if (e.code === 'KeyC' || e.code === 'ControlLeft') f.dodge(); });
}
