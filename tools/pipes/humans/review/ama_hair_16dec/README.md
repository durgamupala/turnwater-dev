# Ama hair, natural curls (16 Dec WIP, hair only)

Code: hair/curl_fibers.py (build) + hair/curl_shots.py (face / 3/4 / back close-ups at 85 mm + 8 sides), CPU Cycles.
Input: people thread's posed G/idle_W.glb (private project files, not in this repo).

    python(bpy) hair/curl_fibers.py -- idle_W.glb ama_curls.blend --clumps 2600 --fibres 30   # ~1 min CPU
    python(bpy) hair/curl_shots.py  -- ama_curls.blend OUT --spp 40 --res 640                  # ~6 min for 3 close-ups

What changed vs the scan shell: 105k real fibres (Blender hair curves, Principled Hair BSDF, melanin 0.94-0.995) in
3,600 coiled clumps that follow the scan hair's own outline in layers; ~1,000 extra clumps grow on the scalp from under
the band and lie back over the crown; shell kept underneath as a smoothed, pulled-in, matte under-layer with its forehead
clump removed; new woven cotton headband (original ochre/indigo diamond print, folds, knot with tails).

Not yet: game asset (these are render curves; needs a card/mesh bake + spring weights for the engine), stray long
fibres, 2 small gaps at the back, flat-cut bottom edge in side views, band edge too crisp, knot tail stiff, real-photo
side-by-side (Commons search host blocked in this container).
