# The kitchen table and the embers, for the game

Game code: `game/src/next/laidtable.ts` (called by `home.ts`). Files: `game/public/next/home/table/`, all named in `game/tests/foot_files.txt`.
Look and method were found in `tools/game/photo_test/table_close/` (blind rounds, sources of the scans, traps). All scans are CC0 (Poly Haven); the loaf is our own.

## Make it again
1. Scans into `/tmp/w11/ph` (`table_close/get_scans.py`), room shapes as `kitchen_walk` writes them (`meta.json`, `P.bin`, `I.bin`).
2. `table.py OUT 64 colour`, then `morning`, then `evening`, all into one folder (Blender 4.5 as a Python module, 0.5 + 4.5 + 4 minutes on 4 cores). The first run lets the cloth fall and keeps it in `fall.npy`.
3. `shapes.py OUT game/public/next/home/table` (15 s), `hearth.py DEPTH.npz hearth_picture.png game/public/next/home/table`.
4. `cross.py` counts triangles of the cloth and the ware that cross table or chairs: must be 0.

## What it costs
| | old table | new |
|---|---|---|
| triangles, looking at the table | 410,263 | 402,554 |
| draw calls | 191 | 183 |
| looking at the fire | 281,441 | 276,857 |
Light is read from a picture where the rest of the room adds up seven windows and three lamps for every point. Only the light of the present hour is kept; the other is fetched when the hour turns.

## Solid and soft
- Solid: table, plates, cups, saucers, teapot, crock, bowl with pears, board, loaf, glasses, cutlery, hearth. He stops at the table from all eight sides.
- Soft: the hanging part of the cloth, the flowers.
- Places: eggs on the first plate, toast flat on the cloth beside it, tea in the first cup, the juice bottle at the table's end. The hot pan and the kettle go back to the stove: the laid table has no room for them.

## Traps
- `calm()` in filmlook.ts takes colour out of everything in the house: these materials say `userData.calm`, their colours are right already.
- Gilt is metal, and metal has no colour in a bake: `colour` runs with the metal switched off, otherwise all rims turn black.
- Real holes in the picture must be filled outwards from the islands, or the seams get dark lines.
- The low evening sun is left out of the light: its hard stripes would stand still while the real one moves on.
- A weave as normal map did not survive the packing for the phone (1 KB left): left out.
- Rows of the cloth lie close together where it bends over the edge; with every second row the table's corner looked through.
- `late.ts` now fetches a packed picture again if it had been let go (the morning light on the third day).

## Finished (27 December)

The finished game part is `tools/game/real_street/table.bundle` (it replaces game_wip.patch). What it costs and how it was checked: "Round nine" in `tools/game/real_street/README.md`. `smaller_table.mjs` cuts the pictures of dining_table.glb; `see.py` takes the pictures for the eye.
