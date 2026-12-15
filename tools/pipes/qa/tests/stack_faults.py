# Planted faults for qa/stack.py 'merged' (Duet b3, 15 Dec). Blender:  blender -b -P tests/stack_faults.py
#   sunk     : a 10 cm cube sunk 15 mm into a block                                   -> must FAIL (sinks)
#   past_end : a 10 cm cube resting on the ground 8 mm past the domed end of a long
#              loaf (nearest point on the loaf is on its curved end, normal facing away
#              from the cube's lower corner)                                          -> must not report 'sinks'
#   resting  : a cube resting on a block                                              -> PASS
import bpy, bmesh, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); import stack
def box(name, c, s):
  bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
  for v in bm.verts: v.co = v.co * 1.0; v.co.x = v.co.x * s[0] + c[0]; v.co.y = v.co.y * s[1] + c[1]; v.co.z = v.co.z * s[2] + c[2]
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def loaf(name, L, W, H, z0):
  bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=0.5)
  for v in bm.verts: v.co.x *= L; v.co.y *= W; v.co.z = v.co.z * H + z0 + H / 2
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def case(name, build, expect_sink):
  bpy.ops.wm.read_factory_settings(use_empty=True); objs = build(); bpy.context.view_layer.update()
  r = stack.check(objs, zground=0.0); sink = any('sinks' in i for i in r['issues'])
  ok = sink == expect_sink; print('STACK_FAULT', name, 'ok' if ok else 'MISSED', r['verdict'], r['issues'][:2]); return ok
res = [case('sunk', lambda: [box('block', (0, 0, 0.1), (0.4, 0.4, 0.2)), box('cube', (0, 0, 0.2 + 0.05 - 0.015), (0.1, 0.1, 0.1))], True),
       case('past_end', lambda: [loaf('loaf', 0.5, 0.14, 0.2, 0.0), box('cube', (0.25 + 0.05 + 0.008, 0, 0.05), (0.1, 0.1, 0.1))], False),
       case('resting', lambda: [box('block', (0, 0, 0.1), (0.4, 0.4, 0.2)), box('cube', (0, 0, 0.2 + 0.05 + 0.0005), (0.1, 0.1, 0.1))], False)]
print('STACK_FAULTS', '%d/%d ok' % (sum(res), len(res)))
sys.exit(0 if all(res) else 1)
