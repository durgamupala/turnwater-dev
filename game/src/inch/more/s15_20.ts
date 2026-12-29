import type { More } from './index';
import { OUTDOORS } from '../places/light';
import { train } from './s15_train';
/* Scenes S15 to S20. This file belongs to the thread that builds them */
export const more: More = {
  scenes: { S15: { name: 'The empty train', day: 17, hour: 'morning, sun', load: ['x_train'], goal: null, begins: 'a white train at full speed', ends: 'the radio goes dark', next: 'S16', minutes: 9 } },
  spots: { S15: { you: { x: 3.1, z: 62, yaw: 0 }, x_general: { x: 0, z: 35, yaw: Math.PI }, x_nurse: { x: 0.15, z: 24, yaw: 0 }, x_nurse2: { x: 0.52, z: -3.4, yaw: 0 } } },
  make: { S15: () => import('./s15') }, places: { x_train: () => import('./s15_train') }, things: { x_train: train }, walked: { S15: [-2, 2, -8, 101] }, ground: { S15: 'boards' }, outdoors: { S15: OUTDOORS.S3! },
  names: { x_general: 'The General', x_nurse: 'Nurse', x_nurse2: 'Nurse', x_nora: 'Nora', x_rosa: 'Rosa' },
  lines: {
    'S15.adam.1': { who: 'adam', en: 'Soldiers. Forty a carriage.' }, 'S15.adam.2': { who: 'adam', en: 'The ladder! Climb!' },
    'S15.x_general.1': { who: 'x_general', en: '...Child!...', far: 30 }, 'S15.you.1': { who: 'you', en: 'Everybody says that in a war.' }, 'S15.x_general.2': { who: 'x_general', en: 'The bridge!', far: 30 }, 'S15.x_general.3': { who: 'x_general', en: 'Now. And now.', far: 20 }, 'S15.x_general.4': { who: 'x_general', en: 'Down. Gently.', far: 20 },
    'S15.x_rosa.1': { who: 'x_rosa', en: 'You stopped it! With your hands!', far: 20 }, 'S15.x_nurse.1': { who: 'x_nurse', en: "Please don't shoot. There's nobody here." }, 'S15.you.2': { who: 'you', en: "Who's that for?" }, 'S15.x_nurse2.1': { who: 'x_nurse2', en: 'He never told us.' }, 'S15.x_nurse2.2': { who: 'x_nurse2', en: 'He only said that we should paint the train white, so that nobody would shoot at it.' },
    'S15.x_nora.1': { who: 'x_nora', en: 'We were going to go to the coast on a train. Papa thought that one ship might still fly.' }, 'S15.you.3': { who: 'you', en: 'And?' }, 'S15.x_nora.2': { who: 'x_nora', en: "It isn't coming now." }, 'S15.you.4': { who: 'you', en: 'Trains are often late in a war.' },
  },
};
