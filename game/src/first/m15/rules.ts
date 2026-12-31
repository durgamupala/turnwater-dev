import type { Kit } from '../missions';
import type { Sim } from '../sim';
import { dark } from './dark';
import { deep } from './deep';
import { first } from './first';
import { haul } from './haul';
import { ore } from './ore';
import { props } from './props';
import { Mine } from './state';
/** everything of mission 15 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { const M = new Mine(S); Object.assign(S.parts, first(M), haul(M), ore(M), props(M), dark(M), deep(M, k)); return M; }
