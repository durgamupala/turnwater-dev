import { talk } from '../talk';
import type { Kit } from '../missions';
import type { Sim } from '../sim';
import { dark } from './dark';
import { deep } from './deep';
import { first } from './first';
import { haul } from './haul';
import { ore } from './ore';
import { props } from './props';
import { hyp, live, Mine } from './state';
/** everything of mission 15 that needs no picture */
export function rules(S: Sim, k: Pick<Kit, 'done'>) { const M = new Mine(S); talk(S, 'p_15_', { crew: ['“Down here it’s always the same weather.”', '“Knock twice if you’re well, three times if you’re hungry.”', '“My lamp and I have been married nine years.”', '“The hill creaks. It’s when it stops creaking that you run.”'], saved: ['“Is that the sky? I’d forgotten it’s so high.”', '“I ate a candle. Half a candle. It was Sunday.”', '“They said nobody would come. You’re somebody.”'], watch: ['“Nobody’s come past me. Not even the mouse.”'], ilko: ['Ilko: “I know every prop in here by name. That one’s called Trouble.”'], kuat: ['Kuat: “Iron’s like bread. You have to be there when it’s hot.”'], digger: ['“Hear that? Hollow. That’s where I don’t dig.”'], '*': ['“Put the lamp low. Bad air’s lazy, it lies on the floor.”', '“Forty years of iron in there. And one good draught.”'] }); Object.assign(S.parts, first(M), haul(M), ore(M), props(M), dark(M), deep(M, k));
  /* the boxes with things to buy: at a box the buttons are only the box's */ const step = S.step.bind(S); S.step = (dt, i) => { step(dt, i); if (!M.on || M.ride) return; const y = S.you, n = S.offers.length; M.shops.step(S, dt * S.slow, !S.busy && !M.keyAt && !live(S).some((f) => !f.mind && hyp(f.x - y.x, f.z - y.z) < 9)); if (S.offers.length > n) S.offers = S.offers.slice(n); };
  return M; }
