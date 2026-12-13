# Real objects for judging the Unmaking look. The Unmaking had a reference implementation (timelook.unmaking) but was
# never checked against anything real. Here real photogrammetry scans (Poly Haven models, CC0) are rendered under the
# real photographed place they are seen in (Poly Haven HDRI = both the light and, via backplate.plate, the background),
# as RGBA cut-outs, so judge_looks.py can run the Unmaking front over a real object in a real place and ask the same
# questions as for the other looks: still reads as footage, striking, not a stock game look, world still readable.
#   /tmp/bpyenv/bin/python unmake_render.py EFFECTS.json OUT_DIR [res]
# Writes OUT_DIR/<model>.png (RGBA cut-out, sRGB), <model>_plate.png (same camera, no object), <model>_shadow.png
# (its shadow as a 0..1 light ratio on the plate) + objects.json.
import sys, os, json, math, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
SPEC, OUT = sys.argv[1], sys.argv[2]; RES = int(sys.argv[3]) if len(sys.argv) > 3 else 384
U = json.load(open(SPEC))['looks'].get('unmaking', {}); OBJ = U.get('objects', [])
os.makedirs(OUT, exist_ok=True); cache = os.path.expanduser('~/.cache/tw_models'); os.makedirs(cache, exist_ok=True)
import bpy, mathutils
sys.path.insert(0, os.path.join(HERE, '..', 'qa')); import cycles_gpu as CYG
import urllib.request
def hdr_file(hid, res='2k'):
  p = os.path.join(cache, hid + '_' + res + '.hdr')
  if not os.path.exists(p):
    get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'tw-pipes/1.0'}), timeout=120).read()
    info = json.loads(get('https://api.polyhaven.com/files/' + hid)); open(p + '.part', 'wb').write(get(info['hdri'][res]['hdr']['url'])); os.replace(p + '.part', p)
  return p
done = {}
for o in OBJ:
  mid, hdri = o['model'], o['hdri']; md = os.path.join(cache, mid)
  if not os.path.exists(os.path.join(md, mid + '.gltf')):
    subprocess.run([sys.executable, os.path.join(HERE, '..', 'invent', 'polyhaven.py'), mid, md], check=True)
  bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; CYG.use_gpu(sc)   # real GPU when a pod has one (qa/cycles_gpu.py logs CYCLES_DEVICE), else CPU
  sc.cycles.samples = int(U.get('samples', 48)); sc.cycles.use_denoising = True; sc.render.film_transparent = True
  sc.render.resolution_x = sc.render.resolution_y = RES; sc.view_settings.view_transform = 'AgX'
  bpy.ops.import_scene.gltf(filepath=os.path.join(md, mid + '.gltf'))
  ms = [ob for ob in sc.objects if ob.type == 'MESH']
  pts = [ob.matrix_world @ mathutils.Vector(c) for ob in ms for c in ob.bound_box]
  lo = mathutils.Vector([min(p[i] for p in pts) for i in range(3)]); hi = mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
  ctr = (lo + hi) / 2; size = max(hi - lo)
  # world: the real place's HDR (light) -- the 1k .hdr of the same HDRI the plate is cut from
  w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
  env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(hdr_file(hdri))
  mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(-o.get('yaw', 0)))
  nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0])
  nt.links.new(env.outputs[0], nt.nodes['Background'].inputs[0])
  # camera: a person photographing the object, eye a little above, object ~60 % of the frame
  fov = o.get('fov', 40); pitch = math.radians(o.get('pitch', -12)); dist = size * 0.5 / math.tan(math.radians(fov) / 2) / 0.62
  cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
  cam.data.angle = math.radians(fov); cam.data.clip_start = min(0.1, 0.02 * dist)
  d = mathutils.Vector((0, -math.cos(pitch), math.sin(pitch))); cam.location = ctr - d * dist
  cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
  # three renders, same camera: A the object alone as an RGBA cut-out; B the place with no object (the plate);
  # C the place with the object's SHADOW only (object invisible to the camera, a shadow catcher under it).
  # shadow = C / B is stored apart so the judge can fade it with what is left of the object (a vanished thing
  # leaves no shadow), and the cut-out's alpha is the object only (the catcher made the whole ground 'object')
  sc.render.filepath = os.path.join(OUT, mid + '.png'); bpy.ops.render.render(write_still=True)
  sc.render.film_transparent = False
  for ob in ms: ob.hide_render = True
  sc.render.filepath = os.path.join(OUT, mid + '_plate.png'); bpy.ops.render.render(write_still=True)
  bpy.ops.mesh.primitive_plane_add(size=size * 6, location=(ctr.x, ctr.y, lo.z)); pl = bpy.context.active_object; pl.is_shadow_catcher = True
  for ob in ms: ob.hide_render = False; ob.visible_camera = False
  sc.render.filepath = os.path.join(OUT, mid + '_shad.png'); bpy.ops.render.render(write_still=True)
  import numpy as np
  from PIL import Image
  b = np.asarray(Image.open(os.path.join(OUT, mid + '_plate.png')).convert('RGB'), np.float32) + 1; c = np.asarray(Image.open(os.path.join(OUT, mid + '_shad.png')).convert('RGB'), np.float32) + 1
  Image.fromarray((np.clip((c / b).mean(-1), 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, mid + '_shadow.png')); os.remove(os.path.join(OUT, mid + '_shad.png'))
  done[mid] = {'hdri': hdri, 'yaw': o.get('yaw', 0), 'pitch': o.get('pitch', -12), 'fov': fov}
  print('UNMAKE_OBJ', mid, flush=True)
json.dump(done, open(os.path.join(OUT, 'objects.json'), 'w'), indent=1)
