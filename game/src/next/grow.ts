import { Pace } from './pace';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { airOn, hookAir, Cine, Puffs, seeded } from './cine';
import { loadKit } from './kit';
import { Crowd } from './crowd';
import { country, dawn, night, streetLamps } from './fields';
import { COMING, North } from './north';
import { Stage } from './stage';

/* YOUR WORLD BEHIND THE GLASS (test 1: catch it, keep it, it grows).
   What you stopped on the bridge goes home with your people and becomes part of your city. You pick the road they push next;
   overnight they invent from it, and the invention comes back to the bridge as a new card.
   Page: grow.html  ?caught=train,volley,jet  (else localStorage deadstill.caught)  ?reset  ?shot  ?t=<seconds> */
import { bridgeNext, next, words } from './revenge';
import { caught, FROM, gathering, load, overnight, ROADS, save, SAY, type Road, type Site } from './worldsave';
const q = new URLSearchParams(location.search);
import { build, ground, hC, LOOK, on, STEELM, V, WIDE } from './town';
// ---------- the page ----------
const cine = new Cine(Number(q.get('dpr') ?? Math.min(devicePixelRatio, 1.6))), st = new Stage(cine, Number(q.get('q') ?? 1)), cam = st.camera, s = st.scene;
cam.far = 3000; cam.updateProjectionMatrix(); s.add(ground(new THREE.TextureLoader()));
dawn(st, V(0, 0, 220)); cine.grade.exposure = 1.4; { const L = st.sun, sc = L.shadow.camera; sc.left = -210; sc.right = 210; sc.top = 130; sc.bottom = -130; sc.updateProjectionMatrix(); L.shadow.mapSize.setScalar(2048); L.shadow.bias = -0.0008; } const land = country(on, undefined, !q.has('day')); s.add(land.group);
/* in the day the town is the valley you see from your window: no fortress, no bridge, and their camp on the north hills */ const DAY = q.has('day'); if (DAY) { st.bare(); night(st); }
const puffs = DAY ? new Puffs(1500, 1500, new THREE.Color(0.12, 0.15, 0.24)) : new Puffs(1500, 1500); s.add(puffs.group);
if (DAY) { /* smoke is dark at night; only fire shines */ const add = puffs.add.bind(puffs); puffs.add = (o) => add(o.kind ? o : { ...o, col: o.col!.clone().multiplyScalar(0.22) }); s.add(streetLamps(on)); } const north = DAY ? new North(puffs) : null, foe = gathering(); if (north) { north.bring(foe.kind, foe.day); s.add(north.root); }
const FROM_SET = new Set<Site>(Object.values(FROM)), S = load(), fresh = caught().map((c) => FROM[c]).filter(Boolean); const queue: Site[] = []; const sites = new Map<Site, THREE.Object3D>();
for (const k of ['town', 'wall'] as Site[]) if (!S.built.includes(k)) { if (k === 'town' && !q.has('day') /* you woke up in it this morning */) queue.push(k); else S.built.push(k); }
overnight(S); for (const k of S.fresh ?? []) if (!queue.includes(k)) queue.push(k); S.fresh = [];
for (const k of fresh) if (!S.built.includes(k) && !queue.includes(k)) queue.push(k);
if (!fresh.length && !S.built.some((b) => FROM_SET.has(b)) && !queue.some((b) => FROM_SET.has(b))) queue.push('rail');
for (const k of S.built) { const o = build(k); sites.set(k, o); s.add(o); }
airOn(s);
// life: civilians in the streets, soldiers on the parade ground, a train on the line, a jet on the runway
let crowd: Crowd | null = null; const folk: { id: number; x: number; z: number; a: number; sp: number }[] = [], drill: number[] = [];
let loco: THREE.Object3D | null = null, jet: THREE.Object3D | null = null;
(async () => {
  try { crowd = await Crowd.load('next/army.bin', { near: { url: 'next/soldier.bin', map: 'next/soldier.webp' }, max: 600, shadowFar: 160, budget: 2.2e5 }); crowd.group.traverse((o) => { const m = (o as THREE.Mesh).material as THREE.Material | undefined; if (m && (m as THREE.MeshStandardMaterial).isMeshStandardMaterial) hookAir(m); }); crowd.rim.value.copy(st.sunDir); s.add(crowd.group);
    const R = seeded(5), coats = [0xd8c8a8, 0xc05a3c, 0x5f8fa8, 0xd09a4a, 0x8aa06a, 0xb8a0b0, 0xe0d8cc, 0x9a4a4a, 0x6a86b0]; for (let i = 0; i < 260; i++) { const a = R() * 6.28, r = 10 + R() * 85; folk.push({ id: crowd.add('civilian', { coat: coats[i % coats.length], gear: 0x8a6a4a }), x: Math.cos(a) * r * 1.2, z: 170 + Math.sin(a) * r, a: R() * 6.28, sp: 1 + R() * 0.6 }); }
    for (let i = 0; i < 160; i++) drill.push(crowd.add('soldier', { coat: i % 2 ? 0x5b6678 : 0x4b586c, gear: 0x5a4630 }));
  } catch (e) { console.warn(e); }
  try { const L = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder); const get = async (f: string, sc: number) => { const g = (await L.loadAsync('next/' + f)).scene; g.scale.setScalar(sc); g.traverse((o) => { if ((o as THREE.Mesh).isMesh) { o.castShadow = true; hookAir((o as THREE.Mesh).material as THREE.Material); } }); return g; };
    const lo = await get('loco.glb', 1.55); const h = new THREE.Group(); lo.rotation.y = -Math.PI / 2; h.add(lo); const kit = await loadKit(); for (let i = 1; i <= 4; i++) { const k = i % 2 === 0 && S.built.includes('armoured') ? kit.gunwagon : kit.wagon, w = new THREE.Mesh(k.lod, k.mat()); w.position.z = -10.8 - (i - 1) * 9.1; w.castShadow = true; h.add(w); } loco = h; s.add(h); h.visible = S.built.includes('rail');
    const j = await get('jet.glb', 1); j.rotation.y = -Math.PI / 2; const jh = new THREE.Group(); jh.add(j); jet = jh; s.add(jh); jh.visible = S.built.includes('airfield'); } catch (e) { console.warn(e); }
})();

// ---------- words on screen ----------
const FACE = "Deadstill, 'Arial Narrow', sans-serif"; for (const [w, f] of [['600', 'bc600'], ['800', 'bc800']]) { const x = new FontFace('Deadstill', `url(next/font/${f}.woff2)`, { weight: w }); void x.load().then((y) => (document.fonts as unknown as { add(f: FontFace): void }).add(y)); }
const el = (css: string, html = '', tag = 'div') => { const e = document.createElement(tag); e.style.cssText = css; e.innerHTML = html; return e; };
const ui = el(`position:fixed;inset:0;pointer-events:none;font-family:${FACE};color:#fff;text-shadow:0 2px 12px #000`); document.body.append(ui);
const top = el('position:absolute;left:18px;top:calc(14px + env(safe-area-inset-top));font:800 22px/1 inherit;letter-spacing:1px'); ui.append(top);
const cap = el('position:absolute;left:0;right:0;top:22%;text-align:center;transition:opacity .35s;opacity:0'); ui.append(cap);
const setTop = () => { top.innerHTML = `<span style="font:800 24px/1 ${FACE}">YOUR TOWN</span><br><span style="font:600 15px/1.6 ${FACE};color:#cfe3f2">DAY ${S.day} · ${S.built.length + queue.length - 1} BUILT</span>`; };
const say = (a: string, b: string) => { cap.innerHTML = a ? `<div style="font:600 18px/1.2 ${FACE};letter-spacing:.6px;color:#cfe3f2">${a}</div><div style="font:800 36px/1.05 ${FACE};letter-spacing:1px;margin-top:4px">${b}</div>` : ''; cap.style.opacity = a ? '1' : '0'; };
const GOLD = '#f2b84b', ICON: Record<Road, string> = {
  rail: '<path d="M8 30h32M12 24h24v-10h-6l-2-4h-12v14zM14 30v4M34 30v4" stroke="#fff" stroke-width="2.6" fill="none"/>',
  powder: '<path d="M6 24h22l4-4h8v8h-8l-4-4M10 28l-2 6M20 28l2 6" stroke="#fff" stroke-width="2.6" fill="none"/><circle cx="42" cy="12" r="3" fill="#f2b84b"/>',
  air: DAY ? '<path d="M3 9h42v3H3zM3 22h42v3H3zM10 12h1.6v10H10zM36.4 12H38v10h-1.6zM18 12h1.4v10H18zM28.6 12H30v10h-1.4z" fill="#fff"/><circle cx="24" cy="18" r="6" fill="#fff"/><path d="M23.2 4h1.6v28h-1.6z" fill="#f2b84b"/><path d="M19 24l-3 8M29 24l3 8" stroke="#fff" stroke-width="1.6"/><circle cx="16" cy="33" r="3" fill="#fff"/><circle cx="32" cy="33" r="3" fill="#fff"/>' : '<path d="M4 22l20-2 14-10h4l-8 12 10 2v4l-10 2 8 10h-4L24 30 4 28z" fill="#fff"/>',
};
const DAYLINE: Record<Road, string> = { rail: 'Your train rakes their line at dawn, and his first grab slips off.', powder: 'Four guns fire over your men at dawn. A new card at the bridge.', air: 'Two flyers dive on their line, in the fields and at the bridge.' };
const back = (box2: HTMLElement) => { const go = el(`display:block;margin:0 auto;border:0;padding:16px 34px;background:${GOLD};color:#0b0f15;font:800 26px/1 ${FACE};clip-path:polygon(4% 0,100% 0,96% 100%,0 100%);cursor:pointer`, q.has('day') ? 'GOOD MORNING' : 'BACK TO THE BRIDGE', 'button'); go.addEventListener('click', () => { location.href = q.has('day') ? 'day.html' : 'deadstill.html'; }); box2.append(go); };
/** a touch moves on to the next thing that rises */
addEventListener('pointerdown', () => { if (!phase && t > 0.6) t = START + (Math.floor((t - START) / PER) + 1) * PER; });
function choose() {
  const left = ROADS.filter((r) => !S.built.includes(r.gives));
  say('', ''); const box2 = el(`position:absolute;left:0;right:0;bottom:calc(18px + env(safe-area-inset-bottom));padding:0 14px;pointer-events:auto;transition:opacity .4s`);
  if (!left.length) { back(box2); ui.append(box2); return; }   // every road is walked: just the way back
  box2.append(el(`font:800 28px/1.05 ${FACE};text-align:center;margin-bottom:4px`, 'WHERE SHOULD YOUR PEOPLE PUSH?'), el(`font:600 16px/1.3 ${FACE};text-align:center;color:#cfe3f2;margin-bottom:12px`, q.has('day') ? 'They work through the night. It is ready in the morning.' : 'They invent overnight. You get it when you next strike back.'));
  const row = el('display:flex;gap:8px'); box2.append(row); ui.append(box2);
  for (const r of left) { const c = el(`flex:1;border:0;border-radius:6px;padding:12px 6px 10px;background:rgba(20,32,44,.92);color:#fff;text-align:center;cursor:pointer;font-family:${FACE};box-shadow:0 6px 18px rgba(0,0,0,.5)`, `<svg viewBox="0 0 48 40" width="58" height="48" style="display:block;margin:0 auto 6px">${ICON[r.k]}</svg><div style="font:800 24px/1 ${FACE}">${r.name}</div><div style="font:600 13px/1.25 ${FACE};color:${GOLD};margin-top:6px">${DAY && r.k === 'air' ? 'BIPLANES' : r.card}</div><div style="font:600 12px/1.25 ${FACE};color:#b9cbd8;margin-top:4px">${DAY ? DAYLINE[r.k] : r.line}</div>`, 'button');
    c.addEventListener('click', () => { S.road = r.k; save(S); row.style.opacity = '0'; box2.innerHTML = ''; box2.append(el(`font:800 30px/1.05 ${FACE};text-align:center`, q.has('day') ? 'THEY START AT ONCE' : 'TONIGHT THEY WORK ON IT'), el(`font:600 16px/1.3 ${FACE};text-align:center;color:#cfe3f2;margin:6px 0 14px`, q.has('day') ? 'Look for it on your ride.' : 'It will be ready when you next strike back.')); back(box2); });
    row.append(c); }
}

// ---------- the time-lapse ----------
/** by day every site is watched from the town's side, with the fields and the hills behind it */
const view = (k: Site): [THREE.Vector3, THREE.Vector3] => { const [p, l] = LOOK[k]; return DAY ? [V(l.x + (p.x - l.x) * 0.8, p.y * 0.9, Math.max(48, l.z - (p.z - l.z) * 0.75)), l] : [p, l]; }, HOMEWARD: [THREE.Vector3, THREE.Vector3] = DAY ? [V(52, 78, 62), V(-42, 0, 300)] : WIDE;
let t = Number(q.get('t') ?? 0), phase = 0, at = 0, cur: Site | null = null, rise = 0; const camP = HOMEWARD[0].clone(), camL = HOMEWARD[1].clone(), tgP = V(), tgL = V(); let orbit = 0;
const PER = 4.6, START = 1.4, cx = (k: Site) => LOOK[k][1];
function step(dt: number) {
  t += dt; land.update(dt); north?.update(dt, 0, innerHeight * 0.9); puffs.update(dt);
  // which site is rising now
  const i = Math.floor((t - START) / PER); const want = t < START ? null : queue[i] ?? null;
  if (want !== cur) { if (cur && sites.get(cur)) sites.get(cur)!.scale.y = 1; cur = want; rise = 0; if (cur) { const o = build(cur); airOn(o); sites.set(cur, o); s.add(o); o.scale.y = 0.001; if (!S.built.includes(cur)) S.built.push(cur); if (cur === 'rail' && loco) loco.visible = true; if (cur === 'airfield' && jet) jet.visible = true; const [a, b] = DAY && cur === 'jets2' ? ['YOUR PEOPLE INVENTED', 'THEIR OWN FLYERS'] : SAY[cur]; say(a, b); setTop(); } else if (t >= START && !phase) { phase = 1; at = t; const debt = next(); if (DAY && debt && bridgeNext()) say(`${debt.name.toUpperCase()} IS COMING WITH`, words(debt).toUpperCase()); else if (DAY) say(COMING[foe.kind].short.replace(' at dawn', '') + ' on the north hills', 'THEIR CAMP HAS GROWN'); else say('', ''); save(S); setTimeout(choose, q.has('shot') ? 0 : DAY ? 3200 : 900); } }
  if (cur) { rise = Math.min(1, rise + dt / 2.4); const o = sites.get(cur)!, e = 1 - Math.pow(1 - rise, 3); o.scale.y = Math.max(0.001, e); const c = cx(cur); if (rise < 0.8) for (let n = 0; n < 2; n++) puffs.add({ p: c.clone().add(V((Math.random() - 0.5) * 50, 0.5, (Math.random() - 0.5) * 36)).setY(on(c.x, c.z) + 0.5), v: V((Math.random() - 0.5) * 2, 1.5 + Math.random() * 2, (Math.random() - 0.5) * 2), life: 1.6 + Math.random() * 1.6, size: 2.5 + Math.random() * 4, grow: 2, col: new THREE.Color(0.24, 0.185, 0.135), a: 0.24 }); }
  // the camera: to each new site, then wide and slowly round
  if (cur) { tgP.copy(view(cur)[0]); tgL.copy(view(cur)[1]); } else { orbit += dt * 0.025; tgP.copy(HOMEWARD[0]).sub(HOMEWARD[1]).applyAxisAngle(V(0, 1, 0), Math.sin(orbit) * (DAY ? 0.1 : 0.25)).add(HOMEWARD[1]); tgL.copy(HOMEWARD[1]); }
  const k = 1 - Math.exp(-dt * (cur ? 1.6 : 0.8)); camP.lerp(tgP, k); camL.lerp(tgL, k); cam.position.copy(camP); cam.lookAt(camL);
  // smoke from the foundry
  if (S.built.includes('foundry') && Math.random() < dt * 30) { const i2 = Math.floor(Math.random() * 3), x = -128 + i2 * 16, y = on(-112, 150) + 39 * (sites.get('foundry')?.scale.y ?? 1); puffs.add({ p: V(x, y, 142), v: V(1.5 + Math.random(), 3 + Math.random() * 2, -0.5), life: 9, size: 4, grow: 5, col: new THREE.Color(0.07, 0.065, 0.06), a: 0.55, up: 0.4 }); if (Math.random() < 0.3) puffs.add({ p: V(x, y + 0.5, 142), v: V(0, 4, 0), life: 0.6, size: 1.6, col: new THREE.Color(5, 2, 0.6), kind: 1 }); }
  // life
  if (crowd) { for (const f of folk) { f.a += (Math.random() - 0.5) * dt * 0.6; const nx = f.x + Math.cos(f.a) * f.sp * dt, nz = f.z + Math.sin(f.a) * f.sp * dt; if (Math.hypot(nx / 1.2, nz - 170) > 98 || Math.abs(nx) < 3) f.a += Math.PI; else { f.x = nx; f.z = nz; } crowd.set(f.id, f.x, on(f.x, f.z), f.z, Math.PI / 2 - f.a, 'Walk', t * f.sp); }
    const bk = S.built.includes('barracks') && (sites.get('barracks')?.scale.y ?? 0) > 0.9; drill.forEach((id, n) => { const r = Math.floor(n / 16), c = n % 16, x = 50 + c * 3, z = 252 + r * 3 + ((t * 1.2) % 16) - 8 * (r % 2 ? 1 : 0); crowd!.set(id, bk ? x : 9999, bk ? on(x, z) : -999, z, Math.PI, 'March', t + n * 0.01); }); crowd.update(cam, dt); }
  if (loco) { const L = 440, u = (t * 9) % (2 * L), z = 40 + (u < L ? u : 2 * L - u); loco.position.set(0, on(0, z) + 0.45, z); loco.rotation.y = u < L ? 0 : Math.PI; }
  if (jet) { const u = (t % 14) / 14, z = 380 - u * 300, y = on(128, 200) + 1.2 + Math.max(0, u - 0.45) * Math.max(0, u - 0.45) * 380; jet.position.set(128, y, z); jet.rotation.set(Math.min(0.35, Math.max(0, u - 0.45) * 2), Math.PI, 0); }
  st.update(dt);
}
setTop(); const pace = new Pace({ cine, sun: st.sun, crowd: () => crowd, grass: land.grass, far: () => land.group.children.filter((o) => (o as THREE.InstancedMesh).isInstancedMesh) });
let last = performance.now(), warm = t; t = 0;
const frame = () => { const now = performance.now(); pace.frame(now - last); const dt = Math.min(0.05, (now - last) / 1000); last = now; if (warm > 0) { const n = Math.ceil(warm / 0.05); for (let i = 0; i < n; i++) step(0.05); warm = 0; } else step(dt); cine.render(s, cam); if (!q.has('shot')) requestAnimationFrame(frame); };
(window as unknown as { __grow: unknown }).__grow = { pace, step, frame, render: () => cine.render(s, cam), S };
requestAnimationFrame(frame);
