"""Sculpts made light for a phone: <blender python> pack.py job.json
job: {"out": "breads", "size": 2048, "grid": 2|3, "items": [{"name", "file", "turn": [x,y,z] degrees after standing it up, "size": [long, high, wide] metres, "near", "mid", "far": triangles, "cut": [[place in shares of the box, direction that goes]], "stand": true = turned upright by itself, "flat": share of the height pressed flat at the foot, "voxel": 160 = drawn over with one closed skin, so many steps along its length, "cell": [x, y, width] in shares of the picture, "hang": [share of the depth, lean taken out], "patch": [[x0, x1, z0, z1] in metres], "shell": true = for a sculpt with holes, thickened first, "even": true = not stretched }]}
Each thing: turned upright, given its real size, two versions with new uv in its own cell of one shared picture; colour and relief baked from the sculpt.
out.glb (meshes name_near, name_mid, name_far; middle of the foot at 0; long side along x), out_col.png, out_nor.png"""
import bpy, bmesh, sys, json, math, numpy as np, os
from mathutils import Matrix, Vector, Euler
J = json.load(open(sys.argv[1])); base = os.path.dirname(os.path.abspath(sys.argv[1])); bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = 'CYCLES'; S.cycles.samples = 1; G = J['grid']; N = J['size']
col = bpy.data.images.new('col', N, N); pos = bpy.data.images.new('pos', N, N, float_buffer=True); pos.colorspace_settings.name = 'Non-Color'; nor = bpy.data.images.new('nor', N, N, float_buffer=False); nor.colorspace_settings.name = 'Non-Color'
def only(o):
    for x in bpy.data.objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
def dims(o): V = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); return V
def upright(V):
    """the turn that stands a sculpt on its foot: sculpts lie as their picture was seen, from above and in front. Its tightest box, then the side of it that looks most to where up was"""
    from itertools import product; rng = np.random.default_rng(1); P = V[rng.choice(len(V), min(len(V), 6000), replace=False)]; best = (9e9, None)
    def vol(R): q = P @ R.T; a, b = np.percentile(q, [.5, 99.5], axis=0); return float(np.prod(b - a))
    _, _, E = np.linalg.svd(P - P.mean(0), full_matrices=False); R = E if np.linalg.det(E) > 0 else E * [[1], [1], [-1]]; best = (vol(R), R)
    for a, b in product(range(0, 90, 10), range(0, 90, 15)): Q = np.array(Euler((math.radians(a), math.radians(b), 0)).to_matrix()) @ R; v = vol(Q); best = min(best, (v, Q), key=lambda x: x[0])
    for step in (8, 4, 2, 1, .5):
        for _ in range(12):
            tries = [(vol(Q), Q) for ax in 'XYZ' for s in (-step, step) for Q in [np.array(Matrix.Rotation(math.radians(s), 3, ax)) @ best[1]]]; b = min(tries, key=lambda x: x[0])
            if b[0] >= best[0]: break
            best = b
    R = best[1]; seen = np.array([0, -math.sin(math.radians(38)), math.cos(math.radians(38))]); d = R @ seen; k = int(np.argmax(abs(d))); up = R[k] * np.sign(d[k]); rest = [R[i] for i in range(3) if i != k]; ext = [np.ptp(P @ r) for r in rest]; x = rest[int(np.argmax(ext))]; y = np.cross(up, x); print('  up leans', round(float(up @ seen), 2), 'box', round(best[0], 3)); return np.array([x, y, up])
def thin(o, n):
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, n / len(o.data.polygons)); only(o); bpy.ops.object.modifier_apply(modifier='d')
keep = []
for k, it in enumerate(J['items']):
    was = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(base, it['file'])); new = [o for o in bpy.data.objects if o not in was]; hi = [o for o in new if o.type == 'MESH'][0]; hi.data.transform(hi.matrix_world); hi.parent = None; hi.matrix_world = Matrix(); [bpy.data.objects.remove(o) for o in new if o != hi]
    if it.get('stand'): hi.data.transform(Matrix(upright(dims(hi)).tolist()).to_4x4())
    hi.data.transform(Euler([math.radians(a) for a in it.get('turn', [0, 0, 0])]).to_matrix().to_4x4())
    for p, n in it.get('cut', []):  # keep the side the normal points away from; in shares of the box
        V = dims(hi); lo, h = V.min(0), V.max(0); bm = bmesh.new(); bm.from_mesh(hi.data); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector(lo + (h - lo) * np.array(p)), plane_no=Vector(n), clear_outer=True); bm.to_mesh(hi.data); bm.free()
    V = dims(hi); lo, h = np.percentile(V, .02, axis=0), np.percentile(V, 99.98, axis=0); L, high, W = it['size']; s = np.array([L, W, high / (1 - it.get('flat', 0))]) / (h - lo) if not it.get('even') else np.full(3, L / (h - lo)[0]); print(it['name'], 'sculpt', (h - lo).round(3), 'stretch', (s / s.mean()).round(2), flush=True)
    hi.data.transform(Matrix.Diagonal((*s, 1)) @ Matrix.Translation(-Vector(((lo[0] + h[0]) / 2, (lo[1] + h[1]) / 2, lo[2] + it.get('flat', 0) * (h[2] - lo[2])))))
    hi.data.update()
    if 'hang' in it: d, sh = it['hang']; V = dims(hi); V[:, 1] = V[:, 1] * d - sh * (V[:, 2].max() - V[:, 2]); hi.data.vertices.foreach_set('co', V.ravel()); hi.data.update()  # so much of its depth; its back falls straight
    if it.get('patch'):  # tears in the back of a sculpt: a piece of cloth set in, following the cloth round it
        V = dims(hi); st = max(it['size']) / 150; cell = {}
        for q in V:
            k = (round(q[0] / st), round(q[2] / st)); cell[k] = max(cell.get(k, -9), q[1])
        K = np.array(list(cell)); Y = np.array(list(cell.values())); vs, fs = [], []
        for x0, x1, z0, z1 in it['patch']:
            i0, i1, j0, j1 = (round(v / st) for v in (x0, x1, z0, z1)); near = (K[:, 0] > i0 - 7) & (K[:, 0] < i1 + 7) & (K[:, 1] > j0 - 7) & (K[:, 1] < j1 + 7); k, y = K[near], Y[near]; A = np.c_[np.ones(len(k)), k, k[:, 0] ** 2, k[:, 1] ** 2, k[:, 0] * k[:, 1]].astype(float); w = np.ones(len(k))
            for _ in range(12): c = np.linalg.lstsq(A * w[:, None], y * w, rcond=None)[0]; e = y - A @ c; w = np.where(e < -.006, .02, 1.0)  # what lies deeper is the tear, not the cloth
            print('  patch', len(k), 'deeper', int((w < .5).sum()), 'off', round(float(np.std(e[w > .5])), 4)); o = len(vs); nx, nz = i1 - i0 + 1, j1 - j0 + 1
            for j in range(j0, j1 + 1):
                for i in range(i0, i1 + 1): vs.append((i * st, float(np.dot(c, [1, i, j, i * i, j * j, i * j])) - .002, j * st))
            fs += [(o + j * nx + i, o + j * nx + i + 1, o + (j + 1) * nx + i + 1, o + (j + 1) * nx + i) for j in range(nz - 1) for i in range(nx - 1)]
        me = bpy.data.meshes.new('p'); me.from_pydata(vs, [], fs); pt = bpy.data.objects.new('p', me); S.collection.objects.link(pt)
    else: pt = None
    # loose crumbs of the sculpt go; welded so that thinning does not open seams
    lowo = hi.copy(); lowo.data = hi.data.copy(); lowo.name = it['name'] + '_near'; S.collection.objects.link(lowo); lowo.data.materials.clear()
    if pt: only(lowo); pt.select_set(True); bpy.ops.object.join()
    if it.get('shell'): r = lowo.modifiers.new('s', 'SOLIDIFY'); r.thickness = max(it['size']) / it['voxel'] * 2.5; r.offset = 0; only(lowo); bpy.ops.object.modifier_apply(modifier='s')
    if it.get('voxel'): r = lowo.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.use_smooth_shade = True; r.voxel_size = max(it['size']) / it['voxel']; only(lowo); bpy.ops.object.modifier_apply(modifier='r')  # one closed skin, however the sculpt was pieced together
    bm = bmesh.new(); bm.from_mesh(lowo.data); (None if it.get('voxel') else bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=max(it['size']) * 2e-4)); seen = set(); parts = []
    for v in bm.verts:
        if v in seen: continue
        st = [v]; seen.add(v); part = []
        while st:
            a = st.pop(); part.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b not in seen: seen.add(b); st.append(b)
        parts.append(part)
    big = max(map(len, parts)); print('  pieces', sorted(map(len, parts))[-4:])
    if it.get('voxel'): parts.sort(key=lambda p: -max(max(v.co[k] for v in p) - min(v.co[k] for v in p) for k in range(3))); bmesh.ops.delete(bm, geom=[v for p in parts[1:] for v in p], context='VERTS'); parts = parts[:1]  # the outermost only
    bmesh.ops.delete(bm, geom=[v for p in parts if len(p) < big * .3 and not it.get('voxel') for v in p], context='VERTS'); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(lowo.data); bm.free(); thin(lowo, it['near'])
    for o in (hi, lowo):  # it was baked lying on something
        if 'flat' in it: V = dims(o); V[:, 2] = np.maximum(V[:, 2], 0); o.data.vertices.foreach_set('co', V.ravel()); o.data.update()
    for u in list(lowo.data.uv_layers): lowo.data.uv_layers.remove(u)
    lowo.data.uv_layers.new(name='UVMap'); only(lowo); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(it.get('angle', 66)), island_margin=.012); bpy.ops.object.mode_set(mode='OBJECT'); bpy.ops.object.shade_smooth()
    U = np.empty(len(lowo.data.loops) * 2); lowo.data.uv_layers[0].data.foreach_get('uv', U); U = U.reshape(-1, 2); U -= U.min(0); U /= U.max(); cx, cy, cw = it.get('cell', [k % G / G, k // G / G, 1 / G]); U = (U * .985 + .0075) * cw + [cx, cy]; lowo.data.uv_layers[0].data.foreach_set('uv', U.ravel())
    # colour as plain light, so that nothing of the picture's own lamp but its shade is added twice
    m = hi.data.materials[0]; nt = m.node_tree; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); src = bs.inputs['Base Color'].links[0].from_socket; em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(src, em.inputs[0]); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); 
    bm_ = bpy.data.materials.new('b'); bm_.use_nodes = True; t = bm_.node_tree.nodes.new('ShaderNodeTexImage'); lowo.data.materials.append(bm_); bm_.node_tree.nodes.active = t
    r = S.render.bake; r.use_selected_to_active = True; r.use_clear = False; r.margin = 12; r.cage_extrusion = max(it['size']) * it.get('reach', .05); r.max_ray_distance = 0
    for x in bpy.data.objects: x.select_set(False)
    hi.select_set(True); lowo.select_set(True); bpy.context.view_layer.objects.active = lowo
    t.image = nor; bpy.ops.object.bake(type='NORMAL', use_clear=False, normal_space='TANGENT'); nt.links.new(em.outputs[0], out.inputs[0]); t.image = col; bpy.ops.object.bake(type='EMIT', use_clear=False)
    r.use_selected_to_active = False; t.image = pos; bpy.ops.object.bake(type='POSITION', use_clear=False); np.save(f"{base}/{J['out']}_pos.npy", np.array(pos.pixels[:], np.float32).reshape(N, N, 4)[::-1, :, :3])
    kinds = [lowo]
    for n in ('mid', 'far'):
        if n not in it: continue
        f = lowo.copy(); f.data = lowo.data.copy(); f.name = it['name'] + '_' + n; S.collection.objects.link(f); thin(f, it[n]); f.data.materials.clear(); kinds.append(f)
    lowo.data.materials.clear(); bpy.data.objects.remove(hi); keep += kinds; print(it['name'], [len(k.data.polygons) for k in kinds], flush=True)
for n, i in (('col', col), ('nor', nor)): i.filepath_raw = f"{base}/{J['out']}_{n}.png"; i.file_format = 'PNG'; i.save()
for o in keep: o.data.name = o.name
for o in bpy.data.objects: o.select_set(o in keep)
bpy.ops.export_scene.gltf(filepath=f"{base}/{J['out']}.glb", use_selection=True, export_materials='NONE', export_yup=True, export_tangents=False)
