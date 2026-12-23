# The live server

It lets the phones in one street hear each other (The Street, live fights). A Cloudflare Worker opens the line; each street is one Durable Object. What it sends is described at the top of `src/index.js`. The fight itself runs on the phones (`game/src/next/livefight.ts`); the phone's side of the line is `game/src/next/livesite.ts`.

It has no secrets, stores nothing and keeps no logs. A street is known only by the random letters in its link.

## Limits
Set in `src/limits.js` (8 phones a street of which 4 fight, 60 messages a second each, 5,000 letters a message) and `wrangler.toml` (60 new lines a minute from one address; only pages of turnwater.app may use it).

On Cloudflare's free plan it can never cost anything: past the day's limit it stops until midnight UTC, and until then everybody plays with computer men. Two players use about 3,700 of the 100,000 free requests in an hour (20 messages count as one), so a day holds about 26 hours of two-player fights for everybody together. Nothing is sent while somebody is alone in his street, and a phone that nobody touches for some minutes leaves by itself. The limit is for the whole Cloudflare account: other Workers in it share it.

## Put it on Cloudflare (Workers Free plan)
Needs a Cloudflare token with Workers Scripts (edit), Workers Routes (edit) and Account Settings (read), kept outside this repository. With it in `CLOUDFLARE_API_TOKEN`: `npm ci && npm run deploy`.

Then `https://live.turnwater.app/` answers `Turnwater live 1`. Cloudflare makes that address itself from `wrangler.toml`.

## Build the game with it
`VITE_LIVE_API=wss://live.turnwater.app bash lab/gunfights/build_guns.sh <out>`. Without it the page has no live fights outside claude.ai.

## Test
`npm install && npm test`, and in a browser through a slow or broken line: `lab/gunfights/live_site.cjs <page> friends|weak|down|full|sheet` (page built with `VITE_LIVE_API=ws://localhost:8790`).
