import * as THREE from 'three';
import { ss, V } from '../proof/common';
import { CUT, OVER, TOLD, type Events } from './events';

/** the tale is told by story time; this is the hand on its clock, and the two taps that are yours */
export function play(o: { draw: (t: number) => { calls: number; triangles: number }; hero: (dt: number, t: number, how: 'held' | 'thrown' | 'caught' | 'lost', due: boolean, since: number) => void; ev: Events; cam: THREE.PerspectiveCamera; TI: number; shot: boolean; at?: number; info?: () => string }) {
  for (const [w, f] of [['600', 'bc600'], ['800', 'bc800']]) { const x = new FontFace('Strike', `url(next/font/${f}.woff2)`, { weight: w }); void x.load().then(() => (document.fonts as unknown as Set<FontFace>).add(x)).catch(() => {}); }
  const css = document.createElement('style'); css.textContent = `#ui{position:fixed;inset:0;pointer-events:none;font-family:Strike,"Arial Narrow",Arial,sans-serif;color:#fff;text-align:center;user-select:none;-webkit-user-select:none}
#cap{position:absolute;left:0;right:0;bottom:max(9vh,calc(env(safe-area-inset-bottom) + 28px));font-weight:800;letter-spacing:.02em;font-size:clamp(34px,12.5vw,62px);line-height:1;text-shadow:0 2px 0 #0008,0 0 26px #000c}#cap small{display:block;font-weight:600;font-size:.44em;margin-top:.35em;letter-spacing:.03em}
#shade{position:absolute;left:0;right:0;bottom:0;height:34vh;background:linear-gradient(#0000,#000a);opacity:0;transition:opacity .15s}#ring{position:absolute;width:96px;height:96px;margin:-48px 0 0 -48px;border-radius:50%;border:4px solid #fff;box-shadow:0 0 0 2px #0006,0 0 22px #7fd4ff}#ring i{position:absolute;inset:-4px;border-radius:50%;border:4px solid #ff5a3c}#blk{position:absolute;inset:0;background:#070a0d;opacity:0}#blue{position:absolute;inset:0;opacity:0;mix-blend-mode:screen;background:radial-gradient(circle at 50% 36%,#2f9dff2a,#0a3d7a30 45%,#041a3a40 80%)}`; document.head.append(css);
  const ui = document.createElement('div'); ui.id = 'ui'; ui.innerHTML = '<div id="blue"></div><div id="shade"></div><div id="ring" hidden><i></i></div><div id="cap"></div><div id="blk"></div>'; document.body.append(ui); const $ = (k: string) => ui.querySelector('#' + k) as HTMLElement, note = o.info ? document.createElement('div') : null; if (note) { note.id = 'n'; document.body.append(note); }
  const HOLD = .3, S = { t: HOLD, real: 0, state: 'held' as 'held' | 'thrown' | 'caught' | 'lost', since: 0, pace: .05, /** tests on slow machines: this many steps to one picture */ fast: 1 }, HANG = o.TI + OVER;
  const say = (a = '', b = '') => { const h = a ? `${a}${b ? `<small>${b}</small>` : ''}` : ''; if ($('cap').dataset.h !== h) { $('cap').dataset.h = h; $('cap').innerHTML = h; $('shade').style.opacity = a ? '1' : '0'; } };
  const go = (s: typeof S.state) => { S.state = s; S.since = 0; };
  const pace = () => { const a = S.t - o.TI; if (S.state === 'held') return S.t < HOLD + .12 ? .04 : 0; if (S.state === 'caught') return .9 * Math.exp(-S.since * 9) * .4 + .035; if (S.state === 'lost') return 1;
    if (a < 0) return 1 + 1.9 * ss(HOLD, o.TI, S.t); if (a < .035) return .13; if (a < .3) return .36; if (S.t < HANG - .75) return .42 + .6 * ss(.3, .8, a); return 1.02 - .5 * ss(HANG - .75, HANG - .3, S.t); };
  const ringAt = (p: THREE.Vector3, k: number) => { const q = p.project(o.cam), r = $('ring'); r.hidden = false; r.style.left = `${(q.x * .5 + .5) * innerWidth}px`; r.style.top = `${(-q.y * .5 + .5) * innerHeight}px`; (r.firstChild as HTMLElement).style.transform = `scale(${1 + 1.5 * k})`; };
  const DUE = HANG - .5, LATE = HANG + .42;
  function step(dt: number, show = true) { S.real += dt; const first = S.since === 0; S.since += dt; S.pace = pace(); S.t = Math.min(TOLD, S.t + dt * S.pace); const a = S.t - o.TI;
    if (S.state === 'thrown' && S.t > LATE) go('lost'); if (S.state === 'lost' && S.since > 2.2) reset(); const m = S.t; o.hero(dt, m, S.state, m > DUE - .3, first ? 0 : S.since); if (!show) return { calls: 0, triangles: 0 }; const i = o.draw(S.t); look(a); return i; }
  function look(a: number) { $('ring').hidden = true; $('blk').style.opacity = S.state === 'lost' ? String(ss(.25, .5, S.since)) : '0'; $('blue').style.opacity = S.state === 'caught' ? String(.55 + .45 * Math.exp(-S.since * 5)) : '0'; $('cap').style.zIndex = '2';
    if (S.state === 'held') { say('TAP TO THROW IT', 'Put the train through their airship'); ringAt(V(0, 3, 0).applyMatrix4(o.ev.car(0, S.t)), .1 + .12 * Math.cos(S.real * 5)); }
    else if (S.state === 'lost') { if (S.since > .3) say('TOO LATE', 'It came down on you'); }
    else if (S.state === 'caught') { if (S.since < 3) say('YOU STOPPED IT'); else say('TAP TO PLAY AGAIN'); }
    else if (a > 0 && a < .85) say('DIRECT HIT'); else if (S.t > DUE) { say('TAP TO STOP IT'); ringAt(V(CUT + 14, 0, 0).applyMatrix4(o.ev.nose(S.t)), Math.max(0, (LATE - S.t) / (LATE - DUE))); } else say(); }
  function reset() { go('held'); S.t = HOLD; S.real = 0; }
  function tap() { if (S.state === 'held') go('thrown'); else if (S.state === 'thrown' && S.t > DUE - .25) go('caught'); else if (S.state === 'caught' && S.since > 1.6) reset(); }
  addEventListener('pointerdown', tap); Object.assign(window, { __s: { S, step, tap, reset, hero: (dt: number) => o.hero(dt, S.t, S.state, S.t > DUE - .3, S.since) } });
  if (o.shot) { if (o.at !== undefined) { S.t = o.at; if (o.at > HOLD) S.state = 'thrown'; o.draw(S.t); look(S.t - o.TI); } else step(0); return; }
  let last = performance.now(), f = 0, shown = last; const tick = (now: number) => { requestAnimationFrame(tick); const dt = Math.min(.05, (now - last) / 1000); last = now; for (let k = 1; k < S.fast; k++) step(dt, false); step(dt); f++; if (note && now - shown > 500) { note.textContent = `${(f * 1000 / (now - shown)).toFixed(0)} fps  ${o.info!()}`; shown = now; f = 0; } }; requestAnimationFrame(tick);
}
