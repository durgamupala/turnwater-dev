# Skin that reads as skin, not wax (Duet, 15 Dec, CPU, flag SKIN_REAL). Ama's W render still reads waxy after the
# pores and regional gloss of skin_detail.py and the tone mottle of skin_mottle.py. What a figure painter adds next is
# colour and sheen that follow the BODY, not the texture: (1) the knees, elbows, knuckles, ankle bones and toe tops
# are darker and warmer where the skin is folded and rubbed (on deep skin clearly darker, on fair skin redder);
# (2) palms and soles are lighter and pinker than the back of the hand and foot (strong on deep skin: one of the first
# things a real photo shows); (3) thin parts (fingers, toes) glow warmer where light scatters through them, a cheap
# baked stand-in for subsurface scattering, which glTF cannot carry; (4) the sheen varies: shins, collarbones and
# shoulder tops catch light, knees, elbows, palms and soles are dry and matte, and over the whole body the sheen
# breaks up at 1-3 cm instead of one even film.
# Fields are built per vertex from the rig (joint positions, facing, bone weights) and rasterised into the body's UV
# layout, then applied to its albedo and its glTF metallicRoughness map (made from the BSDF values when the body
# has none). Head (GNM face texture) is left alone.
#   blender -b -P skin_real.py -- IN.glb OUT.glb [--amt 1.0]       (env SKIN_REAL_AMT)
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]
def opt(k, d):
  if k in A: i = A.index(k); v = A[i + 1]; del A[i:i + 2]; return v
  return d
AMT = float(opt('--amt', os.environ.get('SKIN_REAL_AMT', '1.0'))); IN, OUT = A[:2]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
ms = [o for o in bpy.data.objects if o.type == 'MESH']
body = max((o for o in ms if any(m and m.name.lower().startswith('skin') for m in o.data.materials)), key=lambda o: len(o.data.vertices), default=None)
if body is None: print('SKIN_REAL', OUT, json.dumps({'skipped': 'no skin material'})); sys.exit(0)
arm = body.find_armature() or next(o for o in bpy.data.objects if o.type == 'ARMATURE')
me = body.data; me.calc_loop_triangles()
skin_mi = {i for i, m in enumerate(me.materials) if m and m.name.lower().startswith('skin')}
mat = me.materials[min(skin_mi)]; nt = mat.node_tree; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
B = arm.data.bones; Mw = arm.matrix_world; Bw = body.matrix_world
J = lambda n: np.array((Mw @ B[n].head_local)[:])
P = np.array([(Bw @ v.co)[:] for v in me.vertices]); N = np.array([(Bw.to_3x3() @ v.normal).normalized()[:] for v in me.vertices])
nv = len(P); names = [g.name for g in body.vertex_groups]
Wt = np.zeros((nv, len(names)), np.float32)
for v in me.vertices:
  for g in v.groups: Wt[v.index, g.group] = g.weight
def wsum(pred): ix = [i for i, n in enumerate(names) if pred(n)]; return Wt[:, ix].sum(1) if ix else np.zeros(nv)
head = wsum(lambda n: n.lower() in ('head',) or n.lower().startswith(('eye', 'jaw', 'tongue')))
skin = np.zeros(nv, bool)
for p in me.polygons:
  if p.material_index in skin_mi: skin[list(p.vertices)] = True
keep = skin & (head < 0.5)
def nzv(v): v = np.asarray(v, float); return v / max(1e-9, np.linalg.norm(v))
def blob(c, fac, sig, gate=0.15):
  d = np.linalg.norm(P - c, axis=1); g = np.exp(-0.5 * (d / sig) ** 2)
  t = np.clip((N @ nzv(fac) - gate) / 0.4, 0, 1); return g * t * t * (3 - 2 * t)
FWD, UP, BACK = np.array((0, -1, 0.)), np.array((0, 0, 1.)), np.array((0, 1, 0.))
dark = np.zeros(nv); shine = np.zeros(nv); matte = np.zeros(nv)
for sd, s in (('l', 1), ('r', -1)):
  lat = np.array((s, 0, 0.))
  if 'calf_' + sd in B:
    K, Aj = J('calf_' + sd), J('foot_' + sd); u = nzv(Aj - K)
    dark += 1.0 * blob(K + u * 0.01, FWD, 0.035) + 0.6 * blob(Aj, lat, 0.018) + 0.6 * blob(Aj, -lat, 0.018)
    matte += blob(K + u * 0.01, FWD, 0.04)
    shine += blob(K + u * 0.20, FWD, 0.07, 0.3)                       # shin
    if 'ball_' + sd in B: dark += 0.7 * blob(J('ball_' + sd), UP, 0.022)   # toe tops
  if 'lowerarm_' + sd in B:
    E = J('lowerarm_' + sd); dark += 0.9 * blob(E, BACK + UP * 0.3, 0.03); matte += blob(E, BACK + UP * 0.3, 0.035)
    for f in ('index', 'middle', 'ring', 'pinky'):
      for j in ('01', '02'):
        bn = '%s_%s_%s' % (f, j, sd)
        if bn in B: dark += (0.8 if j == '01' else 0.5) * blob(J(bn), UP, 0.011)
  if 'clavicle_' + sd in B:
    C0, C1 = J('clavicle_' + sd), J('upperarm_' + sd)
    shine += blob((C0 + C1) / 2, FWD + UP * 0.6, 0.04) + 0.8 * blob(C1 + UP * 0.03, UP, 0.05)   # collarbone, shoulder top
dark = np.clip(dark, 0, 1) * keep; shine = np.clip(shine, 0, 1) * keep
hand = wsum(lambda n: n.startswith(('hand_', 'index', 'middle', 'ring', 'pinky', 'thumb')))
foot = wsum(lambda n: n.startswith(('foot_', 'ball_')))
down = np.clip((-N[:, 2] - 0.25) / 0.45, 0, 1)                          # rest: palms and soles face down
palm = np.clip((hand + foot) * down, 0, 1) * keep
thin = np.clip(wsum(lambda n: n.startswith(('index', 'middle', 'ring', 'pinky', 'thumb')) and not n.endswith(('_01_l', '_01_r'))) + 0.7 * wsum(lambda n: n.startswith('ball_')), 0, 1) * keep
matte = np.clip(matte + palm, 0, 1) * keep
# ---- rasterise per-vertex fields into UV space
uvl = me.uv_layers.active.data
S = 1024; F = np.stack([dark, palm, thin, shine, matte], 1).astype(np.float32); K_ = F.shape[1]
acc = np.zeros((S, S, K_), np.float32); cov = np.zeros((S, S), np.float32)
for t in me.loop_triangles:
  uv = np.array([uvl[l].uv[:] for l in t.loops]) * S; vi = list(t.vertices)
  x0, y0 = np.floor(uv.min(0)).astype(int); x1, y1 = np.ceil(uv.max(0)).astype(int)
  x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, S - 1), min(y1, S - 1)
  if x1 < x0 or y1 < y0: continue
  xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
  a, b, c = uv; den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
  if abs(den) < 1e-12: continue
  l0 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / den; l1 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / den; l2 = 1 - l0 - l1
  m = (l0 >= -0.02) & (l1 >= -0.02) & (l2 >= -0.02)
  if not m.any(): continue
  val = l0[m, None] * F[vi[0]] + l1[m, None] * F[vi[1]] + l2[m, None] * F[vi[2]]
  yy = (ys[m] - 0.5).astype(int); xx = (xs[m] - 0.5).astype(int)   # image rows from the bottom (Blender pixels)
  acc[yy, xx] = val; cov[yy, xx] = 1
for _ in range(12):   # spread past the island edges so bilinear lookups at seams read the right value
  z = cov == 0
  if not z.any(): break
  sa = np.zeros_like(acc); sc_ = np.zeros_like(cov)
  for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
    sa += np.roll(acc * cov[..., None], (dy, dx), (0, 1)); sc_ += np.roll(cov, (dy, dx), (0, 1))
  f_ = z & (sc_ > 0); acc[f_] = sa[f_] / sc_[f_, None]; cov[f_] = 1
_f = np.fft.fftfreq(S)
def blur(x, s):
  g = np.exp(-2 * (np.pi * s) ** 2 * (_f[:, None] ** 2 + _f[None, :] ** 2)); return np.real(np.fft.ifft2(np.fft.fft2(x) * g)).astype(np.float32)
for k in range(K_): acc[..., k] = blur(acc[..., k], 1.5)
# ---- textures (make them from the BSDF values when the body has none)
def linked_img(sock):
  if not sock.is_linked: return None, None
  n = sock.links[0].from_node
  while n.type != 'TEX_IMAGE' and n.inputs and any(i.is_linked for i in n.inputs): n = next(i for i in n.inputs if i.is_linked).links[0].from_node
  return (n, n.image) if n.type == 'TEX_IMAGE' else (None, None)
def up(x, R):   # 1024 field -> R x R, bilinear
  if R == S: return x
  from PIL import Image
  return np.stack([np.asarray(Image.fromarray(x[..., k]).resize((R, R), Image.BILINEAR)) for k in range(x.shape[-1])], -1)
an, aim = linked_img(bs.inputs['Base Color'])
if aim is None:
  R = 2048; c = np.array(bs.inputs['Base Color'].default_value[:3]); c = np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
  Al = np.ones((R, R, 4), np.float32); Al[..., :3] = c; aim = bpy.data.images.new('skin_real_albedo', R, R, alpha=True)
  an = nt.nodes.new('ShaderNodeTexImage'); an.image = aim; nt.links.new(an.outputs['Color'], bs.inputs['Base Color']); made_a = True
else:
  R = aim.size[0]; Al = np.array(aim.pixels[:], np.float32).reshape(aim.size[1], aim.size[0], 4); made_a = False
Fa = up(acc, Al.shape[0]) if Al.shape[0] == Al.shape[1] else up(acc, Al.shape[0])
rgb = Al[..., :3]; on = Fa[..., 0] + Fa[..., 1] + Fa[..., 2] > 1e-3
Lm = float(np.median((rgb @ np.array([0.2126, 0.7152, 0.0722]))[on])) if on.any() else 0.4   # sRGB luminance of the skin
deep = float(np.clip((0.55 - Lm) / 0.25, 0, 1))
dk = Fa[..., 0:1] * AMT; pl = Fa[..., 1:2] * AMT; th = Fa[..., 2:3] * AMT
mul_dark = deep * np.array((0.78, 0.71, 0.67)) + (1 - deep) * np.array((0.98, 0.86, 0.84))
rgb = rgb * (1 - dk + dk * mul_dark)
pal = deep * (rgb * 0.45 + np.array((0.70, 0.50, 0.44)) * 0.55) + (1 - deep) * rgb * np.array((1.02, 0.94, 0.92))
rgb = rgb * (1 - 0.7 * pl) + pal * 0.7 * pl
rgb = rgb * (1 - th + th * np.array((1.07, 0.97, 0.93)))
Al[..., :3] = np.clip(rgb, 0, 1); aim.pixels.foreach_set(Al.ravel()); aim.pack()
# roughness: glTF metallicRoughness (G = roughness, B = metallic)
rn, rim = linked_img(bs.inputs['Roughness'])
if rim is None:
  r0 = float(bs.inputs['Roughness'].default_value); m0 = float(bs.inputs['Metallic'].default_value)
  rim = bpy.data.images.new('skin_real_mr', 1024, 1024, alpha=False); rim.colorspace_settings.name = 'Non-Color'
  MR = np.ones((1024, 1024, 4), np.float32); MR[..., 1] = r0; MR[..., 2] = m0
  rn = nt.nodes.new('ShaderNodeTexImage'); rn.image = rim; sp = nt.nodes.new('ShaderNodeSeparateColor')
  nt.links.new(rn.outputs['Color'], sp.inputs[0]); nt.links.new(sp.outputs['Green'], bs.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], bs.inputs['Metallic']); made_r = True
else:
  MR = np.array(rim.pixels[:], np.float32).reshape(rim.size[1], rim.size[0], 4); made_r = False
Fr = up(acc, MR.shape[0]); Rr = MR.shape[0]
rng = np.random.default_rng(11); _f = np.fft.fftfreq(Rr)
def nse(s):
  g = np.exp(-2 * (np.pi * s) ** 2 * (_f[:, None] ** 2 + _f[None, :] ** 2)); n = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((Rr, Rr))) * g)); return n / (n.std() + 1e-8)
patch = (0.6 * nse(Rr / 2048 * 10) + 0.4 * nse(Rr / 2048 * 30)).astype(np.float32)   # 1-3 cm sheen break-up
bodym = (Fr.sum(-1) > -1)   # everywhere on the map; the head part of the MH layout is under the GNM head
skinm = np.clip(up(np.stack([cov.astype(np.float32)], -1), Rr)[..., 0], 0, 1)
g_ = MR[..., 1] + AMT * (0.06 * patch * skinm - 0.10 * Fr[..., 3] + 0.09 * Fr[..., 4])
MR[..., 1] = np.clip(g_, 0.25, 0.9); rim.pixels.foreach_set(MR.ravel()); rim.pack()
rep = {'amt': AMT, 'skin_luma': round(Lm, 3), 'deep': round(deep, 2), 'verts_dark': int((dark > 0.2).sum()), 'verts_palm_sole': int((palm > 0.2).sum()),
       'verts_thin': int((thin > 0.2).sum()), 'verts_shine': int((shine > 0.2).sum()), 'verts_matte': int((matte > 0.2).sum()),
       'made_albedo': made_a, 'made_roughness_map': made_r, 'albedo_px': list(aim.size), 'rough_px': list(rim.size),
       'rough_mean_std': [round(float(MR[..., 1].mean()), 3), round(float(MR[..., 1].std()), 3)]}
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=False, export_animations=True, export_morph=True, export_image_format='AUTO')
print('SKIN_REAL', OUT, json.dumps(rep))
