"""Re-project faces whose UVs collapse to a point/line (glb_audit 'uvcollapse': a flat smear of one texel).
Seen 13 Dec on era I parts: door leaves projected (x, z) for every face, so the edge and top faces got a line;
thin wall/gable/cover strips the same. Each collapsed face gets a planar projection along its dominant normal axis
at the mesh's median texel density, so the texture keeps its real scale. Call on a bmesh before to_mesh."""
import math
def fix_collapsed(bm, k=1e-4):
  uv = bm.loops.layers.uv.active
  if uv is None or not bm.faces: return 0
  def uv_area(f):
    p = [l[uv].uv for l in f.loops]; a = 0.0
    for i in range(1, len(p) - 1): a += abs((p[i].x - p[0].x) * (p[i + 1].y - p[0].y) - (p[i + 1].x - p[0].x) * (p[i].y - p[0].y)) / 2
    return a
  st = [(f, f.calc_area(), uv_area(f)) for f in bm.faces]
  dens = sorted(u / a for f, a, u in st if a > 1e-8 and u > 0)
  if not dens: return 0
  md = dens[len(dens) // 2]; s = math.sqrt(md); n = 0
  for f, a, u in st:
    if a > 1e-8 and u < k * md * a:   # density test (u/a), as glb_audit does: u alone flagged every small face (20 Dec knapping kit)
      ax = max(range(3), key=lambda i: abs(f.normal[i])); i0, i1 = [i for i in range(3) if i != ax]
      for l in f.loops: l[uv].uv = (l.vert.co[i0] * s, l.vert.co[i1] * s)
      n += 1
  return n
