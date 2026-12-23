"""LOD1 facade bake (round 7, review batch24): render each LOD0 facade orthographically as unlit albedo and pack the
renders into one per-house facade texture, so the LOD1 quads carry exactly what LOD0 shows (colours, jambs,
pilasters, shutters, curtains, shop front, sign) by construction - no hand-built LOD1 look.

  python3 bake_facades.py -- LOD0.glb FRAMES.json OUT_PNG OUT_JSON [SIZE]

FRAMES.json (written by town_house.py at LOD0): per face its outward normal, its in-plane u axis, the plane offset,
the u / z extent to capture. The camera sits CLIP m in front of the wall looking in, so only what is within CLIP of
the wall plane is captured (the awning canvas, the eaves gutter and the far steps stay 3D on the LOD1 mesh)."""
import bpy, sys, os, json, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import albedo_view as AV
CLIP = 0.3; PAD = 4
A = sys.argv[sys.argv.index('--') + 1:]; G, FR, OPNG, OJS = A[:4]; SIZE = int(A[4]) if len(A) > 4 else 2048
F = json.load(open(FR))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=G); AV.albedo_materials()
faces = F['faces']
# shelf-pack the face rects (metres) into SIZE x SIZE at the largest px/m that fits
def pack(s):
  x = y = sh = 0; out = {}
  for k in sorted(faces, key=lambda k: -(faces[k]['z1'] - faces[k]['z0'])):
    f = faces[k]; w = int(math.ceil((f['u1'] - f['u0']) * s)) + PAD; h = int(math.ceil((f['z1'] - f['z0']) * s)) + PAD
    if x + w > SIZE: x = 0; y += sh; sh = 0
    if y + h > SIZE or w > SIZE: return None
    out[k] = (x, y, w - PAD, h - PAD); x += w; sh = max(sh, h)
  return out
lo, hi = 1.0, 400.0
for _ in range(30):
  mid = (lo + hi) / 2
  if pack(mid): lo = mid
  else: hi = mid
s = lo; P = pack(s)
cam = bpy.data.objects.new('bake_cam', bpy.data.cameras.new('bake_cam')); bpy.context.scene.collection.objects.link(cam)
cam.data.type = 'ORTHO'; bpy.context.scene.camera = cam
from PIL import Image
sheet = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0)); tmp = os.path.splitext(OPNG)[0] + '_face.png'
for k, f in faces.items():
  x, y, w, h = P[k]; N = Vector(f['N']); U = Vector(f['U']); Z = Vector((0, 0, 1))
  uc, zc = (f['u0'] + f['u1']) / 2, (f['z0'] + f['z1']) / 2; W_, H_ = f['u1'] - f['u0'], f['z1'] - f['z0']
  sc = AV.unlit_scene(w, h)
  cam.location = N * (f['half'] + CLIP) + U * uc + Z * zc
  cam.rotation_euler = (-N).to_track_quat('-Z', 'Y').to_euler()
  cam.data.ortho_scale = max(W_, H_); cam.data.clip_start = 0.001; cam.data.clip_end = CLIP + f['depth']
  cam.data.sensor_fit = 'AUTO'
  sc.render.filepath = tmp; bpy.ops.render.render(write_still=True)
  im = Image.open(tmp).convert('RGBA')
  # fill transparent pixels (through open sky above the gable, gaps) with the nearest wall colour, so mip / bilinear
  # sampling at the quad edges never pulls in black
  sheet.paste(im, (x, y))
os.remove(tmp)
# bleed: dilate the opaque pixels into the transparent ones a few times
import numpy as np
a = np.asarray(sheet).astype(np.float32)
for _ in range(8):
  al = a[..., 3:4] > 0
  acc = np.zeros_like(a[..., :3]); cnt = np.zeros(a.shape[:2] + (1,), np.float32)
  for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
    sh_ = np.roll(np.roll(a, dy, 0), dx, 1); m_ = sh_[..., 3:4] > 0
    acc += sh_[..., :3] * m_; cnt += m_
  fill = (~al) & (cnt > 0)
  a[..., :3] = np.where(fill, acc / np.maximum(cnt, 1), a[..., :3]); a[..., 3:4] = np.where(fill, 255.0, a[..., 3:4])
Image.fromarray(np.clip(a[..., :3], 0, 255).astype(np.uint8)).save(OPNG)
json.dump({'size': SIZE, 'px_per_m': round(s, 2), 'clip_m': CLIP, 'faces': {k: dict(faces[k], rect=P[k]) for k in faces}}, open(OJS, 'w'), indent=1)
print('FACADE_BAKE', OPNG, 'px/m %.1f' % s, ' '.join('%s:%dx%d' % (k, P[k][2], P[k][3]) for k in P))
