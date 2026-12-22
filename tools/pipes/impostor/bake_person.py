"""Crowd person, film grade: the tribe man (generated, committed asset) on the shared walk, skin with subsurface scatter,
and real coiled strands instead of hair cards. usage: bake_person.py out part parts  (PPL = folder with merged glbs)"""
import sys, os; sys.path[:0] = [os.environ.get('PYX', ''), os.path.dirname(__file__)]
import bpy, numpy as np, bake_views; from goat_groom import nrm
out, part, parts = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); F = 12; n = 45000; K = 9; rng = np.random.default_rng(3)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=os.environ['PPL'] + '/t_man5.glb'); S = bpy.context.scene
for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.parent is None and o.name.startswith('Icosphere')]: bpy.data.objects.remove(o)
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); obs = [o for o in bpy.data.objects if o.type == 'MESH']; act = bpy.data.actions[0]; print([o.name for o in obs], act.name, act.frame_range[:])
rig.animation_data_create()
for t in rig.animation_data.nla_tracks: t.mute = True
rig.animation_data.action = act
if act.slots: rig.animation_data.action_slot = act.slots[0]
ob = max(obs, key=lambda o: len(o.data.polygons)); me = ob.data; print([m.name for m in me.materials])
me.calc_loop_triangles(); nt = len(me.loop_triangles); T = np.zeros(nt * 3, np.int32); me.loop_triangles.foreach_get('vertices', T); T = T.reshape(-1, 3); mi = np.zeros(nt, np.int32); me.loop_triangles.foreach_get('material_index', mi)
hs = [i for i, m in enumerate(me.materials) if m.name.startswith('hair_shell')]; ht = T[np.isin(mi, hs)]; v = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3).astype(float)
P = v[ht]; ar = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1); vt = ht[rng.choice(len(ht), n, p=ar / ar.sum())]; q = np.sqrt(rng.random(n)); r2 = rng.random(n); B = np.stack([1 - q, q * (1 - r2), q * r2], 1)
def frame(vs): a = vs[vt[:, 0]]; e1 = nrm(vs[vt[:, 1]] - a); nn = nrm(np.cross(e1, vs[vt[:, 2]] - a)); return np.stack([e1, np.cross(nn, e1), nn], 2)
s = np.linspace(0, 1, K); L = rng.uniform(.012, .032, n); w = rng.uniform(1.5, 3.0, n) * 6.28; ph = rng.random(n) * 6.28; r = rng.uniform(.002, .0045, n); lean = rng.normal(0, .5, (n, 2))
loc = np.stack([r[:, None] * (np.cos(w[:, None] * s + ph[:, None]) - np.cos(ph)[:, None]) + lean[:, :1] * L[:, None] * s, r[:, None] * (np.sin(w[:, None] * s + ph[:, None]) - np.sin(ph)[:, None]) + lean[:, 1:] * L[:, None] * s, L[:, None] * s], 2)
cu = bpy.data.hair_curves.new('hair'); cu.add_curves([K] * n); co = bpy.data.objects.new('hair', cu); S.collection.objects.link(co); (cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT')).data.foreach_set('value', np.tile(np.linspace(1, .5, K) * 1.3e-4, n).astype(np.float32))
hm = bpy.data.materials.new('hairs'); hm.use_nodes = True; N = hm.node_tree; N.nodes.clear(); h = N.nodes.new('ShaderNodeBsdfHairPrincipled'); h.parametrization = 'MELANIN'; h.inputs['Melanin'].default_value = .92; h.inputs['Roughness'].default_value = .35; o_ = N.nodes.new('ShaderNodeOutputMaterial'); N.links.new(h.outputs[0], o_.inputs[0]); cu.materials.append(hm)
for m in me.materials:
    b = next((x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None)
    if not b: continue
    b.inputs['Specular IOR Level'].default_value = .25
    if m.name.startswith('Material_0'): b.inputs['Subsurface Weight'].default_value = .12; b.inputs['Subsurface Radius'].default_value = (.012, .005, .003); b.inputs['Subsurface Scale'].default_value = 1
def set_frame(f):
    S.frame_set(int(f), subframe=f - int(f)); oe = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); em = oe.to_mesh(); a = np.zeros(len(em.vertices) * 3, np.float32); em.vertices.foreach_get('co', a); a = a.reshape(-1, 3).astype(float); M = np.array(oe.matrix_world); a = a @ M[:3, :3].T + M[:3, 3]; oe.to_mesh_clear()
    fr = frame(a); p = (a[vt] * B[:, :, None]).sum(1)[:, None] + np.einsum('nki,nji->nkj', loc, fr); cu.attributes['position'].data.foreach_set('vector', p.astype(np.float32).ravel()); cu.update_tag(); set_frame.a = a
# one gait cycle out of the take (its first ~14 frames still swing in from the bind pose): the pair of frames most alike
Q = {f: (set_frame(f), set_frame.a[::40])[1] for f in range(14, int(act.frame_range[1]) + 1)}; f0, f1 = min(((a, b) for a in Q for b in Q if 20 <= b - a <= 36), key=lambda p: np.abs(Q[p[0]] - Q[p[1]]).mean()); print('cycle', f0, f1, np.abs(Q[f0] - Q[f1]).mean())
T_ = float(f1 - f0); print('bounds', set_frame.a.min(0), set_frame.a.max(0))
bake_views.run(S, out, (0, 0, .92), 2.05, 16, 6, [f0 + T_ * i / F for i in range(F)], set_frame, 256, 48, part=(part, parts), budget=int(os.environ.get('BUDGET', 400)))
