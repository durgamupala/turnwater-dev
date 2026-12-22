import * as THREE from 'three';
import { GLTFLoader, type GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js';
import { url, loadModel } from '../assets';
import { kick } from '../juice';
import { fitClip } from '../world/tribe';
import { Dust } from '../era1/forgetting';
import type { Arena, Kind } from './arena';
import { timeFx } from './timefx';
import type { Terrain } from '../world/terrain';
import type { Controls } from '../controls';

// Season 0 rift "The Hollow Night" (new game plan 21-22 Dec: time powers are the weapons). The Unturner's Hollow,
// people unmade from history, come out of the woods for the band's only fire. You fight in first person:
//   STRIKE  hand axe, short cone, aim assist, hit-stop + knockback
//   FREEZE  stops the Hollow nearest your aim for 3 s; a frozen Hollow takes triple damage and shatters
//   REWIND  one charge per life: pull yourself back 4 s (place, facing, health). Offered in slow motion on a lethal hit
//   LOOP    the twist: when you fall, time loops back to the start of the wave and your last life comes back as an
//           Echo that replays everything it did, swings included. Lose a wave three times over and you fight it as a
//           squad of four (you + three past lives). A fourth fall loses the fire.
// Snatchers ignore you and go for the ember; if one carries it out of the camp, time loops too.
// The Hollow are the band's own scanned bodies (people/hollow: men 2, 3, 5 rebuilt as closed skins by the people factory, 22 Dec) with their identity burned away: a near-black skin,
// a cold rim that turns ember-orange as they wind up a blow (the telegraph), dissolve on death.

// Where it is fought, who comes and what they want is the Arena's (arena.ts; the valley = valleyArena, the Highward deck = highwardArena.ts).
const KIND: Record<Kind, { hp: number; speed: number; dmg: number; scale: number; windup: number; file: string }> = {
  runner: { hp: 2, speed: 3.9, dmg: 18, scale: 1, windup: 0.5, file: 'hollow/t_man2.glb' },
  brute: { hp: 5, speed: 2.3, dmg: 45, scale: 1.2, windup: 0.85, file: 'hollow/t_man3.glb' },
  snatcher: { hp: 2, speed: 4.6, dmg: 0, scale: 0.94, windup: 0, file: 'hollow/t_man5.glb' },
  thrower: { hp: 2, speed: 3.2, dmg: 18, scale: 0.97, windup: 0.9, file: 'hollow/t_man2.glb' },
  /* another player's Echo guarding their fire (raidArena.ts sets its hp and mind); it wears the arena's player body */
  rival: { hp: 6, speed: 4.1, dmg: 20, scale: 1, windup: 0.55, file: '' },
  alpha: { hp: 8, speed: 2.7, dmg: 34, scale: 1.45, windup: 1.0, file: 'hollow/t_man3.glb' },   // the finale: armoured like a brute, bigger, hotter   // keeps 9-14 m off and throws shards of unmade stone
};
const PLAYER_HP = 100, REACH = 2.5, CONE = 0.9, FREEZE_S = 3, FREEZE_CD = 4, REWIND_S = 4, MAX_ECHOES = 3;

type Pose = { t: number; x: number; z: number; yaw: number; strike: boolean };
export type Unit = {
  kind: Kind; root: THREE.Object3D; mixer: THREE.AnimationMixer; walk: THREE.AnimationAction; fall?: THREE.AnimationAction; cur?: THREE.AnimationAction; acts?: Record<string, THREE.AnimationAction>; u: HollowU; hp: number;
  state: 'spawn' | 'chase' | 'windup' | 'recover' | 'grab' | 'flee' | 'dying' | 'dead'; st: number; frozen: number; hitT: number;
  vel: THREE.Vector2; aimP?: boolean; inside?: boolean; slot?: number; arm: Bone2; spine?: THREE.Bone; home: THREE.Vector3; carrying: boolean; shatter: boolean;
  /** an arena's own mind for this unit: moves it, returns true while it walks. Freeze, death and the telegraph stay here */
  brain?: (dt: number, tgt: THREE.Vector3) => boolean;
  /** seconds left in which blows pass through it (a dodge), and its rim colour when calm */
  safe?: number; tone?: THREE.Color;
};
type Bone2 = { up?: THREE.Bone; lo?: THREE.Bone };
export type HollowU = { uCut: { value: number }; uRim: { value: THREE.Color }; uGlow: { value: number }; uIce: { value: number }; uT: { value: number }; uGhost: { value: number } };
type Echo = { poses: Pose[]; unit: Unit; i: number; lastStrike: number };

/** combat clips (tribe_combat.glb v2) are authored facing +z with planted feet: NOT fitClip (its heading/drift removal
 *  unplants them). Only the pelvis height is scaled to the body; finger tracks are dropped (the bodies rest curled). */
const cclips = new Map<string, THREE.AnimationClip>();
function combatClip(clip: THREE.AnimationClip, k: number) {
  const key = clip.name + '@' + k.toFixed(3); let c = cclips.get(key); if (c) return c;
  c = clip.clone(); c.tracks = c.tracks.filter((t) => !/(^|[./])(index|middle|ring|pinky|thumb)_0\d/.test(t.name) && (!/\.(position|scale)$/.test(t.name) || /pelvis\.position$/.test(t.name)));
  for (const t of c.tracks) if (/pelvis\.position$/.test(t.name)) { t.values = t.values.slice(); for (let i = 0; i < t.values.length; i++) t.values[i] *= k; }
  cclips.set(key, c); return c;
}
/** mocap Chop (v7 passed review 22 Dec); false = the old procedural arm swing */
const CHOP_CLIP = true;
/** David's own clips (arms eased clear of his clothes) + solved grip and finger pose (people factory v8): on once the supervisor passes them */
const DAVID_V8 = false;

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const glbs = new Map<string, Promise<GLTF>>();
const load = (f: string) => { let p = glbs.get(f); if (!p) { p = loader.loadAsync(url('people/' + (f.includes('/') ? f : 'tribe/' + f))); glbs.set(f, p); } return p; };
const ARMOURED = (k: Kind) => k === 'brute' || k === 'alpha', MELEE = (k: Kind) => k === 'runner' || k === 'rival' || ARMOURED(k);
const EYE_GEO = new THREE.SphereGeometry(0.014, 8, 6), EYE_MAT = new THREE.MeshBasicMaterial({ color: new THREE.Color(3, 0.9, 0.2) });
const COLD = new THREE.Color(0.35, 0.55, 1.0), HOT = new THREE.Color(2.4, 0.75, 0.18), GOLD = new THREE.Color(1.9, 1.25, 0.5);

/** the Hollow skin: the body's own normals and silhouette, albedo near black, a fresnel rim, noise dissolve, ice tint, ghost dither */
export function hollowSkin(root: THREE.Object3D, rim: THREE.Color, ghost = 0): HollowU {
  const u: HollowU = { uCut: { value: 1 }, uRim: { value: rim.clone() }, uGlow: { value: 1 }, uIce: { value: 0 }, uT: { value: 0 }, uGhost: { value: ghost } };
  root.traverse((o) => {
    const m = o as THREE.SkinnedMesh; if (!m.isMesh) return; m.castShadow = true; m.receiveShadow = false; m.frustumCulled = false;
    const src = (Array.isArray(m.material) ? m.material[0] : m.material) as THREE.MeshStandardMaterial;
    const c = new THREE.MeshStandardMaterial({ color: new THREE.Color(0.018, 0.02, 0.026), roughness: 0.55, metalness: 0, normalMap: null }); void src;
    c.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, u);
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vHw;').replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvHw = (modelMatrix * vec4(transformed, 1.0)).xyz;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
        varying vec3 vHw; uniform float uCut, uGlow, uIce, uT, uGhost; uniform vec3 uRim;
        float hwH(vec3 p){ p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
        float hwN(vec3 x){ vec3 i = floor(x), f = fract(x), s = f * f * (3.0 - 2.0 * f);
          return mix(mix(mix(hwH(i), hwH(i + vec3(1,0,0)), s.x), mix(hwH(i + vec3(0,1,0)), hwH(i + vec3(1,1,0)), s.x), s.y),
                     mix(mix(hwH(i + vec3(0,0,1)), hwH(i + vec3(1,0,1)), s.x), mix(hwH(i + vec3(0,1,1)), hwH(i + vec3(1,1,1)), s.x), s.y), s.z); }`)
        .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
        float hwn = hwN(vHw * 7.0 + vec3(0.0, uT * 0.6, 0.0));
        if (hwn < uCut * 1.1 - 0.05) discard;
        if (uGhost > 0.0 && hwH(floor(gl_FragCoord.xyz * vec3(1.0, 1.0, 0.0)) + floor(uT * 30.0)) < uGhost) discard;
        float hwEdge = 1.0 - smoothstep(0.0, 0.06, hwn - (uCut * 1.1 - 0.05));`)
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        vec3 hwV = normalize(vViewPosition); float hwR = pow(1.0 - clamp(abs(dot(normalize(vNormal), hwV)), 0.0, 1.0), 2.2);
        float hwF = 0.82 + 0.18 * sin(uT * 23.0 + vHw.y * 9.0);   // they flicker between moments
        totalEmissiveRadiance += (uRim * hwR * 1.3 * hwF + uRim * hwEdge * step(0.01, uCut) * 3.0) * uGlow
          + vec3(0.55, 0.8, 1.0) * uIce * (0.12 + hwR * 0.8) * uGlow;`);   // dimmer: the frost shell (timefx) carries the frozen look
    };
    c.customProgramCacheKey = () => 'hollow';
    m.material = c;
  });
  return u;
}

/** rotate a bone by a world-space axis/angle (bones' local axes differ per rig; the swing is authored in the body's frame) */
const _q = new THREE.Quaternion(), _p = new THREE.Quaternion(), _w = new THREE.Quaternion();
export function turnBone(b: THREE.Bone | undefined, axis: THREE.Vector3, ang: number) {
  if (!b || !b.parent || Math.abs(ang) < 1e-4) return;
  b.parent.getWorldQuaternion(_p); _w.setFromAxisAngle(axis, ang);
  _q.copy(_p).invert().multiply(_w).multiply(_p); b.quaternion.premultiply(_q); b.updateMatrixWorld(true);
}

function hud(css: Partial<CSSStyleDeclaration>, html = '', tag = 'div') { const d = document.createElement(tag); Object.assign(d.style, css); d.innerHTML = html; document.body.append(d); return d; }
export const fx = (id: string, p?: THREE.Vector3, extra: Record<string, unknown> = {}) => dispatchEvent(new CustomEvent('tw:fx', { detail: { id, x: p?.x ?? 0, y: p?.y ?? 0, z: p?.z ?? 0, ...extra } }));

export class FightChapter {
  group = new THREE.Group(); camera: THREE.PerspectiveCamera | null = null; scale = 1;
  wave = 0; loops = 0; deathsThisWave = 0; units: Unit[] = []; echoes: Echo[] = []; done = false; outcome = '';
  hp = PLAYER_HP; rewindCharge = 1; freezeCd = 0; strikeT = -1; t = 0; waveT = 0; spawned = 0; kills = 0; freezes = 0; rewinds = 0;
  private rec: Pose[] = []; private hist: { t: number; x: number; z: number; yaw: number; pitch: number; hp: number }[] = [];
  dying = -1; rewinding = -1; private rwFrom: { x: number; z: number; yaw: number; pitch: number } | null = null; private rwTo: typeof this.hist[0] | null = null;
  private hurtT = 9; stop = 0; private msgT = 0; private between = -1; private struckFlag = false;
  sides: THREE.Vector3[] = []; private start = new THREE.Vector3();
  ember = new THREE.Group(); emberHome = new THREE.Vector3(); emberBy: Unit | null = null; private emberBack = -1; private emberMat!: THREE.MeshBasicMaterial; private emberLight!: THREE.PointLight;
  private axe: THREE.Object3D | null = null; me!: Unit; private last = new THREE.Vector2(); private dodgeT = -1; private dodgeDir = new THREE.Vector2(); private combo = 0; private comboT = 9; private camPos = new THREE.Vector3(); private camInit = false; private lastDt = 1 / 60; finale = 0; dust = new Dust(); private motion!: GLTF;
  el: Record<string, HTMLElement> = {};
  pos!: THREE.Vector3; ctl!: Controls;
  private combat: GLTF | null = null; private meCombat: GLTF | null = null; private grip: { position: number[]; quaternion: number[]; scale: number; fingers: Record<string, number[]> } | null = null;  private chopping = false;

  static async load(arena: Arena, ev: () => number) {
    const f = new FightChapter(); f.A = arena; f.ev = ev;
    f.motion = await load('tribe_motion.glb'); f.combat = await load('tribe_combat.glb').catch(() => null);   // mocap Fall etc. (people factory combat clips v2)
    // a private scan player body can be missing from a build (fetch_people.sh): play the arena's fallback body instead
    if (arena.player.fallback) { const g = await load(arena.player.file).catch(() => null); if (g) f.cache[arena.player.file] = g; else { console.warn('fight: player', arena.player.file, 'missing, using', arena.player.fallback); arena.player.file = arena.player.fallback; } }
    for (const fl of [...Object.values(KIND).map((k) => k.file).filter(Boolean), arena.player.file]) if (!f.cache[fl]) f.cache[fl] = await load(fl);
    if (DAVID_V8 && /^david_/.test(arena.player.file)) { f.meCombat = await load('tribe_combat_v8_david.glb').catch(() => null);
      f.grip = await fetch(url('people/tribe/grip_david_d16i.json')).then((r) => r.json()).catch(() => null); }
    for (const fl of arena.files ?? []) void load(fl).then((g) => { f.cache[fl] = g; }).catch(() => { /* the arena plays on without it */ });   // a crowd or a boss streams in while the first waves run (has())
    f.sides = arena.spawns.map((v) => v.clone());
    // the ember: the band's only fire, a glowing coal bed in the stone pit
    f.emberHome.copy(arena.ember ?? arena.start); f.ember.visible = !!arena.ember;
    f.emberMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(3, 1.1, 0.25) });
    const coal = new THREE.Mesh(new THREE.IcosahedronGeometry(0.11, 2), f.emberMat); coal.scale.set(1.3, 0.7, 1.1); f.ember.add(coal);
    f.emberLight = new THREE.PointLight(0xff8a3a, 1, 22, 1.6); f.emberLight.position.y = 0.3; f.ember.add(f.emberLight);
    f.ember.position.copy(f.emberHome); f.group.add(f.ember, f.dust.points);
    f.start.copy(arena.start);
    try { const m = await loadModel(arena.player.weapon); const s = arena.player.weaponSize / Math.max(m.size.x, m.size.y, m.size.z); const w = new THREE.Group(); m.root.scale.setScalar(s);
      m.root.position.copy(m.box.getCenter(new THREE.Vector3()).multiplyScalar(-s)); w.add(m.root); w.traverse((o) => { if ((o as THREE.Mesh).isMesh) { (o as THREE.Mesh).castShadow = false; } }); f.axe = w; } catch { /* no axe model: strikes still work */ }
    f.buildHud(); (window as any).__f1 = f;
    return f;
  }
  A!: Arena; private ev!: () => number;

  /** world.ts hands over the player: position (eye height included) and the look controls */
  bind(pos: THREE.Vector3, ctl: Controls, camera: THREE.PerspectiveCamera, scene: THREE.Scene) {
    this.pos = pos; this.ctl = ctl; this.camera = camera;
    pos.x = this.start.x; pos.z = this.start.z; ctl.yaw = Math.atan2(-(this.A.face.x - pos.x), -(this.A.face.z - pos.z)); ctl.pitch = -0.05;
    void scene;
    // third person (every benchmark action game plays over the shoulder): you are a band man in hides, the axe in his right hand
    this.me = this.spawn('runner', new THREE.Vector3(pos.x, 0, pos.z), null, 0, this.A.player.file); this.me.state = 'chase'; this.A.player.dress?.(this.me.root);
    const hand = this.me.root.getObjectByName('hand_r'); if (this.axe && hand) { hand.add(this.axe);
      // t_man4: the people factory's solved grip for the Chop clip (22 Dec); other bodies keep the hand-set grip
      if (this.grip) { const g = this.grip; this.axe.position.fromArray(g.position); this.axe.quaternion.fromArray(g.quaternion); this.axe.scale.multiplyScalar(g.scale); }
      else if (this.A.player.file === 't_man4.glb' || /^david_/.test(this.A.player.file)) {   /* David: t_man4's grip until the clips thread re-solves it */ this.axe.position.set(-0.0729, 0.2416, 0.0458); this.axe.quaternion.set(0.6482, -0.2927, 0.6437, 0.2825); }
      else if (this.A.player.hold) this.A.player.hold(this.me.root, this.axe);
      else { this.axe.position.set(0.02, 0.08, 0.02); this.axe.rotation.set(0, 0, Math.PI / 2); } }
    this.between = 2.4;   // the opening line waits for the first unpaused frame (the story card pauses the loop)
  }

  // ---------- HUD ----------
  private buildHud() {
    const top = 'calc(env(safe-area-inset-top, 0px) + 14px)';
    this.el.scrim = hud({ position: 'fixed', left: '0', right: '0', top: '0', height: 'calc(env(safe-area-inset-top, 0px) + 130px)', background: 'linear-gradient(rgba(0,0,0,.55),rgba(0,0,0,0))', pointerEvents: 'none', zIndex: '4' });
    this.el.wave = hud({ position: 'fixed', left: '18px', top, color: '#fff', font: '700 15px system-ui', letterSpacing: '.02em', zIndex: '5', pointerEvents: 'none', textShadow: '0 1px 4px #000' });
    this.el.hpw = hud({ position: 'fixed', left: '18px', top: 'calc(env(safe-area-inset-top, 0px) + 40px)', width: '150px', height: '8px', borderRadius: '4px', background: 'rgba(255,255,255,.2)', zIndex: '5', pointerEvents: 'none', overflow: 'hidden' });
    this.el.hp = document.createElement('div'); Object.assign(this.el.hp.style, { height: '100%', width: '100%', background: '#ff5a36', transition: 'width .15s' }); this.el.hpw.append(this.el.hp);
    this.el.loops = hud({ position: 'fixed', left: '18px', top: 'calc(env(safe-area-inset-top, 0px) + 56px)', color: '#ffd98a', font: '600 13px system-ui', zIndex: '5', pointerEvents: 'none', textShadow: '0 1px 4px #000' });
    this.el.msg = hud({ position: 'fixed', left: '0', right: '0', top: '30%', textAlign: 'center', color: '#fff', font: '800 22px system-ui', letterSpacing: '.03em', zIndex: '5', pointerEvents: 'none', textShadow: '0 0 18px rgba(0,0,0,.9), 0 2px 4px #000', opacity: '0', transition: 'opacity .25s', padding: '0 18px' });
    this.el.arrow = hud({ position: 'fixed', left: '50%', top: '50%', width: '0', height: '0', borderLeft: '14px solid transparent', borderRight: '14px solid transparent', borderBottom: '26px solid #ff5a36', zIndex: '5', pointerEvents: 'none', display: 'none', filter: 'drop-shadow(0 0 6px #000)' });
    this.el.mark = hud({ position: 'fixed', left: '0', top: '0', width: '34px', height: '34px', marginLeft: '-17px', marginTop: '-17px', borderRadius: '50%', border: '2px solid rgba(150,200,255,.9)', boxShadow: '0 0 10px rgba(120,180,255,.8)', zIndex: '5', pointerEvents: 'none', display: 'none' });
    this.el.vig = hud({ position: 'fixed', inset: '0', pointerEvents: 'none', zIndex: '4', opacity: '0', background: 'radial-gradient(ellipse at center, rgba(0,0,0,0) 45%, rgba(150,10,0,.75) 100%)' });
    this.el.tint = hud({ position: 'fixed', inset: '0', pointerEvents: 'none', zIndex: '4', opacity: '0', background: 'rgba(120,170,255,.28)', mixBlendMode: 'screen' });
    const btn = (label: string, size: number, right: number, bottom: number, col: string) => { const b = hud({ position: 'fixed', right: `calc(env(safe-area-inset-right, 0px) + ${right}px)`, bottom: `calc(env(safe-area-inset-bottom, 0px) + ${bottom}px)`, width: `${size}px`, height: `${size}px`, borderRadius: '50%',
      border: `2px solid ${col}`, background: 'rgba(10,20,28,.45)', color: '#fff', font: `700 ${size > 80 ? 15 : 12}px system-ui`, zIndex: '6', touchAction: 'none', display: 'grid', placeItems: 'center', userSelect: 'none', webkitUserSelect: 'none' } as Partial<CSSStyleDeclaration>, label, 'button'); return b; };
    this.el.strike = btn('STRIKE', 96, 22, 26, 'rgba(255,255,255,.8)');
    this.el.freeze = btn('FREEZE', 70, 128, 34, 'rgba(150,200,255,.9)');
    this.el.rewind = btn('REWIND', 70, 40, 134, 'rgba(255,217,138,.9)');
    this.el.dodge = btn('DODGE', 62, 136, 124, 'rgba(255,255,255,.6)');
    this.el.combo = hud({ position: 'fixed', right: '24px', top: 'calc(env(safe-area-inset-top, 0px) + 66px)', color: '#ffd98a', font: '800 26px system-ui', zIndex: '5', pointerEvents: 'none', textShadow: '0 2px 6px #000', opacity: '0', transition: 'opacity .2s' });
    const on = (b: HTMLElement, f: () => void) => b.addEventListener('pointerdown', (e) => { e.stopPropagation(); e.preventDefault(); f(); });
    on(this.el.strike, () => this.strike()); on(this.el.freeze, () => this.freeze()); on(this.el.rewind, () => this.rewind()); on(this.el.dodge, () => this.dodge());
    addEventListener('keydown', (e) => { if (e.repeat) return; if (e.code === 'KeyF' || e.code === 'KeyJ') this.strike(); if (e.code === 'KeyG' || e.code === 'KeyK') this.freeze(); if (e.code === 'KeyR' || e.code === 'KeyL') this.rewind(); if (e.code === 'KeyC' || e.code === 'ControlLeft') this.dodge(); });
  }
  say(s: string, secs = 2) { this.el.msg.style.whiteSpace = 'pre-line'; if (s.includes('\u201c')) secs = Math.max(secs, 3); this.el.msg.textContent = s; this.el.msg.style.opacity = '1'; this.msgT = secs; }
  /** the HUD waits behind an opening shot */
  private hudOn = true;
  showHud(on: boolean) { this.hudOn = on; for (const e of Object.values(this.el)) e.style.visibility = on ? '' : 'hidden'; }
  hide() { for (const e of Object.values(this.el)) e.remove(); }

  // ---------- units ----------
  spawn(k: Kind, at: THREE.Vector3, rim: THREE.Color | null = COLD, ghost = 0, file = KIND[k].file || this.A.player.file): Unit {
    const gl = this.cache[file];
    const root = cloneSkinned(gl.scene); root.scale.setScalar(file === this.A.player.file ? 1 : KIND[k].scale);
    const u = rim ? hollowSkin(root, rim, ghost) : { uCut: { value: 0 }, uRim: { value: new THREE.Color() }, uGlow: { value: 1 }, uIce: { value: 0 }, uT: { value: 0 }, uGhost: { value: 0 } };
    if (!rim) root.traverse((o) => { const m = o as THREE.SkinnedMesh; if (m.isMesh) { m.castShadow = true; m.frustumCulled = false; } });
    const mixer = new THREE.AnimationMixer(root); const clip = this.motion.animations.find((c) => /^Walk_Loop/.test(c.name)) ?? this.motion.animations[0];
    const pz = root.getObjectByName('pelvis')?.position.z ?? 0.931, mz = this.motion.scene.getObjectByName('pelvis')?.position.z ?? 0.931;
    const gripped = !!this.grip && file === this.A.player.file;   /* David v8: his walk drops finger tracks so the solved fist holds */
    const walk = mixer.clipAction(fitClip(clip, Math.round((pz / mz) * 100) / 100, gripped)); walk.play(); walk.time = Math.random();
    root.position.set(at.x, this.A.ground(at.x, at.z), at.z);
    const unit: Unit = { kind: k, root, mixer, walk, u, hp: KIND[k].hp, state: 'spawn', st: 0, frozen: 0, hitT: 9, vel: new THREE.Vector2(), arm: { up: root.getObjectByName('upperarm_r') as THREE.Bone, lo: root.getObjectByName('lowerarm_r') as THREE.Bone },
      spine: root.getObjectByName('spine_02') as THREE.Bone, home: at.clone(), carrying: false, shatter: false };
    // ember eyes: the one bright thing in a Hollow's face, readable across the clearing at night
    const head = root.getObjectByName('Head'); if (head && rim !== GOLD && rim) { root.updateMatrixWorld(true); const hp = head.getWorldPosition(new THREE.Vector3());
      for (const sx of [-0.034, 0.034]) { const e = new THREE.Mesh(EYE_GEO, EYE_MAT); const w = hp.clone().add(new THREE.Vector3(sx, 0.075, 0.1).multiplyScalar(root.scale.x)); head.add(e); e.position.copy(head.worldToLocal(w)); e.scale.setScalar(1 / root.scale.x); } }
    if (k === 'alpha' && rim) u.uRim.value.copy(HOT);
    if (gripped && this.grip) { root.userData.player = true; for (const [n, q] of Object.entries(this.grip.fingers)) root.getObjectByName(n)?.quaternion.fromArray(q); }
    unit.slot = this.slotN++; this.group.add(root); return unit;
  }
  has(file: string) { return !!this.cache[file]; }
  private cache: Record<string, GLTF> = {};

  private startWave(n: number, keepEchoes: boolean) {
    for (const u of this.units) this.group.remove(u.root); this.units = []; for (const s of this.shots) this.group.remove(s.m); this.shots = [];
    for (const e of this.echoes) if (e.unit) this.group.remove(e.unit.root);
    if (!keepEchoes) this.echoes = [];
    // each past life becomes an Echo (a warm, dithered copy of a band man) that replays its run from the wave's start
    this.echoes = this.echoes.map((e) => ({ ...e, unit: this.spawn('runner', new THREE.Vector3(e.poses[0]?.x ?? this.start.x, 0, e.poses[0]?.z ?? this.start.z), GOLD, 0.35, this.A.player.file), i: 0, lastStrike: -1 }));
    for (const e of this.echoes) { e.unit.state = 'chase'; e.unit.u.uCut.value = 0; }
    this.wave = n; this.waveT = 0; this.spawned = 0; this.rec = []; this.hist = []; this.hp = PLAYER_HP; this.rewindCharge = 1; this.dying = -1;
    this.emberBy = null; this.ember.position.copy(this.emberHome); this.emberBack = -1;
    this.pos.x = this.start.x; this.pos.z = this.start.z;
    this.camInit = false; fx('f_wave', this.emberHome, { wave: n }); this.A.waveStart?.(this, n);
  }

  // ---------- player actions ----------
  strike() {
    if (this.done || this.strikeT >= 0 || this.dying >= 0 || this.rewinding >= 0) return; this.A.onStrike?.(this); this.strikeT = 0; this.struckFlag = false; fx('f_swing'); if (this.me && CHOP_CLIP) this.chopping = this.oneShot(this.me, 'Chop');
    // aim assist: turn part way toward the nearest Hollow in a wide cone, and lunge a little at it
    const t = this.nearest(4, 1.25)?.root.position ?? this.A.aim?.(this); if (t) { const want = Math.atan2(-(t.x - this.pos.x), -(t.z - this.pos.z)); const d = Math.atan2(Math.sin(want - this.ctl.yaw), Math.cos(want - this.ctl.yaw)); this.ctl.yaw += d * 0.6;
      const L = Math.hypot(t.x - this.pos.x, t.z - this.pos.z); if (L > 1.4) { const k = Math.min(0.7, L - 1.3) / L; this.pos.x += (t.x - this.pos.x) * k; this.pos.z += (t.z - this.pos.z) * k; } }
  }
  freeze() {
    if (this.done || this.freezeCd > 0 || this.dying >= 0) return; if (this.A.freeze?.(this)) { this.freezeCd = FREEZE_CD; this.freezes++; return; } const t = this.nearest(30, 0.62, true); if (!t) { this.say('NOTHING TO FREEZE', 0.8); return; }
    t.frozen = FREEZE_S; this.freezeCd = FREEZE_CD; this.freezes++; if (ARMOURED(t.kind)) { this.clangs = 0; this.hintT = -1; this.slowT = 0; } fx('f_freeze', t.root.position); kick(0.25, 'rgba(150,200,255,.25)');
    if (this.freezes === 1) this.say('FROZEN. HIT IT NOW: IT SHATTERS', 2.2);
  }
  rewind() {
    if (this.done || this.rewindCharge < 1 || this.rewinding >= 0 || this.hist.length < 3) return;
    const target = this.hist.find((h) => h.t >= this.t - REWIND_S) ?? this.hist[0];
    this.rewindCharge = 0; this.rewinds++; this.dying = -1; if (this.me) this.standUp(this.me); this.rewinding = 0; this.rwFrom = { x: this.pos.x, z: this.pos.z, yaw: this.ctl.yaw, pitch: this.ctl.pitch }; this.rwTo = { ...target, hp: Math.max(target.hp, 40) };
    fx('f_rewind'); timeFx.rewindStart(); this.say('REWIND', 0.9);
  }
  /** a quick dash (0.28 s, untouchable): the way you moved last, or straight back if standing */
  dodge() {
    if (this.done || this.dodgeT >= 0 || this.dying >= 0 || this.rewinding >= 0) return;
    const mv = new THREE.Vector2(this.pos.x - this.last.x, this.pos.z - this.last.y); if (mv.lengthSq() < 1e-6) mv.set(Math.sin(this.ctl.yaw), Math.cos(this.ctl.yaw));
    this.A.onDodge?.(this); this.dodgeDir.copy(mv.normalize()); this.dodgeT = 0; fx('f_swing');
    if (this.me) { const y = this.me.root.rotation.y, side = this.dodgeDir.x * Math.cos(y) - this.dodgeDir.y * Math.sin(y); const fwd = this.dodgeDir.x * Math.sin(y) + this.dodgeDir.y * Math.cos(y);
      // Dodge_F/B wait for David's d16j skirt fix (thigh pokes through the tunic at 0.1 s); side dodges only until then
      if (Math.abs(side) > Math.abs(fwd)) this.oneShot(this.me, side > 0 ? 'Dodge_L' : 'Dodge_R'); else if (!/^david_d16i/.test(this.A.player.file)) this.oneShot(this.me, fwd > 0 ? 'Dodge_F' : 'Dodge_B'); }
  }
  /** the Hollow closest to the aim within range and cone (cosine of the half angle as `cos`) */
  private nearest(range: number, halfAng: number, unfrozen = false) {
    const f = new THREE.Vector2(-Math.sin(this.ctl.yaw), -Math.cos(this.ctl.yaw)); let best: Unit | null = null, bs = 1e9;
    for (const u of this.units) { if (u.state === 'dying' || u.state === 'dead' || u.state === 'spawn' || (unfrozen && u.frozen > 0)) continue;
      const dx = u.root.position.x - this.pos.x, dz = u.root.position.z - this.pos.z, L = Math.hypot(dx, dz); if (L > range) continue;
      const a = Math.acos(Math.max(-1, Math.min(1, (dx * f.x + dz * f.y) / Math.max(L, 1e-3)))); if (a > halfAng) continue;
      const s = a * 6 + L; if (s < bs) { bs = s; best = u; } }
    return best;
  }
  /** a swing from (x,z) facing yaw lands on every Hollow in reach and cone */
  private swingAt(x: number, z: number, yaw: number, byEcho: boolean) {
    const f = new THREE.Vector2(-Math.sin(yaw), -Math.cos(yaw)); let hit = 0;
    for (const u of this.units) { if (u.state === 'dying' || u.state === 'dead' || u.state === 'spawn') continue;
      const dx = u.root.position.x - x, dz = u.root.position.z - z, L = Math.hypot(dx, dz); if (L > REACH * u.root.scale.x || (u.safe ?? 0) > 0) continue;
      if ((dx * f.x + dz * f.y) / Math.max(L, 1e-3) < Math.cos(CONE)) continue;
      const frozen = u.frozen > 0; u.hitT = 0; hit++;
      if (ARMOURED(u.kind) && !frozen) { if (!byEcho) { this.clangs++; if (this.clangs >= 2) this.hintT = 4; } if (!byEcho && this.t - this.clangT > 2) { this.clangT = this.t; this.say('IT SHRUGS OFF THE AXE. FREEZE IT!', 1.4); } fx('f_clang', u.root.position); continue; }   // armour: only a frozen brute can be hurt
      u.hp -= frozen ? 3 : 1;
      if (!frozen && !ARMOURED(u.kind)) u.vel.set(dx / Math.max(L, 1e-3) * 1.8, dz / Math.max(L, 1e-3) * 1.8);   // a shove, not a reset: the wind-up goes on
      if (u.hp <= 0) this.kill(u, frozen, byEcho); }
    hit += this.A.struck?.(this, x, z, yaw, byEcho) ?? 0;
    if (hit && !byEcho) { this.combo = this.comboT < 2.2 ? this.combo + hit : hit; this.comboT = 0; if (this.combo >= 2) { this.el.combo.textContent = `${this.combo} HIT${this.combo > 1 ? 'S' : ''}`; this.el.combo.style.opacity = '1'; }
      this.stop = 0.07; kick(hit > 1 ? 0.55 : 0.42); fx('f_hit', undefined, { n: hit }); }
    else if (hit) fx('f_hit', undefined, { n: hit, echo: true });
    return hit;
  }
  kill(u: Unit, shatter: boolean, byEcho: boolean) {
    if (this.A.lethal?.(this, u)) return;
    if (byEcho && u.state === 'windup' && u.aimP && this.t - this.savedT > 4) { this.savedT = this.t; this.say('YOUR PAST LIFE SAVED YOU', 1.8); kick(0.5, 'rgba(255,210,140,.3)'); }
    u.state = 'dying'; u.st = 0; u.shatter = shatter; if (!shatter) this.fallOn(u, 1.5); this.kills++; if (!byEcho && this.hp > 0) this.hp = Math.min(PLAYER_HP, this.hp + (shatter ? 10 : 4));   // aggression heals a little
    // the last Hollow of a wave falls in slow motion
    const W = this.A.waves[this.wave - 1]; if (W && this.spawned === W.length && this.units.every((x) => x === u || x.state === 'dead' || x.state === 'dying')) { this.finale = 0.9; kick(0.7); } fx(shatter ? 'f_shatter' : 'f_kill', u.root.position);
    if (shatter) { kick(0.65, 'rgba(170,210,255,.3)'); this.say(byEcho ? 'YOUR ECHO SHATTERED ONE' : 'SHATTERED', 0.9); }
    if (u.carrying) { u.carrying = false; this.emberBy = null; this.emberBack = 0; this.say('THE FIRE IS FREE', 1.2); }
  }
  get dodging() { return this.dodgeT >= 0; }
  get isRewinding() { return this.rewinding >= 0; }
  hurt(dmg: number, from: THREE.Vector3) {
    if (this.dying >= 0 || this.rewinding >= 0 || this.dodgeT >= 0) { if (this.dodgeT >= 0) this.say('DODGED', 0.6); return; } this.hp -= dmg; this.hurtT = 0; fx('f_hurt'); kick(0.5);   /* the effects thread's hurt edge pulse replaces the full-screen red flash */
    const dx = this.pos.x - from.x, dz = this.pos.z - from.z, L = Math.max(0.01, Math.hypot(dx, dz)); this.pos.x += dx / L * 0.7; this.pos.z += dz / L * 0.7;
    if (this.hp <= 0) { this.hp = 0;
      // slow motion: a lethal blow can still be undone. Without a charge you still see yourself go down, briefly, before time loops
      if (this.rewindCharge > 0) { this.dying = 0; this.say('YOU ARE FALLING. REWIND!', 1.6); if (this.me) this.fallOn(this.me, 0.8); }
      else { this.dying = 0.7; if (this.me) this.fallOn(this.me, 1.4); } }
  }
  /** the twist: time loops back to the wave's start; the life you just lost fights beside you as an Echo */
  loop(why: string) {
    if (this.me) this.standUp(this.me); this.deathsThisWave++; this.loops++;
    if (this.deathsThisWave > (this.A.lives ?? MAX_ECHOES) && !this.A.forgiving) { this.finish(false); return; }
    const poses = this.rec.slice(); fx('f_loop'); kick(0.8, 'rgba(255,240,210,.85)');
    if (poses.length > 4) this.echoes.push({ poses, unit: null as unknown as Unit, i: 0, lastStrike: -1 });
    while (this.echoes.length > MAX_ECHOES) this.echoes.shift();
    this.startWave(this.wave, true);
    this.say(`${why}. TIME LOOPS BACK.\nYOUR LAST LIFE FIGHTS BESIDE YOU`, 3.2); this.el.msg.style.whiteSpace = 'pre-line';
  }
  finish(won: boolean) {
    if (this.done) return; this.done = true; const secs = Math.round(this.t);
    const stars = !won ? 0 : this.loops === 0 ? 3 : this.loops <= 2 ? 2 : 1;
    this.outcome = won ? `kept-${this.loops}-${secs}-${stars}` : `lost-${this.loops}-${secs}-0-${this.wave}`;
    for (const b of [this.el.strike, this.el.freeze, this.el.rewind, this.el.dodge]) b.style.display = 'none';
    if (this.A.ending?.(this, won)) return;   // the arena plays its own ending and fires tw:complete itself
    dispatchEvent(new CustomEvent('tw:fade', { detail: { lines: won ? this.A.lines.won : this.A.lines.lost, ms: 2600 } }));
    setTimeout(() => dispatchEvent(new CustomEvent('tw:complete', { detail: { id: this.A.id, outcome: this.outcome } })), 2700);
  }

  // ---------- frame ----------
  update(dtReal: number) {
    // a story or end card is up (anything but the white-out): the fight holds, and its HUD hides under the card (launch gate 22 Dec)
    const card = !!document.querySelector('.fl:not(.white)') || !!document.getElementById('hints');   /* the move/look hints hold it too */ for (const e of Object.values(this.el)) if (e) e.style.visibility = card || !this.hudOn ? 'hidden' : '';
    if (card && !this.done) return;
    if (!this.pos) return;
    // the opening line waits until no story card is up (a frame can run before the card lands, review round 2)
    if (!this.opened && !document.querySelector('.fl')) { this.opened = true; this.say(this.A.lines.open, 2.6); }
    const e = Math.pow(2, -this.ev()); this.t += dtReal; this.lastDt = dtReal;
    // hit-stop and the lethal-blow slow motion bend the whole fight's clock
    this.stop = Math.max(0, this.stop - dtReal); this.finale = Math.max(0, this.finale - dtReal); this.scale = this.stop > 0 ? 0.06 : this.dying >= 0 ? 0.12 : this.finale > 0 ? 0.25 : this.slowT > 0 ? 0.3 : 1;
    // masher help (review round 2): after a 2nd clang, an armoured Hollow winding up close slows time once so FREEZE can land
    if (Math.hypot(this.pos.x - this.stillAt.x, this.pos.z - this.stillAt.z) > 0.6 || Math.abs(this.ctl.yaw - this.stillYaw) > 0.6 || this.dodgeT >= 0) { this.stillAt.copy(this.pos); this.stillYaw = this.ctl.yaw; this.stillT = 0; } else this.stillT += dtReal;
    this.slowT = Math.max(0, this.slowT - dtReal); if (this.hintT > 0) { this.hintT -= dtReal;
      if (this.freezeCd <= 0 && this.slowT <= 0) for (const u of this.units) if (ARMOURED(u.kind) && u.state === 'windup' && u.frozen <= 0 && !this.hinted.has(u) && Math.hypot(u.root.position.x - this.pos.x, u.root.position.z - this.pos.z) < 4.5) { this.hinted.add(u); this.slowT = 0.8; this.say('FREEZE IT NOW', 0.9); fx('f_windup', u.root.position); break; } }
    this.comboT += dtReal; if (this.comboT > 2.2) this.el.combo.style.opacity = '0';
    if (this.dodgeT >= 0) { this.dodgeT += dtReal; const k = dtReal * 13 * (1 - this.dodgeT / 0.28); this.pos.x += this.dodgeDir.x * Math.max(0, k); this.pos.z += this.dodgeDir.y * Math.max(0, k); if (this.dodgeT > 0.28) this.dodgeT = -1; }
    const dt = dtReal * this.scale;
    this.freezeCd = Math.max(0, this.freezeCd - dtReal); this.hurtT += dtReal; this.msgT -= dtReal; if (this.msgT <= 0) this.el.msg.style.opacity = '0';
    if (this.dying >= 0) { this.dying += dtReal; if (this.dying > 1.6) { this.dying = -1; this.loop('YOU FELL'); } }
    // rewind: the view runs back to where you were 4 s ago over 0.6 s
    if (this.rewinding >= 0 && this.rwFrom && this.rwTo) { this.rewinding += dtReal; const k = Math.min(1, this.rewinding / 0.6), s = k * k * (3 - 2 * k);
      this.pos.x = THREE.MathUtils.lerp(this.rwFrom.x, this.rwTo.x, s); this.pos.z = THREE.MathUtils.lerp(this.rwFrom.z, this.rwTo.z, s);
      this.ctl.yaw = this.rwFrom.yaw + Math.atan2(Math.sin(this.rwTo.yaw - this.rwFrom.yaw), Math.cos(this.rwTo.yaw - this.rwFrom.yaw)) * s; this.ctl.pitch = THREE.MathUtils.lerp(this.rwFrom.pitch, this.rwTo.pitch, s);
      if (k >= 1) { this.hp = this.rwTo.hp; this.rewinding = -1; timeFx.rewindEnd(); this.hist = []; } }
    else if (!this.done) this.hist.push({ t: this.t, x: this.pos.x, z: this.pos.z, yaw: this.ctl.yaw, pitch: this.ctl.pitch, hp: this.hp });
    while (this.hist.length && this.hist[0].t < this.t - REWIND_S - 0.5) this.hist.shift();

    // stay in the firelight: the fight is round the fire, not out in the tall grass (lifted while a Snatcher has the ember)
    const Lh = this.A.leash; if (Lh && !this.emberBy && this.rewinding < 0) { const dx = this.pos.x - Lh.c.x, dz = this.pos.z - Lh.c.z, L = Math.hypot(dx, dz); if (L > Lh.r) { this.pos.x = Lh.c.x + dx / L * Lh.r; this.pos.z = Lh.c.z + dz / L * Lh.r; } }
    // between waves
    if (this.between >= 0) { this.between -= dtReal; if (this.between < 0) { if (this.wave === 0 && this.units.length === 0 && !this.started) { this.started = true; const w0 = Math.min(this.firstWave, this.A.waves.length); this.startWave(w0, false); this.say(this.A.lines.wave(w0), 2); } else this.nextWave(); } }
    if (this.started && !this.done && this.between < 0) {
      this.waveT += dt; const W = this.A.waves[this.wave - 1];
      // the champion is a duel: it waits until every other Hollow of the wave is down
      while (this.spawned < W.length && this.waveT >= W[this.spawned].at && !(W[this.spawned].k === 'alpha' && this.units.some((u) => u.state !== 'dead'))) { const s = W[this.spawned++]; const p = this.sides[s.side].clone(); p.x += (this.spawned % 3 - 1) * 2.5; this.units.push(this.spawn(s.k, p)); if (s.k === 'alpha') { this.finale = 1.1; kick(0.8); fx('f_wave', p); }   /* the champion's entrance: the world slows as it steps out of the dark */ const l = this.A.lines.spawned?.(s.k, this.wave, this.spawned); if (l) this.say(...l); }
      this.rec.push({ t: this.waveT, x: this.pos.x, z: this.pos.z, yaw: this.ctl.yaw, strike: this.strikeT >= 0 && this.strikeT < dtReal * 1.5 });
      if (this.spawned === W.length && this.units.every((u) => u.state === 'dead') && (this.A.waveOver?.(this) ?? true)) {
        if (this.wave === this.A.waves.length) this.finish(true); else { this.between = 2.2; this.say(this.A.lines.held(this.wave), 2); fx('f_held'); this.deathsThisWave = 0; } }
    }

    // player swing (viewmodel arc; the blow lands 0.14 s in)
    if (this.strikeT >= 0) { this.strikeT += dtReal; if (!this.struckFlag && this.strikeT > 0.14) { this.struckFlag = true; this.swingAt(this.pos.x, this.pos.z, this.ctl.yaw, false); } if (this.strikeT > 0.38) this.strikeT = -1; }
    this.A.update?.(this, dt, dtReal);
    if (this.A.clamp && this.rewinding < 0) this.A.clamp(this.pos, this.last);
    this.tickMe(dtReal);

    // the Hollow
    const P = new THREE.Vector3(this.pos.x, 0, this.pos.z);
    for (const u of this.units) this.tickUnit(u, dt, dtReal, P, e); this.tickShots(dt); this.shardMat.color.setRGB(0.6 * e, 0.8 * e, 2 * e);
    // separation: no two bodies in one place, nobody inside you
    for (const a of this.units) { if (a.state === 'dead' || a.state === 'dying') continue; const ap = a.root.position;
      for (const b of this.units) { if (a === b || b.state === 'dead' || b.state === 'dying') continue; const dx = ap.x - b.root.position.x, dz = ap.z - b.root.position.z, L = Math.hypot(dx, dz); if (L < 0.8 && L > 1e-4) { ap.x += dx / L * (0.8 - L) * 0.5; ap.z += dz / L * (0.8 - L) * 0.5; } }
      const dx = ap.x - P.x, dz = ap.z - P.z, L = Math.hypot(dx, dz); if (L < 0.75 && L > 1e-4) { ap.x = P.x + dx / L * 0.75; ap.z = P.z + dz / L * 0.75; } }
    this.units = this.units.filter((u) => { if (u.state === 'dead' && u.st > 0.1) { u.root.visible = false; } return true; });
    // echoes replay their lives
    for (const ec of this.echoes) this.tickEcho(ec, e);

    // the ember: home, carried (riding the Snatcher's hand), or flying back home after its carrier falls
    if (this.emberBy) { const h = this.emberBy.root.getObjectByName('hand_r'); if (h) h.getWorldPosition(this.ember.position); }
    else if (this.emberBack >= 0) { this.emberBack += dtReal; const k = Math.min(1, this.emberBack / 0.9); this.ember.position.lerp(this.emberHome, k); this.ember.position.y += Math.sin(k * Math.PI) * 0.06; if (k >= 1) this.emberBack = -1; }
    const fl = 0.85 + 0.15 * Math.sin(this.t * 13) * Math.sin(this.t * 7.3); this.emberMat.color.setRGB(3 * e * fl, 1.1 * e * fl, 0.25 * e * fl); this.emberLight.intensity = 14 * e * fl; EYE_MAT.color.setRGB(3 * e, 0.9 * e, 0.2 * e);
    this.dust.mat.uniforms.e.value = e; this.dust.update(dt, this.t);

    this.drawHud();
  }
  private started = false; private opened = false; private clangs = 0; private hintT = -1; private hinted = new WeakSet<Unit>(); private slowT = 0; private stillT = 0; private stillAt = new THREE.Vector3(9e9, 0, 0); private stillYaw = 0; private slotN = 0; private clangT = -9; private savedT = -9; private prevRec: Pose[] = []; firstWave = Math.max(1, Number(new URLSearchParams(location.search).get('from') ?? 1) || 1);
  shots: { m: THREE.Mesh; v: THREE.Vector3; life: number; dmg: number; from: THREE.Vector3 }[] = [];
  private shardGeo = new THREE.OctahedronGeometry(0.09, 0); private shardMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(0.6, 0.8, 2) });
  /** a thrown shard: aimed where you will be in its flight time, a little high arc, dodgeable */
  private throwShard(u: Unit, P: THREE.Vector3) {
    const o = u.root.position.clone(); o.y += 1.6; const mv = new THREE.Vector3(this.pos.x - this.last.x, 0, this.pos.z - this.last.y).multiplyScalar(30 * 0.5);
    const tgt = new THREE.Vector3(P.x, this.A.ground(P.x, P.z) + 1.1, P.z).add(mv); const T = Math.max(0.45, o.distanceTo(tgt) / 17);
    const v = tgt.sub(o).divideScalar(T); v.y += 4.9 * T;
    const m = new THREE.Mesh(this.shardGeo, this.shardMat); m.position.copy(o); this.group.add(m); this.shots.push({ m, v, life: 2.5, dmg: KIND[u.kind].dmg, from: u.root.position.clone() }); fx('f_blow', o);
  }
  private tickShots(dt: number) {
    for (const s of this.shots) { s.life -= dt; s.v.y -= 9.8 * dt; s.m.position.addScaledVector(s.v, dt); s.m.rotation.x += dt * 9; s.m.rotation.y += dt * 7;
      const P = new THREE.Vector3(this.pos.x, this.A.ground(this.pos.x, this.pos.z) + 1.0, this.pos.z);
      if (s.m.position.distanceTo(P) < 0.65) { this.hurt(s.dmg, s.from); s.life = 0; }
      if (s.m.position.y < this.A.ground(s.m.position.x, s.m.position.z)) { s.life = 0; for (let i = 0; i < 6; i++) this.dust.emit(s.m.position, new THREE.Color(0.5, 0.7, 1.2), 1.5); }
      if (s.life <= 0) this.group.remove(s.m); }
    this.shots = this.shots.filter((s) => s.life > 0);
  }
  private nextWave() {
    const rec = this.rec.slice(); this.startWave(this.wave + 1, false);
    // the twist for everyone: the last wave opens with the life you just fought beside you, replaying every swing
    if (this.wave === this.A.waves.length && this.wave > 1 && rec.length > 30) { this.echoes.push({ poses: rec, unit: null as unknown as Unit, i: 0, lastStrike: -1 }); this.startWave(this.wave, true);
      this.say('THE LAST WAVE. TIME FOLDS:\nYOUR LAST FIGHT FIGHTS BESIDE YOU', 3); this.el.msg.style.whiteSpace = 'pre-line'; fx('f_loop'); kick(0.6, 'rgba(255,230,190,.5)'); }
    else this.say(this.A.lines.wave(this.wave), 1.6);
  }

  private tickUnit(u: Unit, dt: number, dtReal: number, P: THREE.Vector3, e: number) {
    const K = KIND[u.kind], p = u.root.position; u.st += dt; u.hitT += dt; u.safe = Math.max(0, (u.safe ?? 0) - dt); u.u.uT.value = this.t; u.u.uGlow.value = e;
    if (u.frozen > 0) { u.frozen -= dtReal; u.u.uIce.value = Math.min(1, u.u.uIce.value + dtReal * 8); if (u.frozen <= 0) u.u.uIce.value = 0; }
    const live = u.state !== 'dying' && u.state !== 'dead';
    if (u.state === 'spawn') { u.u.uCut.value = Math.max(0, 1 - u.st / 0.8); if (u.st > 0.8) { u.state = u.kind === 'snatcher' ? 'chase' : 'chase'; u.st = 0; } }
    if (u.state === 'dying') { const fell = !u.shatter && !!u.fall, end = u.shatter ? 0.35 : fell ? 1.0 : 0.7;
      if (fell) u.mixer.update(dt); u.u.uCut.value = fell ? Math.max(0, Math.min(1, (u.st - 0.35) / 0.65)) : Math.min(1, u.st / end);
      if (!u.shatter && Math.random() < 0.9) for (let i = 0; i < 5; i++) this.dust.emit(new THREE.Vector3(p.x + (Math.random() - 0.5) * 0.5, p.y + Math.random() * 1.7 * u.root.scale.y, p.z + (Math.random() - 0.5) * 0.5), u.shatter ? new THREE.Color(0.5, 0.75, 1.2) : new THREE.Color(0.5, 0.6, 1.0), u.shatter ? 2.5 : 1);
      if (u.st > end) { u.state = 'dead'; u.root.visible = false; } }
    // the telegraph: rim cold -> ember-hot through the wind-up; a hit flashes white
    const heat = u.state === 'windup' ? Math.min(1, u.st / K.windup) : 0; u.u.uRim.value.copy(u.tone ?? COLD).lerp(HOT, heat); if (u.hitT < 0.12) u.u.uRim.value.setRGB(4, 4, 4);
    if (u.frozen > 0 || !live) { if (live && u.frozen <= 0) u.mixer.update(dt); return; }
    // knockback slides
    if (u.vel.lengthSq() > 1e-4) { p.x += u.vel.x * dt; p.z += u.vel.y * dt; u.vel.multiplyScalar(Math.exp(-dt * 7)); }
    // melee Hollow go for whoever is nearest, you or an Echo of you; Snatchers want the fire
    let tgt: THREE.Vector3 = P; u.aimP = true;
    if (u.kind === 'snatcher') { tgt = u.state === 'flee' ? u.home : this.ember.position; u.aimP = false; }
    else if (MELEE(u.kind)) { let best = Math.hypot(P.x - p.x, P.z - p.z); for (const ec of this.echoes) { const q = ec.unit?.root.position; if (!q || ec.unit.u.uCut.value > 0.5) continue; const d = Math.hypot(q.x - p.x, q.z - p.z); if (d < best - 1) { best = d; tgt = q; u.aimP = false; } } }
    const dx = tgt.x - p.x, dz = tgt.z - p.z, L = Math.hypot(dx, dz);
    const face = (k: number) => { const want = Math.atan2(dx, dz); const d = Math.atan2(Math.sin(want - u.root.rotation.y), Math.cos(want - u.root.rotation.y)); u.root.rotation.y += d * Math.min(1, dt * k); };
    let moving = false;
    if (u.brain) moving = u.brain(dt, tgt);
    else if (u.state === 'chase') { face(7);
      if (u.kind === 'snatcher') { if (L < 0.9 && !this.emberBy) { u.state = 'grab'; u.st = 0; } }
      else if (u.kind === 'thrower') { if (L < 14 && L > 7 && u.st > 1.2) { u.state = 'windup'; u.st = 0; fx('f_windup', p); } }
      else if (L < 1.7 * u.root.scale.x) {
        // attack tokens: at most two blows wind up at once; the rest circle to a slot round you (behind included) and wait
        const busy = this.units.filter((o) => o !== u && o.state === 'windup' && MELEE(o.kind)).length;
        if (busy < 2 && u.st > 0.25) { u.state = 'windup'; u.st = 0; fx('f_windup', p); } }
      // standing still and mashing (review 22 Dec): after 4 s planted, melee Hollow in front of you work round behind,
      // outside the aim assist's cone, before they strike
      let flank = false;
      if (MELEE(u.kind) && u.aimP && this.stillT > 4 && L < 5 && u.state === 'chase') { const fx_ = -Math.sin(this.ctl.yaw), fz_ = -Math.cos(this.ctl.yaw);
        if ((-dx * fx_ + -dz * fz_) / Math.max(L, 1e-3) > 0.2) { const side = (u.slot ?? 0) % 2 ? 1 : -1, gx = tgt.x - fx_ * 1.6 + fz_ * side * 0.9, gz = tgt.z - fz_ * 1.6 - fx_ * side * 0.9, mx = gx - p.x, mz = gz - p.z, ml = Math.hypot(mx, mz);
          if (ml > 0.3) { flank = true; const sp = K.speed * 1.1 * dt / ml; p.x += mx * sp; p.z += mz * sp; moving = true; if (u.state === 'chase' && L < 1.7) u.st = 0; } } }
      const wait = !flank && MELEE(u.kind) && L < 3.4 && this.units.filter((o) => o !== u && o.state === 'windup' && MELEE(o.kind)).length >= 2;
      if (wait) { const a = (u.slot ?? 0) * 2.4 + this.t * 0.25, gx = tgt.x + Math.sin(a) * 2.8, gz = tgt.z + Math.cos(a) * 2.8, mx = gx - p.x, mz = gz - p.z, ml = Math.hypot(mx, mz);
        if (ml > 0.2) { const sp = K.speed * 0.6 * dt / ml; p.x += mx * sp; p.z += mz * sp; moving = true; } }
      // throwers stand off, but within reach of the firelight
      else if (!flank && u.state === 'chase' && !(u.kind === 'thrower' && L < 10 && (!this.A.leash || Math.hypot(p.x - this.A.leash.c.x, p.z - this.A.leash.c.z) < this.A.leash.r - 1))) { const sp = K.speed * (L > 12 ? 1.15 : 1); p.x += Math.sin(u.root.rotation.y) * sp * dt; p.z += Math.cos(u.root.rotation.y) * sp * dt; moving = true; } }
    else if (u.state === 'windup' && u.kind === 'thrower') { face(6); if (u.st >= K.windup) { u.state = 'recover'; u.st = 0; this.throwShard(u, P); } }
    else if (u.state === 'windup') { face(3); if (u.st >= K.windup) { u.state = 'recover'; u.st = 0; fx('f_blow', p);
        const f = new THREE.Vector2(Math.sin(u.root.rotation.y), Math.cos(u.root.rotation.y)); const px = P.x - p.x, pz = P.z - p.z, pl = Math.hypot(px, pz);
        if (u.aimP && pl < 2.1 * u.root.scale.x && (px * f.x + pz * f.y) / Math.max(pl, 1e-3) > 0.45) this.hurt(K.dmg, p); } }
    else if (u.state === 'recover') { if (u.st > (u.kind === 'runner' ? 0.35 : 0.6)) { u.state = 'chase'; u.st = 0; } }
    else if (u.state === 'grab') { face(6); if (u.st > 0.6) { if (!this.emberBy && this.emberBack < 0) { this.emberBy = u; u.carrying = true; u.state = 'flee'; u.st = 0; fx('f_snatch', p); kick(0.4); this.say('IT HAS THE FIRE. FREEZE IT!', 2.2); } else { u.state = 'chase'; u.st = 0; } } }
    else if (u.state === 'flee') { face(5); const sp = 5.2;   // faster than a run: Freeze it, or sprint and hope
      p.x += Math.sin(u.root.rotation.y) * sp * dt; p.z += Math.cos(u.root.rotation.y) * sp * dt; moving = true;
      if (Math.hypot(p.x - this.emberHome.x, p.z - this.emberHome.z) > this.A.escape) { this.loop('THE FIRE WAS TAKEN'); return; } }
    // once inside the firelight a Hollow stays in reach (a Snatcher with the ember is the exception: it runs for the trees)
    const Lh = this.A.leash; if (Lh && u.state !== 'flee') { const ox = p.x - Lh.c.x, oz = p.z - Lh.c.z, ol = Math.hypot(ox, oz); if (ol < Lh.r) u.inside = true; else if (u.inside && ol > Lh.r + 1) { p.x = Lh.c.x + ox / ol * (Lh.r + 1); p.z = Lh.c.z + oz / ol * (Lh.r + 1); } }
    this.A.clamp?.(p); p.y = this.A.ground(p.x, p.z);
    u.walk.timeScale = moving ? (u.kind === 'brute' ? 1.3 : 2.1) : 0.25; u.mixer.update(dt);
    // procedural blows on top of the walk: arm raised back through the wind-up, thrown down on the blow, spine follows
    const right = new THREE.Vector3(Math.cos(u.root.rotation.y), 0, -Math.sin(u.root.rotation.y));
    u.root.updateMatrixWorld(true);
    if (u.state === 'windup') { const k = Math.min(1, u.st / K.windup); turnBone(u.arm.up, right, -2.3 * k); turnBone(u.arm.lo, right, -0.9 * k); turnBone(u.spine, right, 0.25 * k); }
    else if (u.state === 'recover' && u.st < 0.25) { const k = 1 - u.st / 0.25; turnBone(u.arm.up, right, 0.9 * k); turnBone(u.spine, right, -0.3 * k); }
    else if (u.state === 'grab' || u.state === 'flee') { turnBone(u.arm.up, right, -0.7); turnBone(u.arm.lo, right, -1.1); }
    if (u.hitT < 0.2) turnBone(u.spine, right, 0.5 * (1 - u.hitT / 0.2));
  }

  /** a one-shot combat clip (tribe_combat.glb v2) over the walk loop; false when the clip is missing. Fall holds its
   *  last frame; the rest blend back to the walk as they end (back()) */
  private oneShot(u: Unit, name: string, speed = 1) {
    const src = (u === this.me || u.root.userData.player) && this.meCombat ? this.meCombat : this.combat;   // tribe_combat v7: all 13 clips passed the people factory's review (22 Dec)
    const clip = src?.animations.find((c) => c.name === name || c.name.startsWith(name + '_') || c.name.startsWith(name + '|')); if (!clip) return false;
    const acts = u.acts ?? (u.acts = {}); let a = acts[name];
    if (!a) { const pz = u.root.getObjectByName('pelvis')?.position.z ?? 0.931, mz = this.motion.scene.getObjectByName('pelvis')?.position.z ?? 0.931;
      a = acts[name] = u.mixer.clipAction(combatClip(clip, pz / mz)); a.setLoop(THREE.LoopOnce, 1); a.clampWhenFinished = true; }
    // the same clip again starts over at full weight: fading it in from a walk already at 0 flashed the arms-out bind pose
    const again = u.cur === a, from = u.cur ?? u.walk;   // a finished clip still holds its last frame, so it is what we fade from
    a.reset(); a.timeScale = speed; a.setEffectiveWeight(1); a.play(); if (!again) a.crossFadeFrom(from, 0.08, false); u.cur = a; if (name === 'Fall') u.fall = a; return true;
  }
  /** the people factory's per-body posture offsets ("bone:axis:deg,..." in bone-local axes, as tribe.ts), after the mixer */
  private stoopQ: { n: string; q: THREE.Quaternion }[] | null = null;
  private stoop(u: Unit) {
    const st = this.A.player.stoop; if (!st) return;
    this.stoopQ ??= st.split(',').map((it) => { const [n, ax, dg] = it.split(':'); return { n, q: new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(ax === 'x' ? 1 : 0, ax === 'y' ? 1 : 0, ax === 'z' ? 1 : 0), THREE.MathUtils.degToRad(+dg)) }; });
    for (const { n, q } of this.stoopQ) u.root.getObjectByName(n)?.quaternion.multiply(q);
  }
  private fallOn(u: Unit, speed = 1) { return this.oneShot(u, 'Fall', speed); }
  /** back to the walk loop from whatever one-shot is playing */
  private standUp(u: Unit) { const c = u.cur; if (!c) return; u.cur = undefined; u.walk.reset().play(); u.walk.crossFadeFrom(c, 0.12, false); }
  /** a finished swing or dodge hands back to the walk (Fall stays down until standUp) */
  private back(u: Unit) { const c = u.cur; if (c && c !== u.fall && c.time >= c.getClip().duration - 0.1) this.standUp(u); }
  /** your body: walks with the stick, faces the aim while fighting, swings the axe (raised back, then thrown through) */
  private tickMe(dtReal: number) {
    const u = this.me; if (!u) return; const p = u.root.position, sp = Math.hypot(this.pos.x - this.last.x, this.pos.z - this.last.y) / Math.max(dtReal, 1e-3);
    p.set(this.pos.x, this.A.ground(this.pos.x, this.pos.z), this.pos.z);
    const fighting = this.strikeT >= 0 || this.units.some((x) => x.state !== 'dead' && x.state !== 'dying' && x.root.position.distanceTo(p) < 6);
    const want = fighting || sp < 0.3 ? this.ctl.yaw + Math.PI : Math.atan2(this.pos.x - this.last.x, this.pos.z - this.last.y);
    const d = Math.atan2(Math.sin(want - u.root.rotation.y), Math.cos(want - u.root.rotation.y)); if (this.dodgeT < 0) u.root.rotation.y += d * Math.min(1, dtReal * 12);   /* the dodge clips step sideways/forward/back: keep the body's facing through the dash */
    this.last.set(this.pos.x, this.pos.z);
    u.walk.timeScale = sp > 0.3 ? Math.min(2.4, sp / 1.5) : 0.15; if (this.dying < 0) this.back(u); u.mixer.update(dtReal); this.stoop(u);
    u.root.updateMatrixWorld(true); const right = new THREE.Vector3(Math.cos(u.root.rotation.y), 0, -Math.sin(u.root.rotation.y));
    if (this.strikeT >= 0 && !this.chopping) { const s = this.strikeT / 0.38, a = s < 0.35 ? -2.2 * s / 0.35 : -2.2 + 3.2 * Math.min(1, (s - 0.35) / 0.25);
      turnBone(u.arm.up, right, a * (s > 0.7 ? 1 - (s - 0.7) / 0.3 : 1)); turnBone(u.arm.lo, right, -0.6 * Math.sin(s * Math.PI)); turnBone(u.spine, right, 0.3 * Math.sin(s * Math.PI)); }
    if (this.dodgeT >= 0) turnBone(u.spine, right, 0.35);
    u.root.visible = this.dying < 0 || !!u.fall || Math.sin(this.t * 30) > 0;
  }
  /** over-the-shoulder camera: 3.6 m behind, a little right, kept above the ground; world.ts calls this after placing the eye */
  place(camera: THREE.PerspectiveCamera) {
    if (!this.pos) return; const g = this.A.ground(this.pos.x, this.pos.z);
    // the point the camera swings round eases after you; the swing itself is rigid, so a fast turn never throws you out of frame
    const at = new THREE.Vector3(this.pos.x, g + 1.75, this.pos.z); if (!this.camInit || this.camPos.distanceTo(at) > 6) { this.camPos.copy(at); this.camInit = true; } else this.camPos.lerp(at, 1 - Math.exp(-14 * this.lastDt));
    const yaw = this.ctl.yaw, pitch = Math.max(-0.6, Math.min(0.5, this.ctl.pitch)), { back, right } = this.A.view?.() ?? { back: 3.6, right: 0.55 }, f = new THREE.Vector3(-Math.sin(yaw), 0, -Math.cos(yaw)), r = new THREE.Vector3(-f.z, 0, f.x);
    const want = this.camPos.clone().addScaledVector(f, -back * Math.cos(pitch)).addScaledVector(r, right); want.y += -back * Math.sin(pitch) * 0.9;
    want.y = Math.max(want.y, this.A.ground(want.x, want.z) + 0.5);
    this.A.lens?.(want); camera.position.copy(want); camera.rotation.set(pitch - 0.08, yaw, 0, 'YXZ');
  }
  private tickEcho(ec: Echo, e: number) {
    const u = ec.unit; if (!u) return; u.u.uT.value = this.t; u.u.uGlow.value = e; u.u.uRim.value.copy(GOLD);
    const P = ec.poses; while (ec.i < P.length - 1 && P[ec.i + 1].t <= this.waveT) ec.i++;
    if (ec.i >= P.length - 1) { u.u.uCut.value = Math.min(1, u.u.uCut.value + 0.03); return; }   // its life ran out here: it fades
    const a = P[ec.i], b = P[ec.i + 1], k = (this.waveT - a.t) / Math.max(1e-4, b.t - a.t); const x = a.x + (b.x - a.x) * k, z = a.z + (b.z - a.z) * k;
    const sp = Math.hypot(b.x - a.x, b.z - a.z) / Math.max(1e-4, b.t - a.t);
    u.root.position.set(x, this.A.ground(x, z), z); u.root.rotation.y = a.yaw + Math.PI;   // the camera looks down -z, bodies face +z
    u.walk.timeScale = sp > 0.3 ? Math.min(2.2, sp / 1.6) : 0.2; u.mixer.update(1 / 60); this.stoop(u);
    if (a.strike && ec.lastStrike !== ec.i) { ec.lastStrike = ec.i; u.st = 0;
      // an Echo's swing finds the nearest Hollow within reach, wherever its old target was
      let yaw = a.yaw, bd = 2.5; for (const o of this.units) { if (o.state === 'dead' || o.state === 'dying' || o.state === 'spawn') continue; const d = Math.hypot(o.root.position.x - x, o.root.position.z - z); if (d < bd) { bd = d; yaw = Math.atan2(-(o.root.position.x - x), -(o.root.position.z - z)); } }
      u.root.rotation.y = yaw + Math.PI; this.swingAt(x, z, yaw, true); }
    u.st += 1 / 60; u.root.updateMatrixWorld(true); const right = new THREE.Vector3(Math.cos(u.root.rotation.y), 0, -Math.sin(u.root.rotation.y));
    if (u.st < 0.3) turnBone(u.arm.up, right, -1.6 * Math.sin(u.st / 0.3 * Math.PI));
  }

  private drawHud() {
    const left = this.units.filter((u) => u.state !== 'dead' && u.state !== 'dying').length + (this.started ? (this.A.waves[this.wave - 1]?.length ?? 0) - this.spawned : 0);
    this.el.wave.textContent = this.started && !this.done ? this.A.hud?.(this) ?? `WAVE ${this.wave} OF ${this.A.waves.length}  \u00b7  ${left} HOLLOW` : '';
    this.el.hp.style.width = `${this.hp / PLAYER_HP * 100}%`; this.el.vig.style.opacity = String(Math.max(this.hurtT < 0.5 ? 0.35 * (1 - this.hurtT * 2) : 0, this.hp < 35 ? 0.3 : 0, this.dying >= 0 ? 0.3 : 0));   /* low so timefx's dying grade reads */
    this.el.loops.textContent = this.echoes.length ? `${this.echoes.length} PAST ${this.echoes.length === 1 ? 'LIFE' : 'LIVES'} FIGHTING WITH YOU` : '';
    this.el.freeze.style.transform = (this.hintT > 0 && this.freezeCd <= 0) || this.slowT > 0 || this.A.pulse?.(this) ? `scale(${1.12 + 0.1 * Math.sin(this.t * 16)})` : '';
    const cd = this.freezeCd / FREEZE_CD; this.el.freeze.style.background = cd > 0 ? `conic-gradient(rgba(10,20,28,.75) ${cd * 360}deg, rgba(60,110,170,.55) 0)` : 'rgba(60,110,170,.55)';
    this.el.freeze.style.opacity = cd > 0 ? '0.6' : '1';
    this.el.rewind.style.opacity = this.rewindCharge ? '1' : '0.3';
    this.el.rewind.style.transform = this.dying >= 0 ? `scale(${1.15 + 0.12 * Math.sin(this.t * 18)})` : '';
    this.el.rewind.style.background = this.dying >= 0 ? 'rgba(200,150,40,.75)' : 'rgba(10,20,28,.45)';
    // who FREEZE will take: a cold ring over that Hollow's head (only while Freeze is ready)
    const ft = this.freezeCd <= 0 && !this.done ? this.nearest(30, 0.62, true) : null;
    if (ft && this.camera) { const v = ft.root.position.clone(); v.y += 2.05 * ft.root.scale.y; v.project(this.camera);
      if (v.z < 1) { this.el.mark.style.display = 'block'; this.el.mark.style.left = `${(v.x + 1) / 2 * innerWidth}px`; this.el.mark.style.top = `${(1 - v.y) / 2 * innerHeight}px`; } else this.el.mark.style.display = 'none'; }
    else this.el.mark.style.display = 'none';
    // where the fire is, when a Snatcher has it and it is off screen
    if (this.emberBy && this.camera) { const v = this.ember.position.clone().project(this.camera); const off = v.z > 1 || Math.abs(v.x) > 0.9 || Math.abs(v.y) > 0.9;
      this.el.arrow.style.display = off ? 'block' : 'none';
      if (off) { const sx = v.z > 1 ? -v.x : v.x, sy = v.z > 1 ? -v.y : v.y, a = Math.atan2(sx, sy); const r = Math.min(innerWidth, innerHeight) * 0.36;
        this.el.arrow.style.transform = `translate(${Math.sin(a) * r - 14}px, ${-Math.cos(a) * r - 13}px) rotate(${a}rad)`; } }
    else this.el.arrow.style.display = 'none';
  }
}
