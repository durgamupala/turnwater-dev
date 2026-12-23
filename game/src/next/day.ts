/* One day in Veyra, played through: the kitchen at dawn, the horse to the day's battle, home for the evening, sleep, and the
   town showing what your people built overnight. Each part is its own page for now; this page is the home.
   The battle is at the clock tower one day (firefight.html) and at the bridge the next (deadstill.html), by the train your people took.
   A rival with a score to settle may hold you at the bridge a second day (revenge.ts, bridgeNext). */
import { day } from './live';
import { bridgeNext, next, sleptOn, words } from './revenge';
import { dawnDone } from './worldsave';

const q = new URLSearchParams(location.search), mode = q.has('evening') ? 'evening' : 'morning';
const go = (url: string, wait = 0) => setTimeout(() => { location.href = url; }, wait);
const mem = (k: string, v?: string) => { try { if (v !== undefined) localStorage.setItem(k, v); return localStorage.getItem(k); } catch { return null; } };
/** the battle you rode out to is behind you once you are home for the evening */
const today = mem('day.now');
if (mode === 'evening' && today) { mem('day.last', today); mem('day.bridges', String(today === 'bridge' ? Number(mem('day.bridges') ?? 0) + 1 : 0)); mem('day.now', ''); }
const fought = (() => { try { return today === 'bridge' ? JSON.parse(mem('day.bridge') ?? 'null') as { name: string; broke: boolean } | null : null; } catch { return null; } })();
const foe = next(), first = !mem('day.last'), bridge = q.has('bridge') || bridgeNext(), made = mode === 'morning' ? dawnDone() : null;
const READY: Record<string, string> = { jets2: 'Your biplanes flew at dawn. They fight beside you today.', battery: 'Your guns are ready. They fight beside you today.', armoured: bridge ? 'Your train wears steel plates. His first grab will slip off.' : 'Your people plated a train in the night. It waits by the square.' };

await day.ready;
if (mode === 'evening') {
  day.show({ mode, say: fought ? (fought.broke ? `Home. ${fought.name}'s bridge is down.` : `Home. ${fought.name}'s gate is broken.`) : undefined, news: foe && bridge ? `${foe.name} is loading ${words(foe)}. All of it reaches your bridge tomorrow.` : undefined });
} else {
  // the first morning is for breakfast; after that it is on the table, but the gold dot goes straight to the horse
  day.show({ mode, quick: !first, say: made ? READY[made] : bridge && foe ? `${foe.name} is at the bridge.` : undefined });
  if (bridge) day.goal('Your train', 0, 255, 8, 'train'); else day.goal('Clock tower', -24, 168);
  // eating is still worth it: the battle line stands stronger
  day.on('arrive', () => { mem('day.now', bridge ? 'bridge' : 'tower'); if (!bridge && day.ate) mem('day.fed', '1'); go(bridge ? 'deadstill.html?day' : first ? 'firefight.html?day&easy' : 'firefight.html?day', 400); });
}
// sleep: overnight() has run and the screen is black; the town shows what they built
day.on('sleep', () => { sleptOn(); go('grow.html?day', 700); });
