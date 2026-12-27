# Is it the picture settings, or the place? (27 December, evening)

A rocky cove in sea mist (free CC0 scans from Poly Haven, light worked out in Blender) stood in the game's own page with the hero, beside the street and the room with one setting changed at a time. Four blind rounds, one AI reviewer each, 10 = certainly a photograph. Compare only within a round; half a point is noise.

| picture (whole / place alone) | round 1 | round 2 | round 3 | round 4 |
|---|---|---|---|---|
| real photographs | 9.5 | 9.5 | 9.5 | 9.5 |
| street by day with the hero, as the iPhone draws it (1.2 points) | 3.5 / 4.5 | | | |
| the same, sharp (2 points) | 3.5 / 4.5 | 2.5 / 3.5 | | |
| long lens; camera high; camera low | 2.5 / 3.5; 3 / 3.5; 3 / 4 | | | |
| mist; softer picture; mist, soft and longer lens | 3.5 / 4.5; 3.5 / 4.5; 3 / 4 | | | |
| dusk | 4 / 5 | 3.5 / 4.5 | | |
| street without the hero: day; dusk | 4 / 4.5 | 3.5; 4.5 | 2.5; 3 | dusk 2.5, softer finish 3 |
| room: as the iPhone; sharp; evening | 2.5 / 3.5; 3 / 4.5; 2.5 / 4 | sharp 2 / 3 | | |
| cove with the hero | 3 / 4.5 (coarse stones) | 3 / 4.5 | | |
| cove without the hero | 4.5 (coarse stones) | 4.5 and 4.5 | 4 | 4, softer finish 3.5 |
| the same cove, traced offline at full detail | | | 5.5 | |

The hero alone got 1.5 to 2.5 everywhere.

- Settings: only dusk helps (half a point to a point). Sharpness did nothing in the street and half a point to a point in the room. Long lens, high and low camera are worse. A softer finish is noise.
- Place: the cove is about one point better than the street by day, and level with the street at dusk in round 2. It is not a way to photo quality by itself.
- He takes off half a point to one and a half in every place.
- Even without a phone's limits the same scans get 5.5: blurred ground close by, stones that do not touch the sand properly.

Cost, software browser, one run each: street 2475 ms (391k triangles, 168 calls), cove 358 ms (309k, 31 calls) at 1.2 points; 4976 and 709 ms at 2 points (cove without him). The cove reads one picture that already holds colour and light. Pictures of the cove, by calculation as ASTC 4x4: about 53 MB, shapes 13 MB. Nothing measured on a phone.

Not a game part: no solid edges in the cove, he only stands there. Order: dl.py, dl2.py, lib.py, lib2.py, bake.py, pack.py, cove.cjs; scene.py holds the layout, trace.py the offline picture, set.cjs the settings, fp.py cuts photographs out of round pictures. Paths point to /tmp/w14.
