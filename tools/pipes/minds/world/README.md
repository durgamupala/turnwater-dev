# World Clock output
- `world_day90.json`: the open invention engine (agole claude/project-thread-vcvk3p f962968, with the bolt-pick fix of agole PR 49, tools/turnwater/clock/open_invention.py) run from day 0 to day 90 with seed 'veyra-1|{}' (`World(...).run_day()` x 90, `report()`): 6 places, 101 works, each with `works[].build`.
- Convert: `python3 from_engine.py world/world_day90.json OUT [--all]` (default keeps the 20 minds works, `--all` all 101), then `python3 physics_gate.py OUT/<id>.json`.
- `designs/engine_day90/` holds the 20 minds conversions: all 20 PASS physics (the first run on 860bad6 had frost_steppe-lune bolting a wire hank to a hide bag; fixed engine-side).
