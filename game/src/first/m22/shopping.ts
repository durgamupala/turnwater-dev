/* the shared goods, each as one object */
import type { Object3D } from 'three';
import type { Stuff } from '../m12/geo';
import { has, on, type Good, type Shops } from '../shop';
import { good as made } from '../shop_look';
import { mesh } from '../things';
export { has, on, type Good, type Shops };
export const good = (g: Good, st: Stuff): Object3D => mesh(made(g), st, 'good_' + g);
