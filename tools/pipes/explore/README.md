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
