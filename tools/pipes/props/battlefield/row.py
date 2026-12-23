#!/usr/bin/env python3
"""Tiling preview (capture only, not shipped): pier + straight + breach + straight + pier along X, and a corner run off
the first pier's side, from the RAW glbs, placed by their snap rules.   python3 row.py OUTDIR [walls|fence|run40]"""
import sys, os, math, bpy
out = sys.argv[1]; mode = sys.argv[2] if len(sys.argv) > 2 else 'walls'; fence = mode == 'fence'
bpy.ops.wm.read_factory_settings(use_empty=True)
def put(id_, x, y=0.0, yaw=0.0, hide=()):
  bpy.ops.import_scene.gltf(filepath=os.path.join(out, 'out', id_ + '_raw.glb'))
  roots = [o for o in bpy.context.selected_objects if o.parent is None]
  for r in roots: r.location = (x, y, 0); r.rotation_euler = (0, 0, yaw)
  kill = set()
  for o in bpy.context.selected_objects:
    if any(o.name.startswith(h) for h in hide): kill |= {o.name} | {c.name for c in o.children_recursive}
  for nm in kill:
    if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
if mode == 'run40':   # 40 m run: pier, ten 4 m sections (one breach), pier - for the repeat check
  put('town_stone_wall_end', 0.0)
  for i in range(10): put('town_stone_wall_breach' if i == 6 else ('town_stone_wall_straight_b' if i % 2 else 'town_stone_wall_straight'), 4.0 * i)   # A/B alternate
  put('town_stone_wall_end', 40.0 + 0.9, yaw=math.pi)
  name = 'bf_run40_walls'
elif not fence:
  put('town_stone_wall_end', 0.0)
  put('town_stone_wall_straight', 0.0); put('town_stone_wall_breach', 4.0); put('town_stone_wall_straight', 8.0)
  put('town_stone_wall_end', 12.0 + 0.9, yaw=math.pi)      # closing pier: its snap_px faces back along -X
  put('town_stone_wall_straight', -0.45, 0.45, math.pi / 2)    # corner: a run off the first pier's side (snap_py)
  name = 'bf_row_walls'
else:
  put('town_fence_post_rail', 0.0, hide=('end_post',)); put('town_fence_gate', 4.0, hide=('end_post',)); put('town_fence_post_rail', 8.0)
  name = 'bf_row_fence'
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(out, name + '.glb'), export_format='GLB', export_extras=False, export_yup=True, export_vertex_color='ACTIVE')
print('ROW', name)
