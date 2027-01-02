import { sip, type Food } from './sips';
import type { P3, Sim } from './sim';
/* SHOPS, for every mission: what he has won in the fight buys things over a counter, and every one of them changes how he plays. A mission makes `new Shops(list)` and calls step() from a hook; shop_look.ts puts the sign over the door and the goods on the counter.
   Coins come by themselves (sim.ts kill): one for everybody he stops, another for a clean hit in the head. Nothing here is a drug or a drink that isn't for the young: tea, lemonade, pie. */
export type Good = 'mag' | 'barrel' | 'plate' | 'stock' | 'tea' | 'lemon' | 'pie' | 'roll' | 'boots' | 'sight' | 'planks' | 'nails' | 'lime' | /* two more guns */ 'scatter' | 'glass' | 'gloves' | 'soles' | 'watch' | 'bread';
export const GOODS: Record<Good, { /** on the button */ s: string; /** what it does, in the shop's list */ d: string; cost: number; /** what the keeper says when it's his */ got: string; /** how long it lasts, seconds */ lasts?: number; /** shown beside the life bar */ sign?: string }> = {
  mag: { s: 'BIG MAGAZINE', d: 'Twice as many rounds in every gun', cost: 15, got: '“Twenty in there now, not ten. Count them if you like.”' },
  barrel: { s: 'LONG BARREL', d: 'Your shot goes through one man into the next', cost: 30, got: '“That one goes through the first man and finds the second.”' },
  plate: { s: 'THICK COAT', d: 'You take a third less harm', cost: 30, got: '“Felt, leather, felt again. What hits you now hurts a good deal less.”' },
  boots: { s: 'NEW BOOTS', d: 'You run faster', cost: 15, got: '“They don’t pinch, do they? You’ll outrun the lot of them.”' },
  sight: { s: 'GLASS SIGHT', d: 'Zoom brings them twice as near', cost: 20, got: '“Watch glass, ground by hand. Now ZOOM brings them twice as near.”' },
  stock: { s: 'IRON BUTT', d: 'Your blows hit harder', cost: 12, got: '“Hit one of them with that end. He’ll sit down.”' },
  tea: { s: 'MINT TEA', d: 'Your hand holds twice as long, 2 minutes', cost: 8, got: '“Drink it hot. Your hand won’t shake after that.”', lasts: 120, sign: 'Calm hand' },
  lemon: { s: 'LEMONADE', d: 'You run faster, 2 minutes', cost: 8, got: '“Cold as the river. Now run.”', lasts: 120, sign: 'Quick feet' },
  pie: { s: 'APPLE PIE', d: 'Healed now, and you heal faster, 2 minutes', cost: 8, got: '“Still hot. You’ll be back on your feet in no time.”', lasts: 120, sign: 'Heals fast' },
  roll: { s: 'BANDAGE TO GO', d: 'Gets you up once when you fall', cost: 12, got: '“Keep it in your pocket. It gets you up once.”', sign: 'Bandage' },
  scatter: { s: 'SHORT GUN', d: 'Two barrels. Clears a doorway, weak from afar', cost: 20, got: '“For doorways. Don’t try it across a field.”' },
  glass: { s: 'LONG GUN', d: 'Five rounds, a glass on top, hits very hard', cost: 35, got: '“One shot, one man. Take your time with her.”' },
  gloves: { s: 'GOOD GLOVES', d: 'You load a third faster', cost: 15, got: '“Goat leather. You’ll feel every round through them.”' },
  soles: { s: 'THICK SOLES', d: 'A fall hurts much less', cost: 10, got: '“Cork and felt. Jump off something.”' },
  watch: { s: 'STOP WATCH', d: 'Your hand holds a third longer', cost: 25, got: '“It’s slow. I think you’ll like that.”' },
  bread: { s: 'WARM BREAD', d: 'You’re healed', cost: 3, got: '“Eat. Nobody fights well on nothing.”' },
  planks: { s: '30 WOOD', d: 'To build with', cost: 10, got: '“Good oak. Build something with it.”' }, nails: { s: '20 IRON', d: 'To build with', cost: 10, got: '“Hinges, bars, take the lot.”' }, lime: { s: '20 STONE', d: 'To build with', cost: 10, got: '“Lime and cut stone. It’ll be hard by tonight.”' } };
export interface Shop { id: string; /** over the door */ name: string; /** where one stands to buy */ at: P3; /** where the goods lie */ on: P3; goods: Good[]; /** how near one has to stand, m */ reach?: number; /** open? */ open?: () => boolean }
export const has = (S: Sim, g: Good) => (S.gear[g] ?? 0) > 0, on = (S: Sim, g: Good) => (S.boost[g] ?? 0) > 0;
export class Shops {
  constructor(public list: Shop[]) {} /** a list to choose from, as soon as there's more than one thing to sell */ card = true;
  /** what's still to be had there: a thing he owns is not sold twice */ left(S: Sim, q: Shop) { return q.goods.filter((g) => !(has(S, g)) && !(on(S, g))); }
  step(S: Sim, dt: number, free: boolean) {
    for (const k of Object.keys(S.boost) as Good[]) S.boost[k] = Math.max(0, S.boost[k]! - dt); S.calm = Math.max(0, S.calm - dt); if (!free || S.meal) return; const y = S.you;
    /* without this the buttons never showed where a shop is asked after the part's own step */ const shown = () => { if (S.offers.length && S.offer?.k !== 'part') S.offer = { k: 'part', s: S.offers[0].s }; };
    for (const q of this.list) { if (Math.abs(y.y - q.at.y) > 1 || Math.hypot(y.x - q.at.x, y.z - q.at.z) > (q.reach ?? 1.9) || q.open && !q.open()) continue; const x = q.on.x - y.x, z = q.on.z - y.z; if ((x * Math.sin(y.yaw) + z * Math.cos(y.yaw)) / (Math.hypot(x, z) || 1) < -0.1) continue; S.calm = 0.4; if (q.goods.length > 1) { S.offers.push({ s: 'BUY', go: () => { S.counter = q; } }); shown(); continue; } for (const g of this.left(S, q)) S.offers.push({ s: `${GOODS[g].s}\n${GOODS[g].cost} coins`, go: () => buy(S, g) }); shown(); }
  }
}
export function buy(S: Sim, g: Good) { const o = GOODS[g]; if (S.coins < o.cost) { S.say(o.cost - S.coins === 1 ? '“One coin more, and it’s yours.”' : `“${say(o.cost - S.coins)} coins more. Stop a few of them for me.”`); S.ev.push({ k: 'empty' }); return false; } S.coins -= o.cost; S.say(o.got); S.ev.push({ k: 'take' }, { k: 'sound', s: 'metal', n: 0.35 });
  /* what one eats or drinks helps when it's down, not when it's paid */ const eat = (what: Food, then: () => void) => { if (!sip(S, { what, done: then })) then(); }; if (o.lasts) eat(g as Food, () => { S.boost[g] = o.lasts; if (g === 'pie') S.you.hp = 100; if (g === 'tea') S.you.energy = 1; }); else if (g === 'planks') S.loot.wood += 30; else if (g === 'nails') S.loot.iron += 20; else if (g === 'lime') S.loot.stone += 20; else if (g === 'bread') eat('bread', () => { S.you.hp = 100; }); else { S.gear[g] = 1; if (g === 'mag') S.you.ammo = S.mag(); if (g === 'scatter' || g === 'glass') S.swap(g); } return true; }
const say = (n: number) => { const w = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve']; const t = w[Math.min(n, 12)]; return n > 12 ? 'A dozen or so' : t[0].toUpperCase() + t.slice(1); };
/** beside the life bar: what helps him now */ export function helps(S: Sim): string { const l: string[] = []; for (const g of Object.keys(GOODS) as Good[]) { const o = GOODS[g]; if (!o.sign) continue; if (o.lasts && on(S, g)) l.push(o.sign); else if (!o.lasts && has(S, g)) l.push(o.sign); } return l.join(' · '); }
