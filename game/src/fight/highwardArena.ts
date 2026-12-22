import * as THREE from 'three';
import { kick } from '../juice';
import { wave, type Arena, type Kind, type Spawn } from './arena';
import { fx, turnBone, type FightChapter, type Unit } from './fight';

// The Unmaking of Highward as a fight (Season 0 prologue). Four beats on one sky deck, 2 km up:
//   1 the locomotive unmakes and the Hollow step out of it: strike, dodge
//   2 the jet unmakes: a thrower and a brute: Freeze
//   3 the sky-tram's rope snaps over a crowd. FREEZE is the only thing holding it up, so you fight without it while they
//     run; it slips every few seconds and has to be caught again. Once they are clear the button reads DROP: lure the
//     Hollow under it and let go
//   4 the Unturner, on the glass bridge. He stands outside time: Freeze does nothing, and he slips any blow he sees
//     coming. Dodge his cut and he is open for a second. He cannot see your past lives at all: an Echo always lands
// Falling always loops (forgiving): nobody is stopped at the door of the game. All positions are city-local metres.

type P2 = { x: number; z: number };
type Tram = 'ride' | 'fall' | 'held' | 'clear' | 'drop' | 'down';
type Foe = 'off' | 'enter' | 'stalk' | 'wind' | 'long' | 'floor' | 'rewind' | 'open' | 'blinkOut' | 'blinkIn' | 'doom' | 'dead';
const DECK = 370, TRAM_H = 17, TRAM_HOLD = 8, TRAM_R = 5.6, CROWD_CLEAR = 13;
const FOE_HP = 24, FOE_P2 = 18, FOE_P3 = 9, FOE_TURN = 2, BAND = 2.2, LONG_L = 13, LONG_W = 0.7, FOE_REACH = 3.2, FOE_FILE = 't_man6.glb', FOE_RIM = new THREE.Color(1.5, 1.75, 2.2), FOE_HOT = new THREE.Color(3.2, 0.7, 0.12), FOE_OPEN = new THREE.Color(2.2, 1.5, 0.5);
const CITIZENS: [string, number, number, number][] = [   // file (the fully dressed ones only), coat colour (linear)
  ['t_woman1.glb', 0.05, 0.13, 0.15], ['t_man6.glb', 0.3, 0.27, 0.21], ['t_woman2.glb', 0.24, 0.12, 0.03], ['t_woman5.glb', 0.12, 0.13, 0.16],
  ['t_man2.glb', 0.04, 0.07, 0.14], ['t_woman4.glb', 0.32, 0.31, 0.29], ['t_woman2.glb', 0.1, 0.13, 0.07]];

/** The band's scanned people stand in for Highward's citizens: the tops, trousers and feet
 * of the fully dressed ones are dyed as a coat, dark trousers and boots (weave and folds kept); skin and hair are left alone */
export function dye(root: THREE.Object3D, coat: THREE.Color) {
  root.traverse((o) => {
    const m = o as THREE.SkinnedMesh; if (!m.isSkinnedMesh) return; const src = (Array.isArray(m.material) ? m.material[0] : m.material) as THREE.MeshStandardMaterial;
    if (/hair|face/.test(src.name)) return; const g = m.geometry;
    if (!g.getAttribute('aCloth')) { const si = g.getAttribute('skinIndex'), sw = g.getAttribute('skinWeight'), n = si.count, a = new Float32Array(n * 3);
      const part = m.skeleton.bones.map((b) => /^(Head|neck|hand_|index|middle|ring|pinky|thumb)/.test(b.name) ? -1 : /^(foot|ball)/.test(b.name) ? 2 : /^(pelvis|thigh|calf)/.test(b.name) ? 1 : 0);
      for (let i = 0; i < n; i++) for (let k = 0; k < 4; k++) { const q = part[si.getComponent(i, k)] ?? 0; if (q >= 0) a[i * 3 + q] += sw.getComponent(i, k); }
      g.setAttribute('aCloth', new THREE.BufferAttribute(a, 3)); }
    const c = src.clone(), u = { uCoat: { value: coat } };
    c.onBeforeCompile = (sh) => { Object.assign(sh.uniforms, u);
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 aCloth; varying vec3 vCloth;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvCloth = aCloth;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vCloth; uniform vec3 uCoat;')
        .replace('#include <map_fragment>', '#include <map_fragment>\n{ float cl = dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722)); float ct = vCloth.x + vCloth.y + vCloth.z; vec3 dy = vCloth.z > 0.5 ? vec3(0.022, 0.016, 0.012) : vCloth.y > max(vCloth.x, 0.45) ? vec3(0.035, 0.036, 0.042) : uCoat;\n diffuseColor.rgb = mix(diffuseColor.rgb, dy * clamp(cl / 0.1, 0.35, 1.8), smoothstep(0.35, 0.65, ct)); }'); };
    c.customProgramCacheKey = () => 'dye'; m.material = c;
  });
}

/** close t_man2's right hand round the hatchet's haft. His scan carries an open hand riding on index_03_r (no finger bones move it), so
 * the fingers are bent once, in that bone's bind frame, round the haft's axis, and the thumb folded over them. The forearm then turns
 * 80 degrees from elbow to wrist: the Chop clip left his palm facing back, so the hatchet ended behind his knee; now the thumb and
 * the head lead. The numbers are fitted to this body and this hatchet only: X = to the fingertips, Y = across to the thumb, Z = out of the back of the hand. */
function grip(root: THREE.Object3D, axe: THREE.Object3D) {
  const S0 = 0.03, R = 0.023, TH = 0.043, PY = 0.036, PZ = -0.008, bend = (s: number) => 0.02688 - 0.15389 * s - 2.48695 * s * s;   // knuckles, haft to finger middle, where the thumb starts, its hinge; the open fingers' own curve
  const F = new THREE.Matrix4().makeBasis(new THREE.Vector3(0.15112, 0.91513, 0.37377), new THREE.Vector3(0.94906, -0.24008, 0.20408), new THREE.Vector3(0.27649, 0.32389, -0.90479)).setPosition(0.09852, 0.10642, 0.06523);
  const bone = root.getObjectByName('index_03_r'); if (!bone) return;
  const wrist = new THREE.Vector3(-0.06, -0.01, 0.005), elbow = new THREE.Vector3(-0.0515, -0.3412, -0.0043).applyMatrix4(F.clone().invert()), arm = wrist.clone().sub(elbow), len = arm.length(); arm.divideScalar(len);
  const turn = (p: THREE.Vector3) => 1.4 * THREE.MathUtils.smoothstep(p.clone().sub(elbow).dot(arm) / len, 0.08, 0.95);
  root.traverse((o) => {
    const m = o as THREE.SkinnedMesh; if (!m.isSkinnedMesh) return; const b = m.skeleton.bones.findIndex((x) => x.name === 'index_03_r'), lower = m.skeleton.bones.map((x) => /^(lowerarm|hand|index|middle|ring|pinky|thumb).*_r$/.test(x.name)), si = m.geometry.getAttribute('skinIndex'), sw = m.geometry.getAttribute('skinWeight'); if (b < 0) return;
    const to = F.clone().invert().multiply(m.skeleton.boneInverses[b]).multiply(m.bindMatrix), back = to.clone().invert(), nTo = new THREE.Matrix3().getNormalMatrix(to), nBack = new THREE.Matrix3().getNormalMatrix(back);
    const P = m.geometry.getAttribute('position'), N = m.geometry.getAttribute('normal'), v = new THREE.Vector3(), n = new THREE.Vector3(); let p2: Float32Array | null = null, n2: Float32Array | null = null;
    for (let i = 0; i < P.count; i++) {
      let w = 0, low = 0; for (let j = 0; j < 4; j++) { const k = si.getComponent(i, j), q = sw.getComponent(i, j); if (k === b) w += q; if (lower[k]) low += q; } if (low < 0.02) continue;
      v.fromBufferAttribute(P, i).applyMatrix4(to); n.fromBufferAttribute(N, i).applyMatrix3(nTo).normalize();
      if (w >= 0.2 && v.x > S0 && v.y < TH) { const a = (v.x - S0) / R * 0.98, h = v.z - bend(v.x) + R, c = Math.cos(a), s = Math.sin(a); v.x = S0 + s * h; v.z = bend(S0) - R + c * h; n.set(n.x * c + n.z * s, n.y, n.z * c - n.x * s); }
      else if (w >= 0.2 && v.y >= PY && v.x > -0.01) { const a = Math.min(1, (v.x + 0.01) / 0.04) * 1.22, c = Math.cos(a), s = Math.sin(a), y = v.y - PY, z = v.z - PZ; v.y = PY + y * c + z * s; v.z = PZ + z * c - y * s; n.set(n.x, n.y * c + n.z * s, n.z * c - n.y * s); }
      { const a = turn(v); v.sub(wrist).applyAxisAngle(arm, a).add(wrist); n.applyAxisAngle(arm, a); }
      if (!p2 || !n2) { p2 = new Float32Array(P.count * 3); n2 = new Float32Array(P.count * 3); for (let k = 0; k < P.count; k++) for (let j = 0; j < 3; j++) { p2[k * 3 + j] = P.getComponent(k, j); n2[k * 3 + j] = N.getComponent(k, j); } }
      v.applyMatrix4(back).toArray(p2, i * 3); n.applyMatrix3(nBack).normalize().toArray(n2, i * 3);
    }
    if (p2 && n2) { m.geometry = m.geometry.clone(); m.geometry.setAttribute('position', new THREE.BufferAttribute(p2, 3)); m.geometry.setAttribute('normal', new THREE.BufferAttribute(n2, 3)); }   // the body is shared: only this one closes its hand
  });
  // the haft (its own x, head at +x, edge at +z) lies across the palm: head past the thumb, edge the way the knuckles point
  const at = new THREE.Matrix4().makeBasis(new THREE.Vector3(0, 1, 0), new THREE.Vector3(0, 0, 1), new THREE.Vector3(1, 0, 0)).setPosition(S0 + 0.061, -0.005 + 0.13, bend(S0) - R);
  axe.traverse((o) => { if (/whetstone/.test(o.name)) o.visible = false; });   // the model comes with its whetstone, which hung in the air by his arm
  const roll = new THREE.Matrix4().makeTranslation(wrist).multiply(new THREE.Matrix4().makeRotationAxis(arm, 1.4)).multiply(new THREE.Matrix4().makeTranslation(wrist.clone().negate()));
  bone.add(axe); F.clone().multiply(roll).multiply(at).decompose(axe.position, axe.quaternion, axe.scale);
}

export interface DeckOptions {
  origin: THREE.Vector3;                 // the city frame's world position (no rotation)
  plaza: P2; bridge: THREE.Vector3;      // island A's deck centre; the glass bridge's own origin
  cut?(what: 'rail' | 'flight' | 'tower1' | 'tower2'): void;   // unmake a piece of the city
  ev?(): number;
  /** planters, benches, lamps: the nearest free spot when (x, z) is inside one (city-local), else null */
  free?(x: number, z: number): P2 | null;
  need?(what: 'tram' | 'bridge'): void;       // its wave starts now: show it, or a stand-in until it has streamed in
}

export class DeckArena implements Arena {
  id = 'highward'; ember = null; escape = 1e9; forgiving = true;
  player = { file: 't_man2.glb', weapon: 'iron_hatchet', weaponSize: 0.42, dress: (r: THREE.Object3D) => dye(r, new THREE.Color(0.2, 0.022, 0.018)), hold: grip };
  files = [...CITIZENS.map((c) => c[0]), FOE_FILE];
  start: THREE.Vector3; face: THREE.Vector3; spawns: THREE.Vector3[];
  private base = [
    wave('r:0:0.6 r:0:1.1 r:1:4 r:2:4.6 r:0:7.5 r:3:8'),
    wave('r:1:0.5 r:2:0.9 t:3:2 b:0:4 r:4:7 r:5:7.4 t:0:9 r:3:11'),
    wave('r:0:4 r:1:4.6 t:2:6 r:2:8 t:3:9 r:1:11 b:0:14 r:3:15 r:0:17 b:2:20 r:1:21'),
    [],
  ];
  waves: Spawn[][] = this.base.slice(); private falls = 0; private at = 0;
  private taughtFreeze = true; private slowT = 0; private lessonOn: Unit | null = null; private stiffened = new Set<Unit>();
  // the Unturner speaks in curly quotes. His words sit where nothing urgent talks over them: the last wave's opening line is the Echo's (fight.ts nextWave),
  // and a thrower's warning cuts wave 2's line short, so those two taunts come in the breath before
  lines = {
    open: 'THEY ARE COMING OUT OF THE THINGS HE UNMAKES',
    wave: (n: number) => ['STRIKE THEM DOWN\n\u201cTHIS CITY SHOULD NEVER HAVE BEEN.\u201d', 'HE IS CUTTING FASTER. FREEZE ONE, THEN HIT IT', 'THE TRAM\n\u201cYOU CANNOT HOLD EVERYTHING.\u201d', 'THE UNTURNER'][n - 1],
    held: (n: number) => ['MORE ARE COMING\n\u201cI ONLY HAVE TO WIN ONCE.\u201d', 'LOOK UP\n\u201cYOU CANNOT HOLD EVERYTHING.\u201d', 'THEY ARE SAFE. NOW HE COMES HIMSELF'][n - 1] ?? '',
    spawned: (k: Kind, w: number, nth: number): [string, number] | null => w === 2 && k === 'runner' && nth === 5 ? ['BEHIND YOU', 1.3] : k === 'brute' && w === 2 ? ['A BRUTE. AXES BOUNCE OFF IT: FREEZE IT FIRST', 2.4] : k === 'thrower' && w === 2 ? ['A THROWER. DODGE THE SHARDS', 2] : null,
    won: [], lost: [],
  };

  tram: Tram = 'ride'; tramY = TRAM_H; tramNode: THREE.Object3D | null = null; tramAt: THREE.Vector3; over: { won: boolean } | null = null; fallen = 0;
  foe: Foe = 'off'; foeHp = FOE_HP; foeUnit: Unit | null = null;
  private tv = 0; private hold = 0; private misses = 0; private runT = 0; private emptyT = 0; private crowd: { u: Unit; from: THREE.Vector3; out: boolean }[] = [];
  private ft = 0; private windS = 0.72; private combo = 0; private hitsOpen = 0; private struckSaid = false; private echoSaid = false; private taught = false; private dodgeSaid = false; private echoCd = 0; private phase = 1; private swung = false; private blinkTo = new THREE.Vector3();
  private wedge: THREE.Mesh; private wedgeMat: THREE.MeshBasicMaterial; private chip = document.createElement('div'); private roll = { rolled: false };
  private W: (x: number, z: number) => THREE.Vector3;

  constructor(private o: DeckOptions) {
    const c = o.plaza; this.W = (dx, dz) => new THREE.Vector3(o.origin.x + c.x + dx, o.origin.y + DECK, o.origin.z + c.z + dz);
    this.start = this.W(17, -34); this.face = this.W(-4, -36.5);
    this.spawns = [this.W(6, -36.5), this.W(35, -31), this.W(16, -45.5), this.W(33, -15), this.W(26, -34), this.W(8, -34)];   // 4 and 5 = behind you, wherever you are (update)
    this.tramAt = this.W(31, -22);
    // where his cut will land: a wedge of hot light on the glass, filling as he winds up
    this.wedgeMat = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, depthWrite: false, vertexColors: true, side: THREE.DoubleSide, blending: THREE.AdditiveBlending });
    this.wedge = new THREE.Mesh(new THREE.RingGeometry(0.5, FOE_REACH, 24, 10, -0.75, 1.5).rotateX(-Math.PI / 2).rotateY(-Math.PI / 2), this.wedgeMat); this.wedge.visible = false;
    { const g = this.wedge.geometry, p = g.getAttribute('position'), c = new Float32Array(p.count * 3); for (let i = 0; i < p.count; i++) c.fill(0.08 + 0.92 * Math.pow(Math.hypot(p.getX(i), p.getZ(i)) / FOE_REACH, 5), i * 3, i * 3 + 3); g.setAttribute('color', new THREE.BufferAttribute(c, 3)); }   // bright at the edge of his reach
    Object.assign(this.chip.style, { position: 'fixed', left: '0', top: '0', transform: 'translate(-50%,-50%)', color: '#fff', font: '800 13px system-ui', letterSpacing: '.06em', textAlign: 'center', textShadow: '0 1px 5px #000, 0 0 12px #000', pointerEvents: 'none', zIndex: '5', display: 'none', whiteSpace: 'nowrap' });
    document.body.append(this.chip);
  }

  // ---------- ground ----------
  private get onBridge() { return this.foe !== 'off'; }
  private bx(x: number) { return this.o.origin.x + this.o.bridge.x + x; }
  private get bz() { return this.o.origin.z + this.o.bridge.z - 5.8; }
  ground() { return this.o.origin.y + (this.onBridge ? this.o.bridge.y + 1.6 : DECK) - this.fallen; }
  clamp(p: THREE.Vector3) {
    if (this.onBridge) { p.x = THREE.MathUtils.clamp(p.x, this.bx(26), this.bx(136)); p.z = THREE.MathUtils.clamp(p.z, this.bz - 1.25, this.bz + 1.25); return; }
    const ox = this.o.origin.x + this.o.plaza.x, oz = this.o.origin.z + this.o.plaza.z; let x = p.x - ox, z = p.z - oz;
    const r = Math.hypot(x, z); if (r > 46.5) { x *= 46.5 / r; z *= 46.5 / r; }
    // the tower (and room for the camera behind you), the locomotive's place, the fallen tram
    if (x > -21 && x < 20 && z > -31 && z < -2) { if (20 - x < z + 31) x = 20; else z = -31; }
    const off = (cx: number, cz: number, hx: number, hz: number) => { const dx = x - cx, dz = z - cz; if (Math.abs(dx) < hx && Math.abs(dz) < hz) { if (hx - Math.abs(dx) < hz - Math.abs(dz)) x = cx + Math.sign(dx || 1) * hx; else z = cz + Math.sign(dz || 1) * hz; } };
    off(-6, -36, 4.4, 2.1); if (this.tram === 'down') off(31, -22, 5.2, 2);
    p.x = ox + x; p.z = oz + z;
    const q = this.o.free?.(p.x - this.o.origin.x, p.z - this.o.origin.z); if (q) { p.x = this.o.origin.x + q.x; p.z = this.o.origin.z + q.z; }
  }

  view() { return this.onBridge ? { back: 4.1, right: 0.95 } : { back: 3.9, right: 0.85 }; }   // far enough aside that you don't hide the one you are fighting

  lens(p: THREE.Vector3) { if (this.onBridge) p.z = THREE.MathUtils.clamp(p.z, this.bz - 1.35, this.bz + 1.35); }   // inside the bridge's rails

  // ---------- waves ----------
  waveStart(f: FightChapter, n: number) {
    // the lesson before the mercy (this is the first ten minutes of the game, and axes bounce off a brute): on the third try time slows as
    // a brute winds up and FREEZE beats; from the fourth each brute stiffens by itself once as it reaches you; two fewer runners a try from
    // the third; and from the sixth one brute fewer a try, so nobody is stuck here for good
    this.falls = n === this.at ? this.falls + 1 : 0; this.at = n; let cut = Math.max(0, this.falls - 1) * 2, brutes = Math.max(0, this.falls - 4);
    this.taughtFreeze = this.falls < 2; this.slowT = 0; this.stiffened.clear();
    this.waves[n - 1] = this.base[n - 1].slice().reverse().filter((s) => !(s.k === 'runner' && cut > 0 && cut--) && !(s.k === 'brute' && brutes > 0 && brutes--)).reverse();
    if (n === 1 && !f.loops) this.o.cut?.('rail'); if (n === 2 && !f.loops) this.o.cut?.('flight');
    if (n === 3 || n === 4) this.o.need?.(n === 3 ? 'tram' : 'bridge'); if (n < 3) this.setCrowd(f); if (n === 3) { this.tram = 'ride'; this.tramY = TRAM_H; this.tv = 0; this.hold = 0; this.runT = 0; this.emptyT = 0; this.setCrowd(f, true); f.el.freeze.textContent = 'FREEZE';
      f.pos.x = this.W(25, 0).x; f.pos.z = this.W(0, -30).z; f.ctl.yaw = Math.atan2(-(this.tramAt.x - f.pos.x), -(this.tramAt.z - f.pos.z)); f.ctl.pitch = 0.06; this.look = 0; }   // you start 10 m from the crowd, near enough to see their faces, the tram above them
    f.el.msg.style.top = n === 3 ? '40%' : '30%';   // under the tram, not over it
    if (n === 4) this.enterFoe(f);
  }
  waveOver() { return this.foe === 'off' ? this.tram === 'down' || this.tram === 'ride' : this.foe === 'dead'; }   // never waits for a file: see need() and setCrowd()
  hud(f: FightChapter) {
    if (this.foe !== 'off') { const n = Math.ceil(Math.max(0, this.foeHp) / 3); return `THE UNTURNER  ${'\u25c6'.repeat(n)}${'\u25c7'.repeat(FOE_HP / 3 - n)}`; }
    const left = f.units.filter((u) => u.state !== 'dead' && u.state !== 'dying').length + this.waves[f.wave - 1].length - f.spawned; return `HIGHWARD  \u00b7  ${left} HOLLOW`;
  }

  // ---------- 3 the tram ----------
  private setCrowd(f: FightChapter, now = false) {
    // `now`: the tram wave starts, so anyone who has not streamed in is played by someone who has
    const here = CITIZENS.map((c) => c[0]).filter((x) => f.has(x)); if (here.length < CITIZENS.length && !now) return;
    if (!this.crowd.length) CITIZENS.forEach(([want, r, g, b], i) => { const file = f.has(want) ? want : here.length ? here[i % here.length] : this.player.file; const a = i * 2.4, d = 0.7 + (i % 3) * 0.85; const from = this.tramAt.clone().add(new THREE.Vector3(Math.cos(a) * d * 1.3, 0, Math.sin(a) * d));
      const u = f.spawn('runner', from, null, 0, file); u.root.scale.setScalar(0.94 + (i % 4) * 0.03); dye(u.root, new THREE.Color(r, g, b)); this.crowd.push({ u, from, out: false }); });
    this.crowd.forEach((c, i) => { c.out = false; c.u.root.visible = true; c.u.root.position.copy(c.from).setY(this.ground()); c.u.root.rotation.y = i * 2.4 + Math.PI; });
  }
  private tickCrowd(f: FightChapter, dt: number) {
    const running = this.tram === 'held'; if (running) this.runT += dt; const door = this.W(24, 12);
    this.crowd.forEach((c, i) => { const r = c.u.root, p = r.position; if (c.out && !r.visible) return; let sp = 0;
      if ((running || c.out) && this.runT > 0.5 + i * 1.25) { const dx = door.x - p.x, dz = door.z - p.z + (i % 3 - 1) * 1.5, L = Math.hypot(dx, dz); sp = 4.3; r.rotation.y += Math.atan2(Math.sin(Math.atan2(dx, dz) - r.rotation.y), Math.cos(Math.atan2(dx, dz) - r.rotation.y)) * Math.min(1, dt * 8);
        p.x += Math.sin(r.rotation.y) * sp * dt; p.z += Math.cos(r.rotation.y) * sp * dt; if (Math.hypot(p.x - this.tramAt.x, p.z - this.tramAt.z) > CROWD_CLEAR - 6) c.out = true; if (L < 2.5) r.visible = false; }
      p.y = this.ground(); c.u.walk.timeScale = sp ? 2.4 : 0.12; c.u.mixer.update(dt);
      if (!sp && this.tram !== 'ride') { r.updateMatrixWorld(true); const right = new THREE.Vector3(Math.cos(r.rotation.y), 0, -Math.sin(r.rotation.y)); turnBone(c.u.spine, right, 0.45); turnBone(c.u.arm.up, right, -2.2); turnBone(c.u.arm.lo, right, -0.9);   // they cower, an arm over the head
        turnBone(r.getObjectByName('upperarm_l') as THREE.Bone, right, -1.9); turnBone(r.getObjectByName('lowerarm_l') as THREE.Bone, right, -1); } });
    void f;
  }
  private look = 0;
  private tickTram(f: FightChapter, dt: number) {
    // the snap turns your head to it (0.9 s, then the view is yours again)
    if (this.look > 0) { this.look -= dt; const y = Math.atan2(-(this.tramAt.x - f.pos.x), -(this.tramAt.z - f.pos.z)) - f.ctl.yaw; f.ctl.yaw += Math.atan2(Math.sin(y), Math.cos(y)) * Math.min(1, dt * 7); f.ctl.pitch += (0.4 - f.ctl.pitch) * Math.min(1, dt * 6); }
    const live = f.units.filter((u) => u.state !== 'dead' && u.state !== 'dying');
    if (this.tram === 'ride') { if (f.wave === 3 && f.waveT > 1.6) { this.tram = 'fall'; this.tv = 0; this.look = 0.9; f.freezeCd = 0; f.say('FREEZE THE TRAM!', 3.4); kick(0.7); fx('h_snap', this.tramAt); } }
    else if (this.tram === 'fall') { const slow = 0.42 / (1 + this.misses * 0.35); this.tv += 9.8 * dt * slow; this.tramY -= this.tv * dt * slow;   // your own sense of time stretches while it falls
      if (this.tramY <= 2.2) { this.misses++; kick(1, 'rgba(255,220,180,.6)'); f.loop('THE TRAM FELL ON THEM'); return; } }
    else if (this.tram === 'held') { const was = this.hold; this.hold -= dt; if (was > 2.5 && this.hold <= 2.5) { f.freezeCd = Math.min(f.freezeCd, 0.2); f.say('IT IS SLIPPING. FREEZE IT AGAIN', 2); fx('h_slip', this.tramAt); }
      if (this.hold <= 0) { this.tram = 'fall'; this.tv = 0; }
      if (this.crowd.every((c) => c.out)) { this.tram = 'clear'; this.hold = 16; f.freezeCd = 0; f.el.freeze.textContent = 'DROP'; fx('h_clear', this.tramAt); f.say('THEY ARE CLEAR. LURE THE HOLLOW UNDER IT.\nTHEN DROP IT', 3.4); f.el.msg.style.whiteSpace = 'pre-line'; } }
    else if (this.tram === 'clear') { this.hold -= dt; if (!live.length && f.spawned === this.waves[2].length) this.emptyT += dt; if (this.hold <= 0 || this.emptyT > 1) this.drop(f); }
    else if (this.tram === 'drop') { this.tv += 9.8 * 1.6 * dt; this.tramY -= this.tv * dt; if (this.tramY <= 0) this.crash(f, live); }
  }
  private drop(f: FightChapter) { this.tram = 'drop'; this.tv = 3; f.el.freeze.textContent = 'FREEZE'; }
  private crash(f: FightChapter, live: Unit[]) {
    this.tramY = 0; this.tram = 'down'; kick(1); f.stop = 0.12; fx('h_crash', this.tramAt); fx('f_shatter', this.tramAt, { mute: true }); let n = 0;
    for (const u of live) if (u.state !== 'spawn' && Math.hypot(u.root.position.x - this.tramAt.x, u.root.position.z - this.tramAt.z) < TRAM_R) { u.hp = 0; f.kill(u, true, false); n++; }
    for (let i = 0; i < 90; i++) { const a = Math.random() * 6.28, d = 2 + Math.random() * 3; f.dust.emit(new THREE.Vector3(this.tramAt.x + Math.cos(a) * d, this.ground() + 0.2, this.tramAt.z + Math.sin(a) * d), new THREE.Color(0.9, 0.8, 0.65), 3); }
    if (Math.hypot(f.pos.x - this.tramAt.x, f.pos.z - this.tramAt.z) < 4.2) f.hurt(40, this.tramAt);
    f.say(n > 1 ? `${n} CRUSHED` : n ? 'CRUSHED' : 'IT IS DOWN', 1.4);
  }

  // ---------- 4 the Unturner ----------
  private enterFoe(f: FightChapter) {
    const first = this.foe === 'off'; this.foe = 'enter'; this.ft = 0; this.combo = 0; this.hitsOpen = 0; if (!first) this.foeHp = Math.min(FOE_HP, this.foeHp + 1);   // what you did to him stays done
    if (first) { this.crowd.forEach((c) => { f.group.remove(c.u.root); }); f.group.add(this.wedge); kick(0.9, 'rgba(235,245,255,.95)'); }
    f.pos.set(this.bx(56), this.ground(), this.bz); f.ctl.yaw = -Math.PI / 2; f.ctl.pitch = -0.04;
    if (this.foeUnit) f.group.remove(this.foeUnit.root);
    const u = this.foeUnit = f.spawn('brute', new THREE.Vector3(this.bx(66), 0, this.bz), FOE_RIM, 0, f.has(FOE_FILE) ? FOE_FILE : undefined); u.state = 'chase'; u.u.uCut.value = 1; u.root.scale.setScalar(1.35); u.root.rotation.y = -Math.PI / 2;
    // everything the Hollow are not: pale, solid, unhurried, and a cut of light in his hand
    u.root.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) { const s = m.material as THREE.MeshStandardMaterial; s.color.setRGB(0.5, 0.53, 0.58); s.roughness = 0.42; } });
    const hand = u.root.getObjectByName('hand_r'); if (hand) { const b = new THREE.Mesh(new THREE.BoxGeometry(0.035, 1.3, 0.085), this.blade); b.position.set(0, 0.66, 0.02); hand.add(b);
      const g = new THREE.Mesh(new THREE.CapsuleGeometry(0.11, 1.2, 4, 12), this.bladeGlow); g.position.copy(b.position); hand.add(g); }   // a bright core in a halo: his blade reads at phone size
    this.moveN = 0; this.iceT = 0; this.lane.visible = false; for (const b of this.bands) { b.visible = false; if (first) f.group.add(b); } if (first) f.group.add(this.lane);
  }
  private blade = new THREE.MeshBasicMaterial({ color: 0xffffff }); private bladeGlow = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.2, depthWrite: false, blending: THREE.AdditiveBlending });
  // which move he brings after the next step out of time: 'cut' in the first phase, then the floor and the long cut join in
  private moveN = 0; private get move(): 'cut' | 'long' | 'floor' { return this.phase === 2 ? (this.moveN % 3 === 0 ? 'floor' : 'cut') : this.phase === 3 ? (['long', 'cut', 'floor', 'cut'] as const)[this.moveN % 4] : 'cut'; }
  private bandX = 0; private beat = 0; private beats = 2; private openS = 1.45; private iceT = 0; private turns = 0; private turned = 0;
  private bands = Array.from({ length: 9 }, () => { const m = new THREE.Mesh(new THREE.PlaneGeometry(BAND * 0.94, 3.1).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending })); m.visible = false; return m; });
  private lane = new THREE.Mesh(new THREE.PlaneGeometry(LONG_W * 2, LONG_L).rotateX(-Math.PI / 2).translate(0, 0, LONG_L / 2), new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending }));
  private slammed = false;
  /** his name lands on a frozen frame, once */
  private slam(f: FightChapter) {
    if (this.slammed) return; this.slammed = true; f.stop = 0.9; kick(1, 'rgba(0,0,0,.35)'); fx('h_name', this.foeUnit!.root.position); f.el.msg.style.opacity = '0';
    const d = document.createElement('div'); d.innerHTML = 'THE<br>UNTURNER'; Object.assign(d.style, { position: 'fixed', left: '0', right: '0', top: '13%', padding: '5vh 0', background: 'linear-gradient(transparent, rgba(4,8,14,.62) 25%, rgba(4,8,14,.62) 75%, transparent)', textAlign: 'center', color: '#fff', font: '900 min(15vw,84px)/0.92 system-ui', letterSpacing: '-.01em', textShadow: '0 2px 18px rgba(0,0,0,.75), 0 0 40px rgba(160,200,255,.6)', pointerEvents: 'none', zIndex: '6' }); document.body.append(d);
    d.animate([{ transform: 'scale(2.6)', opacity: 0 }, { transform: 'scale(1)', opacity: 1, offset: 0.12 }, { transform: 'scale(1.04)', opacity: 1, offset: 0.8 }, { transform: 'scale(1.1)', opacity: 0 }], { duration: 1900, easing: 'ease-out', fill: 'forwards' }).onfinish = () => d.remove();
  }
  private set(s: Foe) { this.foe = s; this.ft = 0; }
  private blink(f: FightChapter, back = false) {
    if (this.move !== 'cut') back = true;   // he needs room for these
    const u = this.foeUnit!, side = Math.sign(u.root.position.x - f.pos.x) || 1; this.set('blinkOut'); fx('h_blink', u.root.position);
    const x = back ? f.pos.x + side * 7 : f.pos.x + (Math.random() < 0.6 ? -side : side) * 3.4; this.blinkTo.set(THREE.MathUtils.clamp(x, this.bx(30), this.bx(132)), 0, this.bz + (Math.random() - 0.5));
  }
  private tickFoe(f: FightChapter, dt: number) {
    const u = this.foeUnit; if (!u) return; const p = u.root.position, e = Math.pow(2, -(this.o.ev?.() ?? 0)); this.ft += dt; this.echoCd -= dt; u.hitT += dt; u.u.uT.value = f.t; u.u.uGlow.value = e; this.blade.color.setRGB(3.2 * e, 3.9 * e, 4.8 * e); this.bladeGlow.color.setRGB(0.9 * e, 1.3 * e, 2.2 * e);
    if (this.foe !== 'dead' && Math.random() < 0.35) f.dust.emit(new THREE.Vector3(p.x + (Math.random() - 0.5) * 0.7, p.y + 0.3 + Math.random() * 2, p.z + (Math.random() - 0.5) * 0.7), new THREE.Color(0.5, 0.7, 1.1), 0.5);   // cold comes off him
    const dx = f.pos.x - p.x, dz = f.pos.z - p.z, L = Math.hypot(dx, dz); const right = () => new THREE.Vector3(Math.cos(u.root.rotation.y), 0, -Math.sin(u.root.rotation.y));
    const face = (k: number) => { const w = Math.atan2(dx, dz) - u.root.rotation.y; u.root.rotation.y += Math.atan2(Math.sin(w), Math.cos(w)) * Math.min(1, dt * k); };
    const rim = u.u.uRim.value.copy(FOE_RIM); let walk = 0.12; this.wedge.visible = false; this.lane.visible = false;
    const fast = this.phase >= 2;
    switch (this.foe) {
      case 'enter': u.u.uCut.value = Math.max(0, 1 - this.ft / 1.1); face(4); if (this.ft > 1.1) this.slam(f); if (this.ft > 1.2) { p.x += Math.sin(u.root.rotation.y) * 1.3 * dt; walk = 0.9; } if (this.ft > 2.6) { this.set('stalk'); if (!this.taught) f.say('DODGE HIS CUT. THEN STRIKE', 2.2); } break;
      case 'stalk': face(6); p.x += Math.sin(u.root.rotation.y) * 2.7 * dt; p.z += Math.cos(u.root.rotation.y) * 2.7 * dt; walk = 1.8;
        if (L < 2.7) this.wind(fast ? 0.6 : 0.72); else if (this.ft > 1.3) this.blink(f); break;
      case 'wind': { const k = Math.min(1, this.ft / this.windS); if (k < 0.6) face(9); rim.lerp(FOE_HOT, k); this.wedge.visible = true; this.wedge.position.set(p.x, this.ground() + 0.05, p.z); this.wedge.rotation.y = u.root.rotation.y;
        this.wedgeMat.color.setRGB(3 * e, 0.75 * e, 0.15 * e); this.wedgeMat.opacity = 0.12 + 0.6 * k * k; if (this.ft >= this.windS) this.slash(f, L, dx, dz); break; }
      case 'long': { const k = Math.min(1, this.ft / this.windS); if (k < 0.6) face(18); rim.lerp(FOE_HOT, k); this.lane.visible = true; this.lane.position.set(p.x, this.ground() + 0.05, p.z); this.lane.rotation.y = u.root.rotation.y;
        const m = this.lane.material as THREE.MeshBasicMaterial; m.color.setRGB(3 * e, 0.75 * e, 0.15 * e); m.opacity = 0.1 + 0.6 * k * k; if (this.ft >= this.windS) this.longCut(f, dx, dz); break; }
      case 'floor': rim.lerp(FOE_HOT, 0.7); face(6); this.tickFloor(f, e); break;
      case 'rewind': { rim.copy(FOE_OPEN).multiplyScalar(1.4 + Math.sin(this.ft * 26) * 0.6); u.u.uCut.value = 0.12 + 0.1 * Math.sin(this.ft * 31); face(2);
        for (let i = 0; i < 2; i++) { const a = Math.random() * 6.28; f.dust.emit(new THREE.Vector3(p.x + Math.cos(a) * 1.1, p.y + Math.random() * 2.3, p.z + Math.sin(a) * 1.1), new THREE.Color(1.5, 1.1, 0.5), 0.4); }
        if (this.ft > 0.9 + this.turned * 0.4) { this.turned++; this.foeHp = Math.min(FOE_P3, this.foeHp + 1); }
        if (this.turned >= 4) { u.u.uCut.value = 0; this.blink(f, true); } break; }
      case 'open': rim.lerp(FOE_OPEN, 0.9); if (this.ft > this.openS) { this.openS = fast ? 1.15 : 1.45; this.blink(f); } break;
      case 'blinkOut': u.u.uCut.value = Math.min(1, this.ft / 0.22); if (this.ft > 0.42) { p.x = this.blinkTo.x; p.z = this.blinkTo.z; u.root.rotation.y = Math.atan2(f.pos.x - p.x, f.pos.z - p.z); this.set('blinkIn'); } break;
      case 'blinkIn': u.u.uCut.value = Math.max(0, 1 - this.ft / 0.22); face(12); if (this.ft > 0.3) { const m = this.move; this.moveN++; if (m === 'long') { this.wind(1.05); this.foe = 'long'; f.say('SIDESTEP', 1); } else if (m === 'floor') this.breakFloor(f, L); else if (L < 4.2) this.wind(fast ? 0.62 : 0.78); else this.set('stalk'); } break;
      case 'doom': rim.lerp(FOE_HOT, Math.min(1, this.ft)); face(8); if (this.ft > 1.0) { kick(1, 'rgba(255,255,255,.9)'); this.set('blinkOut'); this.blinkTo.copy(p); f.loop('HE CUT YOUR LIFE SHORT'); f.say('HE CUT YOUR LIFE SHORT. TIME LOOPS.\nHE CANNOT SEE THE LIFE YOU LOST', 3.6); return; } break;
      case 'dead': rim.lerp(FOE_OPEN, 1).multiplyScalar(1.6); break;
    }
    // when he steps out of time behind you, the view swings round to him: a thumb can't turn that far before the cut lands
    if (['blinkIn', 'wind', 'long', 'rewind'].includes(this.foe)) { const d = Math.atan2(-(p.x - f.pos.x), -(p.z - f.pos.z)) - f.ctl.yaw, a = Math.atan2(Math.sin(d), Math.cos(d)); if (Math.abs(a) > 0.35) f.ctl.yaw += a * Math.min(1, dt * 10); }
    this.iceT -= dt; u.u.uIce.value = this.iceT > 0 && this.foe === 'open' ? 1 : 0; for (const b of this.bands) if (this.foe !== 'floor') b.visible = false;
    if (u.hitT < 0.14) rim.setRGB(6, 6, 6); this.clamp(p); p.y = this.o.origin.y + this.o.bridge.y + 1.6;
    u.walk.timeScale = walk; u.mixer.update(dt); u.root.updateMatrixWorld(true); const r = right(), l = r.clone().negate(); void l;
    if (['wind', 'long', 'doom', 'floor'].includes(this.foe)) { const k = Math.min(1, this.ft / (this.foe === 'doom' ? 0.7 : this.windS)); turnBone(u.arm.up, r, -2.5 * k); turnBone(u.arm.lo, r, -0.7 * k); turnBone(u.spine, r, 0.22 * k); }
    else if (this.foe === 'rewind') { turnBone(u.arm.up, r, -1.5); turnBone(u.spine, r, 0.35); }   // chest open, arm out, everything running backwards
    else if (this.foe === 'open') { const k = Math.max(0, 1 - this.ft / 0.3); turnBone(u.arm.up, r, 0.5 + 0.6 * k); turnBone(u.spine, r, -0.55); }   // bent over the spent blow
    else if (this.foe === 'dead') { turnBone(u.spine, r, -0.7); turnBone(u.arm.up, r, 0.4); }
    if (u.hitT < 0.2) turnBone(u.spine, r, 0.6 * (1 - u.hitT / 0.2));
  }
  private wind(s: number) { this.set('wind'); this.windS = s; this.swung = false; this.roll = { rolled: false }; fx('h_draw', this.foeUnit!.root.position); }
  private slash(f: FightChapter, L: number, dx: number, dz: number) {
    if (this.swung) return; this.swung = true; const u = this.foeUnit!, y = u.root.rotation.y; fx('h_cut', u.root.position); kick(0.35);
    const hp = f.hp; if (L < FOE_REACH && (dx * Math.sin(y) + dz * Math.cos(y)) / Math.max(L, 1e-3) > 0.6) f.hurt(this.phase === 1 ? 26 : 34, u.root.position);
    // only a cut that misses leaves him open: trading blows with him never works (until the fourth life, when he tires)
    if (f.hp < hp && this.falls < 3) { this.combo = 0; if (this.foe === 'wind') { this.blink(f); if (!this.dodgeSaid) { this.dodgeSaid = true; f.say('DODGE AS THE LIGHT FILLS', 1.8); } } return; }
    // from the second phase he may follow with a second, quicker cut
    if (this.phase >= 2 && this.combo === 0 && Math.random() < 0.5) { this.combo = 1; this.wind(0.46); return; }
    this.combo = 0; this.hitsOpen = 0; this.set('open'); if (!this.taught) { this.taught = true; f.say('NOW. STRIKE!', 1); }
  }
  /** he unmakes the glass under you, every other span and then the ones between: step to the dark ones, and step again */
  private breakFloor(f: FightChapter, L: number) {
    this.set('floor'); this.bandX = f.pos.x; this.beat = 0; this.beats = this.phase === 3 ? 3 : 2; this.windS = 1.15; this.roll = { rolled: false }; f.say('OFF THE LIGHT', 1.3); fx('h_draw', this.foeUnit!.root.position); void L;
  }
  private hot(x: number) { return (Math.abs(Math.round((x - this.bandX) / BAND)) + this.beat) % 2 === 0; }
  private tickFloor(f: FightChapter, e: number) {
    const k = Math.min(1, this.ft / this.windS), y = this.ground() + 0.05;
    this.bands.forEach((b, i) => { const x = this.bandX + (i - 4) * BAND; b.visible = this.hot(x); b.position.set(x, y, this.bz); const m = b.material as THREE.MeshBasicMaterial; m.color.setRGB(3 * e, 0.75 * e, 0.15 * e); m.opacity = 0.1 + 0.6 * k * k; });
    if (this.ft < this.windS) return;
    fx('h_floor', f.pos); kick(0.6, 'rgba(255,190,120,.25)');
    for (let i = 0; i < 70; i++) { const x = this.bandX + (Math.random() - 0.5) * 9 * BAND; if (this.hot(x)) f.dust.emit(new THREE.Vector3(x, y + Math.random() * 0.5, this.bz + (Math.random() - 0.5) * 3), new THREE.Color(1.6, 0.8, 0.4), 2.6); }
    const reach = 4.5 * BAND; if (Math.abs(f.pos.x - this.bandX) < reach && this.hot(f.pos.x)) f.hurt(24, new THREE.Vector3(f.pos.x, 0, this.bz * 2 - f.pos.z + 0.01));
    for (const u of f.units) if (!['dead', 'dying', 'spawn'].includes(u.state) && Math.abs(u.root.position.x - this.bandX) < reach && this.hot(u.root.position.x)) f.kill(u, true, false);   // his own Hollow are not spared
    if (f.hp <= 0 || f.dying >= 0) { this.blink(f); return; }
    if (++this.beat < this.beats) { this.ft = 0; this.windS = this.beat === 1 ? 0.85 : 0.75; this.roll = { rolled: false }; return; }
    this.combo = 0; this.hitsOpen = 0; this.openS = 2.5; this.set('open'); f.say('HE IS SPENT. GET TO HIM', 1.4);
  }
  /** nearly beaten, he does what you do: he runs his own wounds backwards. Only now is he inside time, so only now can Freeze hold him */
  private turnBack(f: FightChapter) {
    this.turns++; this.turned = 0; this.set('rewind'); f.freezeCd = 0; fx('h_turn', this.foeUnit!.root.position); fx('f_rewind', this.foeUnit!.root.position, { mute: true }); kick(0.7, 'rgba(255,225,160,.35)'); f.say('\u201cTWO CAN TURN TIME.\u201d\nFREEZE HIM NOW', 2.6);
  }
  /** the last phase: a cut down the length of the bridge. Step out of its lane; he follows it in and is left open beside you */
  private longCut(f: FightChapter, dx: number, dz: number) {
    if (this.swung) return; this.swung = true; const u = this.foeUnit!, p = u.root.position, sy = Math.sin(u.root.rotation.y), cy = Math.cos(u.root.rotation.y), along = dx * sy + dz * cy, side = Math.abs(dx * cy - dz * sy), hp = f.hp;
    fx('h_long', p); kick(0.8, 'rgba(255,190,120,.35)'); for (let i = 0; i < 60; i++) { const a = Math.random() * LONG_L; f.dust.emit(new THREE.Vector3(p.x + sy * a, p.y + 0.2 + Math.random() * 1.2, p.z + cy * a), new THREE.Color(1.6, 0.8, 0.4), 2.4); }
    if (along > 0 && along < LONG_L && side < LONG_W) f.hurt(38, p); const go = Math.max(0, along - 1.9); p.x += sy * go; p.z += cy * go;
    if (f.hp < hp && this.falls < 3) { this.blink(f); return; }
    this.combo = 0; this.hitsOpen = 0; this.set('open');
  }
  private wound(f: FightChapter, byEcho: boolean) {
    const u = this.foeUnit!; this.foeHp -= this.iceT > 0 ? 3 : 1; u.hitT = 0; this.hitsOpen++; f.stop = 0.09; kick(0.6); fx('f_hit', u.root.position, { n: 1, echo: byEcho });
    for (let i = 0; i < 16; i++) f.dust.emit(new THREE.Vector3(u.root.position.x, u.root.position.y + 0.8 + Math.random() * 0.9, u.root.position.z), new THREE.Color(1.3, 1.1, 0.7), 2.2);
    if (byEcho && !this.echoSaid) { this.echoSaid = true; f.say('YOUR PAST LIFE HIT HIM. HE NEVER SAW IT', 2.4); }
    if (this.foeHp <= 0) { this.set('dead'); fx('h_end', u.root.position); f.finale = 1.2; f.units.forEach((x) => { if (x.state !== 'dead' && x.state !== 'dying') f.kill(x, true, false); }); f.finish(true); return; }
    if (this.phase === 1 && this.foeHp <= FOE_P2) { this.phase = 2; this.o.cut?.('tower1'); f.say('HE IS UNMAKING THE CITY\n\u201cALREADY NO ONE REMEMBERS IT.\u201d', 3); kick(0.8); this.blink(f, true); for (const s of [-1, 1]) f.units.push(f.spawn('runner', new THREE.Vector3(f.pos.x + s * 11, 0, this.bz))); return; }
    if (this.phase === 2 && this.foeHp <= FOE_P3) { this.phase = 3; this.moveN = 0; this.o.cut?.('tower2'); kick(0.8);
      if (!f.echoes.length) { this.set('doom'); f.say('HE HAS SEEN ENOUGH OF YOU', 1.2); return; } this.blink(f, true); return; }
    if (this.phase === 3 && this.foeHp <= FOE_TURN && this.turns < (this.falls < 2 ? 2 : 1)) { this.turnBack(f); return; }
    if (this.hitsOpen >= (this.openS > 2 ? 3 : 2)) { this.openS = 1.15; this.blink(f); }
  }

  // ---------- hooks ----------
  freeze(f: FightChapter) {
    if (this.foe === 'rewind') { this.iceT = 3; this.openS = 3; this.foeUnit!.u.uCut.value = 0; this.hitsOpen = 0; this.set('open'); fx('h_caught', this.foeUnit!.root.position); fx('f_freeze', this.foeUnit!.root.position, { mute: true }); kick(0.8, 'rgba(150,200,255,.45)'); f.say('CAUGHT. FINISH HIM!', 2.4); return true; }
    if (this.foe !== 'off') { if (f.units.some((u) => u.state !== 'dead' && u.state !== 'dying' && u.frozen <= 0)) return false; f.say('HE STANDS OUTSIDE TIME', 1.2); fx('f_freeze', f.pos); return true; }
    if (this.slowT > 0 && this.lessonOn) { this.chill(f, this.lessonOn); f.say('NOW HIT IT', 1.6); return true; }   // the lesson's Freeze never goes astray to a nearer runner
    if (this.tram === 'fall' || (this.tram === 'held' && this.hold < 2.5)) { const first = this.tram === 'fall' && this.runT === 0; this.tram = 'held'; this.hold = TRAM_HOLD; this.tv = 0; fx('f_freeze', this.tramAt); kick(0.5, 'rgba(150,200,255,.35)'); f.say(first ? 'HELD. KEEP THE HOLLOW OFF THEM' : 'HELD', first ? 2.4 : 0.8); return true; }
    if (this.tram === 'clear') { this.drop(f); return true; }
    return false;
  }
  aim(f: FightChapter) { const u = this.foeUnit; return this.onBridge && u && this.foe !== 'dead' && Math.hypot(u.root.position.x - f.pos.x, u.root.position.z - f.pos.z) < 4 ? u.root.position : null; }
  struck(f: FightChapter, x: number, z: number, yaw: number, byEcho: boolean) {
    const u = this.foeUnit; if (!this.onBridge || !u || ['dead', 'doom', 'enter', 'rewind'].includes(this.foe)) return 0; const dx = u.root.position.x - x, dz = u.root.position.z - z, L = Math.hypot(dx, dz);
    if (byEcho) { if (L > 6.5 || this.echoCd > 0) return 0; this.echoCd = 2.4; this.wound(f, true); if (this.foeHp > 0 && this.foe !== 'doom' && this.foe !== 'blinkOut') { this.hitsOpen = 0; this.set('open'); } return 1; }   // it lunges to reach him, and leaves him open to you
    if (L > 3 || (dx * -Math.sin(yaw) + dz * -Math.cos(yaw)) / Math.max(L, 1e-3) < 0.55) return 0;
    if (this.foe === 'open') { this.wound(f, false); return 1; }
    if (this.foe === 'stalk' || this.foe === 'wind') { if (!this.struckSaid) { this.struckSaid = true; f.say('HE SAW IT COMING. DODGE FIRST', 1.6); } if (this.foe === 'stalk') this.blink(f, true); else if (this.ft < this.windS - 0.26) { this.ft = this.windS - 0.26; kick(0.2); } }   // mash into his wind-up and the cut comes at once
    return 0;
  }
  ending(_f: FightChapter, won: boolean) { this.over = { won }; this.chip.remove(); return true; }

  /** Hollow walk straight at you, so one with the wreck or the locomotive between you would push at it for ever: it slides along to the nearer end */
  private wayRound(f: FightChapter, dt: number) {
    const ox = this.W(0, 0).x, oz = this.W(0, 0).z;
    for (const [cx, cz, hx, hz] of this.tram === 'down' ? [[31, -22, 5.2, 2], [-6, -36, 4.4, 2.1]] : [[-6, -36, 4.4, 2.1]]) for (const u of f.units) {
      if (u.state !== 'chase' || u.frozen > 0) continue; const p = u.root.position, x = p.x - ox - cx, z = p.z - oz - cz, X = f.pos.x - ox - cx, Z = f.pos.z - oz - cz;
      if (Math.abs(x) > hx + 0.3 || Math.abs(z) > hz + 0.3) continue;
      if (Math.abs(z) >= hz - 0.05 && z * Z < 0) p.x += (Math.sign(x + X) || 1) * 3.4 * dt; else if (Math.abs(x) >= hx - 0.05 && x * X < 0) p.z += (Math.sign(z + Z) || 1) * 3.4 * dt; }
  }
  /** Freeze, taught by the brute itself when you keep falling to it (see waveStart) */
  private tickLesson(f: FightChapter, dtReal: number) {
    if (this.falls < 2) return; const near = (u: Unit) => Math.hypot(u.root.position.x - f.pos.x, u.root.position.z - f.pos.z);
    for (const u of f.units) { if (u.kind !== 'brute' || u.frozen > 0 || ['spawn', 'dying', 'dead'].includes(u.state)) continue;
      if (this.falls >= 3 && !this.stiffened.has(u) && near(u) < 2.8) { this.stiffened.add(u); this.chill(f, u); f.say('IT IS STUCK IN TIME. HIT IT NOW', 2); }
      else if (!this.taughtFreeze && u.state === 'windup' && near(u) < 4) { this.taughtFreeze = true; this.lessonOn = u; this.slowT = 2.4; f.freezeCd = 0; f.say('TAP FREEZE NOW', 2.4); } }
    if (this.slowT > 0) { this.slowT -= dtReal; if (!this.lessonOn || this.lessonOn.frozen > 0) this.slowT = 0; f.finale = this.slowT > 0 ? 0.1 : 0; }
  }
  private chill(f: FightChapter, u: Unit) { u.frozen = 3; fx('f_freeze', u.root.position); kick(0.25, 'rgba(150,200,255,.25)'); void f; }

  update(f: FightChapter, dt: number, dtReal: number) {
    // sides 4 and 5 follow you: 9 m behind, one over each shoulder
    for (const s of [4, 5]) { const a = f.ctl.yaw + (s === 4 ? 0.5 : -0.5), p = f.sides[s].set(f.pos.x + Math.sin(a) * 9, 0, f.pos.z + Math.cos(a) * 9); if (!this.onBridge) this.clamp(p); }
    if (!this.onBridge) { this.tickLesson(f, dtReal); this.wayRound(f, dt); }
    if (this.onBridge) this.tickFoe(f, dt); else if (f.wave) { if (!this.crowd.length) this.setCrowd(f); this.tickTram(f, dt); this.tickCrowd(f, dt); }
    if (this.tramNode) { const n = this.tramNode, d = this.tram === 'ride' || this.tram === 'down' ? 0 : Math.sin(f.t * 17) * 0.02; n.visible = !this.onBridge || this.tram === 'down'; n.position.set(this.tramAt.x - this.o.origin.x, DECK + this.tramY, this.tramAt.z - this.o.origin.z);
      n.rotation.set(0, 0, this.tram === 'down' ? 0.09 : this.tram === 'ride' ? Math.sin(f.t * 0.9) * 0.015 : 0.13 + d); }
    this.frost(dtReal); this.drawChip(f);
  }
  /** the held tram wears the same cold light as a frozen Hollow */
  private ice = 0; private iceMats: THREE.MeshStandardMaterial[] | null = null; private iced: THREE.Object3D | null = null;
  private frost(dt: number) {
    const n = this.tramNode; if (!n?.children.length) return; if (this.iced !== n.children[0]) { this.iced = n.children[0]; this.iceMats = null; }   // the real cabin can replace its stand-in at any time
    if (!this.iceMats) { this.iceMats = []; n.traverse((o) => { const m = (o as THREE.Mesh).material; for (const x of (Array.isArray(m) ? m : m ? [m] : []) as THREE.MeshStandardMaterial[]) if (x.isMeshStandardMaterial && !x.emissiveMap && !this.iceMats!.includes(x)) this.iceMats!.push(x); }); }
    const on = this.tram === 'held' || this.tram === 'clear', flick = this.tram === 'held' && this.hold < 2.5 ? 0.55 + 0.45 * Math.sin(this.hold * 22) : 1; this.ice += ((on ? 1 : 0) - this.ice) * Math.min(1, dt * 9);
    const k = this.ice * flick * Math.pow(2, -(this.o.ev?.() ?? 0)); for (const m of this.iceMats) m.emissive.setRGB(0.035 * k, 0.08 * k, 0.18 * k);
  }
  pulse(f: FightChapter) {
    // the FREEZE button beats when it is the answer: the tram needs it, or an armoured brute is close and unfrozen
    const brute = f.freezeCd <= 0 && f.units.some((u) => u.kind === 'brute' && u.state !== 'dead' && u.state !== 'dying' && u.frozen <= 0 && Math.hypot(u.root.position.x - f.pos.x, u.root.position.z - f.pos.z) < 9);
    const need = !this.onBridge && f.wave === 3 && (this.tram === 'fall' || this.tram === 'clear' || (this.tram === 'held' && this.hold < 2.5));
    return need || brute || this.foe === 'rewind';
  }
  /** a tag on the falling tram (or its edge of the screen): what it needs and how long you have */
  private drawChip(f: FightChapter) {
    const c = f.camera, on = !this.onBridge && f.wave === 3 && this.tram !== 'down' && this.tram !== 'ride' && !!c; this.chip.style.display = on ? 'block' : 'none'; if (!on || !c) return;
    const v = this.tramAt.clone(); v.y += this.tramY + 1.5; v.project(c); const behind = v.z > 1; const x = THREE.MathUtils.clamp(behind ? -Math.sign(v.x || 1) : v.x, -0.72, 0.72), y = THREE.MathUtils.clamp(behind ? 0.2 : v.y, -0.2, 0.62);
    this.chip.style.left = `${THREE.MathUtils.clamp((x * 0.5 + 0.5) * innerWidth, 84, innerWidth - 84)}px`; this.chip.style.top = `${(-y * 0.5 + 0.5) * innerHeight}px`;
    if (this.tram === 'fall' && this.runT === 0) this.chip.style.display = 'none';   // the big line says it the first time
    const urgent = this.tram === 'fall' || (this.tram === 'held' && this.hold < 2.5), k = Math.max(0, this.hold / TRAM_HOLD) * 100; this.chip.style.color = urgent ? '#ffb090' : '#cfe4ff';
    const arrow = behind || Math.abs(v.x) > 0.72 ? (x < 0 ? '\u2039 ' : ' \u203a') : ''; const t = this.tram === 'fall' ? 'FREEZE IT' : this.tram === 'clear' ? 'DROP IT' : urgent ? 'SLIPPING' : `${this.crowd.filter((q) => !q.out).length} STILL UNDER IT`;
    this.chip.innerHTML = `${x < 0 ? arrow : ''}${t}${x >= 0 ? arrow : ''}` + (this.tram === 'held' ? `<div style="height:5px;width:96px;margin:5px auto 0;border-radius:3px;background:rgba(0,0,0,.45);overflow:hidden"><div style="height:100%;width:${k}%;background:${urgent ? '#ff7a4a' : '#9cc8ff'}"></div></div>` : '');
  }

  /** the play-test bot (tools/game/sim_fight.mjs) */
  private lastX = 0;
  botGoal(f?: FightChapter) {
    if (f) this.lastX = f.pos.x;
    if (this.onBridge) { const x = this.lastX, safe = this.foe === 'floor' && this.hot(x) ? this.bandX + (Math.round((x - this.bandX) / BAND) + 1) * BAND : null;
      return { at: this.foeUnit?.root.position, noStrike: this.foe !== 'open', move: safe === null ? null : safe - x, hold: this.foe === 'floor', dodge: (this.foe === 'wind' || this.foe === 'long') && this.ft > this.windS - 0.2, key: this.roll, freeze: this.foe === 'rewind', now: this.foe === 'rewind' }; }
    return this.tram === 'fall' || (this.tram === 'held' && this.hold < 2.5) ? { freeze: true, now: true } : this.tram === 'held' ? { freeze: false } : null;
  }
}

/** the arena with no city round it (play-tests) */
export const testArena = () => new DeckArena({ origin: new THREE.Vector3(), plaza: { x: 97.3, z: -97.3 }, bridge: new THREE.Vector3(173.58, 359.409, -91.4) });
