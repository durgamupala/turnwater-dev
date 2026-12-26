"""Brown paper round the loaf Bram gives: a stiff square sheet falls over the loaf lying on its crown, folds itself, and is turned over with it.
(Blender python) python wrap.py <breads.glb, not squeezed> <out folder>"""
import bpy, sys, math
import numpy as np
from mathutils import Vector
src, out = sys.argv[1:3]; bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; bpy.ops.import_scene.gltf(filepath=src); o = [q for q in S.objects if q.name.startswith('round_mid')][0]
def real(P):  # the loaf as loaves.ts makes it: its size, its foot drawn in
    lo, hi = P.min(0), P.max(0); P = (P - [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]) * [.25 / (hi[0] - lo[0]), .236 / (hi[1] - lo[1]), .126 / (hi[2] - lo[2])]; z = P[:, 2]; r = np.hypot(P[:, 0] / .125, P[:, 1] / .118); lim = .985 * np.sqrt(np.maximum(.02, 1 - ((.034 - z) / .036) ** 2)); P[:, :2] *= np.where((z < .034) & (r > lim), lim / np.maximum(r, 1e-6), 1)[:, None]; return P
fine = [q for q in S.objects if q.name.startswith('round_near')][0]; FP = real(np.array([fine.matrix_world @ v.co for v in fine.data.vertices])); FF = [list(p.vertices) for p in fine.data.polygons]
for q in list(S.objects):
    if q != o: bpy.data.objects.remove(q)
bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); P = real(np.array([v.co for v in o.data.vertices]))
P[:, 2] *= -1; P[:, 0] *= -1; T = 10; o.data.vertices.foreach_set('co', (P * T).ravel()); o.data.update(); o.modifiers.new('c', 'COLLISION'); o.collision.thickness_outer = .012; o.collision.cloth_friction = 12  # ten times as large: the solver likes it better
N, HALF = 72, .172; bpy.ops.mesh.primitive_grid_add(x_subdivisions=N, y_subdivisions=N, size=2 * HALF * T, location=(0, 0, .03)); c = bpy.context.object; c.rotation_euler[2] = .1; bpy.ops.object.transform_apply(rotation=True, location=True); rng = np.random.default_rng(5)
for v in c.data.vertices: v.co.z += rng.normal(0, .004)
m = c.modifiers.new('cloth', 'CLOTH'); s = m.settings; s.quality = 10; s.mass = .25; s.tension_stiffness = s.compression_stiffness = 60; s.shear_stiffness = 45; s.bending_stiffness = 9; s.tension_damping = s.compression_damping = s.shear_damping = 20; s.bending_damping = 3; s.air_damping = 2; m.collision_settings.distance_min = .010; m.collision_settings.use_self_collision = True; m.collision_settings.self_distance_min = .012; m.collision_settings.collision_quality = 4
s.use_pressure = False; bpy.ops.object.effector_add(type='FORCE', location=(0, 0, -.6)); w = bpy.context.object; w.field.strength = -11; w.field.falloff_power = 0  # hands press it to the loaf
S.frame_end = 90; m.point_cache.frame_end = 90
for i in range(1, 91): S.frame_set(i)
e = c.evaluated_get(bpy.context.evaluated_depsgraph_get()); Q = np.array([v.co for v in e.data.vertices]) / T; Q[:, 2] *= -1; Q[:, 0] *= -1; 
rr = np.hypot(Q[:, 0], Q[:, 1]); to = np.where(rr > .136, .136 + (rr - .136) * .45, rr); Q[:, :2] *= (to / np.maximum(rr, 1e-6))[:, None]  # hands held it closer
from mathutils.bvhtree import BVHTree
tr = BVHTree.FromPolygons(FP.tolist(), FF); mid = Vector((0, 0, .055))
for _ in range(3):
    for i, v in enumerate(Q):  # nowhere in the bread: 3 mm off its crust
        h, n, _i, d = tr.find_nearest(Vector(v)); a = Vector(v) - h
        if n.dot(h - mid) < 0: n = -n
        if a.dot(n) < .003: Q[i] = np.array(h + n * .003)
Q[:, 2] = np.maximum(Q[:, 2], .0004)
F = [list(p.vertices) for p in e.data.polygons]; print('height', Q[:, 2].min().round(4), Q[:, 2].max().round(4), 'wide', np.ptp(Q, 0).round(3))
me = bpy.data.meshes.new('wrap'); me.from_pydata(Q.tolist(), [], F); uv = me.uv_layers.new(name='uv')
gr = np.array([v.co for v in c.data.vertices]) / (2 * HALF * T) + .5
for l in me.loops: uv.data[l.index].uv = gr[l.vertex_index][:2]
q = bpy.data.objects.new('wrap', me); S.collection.objects.link(q); bpy.data.objects.remove(c); bpy.data.objects.remove(o); bpy.data.objects.remove(w); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
bpy.ops.export_scene.gltf(filepath=f'{out}/wrap.glb', export_materials='NONE', export_yup=True)
