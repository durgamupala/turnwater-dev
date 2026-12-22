"""Shared Blender helpers for the fight-deck round (hw_district_island, hw_glass_bridge). Imported inside Blender 4.5."""
import bpy, bmesh, math, os
from mathutils import Vector as V3, Matrix

def lod_objects(root_name):
  return [bpy.data.objects['%s_LOD%d' % (root_name, k)] for k in range(3) if ('%s_LOD%d' % (root_name, k)) in bpy.data.objects]

def delete_faces(obj, pred):
  """delete faces of obj where pred(face_center, normal, material_name, verts_co) is true; returns count"""
  me = obj.data; bm = bmesh.new(); bm.from_mesh(me)
  names = [m.name if m else '' for m in me.materials]
  dead = [f for f in bm.faces if pred(f.calc_center_median(), f.normal, names[f.material_index], [v.co for v in f.verts])]
  n = len(dead); bmesh.ops.delete(bm, geom=dead, context='FACES')
  bm.to_mesh(me); bm.free(); me.update(); return n

def drop_faces(obj, pred, dz):
  """detach the faces where pred(center, normal, material_name, verts_co) is true and move them by dz (m, z): a hidden
  layer just under a new surface z-fights through it from range; this keeps it closed but out of depth reach"""
  me = obj.data; bm = bmesh.new(); bm.from_mesh(me); names = [m.name if m else '' for m in me.materials]
  sel = [f for f in bm.faces if pred(f.calc_center_median(), f.normal, names[f.material_index], [v.co for v in f.verts])]
  if sel:
    got = bmesh.ops.split(bm, geom=sel, use_only_faces=True)['geom']
    for v in {v for e in got if isinstance(e, bmesh.types.BMFace) for v in e.verts}: v.co.z += dz
  bm.to_mesh(me); bm.free(); me.update(); return len(sel)

def remap_material(obj, pred, mat):
  """faces where pred(...) move to material mat (slot appended when missing)"""
  me = obj.data
  if mat.name not in [m.name for m in me.materials if m]: me.materials.append(mat)
  idx = [m.name if m else '' for m in me.materials].index(mat.name); names = [m.name if m else '' for m in me.materials]; n = 0
  for p in me.polygons:
    if pred(p.center, p.normal, names[p.material_index], None): p.material_index = idx; n += 1
  return n

def prune_slots(obj):
  """drop material slots no face uses (keeps the glb's material list honest)"""
  me = obj.data; used = sorted(set(p.material_index for p in me.polygons)); remap = {o: n for n, o in enumerate(used)}
  mats = [me.materials[i] for i in used]
  for p in me.polygons: p.material_index = remap[p.material_index]
  while len(me.materials): me.materials.pop(index=len(me.materials) - 1)
  for m in mats: me.materials.append(m)

def new_obj(name, bm, mats):
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
  o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
  for m in mats: me.materials.append(m)
  return o

def join_into(target, objs):
  """join objs (each with its own materials) into target, keeping target's name, transform and parent"""
  objs = [o for o in objs if o is not None and len(o.data.polygons)]
  if not objs: return
  # UV layers join by NAME: a part built with 'UVMap' joined into an imported mesh whose layer is 'TEXCOORD_0' (or
  # another name) lost its UVs (all on one texel: the bridge anchorages read as flat blocks, glb_audit uvstretch)
  tl = target.data.uv_layers
  if len(tl):
    for o in objs:
      if len(o.data.uv_layers) and o.data.uv_layers[0].name != tl[0].name: o.data.uv_layers[0].name = tl[0].name
  for o in bpy.context.scene.objects: o.select_set(False)
  for o in objs:
    if o.name not in bpy.context.scene.collection.objects and not any(o.name in c.objects for c in bpy.data.collections):
      bpy.context.scene.collection.objects.link(o)
    o.matrix_world = target.matrix_world.inverted() @ o.matrix_world if False else o.matrix_world
    o.select_set(True)
  target.select_set(True); bpy.context.view_layer.objects.active = target
  bpy.ops.object.join()

def img_tex(nt, path, colour=True, name=None):
  im = bpy.data.images.load(path, check_existing=True)
  if name: im.name = name
  im.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'
  t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; t.interpolation = 'Linear'; return t

def pbr(name, col=(0.5, 0.5, 0.5), rough=0.6, metal=0.0, d=None, n=None, arm=None, scale=None, nstr=1.0, emit=None,
        emit_str=1.0, alpha_clip=None, spec=0.5, transmission=0.0, ior=1.5):
  """Principled material the glTF exporter writes 1:1. scale = (su, sv): tiled through a Mapping node (KHR_texture_transform)."""
  m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
  b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
  b.inputs['Specular IOR Level'].default_value = spec
  vec = None
  if scale is not None and any(x is not None for x in (d, n, arm)):
    uv = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.vector_type = 'POINT'
    mp.inputs['Scale'].default_value = (scale[0], scale[1], 1.0); nt.links.new(uv.outputs['UV'], mp.inputs['Vector']); vec = mp.outputs['Vector']
  if d:
    t = img_tex(nt, d, True)
    if vec: nt.links.new(vec, t.inputs['Vector'])
    if abs(col[0] - 1) + abs(col[1] - 1) + abs(col[2] - 1) > 1e-3:
      mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
      nt.links.new(t.outputs['Color'], mx.inputs[6]); mx.inputs[7].default_value = (*col, 1); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    else: nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    if alpha_clip is not None:
      nt.links.new(t.outputs['Alpha'], b.inputs['Alpha']); m.blend_method = 'CLIP' if hasattr(m, 'blend_method') else None
      try: m.alpha_threshold = alpha_clip
      except Exception: pass
  if arm:
    t = img_tex(nt, arm, False)
    if vec: nt.links.new(vec, t.inputs['Vector'])
    sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(t.outputs['Color'], sp.inputs['Color'])
    nt.links.new(sp.outputs['Green'], b.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], b.inputs['Metallic'])
  if n:
    t = img_tex(nt, n, False)
    if vec: nt.links.new(vec, t.inputs['Vector'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = nstr
    nt.links.new(t.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
  if emit is not None:
    b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = emit_str
  if transmission:
    b.inputs['Transmission Weight'].default_value = transmission; b.inputs['IOR'].default_value = ior
  return m

def box(bm, c, size, yaw=0.0, uvm=1.0, pitch=0.0):
  """axis box (centre c, size sx,sy,sz) turned yaw about z; box-projected UVs in metres x uvm"""
  sx, sy, sz = size; R = Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(pitch, 3, 'Y'); c = V3(c)
  ps = [c + R @ V3((sx * (i - 0.5), sy * (j - 0.5), sz * (k - 0.5))) for k in (0, 1) for j in (0, 1) for i in (0, 1)]
  vs = [bm.verts.new(p) for p in ps]
  F = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
  out = []
  for f in F:
    try: out.append(bm.faces.new([vs[i] for i in f]))
    except ValueError: pass
  boxuv(bm, out, uvm); return out

def boxuv(bm, faces, uvm=1.0):
  uvl = bm.loops.layers.uv.verify()
  for f in faces:
    f.normal_update(); nx, ny, nz = (abs(x) for x in f.normal)
    for l in f.loops:
      p = l.vert.co
      l[uvl].uv = ((p.x, p.y) if nz >= max(nx, ny) else (p.y, p.z) if nx >= ny else (p.x, p.z))
      l[uvl].uv = (l[uvl].uv[0] * uvm, l[uvl].uv[1] * uvm)

def cyl(bm, p0, p1, r, sides=8, cap=True):
  p0 = V3(p0); p1 = V3(p1); ax = (p1 - p0); L = ax.length
  if L < 1e-6: return []
  ax.normalize(); t = ax.orthogonal().normalized(); b = ax.cross(t)
  r0 = [bm.verts.new(p0 + (t * math.cos(2 * math.pi * k / sides) + b * math.sin(2 * math.pi * k / sides)) * r) for k in range(sides)]
  r1 = [bm.verts.new(p1 + (t * math.cos(2 * math.pi * k / sides) + b * math.sin(2 * math.pi * k / sides)) * r) for k in range(sides)]
  fs = []; uvl = bm.loops.layers.uv.verify()
  for k in range(sides):
    f = bm.faces.new((r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k])); fs.append(f)
    for l, (u, v) in zip(f.loops, ((k / sides, 0), ((k + 1) / sides, 0), ((k + 1) / sides, L), (k / sides, L))): l[uvl].uv = (u * 2 * math.pi * r, v)
  if cap:
    fs.append(bm.faces.new(list(reversed(r0)))); fs.append(bm.faces.new(r1))
  return fs
