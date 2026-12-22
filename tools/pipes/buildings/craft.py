# Small shared parts for hand-built buildings (thatch.py, daub.py): round rods laid along a path (hazel liggers,
# spars, wattle weavers and stakes) as closed tubes. Coordinates are whatever the caller's bmesh uses (world metres).
#   rod(bm, uv, pts, r, mi, ring=6, taper=0.0, seed=0)  -> number of faces made
import math
from mathutils import Vector, noise

def frames(pts):
  """parallel-transport frames along a polyline (no twist flips on wavy paths)"""
  ts = []
  for i in range(len(pts)):
    a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
    t = (b - a); ts.append(t.normalized() if t.length > 1e-9 else Vector((1, 0, 0)))
  up = Vector((0, 0, 1)) if abs(ts[0].z) < 0.9 else Vector((1, 0, 0))
  n = (up - ts[0] * up.dot(ts[0])).normalized(); out = []
  for t in ts:
    n = (n - t * n.dot(t)); n = n.normalized() if n.length > 1e-9 else (Vector((0, 0, 1)) - t * t.z).normalized()
    out.append((t, n, t.cross(n)))
  return out

def rod(bm, uv, pts, r, mi, ring=6, taper=0.0, seed=0, uv_tile=0.5):
  """closed tube along pts (Vector list, >= 2 points); radius r, thinning by `taper` (share of r) toward the last point,
  with a slight lumpy radius so hazel reads as grown wood, not a turned dowel. Caps at both ends."""
  pts = [Vector(p) for p in pts]
  if len(pts) < 2: return 0
  fr = frames(pts); rings = []; L = 0.0; acc = [0.0]
  for i in range(1, len(pts)): L += (pts[i] - pts[i - 1]).length; acc.append(L)
  for i, (p, (t, n, b)) in enumerate(zip(pts, fr)):
    k = acc[i] / L if L > 0 else 0.0
    rr = r * (1.0 - taper * k) * (1.0 + 0.12 * noise.noise(Vector((acc[i] * 3.1, seed * 0.37, 0.5))))
    rings.append([bm.verts.new(p + (n * math.cos(2 * math.pi * j / ring) + b * math.sin(2 * math.pi * j / ring)) * rr) for j in range(ring)])
  nf = 0
  for i in range(len(rings) - 1):
    for j in range(ring):
      f = bm.faces.new((rings[i][j], rings[i][(j + 1) % ring], rings[i + 1][(j + 1) % ring], rings[i + 1][j])); f.material_index = mi; f.smooth = True; nf += 1
      if uv is not None:
        for l, (a_, b_) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
          l[uv].uv = (b_ / ring * 0.25, acc[a_] / uv_tile)
  for rg, flip in ((rings[0], True), (rings[-1], False)):
    f = bm.faces.new(rg[::-1] if flip else rg); f.material_index = mi; nf += 1
    if uv is not None:
      for l in f.loops: l[uv].uv = (0.5 + 0.02 * (l.vert.co.x * 31 % 1), 0.5 + 0.02 * (l.vert.co.y * 17 % 1))
  return nf
