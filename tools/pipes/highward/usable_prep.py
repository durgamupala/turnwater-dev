# Highward cabins/docks through qa/usable.py (buildings' walk-through + door sweep): the fit glb holds LOD0-2 stacked and
# one baked shell mesh, so this writes a LOD0-only copy whose shell is named as wall/roof (usable.py finds the enclosure
# by those names) and keeps each sliding leaf as its own door node (tw use=door, slide_axis, travel_m from fit_vehicle).
#   blender -b -P usable_prep.py -- IN_bl.glb OUT.glb
import bpy, sys, json
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[0], A[1]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
for o in list(bpy.context.scene.objects):
  if o.type == 'MESH' and '_LOD' in o.name and o.name.rsplit('_LOD', 1)[1][:1] != '0': bpy.data.objects.remove(o)
for o in bpy.context.scene.objects:
  if o.type == 'MESH' and '_mv_' not in o.name and not o.get('tw'): o.name = 'shell_wall_roof'
  if o.get('tw') and isinstance(o['tw'], str) and o.parent and o.parent.get('tw') is None: pass
root = next((o for o in bpy.context.scene.objects if o.type == 'EMPTY' and o.get('tw')), None)
if root:   # usable.py reads kind from the root's tw
  t = json.loads(root['tw']) if isinstance(root['tw'], str) else dict(root['tw']); t.setdefault('kind', t.get('item_type', 'vehicle'))
  # boarded level from a platform (a cabin at its dock): usable.py's walker stands on z = 0, so the cabin floor (the
  # 'board' use height) is brought down to 0; sit points become use-point empties the walker must reach
  bz = [u['pos_m'][2] for u in t.get('uses', []) if u.get('use') == 'board']; fz = min(bz) if bz else 0.0
  if fz:
    for o in bpy.context.scene.objects:
      if o.parent is None: o.location.z -= fz
  for k, u in enumerate(t.get('uses', [])):
    if u.get('use') in ('board', 'look', 'light', 'switch'): continue   # reach points only: cabin lights and screens are worked from the attendant panel (its own use point), a view is looked at, not touched
    e = bpy.data.objects.new('use_%s_%d' % (u['use'], k), None); bpy.context.scene.collection.objects.link(e)
    e.location = (u['pos_m'][0], u['pos_m'][1], u['pos_m'][2] - fz); e['tw'] = json.dumps({'use': u['use'], 'r': 0.25})
  root['tw'] = json.dumps(t); print('USABLE_FLOOR', round(fz, 3))
print('USABLE_PREP', [o.name for o in bpy.context.scene.objects])
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True)
