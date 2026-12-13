# Test/apply the detail kit to a built car glb (13 Dec): plates front/rear, badge, grille, rear wiper; kit objects are
# parented to the body LOD0 (prop_shot keeps only LOD0 and its children). usage: blender -b -P kit_apply_glb.py -- IN.glb OUT.glb [plate_z_front plate_z_rear]
import bpy, sys, math
from mathutils import Vector as V
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
exec(open('/home/user/turnwater-dev/tools/pipes/vehicles/detail_kit.py').read())
body = bpy.data.objects['era7_hatchback_LOD0']; tg = bpy.data.objects.get('era7_hatchback_mv_tailgate_LOD0')
ws = [o for o in bpy.data.objects if o.type == 'MESH' and 'LOD0' in o.name]
xs = [(o.matrix_world @ v.co).x for o in ws for v in o.data.vertices]; zs = [(o.matrix_world @ v.co).z for o in ws for v in o.data.vertices]
ys = [(o.matrix_world @ v.co).y for o in ws for v in o.data.vertices]; yc = (min(ys) + max(ys)) / 2
print('x', min(xs), max(xs), 'y', min(ys), max(ys), 'z', min(zs), max(zs))
def hit(objs, p, d):
  best = None
  for o in objs:
    h = kit_on_skin(o, p, d)
    if h and (best is None or (h[0] - V(p)).length < (best[0] - V(p)).length): best = h
  return best
cands = [body] + ([tg] if tg else [])
zf = float(a[2]) if len(a) > 2 else 0.42; zr_ = float(a[3]) if len(a) > 3 else 0.55
f = hit(cands, (max(xs) + 1, yc, zf), (-1, 0, 0)); r = hit(cands, (min(xs) - 1, yc, zr_), (1, 0, 0))
print('front', f, 'rear', r)
n_f = V((1, 0, 0)); n_r = V((-1, 0, 0))
if f: kit_plate(f[0] + n_f * 0.002, n_f, seed=3)
if r: kit_plate(r[0] + n_r * 0.002, n_r, rear=True, seed=3)
if r: kit_badge(hit(cands, (min(xs) - 1, yc, zr_ + 0.17), (1, 0, 0))[0] + n_r * 0.001, n_r)
g = hit(cands, (max(xs) + 1, yc, zf + 0.17), (-1, 0, 0))
if g: kit_grille(g[0] + n_f * 0.004, n_f, 0.62, 0.13)
# rear wiper: on the hatch glass, pivot low centre, lying across
rw = hit(cands, (min(xs) - 1, yc, 0.98), (1, 0, 0.0))
if rw: kit_wiper(rw[0] + rw[1] * 0.002, rw[0] + V((0, 0.42, 0.12)) + rw[1] * 0.002, rw[1])
for o in list(bpy.data.objects):
  if o.name.startswith('kit_'):
    mw = o.matrix_world.copy(); o.parent = body; o.matrix_world = mw
for o in list(bpy.data.objects):
  if 'LOD1' in o.name or 'LOD2' in o.name: bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_extras=True)
print('KIT_DONE')
