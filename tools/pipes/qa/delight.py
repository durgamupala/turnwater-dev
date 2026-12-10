# Remove light baked into generated albedo (image-to-3D textures carry the concept photo's highlights and shading: the
# clay pot showed pale white streaks, owner 10 Dec 11:40). Base-colour textures only; numpy inside Blender (no PIL).
#   highlights: texels far brighter than the object's typical albedo AND paler than its typical colour = specular /
#               sun glare -> recoloured to the object's own hue at a capped brightness
#   shading:    luminance variation compressed toward the object's median (L' = med * (L/med)^G), hue kept
# Gate (report + exit line): blotch share = texels with L > 1.5 x median and saturation < 0.5 x median saturation;
# PASS if <= 1% after delighting.
#   blender -b -P delight.py -- IN_bl.glb OUT_bl.glb REPORT.json
import bpy, sys, json, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import patches
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT, REP = A[0], A[1], A[2]
G = float(os.environ.get('DELIGHT_G', '0.55'))
# DELIGHT_MODE=patch (scanned textures: real photo albedo, no baked light to remove): only the clumped pale blotches
# that read as white patches (qa/patches.py) are recoloured, feathered; no shading compression.
MODE = os.environ.get('DELIGHT_MODE', 'full')
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
def srgb2lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def lin2srgb(c): return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.clip(c, 0, None), 1 / 2.4) - 0.055)
def blotch(rgb, med_l, med_s):
  l = rgb @ np.array([0.2126, 0.7152, 0.0722]); mx, mn = rgb.max(-1), rgb.min(-1); s = (mx - mn) / np.maximum(mx, 1e-4)
  return float(((l > 1.5 * med_l) & (s < 0.5 * med_s)).mean()), l, s
rep = {'images': [], 'materials': []}; seen = set()
ALBEDO = os.environ.get('DELIGHT_ALBEDO', '1') == '1'
RMIN = float(os.environ.get('ROUGH_MIN', '0.45')); METAL_OK = os.environ.get('METAL_OK', '0') == '1'
# material sanity (white-patch audit 10 Dec): image-to-3D gave stones metallic 1.0 (mirror-white) and the crafted
# inventions baked roughness < 0.3 over a third of the surface (wet-look sheen on wood/stone). Natural era I things are
# not metal and not glossy: metallic -> 0, roughness floored at ROUGH_MIN (glazed/wet items raise it per item).
def chan_of(sock):
  stack = list(sock.links)
  while stack:
    l = stack.pop()
    if l.from_node.type == 'SEPARATE_COLOR': return {'Red': 0, 'Green': 1, 'Blue': 2}.get(l.from_socket.name, 1), l.from_node
    for i in l.from_node.inputs: stack += list(i.links)
  return None, None
for m in bpy.data.materials:
  if not m.use_nodes: continue
  bs = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
  if not bs: continue
  mr = {'material': m.name}
  if not METAL_OK:
    for l in list(bs.inputs['Metallic'].links): m.node_tree.links.remove(l)
    bs.inputs['Metallic'].default_value = 0.0; mr['metallic'] = 0.0
  ch, sep = chan_of(bs.inputs['Roughness'])
  if ch is not None:
    tex = sep.inputs[0].links[0].from_node if sep.inputs[0].links else None
    if tex is not None and tex.type == 'TEX_IMAGE' and tex.image:
      im_ = tex.image; w_, h_ = im_.size; p_ = np.array(im_.pixels[:], np.float32).reshape(h_, w_, 4)
      mr['gloss_before'] = round(float((p_[..., ch] < 0.3).mean()), 4)
      p_[..., ch] = np.maximum(p_[..., ch], RMIN); im_.pixels[:] = p_.ravel(); im_.pack(); mr['rough_floor'] = RMIN
  elif not bs.inputs['Roughness'].links:
    bs.inputs['Roughness'].default_value = max(bs.inputs['Roughness'].default_value, RMIN)
  rep['materials'].append(mr)
for m in bpy.data.materials:
  if not m.use_nodes: continue
  bs = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
  if not bs: continue
  stack = [l.from_node for l in bs.inputs['Base Color'].links]; im = None
  while stack:
    n = stack.pop()
    if n.type == 'TEX_IMAGE' and n.image: im = n.image; break
    for i in n.inputs: stack += [l.from_node for l in i.links]
  if im is None or im.name in seen or not ALBEDO: continue
  seen.add(im.name); w, h = im.size
  px = np.array(im.pixels[:], np.float32).reshape(h, w, 4); rgb = px[..., :3]     # Blender keeps sRGB bytes as 0..1 sRGB values
  lin = srgb2lin(rgb)
  l = lin @ np.array([0.2126, 0.7152, 0.0722]); mx, mn = lin.max(-1), lin.min(-1); sat = (mx - mn) / np.maximum(mx, 1e-4)
  used = (l > 0.003)                                              # atlas gutters are near-black
  med_l = float(np.median(l[used])); med_s = float(np.median(sat[used]))
  b0, _, _ = blotch(lin, med_l, med_s)
  hue = np.median(lin[used & (sat > 0.5 * med_s)] / np.maximum(l[used & (sat > 0.5 * med_s)], 1e-4)[:, None], axis=0)   # typical colour per unit luminance
  # 1) highlights: pale + bright -> object's hue, brightness capped at 1.3 x median, blended by how strongly it reads as glare
  glare = np.clip((l / med_l - 1.2) / 0.6, 0, 1) * np.clip((0.7 * med_s - sat) / (0.5 * med_s + 1e-4), 0, 1)
  lc = np.minimum(l, 1.3 * med_l)
  if MODE == 'patch':
    bm = ((l > 1.5 * med_l) & (sat < 0.5 * med_s) & used).astype(np.float64)
    glare = np.maximum(glare, bm) * np.clip((patches.density(bm) - 0.15) / 0.2, 0, 1)   # only where blotches clump
    glare = patches.box(glare, 2)
  lin = lin * (1 - glare[..., None]) + (hue[None, None, :] * lc[..., None]) * glare[..., None]
  # 2) shading: compress luminance around the median, keep each texel's chroma
  if MODE != 'patch':
    l2 = lin @ np.array([0.2126, 0.7152, 0.0722]); lt = med_l * np.power(np.maximum(l2, 1e-5) / med_l, G)
    lin = np.where(used[..., None], lin * (lt / np.maximum(l2, 1e-5))[..., None], lin)
  b1, _, _ = blotch(lin, med_l, med_s); _, p0 = patches.measure(srgb2lin(rgb), used); _, p1 = patches.measure(lin, used)
  px[..., :3] = np.clip(lin2srgb(np.clip(lin, 0, 1)), 0, 1); im.pixels[:] = px.ravel()
  im.pack()
  rep['images'].append({'image': im.name, 'material': m.name, 'median_l': round(med_l, 4), 'blotch_before': round(b0, 4), 'blotch_after': round(b1, 4), 'patches_before': round(p0, 4), 'patches_after': round(p1, 4), 'glare_texels': round(float((glare > 0.5).mean()), 4)})
rep['blotch_max_after'] = max([x['blotch_after'] for x in rep['images']] or [0]); rep['patches_max_after'] = max([x['patches_after'] for x in rep['images']] or [0])
rep['verdict'] = 'PASS' if rep['patches_max_after'] <= patches.PATCH_MAX and (MODE == 'patch' or rep['blotch_max_after'] <= 0.01) else 'FIX'
for o in bpy.context.scene.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True)
json.dump(rep, open(REP, 'w'), indent=1); print('DELIGHT', rep['verdict'], json.dumps(rep['images']))
