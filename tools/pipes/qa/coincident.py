# Coincident faces: two faces in the same plane, facing the same way, overlapping. They render BLACK in Cycles (a
# bounce ray leaving one face hits its twin at once: self-shadowing) and z-fight in the game. Typical cause: boxes
# built to overlap at corners (frame jamb + head both running full length). Axis-aligned faces only (where it happens).
#   blender -b -P coincident.py -- MODEL.glb OUT.json [MIN_AREA_M2=0.0004]
import bpy, sys, json, os
from collections import defaultdict
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[0], A[1]; MINA = float(A[2]) if len(A) > 2 else 4e-4
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
planes = defaultdict(list)
# LOD-packed glbs (props/lod.py: _LOD0/_LOD1/_LOD2 stacked in one file) are judged on LOD0 only: the LODs sit on top of
# each other by design and are never drawn together (highward 11 Dec: every crafted item 'failed' on LOD0-vs-LOD1 pairs)
for o in list(bpy.context.scene.objects):
  if o.type == 'MESH' and '_LOD' in o.name and o.name.rsplit('_LOD', 1)[1][:1] != '0': bpy.data.objects.remove(o)
from mathutils import Vector
from mathutils.bvhtree import BVHTree
_V, _T = [], []
for o in bpy.context.scene.objects:
  if o.type != 'MESH': continue
  b0 = len(_V); _V += [o.matrix_world @ v.co for v in o.data.vertices]; _T += [[b0 + i for i in p.vertices] for p in o.data.polygons]
BV = BVHTree.FromPolygons(_V, _T)
def visible(p, n):   # the overlap is seen only if the air just in front of it is open: not inside another solid
  q = p + n * 0.004
  h = BV.ray_cast(q, n, 0.5)
  if h[0] is not None and h[1].dot(n) > 0: return False   # first thing ahead is a back face: q sits inside a solid
  for loc, nrm, i, dd in BV.find_nearest_range(q, 0.0045):
    if (loc - p).dot(n) > 0.001: return False   # something right in front of it
    if abs((loc - p).dot(n)) < 1e-4 and nrm.dot(n) < -0.9: return False   # pressed against another surface (back faces on a wall)
  return True
def _area(P): return 0.5 * sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P))) if len(P) > 2 else 0.0
def clip_poly(A_, B_):   # Sutherland-Hodgman: convex A clipped by convex B
  A_ = A_ if _area(A_) > 0 else A_[::-1]; B_ = B_ if _area(B_) > 0 else B_[::-1]; out = list(A_)
  for i in range(len(B_)):
    c, d = B_[i], B_[(i + 1) % len(B_)]; inp, out = out, []
    side = lambda p: (d[0] - c[0]) * (p[1] - c[1]) - (d[1] - c[1]) * (p[0] - c[0])
    for j in range(len(inp)):
      p, q = inp[j], inp[(j + 1) % len(inp)]; sp, sq = side(p), side(q)
      if sp >= 0: out.append(p)
      if (sp >= 0) != (sq >= 0):
        t = sp / (sp - sq); out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    if not out: return []
  return out
for o in bpy.context.scene.objects:
  if o.type != 'MESH': continue
  M = o.matrix_world; R = M.to_3x3()
  for p in o.data.polygons:
    n = (R @ p.normal).normalized(); ax = max(range(3), key=lambda i: abs(n[i]))
    if abs(n[ax]) < 0.999 or p.area < 1e-6: continue
    vs = [M @ o.data.vertices[i].co for i in p.vertices]; u, v = [i for i in range(3) if i != ax]
    key = (ax, 1 if n[ax] > 0 else -1, round(vs[0][ax] * 1000))
    P2 = [(q[u], q[v]) for q in vs]
    planes[key].append((min(q[0] for q in P2), min(q[1] for q in P2), max(q[0] for q in P2), max(q[1] for q in P2), o.name, P2))
hits = []
for key, fs in planes.items():
  if len(fs) < 2: continue
  fs.sort()
  for i, a in enumerate(fs):
    for b in fs[i + 1:]:
      if b[0] >= a[2] - 1e-4: break
      ou = min(a[2], b[2]) - max(a[0], b[0]); ov = min(a[3], b[3]) - max(a[1], b[1])
      if ou > 1e-3 and ov > 1e-3 and ou * ov > MINA and abs(_area(cp := clip_poly(a[5], b[5]))) > MINA:   # true overlap (the two triangles of one quad only share an edge)
        cu = sum(q[0] for q in cp) / len(cp); cv = sum(q[1] for q in cp) / len(cp)
        P3 = [0.0, 0.0, 0.0]; uu, vv = [i for i in range(3) if i != key[0]]; P3[key[0]] = key[2] / 1000; P3[uu] = cu; P3[vv] = cv
        nn = [0.0, 0.0, 0.0]; nn[key[0]] = key[1]
        if not visible(Vector(P3), Vector(nn)): continue
        hits.append({'a': a[4], 'b': b[4], 'axis': 'xyz'[key[0]], 'at_m': key[2] / 1000, 'area_m2': round(ou * ov, 5), 'p': [round(x, 3) for x in P3], 'n': key[1]})
by = defaultdict(int)
for h in hits: by[tuple(sorted((h['a'], h['b'])))] += 1
rep = {'file': os.path.basename(IN), 'pairs': len(hits), 'by_objects': sorted([[a, b, n] for (a, b), n in by.items()], key=lambda x: -x[2])[:30], 'sample': list({tuple(sorted((h['a'], h['b']))): h for h in hits[::-1]}.values())[:40],
       'verdict': 'PASS' if not hits else 'FIX'}
json.dump(rep, open(OUT, 'w'), indent=1); print('COINCIDENT', rep['verdict'], rep['pairs'], rep['by_objects'][:12])
