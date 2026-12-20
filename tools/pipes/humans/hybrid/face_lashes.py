# Eyelashes for a scanned face (face/skin thread, 20 Dec). Scans carry no lashes (too thin to reconstruct): the lid
# edge reads as a painted line and the eye as a doll's in a close-up. Lashes are grown from the lid margin found by
# MediaPipe landmarks raycast onto the rigged figure (LM3D json, rest pose): upper lid ~ULASH per eye, curling out
# and up, longest at the outer third; lower lid sparse and short. Each lash is a tapered ribbon (2 tris per segment,
# faces the camera-ish forward axis), one mesh '<id>_lashes', 100% Head weight, dark brown-black, slightly glossy.
#   blender -b -P face_lashes.py -- IN_bl.glb LM3D.json OUT_bl.glb [ID]
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; IN, LMJ, OUT = A[:3]; ID = A[3] if len(A) > 3 else 'ama'
E = lambda k, d: os.environ.get(k, d)
NU, NL = int(E('ULASH', '70')), int(E('LLASH', '30')); LU, LL = float(E('LASH_MM', '9')) / 1000, float(E('LLASH_MM', '4.5')) / 1000
rng = np.random.default_rng(3)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
L = json.load(open(LMJ)); P = lambda i: np.array(L[i])
UP = {'r': [33, 246, 161, 160, 159, 158, 157, 173, 133], 'l': [263, 466, 388, 387, 386, 385, 384, 398, 362]}
LO = {'r': [33, 7, 163, 144, 145, 153, 154, 155, 133], 'l': [263, 249, 390, 373, 374, 380, 381, 382, 362]}
eyes = (P(33) + P(263)) / 2; right = P(263) - P(33); right /= np.linalg.norm(right)
fwd = np.cross(right, [0, 0, 1]); fwd /= np.linalg.norm(fwd)          # face forward (-Y at rest)
if fwd[1] > 0: fwd = -fwd
up = np.cross(fwd, right); up /= np.linalg.norm(up)
if up[2] < 0: up = -up
def polyline(idx):
  pts = np.array([P(i) for i in idx]); seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); s = np.r_[0, np.cumsum(seg)]
  return pts, s / s[-1]
verts, faces, cols = [], [], []
def lash(root, d_out, d_up, length, curl, width):
  n = 5; prev = None; side = np.cross(fwd, d_up + d_out * 0.3); side /= np.linalg.norm(side) + 1e-9
  for k in range(n + 1):
    t = k / n; ang = curl * t
    dirv = d_out * math.cos(ang) + d_up * math.sin(ang); p = root + dirv * length * t * 0.98 + d_up * length * 0.12 * t * t
    w = width * (1 - 0.85 * t); a = p - side * w; b = p + side * w
    verts.extend([a, b]); i = len(verts) - 2
    if prev is not None: faces.append((prev, prev + 1, i + 1, i))
    prev = i
for e in ('r', 'l'):
  pts, s = polyline(UP[e]); outer = 0 if e == 'r' else 0      # index 0 = outer corner (33 / 263)
  for j in range(NU):
    t = rng.uniform(0.04, 0.97); p = np.array([np.interp(t, s, pts[:, k]) for k in range(3)])
    p = p + fwd * 0.0006 - up * 0.0003                          # on the lid margin, just in front of the eyeball
    lat = (pts[0] - pts[-1]); lat /= np.linalg.norm(lat)        # toward the outer corner
    ln = LU * (0.55 + 0.45 * math.sin(math.pi * min(1, (1 - t) * 1.25 + 0.1))) * rng.uniform(0.8, 1.1)
    d_out = fwd + lat * (0.5 * (1 - t) - 0.1) + rng.normal(0, 0.08, 3); d_out /= np.linalg.norm(d_out)
    lash(p, d_out, up, ln, math.radians(rng.uniform(float(E('LASH_CURL_LO', '28')), float(E('LASH_CURL_HI', '45')))), float(E('LASH_W_MM', '0.07')) / 1000)
  pts, s = polyline(LO[e])
  for j in range(NL):
    t = rng.uniform(0.08, 0.85); p = np.array([np.interp(t, s, pts[:, k]) for k in range(3)]) + fwd * 0.0005 + up * 0.0002
    d_out = fwd + rng.normal(0, 0.1, 3); d_out /= np.linalg.norm(d_out)
    lash(p, d_out, -up, LL * rng.uniform(0.6, 1.1), math.radians(rng.uniform(20, 40)), float(E('LASH_W_MM', '0.07')) / 1500)
me = bpy.data.meshes.new(ID + '_lashes'); me.from_pydata([Vector(v) for v in verts], [], faces); me.update()
ob = bpy.data.objects.new(ID + '_lashes', me); bpy.context.scene.collection.objects.link(ob)
mat = bpy.data.materials.new('lashes'); mat.use_nodes = True; b = mat.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (0.012, 0.009, 0.007, 1); b.inputs['Roughness'].default_value = 0.45
me.materials.append(mat); mat.use_backface_culling = False
ob.parent = arm; vg = ob.vertex_groups.new(name='Head'); vg.add(list(range(len(verts))), 1.0, 'REPLACE')
mod = ob.modifiers.new('arm', 'ARMATURE'); mod.object = arm
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_skins=True, export_image_format='AUTO')
print('FACE_LASHES', OUT, json.dumps({'lashes': NU * 2 + NL * 2, 'verts': len(verts), 'tris': 2 * len(faces)}))
