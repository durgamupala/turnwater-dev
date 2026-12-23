# Fix pass over the APPROVED hide_tent glb (review 21 Dec). The shipped tent is the era1v30 'final' judged-sheet build: one
# baked shell + one 2k atlas per LOD (its generator is not on this branch), so its clear faults are fixed on the glb, not
# by rebuilding a tent the owner did not approve:
#   cover   : the atlas read as tie-dyed fabric (orange, pink, mint, grey swirls) and near-white from above. Every texel is
#             re-toned into a narrow tan .. smoke-brown hide range by its own lightness (the hide's detail stays), 25%
#             darker, smoke-darkened toward the top (texel height from the faces that use it), roughness >= 0.82
#   interior: texels of faces deep inside the cone (seen through the door as a flat white/orange patch) -> dark smoked
#             hide liner
#   stones  : hem texels that are grey/white or black (waxy white blobs, one with black holes) -> rough grey-brown cobble,
#             black holes filled with the stone's own median
# Geometry (pole placement, scraps at the smoke hole) is NOT changed here: see the report.
#   python3 tent_fix.py -- IN.glb OUT.glb          (IN may be meshopt-packed; pack OUT with gltf-transform webp + meshopt)
import bpy, sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import glb_audit
A = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = A[0], A[1]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb_audit.unpack_if_needed(SRC) or SRC)
obs = sorted([o for o in bpy.context.scene.objects if o.type == 'MESH'], key=lambda o: o.name)
lod0 = [o for o in obs if o.name.endswith('LOD0')][0]
mat = lod0.data.materials[0]; bs = mat.node_tree.nodes['Principled BSDF']
def img_of(sock):
  l = sock.links[0].from_node
  while l.type != 'TEX_IMAGE': l = l.inputs[0].links[0].from_node
  return l.image
I_col = img_of(bs.inputs['Base Color']); I_rgh = img_of(bs.inputs['Roughness'])
W, H_ = I_col.size
def arr(im): return np.array(im.pixels[:], np.float32).reshape(im.size[1], im.size[0], 4)[::-1]   # rows top-down
col = arr(I_col); rgh = arr(I_rgh)
# geometry of LOD0 in world space (z up), per triangle: centroid height, radius ratio to the cone, uv polygon
M = np.array(lod0.matrix_world); me = lod0.data; me.calc_loop_triangles()
V = np.array([v.co[:] for v in me.vertices]) @ M[:3, :3].T + M[:3, 3]
uvl = me.uv_layers.active.data; T = [(t.vertices[:], t.loops[:]) for t in me.loop_triangles]
r = np.hypot(V[:, 0], V[:, 1]); zt = V[:, 2].max()
# the cover cone from its middle (0.6-2.5 m: no hem stones, no smoke flaps), extended down: r_c(z) = a + b z
mid = (V[:, 2] > 0.6) & (V[:, 2] < 2.5); zb_ = np.round(V[mid, 2] / 0.1); ks = np.unique(zb_)
qz = np.array([k * 0.1 for k in ks]); qr = np.array([np.percentile(r[mid][zb_ == k], 90) for k in ks]); cb, ca = np.polyfit(qz, qr, 1)
def cone(z): return ca + cb * z
Zimg = Image.new('F', (W, H_), 0.0); Simg = Image.new('L', (W, H_), 0); Iimg = Image.new('L', (W, H_), 0); Eimg = Image.new('L', (W, H_), 0)
dZ, dS, dI, dE = ImageDraw.Draw(Zimg), ImageDraw.Draw(Simg), ImageDraw.Draw(Iimg), ImageDraw.Draw(Eimg)
for vs, ls in T:
  c = V[list(vs)].mean(0); rr = math.hypot(c[0], c[1]); poly = [(uvl[l].uv[0] * W, (1 - uvl[l].uv[1]) * H_) for l in ls]
  dZ.polygon(poly, fill=float(c[2]))
  if c[2] < 0.45 and rr > cone(c[2]) - 0.06: dS.polygon(poly, fill=255)          # hem stones: low, at or outside the cover foot
  elif c[2] < 0.45 and rr > cone(c[2]) - 0.3: dE.polygon(poly, fill=128)        # the hem band: stones tucked under the cover edge are told apart by colour below
  elif 0.05 < c[2] < 1.9 and rr < 0.7 * cone(c[2]): dI.polygon(poly, fill=255)    # deep inside the cone (seen through the door)
  else: dE.polygon(poly, fill=255)
Z = np.array(Zimg.filter(ImageFilter.MaxFilter(3))); E_ = np.array(Eimg) > 0
Eh = np.array(Eimg) == 128; E_ = np.array(Eimg) == 255
S = (np.array(Simg) > 0) & ~E_; In = (np.array(Iimg) > 0) & ~E_ & ~S                   # no dilation into other parts' islands (it bled black onto the cover)
rgb = col[..., :3]
s = rgb.copy(); L = s @ np.array([0.299, 0.587, 0.114]); mx, mn = s.max(-1), s.min(-1); sat = (mx - mn) / np.maximum(mx, 1e-4)
p5, p95 = np.percentile(L, 5), np.percentile(L, 95); Ln = np.clip((L - p5) / max(1e-3, p95 - p5), 0, 1)
g = np.random.default_rng(3); tone = np.array(Image.fromarray((g.random((32, 32)) * 255).astype(np.uint8)).resize((W, H_), Image.BICUBIC), np.float32) / 255 - 0.5
dark, light = np.array((0.2, 0.16, 0.12)), np.array((0.5, 0.42, 0.33))   # smoked/tanned hide: brown, low saturation (warm light pushed 0.58/0.45/0.32 to orange)
hide = dark + (light - dark) * (Ln[..., None] ** 0.9)
hide *= (1 + 0.16 * tone)[..., None] * 0.86                                              # hides differ a little; 25% under the old mean
smoke = 1 - 0.5 * np.clip((Z / max(zt, 1e-3) - 0.55) / 0.45, 0, 1) ** 1.3             # smoke-stained toward the top
out = hide * smoke[..., None]
out[In] = out[In] * 0.6                                                                 # inside: darker smoked liner, no white patch
stone = S | (Eh & ((sat < 0.12) | (L < 0.12)))   # only clearly grey or black texels: pale cover hem stays hide   # hem band texels that were white/grey/black: the old stones under the edge
if stone.any():   # rough grey-brown cobbles from the blurred lightness: black holes and white wax go with the detail
  Lb = np.array(Image.fromarray((L * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6)), np.float32) / 255
  gry = 0.2 + 0.13 * np.clip((Lb - p5) / max(1e-3, p95 - p5), 0, 1) + 0.04 * np.clip(Ln - 0.5, -0.5, 0.5)
  st = np.stack((gry * 1.08, gry, gry * 0.86), -1)   # warm grey-brown (a neutral grey read blue under the sky) * (1 + 0.14 * tone)[..., None]
  out[stone] = st[stone]
col[..., :3] = np.clip(out, 0, 1)   # byte image: pixels are stored (sRGB) values
rgh[..., 1] = np.maximum(rgh[..., 1], np.where(stone, 0.86, 0.82))                      # dry hide / dry stone, no waxy sheen
for im, a in ((I_col, col), (I_rgh, rgh)): im.pixels.foreach_set(a[::-1].ravel()); im.pack()
print('TENT_FIX', {'texels_stone': int(stone.sum()), 'texels_inside': int(In.sum()), 'cone_base_r': round(float(cone(0.0)), 2), 'top': round(float(zt), 2)})
for o in bpy.context.scene.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True, export_image_format='AUTO')
import low_spec; print('LOW_SPEC', low_spec.fix(OUT))
