import type { Kit } from '../missions';
import { near } from '../near';
import { more } from './more';
import type { Sim } from '../sim';
import { Shops, type Shop } from '../shop';
import { end } from './end';
import { last } from './last';
import { later } from './later';
import { build, ground, HA, type Hour, V, X } from './plan';
import { ride } from './ride';
import { Town } from './state';
import { then } from './then';
import { today } from './today';
/** two stalls in the shaft, one in the ticket hall of later */ export const SHOPS: Shop[] = [{ id: 'canteen59', name: 'CANTEEN', at: V(X - 3.4, 0, -236.4), on: V(X - 4.6, 1, -236.4), goods: ['tea', 'pie', 'roll', 'lemon'], open: () => true }, { id: 'stores59', name: 'STORES', at: V(X + 3.4, 0, -236.2), on: V(X + 4.6, 1, -236.2), goods: ['mag', 'boots', 'gloves', 'plate', 'sight'], open: () => true }, { id: 'buffet59', name: 'BUFFET', at: V(X - 18.0, HA.y, 20.5), on: V(X - 18.0, HA.y + 1, 19.4), goods: ['tea', 'pie', 'lemon', 'stock'], open: () => true }];
/** what the thumb needs when he holds no rifle, and when he does. Nothing ever comes at him that he could stop with his hand */ const BARE = ['x', 'mark', 'top', 'hp', 'stick', 'duck', 'pz', 'use', 'cam'], ARMED = ['far', 'x', 'mark', 'top', 'hp', 'stick', 'duck', 'fire', 'use', 'pz', 'cam'];
export function rules(S: Sim, k: Pick<Kit, 'done'>) { build(S.solids); const M = new Town(S), shops = new Shops(SHOPS); /** the hour the white train brings him to */ const next = (h: Hour) => S.start(h === 0 ? 'p_59_roof' : h === 2 ? 'p_59_crowd' : h === 3 ? 'p_59_flood' : 'p_59_trolley'), over = () => S.start('p_59_hop'); const L = later(M, over); Object.assign(S.parts, today(M, shops), ride(M, next), then(M, over), L.parts, more(M, { push: () => S.start('p_59_knock'), knock: () => S.start('p_59_powder'), boat: over, errand: () => S.start('p_59_thief'), names: () => S.start('p_59_sign') }, L.looks), last(M, () => S.start('p_59_boat')), end(M, k)); for (const [n, p] of Object.entries(S.parts)) if (n.startsWith('p_59_')) p.ui ??= p.bare ? BARE : ARMED;
  near(S, 'p_59_', {
    tilde: ['Tilde: “Mind the puddle. It’s deeper than it looks. Otto’s lost a boot in it.”', 'Tilde: “Six hundred rings. I know every one of them by its first name.”', 'Tilde: “People think a tunnel’s a hole. A tunnel’s what you put round the hole.”'],
    otto: ['Otto: “Clay’s like my brother-in-law. You have to push, but you mustn’t let him notice.”', 'Otto: “Don’t whistle down here. It’s not bad luck. Everybody just whistles the same song.”'],
    cook: ['The canteen: “Soup, pie, tea. Tilde takes salt in hers. In her tea! I’ve stopped saying anything.”', 'The canteen: “Four hundred plates a day. And who washes up? Exactly.”', 'The canteen: “Salt in her tea. Twenty years I’ve been cooking, and then that.”'],
    smith: ['The stores: “Boots, gloves, something for the rifle. Sign here. No, nobody ever reads it.”', 'The stores: “Three left-hand gloves, no right ones. Don’t ask me how.”'],
    ruben: ['Ruben: “I’ve told them about electric light. They think I’m a poet.”', 'Ruben: “Iron remembers. That’s why it rusts.”', 'Ruben: “A year and a half without a slide rule that works. You get good at guessing.”'],
    oda: ['Oda: “I was the youngest of us three. Now I’m the oldest by thirty years. They’ll have to let me sit by the stove.”', 'Oda: “A clock’s never wrong. It’s only somewhere else.”'],
    pim: ['Pim: “Do you know what I missed most? Somebody saying: move over.”', 'Pim: “I’ve got a list of everything I’m going to eat.”', 'Pim: “That tap understood me better than some people do.”'],
    navvy: ['“They say there’ll be trains down here,” he says. “I say there’ll be mushrooms.”', '“Mind your feet. That’s where the lunch is.”', '“My shovel’s called Hilda,” he says. “Don’t you laugh.”', '“If it trickles, you run. If it pours, you don’t need to any more.”'],
    waits: ['“Is this the one that stops at the park?” she asks.', '“It’s two minutes late,” he says, pleased. “I’m writing it down.”', '“You’ve got clay on your coat, dear,” she says. “Here. Spit on this.”', '“Before the line was built I walked. Fifty minutes, every day. Now I’m late for work in six.”', '“I’ve got a seat by the window. In the tunnel! But I like the window.”', '“Don’t push. Everybody gets in. That’s the whole idea.”'],
    news: ['The newspaper man: “Evening paper! Cat found! Tram drivers want more bells!”'], tea: ['The tea woman: “Milk’s in the jug. The jug’s tied on. I’ve got my reasons.”'], flowers: ['The flower man: “Tulips. They last a week, if somebody looks at them.”'],
    karl: ['Little Karl: “Nobody’s said thank you to the water pipe yet.”'],
    shut: ['“I’ve still got my lunch,” he says. “That’s the main thing.”', '“The roof and me, we’ve talked it over,” he says.'], bound: ['“I want my scarf back afterwards,” he says.', '“They’ll write in my report that I was asleep,” he says. “I’d rather be asleep.”'], gaveup: ['“And how do I get home now?” he asks. It’s a good question.', '“The white shows every stain,” he says, looking at his sleeve.'], watcher: ['He looks past you so carefully that you could swear to it.', '“Nice weather,” he says. Forty metres under the ground.'], led: ['“It’s my own watch!” he says. Nobody believes him.'] }, ['p_59_every', 'p_59_trolley', 'p_59_sitting', 'p_59_hop', 'p_59_cars', 'p_59_powder', 'p_59_boat', 'p_59_push']);
  const step = S.step.bind(S); S.step = (dt, i) => { const y = S.you, on = M.on; if (on && M.job) { i.fire = false; i.jump = false; } if (on) S.hint = ''; const empty = on && (!!S.part?.bare || !!M.job); if (empty) { i.fire = false; y.gun = 'hammer'; } step(dt, i); if (!M.on || S.dead) return; if (!empty && S.part && y.gun === 'hammer' && S.phase !== 'p_59_cars') y.gun = 'rifle'; M.step(dt * S.slow); M.tidy(); if (S.phase === 'p_59_down' || S.phase === 'p_59_crowd' || S.phase === 'p_59_errand') shops.step(S, dt, !S.busy && !M.job); if (S.offers.length && S.offer?.k !== 'part' && S.offer?.k !== 'hit') S.offer = { k: 'part', s: S.offers[0].s }; };
  return { M, shops }; }
export const under = ground;
