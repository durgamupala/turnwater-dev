# Real bread, basket, cushion and coats (26 Dec)
Picture first, then 3D, then made light. Nine things: round, long and tin loaf, plait, roll, overcoat, jacket with scarf, bread basket, cushion.

1. `pictures.py` / `pictures.json`: the source pictures, prompts and seeds (z-image-turbo). `boot.sh`, `rent.py` (on branch jgerbs): the rented machine that made them 3D, one hour, about $0.70. Sculpts: agole, branch claude/project-thread-jgerbs, pipes/things.
2. `pack.py job.json` (Blender python; jobs: `breads.json`, `cloths.json`, sculpts beside them): stood upright, real size, one closed skin, three versions each, colour and relief baked into one picture.
3. `colours.py <folder> <breads|cloths>`: seams, holes, grey shine and too much orange mended.
4. `SMALL=1 finish.sh <folder> <name> game/public/foot/things`: squeezed (3.8 MB for all).
5. `bread_light.cjs <page>`: the room's baked light at every old loaf, into `game/src/foot/breads.json`. `rolls.py`: rolls dropped into the basket. `sill_light.py`: dark places of the old box and bowl taken out of light_ground.webp; run once after every new bake of the bakery.

In the game: `loaves.ts` (loaves, many at once, three versions by distance), `cloths.ts` (coats, hat, cushion in the kitchen), `bread.ts` paper(), `bakery.ts` (what goes, what comes). `?oldbread` shows the plain loaves.
Loaves keep the old places; old loaves are cut out of thing_ground by their boxes (bakery_places.json).
Left: the board under the cut loaf and the counter's wood are coarse close by; loaves of one kind share one shape (mirrored, turned, sized).
