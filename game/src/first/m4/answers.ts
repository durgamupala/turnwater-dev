import { dares } from '../dares';
import { answers, many, type Answer } from '../answers';
import { sip } from '../sips';
import type { Sim } from '../sim';
import { BELL, F, THINGS, TOP, TOWER, X } from './plan';
import type { School } from './rules';
/* What stands about in the school and answers when one touches it. The boiler, the boards, the tower's bell in its own hour and the ropes belong to the parts themselves. */
export function things(S: Sim, W: School) { const of = (k: string) => THINGS.filter((t) => t.k === k), P = (t: { x: number; y: number; z: number }, h: number) => ({ x: t.x, y: t.y + h, z: t.z }); void W; let found = 0; const open = new Set<string>();
  const list: Answer[] = [
    ...many(of('board').map((t) => P(t, 1.3)), 'Blackboard', 'WRITE', ['You write: “Back soon.” Under it somebody’s drawn a cat, long before you.', 'On the board: 7 × 8. Nobody’s worked it out. You write 56.', '“Nobody runs in this building,” it says. Underlined twice.'], { snd: 'chalk' }),
    ...of('cup').map((t, i): Answer => ({ at: P(t, 1.1), name: 'Cupboard', s: 'OPEN IT', snd: 'wood', free: () => !open.has('c' + i) && !S.offers.some((o) => o.s.startsWith('LOOK')), say: ['A map of the whole world, rolled up, and five coins in the tube.', 'Forty pairs of slippers, in order of size. Nothing else.', 'Chalk, string, and a jar of boiled sweets. You take three and leave one coin.', 'A stuffed owl. You shut it again quickly. It had three coins in its foot.', 'Lost caps. One of them could be yours.', 'The register. Everybody’s in it.'][i % 6], go: () => { open.add('c' + i); if (i % 3 !== 1) { S.coins += 3; found++; } } })),
    ...many(of('piano').map((t) => P(t, 1.0)), 'Piano', 'PLAY', ['Five notes. Out in the yard some of them stop and listen. You’d swear to it.', 'The same five notes. One of them’s out of tune, and it’s the nicest.'], { snd: 'piano', r: 1.8 }),
    ...many(of('clock').map((t) => P(t, 1.5)), 'Clock', 'WIND IT', ['It starts ticking again, and it’s twenty to seven. It always is, in here.', 'You set it by your stomach. That’s good enough.'], { snd: 'tick' }),
    ...many(of('horse').map((t) => P(t, 1.1)), 'Vaulting horse', 'PAT IT', 'It’s leather, and it’s never thrown anybody off who didn’t deserve it.', { snd: 'wood' }),
    ...many(of('glass').map((t) => P(t, 0.9)), 'Jar', 'LOOK', 'A newt in spirits. The label says: “Do not feed.”', { snd: 'glass' }),
    ...many(of('wheel').map((t) => P(t, 0.9)), 'Spark wheel', 'TURN IT', ['Blue sparks jump across, and your hair stands up. Physics, second year.', 'It crackles. Somebody in the yard turns his head.'], { snd: 'tick' }),
    ...many(of('stand').map((t) => P(t, 1.2)), 'Skeleton', 'SHAKE HANDS', ['“Pleased to meet you,” you say. He’s the calmest one in the building.', 'His name’s Herbert. It’s written on the stand.'], { snd: 'wood' }),
    ...many(of('coal').map((t) => P(t, 0.7)), 'Coal', 'LOOK', 'Good black coal. Enough for the whole winter, if there’s a winter.', { snd: 'earth' }), ...many(of('barrel').slice(0, 1).map((t) => P(t, 0.9)), 'Water barrel', 'DRINK', 'Cold, and it tastes of barrel. Better.', { go: () => void sip(S, { what: 'water', done: () => { S.you.hp = Math.min(100, S.you.hp + 8); } }) }),
    { at: { x: BELL.x, y: BELL.y - 0.6, z: BELL.z }, name: 'Bell', s: 'TOUCH IT', snd: 'metal', r: 1.9, say: 'Cold as a well. It hums a little, all by itself. Later.', free: () => !String(S.phase).includes('bell') && !String(S.phase).includes('run') }];
  void F; void TOP; void TOWER; void X; answers(S, 'p_4_', () => list, ['p_4_bell']); dares(S, 'p_4_'); }
