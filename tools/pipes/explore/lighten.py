"""Step 1 of 3 for the phone: light copies of everything loose, and one shared picture for them.

  python lighten.py IN.blend OUTDIR [factor] [px]
Writes OUTDIR/low.blend (the same building, things replaced by light copies with the uv layer 'atlas') and
OUTDIR/thing_{col,nor,rough}.png. Shapes are baked from the full models, so cuts and folds stay visible.
"""
import json, math, os, sys, time
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector

src, out = sys.argv[1:3]; factor = float(sys.argv[3]) if len(sys.argv) > 3 else .66; px = int(sys.argv[4]) if len(sys.argv) > 4 else 4096
os.makedirs(out, exist_ok=True); bpy.ops.wm.open_mainfile(filepath=src); sc = bpy.context.scene; t0 = time.time(); say = lambda *a: print('LIGHTEN', round(time.time() - t0), *a, flush=True)
PROXY = {'wicker_basket_01'}   # woven things: a plain tray that carries the weave as a picture


def tray(me):
    P = np.array([v.co[:] for v in me.vertices]); lo, hi = P.min(0), P.max(0); H = hi[2] - lo[2]; b = P[P[:, 2] < lo[2] + .15 * H]; t = P[P[:, 2] > hi[2] - .15 * H]; V = []; F = []; T = .010
    for q, z, d in ((b, lo[2], 0), (t, hi[2], 0), (t, hi[2], T), (b, lo[2] + .012, T)): x0, y0 = q.min(0)[:2] + d; x1, y1 = q.max(0)[:2] - d; V += [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    for k in (0, 4, 8): F += [(k + i, k + (i + 1) % 4, k + 4 + (i + 1) % 4, k + 4 + i) for i in range(4)]
    F += [(3, 2, 1, 0), (12, 13, 14, 15)]; o = bpy.data.meshes.new('tray'); o.from_pydata(V, [], [t for f in F for t in ((f[0], f[1], f[2]), (f[0], f[2], f[3]))]); return o


def coarse(me, nu, cols, *rows):
    """an even light copy of a lathe-like grid; every point is the mean of the ones it stands for, the last row closes to a point"""
    P = np.array([v.co[:] for v in me.vertices]).reshape(-1, nu, 3); s = nu // cols; V = []; F = []
    for a, r in enumerate(rows[:-1]):
        w = P[max(0, r - 1):r + 2] if a else P[r:r + 1]
        for c in range(cols): V.append(np.concatenate([w[:, (c * s + d) % nu] for d in range(-(s // 2), s // 2 + 1)]).mean(0))
        if a: b = (a - 1) * cols; F += [t for c in range(cols) for d in [(c + 1) % cols] for t in ((b + c, b + d, b + cols + d), (b + c, b + cols + d, b + cols + c))]
    for a, r in enumerate(rows[:-1]):          # cuts in a crust are the picture's business: a calm crown has no spikes
        if a and r > rows[-1] * .66: z = np.mean([V[a * cols + c][2] for c in range(cols)]); [V[a * cols + c].__setitem__(2, V[a * cols + c][2] * .4 + z * .6) for c in range(cols)]
    b = (len(rows) - 2) * cols; V.append(P[rows[-1]].mean(0)); F += [(b + c, b + (c + 1) % cols, len(V) - 1) for c in range(cols)]
    # the mean pulls a round shape inward: push it back out to its old size
    V = np.array(V); lo, hi = V.min(0), V.max(0); L, H = P.reshape(-1, 3).min(0), P.reshape(-1, 3).max(0); V = (V - (lo + hi) / 2) * [(H[0] - L[0]) / (hi[0] - lo[0]), (H[1] - L[1]) / (hi[1] - lo[1]), 1] + (lo + hi) / 2
    o = bpy.data.meshes.new('grid'); o.from_pydata(V.tolist(), [], F)
    # flattened like a peeled cap, in one piece: no seams in the picture or in the baked light
    W = V[:-1].reshape(-1, cols, 3); d = np.linalg.norm(np.diff(np.concatenate([W, np.repeat(V[-1:][None], cols, 1)]), axis=0), axis=2)[::-1].cumsum(0)[::-1]; q = W[..., :2] - V[-1, :2]; q = q / np.maximum(1e-6, np.linalg.norm(q, axis=2, keepdims=True)) * d[..., None]; U = np.concatenate([q.reshape(-1, 2), [[0, 0]]])
    u = o.uv_layers.new(name='dome'); u.data.foreach_set('uv', U[np.array(F).ravel()].ravel()); return o


SEE = ('glass', 'flame', 'water', 'flour_dust')          # see-through parts do not go into the shared picture
if len(sys.argv) > 5: pass
SPARE = json.loads(os.environ.get('SPARE', '{}'))          # {"upper": .6}: rooms few people see get simpler things
things = [o for o in sc.objects if o.type == 'MESH' and 'tw_group' in o]; src_m = {}
for o in things:
    if o.data.materials and o.data.materials[0].name == 'flour_dust': continue
    q = src_m.setdefault(o.data.name, dict(me=o.data, tris=0, scale=0)); q['tris'] = max(q['tris'], o.get('tw_tris', 500) * SPARE.get(o['tw_group'], 1)); q['scale'] = max(q['scale'], max(o.matrix_world.to_scale()))
names = sorted(src_m); lows = []; sc.collection.children  # noqa
work = bpy.data.collections.new('work'); sc.collection.children.link(work); G = 6.0; hi_objs = []; domes = {}
for i, n in enumerate(names):
    q = src_m[n]; bm = bmesh.new(); bm.from_mesh(q['me']); bad = [j for j, m in enumerate(q['me'].materials) if m and any(s in m.name for s in SEE)]
    if bad: bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in bad], context='FACES')
    hi = bpy.data.meshes.new(n + '_hi'); bm.to_mesh(hi); [hi.materials.append(m) for m in q['me'].materials]; at = Vector((i % 10 * G, i // 10 * G, 100))
    h = bpy.data.objects.new(n + '_hi', hi); h.location = at; work.objects.link(h); hi_objs.append(h)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5); bmesh.ops.triangulate(bm, faces=bm.faces); have = len(bm.faces); lo = bpy.data.meshes.new(n + '_lo'); bm.to_mesh(lo); bm.free(); lo = tray(lo) if n in PROXY else lo
    made = 'grid' in q['me']                    # shapes we made as a grid of rows: take every n-th row and column, no thinning
    if made: lo = coarse(q['me'], *q['me']['grid'])
    if n + '__low' in bpy.data.meshes: lo = bpy.data.meshes[n + '__low'].copy(); made = True
    if made: have = 0
    l = bpy.data.objects.new(n + '_lo', lo); l.location = at; work.objects.link(l); want = max(12, q['tris'] * factor)
    if have > want and n not in PROXY: d = l.modifiers.new('d', 'DECIMATE'); d.ratio = want / have; d.use_collapse_triangulate = True
    bpy.context.view_layer.update(); lo2 = bpy.data.meshes.new_from_object(l.evaluated_get(bpy.context.evaluated_depsgraph_get())); l.modifiers.clear(); l.data = lo2; lo2.name = n + '_lo'; lo2.materials.clear()
    dome = np.zeros(len(lo2.loops) * 2)
    if 'dome' in lo2.uv_layers: lo2.uv_layers['dome'].data.foreach_get('uv', dome); domes[i] = dome.reshape(-1, 2)
    for u in list(lo2.uv_layers): lo2.uv_layers.remove(u)
    for a in [a.name for a in lo2.color_attributes]: lo2.color_attributes.remove(lo2.color_attributes[a])
    lo2.polygons.foreach_set('use_smooth', [True] * len(lo2.polygons)); None if i in domes else lo2.set_sharp_from_angle(angle=math.radians(48)); lows.append(l)
say(len(names), 'kinds', sum(len(l.data.polygons) for l in lows), 'triangles', 'as placed', sum(len(bpy.data.objects[o.data.name + '_lo'].data.polygons) for o in things if o.data.name in src_m))
# one joined copy: unwrap, give small close things more room, pack, bake everything at once
V = []; F = []; S = []; k = 0
for i, l in enumerate(lows): V += [v.co + l.location for v in l.data.vertices]; F += [tuple(k + a for a in p.vertices) for p in l.data.polygons]; S += [i] * len(l.data.polygons); k = len(V)
me = bpy.data.meshes.new('all'); me.from_pydata(V, [], F); a = me.attributes.new('src', 'INT', 'FACE'); a.data.foreach_set('value', S); J = bpy.data.objects.new('all', me); work.objects.link(J)
sharp = np.concatenate([(lambda z: (l.data.attributes['sharp_edge'].data.foreach_get('value', z), z)[1])(np.zeros(len(l.data.edges), bool)) if 'sharp_edge' in l.data.attributes else np.zeros(len(l.data.edges), bool) for l in lows])
ek = {}; b = 0; n = 0
for l in lows:
    for e in l.data.edges: ek[tuple(sorted((e.vertices[0] + b, e.vertices[1] + b)))] = sharp[n]; n += 1
    b += len(l.data.vertices)
se = me.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE'); se.data.foreach_set('value', [bool(ek.get(tuple(sorted(e.vertices)), False)) for e in me.edges]); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
bpy.ops.object.select_all(action='DESELECT'); J.select_set(True); bpy.context.view_layer.objects.active = J; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0, area_weight=0, correct_aspect=True, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT'); say('unwrapped')
uv = np.zeros(len(me.loops) * 2); me.uv_layers[0].name = 'atlas'; me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); ls = np.repeat(np.array(S), 3)
for i, d in domes.items(): uv[ls == i] = d
me.uv_layers[0].data.foreach_set('uv', uv.ravel()); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT'); me.uv_layers[0].data.foreach_get('uv', uv.reshape(-1)); uv = uv.reshape(-1, 2)
for i, l in enumerate(lows): d = max(l.dimensions) * src_m[names[i]]['scale']; uv[ls == i] *= max(.62, min(2.4, (.62 / d) ** .55)) * src_m[names[i]]['scale']
me.uv_layers[0].data.foreach_set('uv', uv.ravel()); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=2.2 / px, shape_method='CONCAVE' if len(F) < 9000 else 'AABB'); bpy.ops.object.mode_set(mode='OBJECT')
me.uv_layers[0].data.foreach_get('uv', uv.reshape(-1)); uv = uv.reshape(-1, 2); P = uv.reshape(-1, 3, 2); ar = np.abs(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])).sum() / 2; say('packed, filled', round(float(ar), 3))
METAL = bool(os.environ.get('METAL'))            # METAL=1 bakes a fourth picture that says where bare metal is
if sys.argv[5:] == ['metal']:
    for m in {m for h in hi_objs for m in h.data.materials if m}:
        b = m.node_tree.nodes.get('Principled BSDF'); e = m.node_tree.nodes.new('ShaderNodeEmission'); s = b.inputs['Metallic']; v = s.default_value; e.inputs[0].default_value = (v, v, v, 1)
        if s.is_linked: m.node_tree.links.new(s.links[0].from_socket, e.inputs[0])
        m.node_tree.links.new(e.outputs[0], next(n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0])
for m in {m for h in hi_objs for m in h.data.materials if m}:   # metal shows black in a colour bake: bake it as plain, and remember it
    b = m.node_tree.nodes.get('Principled BSDF')
    if b and not b.inputs['Metallic'].is_linked: b.inputs['Metallic'].default_value = 0
    elif b: [m.node_tree.links.remove(x) for x in b.inputs['Metallic'].links]; b.inputs['Metallic'].default_value = 0
    if b and b.inputs['Alpha'].is_linked: [m.node_tree.links.remove(x) for x in b.inputs['Alpha'].links]; b.inputs['Alpha'].default_value = 1
    if b: b.inputs['Transmission Weight'].default_value = 0
mt = bpy.data.materials.new('thing'); mt.use_nodes = True; me.materials.append(mt); node = mt.node_tree.nodes.new('ShaderNodeTexImage'); mt.node_tree.nodes.active = node
sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = 2; c.use_denoising = False; bk = sc.render.bake; bk.use_selected_to_active = True; bk.cage_extrusion = .012; bk.max_ray_distance = .045; bk.margin = 6; bk.margin_type = 'EXTEND'
for o in sc.objects:
    if o.name not in work.objects: o.hide_render = True
for l in lows: l.hide_render = True
bpy.ops.object.select_all(action='DESELECT'); [h.select_set(True) for h in hi_objs]; J.select_set(True); bpy.context.view_layer.objects.active = J
if len(sys.argv) <= 5:
    import subprocess
    bpy.ops.wm.save_as_mainfile(filepath=f'{out}/prep.blend', copy=True); say('baking three pictures side by side')
    ps = [subprocess.Popen([sys.executable, os.path.abspath(__file__), src, out, str(factor), str(px), k]) for k in ('col', 'nor', 'rough') + ('metal',) * METAL]; assert not any(p.wait() for p in ps), 'a bake failed'
for key, typ, size in (('col', 'DIFFUSE', px), ('nor', 'NORMAL', px // 2), ('rough', 'ROUGHNESS', px // 2)) + (('metal', 'EMIT', px // 2),) * METAL:
    if len(sys.argv) <= 5: im = bpy.data.images.load(f'{out}/thing_{key}.png'); im.name = 'thing_' + key; im.colorspace_settings.name = 'sRGB' if key == 'col' else 'Non-Color'; continue
    if key != sys.argv[5]: continue
    im = bpy.data.images.new('thing_' + key, size, size, alpha=False); im.colorspace_settings.name = 'sRGB' if key == 'col' else 'Non-Color'; im.generated_color = (.5, .5, 1, 1) if key == 'nor' else (0, 0, 0, 1) if key == 'metal' else (.4, .3, .2, 1); node.image = im
    bpy.ops.object.bake(type=typ, pass_filter={'COLOR'} if key == 'col' else set(), use_clear=False); im.filepath_raw = f'{out}/thing_{key}.png'; im.file_format = 'PNG'; im.save(); say('baked', key)
if len(sys.argv) > 5: sys.stdout.flush(); os._exit(0)
# hand the light copies back to the building
k = 0; low_of = {}
for i, l in enumerate(lows):
    m = l.data; n = len(m.polygons); lay = m.uv_layers.new(name='atlas'); lay.data.foreach_set('uv', uv[k:k + n * 3].ravel()); k += n * 3; m.materials.append(mt)
    if i in domes: m.uv_layers.new(name='dome').data.foreach_set('uv', domes[i].ravel())
    low_of[names[i]] = m
for o in things:
    if o.data.name in low_of: o.data = low_of[o.data.name]
for o in [*hi_objs, *lows, J]: bpy.data.objects.remove(o)
for o in sc.objects: o.hide_render = False
nt = mt.node_tree; nt.nodes.clear(); ou = nt.nodes.new('ShaderNodeOutputMaterial'); p = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(p.outputs[0], ou.inputs[0]); u = nt.nodes.new('ShaderNodeUVMap'); u.uv_map = 'atlas'
for key in ('col', 'nor', 'rough'):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images['thing_' + key]; nt.links.new(u.outputs[0], t.inputs[0])
    if key == 'nor': n = nt.nodes.new('ShaderNodeNormalMap'); n.uv_map = 'atlas'; nt.links.new(t.outputs[0], n.inputs[1]); nt.links.new(n.outputs[0], p.inputs['Normal'])
    else: nt.links.new(t.outputs[0], p.inputs['Base Color' if key == 'col' else 'Roughness'])
bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=f'{out}/low.blend'); say('done')
