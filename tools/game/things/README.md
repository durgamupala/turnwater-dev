# Real bread, basket, cushion and coats (26 Dec)
Picture first, then 3D, then made light. Nine things: round, long and tin loaf, plait, roll, overcoat, jacket with scarf, bread basket, cushion.

1. `pictures.py` / `pictures.json`: the source pictures, prompts and seeds (z-image-turbo). `boot.sh`, `rent.py` (on branch jgerbs): the rented machine that made them 3D, one hour, about $0.70. Sculpts: agole, branch claude/project-thread-jgerbs, pipes/things.
2. `pack.py job.json` (Blender python; jobs: `breads.json`, `cloths.json`, sculpts beside them): stood upright, real size, one closed skin, three versions each, colour and relief baked into one picture.
3. `colours.py <folder> <breads|cloths>`: seams, holes, grey shine and too much orange mended.
4. `SMALL=1 finish.sh <folder> <name> game/public/foot/things`: squeezed (3.8 MB for all).
5. `bread_light.cjs <page>`: the room's baked light at every old loaf, into `game/src/foot/breads.json`. `sill_light.py`: dark places of the old box and bowl taken out of light_ground.webp; run once after every new bake of the bakery.

In the game: `loaves.ts` (loaves, many at once, three versions by distance), `cloths.ts` (coats, hat, cushion in the kitchen), `bread.ts` paper(), `bakery.ts` (what goes, what comes). `?oldbread` shows the plain loaves.
Loaves keep the old places; old loaves are cut out of thing_ground by their boxes (bakery_places.json).
Left: loaves of one kind share one shape (mirrored, turned, sized).

## The counter (26 Dec, second part; no rented machine)
- `counter.py <work> <out>`: walnut boards from pictures (`LIST=counter_pictures.json pictures.py`), the scanned board "wooden_cutting_board" (Poly Haven, CC0), paper, string, turned brass scales with weights, cash box. Heights and outlines are the old ones; every piece keeps the old piece's place in light_ground.webp (`dump_near.cjs` writes near.json). `litroom.ts` own(): pictures of one's own in the room's baked light; metal shows an imagined shop (window, walls, floor).
- `wicker.py`: the scanned basket "wicker_basket_01" (Poly Haven, CC0), same size as the box that stood there.
- `finish.sh` with Q=255 for all three. `?oldcounter` shows the plain counter.

## The loaf he gives, its paper, the rolls, his towel (26 Dec, third part; free apart from 10 source pictures, 5 cents)
A photograph from straight above plus a depth model gives crisper bread than a sculpt: the crust is as sharp as the picture, one round chart, no seams.
1. `LIST=bread_pictures.json pictures.py`, also `paper_pictures.json`, `towel_pictures.json`. Depth: onnx-community/depth-anything-v2-small, model.onnx (Apache 2.0), on the processor.
2. `overhead.py <pictures> <model.onnx> <out>`: loaf (25 x 23.6 cm, 12.6 cm high, as the hands were fitted to), five rolls, folded towel. `thin.py <out>`: three versions of each.
3. `paper.py <kraft picture> <model.onnx> <out>`: the creases of a crumpled sheet, into the free corner of the same picture. `wrap.py given.glb <out> paper_h.npy`: that sheet falls over the turned loaf, its edge torn.
4. `settle.py`: rolls dropped into a basket with rigid bodies until they lie still (rolls_wicker.json: wicker.glb basket_mid, 15, .165 .105; rolls.json: cloths.glb basket_mid, 20, .13 .09). `gaps.py`: widest gap under a roll, deepest cut into another (0).
5. `SMALL=1 Q=255 finish.sh <out> given ...`; wrap.glb by gltf-transform meshopt.
Lessons: filmlook.ts calm() takes warm brown for the kite's red and turns it blue-grey: userData.calm = true on bread. Relief pictures count from the top here: normalScale (1, -1) (was wrong for bread, baskets, coats, cushion).
