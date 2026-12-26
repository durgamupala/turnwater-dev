"""Brown paper round the loaf Bram gives: a stiff square sheet falls over the loaf lying on its crown, folds itself, and is turned over with it.
(Blender python) python wrap.py <given.glb of thin.py, not squeezed> <out folder> <paper_h.npy of paper.py>"""
import bpy, sys, math
import numpy as np
from mathutils import Vector
src, out, crease = sys.argv[1:4]; bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; bpy.ops.import_scene.gltf(filepath=src); get = lambda n: [q for q in S.objects if q.name == n][0]
o, fine = get('given_mid'), get('given_near'); FP = np.array([fine.matrix_world @ v.co for v in fine.data.vertices]); FF = [list(p.vertices) for p in fine.data.polygons]; K = np.load(crease)  # the creases of a real crumpled sheet, 0 to 1
for q in list(S.objects):
    if q != o: bpy.data.objects.remove(q)
bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); P = np.array([v.co for v in o.data.vertices])
P[:, 2] *= -1; P[:, 0] *= -1; T = 10; o.data.vertices.foreach_set('co', (P * T).ravel()); o.data.update(); o.modifiers.new('c', 'COLLISION'); o.collision.thickness_outer = .012; o.collision.cloth_friction = 12  # ten times as large: the solver likes it better
N, HALF = 88, .172; bpy.ops.mesh.primitive_grid_add(x_subdivisions=N, y_subdivisions=N, size=2 * HALF * T, location=(0, 0, .03)); c = bpy.context.object; c.rotation_euler[2] = .1; bpy.ops.object.transform_apply(rotation=True, location=True); 
gr = np.array([v.co for v in c.data.vertices]) / (2 * HALF * T) + .5; k_ = K[np.clip(((1 - gr[:, 1]) * K.shape[0]).astype(int), 0, K.shape[0] - 1), np.clip((gr[:, 0] * K.shape[1]).astype(int), 0, K.shape[1] - 1)]; k_ = k_ - k_.mean()
for v, h in zip(c.data.vertices, k_): v.co.z += h * .26  # crumpled once already
import bmesh; bm = bmesh.new(); bm.from_mesh(c.data); edge = lambda v: .192 + .010 * math.sin(2 * math.atan2(v.co.y, v.co.x) + .6) + .005 * math.sin(5 * math.atan2(v.co.y, v.co.x) + 1) + .0022 * math.sin(11 * math.atan2(v.co.y, v.co.x)) + rng.normal(0, .0006); R_ = lambda v: math.hypot(v.co.x, v.co.y) / T; cell = 2 * HALF / N; rng = np.random.default_rng(5); bmesh.ops.delete(bm, geom=[v for v in bm.verts if R_(v) > .192 + .010 * math.sin(2 * math.atan2(v.co.y, v.co.x) + .6) + .005 * math.sin(5 * math.atan2(v.co.y, v.co.x) + 1) + .0022 * math.sin(11 * math.atan2(v.co.y, v.co.x)) + cell * .45], context='VERTS')
for v in [v for v in bm.verts if v.is_boundary and R_(v) > .173]: k = edge(v) / R_(v); v.co.x *= k; v.co.y *= k  # a torn edge, not a stair
bm.to_mesh(c.data); bm.free(); gr = np.array([v.co for v in c.data.vertices]) / (2 * HALF * T) + .5  # its corners torn off
m = c.modifiers.new('cloth', 'CLOTH'); s = m.settings; s.quality = 10; s.mass = .25; s.tension_stiffness = s.compression_stiffness = 60; s.shear_stiffness = 45; s.bending_stiffness = 3; s.tension_damping = s.compression_damping = s.shear_damping = 20; s.bending_damping = 3; s.air_damping = 2; m.collision_settings.distance_min = .010; m.collision_settings.use_self_collision = True; m.collision_settings.self_distance_min = .012; m.collision_settings.collision_quality = 4
s.use_pressure = False; bpy.ops.object.effector_add(type='FORCE', location=(0, 0, -.6)); w = bpy.context.object; w.field.strength = -11; w.field.falloff_power = 0  # hands press it to the loaf
S.frame_end = 90; m.point_cache.frame_end = 90
for i in range(1, 91): S.frame_set(i)
nd_ = lambda g: K[np.clip(((1 - g[:, 1]) * K.shape[0]).astype(int), 0, K.shape[0] - 1), np.clip((g[:, 0] * K.shape[1]).astype(int), 0, K.shape[1] - 1)]
e = c.evaluated_get(bpy.context.evaluated_depsgraph_get()); Q = np.array([v.co for v in e.data.vertices]) / T; Q[:, 2] *= -1; Q[:, 0] *= -1; 
kk = nd_(gr); Qn = np.array([v.normal for v in e.data.vertices]) * [-1, 1, -1]; Qn *= np.sign((Qn * (Q - [0, 0, .06])).sum(1))[:, None]; Q += Qn * ((kk - .3) * .011).clip(0)[:, None]  # it does not lie smooth
rr = np.hypot(Q[:, 0], Q[:, 1]); to = np.where(rr > .131, .131 + (rr - .131) * .30, rr); Q[:, :2] *= (to / np.maximum(rr, 1e-6))[:, None]  # hands held it closer
from mathutils.bvhtree import BVHTree
tr = BVHTree.FromPolygons(FP.tolist(), FF); mid = Vector((0, 0, .055))
for _ in range(3):
    for i, v in enumerate(Q):  # nowhere in the bread: 3 mm off its crust
        h, n, _i, d = tr.find_nearest(Vector(v)); a = Vector(v) - h
        if n.dot(h - mid) < 0: n = -n
        if a.dot(n) < .003: Q[i] = np.array(h + n * .003)
z_ = Q[:, 2]; Q[:, 2] = np.where(z_ < .010, z_ * (z_ / .010).clip(0, 1) ** .8, z_); Q[:, 2] = np.maximum(Q[:, 2], .0004)  # its weight presses it flat
F = [list(p.vertices) for p in e.data.polygons]; print('height', Q[:, 2].min().round(4), Q[:, 2].max().round(4), 'wide', np.ptp(Q, 0).round(3))
me = bpy.data.meshes.new('wrap'); me.from_pydata(Q.tolist(), [], F); uv = me.uv_layers.new(name='uv')
for l in me.loops: g_ = .5 + (gr[l.vertex_index] - .5) * .86; uv.data[l.index].uv = ((2 + g_[0] * 1274) / 2048, 1 - (1282 + (1 - g_[1]) * 764) / 2048)  # its corner of the bread's picture
q = bpy.data.objects.new('wrap', me); S.collection.objects.link(q); bpy.data.objects.remove(c); bpy.data.objects.remove(o); bpy.data.objects.remove(w); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
m = q.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, 5600 / sum(len(f) - 2 for f in F)); bpy.context.view_layer.objects.active = q; bpy.ops.object.select_all(action='DESELECT'); q.select_set(True); bpy.ops.object.modifier_apply(modifier='d'); print('height', 'triangles', sum(len(p.vertices) - 2 for p in me.polygons))
bpy.ops.export_scene.gltf(filepath=f'{out}/wrap.glb', export_materials='NONE', export_yup=True)
