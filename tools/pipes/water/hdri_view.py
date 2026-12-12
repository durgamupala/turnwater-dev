# Control for water scenes: a camera view of a REAL photographed place (Poly Haven HDRI) through our renderer and
# camera_post, no geometry at all. Water can't be scanned like a rock, so this is the "real subject, same pipeline"
# control: whatever realness it reaches is the ceiling our sea/shore/river shots are judged against.
#   blender -b -P hdri_view.py -- HDRI_ID OUT.png YAW_DEG PITCH_DEG [res]
import bpy, sys, os, math, json, urllib.request
a = sys.argv[sys.argv.index('--') + 1:]; HID, OUT, YAW, PITCH = a[0], a[1], float(a[2]), float(a[3]); RES = int(a[4]) if len(a) > 4 else 1280
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'
try:   # real GPU or an honest CPU (12 Dec: the old loop enabled only the CPU when no OPTIX device listed): qa/cycles_gpu.py
  import os as _o, sys as _s; _s.path.insert(0, _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), '..', 'qa')); _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
  from cycles_gpu import use_gpu; use_gpu(sc)
except Exception as _e: print('CYCLES_DEVICE_ERR', repr(_e)[:80])
sc.cycles.samples = 16; sc.render.resolution_x = RES; sc.render.resolution_y = int(RES * 9 / 16)
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
cache = os.environ.get('HDRI_CACHE', '/tmp/hdri'); os.makedirs(cache, exist_ok=True); p = os.path.join(cache, HID + '_4k.hdr')
if not os.path.exists(p):
  fj = json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/' + HID, headers={'User-Agent': 'tidewright-pipeline'}), timeout=60).read())
  open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(fj['hdri']['4k']['hdr']['url'], headers={'User-Agent': 'tidewright-pipeline'}), timeout=600).read())
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(p); nt.links.new(env.outputs[0], nt.nodes['Background'].inputs[0])
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 35
cam.rotation_euler = (math.radians(90 - PITCH), 0, math.radians(YAW))
# meter like the field shots (mean luma 0.44)
import numpy as np
tmp = OUT + '.m.png'
for _ in range(3):
  sc.render.resolution_percentage = 25; sc.render.filepath = tmp; bpy.ops.render.render(write_still=True)
  im = bpy.data.images.load(tmp); px = np.array(im.pixels[:], np.float32).reshape(-1, 4)[:, :3]; bpy.data.images.remove(im)
  lum = float((px @ np.array([0.2126, 0.7152, 0.0722])).mean()); st = max(-2, min(2, 1.6 * math.log2(0.44 / max(lum, 1e-3))))
  if abs(st) < 0.08: break
  sc.view_settings.exposure += st
os.remove(tmp); sc.render.resolution_percentage = 100; sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import camera_post
im = bpy.data.images.load(OUT); W, H = im.size; a_ = np.array(im.pixels[:], np.float32).reshape(H, W, 4)
a_[..., :3] = camera_post.apply(a_[::-1, :, :3], 1.0)[::-1]; im.pixels[:] = a_.ravel(); im.filepath_raw = OUT; im.file_format = 'PNG'; im.save()
print('HDRI_VIEW_DONE', HID, YAW, PITCH)
