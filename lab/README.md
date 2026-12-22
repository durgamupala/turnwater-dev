# lab: rough playable tests for the full rethink (22 Dec 2026)
Noonfall and Shearline live here; Deadstill lives on claude/project-thread-siu9vk (game/src/next, game/deadstill.html). `preview/build.sh` packs all three into one private page.
One folder per game. `sim.ts` holds the rules with no drawing and no DOM; bots run it in node. `main.ts` draws it and turns touches into sim input.
Run: `npm run dev` -> http://127.0.0.1:5200/<game>/
`?q=0.4` lowers resolution. `?t=<seconds>` or `window.__lab.step(dt, n)` steps the game by hand with the draw loop stopped; `window.__lab.render()` draws one frame.
Public assets: public/sky (HDR + backdrop + sky.json, CC0 Poly Haven).
