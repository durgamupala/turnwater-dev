import type { PlaceId } from './map';
/* What each part may use, in megabytes on the phone, everything counted (shapes, pictures, sound). 700 at any moment is the aim, 950 the stop. */
export const MEMORY = { aim: 700, stop: 950, program: 150, hands: 40, person: 45, /** Leo, Lina and six of Belmar */ crowd: 90, /** Jonas's five in S5 */ soldiers: 60, moves: 40, sound: 60, ui: 15, place: { kitchen: 90, street: 215, yard: 70, lane: 60, bridge: 60, air: 60 } as Record<PlaceId, number> };
/** triangles in the picture, draw calls, and time for one step (ms, on the slowed test machine: half of all, 95 of 100, never above) */
export const SPEED = { triangles: 350e3, draws: 160, step: [16, 33, 120] as const };
/** one person: triangles near, in the crowd, bones, largest picture */
export const PERSON = { near: 60e3, crowd: 9e3, bones: 90, picture: 1024 };
