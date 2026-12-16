# BODY_HAIR (16 Dec; owner: body hair on men, "not all men", light on some women): fine hairs painted into the body
# albedo as short soft strokes that follow each region's real growth direction (down the forearm and shin, down and in
# on the chest, down the belly line), density per region x one per-person amount, so people differ.
# Amount: AMOUNT 0..1 (0 = none, ~0.3 light, ~0.7 typical man, 1 = very hairy). REGIONS 'arm:1,leg:1,chest:1,belly:1,
# hand:1,foot:1,thigh:1' scales regions. HAIR_RGB 'r,g,b' (sRGB 0-255, default near-black brown). SEED for the layout.
# Texture only (no geometry): reads at mid and close range; at field size it only darkens the limbs a little.
# Usage: blender -b -P body_hair.py -- IN.glb OUT.glb
import bpy, sys, os, json, math
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]
E = lambda k, d: os.environ.get(k, d)
AMT = float(E('AMOUNT', '0.7')); rng = np.random.default_rng(int(E('SEED', '7')))
RG = {'arm': 1.0, 'leg': 1.0, 'chest': 1.0, 'belly': 1.0, 'hand': 1.0, 'foot': 1.0, 'thigh': 1.0}
for kv in E('REGIONS', '').split(','):
  if ':' in kv: k, v = kv.split(':'); RG[k.strip()] = float(v)
hr = np.array([float(x) for x in E('HAIR_RGB', '28,20,16').split(',')]) / 255.0
hr_lin = np.where(hr <= 0.04045, hr / 12.92, ((hr + 0.055) / 1.055) ** 2.4)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
arm = next((o for o in bpy.data.objects if o.type == 'ARMATURE'), None)
body = max((o for o in bpy.data.objects if o.type == 'MESH' and any(m and m.name.startswith('skin') for m in o.data.materials)), key=lambda o: len(o.data.vertices))
me = body.data; nv = len(me.vertices); rep = {'amount': AMT}
if AMT <= 0:
  bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=True, export_morph=True, export_extras=True, export_image_format='AUTO')
  print('BODY_HAIR', OUT, json.dumps({'amount': 0})); sys.exit(0)
# body material = the most-used skin material (the GNM head has its own 'skin' texture: no body hair painted there)
from collections import Counter
cnt = Counter(p.material_index for p in me.polygons)
_sk = [i for i, m in enumerate(me.materials) if m and m.name.startswith('skin')]
_bd = [i for i in _sk if me.materials[i].name != 'skin']   # GNM head material is exactly 'skin' (denser than the body)
mi = max(_bd or _sk, key=lambda i: cnt.get(i, 0))
mat = me.materials[mi]
img = None
for n in mat.node_tree.nodes:
  if n.type == 'TEX_IMAGE' and n.image is not None and any(l.to_node.type == 'BSDF_PRINCIPLED' and l.to_socket.name == 'Base Color' for l in n.outputs['Color'].links): img = n.image
if img is None: print('BODY_HAIR no albedo'); sys.exit(1)
w, h = img.size; px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(h, w, 4)
M = np.array(body.matrix_world); co = np.empty(nv * 3); me.vertices.foreach_get('co', co); P = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
nn = np.empty(nv * 3); me.vertices.foreach_get('normal', nn); N = nn.reshape(-1, 3) @ M[:3, :3].T; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
names = [g.name for g in body.vertex_groups]; W = {}
for v in me.vertices:
  for g in v.groups: W.setdefault(names[g.group], np.zeros(nv))[v.index] = g.weight
ws = lambda *pre: sum((x for k, x in W.items() if k.startswith(pre)), np.zeros(nv))
fing = ws('thumb', 'index', 'middle', 'ring', 'pinky')
cx = float(np.median(P[:, 0]))
# density per vertex (hairs per cm^2 at AMOUNT 1) and growth direction
dens = np.zeros(nv); dirv = np.zeros((nv, 3))
def bone_dir(b):
  if arm is None or b not in arm.data.bones: return np.array((0, 0, -1.0))
  bb = arm.data.bones[b]; d = np.array((arm.matrix_world @ bb.tail_local)[:]) - np.array((arm.matrix_world @ bb.head_local)[:]); return d / (np.linalg.norm(d) + 1e-9)
for side in 'lr':
  for bn, reg, k in (('lowerarm_' + side, 'arm', 4.0), ('upperarm_' + side, 'arm', 1.0), ('calf_' + side, 'leg', 3.5), ('thigh_' + side, 'thigh', 1.8),
                     ('hand_' + side, 'hand', 1.5), ('foot_' + side, 'foot', 0.8)):
    wv = ws(bn); dens += wv * k * RG.get(reg, 1); dirv += wv[:, None] * bone_dir(bn)[None, :]
# hands: only the back of the hand and the first finger joints' backs; feet: only the top
dens -= ws('hand') * 3.5 * (N[:, 2] < 0.2) * 0   # (orientation varies with the rest pose; handled by the palm mask below)
dens *= (1 - np.clip(fing * 1.5, 0, 1))
# chest and belly line (front only): chest round the sternum and pecs, belly a narrow line to the navel and below
sp3, sp1, pel = ws('spine_03'), ws('spine_01'), ws('pelvis')
front = np.clip((-N[:, 1] - 0.2) / 0.5, 0, 1)
zc_ = np.percentile(P[sp3 > 0.5, 2], 85) if (sp3 > 0.5).any() else P[:, 2].max()   # stop below the collarbones
chest = sp3 * front * np.exp(-((P[:, 0] - cx) / 0.075) ** 2) * np.clip((zc_ - P[:, 2]) / 0.04, 0, 1) * 6.0 * RG['chest']
belly = (sp1 + ws('spine_02') * 0.6 + pel * 0.8) * front * np.exp(-((P[:, 0] - cx) / 0.025) ** 2) * 8.0 * RG['belly']
dens += chest + belly
dc = np.stack([-(P[:, 0] - cx) * 4, np.zeros(nv), -np.ones(nv)], 1); dc /= np.linalg.norm(dc, axis=1, keepdims=True)
dirv += (chest + belly)[:, None] * dc
dirv /= np.linalg.norm(dirv, axis=1, keepdims=True) + 1e-9
# no hair on palms/soles/inner wrist: faces whose normal points the way the palm does (UV palm mask if present)
pm_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'palm_uvmask.png')
pm = None
if os.path.exists(pm_path):
  from PIL import Image as _I; pm = np.asarray(_I.open(pm_path).convert('L').resize((w, h)), np.float32)[::-1] / 255.0
dens *= AMT
# strokes per face
uvl = me.uv_layers.active.data; Dk = np.zeros((h, w), np.float32); nst = 0
L3 = {'arm': 0.009, 'leg': 0.010}
for p in me.polygons:
  if p.material_index != mi: continue
  vi = list(p.vertices); li = list(p.loop_indices)
  dv = dens[vi].mean()
  if dv < 0.05: continue
  for t in range(1, len(vi) - 1):
    a, b, c = vi[0], vi[t], vi[t + 1]; ua, ub, uc = (np.array(uvl[li[k]].uv[:]) for k in (0, t, t + 1))
    e1, e2 = P[b] - P[a], P[c] - P[a]; ar = 0.5 * np.linalg.norm(np.cross(e1, e2)) * 1e4   # cm^2
    lam = dv * ar; n = rng.poisson(lam)
    if n == 0: continue
    E3 = np.stack([e1, e2], 1); EU = np.stack([ub - ua, uc - ua], 1)
    pinv = np.linalg.pinv(E3)
    d3 = dirv[[a, b, c]].mean(0); d3 = d3 - N[a] * d3.dot(N[a]); d3 /= np.linalg.norm(d3) + 1e-9
    for _ in range(n):
      r1, r2 = rng.random(2)
      if r1 + r2 > 1: r1, r2 = 1 - r1, 1 - r2
      uv0 = ua + r1 * (ub - ua) + r2 * (uc - ua)
      if pm is not None and pm[int(np.clip(uv0[1] * h, 0, h - 1)), int(np.clip(uv0[0] * w, 0, w - 1))] > 0.3: continue
      ang = rng.normal(0, 0.3); ln = rng.uniform(0.006, 0.015)
      ax = np.cross(N[a], d3); dd = d3 * math.cos(ang) + ax * math.sin(ang)
      duv = EU @ (pinv @ (dd * ln))
      steps = max(2, int(np.hypot(duv[0] * w, duv[1] * h) * 1.5))
      tt = np.linspace(0, 1, steps); curl = rng.normal(0, 0.15)
      xs = (uv0[0] + duv[0] * tt + duv[1] * curl * tt * tt) * w; ys = (uv0[1] + duv[1] * tt - duv[0] * curl * tt * tt) * h
      xi = np.clip(xs.astype(int), 0, w - 1); yi = np.clip(ys.astype(int), 0, h - 1)
      op = rng.uniform(0.18, 0.42) * (1 - 0.6 * tt)   # tapers to the tip
      np.maximum.at(Dk, (yi, xi), op.astype(np.float32)); nst += 1
rep['strokes'] = nst
# soften by a fraction of a texel (a hair is thinner than one), then lay the hair colour over the skin
k = np.array([0.25, 0.5, 0.25], np.float32)
Dk = np.apply_along_axis(lambda r: np.convolve(r, k, 'same'), 1, Dk); Dk = np.apply_along_axis(lambda r: np.convolve(r, k, 'same'), 0, Dk)
Dk = np.clip(Dk * 1.3, 0, 0.75)
px[..., :3] = px[..., :3] * (1 - Dk[..., None]) + hr_lin[None, None, :] * Dk[..., None]
img.pixels.foreach_set(px.ravel()); img.pack()
rep['texels'] = int((Dk > 0.05).sum())
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=True, export_morph=True, export_extras=True, export_image_format='AUTO')
print('BODY_HAIR', OUT, json.dumps(rep))
