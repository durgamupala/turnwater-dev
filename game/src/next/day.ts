/* One day in Veyra, played through: the kitchen at dawn, the horse to the day's battle, home for the evening, sleep, and the
   town showing what your people built overnight. Each part is its own page for now; this page is the home.
   The battle is at the clock tower one day (firefight.html) and at the bridge the next (deadstill.html), by the train your people took.
   A rival with a score to settle comes to the bridge whatever day it is. */
import { day } from './live';
import { due } from './revenge';

const q = new URLSearchParams(location.search), mode = q.has('evening') ? 'evening' : 'morning';
const go = (url: string, wait = 0) => setTimeout(() => { location.href = url; }, wait);
const mem = (k: string, v?: string) => { try { if (v !== undefined) localStorage.setItem(k, v); return localStorage.getItem(k); } catch { return null; } };
/** the battle you rode out to is behind you once you are home for the evening */
if (mode === 'evening') { const now = mem('day.now'); if (now) mem('day.last', now); }

await day.ready;
day.show({ mode });
if (mode === 'morning') {
  // after breakfast the gold dot offers the horse, then leads to where today's battle is
  const bridge = q.has('bridge') || !!due() || mem('day.last') === 'tower';
  if (bridge) day.goal('Your train', 0, 255, 14); else day.goal('Clock tower', -24, 168);
  // the horse is only offered once breakfast is eaten, so arriving means you ate: the battle line stands stronger
  day.on('arrive', () => { mem('day.now', bridge ? 'bridge' : 'tower'); if (!bridge) mem('day.fed', '1'); go(bridge ? 'deadstill.html?day' : 'firefight.html?day', 400); });
}
// sleep: overnight() has run and the screen is black; the town shows what they built
day.on('sleep', () => go('grow.html?day', 700));
