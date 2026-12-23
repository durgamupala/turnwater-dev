# The live server

It lets the phones in one street hear each other (The Street, live fights). A Cloudflare Worker opens the line; each street is one Durable Object. What it sends is described at the top of `src/index.js`. The fight itself runs on the phones (`game/src/next/livefight.ts`); the phone's side of the line is `game/src/next/livesite.ts`.

It has no secrets, stores nothing and keeps no logs. A street is known only by the random letters in its link.

## Limits
Set in `src/limits.js` (8 phones a street of which 4 fight, 60 messages a second each, 5,000 letters a message) and `wrangler.toml` (120 new lines a minute from one address; only pages of turnwater.app may use it).

On Cloudflare's free plan it can never cost anything: past the day's limit it stops until midnight UTC, and then everybody plays with computer men. Nothing is sent while somebody is alone in his street.

## Set it up once (Cloudflare dashboard, Workers Free plan)
1. Open https://dash.cloudflare.com/?to=/:account/workers-and-pages/create and choose GitHub, then `turnwater-dev`.
2. Name `turnwater-live` (it must be exactly this), production branch as agreed, build command empty, deploy command `npx wrangler deploy`, path (advanced settings) `live-server`. Switch builds for other branches off.
3. Save and deploy. Every later push to that branch that changes this folder goes live by itself.

Then `https://live.turnwater.app/` answers `Turnwater live 1`. Cloudflare makes that address itself from `wrangler.toml`.

## Build the game with it
`VITE_LIVE_API=wss://live.turnwater.app bash lab/gunfights/build_guns.sh <out>`. Without it the page has no live fights outside claude.ai.

## Test
`npm install && npm test`, and in a browser through a slow or broken line: `lab/gunfights/live_site.cjs <page> friends|weak|down|full|sheet` (page built with `VITE_LIVE_API=ws://localhost:8790`).
