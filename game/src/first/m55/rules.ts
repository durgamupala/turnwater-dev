import type { Kit } from '../missions';
import { near } from '../near';
import type { Sim } from '../sim';
import { Shops, type Shop } from '../shop';
import { build, FLOORS, ground, V, X } from './plan';
import { City } from './state';
import { dam } from './dam';
import { opera } from './opera';
import { store } from './store';
import { top } from './top';
import { tram } from './tram';
/** the two stalls on the roof */ export const SHOPS: Shop[] = [{ id: 'hats55', name: 'LOST PROPERTY', at: V(X + 11, FLOORS[5], -4.6), on: V(X + 11, FLOORS[5] + 1, -6), goods: ['boots', 'gloves', 'plate', 'soles', 'sight'], open: () => true }, { id: 'tea55', name: 'TEA AND NAILS', at: V(X + 15.2, FLOORS[5], -3), on: V(X + 16.6, FLOORS[5] + 1, -3), goods: ['tea', 'lemon', 'pie', 'roll', 'stock', 'mag'], open: () => true }];
/** everything of mission 55 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { build(S.solids); const M = new City(S); const shops = new Shops(SHOPS); Object.assign(S.parts, store(M), top(M, shops), tram(M), opera(M), dam(M, k));
  near(S, 'p_55_', {
    consuelo: ['Consuelo: “Thirty years on the four. Nobody’s ever paid with a parrot before.”', 'Consuelo: “Keep your hands inside. I mean it. Everybody thinks I’m joking.”', 'Consuelo: “I’ve had four hours’ sleep since Tuesday. Don’t ask me which Tuesday.”', 'Consuelo: “A tram’s like a mule. Talk to it, and don’t stand behind it.”'],
    matthis: ['Matthis: “Four hundred and twelve lamps. I still count them when I can’t sleep.”', 'Matthis: “My knees are fine. It’s the stairs that have got worse.”', 'Matthis: “She hums when she’s cross. Forty-one years, and I’ve never told her I know.”', 'Matthis: “You’ve got a button missing. Edda would’ve seen that from across the square.”'],
    edda: ['Edda: “My stockings are wet. Why are my stockings wet?”', 'Edda: “Was I long? He says a year. He exaggerates, you know.”', 'Edda: “You’re the one who played. You want to sit up straighter for that.”'],
    cook: ['The tea woman: “Sit down, drink, give the cup back. In that order.”', 'The tea woman: “The bath tub’s from the third floor. Nobody’s missed it.”', 'The tea woman: “Sixty cups a day, and eleven cups. You work it out.”'],
    nurse: ['The nurse: “Show me your hands. Hm. I’ve seen worse. This morning.”', 'The nurse: “They’ve got no fever. That’s what I don’t understand. They’ve got nothing at all.”', 'The nurse: “If you’re bleeding, say so. If you’re not, hold this.”'],
    clerk: ['The clerk: “Lost property. Two years ago it was umbrellas. Now it’s boots.”', 'The clerk: “I write everything down. Somebody might come and ask for it.”'],
    smith: ['The stallholder: “Tea, pie, and something for the rifle. All of it’s hot.”', 'The stallholder: “I take buttons, too. Good ones.”'],
    folk: ['“Don’t look down,” she says. “They look up.”', '“At four they all go home,” he says. “Every day. They queue at the tram stop.”', '“I’ve grown eleven beans,” he says, very proud, and shows you ten.', '“That’s my husband’s shirt on the line,” she says. “I wash it every week. He’s down there.”', '“Is there a shop where you come from?” asks somebody. “A real one? With a bell on the door?”', '“I was only going to buy gloves,” he says. “That was in November.”', '“If you go down again,” she whispers, “third floor, perfumes. Just a small one.”', '“I know you,” he says. “No. I know your coat.”'],
    rider: ['“Is this seat taken?” he asks, while something scratches at the side.', '“I’ve never been so glad of a tram,” she says, and holds on to the strap with both hands.', '“I’ll ring the bell,” he says. “I’ve always wanted to ring the bell.”', '“Sorry. Was that your foot?”'],
    knows: ['“I haven’t said that name out loud for a year,” he says, and practises it.', '“What do I say first?” she asks. “Hello? Or where the key is?”', '“And if it isn’t him?” “Then it’s somebody else’s.”'],
    dala: ['A soldier: “They gave us yellow armbands. So that the water knows who we are, I suppose.”', 'A soldier: “I’ve got a map of the streets in my pocket. I don’t know what for, now.”', 'A soldier: “You can hear a tram up here at night, when the wind’s right.”', 'A soldier: “Eight o’clock. I’ve set my watch back twice.”'],
    captain: ['The captain: “I’ve read every report. Nobody wrote that they come back.”', 'The captain: “You’re very young to tell me that.”'],
    sat: ['“Don’t mind me,” he says. “I’m sitting here now.”', '“You hit like my sister,” he says, and it sounds like praise.'],
    saved: ['“I had the kettle on,” she says, dripping. “I still think about the kettle.”', '“Is everybody out of the cellar?” he asks, and counts, and begins again.'] }, ['p_55_organ', 'p_55_name', 'p_55_wheel', 'p_55_eight']);
  const step = S.step.bind(S); S.step = (dt, i) => { const y = S.you, on = M.on; if (on && M.job) { i.fire = false; i.jump = false; } if (on) S.hint = ''; const hosing = on && M.hose.have, want = i.fire, empty = on && (!!S.part?.bare || !!M.job); if (empty) { i.fire = false; y.gun = 'hammer'; } step(dt, i); if (!M.on || S.dead) return; if (!empty && S.part && y.gun === 'hammer') y.gun = 'rifle'; M.jet(dt, hosing && want); M.step(dt * S.slow); M.tidy(); if (S.phase === 'p_55_roof') shops.step(S, dt, !S.busy && !M.job);
    if (S.offers.length && S.offer?.k !== 'part' && S.offer?.k !== 'hit') S.offer = { k: 'part', s: S.offers[0].s }; };
  return { M, shops }; }
export const under = ground;
