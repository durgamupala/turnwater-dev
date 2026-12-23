#!/usr/bin/env python3
"""Fight-deck gates (factory 22 Dec review of hw_district_island + hw_glass_bridge), run on the delivered glbs:
  keel_sealed : the hull skin node (hw_keel_skin_LOD0) is one sealed shell: after welding at 2 mm, every open edge lies on
                its top row (the deck edge). Open bay/strip joints were the black see-through gaps between hull panels.
  fight_clear : nothing of the new deck dressing stands more than 3 cm proud inside the ~30 x 30 m fight space by the
                bridge landing (deck.py FIGHT box, Blender x 15..44.8, y -15..15 -> glTF x, -z).
  glass_clear : no opaque flat sheet sits within 8 cm under the transmissive floor glass over more than 12 % of its
                area (stringers + setting blocks are ~6 %; forms.py had laid a full black rubber pad under every bay: the glass read as a dark strip).
  single_sided: the island's opaque solids are not double-sided (every shipped material was: the undersides of slabs
                and shells drew from above and z-fought through the real surface from ~1.5 km, hall hi045 mosaic)
  python3 gate.py ISLAND.glb BRIDGE.glb      -> prints FIGHTDECK_GATE PASS|FAIL and exits 1 on FAIL"""
import sys, os
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'qa'))
from glb_audit import load, acc

def prims(J, B, node_name=None, mat_filter=None):
  """(positions Nx3, triangles Mx3, material name) for each primitive of the named node (local space)"""
  out = []
  for nd in J['nodes']:
    if node_name and nd.get('name') != node_name: continue
    if 'mesh' not in nd: continue
    for p in J['meshes'][nd['mesh']]['primitives']:
      mn = J['materials'][p['material']]['name'] if 'material' in p else ''
      if mat_filter and not mat_filter(mn): continue
      P = acc(J, B, p['attributes']['POSITION']); T = acc(J, B, p['indices']).astype(np.int64).reshape(-1, 3)
      out.append((P, T, mn))
  return out

def keel_sealed(J, B):
  ps = prims(J, B, 'hw_keel_skin_LOD0', lambda m: 'frame' not in m)
  if not ps: return False, 'no hw_keel_skin_LOD0 node'
  P = np.concatenate([p[0] for p in ps]); off = 0; Ts = []
  for p in ps: Ts.append(p[1] + off); off += len(p[0])
  T = np.concatenate(Ts)
  key = np.round(P / 0.002).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
  E = np.sort(np.concatenate([inv[T[:, [0, 1]]], inv[T[:, [1, 2]]], inv[T[:, [2, 0]]]]), axis=1)
  ue, cnt = np.unique(E, axis=0, return_counts=True); openE = ue[cnt == 1]
  W = np.zeros((inv.max() + 1, 3)); W[inv] = P
  top = P[:, 1].max(); bad = openE[(np.abs(W[openE[:, 0], 1] - top) > 0.2) | (np.abs(W[openE[:, 1], 1] - top) > 0.2)]
  return len(bad) == 0, '%d open edges off the top row (of %d open, %d tris)' % (len(bad), len(openE), len(T))

def fight_clear(J, B, box=(15.0, 44.8, -15.0, 15.0), z0=370.0, S=0.99984):
  ps = prims(J, B, 'hw_deck_LOD0')
  if not ps: return False, 'no hw_deck_LOD0 node'
  worst = -1.0; n = 0
  for P, T, mn in ps:
    if 'led' in mn or 'drain' in mn or 'grating' in mn or 'line' in mn: pass
    C = P[T].reshape(-1, 3)
    bx, by, h = C[:, 0], -C[:, 2], C[:, 1]
    m = (bx > box[0] * S) & (bx < box[1] * S) & (by > box[2] * S) & (by < box[3] * S)
    if m.any():
      hh = h[m].max() - z0 * S; worst = max(worst, hh); n += int((h[m] > (z0 + 0.03) * S).sum())
  return n == 0, 'max height in the fight box %.3f m above the paving (%d verts over 3 cm)' % (worst, n)

def glass_clear(J, B, cell=0.1, depth=0.08):
  G = prims(J, B, None, lambda m: m.startswith('hw_glass_floor'))
  if not G: return False, 'no hw_glass_floor* primitive'
  def raster(P, T, sel=None):
    out = set()
    for t in T:
      a, b, c = P[t]
      for u in np.linspace(0, 1, 6):
        for v in np.linspace(0, 1 - u, max(2, int(6 * (1 - u)) + 1)):
          q = a + (b - a) * u + (c - a) * v; out.add((int(np.floor(q[0] / cell)), int(np.floor(q[2] / cell))))
    return out
  gl = set(); gy = []
  for P, T, mn in G:
    N = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); up = np.abs(N[:, 1]) > 0.9 * np.linalg.norm(N, axis=1)
    gl |= raster(P, T[up]); gy.append(P[:, 1].min())
  ybot = min(gy); under = set()
  seen = set()
  for nd in J['nodes']:
    if 'mesh' not in nd or nd['mesh'] in seen or not nd.get('name', '').endswith('LOD0'): continue
    seen.add(nd['mesh'])
    for p in J['meshes'][nd['mesh']]['primitives']:
      mn = J['materials'][p['material']]['name'] if 'material' in p else ''
      if mn.startswith('hw_glass'): continue
      P = acc(J, B, p['attributes']['POSITION']); T = acc(J, B, p['indices']).astype(np.int64).reshape(-1, 3)
      N = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); ln = np.linalg.norm(N, axis=1) + 1e-12
      cy = P[T].mean(1)[:, 1]
      sel = (np.abs(N[:, 1]) > 0.9 * ln) & (cy < ybot + 0.005) & (cy > ybot - depth)
      if sel.any(): under |= raster(P, T[sel]) & gl
  frac = len(under) / max(1, len(gl))
  return frac < 0.12, 'opaque flat faces under %.1f %% of the floor glass (%d cells)' % (100 * frac, len(gl))

_TWO = ('glass', 'shrub', 'grass', 'leaf', 'leaves', 'fern', 'plant', 'hedge', 'sign')
def single_sided(J, B):
  used = {p['material'] for m in J['meshes'] for p in m['primitives'] if 'material' in p}
  bad = [J['materials'][i]['name'] for i in sorted(used) if J['materials'][i].get('doubleSided') and J['materials'][i].get('alphaMode', 'OPAQUE') == 'OPAQUE'
         and not any(k in J['materials'][i]['name'].lower() for k in _TWO) and 'KHR_materials_transmission' not in J['materials'][i].get('extensions', {})]
  return not bad, '%d opaque double-sided materials %s' % (len(bad), bad[:6])

if __name__ == '__main__':
  ok = True
  for f in sys.argv[1:]:
    J, B = load(f); names = {n.get('name') for n in J['nodes']}
    checks = ([keel_sealed, fight_clear, single_sided] if 'hw_keel_skin_LOD0' in names or 'hw_district_island' in names else []) + \
             ([glass_clear] if any(m.get('name', '').startswith('hw_glass_floor') for m in J.get('materials', [])) else [])
    for c in checks:
      r, msg = c(J, B); ok &= r; print('%s %s %s: %s' % ('PASS' if r else 'FAIL', os.path.basename(f), c.__name__, msg))
  print('FIGHTDECK_GATE', 'PASS' if ok else 'FAIL'); sys.exit(0 if ok else 1)
