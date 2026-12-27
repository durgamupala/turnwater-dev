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

## Window view and fire (second blind round, another fresh reviewer)

| | now: whole / the part alone | new: whole / the part alone |
|---|---|---|
| table with window behind | 3 / view 3 | 4 / view 4 |
| at the sink, window | 3 / view 3 | 4 / view 4 |
| fireplace | 2 / fire 2 | 3 / fire 5 |
| real photograph | 10 | 10 |

The fire gains much, the window view only one point: our garden's own even rows and card-like trees shine through a picture made from it.
How: one shot of the garden from outside the pane, one of the grate without flames; a picture edit (p-image-edit, $0.01) of each; laid back on a relief of the same depths (`gard.py`, `fire.py`, `ed.py`, `relief.py`, `page2.js`). Indoors 146 garden meshes are then not drawn. Not solved: the open yard door, evening, the street window (people walk there).
The picture edit refuses a big upload with "Bad Request": send JPEG at quality 80, not 93.
The filmed flames are the old ones at 0.7 strength; logs and embers are the new part.
