// Redraw the Archive pictures from the frozen models: node tools/game/archive_thumbs.mjs [id ...]
// (run `npx vite --port 5173` in game/ first, with the glbs in game/public/freeze). Writes game/public/ui/relic_<id>.webp
import { createRequire } from 'module';
import { writeFileSync } from 'fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const VIEW = { bone_flute: [20, 40], hand_axe: [0, 20], flint_sickle: [0, 55], bronze_knife: [20, 50], iron_hatchet: [0, 45], carved_ladle: [30, 35], smartphone: [25, 50], flashlight: [50, 25], pocket_watch: [10, 60], era4_locomotive: [50, 12], era5_bicycle: [70, 8], quern: [30, 30], reed_basket: [30, 25], clay_bowl_fired: [30, 28] };
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage(); p.on('pageerror', (e) => console.log('ERR', e.message));
await p.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded' });
const ids = process.argv.slice(2).length ? process.argv.slice(2) : await p.evaluate(async () => (await import('/src/fight/daily.ts')).RELICS.map((r) => r.id));
for (const id of ids) {
  const d = await p.evaluate(async ([id, v]) => (await import('/src/dev/thumbs.ts')).thumb(id, ...v), [id, VIEW[id] ?? [35, 14]]).catch((e) => { console.log(id, e.message.slice(0, 200)); return null; });
  if (d) { const buf = Buffer.from(d.split(',')[1], 'base64'); writeFileSync(new URL(`../../game/public/ui/relic_${id}.webp`, import.meta.url), buf); console.log(id, buf.length); }
}
await b.close();
