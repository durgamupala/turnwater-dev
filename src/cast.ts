import * as THREE from 'three';
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js';
import { gltf, asset } from './loader';

// Veyra's people: Quaternius Universal Base Characters + Modular Outfits (CC0), built by tools/art/people_q.py, all on
// one 65-joint skeleton. One shared motion library (Universal Animation Library 1+2, CC0 motion capture) drives every
// body: rotations only, plus the pelvis, so each body keeps its own proportions.
export type CastName = 'walker' | 'ama' | 'unturner' | 'kel' | 'toma' | 'senn' | 'ira';
export const BAND: CastName[] = ['kel', 'senn', 'toma', 'ira'];

// game pose -> motion clip
export const CLIPS: Record<string, string> = {
  idle: 'Idle_Loop', walk: 'Walk_Loop', jog: 'Jog_Fwd_Loop', run: 'Sprint_Loop', brace: 'Crouch_Idle_Loop', crouch: 'Crouch_Fwd_Loop',
  cheer: 'Dance_Loop', yes: 'Yes', point: 'Idle_Talking_Loop', talk: 'Idle_Talking_Loop', carry: 'Walk_Carry_Loop', work: 'Farm_Harvest',
  fix: 'Fixing_Kneeling', sit: 'Sitting_Idle_Loop', power: 'Spell_Simple_Idle_Loop', cast: 'Spell_Simple_Shoot', arms: 'Idle_FoldArms_Loop',
  no: 'Idle_No_Loop', lantern: 'Idle_Lantern_Loop', hit: 'Hit_Chest', fall: 'Death01', getup: 'LayToIdle', push: 'Push_Loop', chop: 'TreeChopping_Loop',
  pick: 'PickUp_Table', throw: 'OverhandThrow', roll: 'Roll', jump: 'Jump_Loop', slide: 'Slide_Loop',
};

const LOOPS = new Set(['work', 'fix', 'yes']);
let motion: Promise<THREE.AnimationClip[]> | null = null;
export function loadMotion() {
  if (!motion) motion = gltf().loadAsync(asset('models/people/motion.glb')).then((g) => g.animations.map((c) => {
    // the mocap root stays put: no drift, the game moves the body
    c.tracks = c.tracks.filter((t) => !t.name.startsWith('root.'));
    return c;
  }));
  return motion;
}
const bodies = new Map<string, Promise<THREE.Group>>();
function loadBody(name: CastName) {
  if (!bodies.has(name)) bodies.set(name, gltf().loadAsync(asset(`models/people/${name}.glb`)).then((g) => g.scene));
  return bodies.get(name)!;
}

export type Actor = {
  body: THREE.Object3D; mixer: THREE.AnimationMixer; acts: Record<string, THREE.AnimationAction>;
  pose: string; play(pose: string, fade?: number): void; update(dt: number): void; speed(pose: string, s: number): void;
};

// One person, dressed and moving. Poses cross-fade; one-shot clips hold their last frame.
export async function makeActor(name: CastName, opts: { tint?: number; scale?: number } = {}): Promise<Actor> {
  const [src, clips] = await Promise.all([loadBody(name), loadMotion()]);
  const body = cloneSkinned(src); if (opts.scale) body.scale.setScalar(opts.scale);
  body.traverse((o) => {
    const m = o as THREE.SkinnedMesh; if (!m.isMesh) return;
    m.castShadow = true; m.receiveShadow = true; m.frustumCulled = false;
    const mats = (Array.isArray(m.material) ? m.material : [m.material]).map((mm) => {
      const c = (mm as THREE.MeshStandardMaterial).clone();
      if (/Hood|Hair|Eyebrow/i.test(c.name) || /Hood|Hair|Eyebrow/i.test(m.name)) c.side = THREE.DoubleSide;
      if (opts.tint !== undefined && !/Hair|Eye|Superhero|Regular/i.test(c.name)) c.color.multiply(new THREE.Color(opts.tint));
      c.envMapIntensity = 0.9;
      return c;
    });
    m.material = Array.isArray(m.material) ? mats : mats[0];
  });
  const mixer = new THREE.AnimationMixer(body);
  const acts: Record<string, THREE.AnimationAction> = {};
  const byName = new Map(clips.map((c) => [c.name, c]));
  for (const [pose, clipName] of Object.entries(CLIPS)) {
    const c = byName.get(clipName); if (!c) continue;
    const a = mixer.clipAction(c);
    // work clips repeat (gathering, mending); true one-shots hold their last frame
    if (!/_Loop$/.test(clipName) && !LOOPS.has(pose)) { a.setLoop(THREE.LoopOnce, 1); a.clampWhenFinished = true; }
    acts[pose] = a;
  }
  let pose = '';
  const actor: Actor = {
    body, mixer, acts, get pose() { return pose; }, set pose(p: string) { actor.play(p); },
    play(p: string, fade = 0.25) {
      if (p === pose || !acts[p]) return;
      const next = acts[p], prev = acts[pose];
      next.reset(); next.setEffectiveWeight(1); next.play();
      if (prev) { // match the footfall phase between walk-like loops so feet never skip
        if (/walk|jog|run|carry/.test(pose) && /walk|jog|run|carry/.test(p)) next.time = (prev.time / prev.getClip().duration) * next.getClip().duration;
        prev.crossFadeTo(next, fade, false);
      }
      pose = p;
    },
    speed(p: string, s: number) { if (acts[p]) acts[p].timeScale = s; },
    update(dt: number) { mixer.update(dt); },
  };
  actor.play('idle', 0);
  return actor;
}
