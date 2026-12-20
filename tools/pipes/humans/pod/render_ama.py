# Ama face pod render (face/skin thread, 20 Dec): opens a prepped blend (prep_ama.py) and renders under the game sky.
#   blender -b -P render_ama.py -- PREP.blend SKY.hdr OUTDIR MODE   (MODE close | turn | sides)  env SPP RX RY FRAMES QUICK
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; BL, SKY, OUT = A[:3]; MODE = A[3] if len(A) > 3 else 'close'
E = lambda k, d: os.environ.get(k, d); os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=BL); sc = bpy.context.scene
for o in list(bpy.data.objects):
  if o.type == 'CAMERA': bpy.data.objects.remove(o, do_unlink=True)
# sky
w = sc.world or bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
bg = next(n for n in nt.nodes if n.type == 'BACKGROUND'); t = nt.nodes.new('ShaderNodeTexEnvironment'); t.image = bpy.data.images.load(SKY)
mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], t.inputs['Vector'])
nt.links.new(t.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.0
ROT = float(E('ENV_ROT', '120')); mp.inputs['Rotation'].default_value[2] = math.radians(ROT)
sc.render.engine = 'CYCLES'
if E('QUICK', '') != '1':
  pr = bpy.context.preferences.addons['cycles'].preferences
  for dt in ('OPTIX', 'CUDA'):
    try:
      pr.compute_device_type = dt; pr.get_devices(); [setattr(d, 'use', True) for d in pr.devices]; break
    except Exception as e: print('no', dt, e)
  sc.cycles.device = 'GPU'; print('DEVICES', [(d.name, d.type, d.use) for d in pr.devices])
sc.cycles.samples = int(E('SPP', '384')); sc.cycles.use_denoising = False
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(E('EXPO', '0.9'))
sc.render.film_transparent = False
# face centre: nose tip found on the evaluated scan mesh near the Head bone
dg = bpy.context.evaluated_depsgraph_get(); PP = []
for so in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('ama_scan')]:   # split head/body builds too
  e = so.evaluated_get(dg); me = e.to_mesh()
  P = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', P); Mw = np.array(so.matrix_world); PP.append(P.reshape(-1, 3) @ Mw[:3, :3].T + Mw[:3, 3]); e.to_mesh_clear()
P = np.concatenate(PP)
top = P[:, 2].max(); hb = P[(P[:, 2] > top - 0.30) & (P[:, 2] < top - 0.08)]; nose = hb[np.argmin(hb[:, 1])]
c = Vector((float(nose[0]), float(nose[1]) + 0.07, float(nose[2]) - 0.01))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = float(E('FSTOP', '4.0'))
def shoot(yaw, dist, path, dz=0.0, rx=None, ry=None):
  y = math.radians(yaw); tgt = c + Vector((0, 0, dz)); cam.location = tgt + Vector((math.sin(y), -math.cos(y), 0.04)) * dist
  cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.dof.focus_distance = dist - 0.02
  sc.render.resolution_x = rx or int(E('RX', '1600')); sc.render.resolution_y = ry or int(E('RY', '2000')); sc.render.filepath = path
  bpy.ops.render.render(write_still=True); print('SHOT', path, flush=True)
if MODE in ('close', 'all'):
  for name, yaw, dist, dz in (('front', 0, 0.75, 0), ('q_left', -35, 0.75, 0), ('q_right', 35, 0.75, 0), ('profile', -80, 0.8, 0), ('eyes', -10, 0.42, 0.04)):
    shoot(yaw, dist, os.path.join(OUT, 'close_%s.png' % name), dz)
if MODE == 'sides':
  sc.cycles.samples = int(E('SPP', '256'))
  Pz = P; lo, hi = Pz.min(0), Pz.max(0)
  dgz = bpy.context.evaluated_depsgraph_get(); allp = []
  for o in sc.objects:
    if o.type != 'MESH': continue
    ee = o.evaluated_get(dgz); mm = ee.to_mesh(); aa = np.empty(len(mm.vertices) * 3); mm.vertices.foreach_get('co', aa); MM = np.array(o.matrix_world); allp.append(aa.reshape(-1, 3) @ MM[:3, :3].T + MM[:3, 3]); ee.to_mesh_clear()
  allp = np.concatenate(allp); lo, hi = allp.min(0), allp.max(0); cc = Vector(((lo + hi) / 2).tolist()); Hh = hi[2] - lo[2]
  cam.data.lens = 50; cam.data.dof.use_dof = False
  for i in range(8):
    y = math.radians(45 * i); cam.location = cc + Vector((math.sin(y) * Hh * 1.55, -math.cos(y) * Hh * 1.55, 0.05)); cam.rotation_euler = (cc - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x = int(E('RX', '1000')); sc.render.resolution_y = int(E('RY', '2000')); sc.render.filepath = os.path.join(OUT, 'side_%d.png' % i)
    bpy.ops.render.render(write_still=True); print('SHOT', sc.render.filepath, flush=True)
if MODE in ('turn', 'all'):
  n = int(E('FRAMES', '120')); sc.cycles.samples = int(E('TURN_SPP', '160'))
  for i in range(n):
    shoot(-70 + 140 * (0.5 - 0.5 * math.cos(2 * math.pi * i / n)), 0.9, os.path.join(OUT, 'turn_%03d.png' % i), -0.02, int(E('TRX', '1080')), int(E('TRY', '1350')))
print('RENDER_AMA_DONE', OUT)
