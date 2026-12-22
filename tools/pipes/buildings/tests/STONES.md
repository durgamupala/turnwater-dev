# Standing stones (`test_stones.py`, 12 Dec)

The era I standing stone ('the Watcher') and stone circle ('the Turning Ring', 11 stones) from `stones.py`, seeds 1 to 3,
built offline with `offline_build.py` (any builder, flat stand-in textures). Each must pass `qa/world_rules.py` as an
item, including the new `planted` rule (`qa/planted.py`): a third of its height in the ground, packed on 3+ sides,
near upright, at most 12 t, no snapping when tipped into its pit, and in the ring a way between every two stones.
`mutate_stones.py` breaks them eight ways (shallow, lifted, no packing, 18 deg lean, x2 size, 0.1 m slab, packing in
the stone, two stones 20 cm apart); every one must fail `planted`, and 'lifted' must pass every older rule (the gap
the new rule closes). About 35 s on 4 cores.
