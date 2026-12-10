# Invention pipeline, fit gate for carved bodies (vessels first), Blender:
#   blender -b -P fit_body.py -- MODEL_BL.glb ITEM.json OUT_DIR
# The model must BE the engine's invention: its outer size is scaled to the engine's box (uniform, upright, the open side
# up), then measured as the engine measures a design: solid voxels at 1 cm -> solid share and mass from the engine's own
# material density, and, for a vessel, the water it holds (priority flood over the 1 cm floor heights: water stands in
# a column up to the lowest rim it would spill over). Writes physics/function extras on the root like fit.py.
import bpy, sys, os, json, math, heapq, mathutils
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; SRC, ITEM, OUT = a[0], a[1], a[2]
it = json.load(open(ITEM)); F = it['fit']; E = it['engine']; os.makedirs(OUT, exist_ok=True); bb = F['bbox_m']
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
V = [v.co.copy() for v in L0.data.vertices]
lo = mathutils.Vector([min(v[k] for v in V) for k in range(3)]); hi = mathutils.Vector([max(v[k] for v in V) for k in range(3)]); ext = hi - lo
# a built structure stands as built: lod.py lays a tall thing on its side when that is more stable (right for a loose log,
# wrong for a tower set into the ground). If the engine's tallest axis is z and the model's longest is not, stand it up.
if bb[2] > 1.5 * max(bb[0], bb[1]) and ext.z < max(ext.x, ext.y):
  rot = mathutils.Matrix.Rotation(math.pi / 2, 4, 'Y' if ext.x > ext.y else 'X')
  for o in lods: o.data.transform(rot); o.data.update()
  V = [v.co.copy() for v in L0.data.vertices]
  lo = mathutils.Vector([min(v[k] for v in V) for k in range(3)]); hi = mathutils.Vector([max(v[k] for v in V) for k in range(3)]); ext = hi - lo
  print('STOOD_UP')
# which end is down: a built tower is wide at its foot and narrows to its mast; standing it up can land it on its head
if F['form'] == 'tower':
  def spread(sel): return max((max(v[k] for v in sel) - min(v[k] for v in sel)) for k in (0, 1)) if sel else 0.0
  bot = spread([v for v in V if v.z < lo.z + 0.15 * ext.z]); topw = spread([v for v in V if v.z > hi.z - 0.15 * ext.z])
  if bot < topw * 0.8:
    for o in lods: o.data.transform(mathutils.Matrix.Rotation(math.pi, 4, 'X')); o.data.update()
    V = [v.co.copy() for v in L0.data.vertices]
    lo = mathutils.Vector([min(v[k] for v in V) for k in range(3)]); hi = mathutils.Vector([max(v[k] for v in V) for k in range(3)]); ext = hi - lo
    print('FLIPPED_UPRIGHT', round(bot, 2), round(topw, 2))
# footprint axes may be swapped (x <-> y); keep z up. Uniform scale from the footprint, height recorded.
if (ext.x > ext.y) != (bb[0] > bb[1]) and abs(bb[0] - bb[1]) > 0.02:
  for o in lods: o.data.transform(mathutils.Matrix.Rotation(math.pi / 2, 4, 'Z')); o.data.update()
  V = [v.co.copy() for v in L0.data.vertices]
  lo = mathutils.Vector([min(v[k] for v in V) for k in range(3)]); hi = mathutils.Vector([max(v[k] for v in V) for k in range(3)]); ext = hi - lo
s = bb[2] / ext.z if F['form'] == 'tower' else (bb[0] / ext.x + bb[1] / ext.y) / 2   # towers: true height; logs may overhang
ctr = mathutils.Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
M = mathutils.Matrix.Translation((bb[0] / 2, bb[1] / 2, 0)) @ mathutils.Matrix.Scale(s, 4) @ mathutils.Matrix.Translation(-ctr)
for o in lods: o.data.transform(M); o.data.update()
size = [ext.x * s, ext.y * s, ext.z * s]
dg = bpy.context.evaluated_depsgraph_get(); tree = BVHTree.FromObject(L0, dg)
step = max(0.01, max(size) / 150); nx, ny, nz = [max(1, int(round(x / step))) for x in size]
main = max(E['materials'], key=lambda k: E['materials'][k]['cells']); den = E['materials'][main]['density']
solid = 0; mass = 0.0; mom = mathutils.Vector(); floor = [[0] * ny for _ in range(nx)]; top = [[0] * ny for _ in range(nx)]
for i in range(nx):
  for j in range(ny):
    for k in range(nz):
      p = mathutils.Vector(((i + .5) * step, (j + .5) * step, (k + .5) * step)); h = tree.find_nearest(p)
      if h[0] is not None and (h[0] - p).dot(h[1]) > 0:
        solid += 1; m = den * step ** 3; mass += m; mom += p * m; top[i][j] = k + 1
# water: priority flood over column tops (a column with no wood at all lets water out at the floor)
INF = 10 ** 9; lev = [[INF] * ny for _ in range(nx)]; pq = []
for i in range(nx):
  for j in range(ny):
    if i in (0, nx - 1) or j in (0, ny - 1): lev[i][j] = top[i][j]; heapq.heappush(pq, (top[i][j], i, j))
while pq:
  l, i, j = heapq.heappop(pq)
  if l > lev[i][j]: continue
  for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
    u, v = i + di, j + dj
    if 0 <= u < nx and 0 <= v < ny:
      nl = max(l, top[u][v])
      if nl < lev[u][v]: lev[u][v] = nl; heapq.heappush(pq, (nl, u, v))
held_l = sum(max(0, lev[i][j] - top[i][j]) for i in range(nx) for j in range(ny)) * step ** 3 * 1000
share = solid / max(1, nx * ny * nz); com = mom / max(mass, 1e-9)
T = F['tol']; issues = []
for k, n_ in enumerate('xyz'):
  # towers: overhanging log ends + access ladder sit outside the engine box
  if abs(size[k] / bb[k] - 1) > T['size'] * (3.5 if F['form'] == 'tower' and k < 2 else 1): issues.append('size %s %.3f vs engine %.3f m' % (n_, size[k], bb[k]))
notes = []
if abs(mass / F['mass_kg'] - 1) > T['mass']:
  if F.get('cell_m', 0) > 0.2: notes.append('mass %.0f kg vs engine %.0f kg: engine cells are %.1f m, coarser than any log; physics uses the engine mass' % (mass, F['mass_kg'], F['cell_m']))
  else: issues.append('mass %.2f kg vs engine %.2f kg' % (mass, F['mass_kg']))
eng_held = E.get('judged', {}).get('measures', {}).get('held_l')
if E['need'] == 'vessel' and eng_held:
  if abs(held_l / eng_held - 1) > 0.25: issues.append('holds %.2f l vs engine %.2f l' % (held_l, eng_held))
fitrep = {'form': F['form'], 'scale': round(s, 3), 'size_m': [round(x, 3) for x in size], 'bbox_engine': bb, 'solid_share': round(share, 3),
          'solid_engine': F['solid_share'], 'mass_kg': round(mass, 3), 'mass_engine': F['mass_kg'], 'held_l': round(held_l, 3), 'held_engine_l': eng_held,
          'com_m': [round(c, 4) for c in com], 'issues': issues, 'notes': notes, 'verdict': 'PASS' if not issues else 'FIX'}
print('FIT', json.dumps(fitrep))
md = E['materials'][main]
UJ = os.environ.get('USE_JSON')   # use points from craft.py (box fractions) -> metres in the fitted frame
use_pts = [{'kind': u['kind'], 'pos_m': [round(u['frac'][k] * size[k], 3) for k in range(3)]} for u in json.load(open(UJ))] if UJ and os.path.exists(UJ) else []
extras = {'invention': {'engine_id': it['id'], 'need': E['need'], 'their_name': E['name'], 'their_word': E['their_word'], 'said': E['said'], 'place': E['place'],
          'world_day': E['world_day'], 'like_human': [h['name'] for h in E.get('novelty', {}).get('like', [])]},
          'physics': {'mass_kg': round(mass, 3) if not notes else F['mass_kg'], 'mass_model_kg': round(mass, 3), 'mass_engine_kg': F['mass_kg'], 'com_m': fitrep['com_m'],
                      'colliders': [{'shape': 'box', 'centre': [round(x / 2, 4) for x in size], 'size': [round(x, 4) for x in size]}],
                      'parts': [{'zone': 'body', 'materials': {main: dict(md, share=1.0)}}], 'frame': 'glTF y-up after export; open side up, corner at origin'},
          'function': ({'how': 'holds water', 'held_l': round(held_l, 3), 'held_engine_l': eng_held} if E['need'] == 'vessel' else {'how': 'stands', 'height_m': round(size[2], 3), 'engine': E.get('judged', {}).get('measures')}),
          'use_points': use_pts, 'fit': fitrep}
root = bpy.data.objects.new(it['id'], None); bpy.context.scene.collection.objects.link(root)
for o in lods: o.parent = root
for k, v in extras.items(): root[k] = json.dumps(v)
json.dump(extras, open(os.path.join(OUT, 'fit.json'), 'w'), indent=1)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, it['id'] + '_bl.glb'), export_format='GLB', export_extras=True, export_image_format='WEBP')
print('FIT_DONE', fitrep['verdict'])
