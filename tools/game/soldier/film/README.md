# The soldiers in the animated-film look
Three men (a: older, broad jaw; b: lean and young; c: round face), two hats, moustache and beard as extras. Everything comes from CC0 MakeHuman assets (made with the MPFB2 add-on in headless Blender 5.1) and code; no scans.
1. `sbuild.py out.blend a|b|c` makes the man (body and face targets, skin, brows, hair, plain clothes). `mpfbload.py` starts the add-on without a window; its paths point at the unpacked asset pack.
2. `sdress.py s1a.blend s2a.blend` makes tunic, trousers and wound leg cloths, lets the wool fall as cloth over his body (Blender's cloth, 34 steps), then sews on collar, pockets, straps, belt, bag, hats, rifle. `ref_face.npy` says where on a face a moustache grows (`sdress.py old.blend x ref` writes it).
3. `sbake.py s2a.blend out 2048` makes three details (8,900 / 2,800 / 1,000 triangles, both hats and both beards counted) and two pictures from the fine shape: colour with shade in the folds (and see-through hair), and the folds themselves as a normal picture. The coat is grey: each man's dye comes from the game.
4. `fitfilm.py army.bin out film_a.bin` puts him on the crowd's bones, so every clip fits. `film.sh a` runs 2 to 4 (4 minutes a man). `peek.py` draws a blend file from any side.
`face.py` (used by `sbake.py`, fourth word a, b or c): lays a drawn front portrait on his head by paired points (MARK) and paints lighter irises. Without a portrait he keeps his own skin.
Movements: `moves/` (README there). `moves/jerk.py` measures every clip for joints that go out and back.
