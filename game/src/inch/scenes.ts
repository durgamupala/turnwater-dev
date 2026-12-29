import type { PlaceId } from './map';
/* The seven scenes. Each can be started by itself: inch.html?scene=S3. `load` is all that is in memory while it plays; what is not in the list is thrown away before. */
export type SceneId = 'S1' | 'S2' | 'S3' | 'S4' | 'S5' | 'S6' | 'S7';
export interface SceneInfo { name: string; day: number; hour: string; load: PlaceId[]; goal: string | null; begins: string; ends: string; next: SceneId | null; minutes: number; /** people the scene brings itself: the page makes no figure for them */ own?: string[] }
export const SCENES: Record<SceneId, SceneInfo> = {
  S1: { name: 'The shell', day: 1, hour: 'morning, sun from the window side', load: ['kitchen'], goal: null, begins: 'black, a kettle; your own eyes, knife and bread', ends: 'you go out by the front door', next: 'S2', minutes: 2.2 },
  S2: { name: 'Belmar at war', day: 1, hour: 'morning, sun low between the roofs', load: ['street'], goal: 'Go to the workshop', begins: 'on your doorstep, Maia at your sleeve', ends: 'you step into the workshop yard', next: 'S3', minutes: 1.5, own: ['leo', 'lina', 'armbands', 'ladder1', 'ladder2', 'guard1', 'guard2'] },
  S3: { name: 'Three-ball', day: 1, hour: 'morning, sun in the yard', load: ['yard'], goal: 'Catch what they throw', begins: 'Theo sees you', ends: 'after the soup, when you leave the yard or take the soup', next: 'S4', minutes: 2.3 },
  S4: { name: 'Up we go', day: 2, hour: 'evening, one lamp', load: ['kitchen', 'air'], goal: 'Hold it with both hands', begins: 'four bowls on the table', ends: 'the kitchen stands on the ground again', next: 'S5', minutes: 1.3 },
  S5: { name: 'Three shots', day: 3, hour: 'grey morning, no sun', load: ['lane'], goal: null, begins: 'four people carrying planks', ends: 'Jonas: I don\u2019t know which', next: 'S6', minutes: 1.3 },
  S6: { name: 'Carrying Theo', day: 3, hour: 'the same', load: ['lane'], goal: 'Take him home', begins: 'your hands under his shoulders', ends: 'through the workshop door', next: 'S7', minutes: 0.7 },
  S7: { name: 'The letter', day: 4, hour: 'early, mist', load: ['bridge'], goal: 'Read it', begins: 'Adam holds out the envelope', ends: 'black, the title, two footsteps', next: null, minutes: 0.7 },
};
export const ORDER = Object.keys(SCENES) as SceneId[];
