# Outside places for the later scenes
One patch for each scene thread, made against the newest commit of its branch (noted in the message to the thread). In the root of the repository:
`git fetch origin claude/project-thread-r9b34p && git show origin/claude/project-thread-r9b34p:tools/game/inch_places/late/NAME.patch | git apply --3way`
- s15_20: places/snowtown.ts, plain.ts. s21_28: places/skymarket.ts, airship.ts, camp.ts, pile.ts. last: places/hillcity.ts, haldenhill.ts, beach.ts.
- places/skin.ts lays the photos of inch/detail.ktx2 (Poly Haven, CC0) on every plain material under a root, by the name of the mesh, then by its colour. One line per stage: `const off = skin(gl, root)`, and `off()` in free. A material with `userData.noskin` is left alone.
