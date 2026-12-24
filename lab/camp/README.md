# Day 6: staying unseen in the Marshal's camp (rough test, plain boxes)

Three sets of rules on the same three camps, `index.html?v=a|b|c`:
- `a` still: the world stands still while you walk, until your breath is out; then stop where nobody sees you.
- `b` hands: you walk a set way (hold GO, or BACK); hold a guard with another finger and he stands still, too long and he feels it.
- `c` echo: caught, the night starts again and the you of last time walks along; the guards run after that one.

`rules.js` rules and camps, `bots.sh` test players (about a minute, `N=24`), `play.cjs <port> <out>` paused server for AI players with the brief `PLAYER.md` (give each a different ORDER of a, b, c).
Fixed by the story: no shot is fired by the player, losing never locks the hut, Rook's news decides the way in (not in this test yet), the hut is the prize.

## 24 Dec: first three players, and the mix
All three (a commuter, a shooter fan, a town builder fan; each a different order) said yes to `a` or `c`, never `b`, and each asked for the same mix: the breath of `a` plus the old self of `c`. Another go: a 8/9/8, c 8/7/8, b 3/6/3. Being seen felt fair: a 7/8/8, c 6/5/5. `b` also had a fault (the thumb on GO pressed THIS ONE AGAIN), fixed after.
`?v=d` (now the default) is that mix: `both` in rules.js. New in it: a moment that shows who saw you, a ring as wide as your breath reaches, sliding round tent corners, each camp harder. Brief: `PLAYER_MIX.md`.

## The finished night (24 Dec)
The rules "both" won and are now the game: `game/camp.html`, `game/src/war/camp.ts` (page), `camp_rules.ts` (rules), `camp_hut.ts` (the room), `camps.json` (the three camps). Pictures: `lab/warmap/place/camp.py` + `market_pack.py`, and `hut.py`.
Bots on the real rules: `bots_game.sh`. New players: `play_painted.cjs` with `PLAYER_PAINTED.md`. `rules.js` and `index.html` here are the old rough test.
