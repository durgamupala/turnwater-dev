"""Film tree: the game's own LOD0 tree, but with `mult` times the leaf sprays (smaller, scattered) and leaves that pass
light (translucent BSDF), which a phone could never draw. Leaves/bark: the scatter pipeline's CC0 (Poly Haven) sources."""
import bpy, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def build(src, name, mult=5, seed=2, size=0.62, spread=0.5, green=(1, 1, 1)):
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; bpy.ops.import_scene.gltf(filepath=src)
    par = bpy.data.objects[name]; ob = next(o for o in par.children if o.type == 'MESH') if par.type != 'MESH' else par
    base = np.array(par.matrix_world.translation)
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o != ob]: bpy.data.objects.remove(o)
    me = ob.data; M = np.array(ob.matrix_world); n = len(me.vertices); v = np.zeros(n * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3).astype(float) @ M[:3, :3].T + M[:3, 3]
    # variants stand side by side in the file: the trunk foot goes to the origin
    me.calc_loop_triangles(); nt = len(me.loop_triangles); T = np.zeros(nt * 3, np.int32); me.loop_triangles.foreach_get('vertices', T); T = T.reshape(-1, 3); TL = np.zeros(nt * 3, np.int32); me.loop_triangles.foreach_get('loops', TL); TL = TL.reshape(-1, 3)
    mi = np.zeros(nt, np.int32); me.loop_triangles.foreach_get('material_index', mi); uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    li = next(i for i, m in enumerate(me.materials) if 'leaves' in m.name)
    bark = T[mi != li]; bz = v[np.unique(bark)]; foot = bz[bz[:, 2] < bz[:, 2].min() + 0.4].mean(0); foot[2] = 0; v -= foot
    lt = T[mi == li]; ltl = TL[mi == li]
    g = coo_matrix((np.ones(len(lt) * 2), (np.r_[lt[:, 0], lt[:, 1]], np.r_[lt[:, 1], lt[:, 2]])), shape=(n, n)); _, lab = connected_components(g, directed=False)
    comp = lab[lt[:, 0]]; _, comp = np.unique(comp, return_inverse=True); nc = comp.max() + 1
    P = v[lt]; cen = np.stack([np.bincount(comp, P[:, :, k].mean(1)) for k in range(3)], 1) / np.bincount(comp)[:, None]
    rng = np.random.default_rng(seed); allP, allU = [P * 1.0 if mult == 1 else (P - cen[comp][:, None]) * 0.85 + cen[comp][:, None]], [uv[ltl]]
    for c in range(1, mult):
        q = rng.normal(size=(nc, 4)); q[:, :3] *= 0.8; q[:, 3] = 1; q /= np.linalg.norm(q, axis=1, keepdims=True); x, y, z, w = q.T
        R = np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], 1).reshape(-1, 3, 3)
        off = rng.normal(0, spread, (nc, 3)); s = size * rng.uniform(0.7, 1.2, nc)
        allP.append(np.einsum('tij,tkj->tki', R[comp], P - cen[comp][:, None]) * s[comp][:, None, None] + (cen + off)[comp][:, None]); allU.append(uv[ltl])
    P = np.concatenate(allP); U = np.concatenate(allU); nl = len(P)
    lm = bpy.data.meshes.new('leaves'); lm.vertices.add(nl * 3); lm.vertices.foreach_set('co', P.astype(np.float32).ravel()); lm.loops.add(nl * 3); lm.loops.foreach_set('vertex_index', np.arange(nl * 3, dtype=np.int32)); lm.polygons.add(nl); lm.polygons.foreach_set('loop_start', np.arange(0, nl * 3, 3, dtype=np.int32)); lm.update()
    lm.uv_layers.new(name='uv').data.foreach_set('uv', U.astype(np.float32).ravel()); lo = bpy.data.objects.new('leaves', lm); S.collection.objects.link(lo)
    hue = lm.attributes.new('hv', 'FLOAT', 'FACE'); hue.data.foreach_set('value', np.concatenate([rng.lognormal(0, 0.18, nc)[comp] for _ in range(mult)]).astype(np.float32))
    img = next(q.image for q in me.materials[li].node_tree.nodes if q.type == 'TEX_IMAGE')
    m = bpy.data.materials.new('leaf'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N = lambda k: t.nodes.new(k); L = t.links.new
    tx = N('ShaderNodeTexImage'); tx.image = img; at = N('ShaderNodeAttribute'); at.attribute_name = 'hv'; mu = N('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1; L(tx.outputs[0], mu.inputs[6]); L(at.outputs['Fac'], mu.inputs[7])
    gr = N('ShaderNodeMix'); gr.data_type = 'RGBA'; gr.blend_type = 'MULTIPLY'; gr.inputs[0].default_value = 1; gr.inputs[7].default_value = (*green, 1); L(mu.outputs[2], gr.inputs[6])
    b = N('ShaderNodeBsdfPrincipled'); b.inputs['Roughness'].default_value = 0.5; b.inputs['Specular IOR Level'].default_value = 0.35; L(gr.outputs[2], b.inputs['Base Color'])
    tl = N('ShaderNodeBsdfTranslucent'); yl = N('ShaderNodeMix'); yl.data_type = 'RGBA'; yl.blend_type = 'MULTIPLY'; yl.inputs[0].default_value = 1; yl.inputs[7].default_value = (1.25, 1.35, 0.55, 1); L(gr.outputs[2], yl.inputs[6]); L(yl.outputs[2], tl.inputs[0])
    mx = N('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.45; L(b.outputs[0], mx.inputs[1]); L(tl.outputs[0], mx.inputs[2]); tr = N('ShaderNodeBsdfTransparent'); al = N('ShaderNodeMixShader')
    cut = N('ShaderNodeMath'); cut.operation = 'GREATER_THAN'; cut.inputs[1].default_value = 0.45; L(tx.outputs['Alpha'], cut.inputs[0]); L(cut.outputs[0], al.inputs[0]); L(tr.outputs[0], al.inputs[1]); L(mx.outputs[0], al.inputs[2]); o = N('ShaderNodeOutputMaterial'); L(al.outputs[0], o.inputs[0]); lm.materials.append(m)
    # bark: keep the mesh, drop its leaf faces, foot to origin
    import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == li], context='FACES'); bm.to_mesh(me); bm.free()
    mw = ob.matrix_world.copy(); ob.parent = None; mw.translation[0] -= foot[0]; mw.translation[1] -= foot[1]; ob.matrix_world = mw
    zmax = max(P[:, :, 2].max(), 0); rad = np.percentile(np.linalg.norm(P[:, :, :2], axis=2), 99.8); print(name, 'cards', nc, 'leaf tris', nl, 'h', zmax, 'r', rad)
    return S, float(zmax), float(rad)
