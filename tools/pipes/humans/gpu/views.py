# Render camera views of a textured scan for the GPU repaint (gpu/run_hide.sh). Per view three images:
#   <v>_c.png  the texture as flat emission (what the image model repaints)
#   <v>_m.png  class map (closest texel; value = class id from scan_reclothe RC_CLSMAP, 0 none)
#   <v>_u.exr  R,G = texture u,v  B = facing (normal . to-camera), alpha 0 = background (for baking back)
# blender -b -P views.py -- SCAN.glb TEX CLSMAP OUTDIR SET [SCALE]
#   SET full  = 8 yaws, whole figure (832x1216); bands = 8 yaws x top/legs/feet crops (1024x1024)
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]
SCAN, TEX, CLS, OUT, SET = A[:5]; SC = float(A[5]) if len(A) > 5 else 1.0
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SCAN)
ms = [o for o in bpy.data.objects if o.type == 'MESH']; so = max(ms, key=lambda o: len(o.data.vertices))
for o in ms:
  if o != so: o.hide_render = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import uvfix; print('UVFIX', uvfix.fix(so.data))
V = np.array([so.matrix_world @ v.co for v in so.data.vertices]); z0, z1 = V[:, 2].min(), V[:, 2].max(); Hh = z1 - z0
cx, cy = np.median(V[:, 0]), np.median(V[:, 1])
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU' if os.environ.get('GPU', '1') == '1' else 'CPU'
try:
  pr = bpy.context.preferences.addons['cycles'].preferences
  for t in ('OPTIX', 'CUDA'):
    try: pr.compute_device_type = t; pr.get_devices(); break
    except Exception: pass
  for d in pr.devices: d.use = True
except Exception as e: print('gpu prefs', e)
sc.render.film_transparent = True; sc.cycles.use_denoising = False; sc.render.dither_intensity = 0
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85


def mat(kind):
  m = bpy.data.materials.new(kind); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
  o = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(em.outputs[0], o.inputs[0])
  uv = nt.nodes.new('ShaderNodeUVMap')
  if kind in ('c', 'm'):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(TEX if kind == 'c' else CLS)
    if kind == 'm': t.image.colorspace_settings.name = 'Non-Color'; t.interpolation = 'Closest'
    nt.links.new(uv.outputs[0], t.inputs[0]); nt.links.new(t.outputs[0], em.inputs[0])
  else:
    g = nt.nodes.new('ShaderNodeNewGeometry'); d = nt.nodes.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'
    nt.links.new(g.outputs['Normal'], d.inputs[0]); nt.links.new(g.outputs['Incoming'], d.inputs[1])
    sp = nt.nodes.new('ShaderNodeSeparateXYZ'); cb = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(uv.outputs[0], sp.inputs[0])
    nt.links.new(sp.outputs[0], cb.inputs[0]); nt.links.new(sp.outputs[1], cb.inputs[1]); nt.links.new(d.outputs['Value'], cb.inputs[2])
    nt.links.new(cb.outputs[0], em.inputs[0])
  return m


M = {k: mat(k) for k in 'cmu'}
# crops as fractions of height: (name, zlo, zhi, w, h)
CR = {'full': [('full', -0.02, 1.03, 832, 1216)], 'quad': [('full', -0.02, 1.03, 832, 1216)],
      'bands4': [('top', 0.44, 0.88, 1024, 1024), ('legs', 0.08, 0.58, 832, 1216), ('feet', -0.02, 0.2, 1024, 1024)],
      'bands': [('top', 0.44, 0.88, 1024, 1024), ('legs', 0.08, 0.58, 832, 1216), ('feet', -0.02, 0.2, 1024, 1024)]}[SET]
views = []
for cname, a, b, rw, rh in CR:
  for k in (range(8) if SET in ('full', 'bands') else (0, 2, 4, 6)):
    yaw = -26 + 45 * k; nm = '%s_%d' % (cname, k)
    za, zb = z0 + a * Hh, z0 + b * Hh; f = Vector((cx, cy, (za + zb) / 2))
    sel = V[(V[:, 2] > za) & (V[:, 2] < zb)]; halfw = max(np.abs(sel[:, 0] - cx).max(), np.abs(sel[:, 1] - cy).max()) if len(sel) else 0.3
    sc.render.resolution_x, sc.render.resolution_y = int(rw * SC) // 16 * 16, int(rh * SC) // 16 * 16
    cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 36; tv = 18 / 85; th = tv * rw / rh
    dist = 1.04 * max((zb - za) / 2 / tv, halfw / th) + halfw
    c = f + Vector((dist * math.sin(math.radians(yaw)), -dist * math.cos(math.radians(yaw)), 0)); cam.location = c
    cam.rotation_euler = (f - c).to_track_quat('-Z', 'Y').to_euler()
    for kind in 'cmu':
      so.data.materials.clear(); so.data.materials.append(M[kind])
      sc.cycles.samples = 24 if kind == 'c' else 1
      sc.cycles.filter_width = 1.5 if kind == 'c' else 0.01
      im = sc.render.image_settings
      if kind == 'u': im.file_format = 'OPEN_EXR'; im.color_depth = '32'; im.color_mode = 'RGBA'; sc.view_settings.view_transform = 'Raw' if 'Raw' in [x.identifier for x in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Standard'
      else: im.file_format = 'PNG'; im.color_depth = '8'; im.color_mode = 'RGBA' if kind == 'c' else 'RGB'; sc.view_settings.view_transform = 'Standard' if kind == 'c' else 'Raw'
      sc.render.filepath = os.path.join(OUT, '%s_%s.%s' % (nm, kind, 'exr' if kind == 'u' else 'png')); bpy.ops.render.render(write_still=True)
    views.append({'name': nm, 'crop': cname, 'yaw': yaw, 'w': sc.render.resolution_x, 'h': sc.render.resolution_y})
json.dump(views, open(os.path.join(OUT, 'views.json'), 'w'), indent=1); print('VIEWS', len(views))
os._exit(0)
