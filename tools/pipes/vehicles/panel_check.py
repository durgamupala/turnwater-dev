#!/usr/bin/env python3
"""Opening panels survive packing (buildings thread 12 Dec: a join lost a hinged door). Every panel craft split out
(movers.json next to the LOD glb) must be in the shipped glb as its own LOD0 node named ID_mv_<name>_LOD0 with
tw_hinge extras (axis, open_deg).   python3 panel_check.py MOVERS.json PACKED.glb OUT.json"""
import json, struct, sys
mv, glb, out = sys.argv[1:4]
d = open(glb, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + n])
nodes = {nd.get('name', ''): nd for nd in j.get('nodes', [])}
iss = []
for m in json.load(open(mv)):
  hit = [k for k in nodes if k.endswith('_mv_%s_LOD0' % m['name'])]
  if not hit: iss.append('panel %s lost in packing (no node)' % m['name']); continue
  ex = nodes[hit[0]].get('extras', {}); h = ex.get('tw_hinge')
  h = json.loads(h) if isinstance(h, str) else h
  if not h or 'axis_gltf' not in h or 'open_deg' not in h: iss.append('panel %s has no tw_hinge (axis, open_deg)' % m['name'])
rep = {'panels': len(json.load(open(mv))), 'issues': iss, 'verdict': 'FAIL' if iss else 'PASS'}
json.dump(rep, open(out, 'w'), indent=1); print('PANELS', rep['verdict'], '; '.join(iss))
