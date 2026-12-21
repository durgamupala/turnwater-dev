# goat lab shot: GLB on a shadow-catcher ground under a Poly Haven HDRI; N orbit views + head close-ups
# env: VIEWS=8 RES=640 SPP=64 HEAD=1 FUR=json-file DENOISE=1 BP=hausdorf_meadow OUT=prefix POSE=clip:frame
import bpy, sys, os, math, json, mathutils, urllib.request
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; G = a[0]; OUT = a[1]
E = os.environ.get
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(E('SPP', '64')); sc.cycles.use_denoising = E('DENOISE', '1') == '1'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.film_transparent = False
BP = E('BP', 'hausdorf_meadow'); pth = '/tmp/hdri/%s_2k.hdr' % BP
if not os.path.exists(pth):
  os.makedirs('/tmp/hdri', exist_ok=True)
  fj = json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/' + BP, headers={'User-Agent': 'tidewright-pipeline'}), timeout=60).read())
  open(pth, 'wb').write(urllib.request.urlopen(urllib.request.Request(fj['hdri']['2k']['hdr']['url'], headers={'User-Agent': 'tidewright-pipeline'}), timeout=300).read())
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(pth)
mp = nt.nodes.new('ShaderNodeMapping'); nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0])
nt.links.new(env.outputs[0], nt.nodes['Background'].inputs[0])
bpy.ops.import_scene.gltf(filepath=G)
for o in list(bpy.data.objects):
  if o.type == 'MESH' and (o.name.startswith('Icosphere') or not o.users_collection): bpy.data.objects.remove(o)
P = E('POSE')
if P:
  clip, fr = P.split(':')
  for ar in [o for o in bpy.data.objects if o.type == 'ARMATURE']:
    act = next((x for x in bpy.data.actions if x.name.startswith(clip)), None); ar.animation_data_create(); ar.animation_data.action = act
  sc.frame_set(int(fr))
ms = [o for o in bpy.data.objects if o.type == 'MESH']
if E('HOOK'):
  obs = ms; exec(open(E('HOOK')).read())
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
pts = []
for o in ms:
  oe = o.evaluated_get(dg); me = oe.to_mesh(); pts += [np.array(o.matrix_world @ v.co) for v in me.vertices]; oe.to_mesh_clear()
pts = np.array(pts); lo, hi = pts.min(0), pts.max(0); c = (lo + hi) / 2; size = float(np.linalg.norm(hi - lo))
print('BOUNDS', lo, hi)
bpy.ops.mesh.primitive_plane_add(size=40, location=(c[0], c[1], lo[2])); gp = bpy.context.object; gp.is_shadow_catcher = True
# sun from the HDRI's brightest texel
W_, H_ = env.image.size; px = np.array(env.image.pixels[:], np.float32).reshape(H_, W_, 4)[..., :3].sum(-1); vy, ux = np.unravel_index(int(px.argmax()), px.shape)
phi = (ux / W_) * 2 * math.pi; el = max(math.radians(8), (vy / H_ - 0.5) * math.pi)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = float(E('LENS', '50'))
RES = int(E('RES', '640')); sc.render.resolution_x = RES; sc.render.resolution_y = int(RES * float(E('ASPECT', '1.0')))
def look(loc, tgt):
  cam.location = loc; d = mathutils.Vector(tgt) - mathutils.Vector(loc); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
N = int(E('VIEWS', '8')); el_c = math.radians(float(E('ELEV', '8'))); dist = size * float(E('DIST', '1.55'))
tgt = mathutils.Vector((c[0], c[1], lo[2] + (hi[2] - lo[2]) * 0.48))
for i in range(N):
  az = -math.pi / 2 + 2 * math.pi * i / N   # i=0: camera in front of the head (-y)
  loc = tgt + mathutils.Vector((math.cos(az) * math.cos(el_c), math.sin(az) * math.cos(el_c), math.sin(el_c))) * dist
  look(loc, tgt); sc.render.filepath = '%s_v%d.png' % (OUT, i); bpy.ops.render.render(write_still=True)
if E('HEAD', '1') == '1':
  # head = the top-front: points with y in the front 15% of length, z above 60%
  L = hi[1] - lo[1]; HS = float(E('HEADSIDE', '-1')); sel = pts[((pts[:, 1] > hi[1] - 0.2 * L) if HS > 0 else (pts[:, 1] < lo[1] + 0.2 * L)) & (pts[:, 2] > lo[2] + 0.45 * (hi[2] - lo[2]))]
  hc = mathutils.Vector(np.median(sel, 0)); hc.z -= float(E('HEAD_DZ', '0.0'))
  hd = float(E('HEAD_DIST', '0.9'))
  for k, az in enumerate([math.radians(a_ * (1 if HS > 0 else -1)) for a_ in (90, 140, 40, 0, 180)]):
    if E('HEADK') and str(k) not in E('HEADK').split(','): continue
    loc = hc + mathutils.Vector((math.cos(az), math.sin(az), 0.15)) * hd
    look(loc, hc); sc.render.filepath = '%s_head%d.png' % (OUT, k); bpy.ops.render.render(write_still=True)
if E('LEGS', '0') == '1':   # 21 Dec reviewer close-ups: legs+feet (4 sides, low) and rump/tail
  lt = mathutils.Vector((c[0], c[1], lo[2] + (hi[2] - lo[2]) * 0.2)); ld = size * float(E('LEG_DIST', '0.55'))
  for k in range(4):
    az = -math.pi / 2 + math.pi / 4 + math.pi / 2 * k
    look(lt + mathutils.Vector((math.cos(az), math.sin(az), 0.12)) * ld, lt); sc.render.filepath = '%s_legs%d.png' % (OUT, k); bpy.ops.render.render(write_still=True)
  L = hi[1] - lo[1]; HS = float(E('HEADSIDE', '-1')); sel = pts[((pts[:, 1] < lo[1] + 0.25 * L) if HS > 0 else (pts[:, 1] > hi[1] - 0.25 * L)) & (pts[:, 2] > lo[2] + 0.3 * (hi[2] - lo[2]))]
  rc = mathutils.Vector(np.median(sel, 0)); rd = size * 0.4
  for k, az in enumerate([math.radians(a_ * (-1 if HS > 0 else 1)) for a_ in (60, 90, 120)]):
    look(rc + mathutils.Vector((math.cos(az), math.sin(az), 0.2)) * rd, rc); sc.render.filepath = '%s_rump%d.png' % (OUT, k); bpy.ops.render.render(write_still=True)
