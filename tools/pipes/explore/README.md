# Buildings you walk into, for the 3D town

1. `bakery.py` / `workshop.py OUT.blend`: the building (shell.py), its things (furnish.py: free Poly Haven CC0 models, baked-by-code bread, cloth sacks), hinges, use points, collision (`col_*`; `col_thin` stops feet, not the camera).
2. `lighten.py IN.blend DIR [factor] [px]`: light copies of the things and one shared picture for them.
3. `light.py DIR/low.blend LIT all [px] [samples]`: sky light, bounced light and lamps baked per floor. Direct sun is left out: the page's own sun does that, so doors let light in and people cast shadows.
4. `pack.sh LIT DIR recipe WORK OUT`: glb, KTX2 pictures, light maps. Needs KTX (toktx) and GT (gltf-transform).
5. `litroom.ts`: loads the result in three.js. `view/`: the test page and camera used here.

`views.py ... back` paints faces that look the wrong way red. Red squares where two equal faces cross are harmless.

## Single pieces under old node names (the player's house)

`homeset.py join FULL.glb X.blend`, `METAL=1 lighten.py X.blend DIR 1 PX`, `homeset.py write DIR/low.blend DIR OUT.glb`: every moving part becomes one mesh, one picture a piece, hinges and `tw` words kept.

## Learned

- Run one `lighten.py` at a time: its three bakes take about 5 GB together and a second one gets killed.
- Test with 512 px / 12 samples first (`light.py ... all 512 12`): small letters and thin bars look black there and are right in the full bake.
- `mute` in a TABLE entry takes colour out of a photographed material, `even` calms cloudy patches that repeat, HEAL in pack.py removes marks that repeat.

## Notes of 24 Dec

- `denoise.py` cleans the baked light with Open Image Denoise's lightmap filter (pip: pyoidn; set OIDN to its libOpenImageDenoise.so). Blender's own denoiser kept the grain and every room looked speckled. Light is now stored as a cube root (`curve` in room.json).
- Look settings with it: inside 5, outside 1.25.
- `train.py`, `bridge.py`: day 2 train and bridge. `view/tb.sh NAME 1 1536 1536 12` builds, lights and packs a test version in about two minutes.
- A door that must be lit from both sides stands away from the wall during the bake (`shift` in its tw puts it back).
- Film look: `film.py` runs per layer in pack.py (TABLE key `film`), `Kit.round` in shell.py softens edges, light.py uses the film sky and sun. View with inside 5, outside 1.4, sun 4.4.
- REPAINT in a recipe recolours one thing at pack time, without a new bake (the bakery's counter lamp).
- Bakery, full light of 24 Dec: fresh reviewer "ship", shop 8, front 7, bedroom 6. 5.94 MB, about 61,700 visible triangles.

## Notes of 25 Dec (bridge, train, workshop)

- `tw_sheets` in the scene (list of materials): their faces keep the lay of their own picture in the light map, one piece per wall. Without it every fold of a rock face became a few dark pixels.
- Long pieces rule the light map: a 55 m strip in one piece sets the scale for everything. Build kerbs and rails in 11 m lengths that do not touch. light.py turns long strips straight before packing.
- Strips narrower than a pixel and a half are missed by the bake; `denoise.py` gives them their neighbours' light instead of black.
- What is hidden until later (broken bridge ends) is lit in open air with `shift` and moved back at pack time.
- `ONE_SIDE` in a recipe drops the hidden sheet of a two-sheet cloth (dark flecks otherwise).
- A light node of a child (`arches_*`) may have its own `light` share; `parent` keeps it on the piece that falls.
- `view/view.ts` takes `&also=NAME` to show two sets together (bridge and train).
- `tw_black` in the scene: narrow faces darker than this (half buried, or too thin for the bake) take the light of the nearest faces that look the same way (`lend` in denoise.py). Black table legs, kerbs and rods came from this.
- Two pieces of land or rock must share their edge points. Overlaps leave cracks or show a part that was lit while hidden.
- Dark holes (a tunnel) need a black material (`soot`): the page's own sun does not know they are dark.
- Polished metal in the shade draws black: use `worn` for parts that sit between others.
- The test page's shadow box is small; `"box": 100` in shoot.mjs options for wide views, else shadows look cut.
- pk.sh style packing: higher Q = better pictures and bigger files; TP must be a multiple of 32.

## Notes of 25 Dec (hills, the fall of the bridge)

- Hills: `fade()` ends the country in a round slope. Letting land sink straight down gives saw teeth. Fields share one picture under a tint: a TABLE entry with `as` and `shade`.
- Woods are single round crowns (`crown`, `grove`), `round: 1` in TABLE smooths their edges. `foliage.py` paints the leaf picture.
- Where a cliff sinks into a slope, let its ledges fade first and use a few broad faces. Narrow strips squeezed together turn into dark streaks. Bushes take their place from the built rows, so none hangs in the air.
- Trees on the pale far ridges baked shadows onto them: re-light after every change of the land.
- `fall_sim.mjs` works out the fall once (Rapier, on the computer): `node fall_sim.mjs <path of rapier3d-compat> <out folder>` writes `fall.json` and `fall.bin`. `fall.ts` cuts the delivered meshes along the same cells and plays it back. Change the cell list in one and the files must be made again.
- Solver lessons: make the moving body new at its release (a fixed body switched to a moving one hangs in the air); shrink the hulls a little or overlaps shoot plates away; everything that stays standing needs a box, the deck and wagons too, or pieces fall through it.
- Judge a fall on film inside the game, not on stills of its end. The game's old land was still drawn over the new one, seen only there.
- Leaf faces far off get two to four pixels of light, and one in eight gets none and turns black. Run `leaves.py LITDIR outside` once after `light.py`: it takes each corner's light from the faces around it. Only for full light; quick tests still show dark patches.
- Leaves must not shine: `litroom.ts` takes the slant glare off the layer named `tree`.
- Where two pieces of land meet with other points, let each reach down under the other, or the sky shows through as a white line.
- Testing the story: step at most about 45 frames per call. Everything that waits on a promise stands still during one long call.
- `torn.py` makes the picture for broken stone out of one plain patch of a scan. A wall's picture on broken blocks looks like planks.
- After a break, film the whole scene that follows, each choice to its end. The still pictures of the bridge never showed that two men stood in the air.

## A bridge half that may stand (25 Dec)

- Reckoned: a 3.2 m pier topples as soon as the arch on one side is gone, whatever is under the half arch. A stop pier of 5.8 m holds (line of force .70 m off the middle, limit .97). So `ARCHES` and `PIERS` in `bridge.py` list every opening; the break is the far face of the thick pier. `fall_sim.mjs` has the same far `ARCHES`; it writes them into `fall.json` for `fall.ts`.
- Real viaducts do the same: every fourth to sixth pier thicker.
- `torn()` makes a torn wall: long and short cut stones at the skins, field stones in mortar between them, none past the curve the arch had.
- A solver run can throw one stone far away: look at `still high at the end` and `widest` it prints, and change `N` when they are odd.
- Film pages only after the loading bar is gone (`.ld`), or the page walks you back to the kitchen in mid-film.

## A plain street house (trial, 25 Dec)
`house.py` with `house_street.patch` (against vhd14y 5caf16d5, `foot.html?deep&deep2`). It lost the blind comparison to the street's own way: `HOUSE_TRIAL.md`. New and usable for other buildings: scene `tw_sun` (sun direction), `tw_sunmap` (baked sun shadows, `light_sun`), a recipe's `stain(co, no, mat)` (weather picture, `light_stain`). Buildings without them stay as they were.
