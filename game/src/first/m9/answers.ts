import { usable, type Hunt, type Row, type Thing } from '../usable';
import type { Answer } from '../answers';
import type { Sim } from '../sim';
import { X } from './place';
import type { Hill } from './state';
/* What stands about in the ruins, the dugout, on the hill and inside the giant, and answers when one touches it. */
const ROWS: Record<string, Row> = {
  crate: ['Crate', 'LIFT THE LID', ['Shell cases, packed in straw. Somebody’s drawn a smiling face on each one.', 'Tinned pears. You eat one tin with your fingers. Better.', 'Empty. At the bottom it says: “If you can read this, it’s empty.”', 'Forty left gloves. The right ones went to the other hill.', 'A chess set with a potato for a king.'], 'wood', { work: 1.2, coins: 3, eat: ['', 'plum', '', '', ''], hp: 6, y: 0.5, gap: 4 }],
  barrel: ['Barrel', 'DRINK', ['Rain water, with a leaf in it. Better.', 'You put your whole head in. Much better.'], 'splash', { eat: ['water', 'water'], hp: 12, y: 0.9, work: 1 }],
  bucket: ['Bucket', 'LOOK IN', ['Half full, and the sky’s in it. It shakes once, far off, every noon.'], 'water', { y: 0.35 }],
  cart: ['Cart', 'SEARCH IT', ['Roof tiles, and under them a loaf. Hard as the tiles. You eat it anyway. Better.', 'Nothing but tiles now.'], 'wood', { work: 1.3, eat: ['bread', ''], hp: 15, coins: 4, y: 0.95 }],
  chair: ['Chair', 'SIT DOWN', ['It’s still warm. You get up again quickly.', 'You sit for a moment. Somebody’s carved a stroke into the arm for each noon.'], 'wood', { work: 2, hp: 8, y: 0.5 }],
  box: ['Box', 'LOOK IN', ['Letters that were never sent. You leave them in their order.', 'Candles, string, and a list of whose turn it is to wash up.'], 'paper', { work: 1, coins: 3, y: 0.4 }],
  lantern: ['Lantern', 'TURN IT UP', ['A little more light. A moth says thank you.', 'And down again. Oil doesn’t grow on hills.'], 'tick', { y: 0.2 }],
  light: ['Searchlight', 'SWING IT', ['It turns with one finger. Whoever oiled it loved it.', 'The glass is as wide as your arms. You see yourself in it, upside down.'], 'metal', { y: 1.1, gap: 3 }] };
const SIZE: Record<string, [number, number, number]> = { crate: [0.5, 0.33, 0.5], barrel: [0.3, 0.3, 0.9], bucket: [0.15, 0.15, 0.3], cart: [0.75, 1.5, 1.1], chair: [0.22, 0.22, 0.5], box: [0.3, 0.2, 0.35], lantern: [0.1, 0.1, 0.25], light: [0.5, 0.5, 1.4] };
export function things(S: Sim, M: Hill) { const P = M.place.props.filter((p) => SIZE[p.k] && p.id !== 'telephone').map((p): Thing => { const [hx, hz, h] = SIZE[p.k]; return { k: p.k, x: p.x, y: p.y, z: p.z, hx, hz, h, turn: p.a }; }), tops = P.filter((p) => !P.some((q) => q !== p && q.k === p.k && Math.hypot(q.x - p.x, q.z - p.z) < 0.3 && q.y > p.y));
  /* the lamps that hang in the giant belong to nobody */ const more: Answer[] = [{ at: { x: X + 1.6, y: 1.0, z: 0.8 }, name: 'Old wall', s: 'LOOK OVER', r: 1.8, say: ['A cabbage garden. The cabbages have gone on as if nothing were the matter.'] }];
  /* on the side: a cook who writes to his brother on the other side of the hill */ const HUNT: Hunt = { at: 0, steps: [
    { k: 'cart', s: 'Under the tiles: “Emil, if you’re with them up there, I’m with these down here. I’ve left you something where one SITS DOWN. Your brother Anton.”' }, { k: 'chair', s: 'Under the seat, an answer: “Anton, I had the plums. I’ve hung your watch back where you’d never look: under LIDS. Emil.” So a crate.' },
    { k: 'crate', s: 'The watch, in straw. It’s stopped at noon, like every watch here. You wind it, and it goes. You’ll see that Anton gets it. In the lid, for whoever carries it: a purse.' }], prize: () => { S.coins += 25; S.you.hp = 100; } };
  usable(S, 'p_9_', () => tops, ROWS, () => more, ['p_9_truce', 'p_9_noon', 'p_9_duel', 'p_9_blow'], HUNT); }
