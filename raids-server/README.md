# Echo Raids server (not live yet)

Lets real players find and raid each other's camps, with trophies, revenge and a board. The game works without it
(practice camps and friend links).

- `schema.sql` tables (private schema `tw`) and the functions that hold every rule. Safe to run twice.
- `handler.ts` checks what the game sends; `index.ts` is the Supabase Edge Function around it. `npm run build` makes one file.
- `npm run local` runs the real rules on this machine for the game to talk to; `tools/game/test_raids_online.mjs` plays them with
  three phone-size pages.
- `npm test` runs the whole service against a real Postgres in the test process.

**What is kept about a player:** a random id, a hashed key, a camp name picked from two lists, the packed camp, trophies, and
when they were last seen. No email, no IP address, nothing typed. `forget` deletes all of it.

**Fake scores:** a raid is opened by the server and can be closed once, by the player who opened it, only if the server's own
clock and the star rules allow the result. The server works out the trophies. A modified game can still claim a raid it did not
win, at the speed of a real one: at most 40 a day, and never the same camp twice in 12 hours except for one revenge.

**The Daily Rift's board** (`score`, `day`): a player's best score of the day, up only when they ask for it. The server refuses a score
that day's waves cannot give, or one that came faster than the waves do.

**Walking out:** the raid opens when the player taps to begin, after everything has loaded. From then on, leaving counts as a loss.
A result that could not be sent is kept on the device and sent again for half an hour.

**In the game:** `game/src/net/raids.ts`. Without `VITE_RAIDS_API` at build time nothing about it is shown or sent. With it, a player
still has to choose "Open your fire to other players" before this device sends anything.

**Going live** (needs the owner's yes, it costs about $10 a month): a new Supabase project of its own, run `schema.sql`, deploy
`.build/index.js` with JWT checking off (the function does its own), then build the game with `VITE_RAIDS_API` set to its address.
