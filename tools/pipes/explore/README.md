# Buildings you walk into, for the 3D town

1. `bakery.py` / `workshop.py OUT.blend`: the building (shell.py), its things (furnish.py: free Poly Haven CC0 models, baked-by-code bread, cloth sacks), hinges, use points, collision (`col_*`; `col_thin` stops feet, not the camera).
2. `lighten.py IN.blend DIR [factor] [px]`: light copies of the things and one shared picture for them.
3. `light.py DIR/low.blend LIT all [px] [samples]`: sky light, bounced light and lamps baked per floor. Direct sun is left out: the page's own sun does that, so doors let light in and people cast shadows.
4. `pack.sh LIT DIR recipe WORK OUT`: glb, KTX2 pictures, light maps. Needs KTX (toktx) and GT (gltf-transform).
5. `litroom.ts`: loads the result in three.js. `view/`: the test page and camera used here.

`views.py ... back` paints faces that look the wrong way red. Red squares where two equal faces cross are harmless.
