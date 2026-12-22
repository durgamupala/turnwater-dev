import * as THREE from 'three';
import { airOn, Cine, hookAir, Puffs } from './cine';
import { Crowd } from './crowd';
import { Troop } from './troop';
import { create, type Army } from './army';
import { Fire, OUR_Z, type Bullet, type Line } from './fire';
import { Stage } from './stage';
import { build, ground, on, V } from './town';
import { country, dawn, flagCloth, footing, haloMat, horses, stoneWall, wave } from './fields';
import { gunGeo, join, solid } from './geo';

/* THE FIREFIGHT (Dawn, minute 3): from the clock tower you see their whole line across the fields north of town.
   Tap a volley: it hangs in the air and the camera drops behind your men. Tap their line: it goes back.
   Drag from your own soldiers: your army follows (army.ts). Page: firefight.html  ?easy  ?shot  ?t=<s>  ?bot=<skill> */
const q = new URLSearchParams(location.search), cine = new Cine(Number(q.get('dpr') ?? Math.min(devicePixelRatio, 1.6))), st = new Stage(cine, Number(q.get('q') ?? 1)), cam = st.camera, s = st.scene;
cam.far = 3000; cam.updateProjectionMatrix(); s.add(ground(new THREE.TextureLoader()));
for (const k of ['town', 'wall'] as const) s.add(build(k));
dawn(st); const land = country(on); s.add(land.group);
airOn(s); const puffs = new Puffs(1800, 2400); s.add(puffs.group);

// bullets: thin hot streaks in flight; cold and still when you hold them
const MAXB = 700, streak = new THREE.BoxGeometry(0.16, 0.16, 3.2), hot = new THREE.MeshBasicMaterial({ color: new THREE.Color(14, 3.2, 0.9), toneMapped: false }), cold = new THREE.MeshBasicMaterial({ color: new THREE.Color(2.2, 4.6, 9), toneMapped: false });
const bHot = new THREE.InstancedMesh(streak, hot, MAXB), bCold = new THREE.InstancedMesh(new THREE.BoxGeometry(0.26, 0.26, 2.0), cold, MAXB), halo = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), haloMat(), MAXB); halo.frustumCulled = false; halo.count = 0; halo.renderOrder = 12; s.add(halo); bHot.frustumCulled = bCold.frustumCulled = false; s.add(bHot, bCold);
const herd = horses(28), feet = footing(420); s.add(herd.mesh, feet.mesh); airOn(herd.mesh);
const M4 = new THREE.Matrix4(), Q = new THREE.Quaternion(), Z = new THREE.Vector3(0, 0, 1), one = new THREE.Vector3(1, 1, 1);

let F: Fire, army: Army | null = null, foes: Troop | null = null, riders: Troop | null = null, crowd: Crowd | null = null; const tg: number[] = [];
const line: Line = { total: 120, alive: () => army?.n ?? 0,
  aim: (R) => { if (!army) return null; army.targets(tg); const n = tg.length / 3; if (!n) return null; const i = Math.floor(R() * n) * 3; return { x: tg[i], z: tg[i + 2] }; },
  hit: (x, z, n) => (n && army && !(behind(x, z) && Math.random() < 0.75) ? army.hit(V(x, on(x, z), z), 2.4, n, 5) : 0) };
const fell = new Set<number>();
function start() { const round = Number((() => { try { return localStorage.getItem('ff.round'); } catch { return '1'; } })() ?? 1) || 1; F = new Fire(Math.random, q.has('easy') && round === 1, 120, Math.min(250, 140 + round * 20), line); if (round > 1) lesson = 3; fell.clear(); endAt = 0; foes?.reset(); if (lesson < 3 && !q.has('noteach')) lesson = 0; shell.on = false; }
let endAt = 0;
/** what each round adds, so NEXT BATTLE always promises something new */
const ROUNDS = [{ n: 'FIRST LIGHT', add: '' }, { n: 'THE RIDERS', add: 'CAVALRY' }, { n: 'TWO GUNS', add: 'A SECOND CANNON' }, { n: 'THE HILL', add: 'CAVALRY AND TWO GUNS' }];
const roundNow = () => { try { return Number(localStorage.getItem('ff.round') ?? 1) || 1; } catch { return 1; } };
const rid = { on: false, t: 0, x: 0, z: 0, vx: 0, vz: 0, frozen: false, thrown: false, to: V(), ft: 0, next: 12, ht: 0 }; /** teaching, one verb a beat: 0 tap the shot, 1 tap their line, 2 move away from the shell, 3 free */ let lesson = q.has('noteach') ? 3 : 0, follow = 0; const shell = { on: false, at: V(), t: 0, x: 0 };
(async () => {
  crowd = await Crowd.load('next/army.bin', { max: 600, shadowFar: 200, budget: 3e5 }); crowd.group.traverse((o) => { const m = (o as THREE.Mesh).material as THREE.Material | undefined; if (m && (m as THREE.MeshStandardMaterial).isMeshStandardMaterial) hookAir(m); }); crowd.rim.value.copy(st.sunDir); s.add(crowd.group);
  army = create(crowd, on, 120, { x: 0, z: OUR_Z + 3, yaw: 0, dress: [{ coat: 0x3a5a86, gear: 0x3a342b }, { coat: 0x33507a, gear: 0x2c2822 }, { coat: 0x466894, gear: 0x443c30 }] });
  riders = new Troop(crowd, 'soldier', 28, [{ coat: 0x3a1010, gear: 0x0e0b0a }, { coat: 0x5a1414, gear: 0x14100f }]);
  foes = new Troop(crowd, 'soldier', 250, [{ coat: 0x8a1c1c, gear: 0x1a1614 }, { coat: 0x701616, gear: 0x14100f }, { coat: 0x96281f, gear: 0x231a16 }]);
})();
const mark = new THREE.Mesh(new THREE.RingGeometry(9, 11, 40).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: new THREE.Color(2.6, 0.35, 0.15), transparent: true, depthWrite: false, toneMapped: false })); mark.userData.r = 11; mark.visible = false; s.add(mark);
// cover: stone walls a short dash ahead of your line; a farmhouse burning on the left
const WALLS = [[-38, -14, 318], [10, 34, 318], [-6, 6, 334]] as const;
{ const g = WALLS.map(([x0, x1, z]) => stoneWall(x0, x1, z, on));
  const m = new THREE.Mesh(join(g), solid({ rough: 0.95, metal: 0, wear: 0.9 })); m.castShadow = m.receiveShadow = true; s.add(m); airOn(m); }
const behind = (x: number, z: number) => WALLS.some(([x0, x1, wz]) => x > x0 - 0.5 && x < x1 + 0.5 && z < wz && z > wz - 7);
// their cannon, and the shell it throws: you can step out of its way, or stop it and send it back
const gun = new THREE.Mesh(gunGeo(), solid({ rough: 0.45, metal: 0.7, wear: 0.4 })); gun.scale.setScalar(1.8); gun.castShadow = true; s.add(gun); airOn(gun);
const ballM = new THREE.Mesh(new THREE.SphereGeometry(0.55, 12, 8), new THREE.MeshBasicMaterial({ color: new THREE.Color(10, 3, 0.8), toneMapped: false })); ballM.visible = false; s.add(ballM);
const ball = { on: false, p0: V(), p1: V(), p: V(), t: 0, dur: 4.2, frozen: false, thrown: false, to: V(), ft: 0, next: 14 };
function fireGun(at: THREE.Vector3) { ball.on = true; ball.frozen = ball.thrown = false; ball.t = 0; ball.p0.copy(gun.position).add(V(0, 2.4, -2)); ball.p1.copy(at); for (let i = 0; i < 16; i++) puffs.add({ p: ball.p0.clone().add(V((Math.random() - 0.5) * 2, 0, -1)), v: V((Math.random() - 0.5) * 3, 2, -4 - Math.random() * 4), life: 4, size: 2.4, grow: 4, col: new THREE.Color(0.5, 0.47, 0.43), a: 0.5 }); puffs.add({ p: ball.p0.clone(), life: 0.2, size: 6, col: new THREE.Color(12, 6, 2), kind: 1 }); }
const ballAt = (k: number, out: THREE.Vector3) => out.copy(ball.p0).lerp(ball.p1, k).setY(ball.p0.y + (ball.p1.y - ball.p0.y) * k + Math.sin(k * Math.PI) * 38);
start();
// their colours along the line: you can see from the tower where it stands and where it breaks
const flags = Array.from({ length: 7 }, (_, i) => { const g = new THREE.Group(), pole = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.1, 7.5, 5), new THREE.MeshStandardMaterial({ color: 0x2a2420, roughness: 0.8 })), cloth = flagCloth(3.4, 2.3, 1); pole.position.y = 3.7; cloth.position.y = 6.3; pole.castShadow = cloth.castShadow = true; g.add(pole, cloth); g.userData = { x: -45 + i * 15, cloth }; s.add(g); airOn(g); return g; });
// your banner: what you drag
const banner = new THREE.Group(); { const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.11, 10, 6), new THREE.MeshStandardMaterial({ color: 0x2a2420, roughness: 0.8 })); pole.position.y = 5; const cloth = flagCloth(4.6, 3.0, 0); cloth.position.set(0, 8.4, 0); banner.add(pole, cloth); banner.userData.cloth = cloth; s.add(banner); airOn(banner); }

// ---------- words ----------
const FACE = "Deadstill, 'Arial Narrow', sans-serif"; for (const [w, f] of [['600', 'bc600'], ['800', 'bc800']]) { const x = new FontFace('Deadstill', `url(next/font/${f}.woff2)`, { weight: w }); void x.load().then((y) => (document.fonts as unknown as { add(f: FontFace): void }).add(y)); }
const el = (css: string, html = '') => { const e = document.createElement('div'); e.style.cssText = css; e.innerHTML = html; return e; };
const ui = el(`position:fixed;inset:0;pointer-events:none;font-family:${FACE};color:#fff;text-shadow:0 2px 10px #000`); document.body.append(ui);
const bars = el('position:absolute;left:16px;right:16px;top:calc(12px + env(safe-area-inset-top))'); ui.append(bars);
const call = el('position:absolute;left:0;right:0;top:22%;text-align:center;opacity:0'); ui.append(call);
const ghost = el(`position:absolute;width:44px;height:44px;margin:-22px 0 0 -22px;border-radius:50%;background:rgba(255,255,255,.85);box-shadow:0 0 16px #8fc8ff;opacity:0`); ui.append(ghost);
const tagMen = el(`position:absolute;transform:translate(-50%,-100%);font:800 20px/1.1 ${FACE};text-align:center;color:#bfe0ff;opacity:0`, 'MOVE<br><span style="font-weight:600;font-size:15px;color:#fff">drag your men</span>'); ui.append(tagMen);
const hand = el('position:absolute;width:64px;height:64px;margin:-32px 0 0 -32px;border-radius:50%;border:3px solid #fff;box-shadow:0 0 18px #9cd2ff;opacity:0'); ui.append(hand);
const handTxt = el(`position:absolute;left:50%;top:72px;transform:translateX(-50%);white-space:nowrap;font:800 20px/1 ${FACE};text-shadow:0 2px 0 #000,0 0 12px #000`); hand.append(handTxt);
let callAt = -9; const say = (big: string, small = '') => { call.innerHTML = `<div style="font:800 56px/1 ${FACE};letter-spacing:1px;text-shadow:0 3px 0 #000,0 0 24px rgba(0,0,0,.9)">${big}</div>${small ? `<div style="font:600 18px/1.3 ${FACE};color:#d6e6f2;margin-top:6px">${small}</div>` : ''}`; call.style.opacity = '1'; callAt = performance.now(); };
const bar = (name: string, k: number, col: string, n: number) => `<div style="display:flex;align-items:center;gap:8px;margin-bottom:7px"><div style="font:800 15px/1 ${FACE};width:78px">${name}</div><div style="flex:1;height:14px;transform:skewX(-18deg);background:rgba(8,14,20,.62);box-shadow:0 0 0 1.5px rgba(255,255,255,.35);padding:2px"><div style="height:100%;width:${Math.round(k * 100)}%;background:linear-gradient(rgba(255,255,255,.35),transparent 55%),${col};box-shadow:0 0 10px ${col};-webkit-mask:repeating-linear-gradient(90deg,#000 0 9px,transparent 9px 11px);mask:repeating-linear-gradient(90deg,#000 0 9px,transparent 9px 11px)"></div></div><div style="font:800 17px/1 ${FACE};width:30px;text-align:right">${n}</div></div>`;
const end = el(`position:absolute;left:0;right:0;bottom:calc(40px + env(safe-area-inset-bottom));text-align:center;pointer-events:auto;display:none`); ui.append(end);

// ---------- camera: the tower, or down behind your men while you hold a volley ----------
const TOWER: [THREE.Vector3, THREE.Vector3] = [V(-22, 50, 248), V(0, 0, 350)], camP = TOWER[0].clone(), camL = TOWER[1].clone();
const toScreen = (x: number, y: number, z: number) => { const p = V(x, y, z).project(cam); return { x: (p.x * 0.5 + 0.5) * innerWidth, y: (0.5 - p.y * 0.5) * innerHeight, back: p.z > 1 }; };
function groundAt(px: number, py: number) { const o = cam.position.clone(), d = V((px / innerWidth) * 2 - 1, 1 - (py / innerHeight) * 2, 0.5).unproject(cam).sub(o).normalize(); let t = 0; for (let i = 0; i < 60; i++) { const p = o.clone().addScaledVector(d, t); const h = p.y - on(p.x, p.z); if (h < 0.3) return p; t += Math.max(0.5, h * 0.6); } return null; }

// ---------- input ----------
const cv = cine.renderer.domElement;
for (const type of ['pointerdown', 'pointermove', 'pointerup', 'pointercancel'] as const) cv.addEventListener(type, (e) => {
  if (army && lesson >= 2 && army.input(e, cam)) return; if (type !== 'pointerdown') return;
  if (F.over) { if (endAt && performance.now() - endAt > 1200) { end.style.display = 'none'; start(); } return; }
  if (rid.on && !rid.thrown) { if (rid.frozen) { const p = groundAt(e.clientX, e.clientY); if (p && p.z > OUR_Z + 15) { rid.thrown = true; rid.to.copy(p); rid.ft = 0; } return; } const sp = toScreen(rid.x, on(rid.x, rid.z) + 1, rid.z); if (!sp.back && Math.hypot(sp.x - e.clientX, sp.y - e.clientY) < 90) { rid.frozen = true; rid.ht = 0; say('HELD', 'Send the riders back into their line'); flash = 1; return; } }
  if (ball.on && !ball.thrown) { if (ball.frozen) { const p = groundAt(e.clientX, e.clientY); if (p && p.z > OUR_Z + 15) { ball.thrown = true; ball.to.copy(p); ball.ft = 0; } return; } const sp = toScreen(ball.p.x, ball.p.y, ball.p.z); if (!sp.back && Math.hypot(sp.x - e.clientX, sp.y - e.clientY) < 80 && ball.t > 0.4) { ball.frozen = true; say('HELD', 'Send it at their gun'); flash = 1; return; } }
  const h = F.hanging; if (h) { let p = groundAt(e.clientX, e.clientY); if (lesson === 1 && (!p || p.z <= OUR_Z + 15)) p = V(0, 0, F.foeZ); if (p && p.z > OUR_Z + 15) { if (F.send(p.x, p.z)) { /* camera follows it back up */ } else say('TOO SOON', 'Wait till it is close, then stop it'); } return; }
  const v = F.pick((b: Bullet) => { const sp = toScreen(b.x, b.y, b.z); return sp.back ? 1e9 : Math.hypot(sp.x - e.clientX, sp.y - e.clientY); }, 80);
  if (v) F.stop(v);
});

// ---------- the loop ----------
let t = 0, flash = 0, slow = 0, shake = 0, combo = 0, comboAt = -9, best = 0; const hit = V(), charge = { k: 0, l: 0 };
const boom = (n: number) => { slow = 0.7; shake = Math.min(1, 0.35 + n * 0.05); cine.hit.w = 0.35; if (F.t - comboAt < 9) combo++; else combo = 1; comboAt = F.t; best = Math.max(best, combo); };
function step(dt: number) {
  t += dt; const ripe = lesson === 0 && F.volleys.some((v) => !v.frozen && !v.done && v.t > v.dur * 0.62); const pace = F.pace * (ripe ? 0.1 : 1); if (army && foes) F.step(dt * (ripe ? 0.1 : 1));
  if (shell.on && army) { const was = shell.t; shell.t += dt; if (shell.t < 0) { mark.visible = false; } else { if (was < 0) { shell.at.copy(army.pos); say('THEIR GUN IS AIMING AT YOU', 'Drag your men out of the red ring'); ball.dur = 5.5; fireGun(shell.at); } const r = mark.userData.r as number; mark.position.set(shell.at.x, on(shell.at.x, shell.at.z) + 0.3, shell.at.z); mark.visible = true; (mark.material as THREE.MeshBasicMaterial).opacity = 0.5 + 0.4 * Math.sin(t * 10); void r;
    if (!ball.on || ball.frozen) { shell.on = false; mark.visible = false; if (ball.frozen || ball.thrown) { lesson = 3; ball.next = F.t + 9; } else { const inRing = army.pos.distanceTo(shell.at) < 12; if (inRing) shell.at.add(V(0, 0, 16)); const lost = 0; void inRing; for (let i = 0; i < 40; i++) puffs.add({ p: shell.at.clone().add(V((Math.random() - 0.5) * 10, 1, (Math.random() - 0.5) * 10)), v: V((Math.random() - 0.5) * 10, 6 + Math.random() * 8, (Math.random() - 0.5) * 10), life: 3.5, size: 3, grow: 3, col: new THREE.Color(0.25, 0.2, 0.16), a: 0.6 }); puffs.add({ p: shell.at.clone().setY(shell.at.y + 2), life: 0.3, size: 14, col: new THREE.Color(12, 6, 2), kind: 1 }); say(inRing ? 'CLOSE ONE!' : 'MISSED YOU', inRing ? 'Next time it will not miss. Move sooner' : 'Now hold, take cover, or charge their flank'); void lost; lesson = 3; ball.next = F.t + 9; ball.on = false; ballM.visible = false; } } } }
  for (const e of F.events.splice(0)) {
    if (e.k === 'fire') { for (let i = 0; i < 18; i++) { const x = e.x + (Math.random() - 0.5) * 34; puffs.add({ p: V(x, on(x, e.z) + 1.5, e.z - 0.5), v: V((Math.random() - 0.5) * 2, 1, -2), life: 4, size: 1.6, grow: 4, col: new THREE.Color(0.55, 0.52, 0.48), a: 0.35 }); puffs.add({ p: V(x, on(x, e.z) + 1.5, e.z - 1), life: 0.12, size: 1.4, col: new THREE.Color(9, 5, 1.6), kind: 1 }); } }
    if (e.k === 'stop') { if (lesson === 0) lesson = 1; say(e.perfect ? 'PERFECT' : 'HELD', e.perfect ? 'Now tap their line' : 'Tap their line to send it back'); flash = 1; }
    if (e.k === 'drop') say('IT SHOOK LOOSE', 'Stop it later, when it is close');
    if (e.k === 'hit') { hit.set(e.x, on(e.x, e.z), e.z); for (let i = 0; i < 30; i++) puffs.add({ p: hit.clone().add(V((Math.random() - 0.5) * 12, 1, (Math.random() - 0.5) * 8)), v: V((Math.random() - 0.5) * 6, 3 + Math.random() * 4, (Math.random() - 0.5) * 6), life: 3, size: 2.5, grow: 3, col: new THREE.Color(0.4, 0.34, 0.28), a: 0.5 }); if (e.n) boom(e.n); if (e.n) say(combo > 1 ? `${e.n} DOWN!  x${combo}` : `${e.n} DOWN!`, lesson <= 1 ? 'Their own shots, back at them' : ''); follow = 1.6; if (lesson === 1) { lesson = 2; shell.on = true; shell.t = -2.6; } }
    if (e.k === 'end') { endAt = performance.now(); end.style.display = 'block'; const left = line.alive() / line.total, stars = e.won ? (left > 0.75 ? 3 : left > 0.45 ? 2 : 1) : 0, gunTaken = ball.next > 900, round = Number(localStorage.getItem('ff.round') ?? 1) || 1;
      const prize = !e.won ? '' : gunTaken ? 'THEIR CANNON' : round === 1 ? 'RIFLE BATTERY' : 'VETERAN LINE'; if (e.won) { try { const c = JSON.parse(localStorage.getItem('deadstill.caught') ?? '[]'); c.push('ball'); if (gunTaken) c.push('cannon'); localStorage.setItem('deadstill.caught', JSON.stringify(c)); localStorage.setItem('ff.round', String(round + 1)); localStorage.setItem('ff.wins', String((Number(localStorage.getItem('ff.wins')) || 0) + 1)); } catch { /* private */ } }
      const wins = Number(localStorage.getItem('ff.wins')) || 0, goal = wins < 3 ? [3, 'CANNON WORKS'] : wins < 5 ? [5, 'AIRFIELD'] : [wins + 3, 'IRON BRIDGE'], nx = ROUNDS[round % ROUNDS.length];
      const pic = `<svg viewBox="0 0 120 54" width="132" height="60" style="display:block;margin:4px auto 2px"><path d="M4 50h112" stroke="#f2b84b" stroke-width="2"/><path d="M14 50V30l14-10 14 10v20M50 50V24h30v26M84 50V34h24v16" fill="#22303c" stroke="#f2b84b" stroke-width="2"/><path d="M58 24V8h6v16M70 24V12h6v12" fill="#22303c" stroke="#f2b84b" stroke-width="2"/><circle cx="61" cy="5" r="3" fill="#cfe3f2" opacity=".6"/><path d="M56 40h6M68 40h6M90 42h12" stroke="#ffcf7a" stroke-width="3"/></svg>`;
      const st3 = [0, 1, 2].map((i) => `<span style="font-size:46px;color:${i < stars ? '#f2b84b' : 'rgba(255,255,255,.25)'}">★</span>`).join('');
      end.innerHTML = `<div style="font:800 46px/1 ${FACE}">${e.won ? (e.held ? 'YOU HELD' : 'THEY BROKE') : 'YOUR LINE BROKE'}</div><div style="margin:6px 0">${st3}</div>` + (e.won ? `<div style="display:inline-block;margin:4px 0 14px;padding:10px 16px;border:2px solid #f2b84b;border-radius:6px;background:rgba(20,30,40,.85)"><div style="font:600 14px/1 ${FACE};color:#f2b84b">YOU TOOK</div><div style="font:800 26px/1.1 ${FACE}">${prize}</div>${pic}<div style="font:600 13px/1.2 ${FACE};color:#cfe3f2">Your people are building with it${best > 1 ? ` · best chain x${best}` : ''}</div><div style="font:800 15px/1.3 ${FACE};color:#fff;margin-top:6px">${(goal[0] as number) - wins} MORE ${(goal[0] as number) - wins === 1 ? 'WIN' : 'WINS'}: ${goal[1]}</div><div style="font:600 12px/1.2 ${FACE};color:#9fb6c6">Daily battle at 10 PM · same field for everyone</div></div>` : `<div style="font:600 18px/1.4 ${FACE};color:#d6e6f2;margin:8px 0 14px">Stop the volleys late, and send them back.</div>`) +
        `<div style="display:flex;gap:10px;justify-content:center"><div data-go="again" style="padding:14px 22px;background:#f2b84b;color:#0b0f15;font:800 22px/1 ${FACE}">${e.won ? `NEXT: ${nx.n}${nx.add ? `<div style="font:600 12px/1.2 ${FACE};margin-top:4px">NEW: ${nx.add}</div>` : ''}` : 'AGAIN'}</div>${e.won ? `<div data-go="town" style="padding:14px 22px;background:#1d2a36;color:#fff;font:800 22px/1 ${FACE}">SEE YOUR TOWN</div>` : ''}</div>`;
      end.querySelector('[data-go="town"]')?.addEventListener('click', () => { location.href = 'grow.html'; }); }
  }
  // their line, standing and firing; the ones hit go flying
  if (foes) F.foes.forEach((m, i) => { if (m.up) foes!.set(i, m.x, on(m.x, m.z), m.z, Math.PI, F.t % 3.4 < 0.4 ? 'Fire' : 'Aim', t + i * 0.13); else if (!fell.has(i)) { fell.add(i); foes!.toss(i, hit.distanceTo(V(m.x, hit.y, m.z)) < 14 ? hit : V(m.x, 0, m.z - 2), 7 + Math.random() * 5); } });
  foes?.update(dt * pace); army?.update(dt * pace);
  if (crowd) crowd.update(cam, dt);
  for (const g of flags) { const x = g.userData.x as number, near = F.foes.filter((m) => m.up && Math.abs(m.x - x) < 7).length; g.position.set(x, on(x, F.foeZ + 1.5), F.foeZ + 1.5); (g.userData.cloth as THREE.Mesh).rotation.y = Math.PI + 0.35 + Math.sin(t * 2.1 + x) * 0.3; g.rotation.z += ((near > 3 ? 0 : 1.45) - g.rotation.z) * Math.min(1, dt * 2.5); }
  // their gun swings to follow you
  gun.position.set(36, on(36, F.foeZ + 3), F.foeZ + 3); if (army) gun.rotation.y = Math.atan2(army.pos.x - gun.position.x, army.pos.z - gun.position.z);
  if (lesson === 3 && army && !F.over && !ball.on && F.t > ball.next) { ball.next = F.t + (F.easy ? 15 : ROUNDS[(roundNow() - 1) % ROUNDS.length].add.includes('CANNON') || ROUNDS[(roundNow() - 1) % ROUNDS.length].add.includes('GUNS') ? 6.5 : 11); ball.dur = 4.2; fireGun(army.pos.clone()); mark.position.set(army.pos.x, on(army.pos.x, army.pos.z) + 0.3, army.pos.z); }
  if (ball.on) { ballM.visible = true; (ballM.material as THREE.MeshBasicMaterial).color.setRGB(ball.frozen && !ball.thrown ? 2.2 : 10, ball.frozen && !ball.thrown ? 4.6 : 3, ball.frozen && !ball.thrown ? 9 : 0.8);
    if (!ball.frozen) { ball.t += dt * pace * (lesson === 2 && army && army.pos.distanceTo(shell.at) < 12 && ball.t > ball.dur * 0.5 ? 0.25 : 1); ballAt(Math.min(1, ball.t / ball.dur), ball.p); if (lesson === 3) { mark.visible = true; (mark.material as THREE.MeshBasicMaterial).opacity = 0.5 + 0.4 * Math.sin(t * 10); } if (ball.t >= ball.dur) { ball.on = false; ballM.visible = false; if (lesson === 3) { mark.visible = false; const lost = army ? army.hit(ball.p1.clone(), 11, F.easy ? 14 : 22, 9) : 0; for (let i = 0; i < 30; i++) puffs.add({ p: ball.p1.clone().add(V((Math.random() - 0.5) * 10, 1, (Math.random() - 0.5) * 10)), v: V((Math.random() - 0.5) * 10, 6 + Math.random() * 8, (Math.random() - 0.5) * 10), life: 3.5, size: 3, grow: 3, col: new THREE.Color(0.25, 0.2, 0.16), a: 0.6 }); say(lost ? `${lost} LOST` : 'MISSED YOU'); } } }
    else if (ball.thrown) { ball.ft += dt; ball.p.lerp(ball.to, Math.min(1, dt * 5)); if (ball.ft > 0.5) { ball.on = false; ballM.visible = false; mark.visible = false; hit.copy(ball.to); let n = 0; F.foes.forEach((m) => { if (m.up && n < 14 && Math.hypot(m.x - ball.to.x, m.z - ball.to.z) < 12) { m.up = false; m.fell = F.t; n++; } }); const gunHit = ball.to.distanceTo(gun.position) < 14; if (gunHit) { ball.next = F.t + 999; gun.rotation.z = 1.2; } for (let i = 0; i < 40; i++) puffs.add({ p: ball.to.clone().add(V((Math.random() - 0.5) * 12, 1, (Math.random() - 0.5) * 8)), v: V((Math.random() - 0.5) * 8, 5 + Math.random() * 6, (Math.random() - 0.5) * 8), life: 3, size: 3, grow: 3, col: new THREE.Color(0.35, 0.3, 0.25), a: 0.6 }); puffs.add({ p: ball.to.clone().setY(ball.to.y + 2), life: 0.3, size: 16, col: new THREE.Color(12, 6, 2), kind: 1 }); boom(n + (gunHit ? 8 : 0)); say(gunHit ? 'GUN DOWN!' : `${n} DOWN!`, gunHit ? `and ${n} with it` : ''); follow = 1.6; } }
    else { mark.visible = false; } }
  // round 2 on: riders charge your block from their end. Stop them dead, and throw them into their own line
  if (riders && army && lesson === 3 && !F.over && roundNow() >= 2 && ROUNDS[(roundNow() - 1) % ROUNDS.length].add.includes('CAVALRY') && !rid.on && F.t > rid.next) { const sd = Math.random() < 0.5 ? -1 : 1; rid.on = true; rid.frozen = rid.thrown = false; rid.x = sd * 58; rid.z = F.foeZ - 4; rid.t = 0; say('CAVALRY!', 'Tap the riders to stop them'); }
  if (riders && rid.on && army) { const n = riders.n; if (!rid.frozen) { const dx = army.pos.x - rid.x, dz = army.pos.z - rid.z, L = Math.hypot(dx, dz) || 1; rid.x += dx / L * 8.5 * dt * pace; rid.z += dz / L * 8.5 * dt * pace; rid.t += dt;
      if (L < 6) { rid.on = false; rid.next = F.t + 14; const lost = army.hit(army.pos.clone(), 7, F.easy ? 10 : 18, 6); say(`${lost} LOST`, 'Stop the riders before they reach you'); for (let i = 0; i < n; i++) riders.set(i, 9999, -999, 0, 0, 'Charge', 0); } }
    else if (rid.thrown) { rid.ft += dt; rid.x += (rid.to.x - rid.x) * Math.min(1, dt * 4); rid.z += (rid.to.z - rid.z) * Math.min(1, dt * 4); if (rid.ft > 0.55) { rid.on = false; rid.next = F.t + 14; hit.set(rid.to.x, on(rid.to.x, rid.to.z), rid.to.z); let k = 0; F.foes.forEach((m) => { if (m.up && k < 16 && Math.hypot(m.x - rid.to.x, m.z - rid.to.z) < 12) { m.up = false; m.fell = F.t; k++; } }); for (let i = 0; i < n; i++) riders.toss(i, hit, 10); boom(k + 6); say(`${k} DOWN!`, 'Their own riders, back at them'); follow = 1.6; } }
    else { rid.ht += dt; if (rid.ht > 3.5) { rid.frozen = false; } }
    if (rid.on || rid.thrown) for (let i = 0; i < n; i++) { const ox = ((i % 7) - 3) * 2.3 + Math.sin(i * 5.1) * 0.4, oz = Math.floor(i / 7) * 3.9 + Math.sin(i * 3.7) * 0.8; const yaw = Math.atan2(army.pos.x - rid.x, army.pos.z - rid.z); const y = on(rid.x + ox, rid.z + oz) + (rid.thrown ? Math.sin(Math.min(1, rid.ft / 0.55) * Math.PI) * 9 : 0); herd.set(i, rid.x + ox, y, rid.z + oz, yaw); riders.set(i, rid.x + ox, y + 1.22, rid.z + oz, yaw, 'Aim', i * 0.3); } }
  if (!rid.on) herd.mesh.count = 0; else { const run = !rid.frozen || rid.thrown; if (run) herd.gait.value += dt * pace * 11; /* the dust they raise is what you see first from the tower */ if (run && Math.random() < dt * pace * 60) puffs.add({ p: V(rid.x + (Math.random() - 0.5) * 17, on(rid.x, rid.z) + 0.5, rid.z + 4 + Math.random() * 12), v: V((Math.random() - 0.5) * 1.5, 0.9, 1.5), life: 3.6, size: 2.6, grow: 2.8, col: new THREE.Color(0.60, 0.47, 0.33), a: 0.42 }); }
  feet.clear(); if (army) { army.targets(tg); for (let i = 0; i < tg.length; i += 3) feet.add(tg[i], on(tg[i], tg[i + 2]), tg[i + 2]); F.foes.forEach((m) => { if (m.up) feet.add(m.x, on(m.x, m.z), m.z); }); if (rid.on && !rid.thrown) for (let i = 0; i < herd.mesh.count; i++) { herd.mesh.getMatrixAt(i, M4); feet.add(M4.elements[12], M4.elements[13], M4.elements[14], 2.6); } }
  if (riders) riders.update(dt * pace);
  // a charge: get in among them. Round their end it counts more than head on
  if (army && !F.over && lesson === 3) { const near = F.foes.filter((m) => m.up && Math.hypot(m.x - army!.pos.x, m.z - army!.pos.z) < 7); if (near.length) { const flank = Math.abs(army.pos.x) > 42 || army.pos.z > F.foeZ; charge.k += dt * (flank ? 7 : 2.5); charge.l += dt * (flank ? 0.8 : 2.2); while (charge.k >= 1 && near.length) { const m = near.pop()!; m.up = false; m.fell = F.t; charge.k--; } if (charge.l >= 1) { army.hit(army.pos.clone(), 5, Math.floor(charge.l), 4); charge.l -= Math.floor(charge.l); } if (performance.now() - callAt > 1200) say(flank ? 'FLANK CHARGE!' : 'CHARGE', flank ? 'Round their end: they fall twice as fast' : ''); hit.copy(army.pos); } }
  // bullets
  let nh = 0, nc = 0; for (const v of F.volleys) for (const b of v.bullets) { if (!b.live) continue; const frozen = v.frozen && !v.thrown; const d = frozen ? V(b.vx, 0, b.vz).normalize() : V(b.vx, 0, b.vz).normalize(); Q.setFromUnitVectors(Z, d); const jitter = frozen ? Math.sin(t * 40 + b.x) * 0.02 : 0; M4.compose(V(b.x, b.y + jitter, b.z), Q, one); if (frozen) { if (nc < MAXB) { halo.setMatrixAt(nc, M4); bCold.setMatrixAt(nc++, M4); } } else if (nh < MAXB) bHot.setMatrixAt(nh++, M4); }
  bHot.count = nh; bCold.count = halo.count = nc; halo.instanceMatrix.needsUpdate = true; (halo.material as THREE.ShaderMaterial).uniforms.uT.value = t; wave(t); bHot.instanceMatrix.needsUpdate = bCold.instanceMatrix.needsUpdate = true;
  // camera
  const h = F.hanging; let tp: THREE.Vector3, tl: THREE.Vector3;
  if (h) { let cx = 0, cz = 0; for (const b of h.bullets) { cx += b.x; cz += b.z; } cx /= h.bullets.length; cz /= h.bullets.length; tp = V(cx * 0.5, on(cx * 0.5, OUR_Z - 44) + 13, OUR_Z - 44); tl = V(cx, 2, cz + 26); }
  else if (army && army.held && army.mode === 'march') { tp = V(army.pos.x - 6, on(army.pos.x, army.pos.z) + 26, army.pos.z - 40); tl = V(army.pos.x, 0, army.pos.z + 34); } else if (follow > 0) { follow -= dt; tp = V(hit.x - 6, on(hit.x, hit.z - 24) + 10, hit.z - 26); tl = hit.clone(); } else { tp = TOWER[0]; tl = TOWER[1]; }
  const k = 1 - Math.exp(-dt * (h ? 3.2 : 1.4)); camP.lerp(tp, k); camL.lerp(tl, k); cam.position.copy(camP); cam.lookAt(camL);
  cine.hit.w = Math.max(0, cine.hit.w - dt * 1.6); if (shake > 0) { shake = Math.max(0, shake - dt * 1.8); cam.position.add(V((Math.random() - 0.5) * shake * 1.6, (Math.random() - 0.5) * shake * 1.2, 0)); } cine.hit.z = Math.max(0, cine.hit.z - dt * 2); if (flash > 0) { cine.hit.z = 0.5 * flash; flash = Math.max(0, flash - dt * 2); }
  // hints and bars
  const fv = F.volleys.find((v) => !v.frozen && !v.done); const first = lesson === 0 ? fv && fv.t > fv.dur * 0.55 : lesson === 3 && F.stops < 2 && fv; let hx = -99, hy = -99;
  if (shell.on && shell.t > 0) { /* the drag lesson owns the screen */ } else if (first && fv) { const b = fv.bullets[0]; const sp = toScreen(b.x, b.y, b.z); hx = sp.x; hy = sp.y; } else if (h && (lesson <= 1 || F.stops < 3)) { let sp = toScreen(0, on(0, F.foeZ) + 1.5, F.foeZ); if (army) { const fb = toScreen(army.pos.x, army.pos.y + 9, army.pos.z); if (Math.hypot(fb.x - sp.x, fb.y - sp.y) < 110) sp = toScreen(army.pos.x > 0 ? -24 : 24, on(0, F.foeZ) + 1.5, F.foeZ); } hx = sp.x; hy = sp.y; }
  if (army) { banner.position.copy(army.pos); banner.position.y = on(army.pos.x, army.pos.z); (banner.userData.cloth as THREE.Mesh).rotation.y = Math.sin(t * 2.3) * 0.25; const sp = toScreen(army.pos.x, army.pos.y + 11, army.pos.z), moved = army.pos.distanceTo(V(0, army.pos.y, OUR_Z + 3)) > 3; const showMen = lesson === 2 && shell.on && shell.t > 0 && army.pos.distanceTo(shell.at) < 13; tagMen.style.left = sp.x + 'px'; tagMen.style.top = sp.y + 'px'; tagMen.style.opacity = showMen ? '1' : '0'; const g = (t % 1.6) / 1.6, s0 = toScreen(army.pos.x, army.pos.y + 1, army.pos.z), s1 = toScreen(army.pos.x + 14, army.pos.y + 1, army.pos.z + 10); ghost.style.left = s0.x + (s1.x - s0.x) * g + 'px'; ghost.style.top = s0.y + (s1.y - s0.y) * g + 'px'; ghost.style.opacity = showMen ? String(Math.sin(g * Math.PI)) : '0'; }
  if (h) { call.style.opacity = '1'; callAt = performance.now(); }
  handTxt.textContent = h ? 'TAP THEIR LINE' : 'TAP THE SHOTS'; hand.style.left = hx + 'px'; hand.style.top = hy + 'px'; hand.style.opacity = hx > -90 ? String(0.55 + 0.45 * Math.sin(t * 8)) : '0';
  if (Math.floor(t * 10) !== Math.floor((t - dt) * 10)) bars.innerHTML = bar('THEIR LINE', F.alive(F.foes) / F.foes.length, '#e2493c', F.alive(F.foes)) + bar('YOUR LINE', line.alive() / line.total, '#6fb4ff', line.alive()) + `<div style="font:600 14px/1 ${FACE};color:#cfe3f2;text-align:right">${Math.max(0, Math.ceil(60 - F.t))} s</div>`;
  if (performance.now() - callAt > 1400) call.style.opacity = '0';
  // the farm and their camp still burn
  if (Math.random() < dt * 5) { const p = land.smoke[Math.floor(Math.random() * 3)], far = p.z > 400; puffs.add({ p: p.clone().add(V((Math.random() - 0.5) * 3, 0, 0)), v: V(0.8, far ? 3.2 : 2.6, 0.2), life: 11, size: far ? 3 : 2.2, grow: 5, up: 0.4, drag: 0.25, col: far ? new THREE.Color(0.3, 0.27, 0.27) : new THREE.Color(0.075, 0.068, 0.068), a: 0.5 }); }
  land.update(dt); puffs.update(dt); st.update(dt);
}
let last = performance.now(), warm = Number(q.get('t') ?? 0);
const frame = () => { const now = performance.now(), raw = Math.min(0.05, (now - last) / 1000); slow = Math.max(0, slow - raw); const dt = raw * (slow > 0 ? 0.28 : 1); last = now; if (warm > 0) { for (let i = 0; i < warm / 0.05; i++) step(0.05); warm = 0; } else step(dt); cine.render(s, cam); if (!q.has('shot')) requestAnimationFrame(frame); };
(window as unknown as { __ff: unknown }).__ff = { step, render: () => cine.render(s, cam), get F() { return F; }, get rid() { return rid; }, cine, cam, st, camP, camL };
requestAnimationFrame(frame);
