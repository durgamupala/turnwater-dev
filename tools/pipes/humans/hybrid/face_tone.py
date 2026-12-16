# Face tone and depth from the person's own scan (Duet 16 Dec, CPU, flag FACE_TONE). Wavecairn: Ama's face reads dark,
# grey and flat next to her scan. Her face skin is the GNM head's mixed donor skin (gnm_skin_mix.py), whose mean tone
# was matched to her, but not her face's contrast or warmth: the donors' features average out, so the light on her
# forehead, nose and cheekbones and the depth around her eyes and mouth go soft, and the mix drifts toward grey.
# The scan face itself is in the base body's albedo (fit_scan.py bakes the scan onto the MakeHuman UVs). This reads
# both faces in the same region (front of the head, chin to brow, so no hair) and moves the GNM skin toward the scan:
#   - the mean colour (luminance and warmth), over the whole head skin, so neck and ears stay in step with the face;
#   - the luminance contrast and the colour spread (saturation), inside the GNM face mask only (feathered).
# Robust stats (5-95 % luminance trim) keep eyes, brows and stray hair out. FACE_TONE_AMT (1.0) scales it all.
#   blender -b -P face_tone.py -- W_bl.glb BASE_bl.glb OUT_bl.glb
import bpy, sys, os, json
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; IN, REF, OUT = A[:3]
AMT = float(os.environ.get('FACE_TONE_AMT', '1.0'))
HERE = os.path.dirname(os.path.abspath(__file__))

def img_of(mat):
  if not (mat and mat.node_tree): return None
  bs = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
  if bs is None or not bs.inputs['Base Color'].is_linked: return None
  n = bs.inputs['Base Color'].links[0].from_node
  while n.type != 'TEX_IMAGE' and n.inputs and any(i.is_linked for i in n.inputs):   # through a mix or a gamma node
    n = next(i for i in n.inputs if i.is_linked).links[0].from_node
  return n.image if n.type == 'TEX_IMAGE' else None

def pix(im):
  w, h = im.size; _a = np.empty(w * h * im.channels, np.float32); im.pixels.foreach_get(_a); return _a.reshape(h, w, im.channels)[..., :3]

def face_samples(ob, mi_ok):
  """texel UVs at the front of the head, chin to brow: (u, v) of every loop on a face vertex"""
  arm = ob.find_armature() or next((o for o in bpy.data.objects if o.type == 'ARMATURE'), None)
  me = ob.data; W = ob.matrix_world; R = W.to_3x3()
  P = np.array([tuple(W @ v.co) for v in me.vertices]); Nn = np.array([tuple((R @ v.normal).normalized()) for v in me.vertices])
  if arm is not None and 'Head' in arm.data.bones:
    hb = arm.data.bones['Head']; z0 = (arm.matrix_world @ hb.head_local).z; z1 = (arm.matrix_world @ hb.tail_local).z
  else:
    z1 = P[:, 2].max(); z0 = z1 - 0.24
  zl, zh = z0 - 0.05 * (z1 - z0), z0 + 0.55 * (z1 - z0)   # chin .. brow (the bone runs from the skull base to the crown)
  front = Nn[:, 1] < -0.45   # MakeHuman and GNM both face -Y at rest
  ok_v = front & (P[:, 2] > zl) & (P[:, 2] < zh)
  uv = me.uv_layers.active.data; out = []
  for p in me.polygons:
    if p.material_index not in mi_ok: continue
    for li in p.loop_indices:
      if ok_v[me.loops[li].vertex_index]: out.append(tuple(uv[li].uv))
  return np.array(out)

def sample(img, uv):
  h, w, _ = img.shape; x = np.clip((uv[:, 0] % 1) * w, 0, w - 1).astype(int); y = np.clip((uv[:, 1] % 1) * h, 0, h - 1).astype(int)
  return img[y, x]

def ycc(c):   # BT.601 on the stored (sRGB-encoded) values
  y = c @ np.array([0.299, 0.587, 0.114]); return np.stack([y, (c[..., 2] - y) * 0.564, (c[..., 0] - y) * 0.713], -1)
def rgb(q):
  y, cb, cr = q[..., 0], q[..., 1] / 0.564, q[..., 2] / 0.713; r = cr + y; b = cb + y; g = (y - 0.299 * r - 0.114 * b) / 0.587
  return np.stack([r, g, b], -1)

def stats(c):
  q = ycc(c); lo, hi = np.percentile(q[:, 0], [5, 95]); q = q[(q[:, 0] >= lo) & (q[:, 0] <= hi)]
  return {'n': len(q), 'mean': q.mean(0), 'sd': q.std(0) + 1e-4}

# ---- reference: the scan face on the base body
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=REF)
rb = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
rmi = {i for i, m in enumerate(rb.data.materials) if img_of(m) is not None}
rim = max({img_of(rb.data.materials[i]) for i in rmi}, key=lambda im: im.size[0] * im.size[1])
rmi = {i for i in rmi if img_of(rb.data.materials[i]) == rim}
S_ref = stats(sample(pix(rim), face_samples(rb, rmi)))

# ---- the figure: its head skin is the skin material whose faces sit highest
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
ms = [o for o in bpy.data.objects if o.type == 'MESH' and not any(k in o.name.lower() for k in ('hair', 'strand', 'wear', 'sandal', 'thread', 'eye'))]
cand = []
for o in ms:
  me = o.data; zs = {}
  for p in me.polygons: zs.setdefault(p.material_index, []).append((o.matrix_world @ p.center).z)
  for mi, z in zs.items():
    im = img_of(me.materials[mi]) if mi < len(me.materials) else None
    if im is not None and len(z) > 500: cand.append((float(np.mean(z)), o, mi, im))
if not cand: print('FACE_TONE', json.dumps({'skipped': 'no textured skin'})); sys.exit(0)
_, hob, hmi, him = max(cand, key=lambda c: c[0])
G = pix(him); S_fig = stats(sample(G, face_samples(hob, {hmi})))
if S_ref['n'] < 200 or S_fig['n'] < 200: print('FACE_TONE', json.dumps({'skipped': 'too few face texels', 'ref': S_ref['n'], 'fig': S_fig['n']})); sys.exit(0)

# ---- move the GNM skin toward the scan face
h, w, _ = G.shape
mpath = os.path.join(HERE, 'gnm_face_uvmask.png'); fm = np.zeros((h, w), np.float32)
if os.path.exists(mpath):
  from PIL import Image, ImageFilter
  mk = Image.open(mpath).convert('L').resize((w, h)).filter(ImageFilter.GaussianBlur(w / 64))
  fm = np.array(mk, dtype=np.float32)[::-1] / 255.0   # PNG rows top-down, Blender pixels bottom-up
q = ycc(G); m_f, m_r, s_f, s_r = S_fig['mean'], S_ref['mean'], S_fig['sd'], S_ref['sd']
k_y = float(np.clip(s_r[0] / s_f[0], 0.85, 1.7)); k_c = np.clip(s_r[1:] / s_f[1:], 0.8, 1.6)
if s_f[0] < 0.01: k_y, k_c = 1.0, np.ones(2)   # a flat untextured head: tone only, no contrast to scale
qn = q.copy()
qn[..., 0] = q[..., 0] + (m_r[0] - m_f[0]) + fm * (k_y - 1) * (q[..., 0] - m_f[0])
qn[..., 1:] = q[..., 1:] + (m_r[1:] - m_f[1:]) + fm[..., None] * (k_c - 1) * (q[..., 1:] - m_f[1:])
out = np.clip(G + AMT * (rgb(qn) - G), 0, 1)
px = np.empty(w * h * him.channels, np.float32); him.pixels.foreach_get(px); px = px.reshape(h, w, him.channels); px[..., :3] = out
him.pixels.foreach_set(px.ravel()); him.pack()
rep = {'ref_mean': [round(float(x), 3) for x in m_r], 'fig_mean': [round(float(x), 3) for x in m_f],
       'ref_sd': [round(float(x), 3) for x in s_r], 'fig_sd': [round(float(x), 3) for x in s_f],
       'contrast_k': round(k_y, 2), 'chroma_k': [round(float(x), 2) for x in k_c], 'amt': AMT, 'image': him.name, 'texels': [S_ref['n'], S_fig['n']]}
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True)
print('FACE_TONE', OUT, json.dumps(rep))
