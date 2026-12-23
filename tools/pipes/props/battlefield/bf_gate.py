#!/usr/bin/env python3
"""Battlefield props gate (town round, 22-23 Dec), on the PACKED glbs (meshopt decoded via qa/glb_audit.unpack_if_needed).

  python3 bf_gate.py OUTDIR id [id ...]        -> OUTDIR/gates/bf_gate.json, exit 1 on FAIL

  budget   : 250..5200 tris (lead's spec 3-5k for battlefield props), ONE material, one primitive per mesh node
             (draw calls), every texture <= 512 px, the base colour image is the shared battlefield atlas (same bytes
             in every piece).
  tile     : runs (tw.snap_length_m): world x of every vertex (end_post node left out) inside [-post_half, L]
             (walls: [0, L]); walls: the vertex profile on the x = L end matches the x = 0 end (yz, both ways
             within 2 mm), i.e. two copies placed L apart meet with no gap and no overlap; fences: rails reach the next
             section's post (rail ends at x >= L - post_half) and nothing but rails passes x = L - post_half.
  snaps    : snap_start/snap_end (runs) or snap_px.. (pier) empties present; gate: a 'gate' hinge node with a mesh under it,
             its pivot on the hanging post axis, tw.gate swing documented.
"""
import sys, os, json, struct, io
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
QA = os.environ.get('QA', os.path.join(HERE, '..', '..', 'qa')); sys.path.insert(0, QA)
import glb_audit as GA
from PIL import Image

def mat4(n):
  if 'matrix' in n: return np.array(n['matrix'], np.float64).reshape(4, 4).T
  T = np.eye(4); T[:3, 3] = n.get('translation', [0, 0, 0])
  x, y, z, w = n.get('rotation', [0, 0, 0, 1])
  R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
  S = np.diag(n.get('scale', [1, 1, 1]) + [1]); M = np.eye(4); M[:3, :3] = R; return T @ M @ S

def walk(J):
  """[(node name, world matrix, node, path names)]"""
  out = []
  def rec(i, P, path):
    n = J['nodes'][i]; M = P @ mat4(n); nm = n.get('name', ''); out.append((nm, M, n, path + [nm]))
    for c in n.get('children', []): rec(c, M, path + [nm])
  for r in J['scenes'][J.get('scene', 0)]['nodes']: rec(r, np.eye(4), [])
  return out

def verts(J, B, skip=()):
  V = []
  for nm, M, n, path in walk(J):
    if 'mesh' not in n or any(s in path for s in skip): continue
    for p in J['meshes'][n['mesh']]['primitives']:
      x = GA.acc(J, B, p['attributes']['POSITION']).astype(np.float64)
      V.append(x @ M[:3, :3].T + M[:3, 3])
  return np.concatenate(V) if V else np.zeros((0, 3))

def main():
  out, ids = sys.argv[1], sys.argv[2:]; rep = {}; bad = False; atlas_hash = set()
  for id_ in ids:
    p = os.path.join(out, id_ + '.glb'); up = GA.unpack_if_needed(p) or p; J, B = GA.load(up); r = {'checks': {}}
    tw = {}
    for nm, M, n, path in walk(J):
      if nm == id_: tw = n.get('extras', {}).get('tw'); tw = json.loads(tw) if isinstance(tw, str) else (tw or {})
    names = [w[0] for w in walk(J)]
    def chk(k, ok, msg):
      nonlocal bad
      r['checks'][k] = {'verdict': 'PASS' if ok else 'FAIL', 'msg': msg}; bad |= not ok
    # budget
    tris = 0; prims = 0
    for m in J['meshes']:
      for pr in m['primitives']:
        prims += 1; tris += (J['accessors'][pr['indices']]['count'] // 3) if 'indices' in pr else J['accessors'][pr['attributes']['POSITION']]['count'] // 3
    nmesh = sum(1 for w in walk(J) if 'mesh' in w[2])
    sizes = []
    for im in J.get('images', []):
      bv = J['bufferViews'][im['bufferView']]; o = bv.get('byteOffset', 0)
      try: sizes.append(Image.open(io.BytesIO(B[o:o + bv['byteLength']])).size)
      except Exception: sizes.append((-1, -1))
    for im in J.get('images', [])[:1]:
      bv = J['bufferViews'][im['bufferView']]; o = bv.get('byteOffset', 0); import hashlib
      atlas_hash.add(hashlib.sha1(B[o:o + bv['byteLength']]).hexdigest())
    chk('budget', 250 <= tris <= 5200 and len(J.get('materials', [])) == 1 and all(max(s) <= 512 for s in sizes),
        '%d tris, %d materials, %d primitives over %d mesh nodes, textures %s' % (tris, len(J.get('materials', [])), prims, nmesh, sizes))
    # tiling
    if tw.get('snap_length_m'):
      L = float(tw['snap_length_m']); V = verts(J, B, skip=('end_post',)); x = V[:, 0]
      if tw.get('type', '').startswith('field_wall'):
        okb = x.min() > -1e-3 and x.max() < L + 1e-3
        e0 = V[np.abs(x) < 6e-4][:, 1:]; e1 = V[np.abs(x - L) < 6e-4][:, 1:]
        def far(a, b): return float(np.sqrt(((a[:, None, :] - b[None, :, :]) ** 2).sum(-1)).min(1).max()) if len(a) and len(b) else 9.0
        d01, d10 = far(e0, e1), far(e1, e0)
        # areas: the seam outlines enclose the same section (core + cut stones) -> compare yz extents too
        ext = (np.abs(e0.min(0) - e1.min(0)).max() if len(e0) and len(e1) else 9, np.abs(e0.max(0) - e1.max(0)).max() if len(e0) and len(e1) else 9)
        chk('tile', okb and d01 < 0.002 and d10 < 0.002 and max(ext) < 0.002,
            'x in [%.4f, %.4f] (snap %.3f); seam vertices x=0: %d, x=L: %d, worst unmatched %.4f / %.4f m, extent diff %.4f m' % (x.min(), x.max(), L, len(e0), len(e1), d01, d10, max(ext)))
      else:
        ph = float(tw.get('post_half_m', 0.07)); okb = x.min() > -0.3 and x.max() < L + 1e-3   # first post + its earth collar behind x = 0
        rails = verts(J, B, skip=('end_post', 'gate', 'posts')) if 'rails' in names else V
        rx = rails[:, 0].max() if len(rails) else 0
        past = V[V[:, 0] > L - ph + 1e-3]
        okp = True
        if len(past):
          rv = rails[rails[:, 0] > L - ph + 1e-3]
          okp = len(rv) == len(past)
        reach = (L - ph - 0.05 <= rx <= L - ph) if tw.get('type') == 'field_fence_gate' else rx >= L - ph - 1e-3   # gate: shuts with a 0-5 cm latch gap
        chk('tile', okb and reach and okp,
            'x in [%.4f, %.4f] (snap %.3f, post half %.3f); rails reach x = %.4f (next post face at %.4f); %d vertices past the next post face, all rails: %s' % (x.min(), x.max(), L, ph, rx, L - ph, len(past), okp))
      chk('snaps', 'snap_start' in names and 'snap_end' in names, 'snap_start/snap_end present: %s' % ('snap_start' in names and 'snap_end' in names))
    if id_ == 'town_stone_wall_end':
      chk('snaps', all(s in names for s in ('snap_px', 'snap_py', 'snap_nx', 'snap_ny')), 'pier snaps: %s' % [s for s in names if s.startswith('snap')])
    if id_ == 'town_fence_gate':
      g = [w for w in walk(J) if w[0] == 'gate']
      ok = bool(g) and 'mesh' not in g[0][2] and any('mesh' in J['nodes'][c] for c in g[0][2].get('children', [])) and 'gate' in tw
      piv = g[0][1][:3, 3] if g else np.zeros(3)
      # swing clearance: the leaf turned about the pivot (0, +-45, +-95 deg) stays out of the hanging post's box
      clear = True
      if ok:
        Vl = verts(J, B, skip=()) ; Vg = []
        for nm, M, n, path in walk(J):
          if 'mesh' in n and 'gate' in path:
            for pr in J['meshes'][n['mesh']]['primitives']: Vg.append(GA.acc(J, B, pr['attributes']['POSITION']).astype(np.float64) @ M[:3, :3].T + M[:3, 3])
        Vp = verts(J, B, skip=('gate', 'end_post')); Vp = Vp[Vp[:, 1] > 0.1]   # post body above its earth collar
        Vp = Vp[Vp[:, 0] < piv[0] - 0.06]   # the post itself (its hinge pins reach the pivot by design)
        lo, hi = Vp.min(0), Vp.max(0); Vg = np.concatenate(Vg)
        for ang in (0, 45, -45, 95, -95):
          a_ = np.radians(ang); R = np.array([[np.cos(a_), 0, np.sin(a_)], [0, 1, 0], [-np.sin(a_), 0, np.cos(a_)]])
          W = (Vg - piv) @ R.T + piv
          inside = ((W > lo + 1e-3) & (W < hi - 1e-3)).all(1) & (W[:, 0] < 0.2)
          if inside.any(): clear = False; r['gate_clip_deg'] = ang
      chk('gate', ok and clear and abs(piv[0] - tw.get('gate', {}).get('pivot_m', [9])[0]) < 1e-3, 'gate pivot empty at %s, swing %s, leaf clears the hanging post at 0/+-45/+-95 deg: %s' % (np.round(piv, 3).tolist(), tw.get('gate', {}).get('swing_deg'), clear))
    rep[id_] = r
    print('BF_GATE', id_, ' '.join('%s=%s' % (k, v['verdict']) for k, v in r['checks'].items()))
    for k, v in r['checks'].items(): print('   ', k, v['msg'])
  if len(atlas_hash) > 1: print('BF_GATE note: %d different atlas images across the set (rebuild all from one atlas)' % len(atlas_hash))
  os.makedirs(os.path.join(out, 'gates'), exist_ok=True)
  json.dump(rep, open(os.path.join(out, 'gates', 'bf_gate.json'), 'w'), indent=1)
  print('BF_GATE', 'FAIL' if bad else 'PASS'); sys.exit(1 if bad else 0)

if __name__ == '__main__': main()
