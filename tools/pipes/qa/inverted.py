#!/usr/bin/env python3
"""Inside-out closed shells in a .glb (devices 18 Dec): bmesh.ops.recalc_face_normals after verts were moved or mirrored
reads STALE face normals unless bm.normal_update() runs first, so swizzled / frame-mapped / mirrored closed parts export
with every face wound inward. A single-sided engine then shades them wrong (back faces culled = see-through or black),
and exact booleans on them silently cut nothing.

Rule: split every primitive (per node instance, node world matrix applied, so a mirrored node is judged as drawn) into
connected shells (vertices welded by position), keep shells that are CLOSED (every edge used exactly twice), and take
the signed volume (sum of tetrahedra to the shell centroid). Negative = inside-out. Shells under MIN_VOL (1e-9 m3) or
open shells (cards, planes, terrain, hair) are not judged.
  python3 qa/inverted.py A.glb [...]      prints INVERTED <glb> <mesh> <n shells> <share of closed volume>
  find(path) -> [(mesh_name, n_inverted, n_closed, inverted_volume_share)]
"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def _mat(nd):
  if 'matrix' in nd: return np.array(nd['matrix'], np.float64).reshape(4, 4).T
  t = np.array(nd.get('translation', [0, 0, 0]), np.float64); s = np.array(nd.get('scale', [1, 1, 1]), np.float64)
  x, y, z, w = nd.get('rotation', [0, 0, 0, 1])
  R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
  M = np.eye(4); M[:3, :3] = R * s; M[:3, 3] = t; return M

def _shells(P, T, weld=1e-6):
  q = np.round(P / weld).astype(np.int64)
  _, inv = np.unique(q, axis=0, return_inverse=True); inv = inv.reshape(-1)
  F = inv[T]; n = int(inv.max()) + 1 if len(inv) else 0
  F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
  par = np.arange(n)
  def find(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
  for a, b, c in F:
    ra, rb, rc = find(a), find(b), find(c)
    par[rb] = ra; par[find(rc)] = ra
  root = np.array([find(i) for i in range(n)]) if n else np.zeros(0, np.int64)
  Pw = np.zeros((n, 3)); Pw[inv] = P
  out = []
  comp = root[F[:, 0]]
  for r in np.unique(comp):
    f = F[comp == r]
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    _, cnt = np.unique(e, axis=0, return_counts=True)
    if not np.all(cnt == 2): continue
    V = Pw[f]; c = V.reshape(-1, 3).mean(0); a, b, d = V[:, 0] - c, V[:, 1] - c, V[:, 2] - c
    out.append(float(np.einsum('ij,ij->i', a, np.cross(b, d)).sum() / 6.0))
  return out

def find(path):
  import glb_audit as G
  up = G.unpack_if_needed(path) or path
  J, B = G.load(up)
  nodes = J.get('nodes', []); kids = {c for nd in nodes for c in nd.get('children', [])}
  res = {}; MIN = float(os.environ.get('INVERTED_MIN_VOL', '1e-9'))
  def walk(i, M):
    nd = nodes[i]; W = M @ _mat(nd)
    if 'mesh' in nd:
      me = J['meshes'][nd['mesh']]; flip = np.linalg.det(W[:3, :3]) < 0
      for pr in me['primitives']:
        if pr.get('mode', 4) != 4 or 'POSITION' not in pr['attributes']: continue
        P = G.acc(J, B, pr['attributes']['POSITION']).astype(np.float64)
        T = G.acc(J, B, pr['indices']).astype(np.int64).reshape(-1, 3) if 'indices' in pr else np.arange(len(P)).reshape(-1, 3)
        if len(T) == 0: continue
        Pw = P @ W[:3, :3].T + W[:3, 3]   # world space: a mirrored node's det<0 is already in Pw
        vs = [v for v in _shells(Pw, T) if abs(v) > MIN]
        if not vs: continue
        k = me.get('name', 'mesh%d' % nd['mesh']); r = res.setdefault(k, [0, 0, 0.0, 0.0])
        r[0] += sum(v < 0 for v in vs); r[1] += len(vs); r[2] += sum(-v for v in vs if v < 0); r[3] += sum(abs(v) for v in vs)
    for c in nd.get('children', []): walk(c, W)
  scn = J.get('scenes', [{}])[J.get('scene', 0)].get('nodes') if J.get('scenes') else [i for i in range(len(nodes)) if i not in kids]
  for i in scn: walk(i, np.eye(4))
  return [(k, a, b, c / d if d else 0.0) for k, (a, b, c, d) in res.items() if a]

if __name__ == '__main__':
  bad = 0
  for p in sys.argv[1:]:
    try: r = find(p)
    except Exception as e: print('INVERTED_ERR %s %s' % (p, str(e)[:100])); continue
    for k, a, b, s in r: print('INVERTED %s %s %d/%d shells, %.1f%% of closed volume' % (p, k, a, b, 100 * s))
    bad += bool(r)
  print('inverted: %d files, %d with inside-out shells' % (len(sys.argv) - 1, bad))
