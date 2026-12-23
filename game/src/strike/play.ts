import * as THREE from 'three';
import { ss, V } from '../proof/common';
import { CUT, FLY, OVER, TOLD, type Events } from './events';

export type How = 'held' | 'thrown' | 'caught' | 'back' | 'lost';
/** the tale is told by story time; this is the hand on its clock, and the three taps that are yours: throw, stop, throw back */
export function play(o: { draw: (t: number) => { calls: number; triangles: number }; hero: (dt: number, t: number, how: How, due: boolean, since: number) => void; glow: (p: THREE.Vector3, k: number) => void; ev: Events; cam: THREE.PerspectiveCamera; TI: number; shot: boolean; at?: number; info?: () => string }) {
  for (const [w, f] of [['600', 'bc600'], ['800', 'bc800']]) { const x = new FontFace('Strike', `url(next/font/${f}.woff2)`, { weight: w }); void x.load().then(() => (document.fonts as unknown as Set<FontFace>).add(x)).catch(() => {}); }
  const css = document.createElement('style'); css.textContent = `#ui{position:fixed;inset:0;pointer-events:none;font-family:Strike,"Arial Narrow",Arial,sans-serif;color:#fff;text-align:center;user-select:none;-webkit-user-select:none}
#cap{position:absolute;left:0;right:0;top:calc(env(safe-area-inset-top) + 5.5vh);font-weight:800;letter-spacing:.02em;font-size:clamp(36px,13vw,66px);line-height:1;text-shadow:0 2px 0 #0009,0 0 24px #000d}#cap small{display:block;font-weight:600;font-size:.44em;margin-top:.3em;letter-spacing:.03em}
#shade{position:absolute;left:0;right:0;top:0;height:26vh;background:linear-gradient(#000a,#0000);opacity:0;transition:opacity .12s}#ring{position:absolute;width:116px;height:116px;margin:-58px 0 0 -58px;border-radius:50%;border:4px solid #fff;box-shadow:0 0 0 2px #0006,0 0 22px #7fd4ff}#ring i{position:absolute;inset:-4px;border-radius:50%;border:5px solid #ff5a3c}#blk{position:absolute;inset:0;background:#070a0d;opacity:0}#wave{position:absolute;width:40px;height:40px;margin:-20px 0 0 -20px;border-radius:50%;border:2px solid #aee6ff;box-shadow:0 0 14px #4fb8ff,inset 0 0 14px #4fb8ff;opacity:0}`; document.head.append(css);
  const ui = document.createElement('div'); ui.id = 'ui'; ui.innerHTML = '<div id="shade"></div><div id="wave"></div><div id="ring" hidden><i></i></div><div id="blk"></div><div id="cap"></div>'; document.body.append(ui); const $ = (k: string) => ui.querySelector('#' + k) as HTMLElement, note = o.info ? document.createElement('div') : null; if (note) { note.id = 'n'; document.body.append(note); }
  const HOLD = .3, S = { t: HOLD, real: 0, state: 'held' as How, since: 0, pace: .05, /** tests on slow machines: this many steps to one picture */ fast: 1 }, HANG = o.TI + OVER, DUE = HANG - .62, LATE = HANG + .24;
  let said = 0; const say = (a = '', b = '') => { const h = a ? `${a}${b ? `<small>${b}</small>` : ''}` : '', c = $('cap'); if (c.dataset.h !== h) { c.dataset.h = h; c.innerHTML = h; $('shade').style.opacity = a ? '1' : '0'; said = S.real; } const u = Math.min(1, (S.real - said) / .13); c.style.transform = `scale(${1 + .5 * (1 - u) * (1 - u)})`; c.style.opacity = String(Math.min(1, u * 2)); };
  const go = (s: How) => { S.state = s; S.since = 0; };
  const pace = () => { const a = S.t - o.TI; if (S.state === 'held') return S.t < HOLD + .12 ? .04 : 0; if (S.state === 'caught') return .3 * Math.exp(-S.since * 9) + .03; if (S.state === 'back') return S.t < o.ev.hurl + FLY ? (S.since < .12 ? .12 : .8) : S.t < o.ev.hurl + FLY + .06 ? .25 : .85; if (S.state === 'lost') return 1;
    if (a < 0) return 1 + 1.9 * ss(HOLD, o.TI, S.t); if (a < .03) return .16; if (a < .12) return .6; if (a < .55) return .46; if (S.t < DUE) return .5 + .75 * ss(.55, .9, a); return 1.25 - .62 * ss(DUE, DUE + .35, S.t); };
  const px = (p: THREE.Vector3) => { const q = p.project(o.cam); return [(q.x * .5 + .5) * innerWidth, (-q.y * .5 + .5) * innerHeight]; };
  const ringAt = (p: THREE.Vector3, k: number) => { const [x, y] = px(p), r = $('ring'); r.hidden = false; r.style.left = `${x}px`; r.style.top = `${y}px`; (r.firstChild as HTMLElement).style.transform = `scale(${1 + 1.4 * k})`; };
  const grip = () => V(38, -5, 0).applyMatrix4(o.ev.nose(S.t));
  function step(dt: number, show = true) { S.real += dt; const first = S.since === 0; S.since += dt; S.pace = pace(); S.t = Math.min(TOLD, S.t + dt * S.pace); const a = S.t - o.TI;
    if (S.state === 'thrown' && S.t > LATE) go('lost'); if (S.state === 'lost' && S.since > 2.2) reset(); if (S.state === 'caught' && S.since > 2.6) hurl(); if (!show) return { calls: 0, triangles: 0 };
    o.glow(S.state === 'caught' ? grip() : V(), S.state === 'caught' ? .45 + .55 * Math.exp(-S.since * 6) : 0); o.hero(dt, S.t, S.state, S.state === 'thrown' && S.t > DUE - .3, first ? 0 : S.since); const i = o.draw(S.t); look(a); return i; }
  function look(a: number) { $('ring').hidden = true; $('blk').style.opacity = S.state === 'lost' ? String(ss(.12, .3, S.since)) : '0'; const w = $('wave'); w.style.opacity = '0'; const after = S.t - o.ev.hurl - FLY;
    if (S.state === 'caught' && S.since < .55) { const [x, y] = px(grip()); w.style.left = `${x}px`; w.style.top = `${y}px`; w.style.opacity = String(1 - S.since / .55); w.style.transform = `scale(${1 + 26 * (1 - (1 - S.since / .55) ** 3)})`; }
    if (S.state === 'held') { say('TAP TO THROW IT', 'Put the train through their airship'); ringAt(V(0, 3, 0).applyMatrix4(o.ev.car(0, S.t)), .1 + .12 * Math.cos(S.real * 5)); }
    else if (S.state === 'lost') { if (S.since > .3) say('TOO LATE', 'It came down on you'); }
    else if (S.state === 'caught') { if (S.since < .55) say('STOPPED'); else { say('THROW IT BACK'); ringAt(V(CUT + 12, 0, 0).applyMatrix4(o.ev.nose(S.t)), .1 + .12 * Math.cos(S.real * 7)); } }
    else if (S.state === 'back') { if (after > .8 && after < 2.9) say('GATE DESTROYED'); else if (after >= 2.9) say('TAP TO PLAY AGAIN'); else say(); }
    else if (a > .03 && a < .42) say('DIRECT HIT'); else if (S.t > DUE) { say('TAP TO STOP IT'); ringAt(V(CUT + 14, 0, 0).applyMatrix4(o.ev.nose(S.t)), Math.max(0, (LATE - S.t) / (LATE - DUE))); } else say(); }
  function hurl() { o.ev.hurl = S.t; go('back'); }
  function reset() { go('held'); S.t = HOLD; S.real = said = 0; o.ev.hurl = 1e9; }
  function tap() { if (S.state === 'held') go('thrown'); else if (S.state === 'thrown' && S.t > DUE - .15) go('caught'); else if (S.state === 'caught' && S.since > .45) hurl(); else if (S.state === 'back' && S.t > o.ev.hurl + FLY + 1.6) reset(); }
  addEventListener('pointerdown', tap); Object.assign(window, { __s: { S, step, tap, reset, DUE, LATE } });
  if (o.shot) { if (o.at !== undefined) { S.t = o.at; if (o.at > HOLD) S.state = 'thrown'; o.draw(S.t); look(S.t - o.TI); } else step(0); return; }
  let last = performance.now(), f = 0, shown = last; const tick = (now: number) => { requestAnimationFrame(tick); const dt = Math.min(.05, (now - last) / 1000); last = now; for (let k = 1; k < S.fast; k++) step(dt, false); step(dt); f++; if (note && now - shown > 500) { note.textContent = `${(f * 1000 / (now - shown)).toFixed(0)} fps  ${o.info!()}`; shown = now; f = 0; } }; requestAnimationFrame(tick);
}
