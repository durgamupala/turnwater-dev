import type * as THREE from 'three';
import type { Eye } from '../foot/eye';
import type { Solid, Solids } from '../foot/solids';
import type { Thing } from './things/list';
import type { Place, Sound, Use } from './contract';
import type { Grey } from './grey';
import type { Hands, V3 } from './hands';
import type { PlaceId, Who } from './map';
import type { SceneId } from './scenes';
import type { Thumbs } from './thumbs';
/* What a scene may touch. The page makes it, fresh for each scene */
export interface Game {
  id: SceneId; t: number; h: Hands; thumbs: Thumbs; solids: Solids; edge: Map<string, Solid>; places: Map<PlaceId, Place>; people: Map<Who, Grey>; you: Grey; eye: Eye; cam: THREE.PerspectiveCamera; gl: THREE.WebGLRenderer; world: THREE.Scene; /** all that goes down when the kitchen goes up */ outside: THREE.Group; sound: Sound;
  /** somebody says a line; gives back how long it takes */ say: (line: string) => number; /** one after the other, each said once in this scene */ talk: (...lines: string[]) => void; /** nobody has anything more to say */ readonly quiet: boolean; /** who speaks just now */ readonly talker: Who | null; said: Set<string>;
  /** how fast things and people move: 1, in S5 a fortieth */ slow: number; /** the fastest You goes, m/s */ pace: number; /** 1 = the picture is in your own eyes, 0 = behind your shoulder */ own: number; /** where somebody calls from who is not here: from another street, out of a radio */ afar: THREE.Vector3 | null; dark: number; blink: number; /** no SEND yet */ noSend: boolean; /** nobody walks now */ /** your body is turned by the scene, not by the view */ led: boolean; still: boolean; goal: string | null; score: [number, number] | null; /** how hard what you hold pulls, 0..1 */ pull: number;
  /** somebody walks there round what stands in the way; true when there */ go: (who: Who, x: number, z: number, speed: number, dt: number, near?: number) => boolean; /** how much room somebody takes; below 0 none */ room: (who: Who, r: number) => void;
  /** a thing of the list, as it is drawn */ find: (id: string) => THREE.Object3D | undefined; open: (id: string, on: boolean, /** it stood so before he came */ now?: boolean) => void; title: (on: boolean) => void;
}
export interface Scene { /** where your hands go when they hold nothing that flies (later scenes) */ hands?: Record<'left' | 'right', THREE.Vector3 | null>; over: boolean; /** after this one another than its line says: it hangs on what you did */ next?: SceneId; step: (dt: number) => void; uses?: () => Use[]; /** what it brings along itself, for the list */ things?: () => Thing[]; /** plays by itself, through the same thumbs: for the checks */ robot: (dt: number, r: Fingers) => void; free?: () => void }
export type MakeScene = (g: Game) => Scene; /** a scene that brings its own people may take its time */ export type MakeSceneSlow = (g: Game) => Promise<Scene>;
/** two fingers for a robot */
export interface Fingers { press: (s: 'left' | 'right') => void; lift: (s: 'left' | 'right') => void; flick: (s: 'left' | 'right') => void; /** walks to this place; true when there */ to: (x: number, z: number, near?: number) => boolean; turn: (yaw: number) => boolean; deed: () => void; down: (s: 'left' | 'right') => boolean }
export const v3 = (p: V3) => `${p.x.toFixed(2)},${p.y.toFixed(2)},${p.z.toFixed(2)}`;
