// node --experimental-strip-types --test game/tests/town_save.test.mjs
import test from 'node:test'; import assert from 'node:assert/strict';
const mem = new Map(); globalThis.localStorage = { getItem: (k) => mem.get(k) ?? null, setItem: (k, v) => void mem.set(k, v) };
const S = await import('../src/town/save.ts'); const H = 3.6e6, clear = () => { mem.clear(); delete globalThis.__town; };
test('both fights feed one town', () => { clear(); S.report({ from: 'wall', won: true, guns: 1 }); S.report({ from: 'street', won: true, guns: 1 }); const s = S.load(); assert.equal(S.has(s, 'cannon'), 2); assert.equal(s.tally.wall.won, 1); assert.equal(s.tally.street.won, 1); assert.equal(S.forStreet().guns, 2); });
test('a report sent twice counts once', () => { clear(); S.report({ from: 'live', won: true, guns: 1, id: 'a' }); S.report({ from: 'live', won: true, guns: 1, id: 'a' }); assert.equal(S.has(S.load(), 'cannon'), 1); });
test('one job at a time, done by fights or by the clock', () => { clear(); S.begin('forge', 0); S.begin('tower', 0); assert.equal(S.load().job.site, 'forge'); assert.equal(S.finish(1), false); S.report({ from: 'wall', won: false }, 2); assert.equal(S.finish(3), 'forge'); assert.equal(S.load().built.forge, 1); assert.equal(S.load().job, null);
  S.begin('forge', 0); assert.equal(S.load().job, null); S.report({ from: 'wall', won: true, guns: 2 }); S.begin('forge', 0); assert.equal(S.load().job.fights, 2); assert.equal(S.ready(S.load(), 8 * H - 1), false); assert.equal(S.finish(8 * H), 'forge'); });
test('a finished site stops at the top', () => { clear(); S.change((s) => { s.built.forge = 3; }); S.begin('forge'); assert.equal(S.load().job, null); });
test('the town reaches the wall, and a lost battle brings its guns', () => { clear(); assert.deepEqual(S.forWall(), { round: 1, cap: 0, guns: 0, help: false, men: 0, big: false }); S.report({ from: 'wall', won: false }); assert.equal(S.forWall().help, true); S.report({ from: 'wall', won: true }); assert.equal(S.forWall().help, false); S.change((s) => { s.built.tower = 1; s.built.kitchen = 2; s.built.forge = 3; }); assert.deepEqual(S.forWall(), { round: 2, cap: 3, guns: 1, help: true, men: 20, big: false }); });
test('drawers are private and old saves gain new fields', () => { clear(); mem.set(S.KEY, JSON.stringify({ v: 1, prizes: [{ what: 'cannon', from: 'wall', at: 1 }], tally: { wall: { won: 4, lost: 0 } } })); S.setDrawer('street', { n: 3 }); S.setDrawer('live', 5); const s = S.load(); assert.equal(S.drawer('street').n, 3); assert.equal(S.has(s, 'cannon'), 1); assert.equal(s.tally.wall.won, 4); assert.equal(s.tally.raid.won, 0); });
test('a broken or blocked store never throws', () => { clear(); mem.set(S.KEY, '{oops'); assert.equal(S.has(S.load(), 'cannon'), 0); const keep = globalThis.localStorage; globalThis.localStorage = { getItem() { throw 1; }, setItem() { throw 1; } }; S.report({ from: 'wall', won: true, guns: 1 }); assert.equal(S.has(S.load(), 'cannon'), 1); globalThis.localStorage = keep; });
test('the map brings a prize home once', () => { clear(); S.hold('bridge', 'mine', 'siege'); S.hold('bridge', 'fallen'); S.hold('bridge', 'mine', 'siege'); const s = S.load(); assert.equal(S.has(s, 'siege'), 1); assert.equal(s.places.bridge.state, 'mine'); assert.equal(s.places.toll, undefined); });
test('the big gun needs three cannons and three neighbours', () => { clear(); assert.deepEqual(S.lacks(S.load(), 'big'), { guns: 3, home: 3 }); for (let i = 0; i < 3; i++) { S.report({ from: 'wall', won: true, guns: 1 }); S.report({ from: 'street', won: true }); } S.report({ from: 'street', won: false }); assert.equal(S.home(S.load()), 3); S.begin('big', 0); assert.equal(S.load().job.site, 'big'); S.report({ from: 'wall', won: true }); assert.equal(S.finish(), 'big'); assert.equal(S.forWall().big, true); assert.equal(S.canBuild(S.load(), 'big'), false); });
test('Bram: the second piece follows the first, then one after a fight or four hours; it feeds the builders once', async () => {
  clear(); const m = S, now = 1e12; m.put({ ...m.fresh(now), job: { site: 'forge', from: now, ready: now + 9e7, fights: 2, of: 2 } });
  assert.equal(m.bram(m.load(), now).open, true); assert.equal(m.helpBram(now), true); assert.deepEqual(m.load().story.bakery, ['oven']); assert.equal(m.load().job.fights, 1);
  assert.equal(m.bram(m.load(), now).open, true); m.helpBram(now); assert.equal(m.bram(m.load(), now).open, false); m.helpBram(now); assert.equal(m.bram(m.load(), now).n, 2);
  assert.equal(m.bram(m.load(), now + 5 * 3.6e6).open, true); m.report({ from: 'wall', won: false }, now); assert.equal(m.bram(m.load(), now).open, true);
  for (let i = 0; i < 4; i++) m.helpBram(now + (i + 1) * 5 * 3.6e6); assert.equal(m.bram(m.load(), now).n, 5); assert.equal(m.bram(m.load(), now).whole, true); clear();
});
test('a story moment is written once and keeps the rest of the story', () => {
  clear(); S.tellStory({ day: 3, brother: 'Tam' }); S.beat('door'); S.beat('door'); S.beat('street');
  assert.deepEqual(S.story(), { day: 3, brother: 'Tam', beats: ['door', 'street'] });
});
test('evening comes by the moments of the day, by three fights or by eight hours, and only sleep moves the day', () => {
  clear(); S.beat('kitchen'); const t = S.load().born; assert.equal(S.evening(S.load(), t), false); assert.equal(S.evening(S.load(), t + 8 * H), true);
  S.beat('street'); assert.equal(S.evening(S.load(), t), false); S.beat('wall'); assert.equal(S.evening(S.load(), t), true);
  S.begin('forge', t); S.sleep('Tomorrow they bring a train.', t + H); assert.equal(S.ready(S.load(), t + H), true); assert.equal(S.story().day, 2); assert.equal(S.evening(S.load(), t + 2 * H), false);
  for (let i = 0; i < 3; i++) S.report({ from: 'wall', won: false }); assert.equal(S.evening(S.load(), t + 2 * H), true); assert.equal(S.story().day, 2);
});
test('Bram loses his bakery on day 5 once the story runs, and at once without it', () => {
  clear(); assert.equal(S.bramLost(), true); S.beat('kitchen'); assert.equal(S.bramLost(), false); S.tellStory({ day: 5 }); assert.equal(S.bramLost(), true);
  S.tellStory({ day: 2, bakery: ['oven'] }); assert.equal(S.bramLost(), true);
});

test('Old Tove calls from day 2, once a day, and a found place helps the builders', () => {
  clear(); S.put({ ...S.fresh(), story: { day: 1, beats: ['kitchen'] } }); assert.equal(S.toveCalls(), false);
  S.tellStory({ day: 2, slept: Date.now() }); assert.equal(S.toveCalls(), true); S.begin('forge'); assert.equal(S.helpTove(), true); assert.equal(S.load().job.fights, 0); assert.equal(S.toveCalls(), false); assert.equal(S.helpTove(), false);
  assert.equal(S.dusk(), false); assert.equal(S.evening(), true); S.sleep('x'); assert.equal(S.load().story.day, 3); assert.equal(S.evening(), false); assert.equal(S.toveCalls(), true); S.helpTove(); S.sleep(); S.helpTove(); assert.equal(S.load().story.tove.n, 3); S.sleep(); assert.equal(S.toveCalls(), false);
});
