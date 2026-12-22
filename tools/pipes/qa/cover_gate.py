#!/usr/bin/env python3
"""Fight-cover gate (22 Dec, Highward sky-deck fight; household/cover.py). Pure python + numpy, reads the glb.

For an item whose root tw type starts with 'cover_' (or any glb with tw use 'cover' points):
  height  the shielding body (every LOD0 mesh except plants: names with '_plant_') tops out at 0.9-1.15 m: lower and a
          crouching player (eye ~1.0 m) shows over it, higher and he cannot shoot over it. FAIL outside.
  spots   at least one 'cover' use point; each stands on the deck (|z| <= 2 cm), says crouch, has a facing, lies on the
          far side of the body from its facing (behind it) and 0.25-0.9 m clear of the body's footprint (above 0.1 m: shards on the deck don't count), and the body
          spans at least 0.6 m across the facing at the spot (it hides a crouching body ~0.5 m wide). FAIL otherwise.
  glass   (23 Dec round 3: a crazed pane built from smooth-shaded cells read as crumpled cellophane at fight distance)
          every transmissive primitive standing above 0.1 m is a flat sheet: PCA thickness <= 3 cm and every vertex
          normal within 12 deg of the sheet normal or of its plane (faces or cut edges, no smoothed creases). FAIL.
  python3 qa/cover_gate.py A.glb [B.glb ...] [--json out.json]     exit 1 if any FAIL
"""
import sys, json, struct, math
import numpy as np

def load(p):
  b = open(p, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + jl])
  bl = struct.unpack('<I', b[20 + jl:24 + jl])[0] if len(b) > 28 + jl else 0; return j, b[28 + jl:28 + jl + bl]

def trs(n):
  if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
  t = np.array(n.get('translation', [0, 0, 0]), float); q = n.get('rotation', [0, 0, 0, 1]); s = np.array(n.get('scale', [1, 1, 1]), float)
  x, y, z, w = q; R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
  M = np.eye(4); M[:3, :3] = R * s; M[:3, 3] = t; return M

def positions(j, bin_, mi):
  out = []
  for pr in j['meshes'][mi]['primitives']:
    a = j['accessors'][pr['attributes']['POSITION']]
    if 'bufferView' not in a: continue
    bv = j['bufferViews'][a['bufferView']]; off = bv.get('byteOffset', 0) + a.get('byteOffset', 0); st = bv.get('byteStride', 12)
    if a.get('componentType') != 5126: raise SystemExit('cover_gate: quantized positions (meshopt): run on the webp-only glb')
    raw = np.frombuffer(bin_, np.uint8, count=st * (a['count'] - 1) + 12, offset=off)
    out.append(np.lib.stride_tricks.as_strided(raw.view(np.float32), (a['count'], 3), (st, 4)).copy())
  return np.concatenate(out) if out else np.zeros((0, 3))

def tw(n):
  e = (n.get('extras') or {}).get('tw')
  if isinstance(e, str):
    try: return json.loads(e)
    except Exception: return {}
  return e or {}

def check(p):
  j, bin_ = load(p); nodes = j['nodes']; par = {}
  for i, n in enumerate(nodes):
    for c in n.get('children', []): par[c] = i
  def world(i):
    M = trs(nodes[i])
    while i in par: i = par[i]; M = trs(nodes[i]) @ M
    return M
  Z = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)   # glTF y-up -> z-up (x, -z, y)
  body = []; spots = []; typ = None
  for i, n in enumerate(nodes):
    t = tw(n)
    if t.get('kind') and not t.get('content') and t.get('type'): typ = t.get('type')
    if t.get('use') == 'cover': spots.append((n.get('name'), (Z @ world(i) @ [0, 0, 0, 1])[:3], t))
    if 'mesh' in n and ('_LOD' not in n.get('name', '') or '_LOD0' in n['name']) and '_plant_' not in n.get('name', ''):
      V = positions(j, bin_, n['mesh']); body.append((np.c_[V, np.ones(len(V))] @ (Z @ world(i)).T)[:, :3])
  issues = []
  for i, n in enumerate(nodes):   # glass sheets: flat and flat-shaded
    if 'mesh' not in n or ('_LOD' in n.get('name', '') and '_LOD0' not in n['name']): continue
    M = Z @ world(i)
    for pr in j['meshes'][n['mesh']]['primitives']:
      mt = j['materials'][pr['material']] if 'material' in pr else {}
      if 'KHR_materials_transmission' not in (mt.get('extensions') or {}) or 'NORMAL' not in pr['attributes']: continue
      one = {'meshes': [{'primitives': [pr]}], 'accessors': j['accessors'], 'bufferViews': j['bufferViews']}
      P = positions(one, bin_, 0); P = (np.c_[P, np.ones(len(P))] @ M.T)[:, :3]
      if not len(P) or P[:, 2].min() < 0.1: continue
      pn = dict(pr); pn['attributes'] = {'POSITION': pr['attributes']['NORMAL']}
      N = positions({'meshes': [{'primitives': [pn]}], 'accessors': j['accessors'], 'bufferViews': j['bufferViews']}, bin_, 0) @ M[:3, :3].T
      N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
      w, v = np.linalg.eigh(np.cov((P - P.mean(0)).T)); nrm = v[:, 0]; thick = float(np.ptp((P - P.mean(0)) @ nrm))
      c = np.abs(N @ nrm); bad = float(((c < math.cos(math.radians(12))) & (c > math.sin(math.radians(12)))).mean())
      if thick > 0.03: issues.append('glass: %s (%s) is %.0f mm thick out of plane: not a flat sheet' % (n.get('name'), mt.get('name'), thick * 1000))
      if bad > 0.02: issues.append('glass: %s (%s): %.0f%% of normals are smoothed across its faces and edges (reads crumpled)' % (n.get('name'), mt.get('name'), bad * 100))
  if typ and not typ.startswith('cover_') and not spots: return {'file': p, 'verdict': 'SKIP', 'type': typ}
  V = np.concatenate(body); zg = V[:, 2].min(); top = V[:, 2].max() - zg
  if not 0.9 <= top <= 1.15: issues.append('height: shielding body tops out at %.2f m (want 0.9-1.15)' % top)
  if not spots: issues.append('spots: no cover use point')
  for nm, c, t in spots:
    f = np.array((t.get('facing') or [0, 0])[:2], float)
    if not t.get('crouch'): issues.append('spots: %s does not say crouch' % nm)
    if np.linalg.norm(f) < 0.5: issues.append('spots: %s has no facing' % nm); continue
    f = f / np.linalg.norm(f); side = np.array([-f[1], f[0]])
    if abs(c[2] - zg) > 0.02: issues.append('spots: %s stands %.0f mm off the deck' % (nm, (c[2] - zg) * 1000))
    d = (V[:, :2] - c[:2]) @ f   # body ahead of the spot along the facing
    ahead = V[(d > 0) & (np.abs((V[:, :2] - c[:2]) @ side) < 0.6) & (V[:, 2] - zg > 0.1)]   # debris on the deck (shards) is no wall
    if not len(ahead): issues.append('spots: %s has no body ahead of it (it is not behind the cover)' % nm); continue
    gap = float(((ahead[:, :2] - c[:2]) @ f).min())
    if not 0.25 <= gap <= 0.9: issues.append('spots: %s is %.2f m from the body (want 0.25-0.9)' % (nm, gap))
    low = ahead[ahead[:, 2] - zg > 0.5]   # the part that hides a crouching body
    span = float(np.ptp((low[:, :2] - c[:2]) @ side)) if len(low) else 0.0
    if span < 0.6: issues.append('spots: %s: the body ahead of it spans only %.2f m across above 0.5 m' % (nm, span))
  return {'file': p, 'type': typ, 'height_m': round(float(top), 3), 'spots': len(spots), 'verdict': 'FAIL' if issues else 'PASS', 'issues': issues}

if __name__ == '__main__':
  a = sys.argv[1:]; js = None
  if '--json' in a: k = a.index('--json'); js = a[k + 1]; a = a[:k] + a[k + 2:]
  rs = [check(p) for p in a]
  for r in rs: print('COVER_GATE', r['verdict'], r['file'], r.get('height_m', ''), '; '.join(r.get('issues', [])))
  if js: json.dump(rs, open(js, 'w'), indent=1)
  sys.exit(1 if any(r['verdict'] == 'FAIL' for r in rs) else 0)
