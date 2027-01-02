import { usable, type Hunt, type Row } from '../usable';
import type { Answer } from '../answers';
import type { Sim } from '../sim';
import { sip } from '../sips';
import { uses } from './build';
import { HOUSES, riverX, X } from './map';
import type { State } from './state';
/* What stands about in the valley and answers. Cupboards, drawers, chests and beds are the game's own (play.ts); these are all the other things. */
export const ROWS: Record<string, Row> = {
  stove: ['Stove', 'WARM UP', ['The stove’s still warm. They went in the middle of cooking. Better.', 'You hold your hands over it until they’re yours again. Better.', 'Soup, in the pot at the back. You eat it standing. Much better.'], 'campfire', { work: 1.6, eat: ['', '', 'soup'], hp: 20, y: 0.95, puff: 0.25 }],
  table: ['Table', 'LOOK UNDER', ['Somebody’s carved a height chart into the leg. They’d got to one metre ten.', 'Crumbs, a button, and a cat who isn’t coming out for you.', 'A letter, half written. “Dear Mother, nothing ever happens here.”', 'Stuck underneath with wax: a key to nothing in this house.'], 'wood', { work: 0.8, coins: 2, y: 0.7 }],
  stool: ['Stool', 'SIT DOWN', ['You sit for exactly as long as it takes to wish you hadn’t. Better.', 'It’s got three good legs. You’ve got two. Between you it works. Better.'], 'wood', { work: 2.4, hp: 12, y: 0.5 }],
  pew: ['Pew', 'SIT DOWN', ['You sit. It’s as hard as you remember. Better.', 'Under the seat somebody’s scratched: “still going on at noon”.', 'You close your eyes for a moment. The storm breathes. So do you.'], 'wood', { work: 2.4, hp: 12, gap: 4, y: 0.7 }],
  altar: ['Candles', 'LIGHT ONE', ['You light one. You don’t say who for.', 'You light another. It leans towards the storm, and stays lit.', 'A third. That’s one more than you can afford, and nobody minds.'], 'tick', { work: 1.2, y: 1.15 }],
  hay: ['Hay', 'SEARCH IT', ['A hen’s been using it. Beside it the farmer’s jug of milk, kept cool. Better.', 'You put an arm in up to the shoulder. Hay, all the way.', 'Somebody’s hidden a purse in it.', 'A pitchfork, points up. You’re glad you didn’t jump.'], 'cloth', { work: 1.3, eat: ['milk', '', '', ''], hp: 8, coins: 3, y: 0.95, puff: 0.5 }],
  grave: ['Stone', 'READ IT', ['“Here lies Old Kaspar. He said he’d be back.”', '“Two wives and a mule. He misses the mule.”', '“She was always early.”', 'Rain’s taken the name. Somebody’s left fresh flowers all the same.', '“I told you that roof wouldn’t hold.”'], 'stone', { gap: 5, y: 0.7 }],
  cart: ['Cart', 'SEARCH IT', ['Under the straw: a sausage somebody meant to come back for. Better.', 'One shoe, a birdcage, a clock. People take odd things when they run.', 'A tin with a few coins, and a list of who’s owed what.'], 'wood', { work: 1.2, eat: ['bread', '', ''], hp: 15, coins: 4, y: 0.95 }] };
export function things(S: Sim, M: State) { const hand: Answer[] = [], mill = HOUSES[0]; void mill;
  const beasts = (): Answer[] => M.beasts.filter((b) => b.k === 'horse' && b.go === 'graze' && !M.ride).map((b) => ({ at: { x: b.x, y: b.y + 1.35, z: b.z }, name: 'Horse', s: 'STROKE IT', r: 1.9, snd: 'whinny', say: ['She leans on you with her whole head. It’s a lot of head.', 'He goes through your pocket, finds nothing, and forgives you.'], up: 0.6 }));
  const river = (): Answer[] => { const y = S.you, x = riverX(y.z), e = y.x < x ? -1 : 1; if (Math.abs(y.z) < 4 || Math.abs(Math.abs(y.x - x) - 5.4) > 1.6) return []; return [{ at: { x: x + e * 4.4, y: y.y + 0.35, z: Math.round(y.z / 6) * 6 + (y.z - Math.round(y.z / 6) * 6) * 0.9 }, name: 'River', s: 'DRINK', r: 2.2, snd: 'splash', say: ['Cold enough to hurt your teeth. Better.', 'It tastes of stones and mountains. Better.'], go: () => { sip(S, { what: 'water', done: () => { S.you.hp = Math.min(100, S.you.hp + 10); } }); } }]; };
  /* the miller's three notes: an easy riddle each, and something at the end that helps */ const HUNT: Hunt = { at: 0, free: () => M.ring.i < 4, steps: [
    { k: 'table', s: 'A note under the table: “To my sons, who never look anywhere. 1: The biggest bread basket in the valley stands in a field and is eaten by cows.” HAY, then.' },
    { k: 'hay', s: 'A second note, in the hay: “2: Two wheels, two shafts, and today it’s going nowhere.” A CART.' },
    { k: 'cart', s: 'Under the seat of the cart, the miller’s tin: thirty coins, and “3: Well done. Now wash your hands.” Nobody stops you laughing. Better.' }], prize: () => { S.coins += 30; S.you.hp = 100; S.you.energy = 1; M.fast = 60; } }; { const reset = M.reset.bind(M); M.reset = () => { reset(); HUNT.at = 0; }; }
  usable(S, 'p_3_', () => uses(S.solids).filter((t) => t.x > X - 400), ROWS, () => [...hand, ...beasts(), ...river()], ['p_3_float', 'p_3_count', 'p_3_storm', 'p_3_ride', 'p_3_river', 'p_3_yard'], HUNT); }
