# Straighten a scan's turned head BEFORE rigging (face/skin thread, 20 Dec). Ama's scan (HSR0102-Body-042) looks 33 deg
# to her side. scan_rig.py corrected that by turning the fitted skeleton's neck/head (RIG_HEAD_YAW) and unposing the
# scan through it: the neck skin then had to swing 33 deg between two bones, stretched past the cut limits and tore into
# shards under the chin (later swapped for the plain backing neck: pale patch + ledge at the jaw).
# Here the turn is taken out of the scan surface itself with a smooth twist field, the way a real neck turns: full turn
# for the head and hair above a tilted jaw plane (under the chin in front, the nape behind), fading to none over the
# neck down to the collar, and only near the neck axis below that plane (shoulders and the tee stay). The surface is
# continuous, so nothing tears; then scan_rig.py runs with RIG_HEAD_YAW=0 and RIG_REST=neck_01,Head.
#   blender -b -P scan_neck.py -- SCAN.glb FIT.json OUT.glb ANGLE_DEG [LM3D.json]
# LM3D.json: MediaPipe face landmarks raycast onto the scan (list of 478 [x,y,z]); gives the chin (152) and the face
# direction (eye corners 33/263). Without it the chin/nose come from the geometry (hair in front can fool that).
# env: NECK_FADE_CM (6) fade height below the jaw plane, NECK_R_CM (10,16) radial fade below the plane
import bpy, sys, os, json, math
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; IN, FJ, OUT, ANG = A[0], A[1], A[2], float(A[3])
E = lambda k, d: os.environ.get(k, d)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
o = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices)); m = o.data
M = np.array(o.matrix_world); Mi = np.linalg.inv(M)
P = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', P); P = P.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
fj = json.load(open(FJ)); hj = np.array(fj['scan_joints']['Head']); nj = np.array(fj['scan_joints']['neck_01'])
# face direction: the nose = frontmost point of the face band, seen from the head joint
LM = json.load(open(A[4])) if len(A) > 4 else None
if LM:
  e = np.array(LM[263]) - np.array(LM[33]); ex = e[:2] / np.linalg.norm(e[:2]); f = np.array([ex[1], -ex[0]])
  s = (P[:, :2] - hj[:2]) @ f; cp = np.array(LM[152]); chin = float(cp[2]); s_chin = float((cp[:2] - hj[:2]) @ f)
else:
  band = (P[:, 2] > hj[2] - 0.02) & (P[:, 2] < hj[2] + 0.06) & (np.linalg.norm(P[:, :2] - hj[:2], axis=1) < 0.16)
  nose = P[band][np.argmin(P[band][:, 1])]
  f = nose[:2] - hj[:2]; f /= np.linalg.norm(f)
  s = (P[:, :2] - hj[:2]) @ f                                     # forward distance from the head joint
  # chin: lowest point well ahead of the head joint, above the neck base
  fr = (s > 0.05) & (P[:, 2] > nj[2]) & (P[:, 2] < hj[2]) & (np.abs((P[:, :2] - hj[:2]) @ np.array([-f[1], f[0]])) < 0.03)
  chin = float(np.percentile(P[fr, 2], 1)); s_chin = float(np.percentile(s[fr], 90))
z_nape = hj[2] - 0.03; s_nape = -0.06
zp = chin - 0.005 + (s - s_chin) * (z_nape - (chin - 0.005)) / (s_nape - s_chin)
zp = np.minimum(zp, hj[2] - 0.01)                               # never above the skull base behind
FD = float(E('NECK_FADE_CM', '6')) / 100
u = np.clip((P[:, 2] - (zp - FD)) / FD, 0, 1); t = u * u * (3 - 2 * u)
r = np.linalg.norm(P[:, :2] - (hj[:2] + nj[:2]) / 2, axis=1)
r0, r1 = [float(x) / 100 for x in E('NECK_R_CM', '10,16').split(',')]
rv = np.clip((r - r0) / (r1 - r0), 0, 1); rf = 1 - rv * rv * (3 - 2 * rv)
t = np.where(P[:, 2] >= zp, 1.0, t * (rf if E('NECK_RADIAL', '0') == '1' else 1.0))   # radial fade breaks continuity at the plane: off by default
ax = (hj[:2] + nj[:2]) / 2
a = np.radians(ANG) * t; c, sn = np.cos(a), np.sin(a)
d = P[:, :2] - ax
P2 = P.copy(); P2[:, 0] = ax[0] + c * d[:, 0] - sn * d[:, 1]; P2[:, 1] = ax[1] + sn * d[:, 0] + c * d[:, 1]
L = np.c_[P2, np.ones(len(P2))] @ Mi.T
m.vertices.foreach_set('co', L[:, :3].ravel()); m.update()
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='AUTO')
print('SCAN_NECK', OUT, json.dumps({'chin_z': round(chin, 3), 'head_z': round(float(hj[2]), 3), 's_chin': round(s_chin, 3),
      'face_dir_deg': round(math.degrees(math.atan2(f[0], -f[1])), 1), 'full': int((t > 0.999).sum()), 'partial': int(((t > 0.001) & (t < 0.999)).sum())}))
