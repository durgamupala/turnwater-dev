# Day 7, the land-ship: rough test
`rules.js` holds three sets of rules (a tear, b lead, c hands), `index.html?v=a|b|c` draws them in boxes, `bots.mjs` plays them (`V=c N=40 EASE=1 node bots.mjs`), `play.cjs <port> <folder>` is the paused server for AI players and `PLAYER.md` their brief. Story rules: project files turnwater/story_map/day7_rules.md.

## The finished fight (24 Dec)
Page `game/ship.html`; rules `src/war/ship_rules.ts`, look `ship_look.ts`, street with four stands `ship_street.ts`, marks `ship_over.ts`, page `ship.ts`. Flags: `?film ?stage=legs|arms|hands|heart ?end ?seed ?dpr`.
You push your field gun up the street (stands at 0, 14, 28, 40 m): after each part a tap starts the way, soldiers step out, a barricade stops you until you FIRE. `Ship.how` = 'tap' | 'hold' | 'auto' says who starts it.
- `bash bots_game.sh` (`N= EASE= FROM=`): bots on the real rules. Wanted: usual about 55-65% at the first try, 90% at the second.
- `node play_game.cjs <port> <out> <ship.html address> [more flags]` + `PLAYER_GAME.md`: paused play for AI players, two thumbs.
- Pictures: `lab/warmap/place/landstreet.py` (`p=0|14|28|40 share=1 w=1240 h=1800 spp=20`, 4 min each; `gun=1`; `block=1 p=58 px=150`), `landship.py` (the ship's parts), `landdoor.py`, `marshal_mesh.py`, then `land_pack.py <folder> game/public/war`. MODELS needs the house names without `_lod1` too.
- In a built town: `lab/preview/build_town.sh`, `pack_planes.py` packs marshal.bin.
- After two losses `Ship.town` is true: the town's guns break his hands and doors, neighbours go up the street with you, and you can't lose any more; the last blow stays yours. Bots `EASE=2`: everybody who touches the screen wins. Losses are kept as beats `landship lost 1|2`, such a win also sets `tower hurt`. `ship.html?calm` starts there, for a player who never fights.
