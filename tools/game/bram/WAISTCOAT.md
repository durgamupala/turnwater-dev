# Bram's clothes and skin, straight on the finished file (26 Dec)
From the top of the repository; bram2.glb is the older file that still has his whole shirt.
1. `node tools/game/bram/dump.mjs tools/game/bram/bram2.glb geo2.json` and the same for the finished `game/public/foot/bram3.glb` as geo3.json. geo3 must come from commit 26ca6ada, before this tailor ran.
2. `python3 tailor.py geo2.json geo3.json new.json` (numpy, scipy, scikit-image): waistcoat, straps, and everything on his chest on one soft field of bones.
3. `node dress.mjs old.glb new.json out.glb [body.ktx2]`.
4. His picture: `node unpack.cjs body.ktx2 body.png`, `calmskin.py dump body.png body_calm.png`, `node pack.mjs body_calm.png` (needs ktx2-encoder and sharp).
Why it tore: the sides of the waistcoat were a second skin glued to the shirt, following the arm. Two layers that follow different bones cross each other in some pose; give every layer the bones of its place, not of its own points.
Look at it: lab/footwalk/bramcoat.cjs.
