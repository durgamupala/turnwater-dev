import type { Deed } from '../deeds';
import type { PlaceId } from '../map';
import type { SceneId } from '../scenes';
/* The one list of solid things. What is not on it does not exist: it is not drawn, nobody bumps into it, and the checks report it.
   Each place has its own file here and one owner. Grey boxes are made from it, the hard edges too, so a thing and its edge can never be two different sizes. */
export interface Thing {
  /** the name in the scene too: the mesh or group must carry it */ id: string;
  /** the middle of its foot */ x: number; z: number; /** its foot above the road, m. Left out: it stands on the ground or floor there */ y?: number; /** rotation.y */ turn?: number;
  /** wide (its own x), high, deep (its own z) */ size: [number, number, number];
  /** wall and heavy: never moves. move: a door, a lid. loose: can be taken, thrown or knocked over */ kind: 'wall' | 'heavy' | 'move' | 'loose';
  /** what can be done with it */ use?: Deed[];
  /** only in these scenes */ in?: SceneId[];
  /** belongs to this other thing and may lie inside its box: a drawer in its dresser */ of?: string;
  /** low, but nobody steps onto it: he walks round it */ step?: false;
  /** drawn but nobody bumps into it: lies on something, hangs high */ soft?: boolean;
  /** the camera and flying things pass over or through it: a rail, a chair */ thin?: boolean;
  /** a barrel, a ball */ round?: boolean;
  /** free: part of a building with eaves, gable or sill. Its box says where a body stops, not how big it is drawn; lab/inch_street/edges.cjs compares the two point by point */ shape?: 'free';
  /** how a `move` thing stands when it is open, one entry a leaf: turned about an upright edge at (x, z), or slid by (dx, dz). `wide`: of one leaf. Left out: a quarter turn about its west or north edge */ opens?: ({ x: number; z: number; turn: number; wide?: number } | { dx: number; dz: number })[];
  /** for whoever makes it */ note?: string;
}
export type Things = Record<PlaceId, Thing[]>;
/** shorthand: a wall from x0..x1, z0..z1, y0..y1 */
export const wall = (id: string, x0: number, x1: number, z0: number, z1: number, y0: number, y1: number, more: Partial<Thing> = {}): Thing => ({ id, x: (x0 + x1) / 2, z: (z0 + z1) / 2, y: y0, size: [x1 - x0, y1 - y0, z1 - z0], kind: 'wall', ...more });
/** marks the walls of a place out of doors as built, not boxed */
export const built = (l: Thing[]): Thing[] => l.map((t) => (t.kind === 'wall' ? { ...t, shape: 'free' } : t));
