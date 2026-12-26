"""Rolls dropped into a basket one after another, as heavy hard things, until they lie still: (Blender python) settle.py <basket.glb> <name of its near mesh> <given.glb> <how many> <out.json> [half length, half width to drop in]
[[kind, x, y, z, qx, qy, qz, qw]] in the basket's own frame; rolls and basket in the size they have there."""
import bpy, sys, json, random
from mathutils import Vector, Euler
B, NAME, G, N, OUT = sys.argv[1:6]; N = int(N); LX, LY = [float(v) for v in sys.argv[6:8]]; T = 10; random.seed(4); bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; bpy.ops.import_scene.gltf(filepath=B); bpy.ops.import_scene.gltf(filepath=G); O = {o.name: o for o in S.objects if o.type == 'MESH'}; bk = O[NAME]; KIND = ['roll_a', 'roll_b', 'roll_c', 'roll_d', 'roll_e']
def body(o, kind, shape, **k):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.rigidbody.object_add(type=kind); r = o.rigid_body; r.collision_shape = shape; r.friction = .38; r.restitution = 0; r.use_margin = True; r.collision_margin = .0005; [setattr(r, a, v) for a, v in k.items()]
bpy.ops.rigidbody.world_add(); w = S.rigidbody_world; w.substeps_per_frame = 14; w.solver_iterations = 30
for o in (bk, *[O[k + '_mid'] for k in KIND]): o.data.transform(o.matrix_world); o.matrix_world.identity(); o.data.transform(__import__('mathutils').Matrix.Scale(T, 4))
body(bk, 'PASSIVE', 'MESH'); hi = max(v.co.z for v in bk.data.vertices); rolls = []; bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, .02)); body(bpy.context.object, 'PASSIVE', 'BOX')
for i in range(N):
    k = KIND[(i * 2 + i // 5) % 5]; o = O[k + '_mid'].copy(); o.data = o.data.copy(); S.collection.objects.link(o); o.location = (random.uniform(-LX, LX) * T, random.uniform(-LY, LY) * T, hi + .5 + i * .62); o.rotation_euler = Euler((random.uniform(-.3, .3), random.uniform(-.3, .3), random.uniform(0, 6.28))); body(o, 'ACTIVE', 'CONVEX_HULL', mass=.6, linear_damping=.25, angular_damping=.6); rolls.append((k, o))
S.frame_end = 520; w.point_cache.frame_end = 520; before = None
for f in range(1, 521):
    S.frame_set(f)
    if f == 500: dg = bpy.context.evaluated_depsgraph_get(); before = [o.evaluated_get(dg).matrix_world.translation.copy() for _, o in rolls]
out = []; dg = bpy.context.evaluated_depsgraph_get(); lost = 0; still = 0
for (k, o), b in zip(rolls, before):
    m = o.evaluated_get(dg).matrix_world; p, q, _ = m.decompose(); still = max(still, (p - b).length / T); p /= T
    if abs(p.x) > LX * 1.9 or abs(p.y) > LY * 1.9: lost += 1; continue
    out.append([k, *[round(v, 4) for v in (p.x, p.z, -p.y, q.x, q.z, -q.y, q.w)]])
json.dump(out, open(OUT, 'w')); print('settled', len(out), 'fell beside', lost, 'still moving m', round(still, 5), 'highest', max(o[2] for o in out), 'lowest', min(o[2] for o in out))
