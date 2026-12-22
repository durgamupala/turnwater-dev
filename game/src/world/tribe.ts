import * as THREE from 'three';
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js';
import { lodScale } from '../tier';
import { GLTFLoader, type GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { url } from '../assets';
import { CAMP } from './camp';
import type { Terrain } from './terrain';

// Ama's band in era I (thread "Build era I tribe people for launch"): image-to-3D people in hides with hi-res grafted
// heads, rigged on the game skeleton, playing ONE shared mocap set (tribe_motion.glb, CMU + posture fix: no stock
// clips, they hunch). public/people/tribe/manifest.json lists the people; this places ~30 of them round CAMP.
// Phones: one mixer per person, far people tick at a lower rate, people past HIDE_AT are hidden.

interface PersonEntry { id: string; file: string; lod1?: string; hair?: string; hair_lod1?: string; restFingers?: boolean; stoop?: string; height: number; kind: 'elder' | 'man' | 'woman' | 'teen' | 'child' | 'baby' }
interface TribeManifest { motion: string; people: PersonEntry[]; ama?: PersonEntry; elder?: PersonEntry; baby?: { file: string; bone: string; length?: number; out?: number; down?: number; mother?: string } }
export type Role = 'sit' | 'sitwork' | 'eat' | 'stir' | 'talk' | 'walk' | 'carry' | 'play';
const CLIP: Record<Role, RegExp> = {
  sit: /^Sitting_Ground_Idle/, sitwork: /^Sitting_Ground_Work/, eat: /^Sitting_Eat/, stir: /^Crouch_Stir/,
  talk: /^Idle_Talk/, walk: /^Walk_Loop_cmu02_01/, carry: /^Carry_Loop/, play: /^Walk_Loop_cmu02_01/,   // Gesture/Wave takes turn round mid-clip: kids walk small loops instead
};
const HIDE_AT = 140, SLOW_AT = 30, LOD1_AT = 8 * lodScale();   // desktop 4K tier: LOD1 past 16 m   // game build: portrait phones see the camp at 10-30 m, LOD1 past 8 m

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
// same specular cap as assets.ts (prop_shot.py SPEC_MAX 0.2 on non-glossy dielectrics): the judged sheets carry it
function capSpec(root: THREE.Object3D) {
  root.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return;
    const mats = (Array.isArray(m.material) ? m.material : [m.material]) as THREE.MeshStandardMaterial[];
    const out = mats.map((mt) => {
      if (!mt?.isMeshStandardMaterial || mt.metalness >= 0.5 || mt.metalnessMap) return mt;
      let p = mt as THREE.MeshPhysicalMaterial;
      if (!p.isMeshPhysicalMaterial) { p = new THREE.MeshPhysicalMaterial(); THREE.MeshStandardMaterial.prototype.copy.call(p, mt); p.defines = { STANDARD: '', PHYSICAL: '' }; p.name = mt.name; }
      p.specularIntensity = Math.min(p.specularIntensity, 0.4); p.metalness = 0; return p; });
    m.material = Array.isArray(m.material) ? out : out[0]; });
}
const glbs = new Map<string, Promise<GLTF>>();
const load = (f: string) => { let p = glbs.get(f); if (!p) { p = loader.loadAsync(url('people/tribe/' + f)).then((g) => { capSpec(g.scene); return g; }); glbs.set(f, p); } return p; };

interface Member { k?: number; act?: THREE.AnimationAction; walker?: boolean; root: THREE.Object3D; mixer: THREE.AnimationMixer; lod0: THREE.Object3D[]; lod1: THREE.Object3D[]; path?: THREE.Vector3[]; seg: number; speed: number; acc: number; carry?: THREE.Object3D; rf?: boolean; stoop?: { b: THREE.Bone; q: THREE.Quaternion }[] }

export class Tribe {
  // game build: start only after window.__ready (first scene load is capped ~30-50 MB; people stream in behind it)
  static loadAfterReady(terrain: Terrain, scene: THREE.Object3D, opts: { count?: number } = {}) {
    const holder: { tribe: Tribe | null } = { tribe: null };
    const go = () => Tribe.load(terrain, opts).then((t) => { scene.add(t.group); holder.tribe = t; (window as any).__tribe = t; });
    const w = window as any; if (w.__ready) go(); else { const iv = setInterval(() => { if (w.__ready) { clearInterval(iv); go(); } }, 250); }
    return holder;
  }

  group = new THREE.Group(); members: Member[] = []; motion: GLTF | null = null;
  private tmp = new THREE.Vector3();

  static async load(terrain: Terrain, opts: { count?: number } = {}) {
    const t = new Tribe();
    let man: TribeManifest;
    try { man = await (await fetch(url('people/tribe/manifest.json'))).json(); } catch { console.warn('tribe: no manifest'); return t; }
    const motion = await load(man.motion); t.motion = motion;
    const byKind = (k: PersonEntry['kind']) => man.people.filter((p) => p.kind === k);
    const pick = (k: PersonEntry['kind'], i: number) => { const l = byKind(k); return l.length ? l[i % l.length] : man.people[i % man.people.length]; };
    const ground = (x: number, z: number) => terrain.heightAt(x, z);
    const at = (a: number, d: number) => new THREE.Vector3(CAMP.x + Math.cos(a) * d, 0, CAMP.z + Math.sin(a) * d);
    const slots: { who: PersonEntry; role: Role; pos: THREE.Vector3; face: THREE.Vector3 | number; path?: THREE.Vector3[] }[] = [];
    const hearth = at(0, 0);
    // hearth circle round the stone fire pit at CAMP centre (game camp.ts): 1.2-2 m out, elder + workers facing the fire
    // (owner rejects hunched backs: CMU ground sits read as a rounded lump from behind, so the circle crouches to work or stands)
    const ring = [['elder', 'talk'], ['woman', 'stir'], ['man', 'talk'], ['woman', 'stir'], ['child', 'talk'], ['man', 'stir'], ['woman', 'talk'], ['teen', 'stir']] as const;
    ring.forEach(([k, role], i) => { const a = (i / ring.length) * Math.PI * 2 + 0.3; slots.push({ who: pick(k, i), role, pos: at(a, (role === 'stir' ? 1.25 : 1.75) + (i % 2) * 0.2), face: hearth }); });
    // work at the quern / baskets (camp.ts small items sit 1.5-3.5 m out at angles -2.2..2.9)
    [[0.4, 2.9, 'woman'], [1.3, 3.4, 'woman'], [2.5, 2.1, 'man'], [-2.2, 3.6, 'man']].forEach(([a, d, k], i) => slots.push({ who: pick(k as PersonEntry['kind'], i + 3), role: 'stir', pos: at(a as number, d as number), face: at(a as number, (d as number) - 0.6) }));
    // talking pairs out by the tents
    [[Math.PI + 0.9, 10.5], [Math.PI - 0.6, 11]].forEach(([a, d], i) => {
      const p = at(a, d), q = at(a + 0.09, d + 0.2);
      slots.push({ who: pick('man', i + 5), role: 'talk', pos: p, face: q }); slots.push({ who: pick('woman', i + 6), role: 'talk', pos: q, face: p });
    });
    // children playing near the tents
    const ring2 = (c: THREE.Vector3, r: number) => [0, 1, 2, 3, 4, 5].map((k) => new THREE.Vector3(c.x + Math.cos(k * Math.PI / 3) * r, 0, c.z + Math.sin(k * Math.PI / 3) * r));
    [[Math.PI + 0.2, 13], [Math.PI + 0.35, 13.6], [Math.PI - 0.3, 12.4]].forEach(([a, d], i) => { const c = at(a, d); const pth = ring2(c, 1.6 + i * 0.4); if (i === 1) pth.reverse();
      slots.push({ who: pick(i === 2 ? 'teen' : 'child', i + 1), role: 'play', pos: pth[0].clone(), face: 0, path: pth }); });
    // walkers on loops: camp <-> river bank, camp <-> woods edge
    const river = new THREE.Vector3(CAMP.river.x + 4, 0, CAMP.river.z), woods = at(-0.55, 15);   // north-east: the windbreaks stand east (10.5 m, angles 0.15/0.75)
    const loop = (a: THREE.Vector3, b: THREE.Vector3, bend: number) => {
      const m = a.clone().lerp(b, 0.5); const n = new THREE.Vector3(-(b.z - a.z), 0, b.x - a.x).normalize().multiplyScalar(bend);
      return [a, m.clone().add(n), b, m.clone().sub(n)];
    };
    slots.push({ who: pick('woman', 8), role: 'carry', pos: at(Math.PI, 4), face: 0, path: loop(at(Math.PI, 4), river, 3) });
    slots.push({ who: pick('man', 9), role: 'walk', pos: at(-0.5, 5), face: 0, path: loop(at(-0.5, 5), woods, 2.5) });
    slots.push({ who: pick('teen', 3), role: 'walk', pos: at(Math.PI + 0.3, 5), face: 0, path: loop(at(Math.PI + 0.3, 5), river.clone().add(new THREE.Vector3(0, 0, 6)), 4) });
    // at the river: two crouched at the water's edge (washing hides / filling skins), two by the dugout talking
    { const w1 = new THREE.Vector3(CAMP.river.x + 3.2, 0, CAMP.river.z - 4), w2 = new THREE.Vector3(CAMP.river.x + 3.0, 0, CAMP.river.z - 2.6);
      slots.push({ who: pick('woman', 11), role: 'stir', pos: w1, face: new THREE.Vector3(CAMP.river.x, 0, w1.z) });
      slots.push({ who: pick('teen', 4), role: 'stir', pos: w2, face: new THREE.Vector3(CAMP.river.x, 0, w2.z) });
      const d1 = new THREE.Vector3(CAMP.river.x + 8.5, 0, CAMP.river.z + 3.5), d2 = new THREE.Vector3(CAMP.river.x + 9.3, 0, CAMP.river.z + 2.4);
      slots.push({ who: pick('man', 12), role: 'talk', pos: d1, face: d2 }); slots.push({ who: pick('man', 13), role: 'talk', pos: d2, face: d1 }); }
    // the woods edge: one gathering (crouched), one carrying wood back, a child following
    { const g = at(-0.6, 16.5); slots.push({ who: pick('woman', 12), role: 'stir', pos: g, face: at(-0.6, 18) });
      slots.push({ who: pick('man', 14), role: 'carry', pos: at(-0.75, 6), face: 0, path: loop(at(-0.75, 6), at(-0.65, 17), 2) });
      slots.push({ who: pick('child', 4), role: 'walk', pos: at(-0.85, 7), face: 0, path: loop(at(-0.85, 7), at(-0.7, 16), 2.4) }); }
    // the elder's listener: a child sitting close by is a crouch beside him
    slots.push({ who: pick('child', 5), role: 'stir', pos: at(0.3 + 0.38, 2.0), face: hearth });
    // Ama (era I v4, people threads): fetches water, camp <-> river bank, on the far (west) side from the player's start
    const amaAt = slots.length;
    if (man.ama) slots.push({ who: man.ama, role: 'walk', pos: at(Math.PI - 0.35, 4.5), face: 0, path: loop(at(Math.PI - 0.35, 4.5), river.clone().add(new THREE.Vector3(0, 0, -7)), 2.5) });
    // scan-route elder (21 Dec, people supervisor passed him at 6 m+ only): always comes like Ama, stands talking on the far
    // (east) side of the hearth, 8.5 m out at angle 0.45 = clear of the windbreaks and >= 6 m from every chapter's opening camera
    const elderAt = slots.length;
    if (man.elder) slots.push({ who: man.elder, role: 'talk', pos: at(0.45, 8.5), face: hearth });
    // game build: everyone >= 3 m from the ch2 knapping spot (5 m from CAMP at angle pi+0.55, tinder within 1.3 m of it)
    // + clear of the windbreaks (10.5 m east, angles 0.15/0.75) and the drying rack (angle 1.55, 9 m);
    // nobody within 4 m of the player's start (CAMP+(16,9)), Ama never within 6 m of it
    const start = new THREE.Vector3(CAMP.x + 16, 0, CAMP.z + 9);
    const keep: [THREE.Vector3, number][] = [[at(Math.PI + 0.55, 5), 3.2], [at(0.15, 10.5), 2.4], [at(0.75, 10.5), 2.4], [at(1.55, 9), 2.0], [start, 4]];
    const away = (v: THREE.Vector3, c: THREE.Vector3, r: number) => { const d = v.clone().sub(c); d.y = 0; const L = d.length(); if (L < r) v.add(d.multiplyScalar((r - L) / Math.max(L, 1e-3))); };
    let amaSlot: unknown = null;
    const push = (v: THREE.Vector3) => { for (const [c, r] of keep) away(v, c, r); if (amaSlot) away(v, start, 6); return v; };
    for (const sl of slots) {
      amaSlot = man.ama && sl === slots[amaAt] ? sl : null;
      const before = sl.pos.clone(); push(sl.pos);
      if (typeof sl.face !== 'number' && sl.face !== hearth) sl.face.add(sl.pos.clone().sub(before));
      if (sl.path) for (const q of sl.path) push(q);
    }
    const n = Math.min(opts.count ?? 31, slots.length);
    const use = slots.slice(0, n).filter((s) => s.who); if (man.ama && amaAt >= n && slots[amaAt]?.who) use.push(slots[amaAt]);   // Ama always comes
    if (man.elder && elderAt >= n && slots[elderAt]?.who) use.push(slots[elderAt]);   // the passed elder always comes
    // fetch every distinct file at once, then build in one synchronous pass (an await per person costs a frame each)
    const files = [...new Set(use.flatMap((s) => [s.who.file, s.who.lod1, s.who.hair, s.who.hair_lod1].filter((f): f is string => !!f)))];
    const got = new Map<string, GLTF | null>(await Promise.all(files.map(async (f) => [f, await load(f).catch((e) => { console.warn('tribe: skip', f, e?.message); return null; })] as const)));
    // ?tribe=still (shots/eye checks): walkers stand at their start and talk
    const still = typeof location !== 'undefined' && new URLSearchParams(location.search).get('tribe') === 'still';
    const walkers = new Set(use.filter((s) => s.path));
    // stood at the far bend of their loop (their starts sit near the hearth ring), then pushed >= 1.3 m apart
    if (still) {
      for (const s of use) if (s.path) { s.pos = s.path[1].clone(); s.path = undefined; s.role = 'talk'; s.face = 0; }
      for (let it = 0; it < 8; it++) for (const a of use) for (const b of use) {
        if (a === b) continue; const d = a.pos.clone().sub(b.pos); d.y = 0; const L = d.length();
        if (L < 1.3) { const w = d.lengthSq() > 1e-6 ? d.normalize() : new THREE.Vector3(1, 0, 0); a.pos.addScaledVector(w, (1.3 - L) / 2); b.pos.addScaledVector(w, -(1.3 - L) / 2); }
      }
    }
    for (const s of use) {
      const g = got.get(s.who.file); if (!g) continue;
      const root = cloneSkinned(g.scene); root.name = 'tribe_' + s.who.id;
      root.traverse((o) => { const m = o as THREE.SkinnedMesh; if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; } if (m.isSkinnedMesh) m.frustumCulled = false; });
      // LOD1 skinned to THIS clone's bones (one skeleton, one mixer drives both levels)
      const lod0: THREE.Object3D[] = [], lod1: THREE.Object3D[] = [];
      root.traverse((o) => { if ((o as THREE.SkinnedMesh).isSkinnedMesh) lod0.push(o); });
      // extra skinned parts (LOD1 body, hair cards) bound to THIS clone's bones: one skeleton, one mixer drives them all
      const bones = new Map<string, THREE.Bone>(); root.traverse((o) => { if ((o as THREE.Bone).isBone) bones.set(o.name, o as THREE.Bone); });
      const host = lod0[0]?.parent ?? root;
      const bindFrom = (f: string | undefined, into: THREE.Object3D[], vis: boolean) => {
        const g1 = f ? got.get(f) ?? null : null; if (!g1) return;
        g1.scene.traverse((o) => { const sm = o as THREE.SkinnedMesh; if (!sm.isSkinnedMesh) return;
          const bb = sm.skeleton.bones.map((b) => bones.get(b.name)!); if (bb.some((b) => !b)) return;
          const m1 = new THREE.SkinnedMesh(sm.geometry, sm.material); m1.name = sm.name + '_x';
          host.add(m1); m1.position.copy(sm.position); m1.quaternion.copy(sm.quaternion); m1.scale.copy(sm.scale);
          m1.bind(new THREE.Skeleton(bb, sm.skeleton.boneInverses.map((m) => m.clone())), sm.bindMatrix.clone());
          m1.castShadow = true; m1.receiveShadow = true; m1.frustumCulled = false; m1.visible = vis; into.push(m1); });
      };
      bindFrom(s.who.lod1, lod1, false);
      bindFrom(s.who.hair, lod0, true);
      if (s.who.lod1) bindFrom(s.who.hair_lod1 ?? s.who.hair, lod1, false); else lod0.push(...lod1.splice(0));
      const mixer = new THREE.AnimationMixer(root);
      const clip = motion.animations.find((c) => CLIP[s.role].test(c.name)) ?? motion.animations.find((c) => CLIP.talk.test(c.name)) ?? motion.animations[0];
      const pz = root.getObjectByName('pelvis')?.position.z ?? 0.931, mz = motion.scene.getObjectByName('pelvis')?.position.z ?? 0.931;
      const k = Math.round((pz / mz) * 100) / 100, act = mixer.clipAction(fitClip(clip, k, !!s.who.restFingers)); act.time = Math.random() * clip.duration; act.play();
      root.position.set(s.pos.x, ground(s.pos.x, s.pos.z), s.pos.z);
      if (typeof s.face === 'number') root.rotation.y = s.face; else root.rotation.y = Math.atan2(s.face.x - s.pos.x, s.face.z - s.pos.z);
      root.rotation.y += (Math.random() - 0.5) * 0.25;
      const m: Member = { k, act, root, mixer, lod0, lod1, path: s.path?.map((p) => new THREE.Vector3(p.x, ground(p.x, p.z), p.z)), walker: walkers.has(s), seg: 0, speed: s.role === 'carry' ? 1.0 : s.role === 'play' ? 0.9 : 1.25, acc: 0 };
      m.rf = !!s.who.restFingers;
      // stoop (scan-route elder 21 Dec): constant post-mixer bone offsets "bone:axis:deg,..." in bone-local axes (same as
      // tribe/far.py STOOP the supervisor judged): old-age posture + his scan head sits ~40 deg turned on its own bone
      if (s.who.stoop) m.stoop = s.who.stoop.split(',').map((it) => { const [bn, ax, dg] = it.split(':'); const b = bones.get(bn);
        const v = new THREE.Vector3(ax === 'x' ? 1 : 0, ax === 'y' ? 1 : 0, ax === 'z' ? 1 : 0);
        return b ? { b, q: new THREE.Quaternion().setFromAxisAngle(v, THREE.MathUtils.degToRad(+dg)) } : null; })
        .filter((x): x is { b: THREE.Bone; q: THREE.Quaternion } => !!x);
      t.members.push(m); t.group.add(root);
    }
    // the baby rides in a hide sling on a mother's back (era I carrying; frees her hands for work)
    if (man.baby) {
      const b = man.baby; const g = await load(b.file).catch(() => null);
      const mom = t.members.find((m) => m.root.name === 'tribe_' + (b.mother ?? '')) ?? t.members.find((m) => /woman/.test(m.root.name) && m.walker);
      const bone = mom?.root.getObjectByName(b.bone);
      if (g && bone && mom) {
        // bundle sized by its longest side (image-to-3D comes out ~1 m), centred, hung behind the upper back at rest pose,
        // then attached to the bone so it rides the walk; it faces the same way as the mother (face against her back)
        const V = THREE.Vector3, baby = g.scene.clone(true);
        baby.traverse((o) => { if ((o as THREE.Mesh).isMesh) (o as THREE.Mesh).castShadow = true; });
        const box = new THREE.Box3().setFromObject(baby), size = box.getSize(new V());
        baby.position.copy(box.getCenter(new V()).multiplyScalar(-1));
        const wrap = new THREE.Group(); wrap.name = 'tribe_baby'; wrap.add(baby); wrap.scale.setScalar((b.length ?? 0.5) / Math.max(size.x, size.y, size.z));
        t.group.add(wrap); t.group.updateMatrixWorld(true);
        const back = new V(0, 0, -1).applyQuaternion(mom.root.quaternion);   // people face +z
        wrap.position.copy(bone.getWorldPosition(new V())).addScaledVector(back, b.out ?? 0.12).add(new V(0, b.down ?? -0.2, 0));
        wrap.quaternion.copy(mom.root.quaternion); wrap.updateMatrixWorld(true);
        bone.attach(wrap); mom.carry = wrap;
      }
    }
    return t;
  }

  /** Ama (chapters that script her): null until she has streamed in */
  ama() { return this.members.find((m) => /^tribe_ama/.test(m.root.name)) ?? null; }
  /** change what a person is doing (cross-fade to the role's clip); chapters drive the root themselves (path cleared) */
  setRole(m: Member, role: Role, fade = 0.45) {
    const clip = this.motion?.animations.find((c) => CLIP[role].test(c.name)); if (!clip || m.k === undefined) return;
    const a = m.mixer.clipAction(fitClip(clip, m.k, m.rf)); if (a === m.act) return; a.reset().play(); if (m.act) m.act.crossFadeTo(a, fade, false); m.act = a; }
  update(dt: number, cam: THREE.Camera, terrain: Terrain) {
    for (const m of this.members) {
      const d = m.root.position.distanceTo(cam.position);
      m.root.visible = d < HIDE_AT; if (!m.root.visible) continue;
      if (m.lod1.length) { const far = d > LOD1_AT; for (const o of m.lod0) o.visible = !far; for (const o of m.lod1) o.visible = far; }
      m.acc += dt;
      const step = d > SLOW_AT ? 1 / 12 : 0;   // far people animate at 12 fps
      if (m.acc >= step) { m.mixer.update(m.acc); m.acc = 0; if (m.stoop) for (const o of m.stoop) o.b.quaternion.multiply(o.q); }
      if (m.path) {
        const tgt = m.path[(m.seg + 1) % m.path.length]; const p = m.root.position;
        this.tmp.set(tgt.x - p.x, 0, tgt.z - p.z); const L = this.tmp.length();
        if (L < 0.4) m.seg = (m.seg + 1) % m.path.length;
        else {
          const want = Math.atan2(this.tmp.x, this.tmp.z); let dy = want - m.root.rotation.y; dy = Math.atan2(Math.sin(dy), Math.cos(dy));
          m.root.rotation.y += dy * Math.min(1, dt * 3);
          p.x += Math.sin(m.root.rotation.y) * m.speed * dt; p.z += Math.cos(m.root.rotation.y) * m.speed * dt;
          p.y = terrain.heightAt(p.x, p.z);
        }
      }
    }
  }
}

// The mocap walk travels forward in its pelvis track; people that walk a path move their root instead, and every
// clip keeps the pelvis over its feet (ground-plane drift out, height kept so sits and crouches still go down).
// k = this body's rest pelvis height over the motion skeleton's: children get the hip heights of their own legs.
const stripped = new Map<string, THREE.AnimationClip>();
export function fitClip(clip: THREE.AnimationClip, k: number, restFingers = false) {
  const key = clip.name + '@' + k + (restFingers ? 'f' : ''); const c0 = stripped.get(key); if (c0) return c0;
  const c = clip.clone();
  // restFingers (scan-route band 21 Dec): CMU finger keys splay the fingers flat; these bodies carry a relaxed curl in
  // their REST pose, so the clip's finger tracks are dropped
  if (restFingers) c.tracks = c.tracks.filter((t) => !/(^|[./])(index|middle|ring|pinky|thumb)_0\d/.test(t.name));
  // rotations only (Ama face thread 20 Dec): the clip's per-bone translation tracks carry ANOTHER body's bone lengths;
  // on Ama they pulled the head into the shoulders (collar over the mouth, torn cheek). Pelvis/root keep translation.
  c.tracks = c.tracks.filter((t) => !/\.(position|scale)$/.test(t.name) || /(pelvis|root)\.position$/.test(t.name));
  // some takes open with the arms still swinging in from the arms-out bind pose, so every loop flashed it (walk: once
  // per 2.8 s). Those opening arm keys are replaced by a blend from the loop's last key to the first settled one
  for (const t of c.tracks) if (/(clavicle|upperarm|lowerarm|hand)_[lr]\.quaternion$/.test(t.name)) {
    const v = t.values = t.values.slice(), n = v.length / 4, at = (i: number) => new THREE.Quaternion(v[i * 4], v[i * 4 + 1], v[i * 4 + 2], v[i * 4 + 3]);
    let N = 0; for (let i = 1; i < Math.min(12, n - 1); i++) if (at(i - 1).angleTo(at(i)) > 0.14) N = i;
    if (N) { const from = at(n - 1), to = at(N); for (let i = 0; i < N; i++) from.clone().slerp(to, (i + 1) / (N + 1)).toArray(v, i * 4); }
  }
  // CMU takes turn the whole body (Idle_Talk faces ~180 deg off the root): take the clip's mean pelvis yaw about the
  // pelvis parent's up axis (local z under 'root') back out of pelvis rotation + position, so every clip faces forward
  const qt = c.tracks.find((t) => /pelvis\.quaternion$/.test(t.name));
  let yaw = 0;
  if (qt) {
    const q = new THREE.Quaternion(), f = new THREE.Vector3(); let sx = 0, sy = 0; const v = qt.values;
    // heading = where pelvis local +z points on the ground (rest pelvis (0.788,0,0,0.616) sends it to -y = forward): 0 at rest
    for (let i = 0; i < v.length; i += 4) { q.set(v[i], v[i + 1], v[i + 2], v[i + 3]); f.set(0, 0, 1).applyQuaternion(q); const h = Math.atan2(f.x, -f.y); sx += Math.sin(h); sy += Math.cos(h); }
    yaw = Math.atan2(sx, sy);
    const qc = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), -yaw);
    for (let i = 0; i < v.length; i += 4) { q.set(v[i], v[i + 1], v[i + 2], v[i + 3]).premultiply(qc); v[i] = q.x; v[i + 1] = q.y; v[i + 2] = q.z; v[i + 3] = q.w; }
  }
  for (const tr of c.tracks) if (/pelvis\.position$/.test(tr.name)) {
    // pelvis sits under 'root' (rotated -90 deg about x: Blender z-up), so its local z is HEIGHT and x/y are the ground
    // plane. Centre the ground-plane track on the rest pelvis (0, 0.046): some CMU sits sit 1 m off to one side.
    const v = tr.values; let mx = 0, my = 0; const n = v.length / 3;
    for (let i = 0; i < v.length; i += 3) { mx += v[i] / n; my += v[i + 1] / n; }
    const cy = Math.cos(-yaw), sy_ = Math.sin(-yaw);
    for (let i = 0; i < v.length; i += 3) { const x = v[i] - mx, y = v[i + 1] - my; v[i] = (cy * x - sy_ * y) * k; v[i + 1] = (sy_ * x + cy * y) * k + 0.046 * k; v[i + 2] *= k; }
  }
  stripped.set(key, c); return c;
}
