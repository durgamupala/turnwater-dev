# The street you can walk in

Bakes the painted first street's own walls, roofs, stones and church into light pieces for a phone, after the layout in `game/src/foot/town.ts` (copied into `plan.py`).

Needs `/home/user/bk` (unpack `turnwater/gun_fights/street_scene/scene.tar` from the project files, put `24dec/` on top, `lab/gunfights/place/st.py` is the newest scene), `toktx`, and `WORK` (default `/home/user/walk/`) with `bakery_grey.glb`.

1. `python3 layers.py` : the photo stack `detail.ktx2` and `mean.json` (once).
2. `python3 town.py` : builds everything, leaves out what nobody can see from the street, lanes, yard and bakery roof, lays out the light pictures: `town.blend` (1 min).
3. `python3 bake.py <piece> 16` : light (near, far 4 min each, the others 1 min). `gone` at the end = without the bakery and the two shut houses; pack `<piece>_gone` into another folder and keep only its light picture and json.
4. `python3 pack.py <piece> game/public/street`, `node squeeze.mjs game/public/street/*.glb` (needs `meshoptimizer`; set `MESHOPT` to a folder that has it), `python3 probe.py game/public/street` (sun and shade for people; run it with Blender's python).

Look at it: `game/walk_look.html?p=church,far,near,back,shut,ground,walls&cam=s,y,w,toS,toY,toW`. In the game: `game/src/foot/baked.ts`.

Learned: every box gets its own tiny extra size, because shared planes flicker and bake black; the house fronts of st.py wind their faces inward; a face that shows only as a sliver must be found by looking round from every place (town.py, MUST), or holes appear.

Also learned: strips narrower than four dots (window bars, edges) carry light and tint in their corners (`_TINT`, `_LIT`, `_LITGONE`, pack.py), because picture packing mixes them with their neighbours; every house needs a solid inside while baking, or the sun shines through it from behind; loose earth faces under slabs must be told to look up. Bake `gone` before packing a piece, so that both lights land in its corners. `b.hands()` in baked.ts are the church clock's hands.

Windows: panes have no photo. Their corners carry the pane's size and a number of its own, and baked.ts draws a room behind them (`room()`), dim by day, lit by `hour.lamps`. Stones: `slab`, `kerb`, `step` and `trim` are cut each from another place of the photo (kit.py, OWN) and get their own shade in pack.py. New photos (CC0, Poly Haven): worn_rock_natural_01, scuffed_cement, 2k, into `/home/user/bk/tx/`.

Two ways out of the back lane (24 Dec): `yard` = the lane's end wall as long as it stands, `fallen` = the same place after a shell (show one, hide the other, load `fallen` only when needed; both bring their own floor), `gate` = the house over an arch at the far end with the sign "To the bridge" and a dark passage, always there. None of the three has a second light for the day the bakery is gone. In bake.py `yard` and `fallen` never see each other. Two floors at the same height bake black where they overlap: give one 4 mm.

## Your own house (home.py)
The outside of the player's house is a piece like the others (`home`). Its holes sit where `game/src/next/house.ts` has door and windows, the rooms behind are the game's own. `python3 home.py` puts it into an existing town.blend without touching the other pieces; town.py builds it too. A changed town.py moves the light places of every piece: bake all of them again (about 20 minutes, and 10 for the `gone` set).

## The grass morning
`FILM.mist` and `HOUR.mist` in `filmlook.ts`, `plot()` for the long grass, `gardens()` for what lies behind the yard. `AIR.uAirFrom` (cine.ts) = how far away the mist begins; without it things close by look washed out.

## Slow phones
`baked.fine.value = 0` leaves out the relief and the fine grain on close stones.

## Real walls and real hills (26 Dec)

Why the houses looked painted: `film.py` smoothed the wall photos and squeezed their colours on purpose, `baked.ts` then pulled stone, brick and
plaster toward one brown, and phones kept the first, 256-point copy of the photos (`lab/preview/late.txt`).

- `real_layers.py` puts unsmoothed photos into the same stack (`street/detail.ktx2`): layers 1 to 5 new, 19 = yellow brick, 20 = sandstone for trims.
  Nothing is baked again: shapes, light and tint files are the same; the tint is only used as dirt.
- `game/src/foot/baked.ts`: `FRONTS` = each house's own paint and kind of brick, by its place along the street. Change a house's colour there.
- `hills.py` cuts the sky out of a photographed panorama: `foot/hills/hills.ktx2`, hung on a ring of 900 m by `view()` in `grass.ts`.
  The modelled land (`land`) only shows while the first shell flies home.
- Phones get `detail.ktx2` packed as ETC1S: 6.8 MB instead of 18.6 with no difference to be seen; the memory on the phone is the same.
- Sources, all CC0, Poly Haven: panorama autumn_hill_view; the wall photos are named in `real_layers.py`.
- A phone picture of every place: `node places.cjs OUT 'name:s,y,w,ts,ty,tw,fov;…' [evening|mist]` (lab/footwalk/places.cjs).

## The church, second building (26 Dec)
`church.py` puts a new church into WORK/town.blend (walls with real openings, tracery, stepped door arch, buttresses): `DEEP=1 python3 church.py; python3 bake.py church 64; python3 pack.py church game/public/street; python3 lamps.py game/public/street church; node squeeze.mjs game/public/street/church.glb`. About three minutes in all.
Its glass (layer 13) and the colour of its cut stones are in `baked.ts`; `game/src/foot/church.ts` only grows the ivy. Every joint between arch stones needs darkness behind it (`behind`), or the sky shines through as white lines.

## Neutral light, one film grade (26 Dec)
Measured against 48 photos of streets and 56 of rooms (Lab medians, `lab/footwalk/lookmeasure.py name=glob …`): the old look was yellow in sun AND in shade (b 13, photos 4), hazy, and the rooms less than half as bright.
- Every thing arrives in the colour it has in neutral light: no warmth, no lifted blacks, no softening in a material, a texture or baked light.
- Light: `FILM` (sun, sky, air), `HOUR` (sky light on baked walls, grass, hills), `MOOD` in walk.ts (how wide the eye opens indoors), `HUE` in next/home.ts, `hour()` in bakery.ts.
- The film look is ONE last step: `FINISH` in foot/filmlook.ts. `?plain` in the address switches it off. Tune it there and nowhere else.
- Tests: `node lab/footwalk/looktest.cjs OUT/ VARIANTS.js` (same place, one thing changed at a time; `U=` page), `node lab/footwalk/faces.cjs OUT/` (hero, Bram, neighbours up close in sun, kitchen, bakery), `python3 lab/footwalk/skinmeasure.py OUT/` (skin; real skin in photos: hue 20 to 55, chroma 10 to 27).
- Wallpaper and wall boards (`next/home/paper_d`, `beads_d`) are our own generated pictures (z-image-turbo, $0.005 each), evened out so that no light is left in them. For house fronts the scanned walls looked more real than generated ones.
- `washing.py OUT` makes the washing (real cloth simulation), `twig.py` the leaf twig.
