# Region recolour of a rigged image-to-3D animal's base-colour texture (21 Dec, wolf/boar for launch).
#   blender -b -P beast_tex.py -- RIGGED_bl.glb OUT_tex.png SPEC.json
# Writes only a new base-colour PNG; glb_swap_image.py puts it back into the glb, so rig, clips and mesh stay byte-identical.
# Regions are picked on the rest-pose mesh (al = along-body 0 tail .. 1 nose, zf = height fraction) and rasterised into UV
# space. Each region takes a target sRGB colour at the texel's own detail (L / blurred L), so hair strokes are kept.
# SPEC: fwd [0,-1,0], regions: [{name, al:[a,b], zf:[a,b], z_m:[a,b] (metres above ground), srgb:[r,g,b], k (0..1 mix),
#        detail (0..1 keep of fine luma), max_l (only texels brighter than this, 0..1 sRGB mean), feather_px}]
import bpy, sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]; SPEC = json.load(open(a[2]))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
body = next(o for o in bpy.data.objects if o.type == 'MESH' and o.parent == arm and not o.name.startswith('Icosphere'))
if arm.animation_data: arm.animation_data.action = None
for pb in arm.pose.bones: pb.matrix_basis.identity()
bpy.context.view_layer.update()
me = body.data; mw = np.array(body.matrix_world)
V = np.array([v.co[:] for v in me.vertices]) @ mw[:3, :3].T + mw[:3, 3]
F = np.array(SPEC.get('fwd', [0, -1, 0]), float); lo, hi = V.min(0), V.max(0)
ax = V @ F; al = (ax - ax.min()) / np.ptp(ax); zf = (V[:, 2] - lo[2]) / (hi[2] - lo[2]); zm = V[:, 2] - lo[2]
img = None
for n in me.materials[0].node_tree.nodes:
  if n.type == 'TEX_IMAGE' and any(l.to_socket.name == 'Base Color' for l in n.outputs[0].links): img = n.image
W, H = img.size
src = (np.array(img.pixels[:], np.float32).reshape(H, W, img.channels)[::-1, :, :3] * 255).astype(np.uint8)   # top row first (PIL order)
uv = np.zeros(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
lv = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', lv)
out = src.astype(np.float32); rep = {}
Ls = src.mean(2).astype(np.float32); from scipy.ndimage import gaussian_filter
for R in SPEC['regions']:
  def inside(x, rng): return (x >= rng[0]) & (x <= rng[1])
  vm = np.ones(len(V), bool)
  if 'al' in R: vm &= inside(al, R['al'])
  if 'zf' in R: vm &= inside(zf, R['zf'])
  if 'z_m' in R: vm &= inside(zm, R['z_m'])
  if 'lat_abs' in R:   # metres from the body midline (sheath/underside between the legs)
    lat = V @ np.cross(F, [0, 0, 1.0]); vm &= np.abs(lat - np.median(lat)) < R['lat_abs']
  if 'side' in R:   # lateral half: +1 / -1 along cross(F, up)
    lat = V @ np.cross(F, [0, 0, 1.0]); vm &= (lat - np.median(lat)) * R['side'] > 0
  mask = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(mask); nf = 0
  for p in me.polygons:
    if p.material_index != 0: continue   # joined parts with their own material (beast_ears shells) share UV space
    ls = range(p.loop_start, p.loop_start + p.loop_total)
    if vm[lv[list(ls)]].mean() >= R.get('share', 0.5):
      dr.polygon([(uv[i, 0] * W, (1 - uv[i, 1]) * H) for i in ls], fill=255); nf += 1
  if R.get('grow_px'): mask = mask.filter(ImageFilter.MaxFilter(R['grow_px'] * 2 + 1))
  m = np.asarray(mask.filter(ImageFilter.GaussianBlur(R.get('feather_px', 3))), np.float32) / 255 * R.get('k', 1.0)
  if R.get('max_l') is not None: m *= np.clip((Ls / 255 - R['max_l']) / 0.06 + 0.5, 0, 1)   # only the too-bright texels
  Lb = gaussian_filter(Ls, R.get('blur_px', 6)) + 1; det = np.clip(Ls / Lb, 0.3, 2.5) ** R.get('detail', 0.8)
  if R.get('mode') == 'deblotch':   # dark flecks (read as mange/leopard spots at range) lifted toward the local tone; hue kept
    cur = out.copy(); Lc = cur.mean(2) + 1; Lb2 = gaussian_filter(Lc, R.get('blur_px', 14))
    lift = np.where(Lc < Lb2, Lb2 + (Lc - Lb2) * (1 - R.get('amount', 0.6)), Lc) / Lc
    tgt = np.clip(cur * lift[..., None], 0, 255)
  else:
    tgt = np.array(R['srgb'], np.float32)[None, None, :] * det[..., None]
  out = out * (1 - m[..., None]) + np.clip(tgt, 0, 255) * m[..., None]
  rep[R['name']] = dict(verts=int(vm.sum()), faces=nf, texels=int((m > 0.2).sum()))
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(OUT)
print('BEAST_TEX', json.dumps(rep))
