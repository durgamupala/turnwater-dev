# Planted faults for the Highward walk-through test (Blender, CPU): copy a crafted build with one fault put in.
#   python mutate.py -- RAW.glb OUT.glb MODE [ARGS]       (sidecars RAW.movers/use/features.json are copied beside OUT)
#   nodoor PANEL               the panel's node and its movers entry are taken away (a doorway left open, a gate never hung)
#   hole FX0 FY0 FZ0 FX1 FY1 FZ1   faces of the fixed build whose centres lie in this box (fractions of the build's
#                              bounding box) are deleted (a pane left out of a balustrade, a hole in a cabin wall)
#   travel PANEL F             the panel's swing or slide is scaled by F (2: over-swings into the frame; 0.1: jams)
import bpy, bmesh, sys, os, json, shutil
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT, MODE = A[0], A[1], A[2]; ARGS = A[3:]
bi, bo = IN[:-len('.glb')], OUT[:-len('.glb')]
for ext in ('.use.json', '.features.json'):
  if os.path.exists(bi + ext): shutil.copy(bi + ext, bo + ext)
mov = json.load(open(bi + '.movers.json')) if os.path.exists(bi + '.movers.json') else []
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
if MODE == 'nodoor':
  m = next(m for m in mov if m['name'] == ARGS[0]); bpy.data.objects.remove(bpy.data.objects[m['node']]); mov = [x for x in mov if x is not m]
elif MODE == 'hole':
  f = [float(x) for x in ARGS[:6]]
  vs = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]; lo = [min(v[k] for v in vs) for k in range(3)]; hi = [max(v[k] for v in vs) for k in range(3)]
  b0 = [lo[k] + f[k] * (hi[k] - lo[k]) for k in range(3)]; b1 = [lo[k] + f[k + 3] * (hi[k] - lo[k]) for k in range(3)]
  movers = {m['node'] for m in mov}; gone = 0
  for o in obs:
    if o.name in movers: continue
    bm = bmesh.new(); bm.from_mesh(o.data); M = o.matrix_world
    dead = [fc for fc in bm.faces if all(b0[k] <= (M @ fc.calc_center_median())[k] <= b1[k] for k in range(3))]
    gone += len(dead); bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(o.data); bm.free()
  print('MUTATE hole: %d faces deleted' % gone)
  if not gone: sys.exit('MUTATE hole: no face in the box')
elif MODE == 'travel':
  m = next(m for m in mov if m['name'] == ARGS[0]); k = float(ARGS[1])
  if m.get('slide'): m['slide'] = [x * k for x in m['slide']]
  else: m['open_deg'] = m['open_deg'] * k
else: sys.exit('unknown mode ' + MODE)
json.dump(mov, open(bo + '.movers.json', 'w'), indent=1)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_apply=False, export_extras=True)
print('MUTATE', MODE, ARGS, '->', OUT)
