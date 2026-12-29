import type { MakePlace } from './contract';
import type { MakeScene, MakeSceneSlow } from './game';
import type { PlaceId } from './map';
import type { SceneId } from './scenes';
/* What has been handed in and passed the checks. Whatever is missing here stands there in grey. Lead only */
export const PLACE: Partial<Record<PlaceId, () => Promise<{ make: MakePlace }>>> = { kitchen: () => import('./places/kitchen'), air: () => import('./places/air'), yard: () => import('./places/yard'), lane: () => import('./places/lane'), bridge: () => import('./places/bridge'), street: () => import('./places/street') };
/** handed in, not yet passed: only seen with ?try in the address */
export const TRY: typeof PLACE = {};
export const SCENE: Partial<Record<SceneId, () => Promise<{ make: MakeScene | MakeSceneSlow }>>> = { S1: () => import('./scenes/s1'), S2: () => import('./scenes/s2'), S3: () => import('./scenes/s3'), S4: () => import('./scenes/s4'), S5: () => import('./scenes/s5'), S6: () => import('./scenes/s6'), S7: () => import('./scenes/s7') };
