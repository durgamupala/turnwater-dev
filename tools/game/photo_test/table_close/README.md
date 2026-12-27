# The kitchen table, close (27 Dec 2026): the first thing that moved the score. Not in the game yet

One blind round, one fresh reviewer, two views each (1 = video game, 10 = certainly a photograph):

| | whole picture | the table alone |
|---|---|---|
| table in the game now | 3, 2 | 3, 2 |
| this table | 4, 4 | 5, 5 |
| real photograph | 10 | 10 |

Gain 1.5 on the whole picture (exactly the bar that was set), 2.5 on the table. Only one reviewer, so read it as "clearly better", not as a measure.

What is new, all at once: scanned cups, plates, teapot, crock, pears, board and flowers (Poly Haven, CC0), our own real loaf cut open with a photographed crumb, a gingham cloth that fell in a cloth simulation (photo weave, CC0), light and touching shade worked out for the table alone, steel and glaze that mirror the room.
`build.py OUT spp` (Blender 4.5) sets the table and works out the light, 4 min; `pack.py OUT` cleans the light and tones the colours; `page.js` puts it in the running game page; `v.py` takes the views.

Still named: seams and blotches on teapot and crock (light places too small there), holes of the bread too alike, squares of the cloth too regular, room behind (sack, wall boards) like game parts.
Before it can go into the game: 178,000 triangles must come down to about 40,000; pictures as KTX2; the served plate, eggs, toast, glass and butter need their places again; evening light; contact check. Solid: everything on the table and the table. Soft: flowers, hanging cloth.

Traps: `materials.clear()` in Blender forgets which face has which material. Of two sets of picture places only one survived the join: copy the right one by hand. Leaves are two faces back to back, a light bake makes them black: read the light from a ball hung in their place. A black spot in a light picture is real shade, do not fill it.
