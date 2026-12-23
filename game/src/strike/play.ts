import * as THREE from 'three';
import { ss, V } from '../proof/common';
import { CUT, OVER, TOLD, type Events } from './events';
import { type End, type Pick, PICKS } from './throws';

export type How = 'held' | 'thrown' | 'caught' | 'back' | 'lost';
const STARS: Record<End, number> = { ship: 3, line: 2, gate: 1, miss: 0 };
const NAME: Record<Pick, [name: string, gain: string]> = { ship: ['THEIR AIRSHIP', 'Tap as the rings meet'], gate: ['GATE', 'Sure hit'], line: ['THEIR LINE', 'Take prisoners'] };
const OVERS: Record<End, [head: string, gain: string]> = { ship: ['AIRSHIP DOWN', 'No shells from the sky tomorrow'], gate: ['GATE DESTROYED', 'You win the day'], line: ['LINE BROKEN', 'They build for your town tonight'], miss: ['MISSED', 'Tap when the rings meet'] };
const SIGN: Record<Pick, string> = { ship: '<path d="M2 11c4-6 18-6 22-1l4-3v8l-4-3c-4 5-18 5-22-1z"/><path d="M9 17h9l-2 4h-5z"/>', gate: '<path d="M3 25V10l4-6 4 6v3h8v-3l4-6 4 6v15h-9v-5a3 3 0 0 0-6 0v5z"/>', line: '<path d="M7 26V3h2v2c6-3 9 3 17 0v11c-8 3-11-3-17 0v10z"/>' };
const STAR = '<svg viewBox="0 0 30 30"><path d="M15 2l4 9 10 1-7.500 6.600L23.700 28 15 23l-8.700 5 2.200-9.400L1 12l10-1z"/></svg>';
/** the ring round the airship: seconds to close and open again, and how near closed counts as a hit */
const BEAT = 1.5, CLOSE = .27;
type Kept = { best: number; done: Pick[] };
const kept = (): Kept => { try { const k = JSON.parse(localStorage.getItem('strike.kept') ?? '') as Kept; return { best: k.best | 0, done: PICKS.filter((p) => k.done.includes(p)) }; } catch { return { best: 0, done: [] }; } };

/** the tale is told by story time; this is the hand on its clock, and what is yours in it: throw, stop, then choose what the wreck hits */
export function play(o: { draw: (t: number) => { calls: number; triangles: number }; hero: (dt: number, t: number, how: How, due: boolean, since: number) => void; glow: (p: THREE.Vector3, k: number) => void; ev: Events; cam: THREE.PerspectiveCamera; TI: number; shot: boolean; at?: number; info?: () => string }) {
  for (const [w, f] of [['600', 'bc600'], ['800', 'bc800']]) { const x = new FontFace('Strike', `url(next/font/${f}.woff2)`, { weight: w }); void x.load().then(() => (document.fonts as unknown as Set<FontFace>).add(x)).catch(() => {}); }
  const css = document.createElement('style'); css.textContent = `body{touch-action:none}#ui{position:fixed;inset:0;pointer-events:none;font-family:Strike,"Arial Narrow",Arial,sans-serif;color:#fff;text-align:center;user-select:none;-webkit-user-select:none}
#cap{position:absolute;left:0;right:0;top:calc(env(safe-area-inset-top) + 5.5vh);font-weight:800;letter-spacing:.02em;font-size:clamp(36px,13vw,66px);line-height:1;text-shadow:0 2px 0 #0009,0 0 24px #000d}#cap small{display:block;font-weight:600;font-size:.44em;margin-top:.3em;letter-spacing:.03em}#cap.low{top:auto;bottom:calc(env(safe-area-inset-bottom) + 4vh);font-size:clamp(30px,10vw,52px)}
#shade{position:absolute;left:0;right:0;top:0;height:26vh;background:linear-gradient(#000a,#0000);opacity:0;transition:opacity .12s}#shade.low{top:auto;bottom:0;background:linear-gradient(#0000,#000b)}
.ring{position:absolute;width:116px;height:116px;margin:-58px 0 0 -58px;border-radius:50%;border:4px solid #fff;box-shadow:0 0 0 2px #0006,0 0 22px #7fd4ff}.ring i{position:absolute;inset:-4px;border-radius:50%;border:5px solid #ff5a3c}.ring.on{border-color:#ffd76a}
.ring b{position:absolute;top:calc(100% + 10px);left:50%;transform:translateX(-50%);white-space:nowrap;font-weight:800;font-size:23px;line-height:1;letter-spacing:.03em;text-shadow:0 1px 0 #000,0 0 10px #000,0 0 4px #000}.ring b{background:#0a0d11c9;border-radius:9px;padding:7px 10px 6px}.ring.still{border-width:5px;box-shadow:0 0 0 2px #0008,0 0 16px #ffb55a}.ring.still i{display:none}.ring b small{display:block;font-weight:600;font-size:17px;margin-top:3px}.ring b span{display:flex;justify-content:center;gap:2px;margin-top:4px}.ring b svg{width:16px;fill:#ffd257;stroke:#3a2400;stroke-width:1.5}
#blk{position:absolute;inset:0;background:#070a0d;opacity:0}#wave{position:absolute;width:40px;height:40px;margin:-20px 0 0 -20px;border-radius:50%;border:2px solid #aee6ff;box-shadow:0 0 14px #4fb8ff,inset 0 0 14px #4fb8ff;opacity:0}
#card{position:absolute;left:0;right:0;bottom:0;padding:70px 16px calc(env(safe-area-inset-bottom) + 3.5vh);background:linear-gradient(#0000,#000c 34%,#000d);display:none;animation:up .35s ease-out}@keyframes up{from{opacity:0;transform:translateY(30px)}}#card .st{display:flex;justify-content:center;gap:10px;height:54px}#card .st svg{width:52px;fill:#ffffff2e;stroke:#0008;stroke-width:1.2}#card .st svg.y{fill:#ffcf4a}
#card .go{font-weight:800;font-size:32px;line-height:1;margin-top:18px;letter-spacing:.02em}#card .tr{display:flex;justify-content:center;gap:22px;margin-top:14px}#card .tr div{font-weight:600;font-size:16px;line-height:1.1;opacity:.62;width:84px}#card .tr div.y{opacity:1;color:#ffd76a}#card .tr svg{width:34px;height:30px;fill:currentColor;display:block;margin:0 auto 4px}`; document.head.append(css);
  const ui = document.createElement('div'); ui.id = 'ui'; ui.innerHTML = `<div id="shade"></div><div id="wave"></div><div class="ring" id="ring" hidden><i></i></div>${PICKS.map((p) => `<div class="ring${p === 'ship' ? '' : ' still'}" id="r_${p}" hidden><i></i><b>${NAME[p][0]}<small>${NAME[p][1]}</small><span>${STAR.repeat(STARS[p])}</span></b></div>`).join('')}<div id="blk"></div><div id="cap"></div><div id="card"></div>`; document.body.append(ui); const $ = (k: string) => ui.querySelector('#' + k) as HTMLElement, note = o.info ? document.createElement('div') : null; if (note) { note.id = 'n'; document.body.append(note); }
  const HOLD = .3, S = { t: HOLD, real: 0, state: 'held' as How, since: 0, pace: .05, /** tests on slow machines: this many steps to one picture */ fast: 1 }, HANG = o.TI + OVER, DUE = HANG - .62, LATE = HANG + .24, OPEN = 1.25, SHOW = { gate: 2.5, ship: 3.7, line: 2.9, miss: 1.3 } as const;
  let said = 0; const say = (a = '', b = '', low = false) => { const h = a ? `${a}${b ? `<small>${b}</small>` : ''}` : '', c = $('cap'); if (c.dataset.h !== h) { c.dataset.h = h; c.innerHTML = h; c.className = $('shade').className = low ? 'low' : ''; $('shade').style.opacity = a ? '1' : '0'; said = S.real; } const u = Math.min(1, (S.real - said) / .13); c.style.transform = `scale(${1 + .16 * (1 - u) * (1 - u)})`; c.style.opacity = String(Math.min(1, u * 2)); };
  const go = (s: How) => { S.state = s; S.since = 0; };
  const pace = () => { const a = S.t - o.TI, g = o.ev.since(S.t); if (S.state === 'held') return S.t < HOLD + .12 ? .04 : 0; if (S.state === 'caught') return .3 * Math.exp(-S.since * 9) + .10 * Math.exp(-S.since / 7) + .015;
    if (S.state === 'back') return S.since < .14 ? .15 : g < 0 ? 1 : g < .03 ? .3 : o.ev.end === 'ship' && Math.abs(o.ev.atGate(S.t)) < .03 ? .35 : .9; if (S.state === 'lost') return 1;
    if (a < 0) return 1 + 1.9 * ss(HOLD, o.TI, S.t); if (a < .03) return .16; if (a < .12) return .6; if (a < .55) return .46; if (S.t < DUE) return .5 + .75 * ss(.55, .9, a); return 1.25 - .62 * ss(DUE, DUE + .35, S.t); };
  const px = (p: THREE.Vector3): [number, number] => { const q = p.project(o.cam); return [(q.x * .5 + .5) * innerWidth, (-q.y * .5 + .5) * innerHeight]; };
  const put = (r: HTMLElement, [x, y]: [number, number], k: number, size = 1) => { r.hidden = false; r.style.left = `${x}px`; r.style.top = `${y}px`; r.style.width = r.style.height = `${116 * size}px`; r.style.margin = `${-58 * size}px 0 0 ${-58 * size}px`; (r.firstChild as HTMLElement).style.transform = `scale(${1 + 1.4 * k})`; };
  const ringAt = (p: THREE.Vector3, k: number) => put($('ring'), px(p), k), grip = () => V(38, -5, 0).applyMatrix4(o.ev.nose(S.t));
  /** where each target is on the glass, and how open the airship's ring is: 0 closed, 1 wide */
  const spot = (p: Pick): [number, number] => { const [x, y] = px(p === 'ship' ? o.ev.second.at() : p === 'gate' ? V(-8, 24, -215) : V(17, 2, -62)); return [Math.min(innerWidth - 70, Math.max(70, x)), y]; }, WIDE: Record<Pick, number> = { ship: .60, gate: 1.0, line: .86 }, beat = () => { const u = (S.since - OPEN) / BEAT % 1; return Math.abs(u * 2 - 1); };
  function step(dt: number, show = true) {
    S.real += dt; const first = S.since === 0; S.since += dt; S.pace = pace(); S.t = Math.min(TOLD, S.t + dt * S.pace); const a = S.t - o.TI;
    if (S.state === 'thrown' && S.t > LATE) go('lost'); if (S.state === 'lost' && S.since > 2.2) reset(); if (S.state === 'caught') { o.ev.lift = ss(.42, OPEN, S.since); o.ev.hung = S.since; o.ev.second.near = ss(.42, OPEN + .2, S.since); o.ev.second.clock = Math.max(0, S.since - .42); }
    if (S.state === 'back' && ending() && !paid) settle(); if (!show) return { calls: 0, triangles: 0 };
    o.glow(S.state === 'caught' ? grip() : S.state === 'back' && o.ev.since(S.t) < 0 ? grip() : V(), S.state === 'caught' ? .45 + .55 * Math.exp(-S.since * 6) : S.state === 'back' && o.ev.since(S.t) < 0 ? 1.2 : 0); o.hero(dt, S.t, S.state, S.state === 'thrown' && S.t > DUE - .3, first ? 0 : S.since); const i = o.draw(S.t); look(a); return i;
  }
  function look(a: number) {
    $('ring').hidden = true; $('blk').style.opacity = S.state === 'lost' ? String(ss(.12, .3, S.since)) : '0'; const w = $('wave'); w.style.opacity = '0'; const pick = S.state === 'caught' && S.since >= OPEN; if (!pick) for (const p of PICKS) $('r_' + p).hidden = true;
    if (S.state === 'caught' && S.since < .5) { const [x, y] = px(grip()); w.style.left = `${x}px`; w.style.top = `${y}px`; w.style.opacity = String(1 - S.since / .5); w.style.transform = `scale(${1 + 26 * (1 - (1 - S.since / .5) ** 3)})`; }
    if (pick) for (const p of PICKS) { const k = p === 'ship' ? beat() * .7 : 0, r = $('r_' + p); put(r, spot(p), k, WIDE[p]); r.classList.toggle('on', p === 'ship' && k < CLOSE); }
    if (S.state === 'held') { say('TAP TO THROW IT', 'Put the train through their airship'); ringAt(V(0, 3, 0).applyMatrix4(o.ev.car(0, S.t)), .1 + .12 * Math.cos(S.real * 5)); }
    else if (S.state === 'lost') { if (S.since > .3) say('TOO LATE', 'It came down on you'); }
    else if (S.state === 'caught') { if (S.since < .75) say('STOPPED'); else say('THROW IT BACK', 'Tap what it hits', true); }
    else if (S.state === 'back') { const g = o.ev.since(S.t), at = o.ev.end === 'ship' ? 1.9 : .7; if (g > at) say(...OVERS[o.ev.end]); else say(); }
    else if (a > .03 && a < .42) say('DIRECT HIT'); else if (S.t > DUE) { say('TAP TO STOP IT'); ringAt(V(CUT + 14, 0, 0).applyMatrix4(o.ev.nose(S.t)), Math.max(0, (LATE - S.t) / (LATE - DUE))); } else say();
  }
  let paid = false; const ending = () => o.ev.since(S.t) > SHOW[o.ev.end];
  function settle() { paid = true; const e = o.ev.end, n = STARS[e], k = kept(); if (e !== 'miss' && !k.done.includes(e)) k.done.push(e); k.best = Math.max(k.best, n); try { localStorage.setItem('strike.kept', JSON.stringify(k)); } catch { /* private window */ }
    const c = $('card'); c.innerHTML = `<div class="st">${[0, 1, 2].map((i) => i < n ? STAR.replace('<svg', '<svg class="y"') : STAR).join('')}</div><div class="tr">${PICKS.map((p) => `<div class="${k.done.includes(p) ? 'y' : ''}"><svg viewBox="0 0 30 28">${SIGN[p]}</svg>${{ ship: 'Airship', gate: 'Gate', line: 'Line' }[p]}${k.done.includes(p) ? ' ✓' : ''}</div>`).join('')}</div><div class="go">${e === 'miss' ? 'TAP TO TRY AGAIN' : 'TAP TO PLAY AGAIN'}</div>`; c.style.display = 'block'; }
  function hurl(e: End) { o.ev.end = e; o.ev.hurl = S.t; go('back'); }
  function reset() { go('held'); S.t = HOLD; S.real = said = 0; paid = false; $('card').style.display = 'none'; Object.assign(o.ev, { hurl: 1e9, caught: 1e9, lift: 0, hung: 0, end: 'gate' }); Object.assign(o.ev.second, { near: 0, clock: 0 }); }
  /** a finger down at x, y: once the wreck hangs there, only a tap on a target throws it */
  function tap(x = 0, y = 0) {
    if (S.state === 'held') go('thrown'); else if (S.state === 'thrown' && S.t > DUE - .15) { o.ev.caught = S.t; go('caught'); }
    else if (S.state === 'caught' && S.since > OPEN) { const near = PICKS.map((p) => { const [a, b] = spot(p); return { p, d: Math.hypot(a - x, b - y) - 58 * WIDE[p] }; }).sort((a, b) => a.d - b.d)[0]; if (near.d < 26) hurl(near.p === 'ship' && beat() > CLOSE ? 'miss' : near.p); }
    else if (S.state === 'back' && paid && o.ev.since(S.t) > SHOW[o.ev.end] + .35) reset();
  }
  addEventListener('pointerdown', (e) => tap(e.clientX, e.clientY)); Object.assign(window, { __s: { S, step, tap, reset, spot, beat, CLOSE, OPEN, DUE, LATE, paid: () => paid } });
  if (o.shot) { if (o.at !== undefined) { S.t = o.at; if (o.at > HOLD) S.state = 'thrown'; o.draw(S.t); look(S.t - o.TI); } else step(0); return; }
  let last = performance.now(), f = 0, shown = last; const tick = (now: number) => { requestAnimationFrame(tick); const dt = Math.min(.05, (now - last) / 1000); last = now; for (let k = 1; k < S.fast; k++) step(dt, false); step(dt); f++; if (note && now - shown > 500) { note.textContent = `${(f * 1000 / (now - shown)).toFixed(0)} fps  ${o.info!()}`; shown = now; f = 0; } }; requestAnimationFrame(tick);
}
