# The soldier in the animated-film look
Everything comes from CC0 MakeHuman assets (made with the MPFB2 add-on in headless Blender 5.1) and code; no scans.
1. `sbuild.py` makes the man and his plain clothes (s1.blend). `mpfbload.py` starts the add-on without a window; its paths point at the unpacked asset pack.
2. `sdress.py s1.blend s2.blend` turns shirt and jeans into tunic, trousers and wrapped legs; adds collar, belt, pouches, strap, bag, two hats, rifle.
3. `sbake.py s2.blend out 2048` makes three details (10,100 / 3,100 / 1,150 triangles with both hats) and one picture. The coat is grey: each man's dye comes from the game.
4. `fitfilm.py army.bin out film_a.bin` puts him on the crowd's bones, so every clip fits. `film.sh` runs 2 to 4.
