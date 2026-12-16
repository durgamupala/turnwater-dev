# Scanned garment (14 Dec): a garment cut from a REAL clothed scan that the people pipeline has fitted to our body.
# The people thread's hybrid D chain (humans/hybrid/fit_scan.py) poses our MakeHuman body onto an HSRD-100 scan
# (CC-BY 4.0, Digital Reality Lab), moves each body vertex to the scan surface (the clothes' shape) and bakes the scan's
# colour onto the body's UVs (<id>_albedo.png: the real cloth with its own fold shading). Our built jeans stay at
# realness -5.5 whatever their cloth (14 Dec labs); the scan's own garment is the real thing.
#   blender -b -P scangar.py -- BODY_BL.glb ALBEDO.png OUT_BL.glb [SPEC_JSON]
# SPEC: {"id", "region": bones the garment covers, "top": [bone, dz], "bottom": [bone, dz], "out": m, "subdiv": n,
#        "tint": [r,g,b] linear multiply (recolour), "layer"}. Keeps the body's weights, UVs and skeleton.
import bpy, bmesh, sys, os, json
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; BODY, ALB, OUT = A[:3]
S = json.loads(open(A[3]).read()) if len(A) > 3 and os.path.exists(A[3]) else json.loads(A[3]) if len(A) > 3 else {}
S.setdefault('id', 'scan_jeans'); S.setdefault('region', ['pelvis', 'thigh_l', 'thigh_r', 'calf_l', 'calf_r', 'spine_01'])
S.setdefault('top', ['spine_01', 0.02]); S.setdefault('bottom', ['foot_l', 0.06]); S.setdefault('out', 0.004); S.setdefault('subdiv', 1)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=BODY)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
body = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
def bz(b, dz): return (arm.matrix_world @ arm.data.bones[b].head_local).z + dz
zt, zb = bz(*S['top']), bz(*S['bottom'])
g = body.copy(); g.data = body.data.copy(); g.name = S['id']; bpy.context.scene.collection.objects.link(g)
names = [vg.name for vg in g.vertex_groups]; reg = set(S['region'])
W = g.matrix_world
dom = []
for v in g.data.vertices:
  gs = sorted(v.groups, key=lambda x: -x.weight); dom.append(names[gs[0].group] if gs else '')
bm = bmesh.new(); bm.from_mesh(g.data); bm.verts.ensure_lookup_table()
kill = [f for f in bm.faces if not any(dom[v.index] in reg for v in f.verts)]
bmesh.ops.delete(bm, geom=kill, context='FACES')
# clean straight waist and hem: bisect at the cut heights (deleting whole faces left a sawtooth edge)
Wi = W.inverted()
from mathutils import Vector
for z, keep_above in ((zt, False), (zb, True)):
  co = Wi @ Vector((0, 0, z)); no = (Wi.to_3x3() @ Vector((0, 0, 1))).normalized()
  bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_inner=keep_above, clear_outer=not keep_above)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.to_mesh(g.data); bm.free()
for s in [m for m in g.modifiers]: g.modifiers.remove(s)
if S['subdiv']:
  sd = g.modifiers.new('sd', 'SUBSURF'); sd.levels = S['subdiv']; sd.render_levels = S['subdiv']; sd.uv_smooth = 'PRESERVE_BOUNDARIES'
  bpy.context.view_layer.objects.active = g; bpy.ops.object.modifier_apply(modifier='sd')
g.data.update()
for v in g.data.vertices: v.co += v.normal * S['out']
so = g.modifiers.new('so', 'SOLIDIFY'); so.thickness = 0.0015; so.offset = -1.0
bpy.context.view_layer.objects.active = g; bpy.ops.object.modifier_apply(modifier='so')
am = g.modifiers.new('arm', 'ARMATURE'); am.object = arm; g.parent = arm
# material: the scan's baked colour (real cloth, real fold shading), optional recolour tint
mt = bpy.data.materials.new('scan_cloth'); mt.use_nodes = True; nt = mt.node_tree; b = nt.nodes['Principled BSDF']
t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(ALB)
if S.get('recolour'):   # originality + era colour: keep the scan's light/dark pattern (folds, wear, seams), new dye
  im = t.image; w_, h_ = im.size; px = np.array(im.pixels[:], np.float32).reshape(h_, w_, 4)
  lin = np.where(px[..., :3] <= 0.04045, px[..., :3] / 12.92, ((px[..., :3] + 0.055) / 1.055) ** 2.4)
  lum = lin @ np.array([0.2126, 0.7152, 0.0722], np.float32)
  uv = np.array([l.uv[:] for l in g.data.uv_layers.active.data], np.float32)   # texels this garment uses
  ix = np.clip((uv[:, 0] % 1) * (w_ - 1), 0, w_ - 1).astype(int); iy = np.clip((uv[:, 1] % 1) * (h_ - 1), 0, h_ - 1).astype(int)
  u_ = lum[iy, ix]; u_ = u_[u_ > 1e-4]; ref = float(np.median(u_)) + 1e-4; hi = float(np.percentile(u_, S.get('clip_pct', 96))) / ref
  rel = np.minimum(lum / ref, hi)   # bake specks (stray bright texels) clipped to the cloth's own range
  # unbaked texels (black: the scan never saw them, crotch/inner thigh) and dark holes take the local mean
  k_ = 9; pad = np.pad(rel, k_, mode='edge'); ok = (lum > 1e-4).astype(np.float32); pok = np.pad(ok, k_, mode='edge')
  cs = lambda a: a.cumsum(0).cumsum(1)
  def box(a):
    c = cs(a); c = np.pad(c, ((1, 0), (1, 0))); n = 2 * k_ + 1
    return c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]
  mean_ = box(pad * pok) / np.maximum(box(pok), 1)
  rel = np.where(ok > 0, rel, np.where(mean_ > 0, mean_, 1.0))
  rel = 1 + (rel - 1) * S.get('contrast', 1.0)
  out = np.clip(rel[..., None] * np.array(S['recolour'], np.float32), 0, 1)
  srgb = np.where(out <= 0.0031308, out * 12.92, 1.055 * out ** (1 / 2.4) - 0.055)
  px[..., :3] = srgb; im2 = bpy.data.images.new(S['id'] + '_albedo', w_, h_); im2.pixels.foreach_set(px.ravel())
  im2.filepath_raw = os.path.splitext(OUT)[0] + '_albedo.png'; im2.file_format = 'PNG'; im2.save(); t.image = im2
if S.get('tint'):
  mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
  mx.inputs[7].default_value = (*S['tint'], 1); nt.links.new(t.outputs[0], mx.inputs[6]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
else: nt.links.new(t.outputs[0], b.inputs['Base Color'])
b.inputs['Roughness'].default_value = 0.85
try: b.inputs['Specular IOR Level'].default_value = 0.15
except KeyError: pass
g.data.materials.clear(); g.data.materials.append(mt)
g['tw'] = json.dumps({'id': S['id'], 'layer': S.get('layer', 1), 'kind': 'shell', 'source': 'scan', 'scan': S.get('scan', ''),
                      'licence': 'CC-BY-4.0 HSRD-100 (Digital Reality Lab)'})
for o in bpy.data.objects: o.select_set(o in (arm, g))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True, export_image_format='JPEG', export_jpeg_quality=92)
if os.environ.get('WORN'):   # body + garment for qa/world_rules.py (figure --motion: garment hits added over the bare body)
  for o in bpy.data.objects: o.select_set(o in (arm, g, body))
  bpy.ops.export_scene.gltf(filepath=os.environ['WORN'], export_format='GLB', use_selection=True, export_extras=True, export_image_format='JPEG', export_jpeg_quality=92)
print('SCANGAR', S['id'], len(g.data.vertices), 'verts z', round(zb, 3), round(zt, 3), flush=True)
