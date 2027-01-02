import { usable, type Hunt, type Row } from '../usable';
import type { Answer } from '../answers';
import type { Sim } from '../sim';
import { sip } from '../sips';
import { uses } from '../m3/build';
import { ROWS as HOUSE } from '../m3/answers';
import { ground, PIERS, X } from './place';
import type { Isle } from './state';
/* The houses of the island are built like those of the valley (mission 3), but these people left an hour ago, with wet feet. */
const row = (r: Row, lines: string[], eat?: NonNullable<Row[4]>['eat']): Row => [r[0], r[1], lines, r[3], { ...r[4], eat }];
const ROWS: Record<string, Row> = {
  stove: row(HOUSE.stove, ['There’s dinner on it. Nobody’s coming back for it, so you eat it standing up. Much better.', 'The fire’s still in. You hold your wet feet to it, one at a time. Better.', 'Porridge, burnt at the bottom. The top’s all yours. Better.'], ['soup', '', 'soup']),
  table: row(HOUSE.table, ['A high-water mark for every spring since 1848. This one’s over the table.', 'The cat’s sitting under it, dry as a biscuit. It’ll be last aboard, and first ashore.', 'Three plates. One of them licked clean. The cat says nothing.']),
  stool: row(HOUSE.stool, ['You sit down and pour half a river out of your left boot. Better.', 'It floats a little already. You get up again.']),
  pew: row(HOUSE.pew, ['You sit for a moment. Through the floor you can hear the river.', 'Somebody’s left a hymn book open. “Shall we gather at the river.” Very funny.']),
  altar: row(HOUSE.altar, ['You light one. For the boat, mostly.', 'And one for whoever’s in the boat.']),
  hay: row(HOUSE.hay, ['Dry hay. You take off your coat, rub yourself down with it, and put the coat back on. Better.', 'A tin box, and in it the barn’s whole fortune.', 'The goat’s been here. There’s a bite out of everything.']), grave: HOUSE.grave };
export function things(S: Sim, M: Isle) { const piers = PIERS.map(([u, v, , , y]): Answer => ({ at: { x: X + u, y: Math.max(y, 0.3) + 0.3, z: v }, name: 'Pier', s: 'LOOK AT THE WATER', r: 1.7, say: ['There’s a stick with notches. Since this morning three more have gone under.', 'A hen house goes by, with the hens on the roof.', 'Somebody’s hat, on its way to the sea.'] }));
  const trees = (): Answer[] => M.place.trees.filter((t) => !t.gone && t.k === 1 && Math.hypot(t.x - S.you.x, t.z - S.you.z) < 7).map((t) => ({ at: { x: t.x, y: ground(t.x, t.z) + 1.3, z: t.z }, name: 'Apple tree', s: 'SHAKE IT', r: 1.6, snd: 'cloth', say: ['Three apples, and one of them hits you on the head. Better.', 'The last one on the tree. It was waiting for you. Better.'], go: () => { sip(S, { what: 'apple', done: () => { S.you.hp = Math.min(100, S.you.hp + 10); } }); S.ev.push({ k: 'dust', p: { x: t.x, y: t.y + 2, z: t.z }, n: 0.3 }); } }));
  /* on the side: what the people forgot when they ran */ const HUNT: Hunt = { at: 0, steps: [
    { k: 'table', s: 'A list on the table: “Goat. Clock. Grandmother. Grandmother’s teeth.” The last one isn’t ticked. She always puts them where it’s WARM.' }, { k: 'stove', s: 'In a cup on the stove: no teeth, but a note in a shaky hand. “Took them along to CHURCH, to sing. Left them on the seat again.”' },
    { k: 'pew', s: 'There they are, smiling at you from the pew. You wrap them up and say nothing to anybody. On the boat an old woman presses a whole apple cake on you, and bites into it first.' }], prize: () => { S.coins += 20; S.you.hp = 100; } };
  usable(S, 'p_26_', () => uses(S.solids).filter((t) => t.x > X - 400), ROWS, () => [...piers, ...trees()], ['p_26_ferry', 'p_26_raft', 'p_26_board', 'p_26_gloves'], HUNT); }
