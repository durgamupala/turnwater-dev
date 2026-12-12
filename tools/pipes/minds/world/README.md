# World Clock output
- `world_day90.json`: the open invention engine (agole claude/project-thread-vcvk3p 860bad6, tools/turnwater/clock/open_invention.py) run from day 0 to day 90 with seed 'veyra-1|{}' (`World(...).run_day()` x 90, `report()`): 6 places, 100 works, each with `works[].build`.
- Convert: `python3 from_engine.py world/world_day90.json OUT [--all]` (default keeps the 20 minds works, `--all` all 100), then `python3 physics_gate.py OUT/<id>.json`.
- `designs/engine_day90/` holds the 20 minds conversions: 19 PASS; frost_steppe-lune FAILS (an M6 bolt through a 1 mm wire hank and a 3 mm hide floor grips 4.8 mm, needs 9 mm): an engine design fault, sent to the invention thread.
