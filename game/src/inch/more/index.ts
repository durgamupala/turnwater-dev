import type { Ground } from '../../audio/steps';
import type { MakePlace } from '../contract';
import type { MakeScene, MakeSceneSlow } from '../game';
import { LINES, type Line } from '../lines';
import { SPOTS, WAYS, type P2, type PlaceId, type Spot, type Who } from '../map';
import { PLACE, SCENE } from '../parts';
import { OUTDOORS } from '../places/light';
import { ORDER, SCENES, type SceneId, type SceneInfo } from '../scenes';
import { THINGS, type Thing } from '../things';
import { WHO } from '../ui/glass';
import { addWords } from '../ui/words';
import { more as a } from './s08_14'; import { more as b } from './s15_20'; import { more as c } from './s21_28'; import { more as d } from './last';
/* THE SCENES AFTER S7. Four builders, one list each; nobody touches the shared files for a new scene. How: more/README.md */
type By<T> = Partial<Record<SceneId, T>>;
export interface More {
  /** one entry a scene, in the order they are played, as in scenes.ts. `next` = the scene after it */ scenes: By<SceneInfo>;
  /** where everybody stands when it begins, as SPOTS in map.ts; `you` is a must */ spots: By<Partial<Record<Who, Spot>>>;
  /** the scene itself */ make: By<() => Promise<{ make: MakeScene | MakeSceneSlow }>>;
  /** the walk for the thin line on the ground */ ways?: By<P2[]>;
  /** what is said, as in lines.ts: 'S8.maia.1': { who: 'maia', en: '...', in: { ar: '...', ... } } */ lines?: Record<string, Line>;
  /** names of new speakers as they stand over the words: x_nora: 'Nora' */ names?: Partial<Record<Who, string>>;
  /** new words on the screen (goals, buttons, names): English|ar|zh|es|fr|pt|hi|bn|mr|te|ta|gu, one a line */ words?: string;
  /** new places, named x_train and so on, and their solid things */ places?: Partial<Record<PlaceId, () => Promise<{ make: MakePlace }>>>; things?: Partial<Record<PlaceId, Thing[]>>;
  /** where one walks out of doors: x0, x1, z0, z1 */ walked?: By<[number, number, number, number]>; /** what one walks on */ ground?: By<Ground>; /** the light, as in places/light.ts */ outdoors?: Partial<typeof OUTDOORS>;
}
export function join(walked: More['walked'] & object, ground: More['ground'] & object): void {
  for (const m of [a, b, c, d]) {
    for (const s of Object.keys(m.scenes) as SceneId[]) if (!ORDER.includes(s)) ORDER.push(s);
    Object.assign(SCENES, m.scenes); Object.assign(SPOTS, m.spots); Object.assign(SCENE, m.make); Object.assign(WAYS, m.ways); Object.assign(LINES, m.lines); Object.assign(WHO, m.names); Object.assign(PLACE, m.places); Object.assign(THINGS, m.things); Object.assign(OUTDOORS, m.outdoors); Object.assign(walked, m.walked); Object.assign(ground, m.ground); if (m.words) addWords(m.words);
  }
  /* where one list stops the next one goes on; the two endings are the end */ const all = [a, b, c, d].map((m) => Object.keys(m.scenes) as SceneId[]).filter((q) => q.length); for (let i = 0; i < all.length - 1; i++) for (const s of all[i]) if (!SCENES[s].next) SCENES[s].next = all[i + 1][0];
  const after = ORDER[ORDER.indexOf('S7') + 1]; if (after) SCENES.S7.next = after;
  /* one part of the story at a time: INCH_TO (or ?to=S11) is the last scene in this copy */ const to = ((globalThis as { INCH_TO?: string }).INCH_TO ?? new URLSearchParams(location.search).get('to')) as SceneId | null; if (to && ORDER.includes(to)) { ORDER.length = ORDER.indexOf(to) + 1; SCENES[to].next = null; }
}
