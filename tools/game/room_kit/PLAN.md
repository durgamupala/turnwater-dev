# Room kit: every house can be entered (PAUSED 28 Dec 2026, 05:50 Dubai)

Raju's rule (28 Dec): everything in a scene can be entered and used. Build one kit once, reuse it in every house with other colours, designs and layouts; little time. Paused the same morning on his word: people first. Nothing of the kit is coded yet; this is what was found out by reading the game (z0k7n3 6bde2b0a).

## Where memory stands
Whole story peak 949 of 950 MB with paving_bags_dusk.bundle, 935 MB live without it. So a kit room may bring no pictures of its own. First job: let go of something. To check: about 340 MB of the peak are plain arrays; copies of still street shapes kept after upload may be droppable if nothing reads them later (contact tests, solids and ray tests do read some).

## Plan
1. One room, dressed for the house whose door he comes near (one Group, laid out again). The cost is then paid once, not per house. Untested.
2. A house = a short list: door place, room size, wall and floor tint, pieces with place, turn and tint.
3. Pieces = clones of the home's own models (`home.I`, `home.N` in game/src/next/home.ts: bed, chairs, table, stove, sink unit, dresser, chest of drawers, settle, lamp, fire). Shapes and pictures are shared.
4. Uses: written once per kind of piece, relative to the piece. The home's (`make()` in home.ts) are tied to fixed points of that house (`st(x, z)`, `at(...)`), so they must be made relative first. `Use` = id, say, p, from, on, run; run by `act(id)` in foot/walk.ts. `sit`, `rise`, `flip`, `hinge`, `setTap`, `setLamp` are the working parts to take over.
5. Doors: foot/leaves.ts `drive()` works for any hinged leaf whose wall lies along the street; foot/bakery.ts `update` shows how it is called.
6. Walls and floor: a `Shell` (foot/shell.ts) as in bakery.ts. Take the house's present solid box away and cut the drawn door out of its front.

## Traps seen
- next/indoor.ts lights by formula around ONE place (`uHm`, wall at `WALL_X`, room size `IN`): it does not fit another room as it is, and it is costly. Give the kit its own small light: one window, one lamp, dark corners. `Material.clone()` does not carry the light over; hook it again. Each new light means a new drawing program (at most 24 at once).
- Who is "inside" is asked in many places in walk.ts: `Home.inside`, `inShop`, `doorways()`, the camera's way through doors (line 231) with the two bakery doors written in. Add the kit doors to all of them.
- Walking inside uses `Nav` only round the home; elsewhere he walks straight and the solids stop him.

## Order
Free memory; one room; two or three houses, first shown to Raju; then the street. The brothers' workshop is finished as its own room (project files turnwater/explore/workshop, 4.67 MB, 58,500 triangles) but has pictures of its own, so it comes after memory is freed.

Checks before hand-over: lab/solid/gate.cjs with new scenes for each door and piece, whole_slow.cjs with MEM=1, speed.cjs, a fresh reviewer.
