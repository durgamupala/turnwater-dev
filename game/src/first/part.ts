import type { Input, P3, Shot, Sim } from './sim';
/* A PART: one piece of a mission in a file of its own. The rules in sim.ts (you, bullets, shells, men, hands) go on as always; a part says who is there, what is wanted and what happens when.
   Name it p_something, put it into sim.parts (m1/index.ts shows how), and go there with sim.start('p_something'). Whoever falls starts the same part again: start() must put everything back.
   What a part has to be drawn for lives in its own look file (m1/look_*.ts) and only reads what the rules say. */
export interface Offer { s: string; go: () => void }
export interface Part {
  start(S: Sim): void; step(S: Sim, dt: number, i: Input): void; /** the part is over or begins again */ end?(S: Sim): void;
  /** he stays down however far the stick is pushed: this part is about not being heard */ low?: boolean; /** he can't walk here */ still?: boolean; /** played through his own eyes, whatever camera he has chosen */ eyes?: boolean; /** his hands are empty */ bare?: boolean; /** he stays up where he is: no jump, no climbing off */ perch?: boolean; /** he can hold up his hand and stop things without a gun too */ palm?: boolean; /** which buttons are there, by their names in hud.ts; left out: all */ ui?: string[]; /** how hard a hit is, 1 = all of it */ hurt?: number; /** what fills his arms (you.full) isn't broad: he fits through narrow places with it */ slim?: boolean;
  /** a line beside the life bar */ note?(S: Sim): string; /** small signs over places in the world */ spots?(S: Sim): { p: P3; s: string }[];
  /** where a shell goes that he sends back; null = where he points */ target?(S: Sim, eye: P3, dir: P3, s: Shot): P3 | null; /** never where most of them stand */ only?: boolean;
  /** something has gone up here */ blast?(S: Sim, p: P3, mine: boolean): void;
}
/** what stays for later missions */
export interface Tale { /** mission 35: Two Mills bridge is neutral */ bridge?: boolean; /** mission 30: his own wagon, what it is built of */ wagon?: { name: string; paint: number; build: Record<string, string>; end: string }; /** mission 26: how many came off the island, and the quiet gun */ isle?: number; needle?: boolean; /** mission 20: how many of sixty carts came through */ salt?: number; talk?: 'sami' | 'luz'; seen?: number; out?: number; bolat?: 'shot' | 'let'; yerlan?: 'home' | 'lock'; roof?: boolean; /** mission 3: who came out of the valley */ three?: { sami: 'out' | 'late'; ajar: 'out' | 'stayed'; tomas: 'out' | 'dead'; spared: number; told: 'hand' | 'silent' }; /** the last night of mission 1: who stood at the gate */ gate?: 'in' | 'out'; /** mission 5: clean water in the town, the first white glove, and whom the Late took and nobody called back */ water?: boolean; glove?: boolean; taken?: string[] }
