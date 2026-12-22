#!/usr/bin/env python3
"""Held-item gate (factory round 2, 22 Dec: the fight code hung hand_axe on hand_r by a guessed offset and a bbox
centre; held items now carry a grip node the game aligns the hand to).
  python3 qa/held_gate.py A.glb [B.glb ...] [--json out.json]      exit 1 if any glb FAILs

Convention (props/era1_stone.py GRIP_DOC):  node `use_grip`, glTF extras tw {use:'grip', hand:'r'|'l', axes:...}
  origin = centre of the closed fist (on the grip axis, mid-thickness of the handle)
  local +Y = along the item toward its working end (tip, flame head);  +Z = out of the palm (palm normal, palm -> item)
  game:  item.matrix = handGrip * inverse(use_grip matrix in item space)   (handGrip = fist frame in hand_r space)
Checks (FAIL):
  node     use_grip exists, tw parses with use 'grip', hand r|l and an 'axes' note; rotation is a pure rotation (no scale)
  axis     in the grip frame the item runs along +Y: +Y is its longest extent and reaches >= 1.5x as far as -Y (the grip
           is at the butt/handle, the working end points away from the hand)
  inside   the grip origin lies inside the handle: the mesh slice |y| < 1 cm brackets 0 in x and z
  fist     the slice fits a closing hand: thickness (z) <= 6 cm, width (x) <= 10 cm, and z <= 1.15 x (palm on a face of a
           flat item, never on its edge)
  fire     tw.light == 'fire' (grip or root): a `fire_socket` node exists at the far end (y >= 60 % of the item's +Y reach)
"""
import sys, os, json, re
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glb_audit as GA
import stone_gate as SG

def tw_of(n):
  t = (n.get('extras') or {}).get('tw')
  if t is None: return None
  try: return json.loads(t) if isinstance(t, str) else t
  except Exception: return 'bad'

def check(path):
  src = GA.unpack_if_needed(path)
  if not src: return {'file': path, 'verdict': 'FAIL', 'issues': ['cannot decode (meshopt): set GT_DIR']}
  J, B = GA.load(src); iss = []; info = {}
  M = SG.node_mats(J); names = {n.get('name'): i for i, n in enumerate(J['nodes'])}
  root_tw = next((t for n in J['nodes'] for t in [tw_of(n)] if isinstance(t, dict) and t.get('kind')), {}) or {}
  if 'use_grip' not in names: return {'file': path, 'verdict': 'FAIL', 'issues': ['node: no use_grip node (held items need one)']}
  gi = names['use_grip']; t = tw_of(J['nodes'][gi])
  if not isinstance(t, dict) or t.get('use') != 'grip' or t.get('hand') not in ('r', 'l') or not t.get('axes'):
    iss.append('node: use_grip tw must be {use:"grip", hand:"r"|"l", axes:"..."} (got %s)' % str(t)[:80]); t = t if isinstance(t, dict) else {}
  Gm = M[gi]; R = Gm[:3, :3]
  if np.abs(R.T @ R - np.eye(3)).max() > 1e-3 or np.linalg.det(R) < 0: iss.append('node: use_grip carries scale/shear/mirror')
  Gi = np.linalg.inv(Gm)
  ms = SG.meshes_world(J, B)
  if not ms: return {'file': path, 'verdict': 'FAIL', 'issues': ['no mesh']}
  V = np.concatenate([v for _, v, _ in ms]); P = V @ Gi[:3, :3].T + Gi[:3, 3]
  lo, hi = P.min(0), P.max(0); ext = hi - lo; info['grip_frame_extent_cm'] = (ext * 100).round(1).tolist(); info['y_range_cm'] = [round(lo[1] * 100, 1), round(hi[1] * 100, 1)]
  if ext[1] < ext[0] or ext[1] < ext[2]: iss.append('axis: the item is not longest along grip +Y (extent x/y/z %.1f/%.1f/%.1f cm): +Y must run along it' % tuple(ext * 100))
  if hi[1] < 1.5 * max(-lo[1], 1e-4): iss.append('axis: +Y reaches %.1f cm, -Y %.1f cm: the grip must sit at the butt with +Y toward the working end' % (hi[1] * 100, -lo[1] * 100))
  sl = P[np.abs(P[:, 1]) < 0.01]
  if len(sl) < 8: iss.append('inside: no mesh within 1 cm of the grip origin along Y')
  else:
    sx, sz = np.ptp(sl[:, 0]), np.ptp(sl[:, 2]); info['grip_slice_cm'] = [round(sx * 100, 1), round(sz * 100, 1)]
    if not (sl[:, 0].min() < 0 < sl[:, 0].max() and sl[:, 2].min() < 0 < sl[:, 2].max()): iss.append('inside: grip origin lies outside the handle (slice x %.1f..%.1f z %.1f..%.1f cm)' % (sl[:, 0].min() * 100, sl[:, 0].max() * 100, sl[:, 2].min() * 100, sl[:, 2].max() * 100))
    if sz > 0.06 or sx > 0.10: iss.append('fist: handle %.1f x %.1f cm at the grip is too big to close a hand round' % (sx * 100, sz * 100))
    if sz > 1.15 * sx: iss.append('fist: palm normal (+Z) lies across the wide way of the handle (z %.1f > x %.1f cm): palm would sit on the edge' % (sz * 100, sx * 100))
  if 'fire' in (str(t.get('light', '')) + str(root_tw.get('light', ''))):
    if 'fire_socket' not in names: iss.append('fire: tw light=fire but no fire_socket node')
    else:
      fp = Gi[:3, :3] @ M[names['fire_socket']][:3, 3] + Gi[:3, 3]; info['fire_socket_grip_cm'] = (fp * 100).round(1).tolist()
      if fp[1] < 0.6 * hi[1]: iss.append('fire: fire_socket at y %.1f cm, not at the head (item reaches %.1f cm)' % (fp[1] * 100, hi[1] * 100))
  return {'file': path, 'verdict': 'FAIL' if iss else 'PASS', 'issues': iss, 'info': info}

if __name__ == '__main__':
  a = sys.argv[1:]; js = None
  if '--json' in a: k = a.index('--json'); js = a[k + 1]; a = a[:k] + a[k + 2:]
  R = [check(p) for p in a]
  for r in R: print('HELD_GATE', r['verdict'], r['file'], '; '.join(r['issues']), json.dumps(r.get('info', {})))
  if js: json.dump(R, open(js, 'w'), indent=1)
  sys.exit(1 if any(r['verdict'] == 'FAIL' for r in R) else 0)
