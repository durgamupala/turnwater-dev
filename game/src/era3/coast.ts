import * as THREE from 'three';
import { kick } from '../juice';
import { loadModel, url } from '../assets';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import type { Terrain } from '../world/terrain';
import type { TimePowers } from '../opening/uninvent';

// Era III opening, "The Coast That Isn't Yet" (design plan, era III headline). A real west-coast sea loch (region
// 'coast', tools/game/coast.py). The ebb has torn the plank boat off its beach and is carrying it onto the rocks:
//   0-10 s  the boat drifts, HOLD stops the tide (the boat freezes on the water)
//   Echo    shows the ship that isn't yet: the same hull, bigger, under a sail, running out of the loch with the wind
//   3 places on the shore give what it needs: a straight trunk (mast), the drying hides (sail), the bronze (to cut and pin it)
//   the tide turns and brings the boat in; the costly choice: strip the old boat to build the new one, or keep it safe
// Every model is a frozen pipeline item (era2_plankboat, drying_rack, windbreak_hide, stone_fire_pit, bronze_knife,
// clay_bowl_fired, quern, reed_basket) or a scatter-pipeline scan (dead_tree_trunk, rock_moss_set). Nobody stands near.
// The tide runs out over TIDE s of world time; reaching the rocks rewinds it (no fail state, the floor fallback).
const TIDE = 110, FIND = 6;
export const COAST = {
  start: { x: 509, z: -136 }, look: [-12, -4] as [number, number],
  drift0: { x: 527, z: -166 }, rocks: { x: 457, z: -312 }, beach: { x: 521, z: -150 },
  sites: [
    { key: 'trunk', name: 'A STRAIGHT TRUNK', part: 'mast', x: 470, z: -176 },
    { key: 'hides', name: 'THE DRYING HIDES', part: 'sail', x: 484, z: -92 },
    { key: 'bronze', name: 'THE BRONZE', part: 'pins', x: 452, z: -128 },
  ],
  sail: [[523, -156], [538, -178], [556, -240], [560, -330], [520, -480], [430, -640], [300, -860], [150, -1100]] as [number, number][],
};
export const COAST_CLEAR = [...COAST.sites.map((s) => ({ x: s.x, z: s.z, r: 7 })), { x: COAST.start.x, z: COAST.start.z, r: 9 }];
type Phase = 'drift' | 'turn' | 'choice' | 'sail' | 'keep' | 'end';

function glb(path: string) { return new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(path).then((g) => g.scene); }
function findMat(root: THREE.Object3D, re: RegExp) { let out: THREE.Material | null = null;
  root.traverse((o) => { const m = (o as THREE.Mesh).material as THREE.Material | undefined; if (!out && m && !Array.isArray(m) && re.test(m.name)) out = m; }); return out as THREE.Material | null; }

/** the rig the ship that isn't yet adds to the plank boat: mast, yard, a square hide sail, stays. L = hull length (m) */
function shipRig(L: number, wood: THREE.Material, hide: THREE.Material, cord: THREE.Material) {
  const g = new THREE.Group(); const H = L * 0.78, W = L * 0.5, SH = H * 0.62;
  const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.1, H, 10), wood); mast.position.y = H / 2; mast.name = 'mast'; mast.castShadow = true; g.add(mast);
  const yard = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.05, W * 1.08, 8), wood); yard.rotation.z = Math.PI / 2; yard.position.y = H * 0.93; yard.name = 'mast'; yard.castShadow = true; g.add(yard);
  // the sail: a hide sheet laced to the yard, bellied forward by the wind (vertices moved each frame: billow())
  const sg = new THREE.PlaneGeometry(W, SH, 14, 12); sg.translate(0, H * 0.93 - SH / 2 - 0.05, 0.08);
  sg.setAttribute('rest', sg.attributes.position.clone());
  const sail = new THREE.Mesh(sg, hide); sail.name = 'sail'; sail.castShadow = true; g.add(sail);
  const top = new THREE.Vector3(0, H, 0);
  for (const end of [new THREE.Vector3(0, 0.5, L * 0.47), new THREE.Vector3(0, 0.5, -L * 0.47), new THREE.Vector3(W * 0.5, H * 0.93 - SH, 0.3), new THREE.Vector3(-W * 0.5, H * 0.93 - SH, 0.3)]) {
    const a = end.y > 1 ? new THREE.Vector3(Math.sign(end.x) * W * 0.5, H * 0.93 - SH, 0.1) : top, b = end.y > 1 ? new THREE.Vector3(0, 0.6, end.x > 0 ? L * 0.3 : -L * 0.3) : end;
    const d = b.clone().sub(a), c = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, d.length(), 4), cord);
    c.position.copy(a).addScaledVector(d, 0.5); c.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize()); c.name = 'pins'; g.add(c); }
  return g;
}
function billow(rig: THREE.Object3D, t: number, wind: number) {
  const s = rig.getObjectByName('sail') as THREE.Mesh | undefined; if (!s) return;
  const P = s.geometry.attributes.position as THREE.BufferAttribute, R = s.geometry.attributes.rest as THREE.BufferAttribute; const bb = s.geometry.boundingBox ?? (s.geometry.computeBoundingBox(), s.geometry.boundingBox!);
  const w = (bb.max.x - bb.min.x) / 2, top = bb.max.y, h = bb.max.y - bb.min.y;
  for (let i = 0; i < P.count; i++) { const x = R.getX(i) / w, v = (top - R.getY(i)) / h;   // 0 at the yard, 1 at the foot
    const belly = (1 - x * x) * Math.sin(Math.min(1, v * 1.1) * Math.PI * 0.85) * (0.15 + 0.55 * wind) * w;
    const flutter = Math.sin(t * 5.3 + x * 3 + v * 4) * 0.025 * (1 - x * x) * v * (0.4 + wind);
    P.setZ(i, R.getZ(i) + belly + flutter); }
  P.needsUpdate = true; s.geometry.computeVertexNormals();
}

export class CoastChapter {
  group = new THREE.Group(); walker = new THREE.Vector3(); ctl: any = null;
  phase: Phase = 'drift'; p = 0; found = [false, false, false]; t = 0; outcome: string | null = null;
  private seaY = 0; private boat = new THREE.Group(); private hull!: THREE.Object3D; private L = 7; private rig!: THREE.Group;
  private ghost = new THREE.Group(); private ghostRig!: THREE.Group; private ghostT = 0; private ghostK = 0; echoOn = false; held = 0; echoed = false; private rewindT = -1; private rewindFrom = 0;
  private ghostMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(0.9, 0.75, 0.45), transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide });
  private ghostSolid = new THREE.MeshBasicMaterial({ color: new THREE.Color(1.5, 1.05, 0.5), transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide });
  private hud = document.createElement('div'); private msg = document.createElement('div'); private msgT = 0; private pins: HTMLDivElement[] = []; private echoBtn = document.createElement('button');
  private panel = document.createElement('div'); private turnT = 0; private turnFrom = new THREE.Vector3(); private endT = 0; private sailS = 0; private shot = new URLSearchParams(location.search).has('shot');
  private sitesG: THREE.Object3D[] = []; private rings: THREE.Mesh[] = []; private ringMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(1.4, 1.0, 0.45), transparent: true, opacity: 0.5, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide }); private holdBtn: HTMLElement | null = null;
  constructor(private terrain: Terrain, public powers: TimePowers, private ev: () => number, private camera: THREE.Camera) {}

  static async load(terrain: Terrain, powers: TimePowers, ev: () => number, camera: THREE.Camera, _dom: HTMLElement) {
    const c = new CoastChapter(terrain, powers, ev, camera); c.seaY = (terrain.info as any).sea?.level_m ?? 0;
    const g = (x: number, z: number) => terrain.heightAt(x, z);
    const place = (o: THREE.Object3D, x: number, z: number, yaw = 0, sink = 0) => { o.updateMatrixWorld(true); const lift = -new THREE.Box3().setFromObject(o).min.y + o.position.y;
      o.position.set(x, g(x, z) - sink + (Number.isFinite(lift) ? lift : 0), z); o.rotation.y = yaw; o.traverse((m) => { if ((m as THREE.Mesh).isMesh) { m.castShadow = true; m.receiveShadow = true; } }); c.group.add(o); return o; };
    const [boat, rack, wind, pit, knife, bowl, quern, basket] = await Promise.all(['era2_plankboat', 'drying_rack', 'windbreak_hide', 'stone_fire_pit', 'bronze_knife', 'clay_bowl_fired', 'quern', 'reed_basket'].map((id) => loadModel(id)));
    // the hull: long axis on local z
    const sx = boat.size.x, sz = boat.size.z; c.hull = boat.root; if (sx > sz) boat.root.rotation.y = Math.PI / 2; c.L = Math.max(sx, sz);
    const inner = new THREE.Group(); inner.add(boat.root); boat.root.position.y = -boat.box.min.y - boat.size.y * 0.42;   // ~40% of the hull's depth under water, loaded
    boat.root.traverse((m) => { if ((m as THREE.Mesh).isMesh) { m.castShadow = true; m.receiveShadow = true; } });
    { inner.updateMatrixWorld(true); const bc = new THREE.Box3().setFromObject(boat.root).getCenter(new THREE.Vector3()); boat.root.position.x -= bc.x; boat.root.position.z -= bc.z; }
    c.boat.add(inner); c.group.add(c.boat);
    const wood = (findMat(rack.root, /peeled/) ?? new THREE.MeshStandardMaterial({ color: 0x8a6a48 })) as THREE.Material;
    const hideM = (findMat(wind.root, /hide_flesh/) ?? new THREE.MeshStandardMaterial({ color: 0xb89a74 })) as THREE.MeshStandardMaterial;
    c.ghostSolid.map = hideM.map ?? null; const hide = hideM.clone(); hide.side = THREE.DoubleSide; hide.emissive = new THREE.Color(0.3, 0.25, 0.18); if (hide.map) hide.emissiveMap = hide.map; c.sailMat = hide;
    const cord = (findMat(rack.root, /rawhide/) ?? new THREE.MeshStandardMaterial({ color: 0x6b5236 })) as THREE.Material;
    c.rig = shipRig(c.L, wood, hide, cord); c.rig.visible = false; c.rig.position.y = boat.size.y * 0.1; inner.add(c.rig);
    // the ghost: the same hull and rig, 1.35x, light-only (Echo)
    const gh = boat.root.clone(true); gh.traverse((o) => { if ((o as THREE.Mesh).isMesh) (o as THREE.Mesh).material = c.ghostMat; });
    c.ghostRig = shipRig(c.L, c.ghostMat, c.ghostMat, c.ghostMat); c.ghostRig.position.y = boat.size.y * 0.1;
    c.ghost.add(gh, c.ghostRig); c.ghost.traverse((o) => { o.renderOrder = 3; });   /* after the sea (renderOrder 2) */ c.ghost.scale.setScalar(1.35); c.ghost.visible = false; c.group.add(c.ghost);
    // the shore places
    const S = COAST.sites;
    // the straight trunk: a tall pine standing alone on the slope (scatter scan), and a felled one already trimmed beside it
    try { const log = await glb(url('scatter/dead_tree_trunk.glb')); log.traverse((o) => { if (/LOD[12]$/.test(o.name)) o.visible = false; });
      c.sitesG[0] = place(log, S[0].x, S[0].z, 2.1, 0.05); } catch { c.sitesG[0] = new THREE.Group(); }
    { const gr = new THREE.Group(); gr.position.set(S[1].x, 0, S[1].z); c.sitesG[1] = gr;
      place(rack.root, S[1].x, S[1].z, 0.4); place(wind.root, S[1].x + 3.2, S[1].z + 2.1, 0.4 + Math.PI * 0.85);
      place(basket.root.clone(true), S[1].x - 1.4, S[1].z + 1.6, 1.1); }
    { place(pit.root, S[2].x, S[2].z, 0.3, 0.02); const k = knife.root; k.rotation.set(0, 0, 0); place(k, S[2].x + 1.1, S[2].z + 0.9, 2.2); k.position.y += 0.005;
      place(bowl.root, S[2].x - 1.0, S[2].z + 1.0, 0); place(bowl.root.clone(true), S[2].x - 1.35, S[2].z + 0.75, 1); place(quern.root, S[2].x + 0.6, S[2].z - 1.6, 0.5);
      c.sitesG[2] = new THREE.Object3D(); c.sitesG[2].position.set(S[2].x, 0, S[2].z); }
    // each place wears a faint ring of Echo light once the ship has been seen (they read from the start)
    for (const st of S) { const r = new THREE.Mesh(new THREE.RingGeometry(3.2, 3.6, 48), c.ringMat); r.rotation.x = -Math.PI / 2; r.position.set(st.x, g(st.x, st.z) + 0.15, st.z); r.visible = false; c.group.add(r); c.rings.push(r); }
    // the rocks the tide drives at: mossy scanned boulders breaking the surface off the point
    try { const rk = await glb(url('scatter/rock_moss_set_01.glb')); rk.traverse((o) => { if (/LOD[12]$/.test(o.name)) o.visible = false; });
      const R = COAST.rocks; [[0, 0, 3.2, 0], [5, 4, 2.4, 1.2], [-4, 6, 2.0, 2.3], [7, -3, 1.6, 0.6]].forEach(([dx, dz, s, yaw]) => { const r = rk.clone(true); r.scale.setScalar(s); place(r, R.x + dx, R.z + dz, yaw); r.position.y = Math.max(r.position.y, c.seaY - 1.6 * s * 0.5); }); } catch { /* the rocks read from the shore without them */ }
    // UI
    Object.assign(c.hud.style, { position: 'fixed', left: '16px', top: 'calc(14px + env(safe-area-inset-top))', color: '#f4ecd8', font: '600 13px system-ui', textShadow: '0 1px 4px #000', pointerEvents: 'none', zIndex: '5', lineHeight: '1.6', maxWidth: '62vw' });
    Object.assign(c.msg.style, { position: 'fixed', left: '6vw', right: '6vw', top: '34%', textAlign: 'center', color: '#ffe9c0', font: '600 20px system-ui', letterSpacing: '.1em', textShadow: '0 0 14px #c80, 0 1px 3px #000', pointerEvents: 'none', opacity: '0', transition: 'opacity .5s', zIndex: '5' });
    c.echoBtn.textContent = 'ECHO'; Object.assign(c.echoBtn.style, { position: 'fixed', right: '28px', bottom: '120px', width: '76px', height: '76px', borderRadius: '50%', border: '2px solid rgba(255,220,150,0.8)', background: 'rgba(40,30,10,0.35)', color: '#ffe9c0', font: '600 15px system-ui', zIndex: '5', touchAction: 'none', display: 'none' });
    c.echoBtn.addEventListener('pointerdown', (e) => { e.stopPropagation(); c.toggleEcho(); });
    addEventListener('keydown', (e) => { if (e.code === 'KeyE') c.toggleEcho(); });
    Object.assign(c.panel.style, { position: 'fixed', left: '0', right: '0', bottom: 'calc(36px + env(safe-area-inset-bottom))', display: 'none', flexDirection: 'column', alignItems: 'center', gap: '12px', zIndex: '7' });
    const btn = (label: string, sub: string, id: string) => { const b = document.createElement('button'); b.innerHTML = `${label}<br><span style="font:500 12px system-ui;opacity:.8;letter-spacing:.02em">${sub}</span>`;
      Object.assign(b.style, { width: 'min(330px, 86vw)', padding: '13px 14px', borderRadius: '12px', border: '1px solid rgba(255,220,150,0.7)', background: 'rgba(20,16,8,0.62)', color: '#ffe9c0', font: '600 15px system-ui', letterSpacing: '.08em', touchAction: 'manipulation' });
      b.addEventListener('click', (e) => { e.stopPropagation(); c.choose(id); }); return b; };
    c.panel.append(btn('STRIP THE OLD BOAT', 'Build the ship that isn\u2019t yet. If it fails, there is no boat.', 'strip'), btn('KEEP IT SAFE', 'Keep the boat as it is. The sail waits for another age.', 'keep'));
    if (!c.shot) document.body.append(c.hud, c.echoBtn); document.body.append(c.msg, c.panel);
    c.holdBtn = Array.from(document.querySelectorAll('button')).find((b) => b.textContent === 'Hold') as HTMLElement ?? null;
    c.p = 0.06; c.placeBoat(c.p); c.drawHud(); (window as any).__COAST = COAST;
    return c;
  }
  get allFound() { return this.found.every(Boolean); }
  private dirOf(p: number) { const a = COAST.drift0, b = COAST.rocks; return new THREE.Vector3(a.x + (b.x - a.x) * p, 0, a.z + (b.z - a.z) * p); }
  private placeBoat(p: number, at?: THREE.Vector3, yaw?: number) {
    const v = at ?? this.dirOf(p); this.boat.position.set(v.x, this.seaY, v.z);
    // adrift it lies across the ebb and turns slowly; under way it points where it goes
    this.boat.rotation.y = yaw ?? (Math.atan2(COAST.rocks.x - COAST.drift0.x, COAST.rocks.z - COAST.drift0.z) + 1.2 + p * 1.6);
  }
  say(t: string, s = 3.5) { this.msg.textContent = t; this.msg.style.opacity = '1'; this.msgT = s; }
  private drawHud() {
    if (this.phase !== 'drift' || !this.echoed) { this.hud.innerHTML = this.phase === 'drift' ? 'SAVE THE BOAT' : ''; return; }
    this.hud.innerHTML = 'BUILD THE SHIP THAT ISN\u2019T YET<br>' + COAST.sites.map((s, i) => `${this.found[i] ? '◆' : '◇'} ${s.name.toLowerCase()}`).join('<br>') +
      `<div style="margin-top:6px;width:150px;height:5px;background:rgba(255,255,255,.18);border-radius:3px"><div id="tw-tide" style="height:100%;width:${Math.round((1 - this.p) * 100)}%;background:#9fd0ff;border-radius:3px"></div></div><span style="font-size:11px;opacity:.75">TIDE TO THE ROCKS</span>`;
  }
  toggleEcho() { if (this.phase === 'end') return; this.echoOn = !this.echoOn;
    if (this.echoOn && !this.echoed) { this.echoed = true; this.lookT0 = performance.now(); this.ghostT = 0; this.say('A SHIP THAT ISN\u2019T YET', 4.5); kick(0.35, '#ffe2a8'); setTimeout(() => { if (this.phase === 'drift') this.say('FIND WHAT IT NEEDS ON THE SHORE', 4); }, 4800); this.drawHud(); }
    this.echoBtn.style.borderColor = this.echoOn ? '#ffd27a' : 'rgba(255,220,150,0.8)'; this.echoBtn.style.background = this.echoOn ? 'rgba(120,80,20,0.55)' : 'rgba(40,30,10,0.35)'; }
  choose(id: string) { if (this.phase !== 'choice') return; this.outcome = id; this.panel.style.display = 'none'; this.endT = 0;
    if (id === 'strip') { this.phase = 'sail'; this.rig.visible = true; this.rig.scale.set(1, 0.01, 1); kick(0.6, '#ffe2a8'); this.say('THE FIRST SAIL ON VEYRA', 5); this.sailS = 0; }
    else { this.phase = 'keep'; kick(0.25); this.say('THE OARS ARE ENOUGH. FOR NOW.', 5); } }
  /** test/shot hooks */
  find(i: number) { if (this.found[i]) return; this.found[i] = true; kick(0.45, '#ffd9a0'); this.say(COAST.sites[i].name); this.drawHud();
    if (this.allFound) { setTimeout(() => this.say('THE TIDE TURNS', 3.5), 2600); setTimeout(() => { if (this.phase === 'drift') { this.phase = 'turn'; this.turnT = 0; this.turnFrom.copy(this.boat.position); this.drawHud(); } }, 2600); } }

  private drawPins(pos: THREE.Vector3) {
    const cam = this.camera; const show = this.phase === 'drift' && this.echoed;
    if (!this.pins.length) for (const s of COAST.sites) { const d = document.createElement('div'); d.textContent = s.name;
      Object.assign(d.style, { position: 'fixed', left: '0', top: '0', transform: 'translate(-50%,-100%)', color: '#ffe9c0', font: '600 12px system-ui', letterSpacing: '.12em', textShadow: '0 0 8px #000, 0 0 12px #a60', pointerEvents: 'none', zIndex: '5', whiteSpace: 'nowrap', textAlign: 'center', display: 'none' });
      if (!this.shot) document.body.appendChild(d); this.pins.push(d); }
    const placed: [number, number][] = [];
    COAST.sites.forEach((s, i) => { const pin = this.pins[i], dist = Math.hypot(pos.x - s.x, pos.z - s.z);
      if (!show || this.msgT > 0 || this.found[i] || dist < FIND + 3) { pin.style.display = 'none'; return; }
      const p = new THREE.Vector3(s.x, this.terrain.heightAt(s.x, s.z) + 4, s.z).project(cam);
      const behind = p.z > 1, sx = behind ? -Math.sign(p.x || 1) : p.x, edge = behind || Math.abs(sx) > 0.6, cx = THREE.MathUtils.clamp(sx, -0.6, 0.6);
      let y = (-THREE.MathUtils.clamp(behind ? 0.2 : p.y, -0.5, 0.6) * 0.5 + 0.5) * innerHeight; const x = (cx * 0.5 + 0.5) * innerWidth;
      for (let k = 0; k < 4 && placed.some(([px, py]) => Math.abs(px - x) < 150 && Math.abs(py - y) < 34); k++) y -= 36; placed.push([x, y]);
      pin.style.display = 'block'; pin.style.left = `${x}px`; pin.style.top = `${y}px`;
      pin.innerHTML = `${edge && sx < 0 ? '\u2039 ' : ''}${s.name}${edge && sx > 0 ? ' \u203a' : ''}<br><span style="font-size:11px;opacity:.8">${Math.round(dist / 10) * 10} m</span>`; });
  }

  update(pos: THREE.Vector3, dt: number, dtReal: number) {
    if (document.getElementById('hints')) { dt = 0; this.placeBoat(this.p); }   // the first-play hints are up: the tide waits for the player
    this.t += dt; const held = this.powers.scale < 0.3; const tr = performance.now() / 1000;
    if ((this.msgT -= dtReal) < 0) this.msg.style.opacity = '0';
    if (this.ctl && !this.aimed) { this.aimed = true; const b = this.boat.position; this.ctl.yaw = Math.atan2(-(b.x - pos.x), -(b.z - pos.z)) + 0.12; this.ctl.pitch = -0.06; }
    if (this.ctl && this.phase === 'drift' && this.echoed && performance.now() - this.lookT0 < 3500) {   // by the clock, not per frame: a slow phone still gets the whole turn
      const b = this.ghost.position, want = Math.atan2(-(b.x - pos.x), -(b.z - pos.z)); if (this.lookY0 === null) this.lookY0 = this.ctl.yaw;
      const y0 = this.lookY0 ?? 0; let d = want - y0; d = Math.atan2(Math.sin(d), Math.cos(d)); const k = Math.min(1, (performance.now() - this.lookT0) / 1400); this.ctl.yaw = y0 + d * k * k * (3 - 2 * k); }
    if (this.ctl && this.phase !== 'drift') { const b = this.boat.position, want = Math.atan2(-(b.x - pos.x), -(b.z - pos.z)); let d = want - this.ctl.yaw; d = Math.atan2(Math.sin(d), Math.cos(d));
      this.ctl.yaw += d * Math.min(1, dtReal * 1.5); this.ctl.pitch += (-0.05 - this.ctl.pitch) * Math.min(1, dtReal * 1.5); }
    const busy = this.phase !== 'drift'; if (this.holdBtn) this.holdBtn.style.display = busy ? 'none' : ''; if (busy) this.echoBtn.style.display = 'none';
    this.drawPins(pos); this.rings.forEach((r, i) => { r.visible = this.echoed && !this.found[i] && this.phase === 'drift'; r.scale.setScalar(1 + 0.08 * Math.sin(tr * 2 + i)); }); this.ringMat.color.setRGB(0.55, 0.34, 0.1).multiplyScalar(Math.pow(2, -this.ev())); if (this.sailMat) this.sailMat.emissiveIntensity = Math.pow(2, -this.ev());
    if (this.phase === 'drift') {
      if (held) { this.held += dtReal; if (this.held > 0.8 && this.echoBtn.style.display === 'none') { this.echoBtn.style.display = 'block'; this.say('HELD. NOW ECHO: SEE WHAT IT COULD BE', 4.5); } }
      else if (!this.held && !this.hinted && this.t > 3.5) { this.hinted = true; this.say('HOLD TIME', 4); }
      if (!this.opened && this.t > 0.6) { this.opened = true; if (!this.shot) this.say('THE TIDE HAS TAKEN THE BOAT', 3); }
      if (this.holdBtn) this.holdBtn.style.boxShadow = !this.held && this.t > 3.5 ? `0 0 ${12 + 10 * Math.sin(tr * 5)}px #ffd27a` : '';
      if (this.echoBtn.style.display !== 'none') this.echoBtn.style.boxShadow = !this.echoed ? `0 0 ${12 + 10 * Math.sin(tr * 5)}px #ffd27a` : '';
      if (this.rewindT >= 0) { this.rewindT += dtReal; const k = Math.min(1, this.rewindT / 2.2); this.p = this.rewindFrom + (0.3 - this.rewindFrom) * (k * k * (3 - 2 * k)); if (k >= 1) this.rewindT = -1; }
      else { this.p += dt / TIDE * (this.t < 10 ? 2.2 : 1);   // the first seconds run fast: the danger reads at once
        if (this.p >= 1) { this.p = 1; this.rewindT = 0; this.rewindFrom = 1; kick(0.8, '#cfe6ff'); this.say('THE ROCKS. TIME REWINDS', 3); } }
      this.placeBoat(this.p);
      for (let i = 0; i < 3; i++) if (this.echoed && !this.found[i] && Math.hypot(pos.x - COAST.sites[i].x, pos.z - COAST.sites[i].z) < FIND) this.find(i);
      const bar = document.getElementById('tw-tide'); if (bar) bar.style.width = `${Math.round((1 - this.p) * 100)}%`;
    } else if (this.phase === 'turn') {   // the flood brings the boat in to the shingle below the start
      this.turnT += dt; const k = Math.min(1, this.turnT / 9), e = k * k * (3 - 2 * k); const B = new THREE.Vector3(COAST.beach.x, 0, COAST.beach.z);
      const v = this.turnFrom.clone().lerp(B, e); this.placeBoat(0, v, THREE.MathUtils.lerp(this.boat.rotation.y, Math.atan2(B.x - this.turnFrom.x, B.z - this.turnFrom.z), Math.min(1, dt)));
      if (k >= 1) { this.phase = 'choice'; this.panel.style.display = 'flex'; this.say('THE BOAT IS HOME. WHAT WILL IT BE?', 5); }
    } else if (this.phase === 'sail') {   // the rig rises, the hide fills, and she runs out of the loch on the ghost's course
      this.endT += dtReal; this.rig.scale.y = Math.min(1, this.rig.scale.y + dtReal * 0.6);
      if (this.endT > 2.5) { this.sailS = Math.min(1, this.sailS + dt * 0.012 * Math.min(1, (this.endT - 2.5) / 3)); const [p, yaw] = this.along(this.sailS); this.placeBoat(0, p, yaw); }
      if (this.endT > 13 && this.endT < 13 + dtReal + 1e-6) this.finish(['The first sail on Veyra.', 'By dusk it reached the far islands.', 'Somewhere, the Unturner turned to look.']);
    } else if (this.phase === 'keep') {
      this.endT += dtReal; if (this.endT > 7 && this.endT < 7 + dtReal + 1e-6) this.finish(['They kept the oars.', 'The ship that isn\u2019t yet waited for another age.']);
    }
    // the boat rides the swell (world time: it freezes when time is held)
    const b = this.boat.children[0]; b.position.y = Math.sin(this.t * 1.3) * 0.06; b.rotation.z = Math.sin(this.t * 0.9 + 1) * (this.phase === 'sail' ? 0.09 : 0.05); b.rotation.x = Math.sin(this.t * 1.1) * 0.025;
    if (this.rig.visible) billow(this.rig, this.t, this.phase === 'sail' ? 1 : 0.2);
    // the ghost: Echo shows it running out of the loch on the wind, again and again; found parts burn brighter
    this.ghostK += ((this.echoOn || this.phase === 'choice' ? 1 : 0) - this.ghostK) * Math.min(1, dtReal * 2.5);
    this.ghost.visible = this.ghostK > 0.01 && this.phase !== 'sail' && this.phase !== 'end'; const ek = Math.pow(2, -this.ev()); this.ghostMat.color.setRGB(0.42, 0.24, 0.06).multiplyScalar(ek); this.ghostSolid.color.setRGB(1.1, 0.7, 0.25).multiplyScalar(ek); this.ghostMat.opacity = 0.62 * this.ghostK; this.ghostSolid.opacity = 0.7 * this.ghostK;
    if (this.ghost.visible) { this.ghostT = this.phase === 'choice' ? 0.04 : (this.ghostT + dtReal / 40) % 1; const [gp, gy] = this.along(this.ghostT); this.ghost.position.set(gp.x, this.seaY + 0.35, gp.z); this.ghost.rotation.y = gy;
      this.ghost.rotation.z = Math.sin(tr * 0.9) * 0.08; billow(this.ghostRig, tr, 1);
      this.ghostRig.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; const i = COAST.sites.findIndex((s) => s.part === m.name); m.material = i >= 0 && this.found[i] ? this.ghostSolid : this.ghostMat; }); }
  }
  /** a point and heading along the sailing course, s in 0..1 */
  private along(s: number): [THREE.Vector3, number] {
    const P = COAST.sail, f = s * (P.length - 1), i = Math.min(P.length - 2, Math.floor(f)), u = f - i;
    const a = P[i], b = P[i + 1]; return [new THREE.Vector3(a[0] + (b[0] - a[0]) * u, 0, a[1] + (b[1] - a[1]) * u), Math.atan2(b[0] - a[0], b[1] - a[1])];
  }
  sailMat: THREE.MeshStandardMaterial | null = null; private completed = false; private hinted = false; private opened = false; private aimed = false; private lookT0 = 0; private lookY0: number | null = null;
  private complete() { if (this.completed) return; this.completed = true; dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'e3c1', outcome: this.outcome ?? undefined } })); }
  private finish(lines: string[]) { this.phase = 'end'; this.echoBtn.style.display = 'none'; this.hud.innerHTML = '';
    dispatchEvent(new CustomEvent('tw:fade', { detail: { lines, ms: 2200 } }));
    addEventListener('tw:faded', () => this.complete(), { once: true }); setTimeout(() => this.complete(), 9000); }
  /** shot/test: jump to a state */
  force(state: 'echo' | 'found' | 'choice' | 'strip' | 'keep') {
    if (state === 'echo') { this.held = 1; this.echoBtn.style.display = 'block'; if (!this.echoOn) this.toggleEcho(); }
    if (state === 'found') { this.force('echo'); [0, 1, 2].forEach((i) => { this.found[i] = true; }); this.drawHud(); }
    if (state === 'choice') { this.force('found'); this.phase = 'choice'; this.placeBoat(0, new THREE.Vector3(COAST.beach.x, 0, COAST.beach.z), 2.6); this.panel.style.display = 'flex'; }
    if (state === 'strip' || state === 'keep') { this.force('choice'); this.choose(state); }
  }
}
