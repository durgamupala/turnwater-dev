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

## Game-ready cards (16 Dec, hair/curl_cards.py)

    python(bpy) hair/curl_cards.py -- W_full2_pre_fabric.glb OUT ama    # ~1 min CPU -> OUT/ama_hair_bl.glb, hair.json, atlas + band png

Same guides as curl_fibers, baked onto 1,331 alpha cards (our own fibre-clump atlas, 16 variants), under-layer and woven
band, one mesh `ama_hair` (22.8k tris, 23.3k verts < 0.85 x body), on 10 hair_cK_J chains with tw_springs as scan_hair.py.
hair.json gates PASS (cover 1.0, clear 0 mm). springs.py (Idle/Walk/Jog/Sprint, 30 fps) PASS: walk tip swing 31 mm,
jog 158, sprint 172, no tips inside. Sheet ama_hair_cards_1.jpg. Card alpha is soft (glTF BLEND); CURL_ALPHA=mask for
an alpha test. Close up the cards read less curly than the render fibres: next, coil-shaped card geometry.

Round 2 cards (people thread: crown read as a fur cap with tips up, band sat on top): crown/scalp cards lie flat in
the scalp's plane (no twist, no crossed ribbon, tips tucked 4 mm), small in-plane curl waves, long root fade on short
cards; band pressed to the head (3.5 mm forehead, 6.5 mm sides, 10 mm back) with crown hair 10-24 mm off the scalp so
it bulges over it; cards crossing the band pressed to 4 mm under it; hanging cards snake as coils (4-7 mm, a turn every
5-8 cm, 18 mm segments). 28.7k tris, 29.1k verts, gates + springs PASS. Sheet ama_hair_cards_2.jpg.

Round 3 cards (12:09 review: crown = dense flat mat, band = low sweatband, cards matte black): crown = 180 coil clumps
(crossed pair of ribbons, 2.6-3.4 cm, arching 1.3-2.1 cm off the scalp) over a dark scalp cap 2.5 mm off the skin; band
3 cm wide, raised to the hairline; 22 short curls at the temples in front of it running back under it; card sheen
spec 0.2 / rough 0.55, atlas albedo x0.7. 28.3k tris, gates + springs PASS. Sheet ama_hair_cards_3.jpg. Open: a few
leaf-edged grey clumps on the crown outline in the key light.
