# Render a scan_fibres .blend (figure '<id>_scan_posed' + fibre hair) from one camera; GPU when there is one.
# blender -b -P shot.py -- BLEND OUT.png YAW DIST LENS DZ [SPP]     env SHOT_SCALE (1 = 700x800), GPU 1/0
#   SHOT_HIDE=regex hides matching objects (isolate which mesh makes a defect)
#   DZ = how far below the top of the head the camera aims; the camera sits level with that point
import bpy, sys, os, numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=A.pop(0)); out, yaw, DI, lens, dz = A[0], float(A[1]), float(A[2]), float(A[3]), float(A[4]); spp = int(A[5]) if len(A) > 5 else 96
import re as _re
for _o in bpy.data.objects:
  if os.environ.get('SHOT_HIDE') and _re.search(os.environ['SHOT_HIDE'], _o.name): _o.hide_render = True
  if _o.name.startswith('Icosphere'): _o.hide_render = True   # glTF importer's bone-display sphere (the 'orange speck')
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; S = float(os.environ.get('SHOT_SCALE', '1'))
sc.render.resolution_x = int(700 * S); sc.render.resolution_y = int(800 * S); sc.view_settings.view_transform = 'AgX'
if os.environ.get('GPU', '1') == '1':
  try:
    pr = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA'):
      try: pr.compute_device_type = t; pr.get_devices(); break
      except Exception: pass
    for d in pr.devices: d.use = True
    sc.cycles.device = 'GPU'; print('GPU', [d.name for d in pr.devices if d.use])
  except Exception as e: print('no gpu', e)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.6, 0.62, 0.65, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.35
so = next((o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan_posed')), None) or next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan'))
V = np.array([so.matrix_world @ v.co for v in so.data.vertices]); top = V[:, 2].max(); m = V[V[:, 2] > top - 0.3]
f = Vector((float(m[:, 0].mean()), float(m[:, 1].mean()), top - dz))
cam.data.lens = lens; c = f + Vector((DI * np.sin(np.radians(yaw)), -DI * np.cos(np.radians(yaw)), 0)); cam.location = c
cam.rotation_euler = (f - c).to_track_quat('-Z', 'Y').to_euler(); sc.cycles.samples = spp; sc.cycles.use_denoising = False   # OIDN smears fibres to felt
for loc, e in (((-1.0, -1.5, 2.2), 150), ((1.2, -1.0, 1.8), 60), ((0.3, 1.5, 2.0), 80)):
  l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA')); l.data.energy = e; l.data.size = 1.5; l.location = Vector(loc) + Vector((f.x, f.y, 0)); sc.collection.objects.link(l)
  l.rotation_euler = (f - l.location).to_track_quat('-Z', 'Y').to_euler()
if os.environ.get('SHOT_PROBE'):   # SHOT_PROBE="px,py;px,py": raycast render pixels, print the mesh + world point hit (no render)
  bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); R = sc.render; RW, RH = R.resolution_x, R.resolution_y
  fr = [cam.matrix_world @ v for v in cam.data.view_frame(scene=sc)]   # tr, br, bl, tl
  for pp in os.environ['SHOT_PROBE'].split(';'):
    px, py = [float(t) for t in pp.split(',')]; u, v = px / RW, py / RH
    top_ = fr[3] + (fr[0] - fr[3]) * u; bot_ = fr[2] + (fr[1] - fr[2]) * u; tgt = top_ + (bot_ - top_) * v
    hit, loc, nor, fi, ob, _ = sc.ray_cast(dg, cam.location, (tgt - cam.location).normalized())
    print('PROBE', pp, ob.name if hit else None, [round(x, 3) for x in loc] if hit else None, fi)
  os._exit(0)
sc.render.filepath = out; bpy.ops.render.render(write_still=True); os._exit(0)
