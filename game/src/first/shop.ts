import type { P3, Sim } from './sim';
/* SHOPS, for every mission: what he has won in the fight buys things over a counter, and every one of them changes how he plays. A mission makes `new Shops(list)` and calls step() from a hook; shop_look.ts puts the sign over the door and the goods on the counter.
   Coins come by themselves (sim.ts kill): one for everybody he stops, another for a clean hit in the head. Nothing here is a drug or a drink that isn't for the young: tea, lemonade, pie. */
export type Good = 'mag' | 'barrel' | 'plate' | 'stock' | 'tea' | 'lemon' | 'pie' | 'roll' | 'boots' | 'sight' | 'planks' | 'nails' | 'lime';
export const GOODS: Record<Good, { /** on the button */ s: string; cost: number; /** what the keeper says when it's his */ got: string; /** how long it lasts, seconds */ lasts?: number; /** shown beside the life bar */ sign?: string }> = {
  mag: { s: 'BIG MAGAZINE', cost: 15, got: '“Twenty in there now, not ten. Count them if you like.”' },
  barrel: { s: 'LONG BARREL', cost: 30, got: '“That one goes through the first man and finds the second.”' },
  plate: { s: 'THICK COAT', cost: 30, got: '“Felt, leather, felt again. What hits you now hurts a good deal less.”' },
  boots: { s: 'NEW BOOTS', cost: 15, got: '“They don’t pinch, do they? You’ll outrun the lot of them.”' },
  sight: { s: 'GLASS SIGHT', cost: 20, got: '“Watch glass, ground by hand. Now ZOOM brings them twice as near.”' },
  stock: { s: 'IRON BUTT', cost: 12, got: '“Hit one of them with that end. He’ll sit down.”' },
  tea: { s: 'MINT TEA', cost: 8, got: '“Drink it hot. Your hand won’t shake after that.”', lasts: 120, sign: 'Calm hand' },
  lemon: { s: 'LEMONADE', cost: 8, got: '“Cold as the river. Now run.”', lasts: 120, sign: 'Quick feet' },
  pie: { s: 'APPLE PIE', cost: 8, got: '“Still hot. You’ll be back on your feet in no time.”', lasts: 120, sign: 'Heals fast' },
  roll: { s: 'BANDAGE TO GO', cost: 12, got: '“Keep it in your pocket. It gets you up once.”', sign: 'Bandage' },
  planks: { s: '30 WOOD', cost: 10, got: '“Good oak. Build something with it.”' }, nails: { s: '20 IRON', cost: 10, got: '“Hinges, bars, take the lot.”' }, lime: { s: '20 STONE', cost: 10, got: '“Lime and cut stone. It’ll be hard by tonight.”' } };
export interface Shop { id: string; /** over the door */ name: string; /** where one stands to buy */ at: P3; /** where the goods lie */ on: P3; goods: Good[]; /** open? */ open?: () => boolean }
export const has = (S: Sim, g: Good) => (S.gear[g] ?? 0) > 0, on = (S: Sim, g: Good) => (S.boost[g] ?? 0) > 0;
export class Shops {
  constructor(public list: Shop[]) {}
  /** what's still to be had there: a thing he owns is not sold twice */ left(S: Sim, q: Shop) { return q.goods.filter((g) => !(has(S, g)) && !(on(S, g))); }
  step(S: Sim, dt: number, free: boolean) {
    for (const k of Object.keys(S.boost) as Good[]) S.boost[k] = Math.max(0, S.boost[k]! - dt); S.calm = Math.max(0, S.calm - dt); if (!free) return; const y = S.you;
    for (const q of this.list) { if (Math.abs(y.y - q.at.y) > 1 || Math.hypot(y.x - q.at.x, y.z - q.at.z) > 1.5 || q.open && !q.open()) continue; const x = q.on.x - y.x, z = q.on.z - y.z; if ((x * Math.sin(y.yaw) + z * Math.cos(y.yaw)) / (Math.hypot(x, z) || 1) < 0.2) continue; S.calm = 0.4; for (const g of this.left(S, q)) S.offers.push({ s: `${GOODS[g].s}\n${GOODS[g].cost} coins`, go: () => buy(S, g) }); /* without this the buttons never showed where a shop is asked after the part's own step */ if (S.offers.length && S.offer?.k !== 'part') S.offer = { k: 'part', s: S.offers[0].s }; }
  }
}
export function buy(S: Sim, g: Good) { const o = GOODS[g]; if (S.coins < o.cost) { S.say(o.cost - S.coins === 1 ? '“One coin more, and it’s yours.”' : `“${say(o.cost - S.coins)} coins more. Stop a few of them for me.”`); S.ev.push({ k: 'empty' }); return false; } S.coins -= o.cost; S.say(o.got); S.ev.push({ k: 'take' }, { k: 'sound', s: 'metal', n: 0.35 });
  if (o.lasts) { S.boost[g] = o.lasts; if (g === 'pie') S.you.hp = 100; if (g === 'tea') S.you.energy = 1; } else if (g === 'planks') S.loot.wood += 30; else if (g === 'nails') S.loot.iron += 20; else if (g === 'lime') S.loot.stone += 20; else { S.gear[g] = 1; if (g === 'mag') S.you.ammo = S.mag(); } return true; }
const say = (n: number) => { const w = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve']; const t = w[Math.min(n, 12)]; return n > 12 ? 'A dozen or so' : t[0].toUpperCase() + t.slice(1); };
/** beside the life bar: what helps him now */ export function helps(S: Sim): string { const l: string[] = []; for (const g of Object.keys(GOODS) as Good[]) { const o = GOODS[g]; if (!o.sign) continue; if (o.lasts && on(S, g)) l.push(o.sign); else if (!o.lasts && has(S, g)) l.push(o.sign); } return l.join(' · '); }
