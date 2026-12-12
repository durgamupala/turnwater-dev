#!/usr/bin/env python3
"""Highward towers are built by the buildings pipeline (house.py, plan.py, kits). Our specs live here; this merges them
into a copy of the buildings thread's buildings.json (its kits and room kits) so house.py can read one file.
  python3 merge.py BUILDINGS.json towers.json OUT.json"""
import json, sys
base, ours = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
ids = {b['id'] for b in ours['buildings']}
base['buildings'] = [b for b in base['buildings'] if b['id'] not in ids] + ours['buildings']
for k, v in ours.get('kits', {}).items(): base['kits'][k] = v
json.dump(base, open(sys.argv[3], 'w'), indent=1); print('MERGED', sorted(ids))
