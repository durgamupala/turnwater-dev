# darken the scan hair shell behind the ears (cut long-hair shell showed pink/brown vertical strips under the fibres, Jade j14 review)
import bpy, sys, os, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]; E = os.environ.get
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
so = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan')); me = so.data
IMS = [n.image for n in so.active_material.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]; img = next(i for i in IMS if i.colorspace_settings.name == 'sRGB')
W, H = img.size; px = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(H, W, 4)
gi = {g.index for g in so.vertex_groups if g.name in ('Head', 'neck_01')}
V = np.array([so.matrix_world @ v.co for v in me.vertices]); hw = np.array([sum(g.weight for g in v.groups if g.group in gi) for v in me.vertices])
hv = V[hw > 0.8]; top = hv[:, 2].max(); cy = np.median(hv[hv[:, 2] > top - 0.2, 1]); cx = np.median(hv[hv[:, 2] > top - 0.2, 0])
me.calc_loop_triangles(); uvl = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', uvl); uvl = uvl.reshape(-1, 2)
mask = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(mask); n = 0
DY = float(E('HD_DY', '0.01')); ZT = float(E('HD_ZTOP_CM', '6')) / 100
for t in me.loop_triangles:
  vs = list(t.vertices); c = V[vs].mean(0)
  if hw[vs].mean() < 0.3: continue
  back = c[1] >= cy + DY and c[2] <= top - ZT
  crown = c[2] > top - float(E('HD_CROWN_CM', '9')) / 100 and c[1] > cy - float(E('HD_FRONT_CM', '5')) / 100
  side = abs(c[0] - cx) > float(E('HD_SIDE_CM', '7.5')) / 100 and c[2] > top - 0.30
  if not (back or crown or side): continue
  # fade: full below the crown band
  dr.polygon([(uvl[l][0] * W, uvl[l][1] * H) for l in t.loops], fill=255); n += 1
m = ndimage.gaussian_filter((np.array(mask) > 0).astype(np.float32), float(E('HD_FEATHER', '6')))[..., None]
tgt = np.array([float(x) for x in E('HD_RGB', '0.075,0.052,0.04').split(',')], np.float32)
lum = px[..., :3].mean(2, keepdims=True); detail = lum / max(float(np.median(lum[m[..., 0] > 0.5])), 1e-3)
rng = np.random.default_rng(3); grain = ndimage.gaussian_filter(rng.standard_normal((H, W)).astype(np.float32), 1.2)[..., None] * 0.6
new = np.clip(tgt * (0.55 + 0.45 * np.clip(detail, 0, 2)) * (1 + grain * 0.5), 0, 1)   # rough strand-like grain, no smooth cap
sk = np.clip((lum - float(E('HD_SKIN_LUM', '0.5'))) / 0.1, 0, 1)   # bright skin texels (ears/temples) kept
k = float(E('HD_K', '0.85')) * m * (1 - sk)
px[..., :3] = px[..., :3] * (1 - k) + new * k
print('HAIRDARK tris', n)
fn = '/tmp/jd/scan_tex_hd.png'; Image.fromarray((np.clip(px[::-1, :, :3], 0, 1) * 255).astype(np.uint8)).save(fn)
new_i = bpy.data.images.load(fn)
for n_ in so.active_material.node_tree.nodes:
  if n_.type == 'TEX_IMAGE' and n_.image == img: n_.image = new_i
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_skins=True); print('HAIRDARK_DONE')
