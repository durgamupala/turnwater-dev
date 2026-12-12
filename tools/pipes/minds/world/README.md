# World Clock output
- `world_day90.json`: the open invention engine (agole claude/project-thread-vcvk3p 0e3a9b0, with the bolt-pick fix (agole PR 49) and grown-size bone and reed (PR 50), tools/turnwater/clock/open_invention.py) run from day 0 to day 90 with seed 'veyra-1|{}' (`World(...).run_day()` x 90, `report()`): 6 places, 99 works, each with `works[].build`.
- Convert: `python3 from_engine.py world/world_day90.json OUT [--all]` (default keeps the 20 minds works, `--all` all 99), then `python3 physics_gate.py OUT/<id>.json`.
- `designs/engine_day90/` holds the 20 minds conversions: all 20 PASS physics. Bone and reed parts are grown-size; where one tube cannot hold enough, the engine asks for `count` tubes and from_engine builds them hex-packed, each lashed to a touching neighbour.
