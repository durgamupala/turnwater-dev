# Invention pipeline, step 3 (Blender): make the generated model BE the engine's invention, then prove it.
#   blender -b -P fit.py -- MODEL_BL.glb ITEM.json OUT_DIR
# 1. find its working axis (for a roller: the axis whose slice profile has the engine's waist and round sections),
#    turn it to +X and stand it on its rims;
# 2. scale it to the engine's exact diameter and length (non-uniform scale is recorded; over 15% fails);
# 3. measure the result as the engine measures a design: solid voxels at 1 cm, slice radius profile, waist, solid share,
#    mass and centre of mass from the engine's own material densities by zone (ends/middle), against the spec;
# 4. write what the game simulates with into glTF extras on the root: mass, centre of mass, colliders (cylinders from
#    the profile), parts with their material data (density, stiffness, strength, source), and the function the engine
#    judged (how it rolls, effort against dragging, load).
import bpy, sys, os, json, math, mathutils
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; SRC, ITEM, OUT = a[0], a[1], a[2]
it = json.load(open(ITEM)); F = it['fit']; E = it['engine']; os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
lods = sorted([o for o in bpy.context.scene.objects if o.type == 'MESH'], key=lambda o: o.name)
for o in lods:
  mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
bpy.ops.object.select_all(action='DESELECT')
for o in lods: o.select_set(True)
bpy.context.view_layer.objects.active = lods[0]; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in list(bpy.context.scene.objects):
  if o.type != 'MESH': bpy.data.objects.remove(o)
L0 = next((o for o in lods if o.name.endswith('LOD0')), lods[0])
def verts(o): return [v.co.copy() for v in o.data.vertices]
V = verts(L0); c0 = sum(V, mathutils.Vector()) / len(V)

def profile(V, ax, n=16):
  """max distance from the axis line per slice along axis ax (through the centroid), and section roundness"""
  rest = [k for k in range(3) if k != ax]; lo = min(v[ax] for v in V); hi = max(v[ax] for v in V); sl = [0.0] * n; ext = []
  for v in V:
    i = min(n - 1, int((v[ax] - lo) / max(hi - lo, 1e-9) * n)); r = math.hypot(v[rest[0]] - c0[rest[0]], v[rest[1]] - c0[rest[1]]); sl[i] = max(sl[i], r)
  e = [max(v[k] for v in V) - min(v[k] for v in V) for k in rest]
  return sl, min(e) / max(e)

def circularity(V, ax, bins=36):
  """how round the outline is seen down axis ax: spread of the outermost radius over angle bins (0 = a perfect circle)"""
  rest = [k for k in range(3) if k != ax]; r = [0.0] * bins
  for v in V:
    dx, dy = v[rest[0]] - c0[rest[0]], v[rest[1]] - c0[rest[1]]; b = int((math.atan2(dy, dx) + math.pi) / (2 * math.pi) * bins) % bins; r[b] = max(r[b], math.hypot(dx, dy))
  m = sum(r) / bins; return (sum((x - m) ** 2 for x in r) / bins) ** 0.5 / max(m, 1e-9)
cands = sorted((circularity(V, ax), ax) for ax in range(3)); AX = cands[0][1]
print('AXIS', AX, [(round(c, 3), a_) for c, a_ in cands])
# turn: chosen axis -> X
R = mathutils.Matrix.Identity(4)
if AX == 1: R = mathutils.Matrix.Rotation(-math.pi / 2, 4, 'Z')
elif AX == 2: R = mathutils.Matrix.Rotation(math.pi / 2, 4, 'Y')
for o in lods: o.data.transform(R); o.data.update()
V = verts(L0); lo = mathutils.Vector([min(v[k] for v in V) for k in range(3)]); hi = mathutils.Vector([max(v[k] for v in V) for k in range(3)])
ctr = (lo + hi) / 2; Lm = hi.x - lo.x; Dm = max(hi.y - lo.y, hi.z - lo.z)
sx, syz = F['length_m'] / Lm, F['diameter_m'] / Dm
S = mathutils.Matrix.Diagonal((sx, syz, syz, 1.0)) @ mathutils.Matrix.Translation(-ctr)
for o in lods: o.data.transform(S); o.data.update()
for o in lods: o.data.transform(mathutils.Matrix.Translation((0, 0, F['diameter_m'] / 2))); o.data.update()   # on its rims
aniso = abs(sx / syz - 1)
import bmesh
def clean(o):
  # image-to-3D often keeps a slab of floor or a stand from the photo: loose parts mostly outside the rolling envelope go
  bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); seen = set(); kill = []; R0 = F['diameter_m'] / 2
  for v0 in bm.verts:
    if v0.index in seen: continue
    part = []; stack = [v0]; seen.add(v0.index)
    while stack:
      v = stack.pop(); part.append(v)
      for e in v.link_edges:
        w_ = e.other_vert(v)
        if w_.index not in seen: seen.add(w_.index); stack.append(w_)
    out = sum(1 for v in part if math.hypot(v.co.y, v.co.z - R0) > R0 * 1.04 or abs(v.co.x) > F['length_m'] / 2 * 1.04)
    if out > 0.3 * len(part): kill += part
  n = len(kill); bmesh.ops.delete(bm, geom=list(set(kill)), context='VERTS'); bm.to_mesh(o.data); bm.free(); return n
removed = {o.name: clean(o) for o in lods}; print('CLEAN', removed)
# measure: solid voxels (1 cm) by ray parity against LOD0
bvh = BVHTree.FromObject(L0, bpy.context.evaluated_depsgraph_get())
step = 0.01; D, Lx = F['diameter_m'], F['length_m']; nx, ny = int(Lx / step) + 1, int(D / step) + 1
def inside(p):
  # nearest surface point: inside when the point is behind the face there (image-to-3D shells are not always closed, so
  # ray parity under-counts thin bars)
  h = bvh.find_nearest(p, step * 3)
  if h[0] is None: return False
  return (p - h[0]).dot(h[1]) < 0
zone_den = {}
for zn, mats in E['rolling']['materials_by_zone'].items():
  tot = sum(mats.values()); zone_den[zn] = sum(E['materials'][m]['density'] * n for m, n in mats.items()) / tot
vox = []; slice_r = [0.0] * nx; mass = 0.0; mom = mathutils.Vector()
for i in range(nx):
  x = -Lx / 2 + (i + 0.5) * step; t = (i + 0.5) / nx; zn = 'ends' if (t < 0.25 or t > 0.75) else 'middle'
  for j in range(ny):
    y = -D / 2 + (j + 0.5) * step
    for k in range(ny):
      z = (k + 0.5) * step; r = math.hypot(y, z - D / 2)
      if r > D / 2 + step: continue
      p = mathutils.Vector((x, y, z))
      if inside(p):
        m = zone_den[zn] * step ** 3; mass += m; mom += p * m; vox.append((i, zn)); slice_r[i] = max(slice_r[i], r)
vol = len(vox) * step ** 3; solid = vol / (math.pi * (D / 2) ** 2 * Lx)
live = [r for r in slice_r if r > 0]; rmax = max(live) if live else 1
q = len(slice_r) // 4; midr = slice_r[q: max(q + 1, 3 * len(slice_r) // 4)]; waist = (min(midr) / rmax) if midr else 1
com = (mom / mass) if mass else mathutils.Vector()
T = F['tol']; issues = []
if aniso > 0.15: issues.append('needed %.0f%% non-uniform scale to reach the engine size' % (aniso * 100))
if abs(waist - F['waist']) > T['waist']: issues.append('waist %.2f vs engine %.2f' % (waist, F['waist']))
if abs(mass / F['mass_kg'] - 1) > T['mass']: issues.append('mass %.2f kg vs engine %.2f kg (solid share %.2f vs %.2f)' % (mass, F['mass_kg'], solid, F['solid_share']))
fitrep = {'axis_found': AX, 'scale': [round(sx, 3), round(syz, 3)], 'anisotropy': round(aniso, 3), 'diameter_m': D, 'length_m': Lx,
          'waist': round(waist, 3), 'waist_engine': F['waist'], 'solid_share': round(solid, 3), 'solid_engine': F['solid_share'],
          'mass_kg': round(mass, 3), 'mass_engine': F['mass_kg'], 'profile_m': [round(r, 3) for r in slice_r], 'com_m': [round(c, 4) for c in com], 'issues': issues,
          'verdict': 'PASS' if not issues else 'FIX'}
print('FIT', json.dumps(fitrep))
# colliders: runs of slices with similar radius -> cylinders along X
cols = []; i = 0
while i < nx:
  if slice_r[i] == 0: i += 1; continue
  j = i; r0 = slice_r[i]
  while j + 1 < nx and slice_r[j + 1] > 0 and abs(slice_r[j + 1] - r0) < 0.25 * r0: j += 1
  cols.append({'shape': 'cylinder', 'axis': 'x', 'centre': [round(-Lx / 2 + (i + j + 1) / 2 * step, 4), 0.0, round(D / 2, 4)],
               'radius': round(max(slice_r[i:j + 1]), 4), 'length': round((j - i + 1) * step, 4)}); i = j + 1
parts = [{'zone': zn, 'materials': {m: dict(E['materials'][m], share=round(n / sum(ms.values()), 3)) for m, n in ms.items()}} for zn, ms in E['rolling']['materials_by_zone'].items()]
extras = {'invention': {'engine_id': it['id'], 'need': E['need'], 'their_name': E['name'], 'their_word': E['their_word'], 'said': E['said'], 'place': E['place'],
          'world_day': E['world_day'], 'like_human': [h['name'] for h in E['novelty'].get('like', [])]},
          'physics': {'mass_kg': round(mass, 3), 'mass_engine_kg': F['mass_kg'], 'com_m': fitrep['com_m'], 'colliders': cols, 'parts': parts,
                      'frame': 'glTF y-up after export: rolling axis along x, resting on its rims'},
          'function': {'how': E['judged']['measures'].get('how'), 'axis': 'x', 'diameter_m': D, 'effort_ratio': E['judged']['measures'].get('effort_ratio'),
                       'effort_J_per_kg_m': E['judged']['measures'].get('effort_J_per_kg_m'), 'load_kg': E['judged']['measures'].get('load_kg')},
          'fit': fitrep}
root = bpy.data.objects.new(it['id'], None); bpy.context.scene.collection.objects.link(root)
for o in lods: o.parent = root
for k, v in extras.items(): root[k] = json.dumps(v)
json.dump(extras, open(os.path.join(OUT, 'fit.json'), 'w'), indent=1)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, it['id'] + '_bl.glb'), export_format='GLB', export_extras=True, export_image_format='WEBP')
print('FIT_DONE', fitrep['verdict'])
