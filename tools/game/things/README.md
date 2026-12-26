# Real bread, basket, cushion and coats (26 Dec)
Picture first, then 3D, then made light. Nine things: round, long and tin loaf, plait, roll, overcoat, jacket with scarf, bread basket, cushion.

1. `pictures.py` / `pictures.json`: the source pictures, prompts and seeds (z-image-turbo). `boot.sh`, `rent.py` (on branch jgerbs): the rented machine that made them 3D, one hour, about $0.70. Sculpts: agole, branch claude/project-thread-jgerbs, pipes/things.
2. `pack.py job.json` (Blender python; jobs: `breads.json`, `cloths.json`, sculpts beside them): stood upright, real size, one closed skin, three versions each, colour and relief baked into one picture.
3. `colours.py <folder> <breads|cloths>`: seams, holes, grey shine and too much orange mended.
4. `SMALL=1 finish.sh <folder> <name> game/public/foot/things`: squeezed (3.8 MB for all).
5. `bread_light.cjs <page>`: the room's baked light at every old loaf, into `game/src/foot/breads.json`. `rolls.py`: rolls dropped into the basket. `sill_light.py`: dark places of the old box and bowl taken out of light_ground.webp; run once after every new bake of the bakery.

In the game: `loaves.ts` (loaves, many at once, three versions by distance), `cloths.ts` (coats, hat, cushion in the kitchen), `bread.ts` paper(), `bakery.ts` (what goes, what comes). `?oldbread` shows the plain loaves.
Loaves keep the old places; old loaves are cut out of thing_ground by their boxes (bakery_places.json).
Left: loaves of one kind share one shape (mirrored, turned, sized).

## The counter (26 Dec, second part; no rented machine)
- `counter.py <work> <out>`: walnut boards from pictures (`LIST=counter_pictures.json pictures.py`), the scanned board "wooden_cutting_board" (Poly Haven, CC0), paper, string, turned brass scales with weights, cash box. Heights and outlines are the old ones; every piece keeps the old piece's place in light_ground.webp (`dump_near.cjs` writes near.json). `litroom.ts` own(): pictures of one's own in the room's baked light; metal shows an imagined shop (window, walls, floor).
- `wicker.py`: the scanned basket "wicker_basket_01" (Poly Haven, CC0), same size as the box that stood there. `rolls.py wicker.glb rolls_wicker.json 17 .150 .098`.
- `wrap.py`: a stiff sheet falls over the turned loaf and folds itself: the paper round the loaf he gives.
- `finish.sh` with Q=255 for all three. `?oldcounter` shows the plain counter.
