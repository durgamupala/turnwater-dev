# fill near-black texel holes on the scan face (photogrammetry gaps, e.g. Jade's mouth corner): texels of front
# face triangles below the eyes with lum < TH_LUM are refilled from the nearest good texel. Saves image to file + reloads.
import bpy, sys, os, numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]; E = os.environ.get
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
so = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan')); me = so.data
IMS = [n.image for n in so.active_material.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]; print('IMS', [(i.name, i.colorspace_settings.name) for i in IMS]); img = next(i for i in IMS if i.colorspace_settings.name == 'sRGB')
W, H = img.size; px = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(H, W, 4)
gi = {g.index for g in so.vertex_groups if g.name == 'Head'}
V = np.array([so.matrix_world @ v.co for v in me.vertices]); hw = np.array([sum(g.weight for g in v.groups if g.group in gi) for v in me.vertices])
hv = V[hw > 0.8]; top = hv[:, 2].max(); cy = np.median(hv[:, 1]); cx = np.median(hv[:, 0])
zlo, zhi = top - float(E('TH_ZLO_CM', '24')) / 100, top - float(E('TH_ZHI_CM', '12')) / 100
me.calc_loop_triangles(); uvl = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', uvl); uvl = uvl.reshape(-1, 2)
mask = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(mask); n = 0
for t in me.loop_triangles:
  c = V[list(t.vertices)].mean(0)
  if hw[list(t.vertices)].mean() < 0.5 or not (zlo < c[2] < zhi) or c[1] > cy - 0.04 or abs(c[0] - cx) > 0.06: continue
  dr.polygon([(uvl[l][0] * W, uvl[l][1] * H) for l in t.loops], fill=255); n += 1
m = np.array(mask) > 0   # pixel rows are bottom-up in bpy, same as uv*H
lum = px[..., :3].mean(2); bad = m & (lum < float(E('TH_LUM', '0.03'))); bad = ndimage.binary_dilation(bad, iterations=int(E('TH_GROW', '3'))) & m
good = m & ~bad
_, ind = ndimage.distance_transform_edt(~good, return_indices=True)
out = px.copy(); out[bad] = px[ind[0][bad], ind[1][bad]]
sm = ndimage.uniform_filter(out, size=(5, 5, 1)); out[bad] = sm[bad]
print('TEXHOLE face tris', n, 'bad texels', int(bad.sum()))
fn = '/tmp/jd/scan_tex_fixed.png'; Image.fromarray((np.clip(out[::-1, :, :3], 0, 1) * 255).astype(np.uint8)).save(fn)
new = bpy.data.images.load(fn); 
for n_ in so.active_material.node_tree.nodes:
  if n_.type == 'TEX_IMAGE' and n_.image == img: n_.image = new
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_skins=True); print('TEXHOLE_DONE', OUT)
