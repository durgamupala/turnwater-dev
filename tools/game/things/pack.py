"""Sculpts made light for a phone: <blender python> pack.py job.json
job: {"out": "breads", "size": 2048, "grid": 2|3, "items": [{"name", "file", "turn": [x,y,z] degrees after standing it up, "size": [long, high, wide] metres, "near", "mid", "far": triangles, "cut": [[place in shares of the box, direction that goes]], "even": true = not stretched }]}
Each thing: turned upright, given its real size, two versions with new uv in its own cell of one shared picture; colour and relief baked from the sculpt.
out.glb (meshes name_near, name_mid, name_far; middle of the foot at 0; long side along x), out_col.png, out_nor.png"""
import bpy, bmesh, sys, json, math, numpy as np, os
from mathutils import Matrix, Vector, Euler
J = json.load(open(sys.argv[1])); base = os.path.dirname(os.path.abspath(sys.argv[1])); bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = 'CYCLES'; S.cycles.samples = 1; G = J['grid']; N = J['size']
col = bpy.data.images.new('col', N, N); nor = bpy.data.images.new('nor', N, N, float_buffer=False); nor.colorspace_settings.name = 'Non-Color'
def only(o):
    for x in bpy.data.objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
def dims(o): V = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); return V
def thin(o, n):
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, n / len(o.data.polygons)); only(o); bpy.ops.object.modifier_apply(modifier='d')
keep = []
for k, it in enumerate(J['items']):
    was = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(base, it['file'])); new = [o for o in bpy.data.objects if o not in was]; hi = [o for o in new if o.type == 'MESH'][0]; hi.data.transform(hi.matrix_world); hi.parent = None; hi.matrix_world = Matrix(); [bpy.data.objects.remove(o) for o in new if o != hi]
    hi.data.transform(Euler([math.radians(a) for a in it.get('turn', [0, 0, 0])]).to_matrix().to_4x4())
    for p, n in it.get('cut', []):  # keep the side the normal points away from; in shares of the box
        V = dims(hi); lo, h = V.min(0), V.max(0); bm = bmesh.new(); bm.from_mesh(hi.data); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector(lo + (h - lo) * np.array(p)), plane_no=Vector(n), clear_outer=True); bm.to_mesh(hi.data); bm.free()
    V = dims(hi); lo, h = np.percentile(V, .02, axis=0), np.percentile(V, 99.98, axis=0); L, high, W = it['size']; s = np.array([L, W, high]) / (h - lo) if not it.get('even') else np.full(3, L / (h - lo)[0]); print(it['name'], 'sculpt', (h - lo).round(3), 'stretch', (s / s.mean()).round(2), flush=True)
    hi.data.transform(Matrix.Diagonal((*s, 1)) @ Matrix.Translation(-Vector(((lo[0] + h[0]) / 2, (lo[1] + h[1]) / 2, lo[2])))); hi.data.update()
    # loose crumbs of the sculpt go; welded so that thinning does not open seams
    lowo = hi.copy(); lowo.data = hi.data.copy(); lowo.name = it['name'] + '_near'; S.collection.objects.link(lowo); lowo.data.materials.clear(); bm = bmesh.new(); bm.from_mesh(lowo.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=max(it['size']) * 2e-4); seen = set(); parts = []
    for v in bm.verts:
        if v in seen: continue
        st = [v]; seen.add(v); part = []
        while st:
            a = st.pop(); part.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b not in seen: seen.add(b); st.append(b)
        parts.append(part)
    big = max(map(len, parts)); bmesh.ops.delete(bm, geom=[v for p in parts if len(p) < big * .02 for v in p], context='VERTS'); bm.to_mesh(lowo.data); bm.free(); thin(lowo, it['near'])
    for u in list(lowo.data.uv_layers): lowo.data.uv_layers.remove(u)
    lowo.data.uv_layers.new(name='UVMap'); only(lowo); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(it.get('angle', 66)), island_margin=.012); bpy.ops.object.mode_set(mode='OBJECT'); bpy.ops.object.shade_smooth()
    U = np.empty(len(lowo.data.loops) * 2); lowo.data.uv_layers[0].data.foreach_get('uv', U); U = U.reshape(-1, 2); U -= U.min(0); U /= U.max(); cx, cy = k % G, k // G; U = (U * .985 + .0075 + [cx, cy]) / G; lowo.data.uv_layers[0].data.foreach_set('uv', U.ravel())
    # colour as plain light, so that nothing of the picture's own lamp but its shade is added twice
    m = hi.data.materials[0]; nt = m.node_tree; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); src = bs.inputs['Base Color'].links[0].from_socket; em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(src, em.inputs[0]); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); 
    bm_ = bpy.data.materials.new('b'); bm_.use_nodes = True; t = bm_.node_tree.nodes.new('ShaderNodeTexImage'); lowo.data.materials.append(bm_); bm_.node_tree.nodes.active = t
    r = S.render.bake; r.use_selected_to_active = True; r.use_clear = False; r.margin = 12; r.cage_extrusion = max(it['size']) * .03; r.max_ray_distance = max(it['size']) * .06
    for x in bpy.data.objects: x.select_set(False)
    hi.select_set(True); lowo.select_set(True); bpy.context.view_layer.objects.active = lowo
    t.image = nor; bpy.ops.object.bake(type='NORMAL', use_clear=False, normal_space='TANGENT'); nt.links.new(em.outputs[0], out.inputs[0]); t.image = col; bpy.ops.object.bake(type='EMIT', use_clear=False)
    kinds = [lowo]
    for n in ('mid', 'far'):
        if n not in it: continue
        f = lowo.copy(); f.data = lowo.data.copy(); f.name = it['name'] + '_' + n; S.collection.objects.link(f); thin(f, it[n]); f.data.materials.clear(); kinds.append(f)
    lowo.data.materials.clear(); bpy.data.objects.remove(hi); keep += kinds; print(it['name'], [len(k.data.polygons) for k in kinds], flush=True)
for n, i in (('col', col), ('nor', nor)): i.filepath_raw = f"{base}/{J['out']}_{n}.png"; i.file_format = 'PNG'; i.save()
for o in keep: o.data.name = o.name
for o in bpy.data.objects: o.select_set(o in keep)
bpy.ops.export_scene.gltf(filepath=f"{base}/{J['out']}.glb", use_selection=True, export_materials='NONE', export_yup=True, export_tangents=False)
