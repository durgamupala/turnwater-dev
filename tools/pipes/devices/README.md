# Tools and electronics pipeline

Every era's hand tools, workshop tools, clocks, radios, phones, computers, consoles (next: cameras, robots, instruments),
built from parts with real scanned materials at measured sizes. Same rules as every pipeline:
`tools/pipes/ITEM_CHECKLIST.md`, `tools/pipes/LESSONS.md`, and `qa/use_gate.py` last on every item.

- `make.py RECIPE ID OUT` builds one item. It reuses household/make.py's helpers, contents.py and export tail (one shared
  library: fixes there reach this pipeline). Recipes: `recipes_tools.py`, `recipes_electronics.py`.
- `faces.py` prints the original dials, tuning scales, keyboard legends and screen pictures (no brands, no real UI).
- `use_check.py` checks every use on the geometry: grip size, striking face, claw slot, edge thickness and wedge, saw
  teeth per inch, hinges and knobs sweep clear, keys on the surface, ports with a cable or charger that fits, plus the
  household stability and contents checks.
- `devices.json` lists the items with their real-photo query, real scanned control and shot settings.
- `run.sh RESULTS [ids]` is the pod run (shots, controls, photo bar, colour, paste, patches, use check, use_gate).
- `smoke.sh` builds and use-checks everything on CPU before a push.

Items have kind `tool` or `device` in the root `tw`; household/room_shot.py and household/use_check.py accept both.
