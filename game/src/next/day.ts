/* One day in Veyra, played through: the kitchen at dawn, the horse to the clock tower, the Firefight, home for the evening,
   sleep, and the town showing what your people built overnight. Each part is its own page for now; this page is the home. */
import { day } from './live';

const q = new URLSearchParams(location.search), mode = q.has('evening') ? 'evening' : 'morning';
const go = (url: string, wait = 0) => setTimeout(() => { location.href = url; }, wait);

await day.ready;
day.show({ mode });
if (mode === 'morning') {
  // after breakfast the gold dot offers the horse, then leads to the clock tower, where the battle is
  day.goal('Clock tower', -24, 168);
  // the horse is only offered once breakfast is eaten, so arriving means you ate: the battle line stands stronger
  day.on('arrive', () => { try { localStorage.setItem('day.fed', '1'); } catch { /* private */ } go('firefight.html?day', 400); });
}
// sleep: overnight() has run and the screen is black; the town shows what they built
day.on('sleep', () => go('grow.html?day', 700));
