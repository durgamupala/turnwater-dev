# Hybrid skin (13 Dec, owner: several ways per car, keep the most real). concept.py paints a photo-real picture OVER a
# render of our crafted model (BLK_GLB=tex, low denoise), so the picture lines up with our model in blk_glb.py's camera.
# This projects that picture's fine DETAIL (lamp internals, grille, panel edges, seams, small dirt) back onto our model's
# own albedo atlas: albedo x (photo / blurred photo), only where a face looks at the camera and is not hidden, and the
# mirror image onto the far side (vehicles are symmetric about y = 0). Our shape, parts, doors and materials stay.
#   blender -b -P photo_skin.py -- MODEL.glb PHOTO.png OUT.glb [detail 0.8]
import bpy, sys, math, mathutils, os, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; SRC, PHOTO, OUT = a[0], a[1], a[2]; DET = float(a[3]) if len(a) > 3 else 0.8
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.view_settings.view_transform = 'Standard'   # the bake must not pass through AgX (it tinted the atlas)
bpy.ops.import_scene.gltf(filepath=SRC)
ms = [o for o in sc.objects if o.type == 'MESH']
X = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
lo = mathutils.Vector([min(p[k] for p in X) for k in range(3)]); hi = mathutils.Vector([max(p[k] for p in X) for k in range(3)])
c = (lo + hi) / 2; ext = hi - lo; size = max(ext.x, ext.y, ext.z)
dist = size / (2 * math.tan(math.radians(39.6) / 2)) / 0.9; az = math.radians(35)   # == blk_glb.py
def camera(name, sy):
  cam = bpy.data.objects.new(name, bpy.data.cameras.new(name)); sc.collection.objects.link(cam); cam.data.lens = 50
  cam.location = c + mathutils.Vector((math.sin(az) * dist * 0.9, -sy * math.cos(az) * dist * 0.9, dist * 0.3))
  cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler(); return cam
sc.render.resolution_x = sc.render.resolution_y = 1024
camA, camB = camera('camA', 1), camera('camB', -1)
# detail ratio images (photo / its blur), B = mirror image of A
_ph = bpy.data.images.load(PHOTO); _w, _h = _ph.size; _px = np.asarray(_ph.pixels[:], np.float32).reshape(_h, _w, 4)[..., :3]   # bottom-up rows
def _resize(a_, n):   # nearest-area to n x n (concept photos are square)
  ys = (np.arange(n) * a_.shape[0] / n).astype(int); xs = (np.arange(n) * a_.shape[1] / n).astype(int); return a_[ys][:, xs]
def _blur(a_, s_):
  k = np.exp(-0.5 * (np.arange(-3 * s_, 3 * s_ + 1) / s_) ** 2); k /= k.sum(); o_ = a_.copy()
  for ax in (0, 1): o_ = np.apply_along_axis(lambda m: np.convolve(np.pad(m, 3 * s_, mode='edge'), k, 'valid'), ax, o_)
  return o_
ph = _resize(_px, 1024)
def ratio(f):
  f = f + 0.02; b = _blur(f, 14) + 0.02
  r = np.clip(f / b, 0.45, 1.7); r = 1.0 + (r - 1.0) * DET
  return np.dstack([r / 2.0, np.ones(r.shape[:2], np.float32)])   # stored /2 so it fits 0..1; x2 in the shader
def bimg(name, arr):
  h, w = arr.shape[:2]; im = bpy.data.images.new(name, w, h, alpha=True, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
  im.pixels.foreach_set(arr.astype(np.float32).ravel()); return im   # arrays are already bottom-up (Blender order)
rA = bimg('ratioA', ratio(ph)); rB = bimg('ratioB', ratio(ph[:, ::-1].copy()))
print('PHOTO_SKIN ratio', np.percentile(np.asarray(rA.pixels[:]).reshape(-1, 4)[:, :3], [1, 50, 99]).round(3), ph.shape)
dg = bpy.context.evaluated_depsgraph_get()
def weights(o, cam, attr):
  """per-vertex weight: faces turned to the camera and not hidden behind other parts (ray from the camera)"""
  M = o.matrix_world; N = M.to_3x3().inverted().transposed(); col = o.data.color_attributes.new(attr, 'FLOAT_COLOR', 'POINT')
  for v in o.data.vertices:
    p = M @ v.co; n = (N @ v.normal).normalized(); d = (p - cam.location); L = d.length; d /= L
    face = max(0.0, min(1.0, (-n.dot(d) - 0.25) / 0.35))
    if face > 0:
      hit, loc, *_ = sc.ray_cast(dg, cam.location, d, distance=L + 0.01)
      if hit and (loc - p).length > 0.012: face = 0.0
    col.data[v.index].color = (face, face, face, 1.0)
for o in ms:
  for cam, uvn in ((camA, 'projA'), (camB, 'projB')):
    o.data.uv_layers.new(name=uvn); md = o.modifiers.new('p', 'UV_PROJECT'); md.uv_layer = uvn; md.projector_count = 1; md.projectors[0].object = cam
    md.aspect_x = md.aspect_y = 1.0; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='p')
  base = o.data.uv_layers[0]; base.active = True; base.active_render = True   # the atlas UV stays the one the albedo and the bake use
  weights(o, camA, 'wA'); weights(o, camB, 'wB')
# bake: emission = albedo x mix(1, ratioA, wA) x mix(1, ratioB, wB) into a copy of the albedo atlas
mat = ms[0].data.materials[0]; alb = next(n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and 'albedo' in n.image.name)
W, H = alb.size; out = bpy.data.images.new('skin_mult', W, H, alpha=False, float_buffer=True); out.colorspace_settings.name = 'Non-Color'
out.pixels.foreach_set(np.ones(W * H * 4, np.float32))   # texels no face covers keep x1
for m in {s.material for o in ms for s in o.material_slots if s.material}:
  nt = m.node_tree; nd = nt.nodes; L = nt.links; bs = next(n for n in nd if n.type == 'BSDF_PRINCIPLED'); outn = next(n for n in nd if n.type == 'OUTPUT_MATERIAL')
  one = nd.new('ShaderNodeRGB'); one.outputs[0].default_value = (1, 1, 1, 1); cur = one.outputs[0]   # bake only the multiplier (albedo maths in numpy)
  for uvn, img, wn in (('projA', rA, 'wA'), ('projB', rB, 'wB')):
    uv = nd.new('ShaderNodeUVMap'); uv.uv_map = uvn; t = nd.new('ShaderNodeTexImage'); t.image = img; t.extension = 'CLIP'; L.new(uv.outputs[0], t.inputs[0])
    x2 = nd.new('ShaderNodeVectorMath'); x2.operation = 'SCALE'; x2.inputs['Scale'].default_value = 2.0; L.new(t.outputs['Color'], x2.inputs[0])
    at = nd.new('ShaderNodeVertexColor'); at.layer_name = wn
    inside = nd.new('ShaderNodeMath'); inside.operation = 'MULTIPLY'; L.new(at.outputs['Color'], inside.inputs[0]); L.new(t.outputs['Alpha'], inside.inputs[1])   # CLIP: off-frame = alpha 0
    mx = nd.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(inside.outputs[0], mx.inputs['Factor']); mx.inputs[6].default_value = (1, 1, 1, 1); L.new(x2.outputs[0], mx.inputs[7])
    mul = nd.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0; L.new(cur, mul.inputs[6]); L.new(mx.outputs[2], mul.inputs[7]); cur = mul.outputs[2]
  em = nd.new('ShaderNodeEmission')
  if not os.environ.get('SKIN_DEBUG_WHITE'): L.new(cur, em.inputs[0])
  L.new(em.outputs[0], outn.inputs['Surface'])
  tgt = nd.new('ShaderNodeTexImage'); tgt.image = out; nd.active = tgt
for o in sc.objects: o.select_set(o in ms)
bpy.context.view_layer.objects.active = ms[0]
sc.render.bake.margin = 8; bpy.ops.object.bake(type='EMIT')
# put the result in place of the albedo and restore the BSDF output
mult = np.asarray(out.pixels[:], np.float32).reshape(-1, 4)[:, :3]; px = np.asarray(alb.pixels[:], np.float32).reshape(-1, 4)
lin = np.where(px[:, :3] <= 0.04045, px[:, :3] / 12.92, ((px[:, :3] + 0.055) / 1.055) ** 2.4) * mult   # albedo atlas is sRGB-coded
px[:, :3] = np.clip(np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(np.maximum(lin, 0), 1 / 2.4) - 0.055), 0, 1)
alb.pixels.foreach_set(px.ravel()); alb.pack()
print('PHOTO_SKIN mult', np.percentile(mult, [1, 50, 99]).round(3), 'changed', float((np.abs(mult - 1).max(1) > 0.03).mean()))
for m in {s.material for o in ms for s in o.material_slots if s.material}:
  nt = m.node_tree; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); outn = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
  nt.links.new(bs.outputs[0], outn.inputs['Surface'])
for o in ms:
  for uvn in ('projA', 'projB'): o.data.uv_layers.remove(o.data.uv_layers[uvn])
  for an in ('wA', 'wB'): o.data.color_attributes.remove(o.data.color_attributes[an])
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True)
cov = sum(1 for o in ms for v in o.data.vertices) 
print('PHOTO_SKIN_DONE', OUT, 'detail', DET)
