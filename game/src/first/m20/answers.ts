import { usable, type Hunt, type Row, type Thing } from '../usable';
import type { Answer } from '../answers';
import { bed, trunk } from '../tent';
import type { Sim } from '../sim';
import { riverZ, X } from './place';
import type { Trek } from './state';
/* Sixty carts, sixty horses, and every one answers; the tents, the sacks and the fire up on the shelf; the ice. */
const ROWS: Record<string, Row> = {
  salt: ['Salt', 'TASTE IT', ['Salt. You knew that. You had to be sure.', 'You lick your finger. Now you want a drink, a loaf, and a different life.'], 'earth', { y: 1.1 }],
  wool: ['Wool', 'LEAN ON IT', ['You lean in, and it closes over you to the ears. Better.', 'A whole flock’s worth, and it still smells of every one of them. Better.'], 'cloth', { work: 2, hp: 15, y: 1.2 }],
  stoves: ['Stoves', 'OPEN A DOOR', ['Somebody’s hidden her savings in the oven. You count them, and put back all but three.', 'A cold stove on a cold road. It’s almost a joke.'], 'metal', { work: 1, coins: 3, y: 1.1 }],
  pots: ['Pots', 'KNOCK', ['It rings like a small church. All the horses look at you.', 'B flat. And the next one’s C.'], 'bell', { y: 1.1 }],
  pickles: ['Pickles', 'TAKE ONE', ['A gherkin as long as your hand. It bites back. Better.', 'You fish with two fingers, and catch an onion. Better.'], 'splash', { work: 1, eat: ['plum', 'plum'], hp: 18, y: 1.0 }],
  powder: ['Powder', 'SMELL IT', ['It smells of New Year and trouble. You step back, on tiptoe.'], 'cloth', { y: 1.0 }],
  hay: ['Hay', 'SEARCH IT', ['A hen looks out at you. She’s paid for her seat in eggs. You leave her to it.', 'You find the driver’s dinner. He’s seen you find it.'], 'cloth', { work: 1.2, eat: ['', 'bread'], hp: 12, y: 1.1, puff: 0.5 }],
  horse: ['Horse', 'STROKE IT', ['Warm as a stove, and better company.', 'It puts its whole nose in your pocket. There was a crumb in there.', 'It breathes on your hands until you can feel them again.', 'Its name’s on the collar: “No”.'], 'whinny', { y: 1.3, work: 1.2, hp: 4 }],
  sacks: ['Sacks', 'OPEN ONE', ['Our salt. They’ve written their own names on it already.', 'Our wool, too. You’d know it anywhere, it’s got Madi’s gloves in it.'], 'cloth', { work: 1, coins: 4, y: 0.8 }], crates: ['Crates', 'OPEN ONE', ['Tea, sugar, and eleven spoons. You pocket a lump of sugar for the horses.'], 'wood', { work: 1, coins: 4, y: 0.8 }],
  tent: ['Camp bed', 'LIE DOWN', ['You lie down on your enemy’s bed. It’s no softer than yours. Better.', 'Under the pillow there’s a list: “Salt for Mother. Salt for Aunt. Salt for the cow.”'], 'cloth', { work: 2.8, hp: 30, y: 0.55 }], trunk: ['Trunk', 'OPEN IT', ['Fishing hooks, in order of size, and the smallest one’s for fish.', 'A letter home: “Dear all, we’re catching carts.”'], 'wood', { work: 1, coins: 6, y: 0.5 }],
  wood: ['Firewood', 'PUT ONE ON', ['You put a log on their fire. It’s only polite. It’s only warm.'], 'wood', { y: 0.5, work: 1 }], fire: ['Fire', 'WARM UP', ['Your fingers come back one at a time. Better.', 'Their kettle’s on. You drink their tea. Better.'], 'campfire', { work: 2, eat: ['', 'tea'], hp: 30, y: 0.4 }] };
export function things(S: Sim, M: Trek) { const camp = (): Thing[] => M.place.camp.flatMap((c): Thing[] => { const t = { ...c, turn: 0 }; return c.k === 'tent' ? [{ k: 'tent', ...bed(t) }, { k: 'trunk', ...trunk(t) }] : [{ ...c }]; });
  const carts = (): Thing[] => M.carts.filter((c) => c.on && !c.lost && c.up < 0.1 && c.v < 0.05 && !c.burn && !c.wall && Math.abs(c.x - S.you.x) < 12).flatMap((c) => { const n = Math.sin(c.yaw), k = Math.cos(c.yaw), l: Thing[] = [{ n: c.n, k: c.cargo, x: c.x, y: c.y, z: c.z, hx: 0.9, hz: 1.5, h: 1.4, turn: c.yaw }]; if (c.horse) l.push({ n: c.n, k: 'horse', x: c.x + n * 2.72, y: c.y, z: c.z + k * 2.72, hx: 0.36, hz: 1.1, h: 1.6, turn: c.yaw }); return l; });
  const ice = (): Answer[] => { const y = S.you, u = y.x - X, z = riverZ(u); if (u < -80 || u > 640 || Math.abs(y.z - z) > 2.2) return []; const v = Math.round(u / 8) * 8 + 1; return [{ at: { x: X + v, y: y.y + 0.25, z: riverZ(v) }, name: 'Ice', s: 'LOOK DOWN', r: 2, snd: 'crack', say: ['A trout looks up at you. It’s thinking the same thing.', 'Dark water, going somewhere without you.', 'Your own face, and a leaf where the nose should be.'] }]; };
  /* on the side: one of the sixty horses won't go */ const HUNT: Hunt = { at: 0, steps: [
    { k: 'horse', s: 'This one stamps. There’s no blanket under the harness, and the driver says: “Somebody’s pinched it. Somebody who feels the cold.” Look in the WOOL.' }, { k: 'wool', s: 'A boy’s asleep in the wool, under a horse blanket. He sits up. “I’ll give it back if you find me something to eat.” PICKLES, then, or whatever there is in that barrel.' },
    { k: 'pickles', s: 'You bring him three, he brings you the blanket, and the horse breathes out like a bellows. It follows you with its eyes for the rest of the road. So does the boy.' }], prize: () => { S.coins += 20; S.you.hp = 100; S.you.energy = 1; } };
  usable(S, 'p_20_', () => [...carts(), ...camp()], ROWS, () => ice(), ['p_20_count', 'p_20_sled', 'p_20_thaw', 'p_20_roofs', 'p_20_fall'], HUNT); }
