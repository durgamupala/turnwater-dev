"""hw_district_island fight-deck round (22 Dec, Season 0 Highward deck fight). Runs in Blender 4.5 on the GATED,
shipped island glb (forms.py districtisland -> craft bake -> lod -> webp re-export) and rebuilds what the batch-2
review blocked, from the same spec rules forms.py used (hw_rules.keel_r, rows, bays):
  A hull  : the cell cladding as one CONTINUOUS faceted skin (no open joints: the sky showed through every joint and
            the band seam opened a black notch, D3) with a unique soft weathering bake (tex_hull.py) instead of the
            tiled brick-like cladding scan (moire + blocky tone mosaic, D4).
  B roof  : the cell roof ring round the deck (flat colour wedges, D5) -> see roof.py
  C deck  : the 96 m deck as the fight ground -> see deck.py
  /tmp/bpy45/bin/python island.py -- IN.glb SPEC.json TEXDIR OUT.glb [stages=hull,roof,deck]
Keeps the root node, its glTF extras (tw, use_points, features, fit, physics), node names, LOD0/1/2 and the frame
(centred meshes, deck top at the shipped 369.941 m)."""
import bpy, bmesh, sys, os, json, math, time
from mathutils import Vector as V3
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import common as C
import hw_rules as HR
A = sys.argv[sys.argv.index('--') + 1:]; IN, SPEC, TEX, OUT = A[:4]
STAGES = (A[4] if len(A) > 4 else 'hull,roof,deck').split(',')
spec = json.load(open(SPEC)); F = spec['fit']; ID = spec['id']; HT = float(spec.get('size', 375.0))
t0 = time.time()
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath=IN)
root = bpy.data.objects[ID]; LODS = C.lod_objects(ID)
L0 = LODS[0]
# the shipped build is the forms.py build scaled by lod.py to the spec size: measure it (deck slab ring street top)
S = float(os.environ.get('HW_SCALE', 0.99984))
R = F['deck_r']; D = F['keel_d']; Dt = F['tip_d']; Rk = R * F.get('keel_r_share', 0.95)
def kr(z, a=0.0): return HR.keel_r(F, Rk, z, a)
REPORT = {'id': ID, 'stages': STAGES}

# ---------------------------------------------------------------------------------------------------------- A hull
def hull():
  NB = 32 if not int(F.get('keel_lobes', 0)) else max(32, 4 * int(F['keel_lobes'])); NS = int(F.get('keel_strips', 1))
  HB = float(F.get('keel_panel_m', 20.0))
  zs = [Dt * (k / 8) ** 2 for k in range(2, 9)] + [Dt + HB * k for k in range(1, int((D - Dt) / HB) + 1)]
  tiers = sorted({Dt + zf * (D - Dt) for zf, _ in (F.get('keel_tiers') or []) if zf > 0})
  rows = sorted(set([round(Dt * (k / 30) ** 2, 4) for k in range(0, 31)] + [round(z, 4) for z in zs if z > Dt]
                    + [round(z_, 4) for t in tiers for z_ in (t - 0.01, t + 0.01)] + [D - 0.01]))
  OFF = 0.06   # the old plates ran kr+0.02..kr+0.10: the skin sits at their mid-plane (ribs at kr+0.16 still cover the bay joints)
  paint = C.pbr('hw_keel_paint', col=(1, 1, 1), rough=float(F.get('keel_rough', 0.75)) * 0.8, d=os.path.join(TEX, 'hull_d.png'), spec=0.15)
  bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
  ncol = NS
  for i in range(NB):
    grid = []
    for z in rows:
      ring = []
      for t in range(ncol + 1):
        a = 2 * math.pi * (i + t / ncol) / NB; r = (kr(z, a) + OFF) if z > 0 else 0.0
        ring.append((bm.verts.new(V3((r * math.cos(a) * S, r * math.sin(a) * S, z * S))), (i + t / ncol) / NB, z / HT))
      grid.append(ring)
    for j in range(len(rows) - 1):
      for t in range(ncol):
        q = [grid[j][t], grid[j][t + 1], grid[j + 1][t + 1], grid[j + 1][t]]
        vs = [x[0] for x in q]
        if q[0][0].co.xy.length < 1e-6:   # pole row: a triangle
          q = [q[0], q[2], q[3]]; vs = [x[0] for x in q]
        f = bm.faces.new(vs); f.smooth = True
        for l, x in zip(f.loops, q): l[uvl].uv = (x[1], x[2])
  bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if v.co.xy.length < 1e-6], dist=1e-5)
  ntri = sum(len(f.verts) - 2 for f in bm.faces)
  # frame ribs over the bay joints and the ring girders: rebuilt too (their baked atlas read black at the joints and the
  # far LODs had lost rib segments, so every joint drew as a black or sky-white slit, and the girder at the band seam
  # left a black notch: D3). Box sections in one painted-steel colour a shade under the cladding.
  sk = F.get('skin', (0.215, 0.215, 0.21)); frame = C.pbr('hw_keel_frame_paint', col=tuple(c * 0.74 for c in sk), rough=0.78, spec=0.1)
  bf = bmesh.new()
  rz = sorted(set([Dt * (q / 20) ** 2 for q in range(2, 21)] + [z for z in zs if z > Dt] + [D - 0.5]))
  for k in range(NB):
    a = 2 * math.pi * k / NB; c_ = V3((math.cos(a), math.sin(a), 0)); t_ = V3((-math.sin(a), math.cos(a), 0))
    prof = [(-0.3, OFF - 0.02), (-0.12, 0.17), (0.12, 0.17), (0.3, OFF - 0.02)]   # (tangential, radial out of kr): trapezoid; square 0.4 x 0.3 sides lit as white hairlines on the shadow side (round 3 D10)
    ringv = [[bf.verts.new((c_ * (kr(z, a) + dr) + t_ * dt + V3((0, 0, z))) * S) for dt, dr in prof] for z in rz]
    for j in range(len(rz) - 1):
      for q in range(3): bf.faces.new((ringv[j][q], ringv[j][q + 1], ringv[j + 1][q + 1], ringv[j + 1][q])).smooth = True   # smooth: flat sides drew white hairlines
    bf.faces.new(ringv[-1][::-1])
  rm = float(F.get('keel_ring_m', 60.0)); zr_ = [Dt + rm * k for k in range(int((D - Dt) / rm) + 1)] + [t + 0.36 for t in tiers]
  NG = NB * NS
  for zr in zr_:
    prof = [(OFF - 0.02, -0.4), (0.145, -0.18), (0.145, 0.18), (OFF - 0.02, 0.4)]   # top under the ribs (0.17): equal tops z-fought at every crossing   # (radial out of kr, dz): trapezoid like the ribs
    rv = [[bf.verts.new(V3(((kr(zr + dz, a) + dr) * math.cos(a), (kr(zr + dz, a) + dr) * math.sin(a), zr + dz)) * S) for dr, dz in prof] for a in [2 * math.pi * i / NG for i in range(NG)]]
    for i in range(NG):
      for q in range(3): bf.faces.new((rv[i][q], rv[(i + 1) % NG][q], rv[(i + 1) % NG][q + 1], rv[i][q + 1])).smooth = True
  bmesh.ops.recalc_face_normals(bf, faces=bf.faces)
  uvf = bf.loops.layers.uv.new('UVMap')
  ntri_f = sum(len(f.verts) - 2 for f in bf.faces)
  GAL = [D - 6.0, D - 46.0]
  def _frame_old(c, nrm, mat, vs):
    if not mat.startswith('baked_lacquer'): return False
    z = c.z / S; r = c.xy.length / S
    if not (0.5 < z < D - 0.3) or any(abs(z - g) < 0.9 for g in GAL): return False
    a = math.atan2(c.y, c.x); kk = round(a / (2 * math.pi / NB)); da = abs(a - kk * 2 * math.pi / NB) * r
    if kk % 4 == 0 and abs(z - (D - 3.0)) < 0.5: return False   # obstruction light housings
    kz = kr(z, a)
    if da < 0.32 and kz - 0.12 < r < kz + 0.85: return True   # old rib caps stood to +0.5-0.8 in the tiers: left at +0.42 they drew a black slit (round 3 D3)
    return any(abs(z - zr) < 0.42 for zr in zr_) and kz - 0.05 < r < kz + 0.4
  # the old inner shell (outward faces 0.04-0.45 m inside the skin, most of the bowl): hidden, but within the depth
  # precision of a camera ~1 km off (0.3-0.4 m a step) it z-fought through the skin as a dark pixel mosaic (hall s000)
  from mathutils.bvhtree import BVHTree
  bm.normal_update(); SKB = BVHTree.FromBMesh(bm)
  def _under_skin(c, nrm, mat, vs):
    if not mat.startswith('baked_lacquer') or c.z > (D - 7.0) * S or any(abs(c.z / S - g) < 2.5 for g in GAL): return False
    loc, n, i, d = SKB.find_nearest(c)
    if loc is None or d > 0.46: return False
    return (c - loc).dot(n) < 0.03 and nrm.dot(n) > 0.8
  # the four cable risers (forms.py: a 0.16 m pipe 0.62 m off the skin on clamps every 16 m) drew as a black slit with
  # a bright edge seen near edge-on (round 3 D3, c_mid). Rebuilt: a 0.22 m smooth pipe 0.5 m off on deep stand-off
  # brackets every 8 m, so it reads as a pipe on the hull; the old one goes.
  RIS = [2 * math.pi * (8 * k + 4) / NB + 0.75 / max(kr(D - 10.0), 1.0) for k in range(4)]
  def _riser_old(c, nrm, mat, vs):
    if not mat.startswith('baked_lacquer') or not (Dt - 1.0 < c.z / S < D - 0.2): return False
    a = math.atan2(c.y, c.x); r = c.xy.length / S
    return any(abs(math.atan2(math.sin(a - ar), math.cos(a - ar))) * r < 0.75 for ar in RIS) and kr(c.z / S, a) + 0.25 < r < kr(c.z / S, a) + 1.0
  for ar in RIS:
    c_ = V3((math.cos(ar), math.sin(ar), 0)); t_ = V3((-math.sin(ar), math.cos(ar), 0))
    zz_ = [D - 0.4 - 4.0 * q for q in range(int((D - 0.4 - Dt) / 4.0) + 1)]
    ring = []
    for z_ in zz_:
      pc = c_ * (kr(z_, ar) + OFF + 0.5) + V3((0, 0, z_)); ring.append([bf.verts.new((pc + (c_ * math.cos(2 * math.pi * k / 12) + t_ * math.sin(2 * math.pi * k / 12)) * 0.22) * S) for k in range(12)])
    for j in range(len(ring) - 1):
      for k in range(12):
        f = bf.faces.new((ring[j][k], ring[j][(k + 1) % 12], ring[j + 1][(k + 1) % 12], ring[j + 1][k])); f.smooth = True
    for z_ in zz_[::2]:
      for (w_, d0, d1, zh) in ((0.16, OFF + 0.041, 0.5, 0.35), (0.6, OFF - 0.02, 0.06, 0.6)):   # stand-off web (from the plate face: a shared base was coplanar) + base plate on the skin
        r0_ = kr(z_, ar) + d0; r1_ = kr(z_, ar) + (d1 if d1 > 0.1 else d0 + d1)
        cc = c_ * ((r0_ + r1_) / 2) + V3((0, 0, z_))
        vs = [bf.verts.new((cc + c_ * (sx * (r1_ - r0_) / 2) + t_ * (sy * w_ / 2) + V3((0, 0, sz * zh / 2))) * S) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
        for q in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)): bf.faces.new([vs[i] for i in q])
  bmesh.ops.recalc_face_normals(bf, faces=bf.faces)
  skins = []
  for k, L in enumerate(LODS):
    n = C.delete_faces(L, lambda c, nrm, mat, vs: 'cellskin' in mat and c.z < (D - 0.6) * S)
    nf = C.delete_faces(L, _frame_old)
    nr_ = C.delete_faces(L, _riser_old); print('HULL LOD%d: %d old riser faces out' % (k, nr_))
    nu = C.delete_faces(L, _under_skin); print('HULL LOD%d: %d inner-shell faces under the skin out' % (k, nu))
    # the cell roof slab used the same cladding scan (its 0.4 m outer edge shows): repaint it in the hull paint
    me = L.data
    if paint.name not in [m.name for m in me.materials]: me.materials.append(paint)
    pi = [m.name for m in me.materials].index(paint.name)
    bmL = bmesh.new(); bmL.from_mesh(me); uvL = bmL.loops.layers.uv.active or bmL.loops.layers.uv.new()
    names = [m.name for m in me.materials]; nr = 0
    for f in bmL.faces:
      if 'cellskin' in names[f.material_index]:
        f.material_index = pi; nr += 1; ac = math.atan2(f.calc_center_median().y, f.calc_center_median().x)
        for l in f.loops:
          a = math.atan2(l.vert.co.y, l.vert.co.x)
          while a - ac > math.pi: a -= 2 * math.pi
          while a - ac < -math.pi: a += 2 * math.pi
          l[uvL].uv = (a / (2 * math.pi) + (1.0 if ac < 0 else 0.0), l.vert.co.z / S / HT)
    bmL.to_mesh(me); bmL.free()
    print('HULL LOD%d: %d cladding + %d rib/girder faces out, %d roof-edge faces repainted, skin %d + frame %d tris in' % (k, n, nf, nr, ntri, ntri_f))
  # the new cladding + frame as their own LOD node set (one mesh shared by LOD0/1/2: it is cheap and the far LODs are never
  # closer than 5 km in the game), so the shipped file does not carry it three times
  o = C.new_obj('hw_keel_skin_LOD0', bm, [paint]); o2 = C.new_obj('keel_frame', bf, [frame]); C.join_into(o, [o2])
  o.name = 'hw_keel_skin_LOD0'; o.data.name = 'hw_keel_skin'
  for k in (1, 2):
    ok = bpy.data.objects.new('hw_keel_skin_LOD%d' % k, o.data); bpy.context.scene.collection.objects.link(ok)
  for k in range(3):
    ok = bpy.data.objects['hw_keel_skin_LOD%d' % k]; ok.parent = root; ok.matrix_parent_inverse.identity()
  REPORT['hull'] = {'skin_tris': ntri, 'rows': len(rows), 'bays': NB, 'strips': NS, 'offset_m': OFF}

if 'hull' in STAGES: hull()
if 'roof' in STAGES:
  exec(open(os.path.join(HERE, 'roof.py')).read())
if 'deck' in STAGES:
  exec(open(os.path.join(HERE, 'deck.py')).read())

# ---------------------------------------------------------------------------------------------------------- export
# every shipped material was double-sided: the hidden undersides of slabs and shells (cell-roof slab 0.47 m under the
# sedum, deck slab, inner hull) were drawn from above and z-fought through the real surface wherever a camera's depth
# step got near their gap (hall hi045/hi225 at ~1.5 km: a blue-white block mosaic). Opaque solids are closed and wound
# outward (qa/inverted.py): cull their back faces. Glass, foliage cards and alpha-clipped parts stay double-sided.
_TWO = ('glass', 'shrub', 'grass', 'leaf', 'leaves', 'fern', 'plant', 'hedge', 'sign')
ncull = 0
for m in bpy.data.materials:
  if any(k in m.name.lower() for k in _TWO) or getattr(m, 'blend_method', None) == 'CLIP': continue
  bs = m.node_tree.nodes.get('Principled BSDF') if m.use_nodes else None
  if bs is not None and (bs.inputs['Transmission Weight'].default_value > 0 or bs.inputs['Alpha'].is_linked): continue
  m.use_backface_culling = True; ncull += 1
REPORT['single_sided_materials'] = ncull
for o in bpy.context.scene.objects: o.select_set(False)
root.select_set(True)
for c in root.children_recursive: c.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True, export_yup=True,
  export_image_format='WEBP', export_image_quality=int(os.environ.get('HW_WEBP_Q', 88)), export_apply=False,
  export_texcoords=True, export_normals=True, export_materials='EXPORT', export_animations=False)
REPORT['seconds'] = round(time.time() - t0, 1)
json.dump(REPORT, open(OUT + '.report.json', 'w'), indent=1)
print('ISLAND_OUT', OUT, os.path.getsize(OUT), REPORT)
