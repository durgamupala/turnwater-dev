import * as THREE from 'three';
import { CAMP } from '../world/camp';
import type { Terrain } from '../world/terrain';
import type { FightChapter, Unit } from './fight';

// Where a fight happens and what is at stake. FightChapter owns the rules (strike, dodge, Freeze, Rewind, Hollow,
// Echoes, HUD); an Arena owns the ground, the waves, the words and any set piece. A seeded run = { ...valleyArena(t), id, waves }.
export type Kind = 'runner' | 'brute' | 'snatcher' | 'thrower' | 'alpha' | 'rival';
export type Spawn = { k: Kind; side: number; at: number };   // who, from which spawn point, seconds after the wave starts
/** 'r:0:0.5 b:2:3' = a runner from side 0 at 0.5 s, a brute from side 2 at 3 s (r runner, b brute, s snatcher, t thrower) */
export const wave = (s: string): Spawn[] => s.split(' ').map((it) => { const [k, side, at] = it.split(':'); return { k: ({ r: 'runner', b: 'brute', s: 'snatcher', t: 'thrower', a: 'alpha' } as Record<string, Kind>)[k], side: +side, at: +at }; });

export interface Arena {
  id: string;                                  // the scene id sent with tw:complete
  start: THREE.Vector3; face: THREE.Vector3;   // where each wave starts you, and what you look at first
  ground(x: number, z: number): number;        // world height underfoot
  /** keep a body on the arena: move p back in place; from = where it stood last frame (the player only) */
  clamp?(p: THREE.Vector3, from?: THREE.Vector2): void;
  spawns: THREE.Vector3[]; waves: Spawn[][];
  ember: THREE.Vector3 | null; escape: number; // what Snatchers want (null = nothing to steal) and how far they must carry it
  player: { file: string; fallback?: string; stoop?: string; weapon: string; weaponSize: number; dress?(root: THREE.Object3D): void; hold?(root: THREE.Object3D, weapon: THREE.Object3D): void };
  pulse?(f: FightChapter): boolean;            // FREEZE is the answer right now: its button beats
  leash?: { c: THREE.Vector3; r: number };     // the player stays within r of c (lifted while a Snatcher carries the ember)
  forgiving?: boolean;                         // true = falling always loops (never a lost fight)
  lines: { open: string; wave(n: number): string; held(n: number): string; spawned?(k: Kind, wave: number, nth: number): [string, number] | null; won: string[]; lost: string[] };
  view?(): { back: number; right: number };    // the camera's place behind you (3.6 m back, 0.55 m right)
  lens?(p: THREE.Vector3): void;               // keep the camera out of walls and rails: move p in place
  // set pieces (all optional)
  files?: string[];                            // more people glbs to load (a crowd, a boss)
  hud?(f: FightChapter): string | null;        // the top line, instead of 'WAVE n OF m'
  waveStart?(f: FightChapter, n: number): void;
  update?(f: FightChapter, dt: number, dtReal: number): void;
  waveOver?(f: FightChapter): boolean;         // asked once every Hollow of the wave is down; false = the wave goes on
  freeze?(f: FightChapter): boolean;           // true = the arena took this Freeze (a falling tram, a boss who shrugs it off)
  aim?(f: FightChapter): THREE.Vector3 | null; // something to strike at when no Hollow is near
  struck?(f: FightChapter, x: number, z: number, yaw: number, byEcho: boolean): number;   // a swing landed on arena things: hits
  lives?: number;                              // falls allowed before the fight is lost (3 if not said)
  noFold?: boolean;                            // true = the last wave does not bring your last fight back as an Echo
  onRewind?(f: FightChapter): boolean;         // REWIND pressed while you stand: true = the arena took it (a battle line)
  shot?(f: FightChapter, camera: THREE.PerspectiveCamera): boolean;   // a camera of its own (an opening), after yours is placed
  bot?(f: FightChapter, skill: number, rnd: () => number): void;      // the test bot's extra decisions
  onStrike?(f: FightChapter): void;            // you began a swing
  onDodge?(f: FightChapter): void;             // you began a dash
  lethal?(f: FightChapter, u: Unit): boolean;  // a killing blow landed on u; true = it lives on
  ending?(f: FightChapter, won: boolean): boolean;   // true = the arena plays its own ending and fires tw:complete
}

/** the Hollow Night: the band's camp, three wood edges, the ember in the pit */
export function valleyArena(terrain: Terrain): Arena {
  // three wood edges round the camp: the nearest wooded ground 30-60 m out in three directions
  const spawns: THREE.Vector3[] = [];
  for (let s = 0; s < 3; s++) { const best = new THREE.Vector3(); let bs = -1;
    for (let a = -0.5; a <= 0.5; a += 0.1) for (let d = 30; d <= 60; d += 3) { const an = s * 2.1 + 0.6 + a, x = CAMP.x + Math.cos(an) * d, z = CAMP.z + Math.sin(an) * d;
      if (terrain.waterAt(x, z) > terrain.heightAt(x, z) - 0.05) continue; const w = terrain.coverAt(x, z).woods - d * 0.004; if (w > bs) { bs = w; best.set(x, terrain.heightAt(x, z), z); } }
    spawns.push(best); }
  // sides 3-5: the edge of the firelight, 12 m out, so the first Hollow are on you within two seconds (review 22 Dec)
  for (let s = 0; s < 3; s++) { const an = s * 2.1 + 0.6 + 1.05, x = CAMP.x + Math.cos(an) * 12, z = CAMP.z + Math.sin(an) * 12; spawns.push(new THREE.Vector3(x, terrain.heightAt(x, z), z)); }
  return {
    // you start 4 m behind the fire, looking over it at the firelight edge the first Hollow step out of (launch gate 22 Dec: fire and attackers in the opening frame)
    id: 'f1', start: new THREE.Vector3(CAMP.x - (spawns[3].x - CAMP.x) / 3, 0, CAMP.z - (spawns[3].z - CAMP.z) / 3), face: spawns[3], ground: (x, z) => terrain.heightAt(x, z), spawns,
    waves: [
      wave('r:3:0.3 r:4:0.9 r:0:4 r:1:5.5 r:5:8 r:2:9'),                                       // on you at once: two out of the dark at the firelight's edge
      wave('r:1:0.5 r:2:0.9 t:0:2 s:0:4 r:1:6 r:2:6.5 t:1:9 r:0:11'),                          // a thrower keeps off; a Snatcher runs for the fire
      wave('b:3:0.5 r:1:1 r:2:1.5 t:2:3 s:1:5 r:0:7 r:2:9 t:0:12 s:2:14 a:4:17'),  // armoured brutes (Freeze, then hit), then the Unturner's champion
    ],
    ember: new THREE.Vector3(CAMP.x, terrain.heightAt(CAMP.x, CAMP.z) + 0.22, CAMP.z), escape: 34, leash: { c: new THREE.Vector3(CAMP.x, 0, CAMP.z), r: 14 },
    player: { file: 'david_d16i_lod0.glb', fallback: 't_man4.glb', stoop: 'Head:x:-8', weapon: 'hand_axe', weaponSize: 0.2 },   // David d16i (people factory 22 Dec); t_man4 if the private scan file is missing
    lines: {
      // the Unturner's voice at wave starts (direction review 22 Dec: put the rival on screen in words)
      open: 'THE HOLLOW ARE COMING FOR THE FIRE\n\u201cFIRE WAS NEVER MEANT TO BE YOURS.\u201d', wave: (n) => (n === 1 ? 'WAVE 1. STRIKE THEM DOWN' : n === 2 ? 'WAVE 2\n\u201cEVERY TIME YOU FALL, I LEARN.\u201d' : `WAVE ${n}\n\u201cI UNMADE A CITY IN THE SKY. YOU ARE ONE FIRE.\u201d`), held: (n) => `WAVE ${n} HELD`,
      spawned: (k, w, nth) => k === 'alpha' ? ['THE UNTURNER SENT HIS CHAMPION. FREEZE IT. HIT IT.', 3] : k === 'snatcher' ? ['A SNATCHER IS GOING FOR THE FIRE', 2.4] : k === 'brute' && w === 3 && nth === 1 ? ['A BRUTE. AXES BOUNCE OFF IT: FREEZE IT FIRST', 2.8]
        : k === 'thrower' && w === 2 && nth === 3 ? ['A THROWER. DODGE THE SHARDS', 2.2] : null,
      won: ['The fire held.', 'The Hollow went back into the dark between moments.'], lost: ['The Hollow took the fire.', 'Somewhere, a winter without it begins.'],
    },
  };
}
