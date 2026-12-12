#!/usr/bin/env python3
"""Opening panels survive packing (buildings thread 12 Dec: a join lost a hinged door). Every panel craft split out
(movers.json next to the LOD glb) must be in the shipped glb as its own LOD0 node named ID_mv_<name>_LOD0 with
tw_hinge extras (axis, open_deg).   python3 panel_check.py MOVERS.json PACKED.glb OUT.json

Planted-fault tests (12 Dec, tests/test_panel_check.py) showed a node and a tw_hinge with the right keys were all this
checked: a panel whose mesh was emptied, a hinge that swings the other way, a sliding leaf that lost its track, or two
panels' hinges swapped all passed. Each node now also has to carry what the game moves it by:
  mesh      the node has geometry (a POSITION accessor with vertices)
  one       exactly one LOD0 node per panel (a duplicate would swing a second, stale copy)
  hinge     tw_hinge names this panel, its axis_gltf is a unit vector, and open_deg and rest are movers.json's own
  slide     a sliding leaf (movers.json slide) has a non-zero slide_gltf; a hinged panel has none"""
import json, math, struct, sys


def check(movers, j):
  """issues for the panels in movers (movers.json list) against the glb's JSON chunk j"""
  nodes = j.get('nodes', []); meshes = j.get('meshes', []); acc = j.get('accessors', []); iss = []
  for m in movers:
    hit = [nd for nd in nodes if nd.get('name', '').endswith('_mv_%s_LOD0' % m['name'])]
    if not hit: iss.append('panel %s lost in packing (no node)' % m['name']); continue
    if len(hit) > 1: iss.append('panel %s packed %d times (%s)' % (m['name'], len(hit), ', '.join(nd['name'] for nd in hit)))
    nd = hit[0]; h = nd.get('extras', {}).get('tw_hinge')
    try: h = json.loads(h) if isinstance(h, str) else h
    except ValueError: h = None
    me = meshes[nd['mesh']] if isinstance(nd.get('mesh'), int) and nd['mesh'] < len(meshes) else {}
    nv = sum(acc[p['attributes']['POSITION']].get('count', 0) for p in me.get('primitives', [])
             if isinstance(p.get('attributes', {}).get('POSITION'), int) and p['attributes']['POSITION'] < len(acc))
    if not nv: iss.append('panel %s has no geometry (its node is empty: nothing to swing)' % m['name'])
    if not h or 'axis_gltf' not in h or 'open_deg' not in h: iss.append('panel %s has no tw_hinge (axis, open_deg)' % m['name']); continue
    if h.get('panel', m['name']) != m['name']: iss.append('panel %s carries the hinge of %s' % (m['name'], h.get('panel')))
    ax = h['axis_gltf']; L = math.sqrt(sum(float(x) ** 2 for x in ax)) if isinstance(ax, list) and len(ax) == 3 else 0.0
    if abs(L - 1.0) > 0.01: iss.append('panel %s hinge axis is not a direction (length %.3f)' % (m['name'], L))
    if (h['open_deg'] is None) != (m.get('open_deg') is None) or (m.get('open_deg') is not None and abs(float(h['open_deg']) - float(m['open_deg'])) > 0.01):   # wheels/steer nodes: open_deg None both sides
      iss.append('panel %s opens %s deg in the glb, %s as built (it would swing the wrong way or too far)' % (m['name'], h['open_deg'], m.get('open_deg')))
    if h.get('rest', 'shut') != m.get('rest', 'shut'): iss.append('panel %s rests %s in the glb, %s as built' % (m['name'], h.get('rest', 'shut'), m.get('rest', 'shut')))
    sg = h.get('slide_gltf'); sl = math.sqrt(sum(float(x) ** 2 for x in sg)) if sg else 0.0
    if m.get('slide') and sl < 1e-4: iss.append('panel %s is a sliding leaf but its slide is lost in packing (the game would swing it)' % m['name'])
    if not m.get('slide') and sl > 1e-4: iss.append('panel %s is hinged but packed with a slide' % m['name'])
  return iss


if __name__ == '__main__':
  mv, glb, out = sys.argv[1:4]
  d = open(glb, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + n])
  movers = json.load(open(mv)); iss = check(movers, j)
  rep = {'panels': len(movers), 'issues': iss, 'verdict': 'FAIL' if iss else 'PASS'}
  json.dump(rep, open(out, 'w'), indent=1); print('PANELS', rep['verdict'], '; '.join(iss))
