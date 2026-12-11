# Loose straw on a thatched roof (shared by hut.py, longhouse.py, house.py). Photo bar 11 Dec (build25): every thatched
# building scored detail z -2.3: a textured thatch surface reads smooth at building distance, while real thatch shows
# thousands of stalk ends, a ragged butt line at the eave and tufts catching light. This scatters thin tapered stalk
# cards over the roof's upward faces (pointing down-slope, lifted and splayed) and a denser, longer fringe along the
# lowest edge (the eave). Same thatch material, so colour stays matched; cards are real geometry (game LOD drops them).
#   import straw; straw.add(roof_obj, material, seed, density=180, eave_density=900)
import bpy, bmesh, math, random
from mathutils import Vector
def add(roof, mat, seed=1, density=180.0, eave_density=900.0, length=(0.18, 0.42), width=(0.008, 0.016), eave_band=0.35, name='roof_straw', max_cards=60000, eave_len=1.4):
  rnd = random.Random(seed); me = roof.data; Mw = roof.matrix_world
  faces = [(Mw @ p.center, (Mw.to_3x3() @ p.normal).normalized(), p.area, [Mw @ me.vertices[i].co for i in p.vertices]) for p in me.polygons]
  ups = [f for f in faces if f[1].z > 0.25]
  if not ups: return None
  zmin = min(min(v.z for v in f[3]) for f in ups)
  bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); n_cards = 0
  def card(base, down, nrm, L, w):
    nonlocal n_cards
    side = down.cross(nrm).normalized(); tip = base + down * L + nrm * rnd.uniform(-0.01, 0.03)
    a = base - side * w / 2 + nrm * 0.005; b = base + side * w / 2 + nrm * 0.005; c = tip + side * w * 0.15; d = tip - side * w * 0.15
    vs = [bm.verts.new(p) for p in (a, b, c, d)]; f = bm.faces.new(vs)
    u0 = rnd.random() * 4; v0 = rnd.random() * 4
    for l, (u, v) in zip(f.loops, ((u0, v0), (u0 + w * 2, v0), (u0 + w * 2, v0 + L * 2), (u0, v0 + L * 2))): l[uv].uv = (u, v)
    n_cards += 1
  def tri_point(vs):
    if len(vs) == 3: A, B, C = vs
    else:
      k = rnd.randrange(len(vs) - 2); A, B, C = vs[0], vs[k + 1], vs[k + 2]
    r1, r2 = rnd.random(), rnd.random()
    if r1 + r2 > 1: r1, r2 = 1 - r1, 1 - r2
    return A + (B - A) * r1 + (C - A) * r2
  for c, n, area, vs in ups:
    down = Vector((0, 0, -1)) - n * (-n.z); down = down.normalized() if down.length > 1e-4 else Vector((0, 0, -1))
    low = min(v.z for v in vs) < zmin + eave_band
    cnt = area * (eave_density if low else density); k = int(cnt) + (1 if rnd.random() < cnt - int(cnt) else 0)
    for _ in range(k):
      if n_cards >= max_cards: break
      p = tri_point(vs); dv = (down + Vector((rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35), 0))).normalized()
      L = rnd.uniform(*length) * (eave_len if low else 1.0)
      card(p - dv * L * 0.5 if not low else p, dv, n, L, rnd.uniform(*width))
  if not n_cards: bm.free(); return None
  m2 = bpy.data.meshes.new(name); bm.to_mesh(m2); bm.free(); m2.materials.append(mat)
  o = bpy.data.objects.new(name, m2); bpy.context.scene.collection.objects.link(o); o.parent = roof.parent
  if roof.parent: o.matrix_parent_inverse = roof.parent.matrix_world.inverted()
  print('STRAW', name, n_cards); return o
