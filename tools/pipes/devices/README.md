# Tools and electronics pipeline

Every era's hand tools, workshop tools, clocks, radios, phones, computers, consoles (next: cameras, robots, instruments),
built from parts with real scanned materials at measured sizes. Same rules as every pipeline:
`tools/pipes/ITEM_CHECKLIST.md`, `tools/pipes/LESSONS.md`, and `qa/use_gate.py` last on every item.

- `make.py RECIPE ID OUT` builds one item. It reuses household/make.py's helpers, contents.py and export tail (one shared
  library: fixes there reach this pipeline). Recipes: `recipes_tools.py`, `recipes_electronics.py`, era I-II in
  `recipes_era1.py`, `recipes_era1_kit.py`, `recipes_era1_pump.py` (pump drill: the spin check sweeps its bar stroke,
  see LESSONS 15 Dec) and `recipes_era2.py`.
- `faces.py` prints the original dials, tuning scales, keyboard legends and screen pictures (no brands, no real UI).
- `use_check.py` checks every use on the geometry: grip size, striking face, claw slot, edge thickness and wedge, saw
  teeth per inch, hinges and knobs sweep clear, keys on the surface, ports with a cable or charger that fits, plus the
  household stability and contents checks.
- `devices.json` lists the items with their real-photo query, real scanned control and shot settings.
- `run.sh RESULTS [ids]` is the pod run (shots, controls, photo bar, colour, paste, patches, use check, use_gate).
- `smoke.sh` builds and use-checks everything on CPU before a push, then runs `use_faults.py`.
- `use_faults.py` plants 22 realistic design faults, each in its own copy of a real item (fat or thin grip, a lever
  out of reach of the holding hand, an edge turned toward the hand, a blunt edge, a crooked hammer head, a port with no
  room for the plug, the wrong charger in the box, a lid or knob that hits the body, a pivot with no travel, a jammed dial
  or tape, a loose key) and checks the gate fails each one with a plain reason that names it, while untouched round-trip
  copies still pass. `BL=/tmp/bpyenv/bin/python python3 use_faults.py /tmp/dev_smoke /tmp/dev_faults [case ...]`;
  `--gate other/use_check.py` runs the same cases against another copy of the gate.
- Every failed check now carries `why`, in plain words. Rules added with the fault tests (12 Dec): a grip is at most 50 mm
  across (75 mm for a palm grip) whatever a recipe declares, and at least 15 mm unless a recipe declares a thin carry
  handle (never under 3 mm); switch, squeeze and trigger controls sit within 100 mm
  of the hold point (one-handed grips); a cut or chop edge never points within 70 deg of the holding hand; a plug body
  has 20 mm of clear way straight out of its port; a lid opens at least 30 deg (`open_min_deg`); a pivot, dial or tape
  has real travel and sweeps it without hitting the body.
- `bind` (15 Dec, stone adze): every lashing wrap rests on each part it binds (within 0.6 mm) and is sunk at most
  1 mm into it. Two planted faults (`adze_wrap_floats`, `adze_wrap_sunk`) check it. The check reads face normals, so
  it also catches a part lofted inside out (the adze foot was).

Items have kind `tool` or `device` in the root `tw`; household/room_shot.py and household/use_check.py accept both.
