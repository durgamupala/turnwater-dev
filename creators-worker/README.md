# Turnwater creator access (free codes for creators)

Everything here runs on free plans. Nothing is live until launch day.

| Piece | Where | Cost |
|---|---|---|
| Creator page | `/creators/` on turnwater.app (GitHub Pages) | free |
| Press kit | `/press/` (+ zip of logos and art) | free |
| Review queue | `/creators/admin.html` (needs the admin token) | free |
| Code service | this Worker, Cloudflare Workers + KV free plan | free (100k requests/day) |
| YouTube check | YouTube Data API v3, 1 unit per check of 10,000/day | free |
| Twitch check | Twitch Helix app token | free |
| Email | Resend free plan, 100/day and 3,000/month. Codes are shown on screen too, so email is a bonus. | free |
| Bot check | Cloudflare Turnstile (optional) | free |
| Unlock in game | `/creators/unlock-client.js`, Ed25519-signed, checked offline with the public key | free |

Cloudflare's own Email Sending only reaches verified addresses on the free plan, so it can't email creators. That's why Resend is used.

## How a creator gets a code
1. Picks a platform, gives their channel and email.
2. Gets a short phrase like `turnwater-k7p2xa` and pastes it in their channel description or bio. That proves the channel is theirs.
3. YouTube and Twitch: the Worker reads the public channel, sees the phrase and the audience size, and issues `TW-XXXX-XXXX-XXXX` on the spot (shown and emailed). At or above `MIN_YOUTUBE_SUBS` / `MIN_TWITCH_FOLLOWERS` it's instant. Smaller channels, hidden counts, and anything past `DAILY_AUTO_CAP` go to the review queue.
4. TikTok, Instagram, Kick, X, blogs, Discord and others go to the review queue. The owner gets an email and approves with one tap on the admin page.
5. One code per channel. A code works on up to `MAX_DEVICES_PER_CODE` devices.
6. The review page can also make a batch of up to 200 codes (for Keymailer, Woovit or a giveaway) and download them as a list.

Codes never contain "13" and skip look-alike characters (0/O, 1/I).

## How the game uses it (later, with the one-time unlock)
```js
import { hasUnlock, redeemCode } from "/creators/unlock-client.js";
const PUBLIC_JWK = { /* from make-keys */ };
if (await hasUnlock(PUBLIC_JWK)) unlockFullGame();
// Unlock screen:
await redeemCode("https://turnwater.app", PUBLIC_JWK, typedCode);
```
The Worker signs `{sku, src, code, device}` with the private key. Store purchases can later produce the same token (`src: "store"`), so the game has one unlock check.

## Deploy (about 15 minutes, once)
```sh
cd creators-worker
npm i -D wrangler
npx wrangler login                                  # or CLOUDFLARE_API_TOKEN=...
npx wrangler kv namespace create turnwater-creators # paste the id into wrangler.toml
node scripts/make-keys.mjs                          # PUBLIC -> wrangler.toml ENTITLEMENT_PUBLIC_JWK
npx wrangler secret put ENTITLEMENT_PRIVATE_JWK
npx wrangler secret put ADMIN_TOKEN                 # long random string
npx wrangler secret put YOUTUBE_API_KEY
npx wrangler secret put TWITCH_CLIENT_ID
npx wrangler secret put TWITCH_CLIENT_SECRET
npx wrangler secret put RESEND_API_KEY
npx wrangler secret put OWNER_EMAIL
npx wrangler deploy
```
Then set `API_BASE` in `/creators/config.js` to the Worker address (or uncomment the `routes` line in `wrangler.toml` to serve it at `turnwater.app/api/*`).

## Launch day
1. `PROGRAM_LIVE = "true"` in `wrangler.toml`, `npx wrangler deploy`.
2. `LIVE: true` in `/creators/config.js`, add the trailer id and passing screenshots, push.
3. Turn on the free platforms (see the creator program playbook).

## Limits to watch
KV on the free plan allows 1,000 writes a day. One creator sign-up uses about 6, one game unlock about 1, so roughly 120 creators a day fit. If it grows past that, move storage to D1 (free: 100,000 writes a day); the code keeps every read and write in a few small functions.

## Test
`npm test` runs the whole flow against an in-memory KV with fake YouTube, Twitch and email.
