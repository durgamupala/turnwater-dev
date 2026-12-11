# White-patch audit for any set of glbs (owner 10 Dec 11:42: white patches on wood and many other things). For every
# material it measures the three ways a surface renders as pale blotches:
#   albedo_blotch - baked glare in the base colour: texels > 1.5 x median luminance and < 0.5 x median saturation
#   gloss_share   - texels with roughness < 0.3 on a non-metal (wet-look specular sheen on wood, stone, hide, cloth)
#   metal_share   - texels with metallic > 0.5 (image-to-3D sometimes outputs metal on non-metal things: mirror-white)
# albedo_patches = blotch texels that clump into visible patches (qa/patches.py).
# Gate per material: albedo_patches <= 0.5%, gloss_share <= 5% (unless the item is glazed/wet), metal_share <= 1%.
#   blender -b -P blotch_audit.py -- OUT.json A.glb [B.glb ...]
import re, bpy, sys, json, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import patches
A = sys.argv[sys.argv.index('--') + 1:]; OUT = A[0]; FILES = A[1:]
def srgb2lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def img_of(sock):
  stack = [l.from_node for l in sock.links]; ch = None
  while stack:
    n = stack.pop()
    if n.type == 'SEPARATE_COLOR' and ch is None:
      ch = None
    if n.type == 'TEX_IMAGE' and n.image: return n.image
    for i in n.inputs: stack += [l.from_node for l in i.links]
  return None
def chan(sock):
  # walk back (importer puts MATH factor nodes between) to the Separate Color output that feeds this input
  stack = list(sock.links)
  while stack:
    l = stack.pop()
    if l.from_node.type == 'SEPARATE_COLOR': return {'Red': 0, 'Green': 1, 'Blue': 2}.get(l.from_socket.name, 1)
    for i in l.from_node.inputs: stack += list(i.links)
  return 0
def factor(sock):
  # a MATH multiply between texture and input scales it (glTF metallicFactor / roughnessFactor)
  for l in sock.links:
    n = l.from_node
    if n.type == 'MATH' and n.operation == 'MULTIPLY':
      for i in n.inputs:
        if not i.links: return float(i.default_value)
  return 1.0
def uv_mask(mat, w, h):
  # texels the mesh actually uses (UV islands of faces with this material); atlas padding is often 0 roughness or
  # black and must not count (rock_moss read 34% 'gloss' from empty atlas space)
  try: from PIL import Image, ImageDraw
  except ImportError: return None
  im = Image.new('L', (w, h), 0); dr = ImageDraw.Draw(im); any_ = False
  for o in bpy.data.objects:
    if o.type != 'MESH' or not o.data.uv_layers: continue
    idx = [i for i, s in enumerate(o.material_slots) if s.material == mat]
    if not idx: continue
    uv = o.data.uv_layers.active.data
    for p in o.data.polygons:
      if p.material_index not in idx: continue
      pts = [(uv[k].uv[0] * w, uv[k].uv[1] * h) for k in p.loop_indices]  # bpy pixels start at the bottom row, like v
      dr.polygon(pts, fill=255); any_ = True
  return (np.array(im) > 0) if any_ else None
res = []
for f in FILES:
  bpy.ops.wm.read_factory_settings(use_empty=True)
  try: bpy.ops.import_scene.gltf(filepath=f)
  except Exception as e: res.append({'file': f, 'error': repr(e)[:120]}); continue
  for m in bpy.data.materials:
    if not m.use_nodes: continue
    bs = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not bs: continue
    r = {'file': os.path.relpath(f), 'material': m.name}
    im = img_of(bs.inputs['Base Color'])
    if im is not None and im.size[0] > 0:
      w, h = im.size; px = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::4, ::4, :3]; lin = srgb2lin(px)
      l = lin @ np.array([0.2126, 0.7152, 0.0722]); mx, mn = lin.max(-1), lin.min(-1); s = (mx - mn) / np.maximum(mx, 1e-4)
      um = uv_mask(m, px.shape[1], px.shape[0]); used = (l > 0.003) & (um if um is not None else True)
      if used.any():
        r['albedo_blotch'], r['albedo_patches'] = [round(x, 4) for x in patches.measure(lin, used)]
    for key, inp, thr, below in (('gloss_share', 'Roughness', 0.3, True), ('metal_share', 'Metallic', 0.5, False)):
      sock = bs.inputs[inp]; im2 = img_of(sock)
      if im2 is not None and im2.size[0] > 0:
        w, h = im2.size; px = np.array(im2.pixels[:], np.float32).reshape(h, w, 4)[::4, ::4, chan(sock)] * factor(sock)
        um = uv_mask(m, px.shape[1], px.shape[0]); um = um if um is not None and um.any() else np.ones(px.shape, bool)
        r[key] = round(float((px[um] < thr).mean() if below else (px[um] > thr).mean()), 4)
      elif not sock.links:
        v = sock.default_value; r[key] = 1.0 if (v < thr if below else v > thr) else 0.0
    # materials that ARE glossy or metal in life (window glass, door handles, gutters) are named so; everything else must be dry
    _gl = re.search(os.environ.get('AUDIT_GLOSS_OK', r'glass|gutter|lacquer|glaz'), m.name, re.I); _mt = re.search(os.environ.get('AUDIT_METAL_OK', r'fittings_metal|steel|iron|brass'), m.name, re.I)
    r['ok'] = r.get('albedo_patches', 0) <= patches.PATCH_MAX and (r.get('gloss_share', 0) <= 0.05 or bool(_gl)) and (r.get('metal_share', 0) <= 0.01 or bool(_mt))
    res.append(r)
json.dump(res, open(OUT, 'w'), indent=1)
bad = [x for x in res if not x.get('ok', True)]
print('AUDIT', len(res), 'materials,', len(bad), 'fail')
for x in bad: print('  FAIL', x)
