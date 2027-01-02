import { answers, type Answer } from '../answers';
import { sip, type Food } from '../sips';
import type { Sim } from '../sim';
/* What stands about in the town and answers when one touches it: in every hall, kitchen and shop, in the street, the lanes and the yards. The places come from the solids themselves (their names), so nothing is offered where nothing stands.
   What the parts need (doors, ladders, chests, the cart of the wounded) belongs to them, not here. */
type T = [RegExp, string, string, string[], { snd?: string; eat?: Food; heal?: number; coins?: number; loot?: 'wood' | 'iron' | 'stone'; low?: number; r?: number; once?: string }?];
const L: T[] = [
  [/_kit_pot\d*$/, 'Pot', 'TASTE IT', ['Barley soup. It needs salt, and it’s wonderful.', 'Cabbage. Somebody has put a lot of hope into it.', 'Bean soup, still hot. Whoever cooked it ran.'], { eat: 'soup', heal: 60, once: 'Scraped clean. That was you.' }],
  [/_kit_dresser\d*$/, 'Cupboard', 'OPEN IT', ['Nine plates, and a tenth one glued. Behind them two coins.', 'Jam, labelled in very small writing: “Not before winter.” Three coins underneath.', 'A drawer full of string, all of it too short to use. And a coin.'], { snd: 'wood', coins: 2, low: 0.9, once: 'Plates. You’ve been through this one.' }],
  [/_kit_basket\d*$/, 'Basket', 'TAKE ONE', ['A plum. Sweet, and gone in two bites.', 'The last plum, the soft one. The best one.'], { eat: 'plum', heal: 15, once: 'Only the stones are left.' }],
  [/_coat1?$/, 'Coat', 'FEEL POCKETS', ['A handkerchief, a pencil end and a coin. You leave the handkerchief.', 'A shopping list. “Flour, lamp oil, something nice for her.”', 'A tram ticket from last spring. Somebody has kept it.'], { snd: 'cloth', coins: 1, low: 0.3, once: 'Empty now.' }],
  [/_candlestick$/, 'Candle', 'TOUCH IT', ['The wax is still soft. They can’t be long gone.'], { snd: 'metal' }],
  [/_boot_shafts$/, 'Boots', 'LOOK INSIDE', ['Size forty-four. Inside there’s newspaper, and the newspaper’s about you.', 'A mouse. It looks at you as if you were the one in the wrong place.'], { snd: 'cloth', low: -0.35 }],
  [/_till$/, 'Till', 'RING IT', ['Ting! It’s empty. The note says: “Took it with me. Back when you’re done.”', 'Ting! Nobody comes. You feel a bit rude.'], { snd: 'metal' }],
  [/_chest_lid$/, 'Chest', 'OPEN IT', ['Winter blankets, moth powder, and a wooden horse with three legs.'], { snd: 'creak' }],
  [/_bench_seat$/, 'Bench', 'SIT A MOMENT', ['You sit for one breath. Your knees say thank you.'], { snd: 'wood', heal: 20 }],
  [/^pump$/, 'Pump', 'PUMP', ['Three strokes of nothing, then ice cold. You catch it in your tin mug.', 'It squeaks loud enough for both armies.'], { snd: 'creak', eat: 'water', heal: 40 }],
  [/^lane_barrel\d*$/, 'Barrel', 'KNOCK ON IT', ['It sounds full. It smells of herring.', 'Empty. Something in it knocks back, or it’s only the echo.'], { snd: 'wood' }],
  [/^lane_crate1$/, 'Crate', 'LIFT THE LID', ['Good iron nails. You can build with them.'], { snd: 'wood', loot: 'iron', once: 'Sawdust.' }],
  [/^lane_planks$/, 'Planks', 'TAKE SOME', ['Sound oak. You can build with it.'], { snd: 'wood', loot: 'wood', once: 'What’s left is firewood.' }],
  [/^lane_bucket$/, 'Bucket', 'LOOK', ['Rainwater, and your own face in it. You’ve looked worse.'], { snd: 'splash' }],
  [/^washing$/, 'Washing', 'FEEL IT', ['Nearly dry. Somebody hung it out this morning, war or no war.'], { snd: 'cloth', low: 0.9 }],
  [/^wash_basket$/, 'Wash basket', 'LOOK', ['Socks. Not one of them has a partner.'], { snd: 'cloth' }],
  [/^hen_house$/, 'Hen house', 'LOOK INSIDE', ['One warm egg, and a hen who counts.', 'She’s sitting on the rest. You don’t argue.'], { snd: 'wood', low: 0.8, r: 2.4 }],
  [/^church_door$/, 'Church door', 'KNOCK', ['“We’re full!” calls a voice. “Forty people and a goat! Is it over?”', '“Not yet,” you say. “Then why are you knocking?”'], { snd: 'knock', low: 32.2, r: 3 }],
  [/^lane_door$/, 'Lane door', 'LISTEN', ['Somebody in there is saying the eight times table, over and over.'], { low: 0.8 }],
  [/^ladder$/, 'Ladder', 'SHAKE IT', ['It’s lying safe. That’s one they won’t climb today.'], { snd: 'wood' }],
  [/^bakery_oven$/, 'Oven', 'OPEN IT', ['Heat on your face. Two rolls are in there, and one of them’s yours.'], { snd: 'metal', eat: 'bread', heal: 70, low: 1.9, r: 2.1, once: 'The other one belongs to whoever comes after you.' }],
  [/^bakery_sacks$/, 'Flour', 'PAT IT', ['A white cloud. Now your coat has a hand on it.'], { snd: 'earth' }],
  [/^bakery_trough$/, 'Dough', 'PRESS IT', ['It pushes back, slowly. It’ll be bread by four, whatever happens.'], { snd: 'cloth' }],
  [/^bakery_broom$/, 'Broom', 'SWEEP', ['Three strokes. You can’t help it, you’re a tidy person.'], { snd: 'whoosh', low: 0.3 }],
  [/^ws_anvil$/, 'Anvil', 'HIT IT', ['It sings. In the yard a dog answers.'], { snd: 'metal' }], [/^ws_vice$/, 'Vice', 'TURN IT', ['Oiled every evening for thirty years. It turns like butter.'], { snd: 'creak' }],
  [/^ws_stove$/, 'Coffee pot', 'POUR A CUP', ['Black, and hot enough to wake the dead. You feel your legs again.', 'The second cup. Your hands hum.'], { eat: 'coffee', heal: 50, r: 2 }], [/^ws_wheels$/, 'Wheels', 'SPIN ONE', ['It turns for a long time without a sound. Good work.'], { snd: 'creak' }],
  [/^pot_\d*$/, 'Flower pot', 'LIFT IT', ['A key! It fits nothing you’ve met so far.', 'A snail. You put its roof back on.', 'Earth.'], { snd: 'glass' }] ];
export function things(S: Sim) { const list: Answer[] = [], got = new Set<string>(); let n = 0;
  for (const o of S.solids.list as { id?: string; x: number; z: number; y0: number; y1: number }[]) { if (!o.id) continue; for (const [re, name, s, say, m = {}] of L) { if (!re.test(o.id)) continue; const id = o.id, a: Answer = { at: { x: o.x, y: o.y1 - (m.low ?? 0.1), z: o.z }, name, s, r: m.r ?? 1.75, snd: m.eat ? undefined : m.snd };
      const k = n++, line = m.once ? say[k % say.length] : say; a.go = () => { const y = S.you, first = !got.has(id); got.add(id); if (m.once && !first) { S.say(m.once); return; } if (typeof line === 'string') S.say(line); if (m.coins) { S.coins += m.coins; S.ev.push({ k: 'take' }); } if (m.loot) { S.loot[m.loot] += 15; S.ev.push({ k: 'take' }); } const heal = () => { y.hp = Math.min(100, y.hp + (m.heal ?? 0)); if (m.eat) y.energy = 1; }; if (m.eat) sip(S, { what: m.eat, done: heal }); else heal(); }; if (!m.once) a.say = say; list.push(a); break; } }
  const key = (a: Answer) => a.name; void key; answers(S, '', () => list); return { fresh: () => got.clear() }; }
