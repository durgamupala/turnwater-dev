import * as THREE from 'three';
import { Cine } from './cine';
import { Hud } from './hud';
import { Figure, Opening, STAND } from './opening';
import { FOES, GATE, kmh, L_BR, OURS, PANES, RIPE, Sim, tons, type Body } from './sim';
import { groundY, railX, Stage } from './stage';
import { Sound } from './sound';
import { View } from './view';
import { Duel } from './duel';
import { arm, TAP } from './rival';
import { world } from './world';

// The Deadstill page: the rules (sim.ts) drive the picture (view.ts, hud.ts). Nothing here decides anything.
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), q = new URLSearchParams(location.search), cine = new Cine(Number(q.get('dpr') ?? Math.min(devicePixelRatio, 1.6)));
const st = new Stage(cine, Number(q.get('q') ?? 1)), cam = st.camera, view = new View(st, cine), hud = new Hud(cam), snd = new Sound(), figure = new Figure(), opening = new Opening(), W = world(cam), rnd = (a: number, b: number) => a + Math.random() * (b - a);
const duel = new Duel(); let rival = false; let sim: Sim, call = '', callN = 0, crowdT = 0, runP = 0, endAt = 0, tries = 0, idle = 0, quiet = 0; st.scene.add(figure.group); const up = new Uint8Array(FOES);
const won = () => { try { return localStorage.getItem('deadstill.wins2') !== null; } catch { return false; } };
const wins = () => { try { return Number(localStorage.getItem('deadstill.wins2') ?? 0) || 0; } catch { return 0; } };
const start = () => { view.reset(); up.fill(1); { const n = q.has('hard') ? 9 : wins(), first = tries++ === 0; sim = new Sim(W, n < 9 ? n === 0 : first, n === 0, q.has('stacks') || n >= 1, !q.has('hard')); if (n >= 1 && sim.simple) { const p = TAP[Math.min(n, TAP.length) - 1]; arm(sim, p); sim.gate = 1; duel.card(p); } rival = n >= 1; } call = ''; endAt = 0; runP = 0; idle = 0; if (tries === 1 && !rival) opening.begin(sim); else view.intro(rival ? 1.8 : 0.9); };
/** the kind of thing last thrown */ let flung = ''; const flungAt = V();
const hear = () => {
  for (const e of sim.events.splice(0)) switch (e.k) {
    case 'stopped': if (!e.m.hidden) view.stopped(e.m, e.v0); snd.stopped((sim.stroke?.power ?? 0) > 1.2); break;
    case 'perfect': view.perfect(e.p); call = 'PERFECT|Slow time refilled'; callN++; break;
    case 'launched': { view.launched(e.m); view.goal = e.to; flung = e.m.kind; flungAt.copy(e.m.p); snd.launched(Math.min(1, e.m.v.length() / 180)); const soon = sim.threats()[0], hull = sim.bodies.find((b) => b.kind === 'airship' && !b.open && b !== e.m && b.p.distanceTo(e.to) > 30), line = new THREE.Line3(e.m.p, e.to); /* the camera never rides through a hull, or inside a tower */ const mate = (e.m as Body & { at?: Body | null }).at; if (e.big && e.m.kind !== 'tower' && !(mate && mate.kind !== 'airship') && !(hull && line.closestPointToPoint(hull.p, true, V()).distanceTo(hull.p) < 52) && e.secs > 0.45 && e.to.y > 6 && !sim.bodies.some((b) => b.kind === 'airship' && b.open && b.p.distanceTo(e.m.p) < 60) && !(soon && soon.eta < 1.6)) { const s = e.secs / 0.62, big = e.m.kind === 'train'; view.follow(e.m.p, e.m.v, Math.min(big ? 4 : 1.9, Math.max(0.35, s - (big ? 1.5 : e.to.y > 30 ? 0.8 : 0.4))), Math.min(big ? 5.4 : sim.simple ? 4.6 : 2.4, s + (big ? 1.5 : sim.simple ? 1.1 : 0.9)), e.m.kind === 'airship' ? 5.2 : e.m.kind === 'train' ? 2.7 : e.m.kind === 'boulder' || e.m.kind === 'crates' ? 1.15 : 1); }; break; }
    case 'blast': view.blast(e.p, e.size, e.dir); snd.blast(e.size, cam.position.distanceTo(e.p)); break;
    case 'opened': view.opened(e.m, e.x); if (flung === 'train') view.wreck(e.m.p.clone().add(V(e.x, 0, 0)), V(0, 6, -26), e.m.p.clone().add(V(e.x, 0, 0)).sub(flungAt).normalize()); break;
    case 'pane': view.pane(e.i, e.dmg); snd.pane(e.dmg >= 1); break;
    case 'hurl': view.foes.toss(e.i, e.p, e.power); up[e.i] = 0; break;
    case 'muzzle': view.blast(e.p, 0.8, V(0, 0.2, 1)); snd.blast(0.8, 240); break;
    case 'gate': if (e.hp > 0 && (flung === 'airship' || flung === 'tower') && e.hit > 0.03) for (const [x, y, k] of [[-9, 14, 6], [10, 22, 7]]) view.blast(V(x, y, -384), k, V(0, 0.6, 0.6)); if (e.hp > 0 && e.hit > 0.03) view.gateHit(V(((callN * 7) % 5 - 2) * 7, 9 + (callN * 5) % 4 * 6, -391), 3.4 + (1 - e.hp) * 4); if (e.hp <= 0) { snd.blast(5, 20); view.gateGone(flung === 'train'); view.hold(V(0, 19, -398), V(8, -11, 104)); } break;
    case 'clang': view.clang(e.p); snd.clang(); break;
    case 'uproot': st.tower.visible = false; for (const x of [34, 46, 58]) view.blast(V(x, 6, -396), 4, V(0, 1, 0.5)); break;
    case 'call': call = e.text; callN++; break;
    case 'end': endAt = sim.real; snd.end(e.won); if (e.won) try { localStorage.setItem('deadstill.wins2', String(wins() + 1)); } catch { /* private window: it stays easy */ } if (!e.won) for (const x of [-20, 0, 20]) view.blast(V(x, 0, 0), 2.6); break;
  }
};
const people = (dt: number) => {
  const T = (crowdT += dt), S = view.crowd.stride, runs = sim.runV > 0; runP += sim.runV * dt;
  for (let i = 0; i < OURS; i++) { const row = i % 3, x = -21 + (i / OURS) * 42 + Math.sin(i * 7.7) * 0.4, xx = Math.abs(x - railX(-28)) < 3.6 ? x + Math.sign(x || 1) * 3.6 : x, z = -23.6 + row * 1.5 + Math.sin(i * 3.1) * 0.6 - Math.max(0, sim.run - (i % 7) * 0.8), busy = Math.sin(i * 12.9 + Math.floor(T * 0.7 + i * 0.37)) > 0.1;
    if (sim.over === 'won' && !sim.held) { const w = sim.real - endAt, h1 = Math.abs(Math.sin(i * 91.7) * 437.5) % 1, h2 = Math.abs(Math.sin(i * 37.3 + 2) * 193.1) % 1, sq = i % 9, zz = -309 - ((sq * 0.37) % 1) * 52 - h1 * 11 - w * (6.6 + h2 * 1.2), side = (sq % 2 ? 1 : -1) * (4.5 + ((sq * 0.618) % 1) * 9 + (h2 - 0.5) * 6), nr = Math.min(1, Math.max(0, (-350 - zz) / 38)), xw = side * (1 - nr) + Math.max(-7, Math.min(7, side * 0.5)) * nr; view.ours.set(i, xw, groundY(xw, zz) + (zz < -376 && zz > -404 ? 0.9 : 0), Math.max(zz, -440), Math.PI, 'Charge', w * 6.5 / (S.Charge || 3) * 0.75 + i * 0.4); continue; }
    if (runs) view.ours.set(i, xx, groundY(xx, z), z, Math.PI, 'Charge', runP / (S.Charge || 3) * 0.6 + i * 0.4); else view.ours.set(i, xx, groundY(xx, z), z, (sim.run > 1 ? 0 : Math.PI) + Math.sin(i * 2.3) * (i % 5 === 2 ? 0.6 : 0.16), sim.run > 1 ? 'Charge' : i % 5 === 2 ? 'Ready' : busy ? 'Fire' : 'Aim', T + i * 0.77);
    if (!runs && Math.random() < dt * 0.45) view.tracer(V(xx, groundY(xx, z) + 1.4, z - 0.8), V(xx * 1.4 + rnd(-9, 9), rnd(0.5, 4), z - 70 + rnd(-30, 20))); }
  for (let i = 0; i < FOES; i++) { if (sim.fdead[i]) continue; if (!up[i]) { up[i] = 1; view.foes.rise(i); } const v = sim.fv[i], c = v > 4 ? 'Charge' : v > 0.1 ? 'March' : 'Ready'; view.foes.set(i, sim.fx[i], groundY(sim.fx[i], sim.fz[i]), sim.fz[i], Math.sin(i * 2.1) * 0.12, c, c === 'Ready' ? T + i : (sim.fz[i] + 400) / (S[c] || 1.4) + i * 0.61); }
  const w = L_BR / PANES; for (let i = 0; i < view.folk.n; i++) { const run = i % 5 !== 0, s = run ? 2.6 + (i * 0.37) % 1.1 : 1.5; let x = ((i / view.folk.n * L_BR + T * s) % L_BR) - L_BR / 2, stop = false, still = false; let z = -3.4 + ((i * 2.618) % 1) * 6.8; const near = Math.max(0, 1 - Math.abs(x - STAND.x) / 5); z += (1.6 + (z + 3.4) * 0.26 - z) * Math.min(1, near * 2.2);   /* they give the one at the edge room */ let k = Math.min(PANES - 1, Math.floor((x + L_BR / 2) / w));
    if (sim.panes[k] >= 1) { while (k >= 0 && sim.panes[k] >= 1) k--; const h = Math.abs(Math.sin(i * 78.233) * 43758.5) % 1, e = -L_BR / 2 + (k + 1) * w; let far = 0; for (let j = k; j >= 0 && sim.panes[j] < 1; j--) far += w; x = e - 0.6 - Math.pow(h, 0.8) * Math.min(far - 1, w * 2.6); stop = h < 0.75; still = !stop; }   // nobody walks into a hole: they stop at its edge
    if (sim.held && x + L_BR / 2 < (sim.real - endAt) * 16) { view.folk.set(i, 0, -400, 0, 0, 'Walk', 0); continue; }   // the last of the column runs off the far end
    const t0 = sim.threats()[0], scared = stop || (t0 && t0.eta < 1.6 && i % 3 === 0); view.folk.set(i, x, 0.02, z, scared || still ? Math.PI * (0.5 + 1.1 * (Math.abs(Math.sin(i * 12.9) * 437.5) % 1)) : Math.PI / 2 + Math.sin(i * 1.3 + T) * 0.16, still ? 'Stand' : scared ? (stop && i % 3 === 1 ? 'Stand' : 'Cower') : run ? 'Run' : 'Walk', scared || still ? T + i : T * (s / (S[run ? 'Run' : 'Walk'] || 1.4)) + i * 0.7); }
};
const spot = (p: THREE.Vector3) => { const s = W.project(p); return { x: s.x, y: s.y }; }, at = (b: Body) => spot(b.kind === 'train' ? top(b) : b.p);
const over = (b: Body) => top(b).add(V(0, 2.2, 0));   // the stroke passes above what it lights, so you still see the thing itself
const top = (b: Body) => b.p.clone().add(V(0, b.kind === 'train' ? 3 : 0.9, b.kind === 'train' ? 6 : 0));
const frame = (dtReal: number) => {
  sim.pace = view.riding ? (sim.simple && (sim.threats()[0]?.eta ?? 9) < 2.6 ? 0.18 : 0.62) : 1; view.choosing = !sim.simple && !!sim.stroke?.src && !sim.stroke.moved; view.quiet = sim.simple && sim.latched; view.tall = sim.bodies.some((b) => b.kind === 'tower' && b.enemy && b.p.z < -70); view.aimCamera(dtReal); opening.camera(cam, dtReal, sim.bodies[0]); cam.updateMatrixWorld(); const dt = sim.step(dtReal); hear(); people(dt);
  if (sim.simple && !sim.over && !opening.on && view.away && (sim.waiting || (sim.threats()[0]?.eta ?? 9) < 1.5)) view.home();
  { const q = sim.threats()[0], T = sim.stroke?.src ? sim.stroke.aim : q ? q.b.p : null; figure.frame(Math.max(dt, dtReal * 0.35), sim.over === 'lost' ? 0 : opening.raise, opening.raise * (sim.stroke?.src ? 1.6 : 0.8), T, cam.position); idle = sim.stroke && !sim.latched ? 0 : sim.waiting || sim.latched ? idle + dtReal : 0; }
  // the stroke: speed runs out of the thing you stopped, through the thing you chose, to where you point
  const S = sim.stroke, L = view.line; for (const b of sim.bodies) b.mark = 0;
  if (S?.src) { const a = top(S.src), c = S.to && S.to !== S.src ? over(S.to) : null, e = S.aim, pts = c ? [a, a.clone().lerp(c, 0.5).add(V(0, 2.6, 2)), c, c.clone().lerp(e, 0.33).add(V(0, 7, 0)), c.clone().lerp(e, 0.7).add(V(0, 6, 0)), e] : [a, a.clone().lerp(e, 0.4).add(V(0, sim.simple ? 16 : 8, 0)), e]; if (sim.simple) pts.unshift(figure.hand()); L.set(pts); L.u.uK.value = Math.min(1, S.t * 3.2); L.u.uA.value = 1; L.u.uW.value = (S.srcs.length > 3 ? 2.6 : 1.5) * (0.35 + 0.65 * S.power);
    if (S.to && S.to !== S.src && S.to.how === 'still') { const b = S.to, u = Math.min(1, S.t * 3), kk = Math.min(1, dtReal * 9); b.mark = 1; b.heat = 0.12 * u; b.p.y += (groundY(b.p.x, b.p.z) + (b.kind === 'train' ? 0.8 : 2.2) - b.p.y) * kk; if (b.kind !== 'train') { b.roll = Math.sin(sim.real * 31) * 0.03; const y = Math.atan2(e.x - b.p.x, e.z - b.p.z); b.yaw += Math.atan2(Math.sin(y - b.yaw), Math.cos(y - b.yaw)) * kk; } } }
  else { L.u.uA.value *= Math.exp(-dtReal * 16); if (L.u.uA.value < 0.02) L.mesh.visible = false; }
  for (const b of sim.bodies) if (b.how === 'still' && !b.enemy && !b.mark && !b.slot && !b.pull && b.kind !== 'train') { b.heat = 0; b.dead = b.p.z > -45 ? 0.45 : 0; const g = groundY(b.p.x, b.p.z) + (b.kind === 'boulder' ? 0.9 : 0.05); b.p.y += (g - b.p.y) * Math.min(1, dt * 8); }
  view.frame(dt, dtReal, sim.bodies); snd.frame(sim);
  void STAND; const v = sim.speed(), first = sim.steals === 0 && sim.bodies[0]?.kind === 'train', near = !sim.simple && first && sim.bodies[0].p.z > -52;
  quiet = sim.stroke ? 0 : quiet + dtReal; const lost = sim.easy && quiet > 4 && (sim.threats()[0]?.eta ?? 9) < 1.4;   // a newcomer who has stopped touching gets the hand back
  const hand = sim.simple && !sim.over ? ((sim.waiting && !view.away || lost && sim.threats()[0]?.eta > 0.25) && sim.threats()[0] ? { ...at(sim.threats()[0].b), throwing: false } : sim.stroke?.src && (sim.lesson < 3 && sim.teach || idle > 1.6 || (sim.easy && sim.stroke.at && !sim.doubled)) ? { ...spot(sim.stroke.at ? sim.centre(sim.stroke.at) : GATE), throwing: true } : null) : null;
  hud.draw({ show: duel.open ? 0 : opening.hud, simple: sim.simple, hand, picks: sim.simple && !hand && S?.src ? sim.choices().map((c) => ({ ...spot(c.p), name: c.name })) : undefined, idle, across: 1 - sim.left / 90, t: sim.real, left: sim.left, panes: sim.panes, gate: sim.gate, refill: sim.charge, call: call && call + '\u200b'.repeat(callN % 2), stars: sim.stars, threats: (endAt || opening.on || (view.away && !S) || (sim.simple && S?.src) ? [] : sim.threats().filter(({ b }) => (b.freed ?? 0) < 2)).slice(0, sim.simple && sim.easy ? 1 : 2).map(({ b, eta }) => ({ p: b.kind === 'train' ? top(b) : b.p, eta, ripe: eta < RIPE, hot: sim.hot(b), size: b.kind === 'charge' ? 44 : b.kind === 'train' ? 30 : b.kind === 'airship' || b.kind === 'tower' ? 34 : 22 })), hint: near ? { p: top(sim.bodies[0]), text: 'TOUCH THE TRAIN' } : null,
    spot: S?.src ? sim.bodies.find((b) => b.kind === 'cart')?.p : undefined,
    tip: !sim.simple && S?.src && sim.steals === 1 ? (S.moved ? 'LET GO' : 'DRAG TO THE AIRSHIP') : undefined, end: endAt ? { won: sim.over === 'won', held: sim.held, k: sim.real - endAt - (sim.over === 'won' && !sim.held ? 3.2 : 1.6), lines: sim.held ? ['All 400 people are safe', 'Break their gate for more stars'] : sim.over === 'won' ? [sim.simple ? `${sim.steals} caught and thrown back in ${Math.round(sim.secs)} seconds` : `${sim.steals} steals, ${sim.perfects} perfect, in ${Math.round(sim.secs)} seconds`, 'All 400 people are safe'] : [`${Math.min(399, Math.round(400 * sim.secs / 90))} of 400 got across`], button: rival && sim.over === 'won' ? 'STRIKE BACK' : undefined } : null,
    stroke: S?.src ? { thumb: new THREE.Vector2(S.ax, S.ay + 70), charge: sim.charge, aim: new THREE.Vector2(S.ax, S.ay), src: { p: top(S.src), label: `${kmh(S.v0)}|${tons(S.mass)} taken` }, to: S.to ? { p: S.to === S.src ? S.src.p : top(S.to), label: `${kmh(v)}|${S.to === S.src ? 'send it back' : tons(S.to.mass) + ' ' + S.to.name}` } : S.src.kind === 'charge' ? { p: V(0, 2, -27), label: `${kmh(v)}|our line` } : null, hot: !!S.at || S.aim.distanceTo(GATE) < 1 } : null });
};
// ---------- touch ----------
const el = cine.renderer.domElement; let finger = -1;
el.addEventListener('pointerdown', (e) => { snd.wake(); if (!sim) return; if (sim.over) { if (sim.real - endAt > (sim.over === 'won' && !sim.held ? 3.2 : 1.6) + 0.8 && !duel.open) { if (rival && sim.over === 'won') duel.strike(wins(), start); else start(); } return; } if (finger >= 0) return; finger = e.pointerId; el.setPointerCapture(finger); view.home(); if (opening.on) { opening.skip(sim); finger = -1; return; } sim.down(e.clientX, e.clientY); });
el.addEventListener('pointermove', (e) => { if (e.pointerId === finger) sim.aim(e.clientX, e.clientY); });
for (const k of ['pointerup', 'pointercancel']) el.addEventListener(k, (e) => { if ((e as PointerEvent).pointerId === finger) { finger = -1; sim.up(); } });
void view.load().then(() => { start(); Object.assign(window as any, { __ready: 1 }); if (!q.has('manual')) { let l = performance.now(); let slow = 0; cine.renderer.setAnimationLoop((n) => { const ms = n - l, dt = Math.max(0, Math.min(0.05, ms / 1000)); l = n;
  // a phone that cannot keep up gets fewer pixels first, then no light shafts and smaller shadows
  if (ms > 0 && ms < 250) slow = Math.max(-1, slow + (ms > 21 ? ms : -ms * 0.5) / 1000); if (slow > 1.2) { slow = 0; if (cine.dpr > 0.8) { cine.dpr = Math.max(0.8, cine.dpr * 0.84); cine.fit(); } else if (cine.grade.shafts) { cine.grade.shafts = 0; st.cheapShadows(); } }
  frame(dt); cine.render(st.scene, cam); }); } });
Object.assign(window as any, { __d: { snd, st, cine, cam, opening, figure, view, hud, THREE, GATE, start, get sim() { return sim; }, frame, draw: () => { cine.render(st.scene, cam); return cine.renderer.info.render; },
  /** for photographs: run until f() is true, or for n seconds */ run: (f: number | (() => boolean), max = 60) => { let t = 0; while (typeof f === 'number' ? t < f : !f() && t < max) { frame(1 / 30); t += 1 / 30; } return t; },
  /** one whole stroke: from a body to a screen point, taking `secs`, let go or not */ stroke: (b: Body, x: number, y: number, secs = 1, go = true) => { const p = W.project(top(b)); sim.down(p.x, p.y); const n = Math.round(secs * 30); for (let i = 1; i <= n; i++) { const k = i / n, e = k * (2 - k); sim.aim(p.x + (x - p.x) * e, p.y + (y - p.y) * e); frame(1 / 30); } if (go) sim.up(); return !!sim.stroke?.src || go; }, at: (p: THREE.Vector3) => W.project(p) } });
