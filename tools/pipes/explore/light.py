"""Step 2 of 3: sky light, bounced light and lamps, baked per group; the sun itself stays live in the game.

  python light.py low.blend OUTDIR group|all [px] [spp]
Joins each group (ground, upper, outside: shell + things + doors) into one mesh with a second uv layer 'light', bakes its light map,
and saves OUTDIR/lit_<group>.blend and OUTDIR/light_<group>.npy (linear, 1.0 = a white wall in radiance 1).
"""
import json, math, os, subprocess, sys, time
import bpy
import numpy as np
from mathutils import Matrix, Vector

src, out, which = sys.argv[1:4]; px = int(sys.argv[4]) if len(sys.argv) > 4 else 2048; spp = int(sys.argv[5]) if len(sys.argv) > 5 else 96
GROUPS = ('ground', 'upper', 'outside'); os.makedirs(out, exist_ok=True); t0 = time.time()
if which == 'all':
    ps = [subprocess.Popen([sys.executable, os.path.abspath(__file__), src, out, g, str(px), str(spp)]) for g in GROUPS]; sys.exit(any(p.wait() for p in ps))
bpy.ops.wm.open_mainfile(filepath=src); sc = bpy.context.scene; say = lambda *a: print('LIGHT', which, round(time.time() - t0), *a, flush=True)
SUN = Vector((-.777, .314, .545)); SUNC = (6.4, 4.74, 3.07)          # toSun(158, 33) of the street, in Blender axes
home = json.loads(sc.get('tw_movers', '{}'))
def group_of(o):
    if o.name.startswith(('col_', 'glass')) or o.type != 'MESH' or o.name == 'gr': return None
    if 'tw_group' in o: return o['tw_group'] if o.data.materials and o.data.materials[0].name != 'flour_dust' else None
    if o.name.startswith('in_'): return o.name[3:]
    if o.name == 'outside': return 'outside'
    return home.get(o.name, 'upper' if o.matrix_world.translation.z > 3 else 'ground')
sets = {g: [] for g in GROUPS}
for o in list(sc.objects):
    g = group_of(o)
    if g: sets[g].append(o)
    elif o.type == 'MESH': o.hide_render = True
def join(g):
    """one mesh; face attribute `part`: 0 shell, 1 things, 2.. doors (names kept on the object)"""
    parts = []; os_ = []
    for o in sets[g]:
        p = 0 if o.name.startswith(('in_', 'outside')) else 1 if 'tw_group' in o and 'tw_part' not in o else 2 + len(parts)
        if p > 1: parts.append(dict(name=o.name, pivot=list(o.matrix_world.translation), tw=o.get('tw'), thing='tw_group' in o))
        q = bpy.data.objects.new('j', o.data.copy()); q.data.transform(o.matrix_world); q.matrix_world = Matrix(); sc.collection.objects.link(q); os_.append(q); n = len(q.data.polygons)
        a = q.data.attributes.new('part', 'INT', 'FACE'); a.data.foreach_set('value', [p] * n)
        for want in ('UVMap', 'atlas', 'dome'):
            if want not in q.data.uv_layers: q.data.uv_layers.new(name=want)
        if 'tw_group' not in o and 'sharp_edge' not in q.data.attributes: q.data.polygons.foreach_set('use_smooth', [True] * n); q.data.set_sharp_from_angle(angle=.62)
        if o.matrix_world.determinant() < 0: q.data.flip_normals()
    for o in sets[g]: o.hide_render = True
    bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for q in os_]; bpy.context.view_layer.objects.active = os_[0]; bpy.ops.object.join(); j = os_[0]; j.name = 'all_' + g; j['parts'] = json.dumps(parts); return j
if not sets[which]: say('nothing here'); sys.exit(0)
J = {g: join(g) for g in GROUPS if sets[g]}; j = J[which]; me = j.data
bpy.ops.object.select_all(action='DESELECT'); j.select_set(True); bpy.context.view_layer.objects.active = j
me.uv_layers.new(name='light'); me.uv_layers.active = me.uv_layers['light']; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0, area_weight=0); bpy.ops.object.mode_set(mode='OBJECT')
n = len(me.loops); uv = np.zeros(n * 2); dm = np.zeros(n * 2); me.uv_layers['light'].data.foreach_get('uv', uv); me.uv_layers['dome'].data.foreach_get('uv', dm); dm = dm.reshape(-1, 3, 2); uv = uv.reshape(-1, 3, 2); k = np.abs(dm).sum((1, 2)) > 0; uv[k] = dm[k]; me.uv_layers['light'].data.foreach_set('uv', uv.ravel()); me.uv_layers.remove(me.uv_layers['dome'])   # round things lie in one piece
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
# small things get finer light than bare walls: scale by what they are
n = len(me.loops); uv = np.zeros(n * 2); me.uv_layers['light'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); pt = np.zeros(len(me.polygons), int); me.attributes['part'].data.foreach_get('value', pt); uv[np.repeat(pt, 3) == 1] *= 1.35
for i, p in enumerate(json.loads(j['parts'])): uv[np.repeat(pt, 3) == i + 2] *= json.loads(p['tw'] or '{}').get('light', 1)      # far-off walls need little
me.uv_layers['light'].data.foreach_set('uv', uv.ravel())
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=1.6 / px, shape_method='AABB'); bpy.ops.object.mode_set(mode='OBJECT')
me.uv_layers['light'].data.foreach_get('uv', uv.reshape(-1)); co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); vi = np.zeros(n, int); me.loops.foreach_get('vertex_index', vi); tri = co[vi].reshape(-1, 3, 3); A3 = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1).sum() / 2; T = uv.reshape(-1, 3, 2); A2 = np.abs(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])).sum() / 2
say('triangles', len(me.polygons), 'area m2', round(float(A3)), 'filled', round(float(A2), 2), 'pixels a metre', round(float(px * math.sqrt(A2 / A3)), 1))
# ---- the world: the street's own painted sky, its sun, the houses round about, ground
w = sc.world or bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
tc = N('ShaderNodeTexCoord'); sep = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], sep.inputs[0]); mp = N('ShaderNodeMapRange'); mp.inputs[1].default_value = -1; mp.inputs[2].default_value = 1; L(sep.outputs[2], mp.inputs[0]); r = N('ShaderNodeValToRGB'); L(mp.outputs[0], r.inputs[0]); e = r.color_ramp.elements
for x, c in ((.0, (.16, .14, .12)), (.49, (.16, .14, .12)), (.5, (.86, .74, .60)), (.62, (.42, .50, .60)), (1., (.14, .24, .45))): q = e.new(x); q.color = (*c, 1)
e.remove(e[0]); e.remove(e[-1]) if e[-1].position == 1 and tuple(e[-1].color)[:3] == (1, 1, 1) else None
d = N('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; nm = N('ShaderNodeVectorMath'); nm.operation = 'NORMALIZE'; L(tc.outputs['Generated'], nm.inputs[0]); L(nm.outputs[0], d.inputs[0]); d.inputs[1].default_value = SUN; pw = N('ShaderNodeMath'); pw.operation = 'POWER'; mx = N('ShaderNodeMath'); mx.operation = 'MAXIMUM'; mx.inputs[1].default_value = 0; L(d.outputs['Value'], mx.inputs[0]); L(mx.outputs[0], pw.inputs[0]); pw.inputs[1].default_value = 6
g = N('ShaderNodeMix'); g.data_type = 'RGBA'; g.blend_type = 'ADD'; g.inputs[0].default_value = 1; sc_ = N('ShaderNodeMix'); sc_.data_type = 'RGBA'; sc_.inputs[6].default_value = (0, 0, 0, 1); sc_.inputs[7].default_value = (1.1, .7, .35, 1); L(pw.outputs[0], sc_.inputs[0]); L(r.outputs[0], g.inputs[6]); L(sc_.outputs[2], g.inputs[7])
bg = N('ShaderNodeBackground'); L(g.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = 1.0; wo = N('ShaderNodeOutputWorld'); L(bg.outputs[0], wo.inputs[0])
sun = bpy.data.objects.new('SunL', bpy.data.lights.new('SunL', 'SUN')); sc.collection.objects.link(sun); m = max(SUNC); sun.data.energy = m; sun.data.color = [c / m for c in SUNC]; sun.data.angle = .012; sun.rotation_euler = SUN.to_track_quat('Z', 'Y').to_euler()
def block(x0, x1, y0, y1, z0, z1, col):
    b = bpy.data.meshes.new('b'); V = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]; b.from_pydata(V, [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); q = bpy.data.materials.new('b'); q.use_nodes = True; q.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*col, 1); b.materials.append(q); sc.collection.objects.link(bpy.data.objects.new('b', b))
for b in json.loads(sc.get('tw_blocks', '[[-60,60,-60,-2.4,-0.4,-0.12,0.24,0.21,0.18],[-60,60,-2.4,0,-0.4,0,0.30,0.27,0.24],[-60,60,10,60,-0.5,-0.12,0.24,0.21,0.18],[-14,-3.56,0.2,9,0,7.4,0.34,0.27,0.22],[3.56,14,0.2,9,0,6.6,0.36,0.31,0.26],[-12,2,-22,-13.6,0,3.6,0.3,0.24,0.2],[3,20,-23,-13.6,0,9,0.3,0.18,0.14],[-30,30,16,24,0,7,0.32,0.27,0.22]]')): block(*b[:6], b[6:])
lamps = json.loads(sc.get('tw_lamps', '[]'))
for x, y, z, p, rad in lamps: q = bpy.data.objects.new('lamp', bpy.data.lights.new('lamp', 'POINT')); q.location = (x, y, z); q.data.energy = p; q.data.shadow_soft_size = rad; q.data.color = (1, .56, .24); sc.collection.objects.link(q)
# ---- bake: direct light without the sun, then everything that has bounced, sun included
sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = spp; c.use_adaptive_sampling = False; c.max_bounces = 9; c.diffuse_bounces = 8; c.glossy_bounces = 2; c.caustics_reflective = False; c.sample_clamp_indirect = 6; sc.render.bake.margin = 3; sc.render.bake.margin_type = 'ADJACENT_FACES'; sc.render.bake.use_selected_to_active = False
im = bpy.data.images.new('L', px, px, alpha=False, float_buffer=True)
mats = [m for m in me.materials if m]
for m in mats: q = m.node_tree.nodes.new('ShaderNodeTexImage'); q.image = im; u = m.node_tree.nodes.new('ShaderNodeUVMap'); u.uv_map = 'light'; m.node_tree.links.new(u.outputs[0], q.inputs[0]); m.node_tree.nodes.active = q; q.select = True
for m in bpy.data.materials:   # the tiled pictures read the first uv layer by name, whatever is active
    if not m.use_nodes: continue
    for q in m.node_tree.nodes:
        if q.type == 'TEX_IMAGE' and not q.inputs[0].is_linked: u = m.node_tree.nodes.new('ShaderNodeUVMap'); u.uv_map = 'UVMap'; m.node_tree.links.new(u.outputs[0], q.inputs[0])
        if q.type == 'NORMAL_MAP' and not q.uv_map: q.uv_map = 'UVMap'
bpy.ops.object.select_all(action='DESELECT'); j.select_set(True); bpy.context.view_layer.objects.active = j; tot = 0
def fetch(): a = np.zeros(px * px * 4, 'f4'); im.pixels.foreach_get(a); return a.reshape(px, px, 4)[..., :3].copy()
sun.hide_render = True; bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT'}, use_clear=True); tot = fetch(); say('sky and lamps done', tot.mean())
sun.hide_render = False; bpy.ops.object.bake(type='DIFFUSE', pass_filter={'INDIRECT'}, use_clear=True); tot = tot + fetch(); say('bounced light done', tot.mean())
def fill(a):
    """tiny triangles hit no pixel centre and stayed black: give them the light of their neighbours"""
    k = (a.max(2) > 0).astype('f4'); lv = [(a * k[..., None], k)]
    while lv[-1][1].shape[0] > 8:
        c_, w_ = lv[-1]; n_ = c_.shape[0] // 2; w2 = w_.reshape(n_, 2, n_, 2).sum((1, 3)); c2 = c_.reshape(n_, 2, n_, 2, 3).sum((1, 3)); q_ = np.minimum(1, 1 / np.maximum(w2, 1e-6)); lv.append((c2 * q_[..., None], np.minimum(w2, 1)))
    up = lv[-1][0] / np.maximum(lv[-1][1], 1e-6)[..., None]
    for c_, w_ in lv[-2::-1]: up = np.repeat(np.repeat(up, 2, 0), 2, 1); up = np.where(w_[..., None] > 0, c_ / np.maximum(w_, 1e-6)[..., None], up)
    return up
say('pixels without light', float((tot.max(2) <= 0).mean())); tot = fill(tot)
np.save(f'{out}/light_{which}.npy', tot.astype('f2'))
# denoise
im.pixels.foreach_set(np.dstack([tot, np.ones((px, px))]).astype('f4').ravel()); im.update(); im.filepath_raw = f'{out}/l_{which}.exr'; im.file_format = 'OPEN_EXR'; im.save()
bpy.data.scenes.new('dn'); s2 = bpy.data.scenes['dn']; s2.use_nodes = True; T = s2.node_tree; T.nodes.clear(); a = T.nodes.new('CompositorNodeImage'); a.image = bpy.data.images.load(f'{out}/l_{which}.exr'); b = T.nodes.new('CompositorNodeDenoise'); b.use_hdr = True; o = T.nodes.new('CompositorNodeComposite'); T.links.new(a.outputs[0], b.inputs[0]); T.links.new(b.outputs[0], o.inputs[0])
s2.render.resolution_x = s2.render.resolution_y = px; s2.render.image_settings.file_format = 'OPEN_EXR'; s2.render.image_settings.color_depth = '32'; s2.render.filepath = f'{out}/ld_{which}.exr'; s2.camera = bpy.data.objects.new('kk', bpy.data.cameras.new('kk')); bpy.ops.render.render(write_still=True, scene='dn'); say('denoised')
for g2 in J:
    if g2 != which: bpy.data.objects.remove(J[g2])
bpy.data.scenes.remove(s2); bpy.ops.wm.save_as_mainfile(filepath=f'{out}/lit_{which}.blend'); say('done')
