#!/usr/bin/env python3
"""One material/scene audit for every shipped .glb, whatever pipeline made it (numpy + PIL, no Blender).

Each rule is a bug class that one pipeline found and fixed for itself (LESSONS.md); this runs all of them on all glbs.
  python3 qa/glb_audit.py A.glb [B.glb ...] [--json out.json]     exit 1 if any glb FAILs

  spec    dry non-metal material with glTF default specular (no KHR_materials_specular, or factor > 0.4):
          tops mirror the sky and read white (deck tops, real ladder). Fix: qa/low_spec.py after export.
          Natural-sheen names (wax, oil, skin, paint) above 0.5 read as a wet/plastic film. Dielectric finishes may go
          to 1.0: specularFactor 1.0 IS the glTF default, IOR 1.5, F0 0.04 (Blender 'Specular IOR Level' 0.5).
  dulled  a dielectric finish (glass, glaze, enamel, lacquer, plastic, screen, lens) with specularFactor < 0.8: half
          or less of a real dielectric's reflection, glass and glaze read as matte paint. WARN.
  sheen   KHR_materials_sheen colour near white (Blender Sheen Tint default): pale silvery film. Fix: tint with base.
  metal   metallicFactor >= 0.5 (or MR texture blue mean > 0.5) on a material not named as metal: image-to-3D stones
          (metal 1.0) and craft rough map reused as metalness (bicycle tyres silver). Fix: qa/delight.py, pack G+B.
  rough   roughness < 0.3 on a dry material (factor x texture green mean): wet sheen white patches. Fix: ROUGH_MIN.
  albedo  >= 50% of base-colour texels brighter than linear 0.3 on non-metal (minds albedo_gate): raw painted scans.
  dark    >= 50% texels below linear 0.01 on non-metal: black bakes (UV layer not 'src', metallic node baked).
  blend   alphaMode BLEND on a material with no transparency in it (sorting/fade bugs in game). WARN.
  helper  stray helper mesh (Icosphere/Cube/Empty-like names, < 200 verts): 'figure sinks 1 m'. WARN.
Allowed by name: qa/material_words.json (metal / dielectric / dry / semi, shared with low_spec and glb_fix), white stuff
(albedo), hair/fur (blend).
"""
import io, json, re, struct, sys
import numpy as np
from PIL import Image
import os as _os; sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import material_words as MW
METAL = MW.METAL   # pyrite and galena have metallic lustre (opaque, high extinction coefficient): metallic 1 is the right PBR for them
# straw, reed, thatch, rush: dry stems are really pale (VIS albedo about 0.3-0.4, as bright as dry sand)
WHITE = re.compile(r'card|tuning scale|dial|tape blade|printed|glaze|china|enamel|fleece|plastic|pulp|paste|cheese|peel|towel|terry|knit|laundry|print|gauge|scourer|board|lime|chalk|salt|snow|straw|reed|thatch|rush|glass|soap|bone|shell|sand|wax|quartz|marble|plaster|paper|cloud|ice|foam|tooth|teeth|eye|cotton|linen|white|sail|canvas|porcelain|light|lamp|emit|screen', re.I)
TRANSP = re.compile(r'hair|fur|leaf|leaves|grass|glass|water|card|alpha|fern|plant|lash|brow|feather|smoke|decal|foam|net', re.I)
HELPER = re.compile(r'^(icosphere|sphere|cube|empty|plane|helper|proxy|collider|bbox)(\.\d+)?$', re.I)

def load(path):
  b = open(path, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; J = json.loads(b[20:20 + n]); o = 20 + n
  B = b[o + 8:o + 8 + struct.unpack_from('<I', b, o)[0]] if o + 8 <= len(b) else b''
  return J, B

def tex(J, B, ref, cache):
  if not ref: return None
  i = ref['index']
  if i in cache: return cache[i]
  t = J['textures'][i]; src = t.get('source')
  if src is None: src = next((e.get('source') for e in t.get('extensions', {}).values() if isinstance(e, dict)), None)
  im = None
  try:
    img = J['images'][src]
    if 'bufferView' in img:
      bv = J['bufferViews'][img['bufferView']]; o = bv.get('byteOffset', 0)
      p = Image.open(io.BytesIO(B[o:o + bv['byteLength']]))
      p.draft('RGB', (256, 256)); p = p.convert('RGBA'); p.thumbnail((256, 256))
      im = np.asarray(p, np.float32) / 255
  except Exception:
    im = None   # webp/ktx2 without a decoder: skip texture-based rules for it
  cache[i] = im; return im

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def acc(J, B, i):
  a = J['accessors'][i]; bv = J['bufferViews'][a['bufferView']]; dt = np.dtype(CT[a['componentType']]); k = NC[a['type']]
  st = bv.get('byteStride') or dt.itemsize * k; o = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
  raw = np.frombuffer(B, np.uint8, count=st * (a['count'] - 1) + dt.itemsize * k, offset=o)
  x = np.lib.stride_tricks.as_strided(raw.view(np.uint8), (a['count'], dt.itemsize * k), (st, 1)).copy().view(dt).reshape(a['count'], k)
  if a.get('normalized') and dt.kind in 'iu': x = x.astype(np.float32) / np.iinfo(dt).max
  return x.astype(np.float32)

def unpack_if_needed(path):
  """meshopt game files: decode with qa/unpack.mjs (GT_DIR, default /tmp/gt) so UVs can be read; None if it cannot."""
  import os, subprocess, tempfile
  J, _ = load(path)
  if 'EXT_meshopt_compression' not in J.get('extensionsUsed', []): return path
  out = os.path.join(tempfile.gettempdir(), 'glb_audit_' + os.path.basename(path))
  env = dict(os.environ); here = os.path.dirname(os.path.abspath(__file__))
  gt = os.environ.get('GT_DIR', '/tmp/gt')   # dir whose node_modules has @gltf-transform/* + meshoptimizer
  try:
    import shutil; shutil.copy(os.path.join(here, 'unpack.mjs'), os.path.join(gt, 'unpack.mjs'))   # ESM resolves packages beside the script
    subprocess.run(['node', os.path.join(gt, 'unpack.mjs'), os.path.abspath(path), out], env=env, cwd=gt,
                   check=True, capture_output=True, timeout=120)
    return out
  except Exception:
    return None

def uv_masks(J, B, res=256):
  """material index -> bool mask of atlas texels its UVs cover (empty atlas space is not judged)."""
  from PIL import ImageDraw
  ms = {}
  for me in J.get('meshes', []):
    for pr in me['primitives']:
      mi = pr.get('material'); at = pr['attributes']
      if mi is None or 'TEXCOORD_0' not in at: continue
      uv = acc(J, B, at['TEXCOORD_0']) * res
      ix = acc(J, B, pr['indices']).astype(np.int64).reshape(-1, 3) if 'indices' in pr else np.arange(len(uv)).reshape(-1, 3)
      if mi not in ms: ms[mi] = Image.new('L', (res, res), 0)
      d = ImageDraw.Draw(ms[mi])
      for t in ix[:: max(1, len(ix) // 60000)] if len(ix) > 60000 else ix:
        d.polygon([tuple(uv[j]) for j in t], fill=255)
  return {k: np.asarray(v) > 0 for k, v in ms.items()}

def lin(x): return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)

def _white_ok():
  import os
  try: return set(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'white_ok.json')))['ids'])
  except Exception: return set()
WHITE_IDS = _white_ok()

def audit(path):
  import os
  J, B = load(path); cache = {}; out = []; masks = {}
  item_white = os.path.basename(path).split('.')[0].replace('_bl', '') in WHITE_IDS   # qa/white_ok.json
  up = unpack_if_needed(path)
  if up:
    try: J2, B2 = load(up); masks = uv_masks(J2, B2) if len(J2.get('materials', [])) == len(J.get('materials', [])) else {}
    except Exception: masks = {}
  for mi, m in enumerate(J.get('materials', [])):
    name = m.get('name', '?'); pbr = m.get('pbrMetallicRoughness', {}); ext = m.get('extensions', {})
    is_metal_name = bool(METAL.search(name)); cls = MW.classify(name); gloss_ok = cls != 'dry'
    mf = pbr.get('metallicFactor', 1.0); rf = pbr.get('roughnessFactor', 1.0)
    mr = tex(J, B, pbr.get('metallicRoughnessTexture'), cache)
    metal = mf * (float(mr[..., 2].mean()) if mr is not None else 1.0)
    rough = rf * (float(mr[..., 1].mean()) if mr is not None else 1.0)
    emissive = any(v > 0.05 for v in m.get('emissiveFactor', [0, 0, 0])) or 'KHR_materials_emissive_strength' in ext
    def add(rule, sev, msg): out.append({'material': name, 'rule': rule, 'sev': sev, 'msg': msg})
    if metal >= 0.5 and not is_metal_name:
      add('metal', 'FAIL', 'metalness %.2f on a non-metal' % metal)
    nonmetal = metal < 0.5
    if nonmetal and not gloss_ok and 'KHR_materials_transmission' not in ext:
      sp = ext.get('KHR_materials_specular')
      if sp is None: add('spec', 'FAIL', 'no KHR_materials_specular: glTF default 0.5 mirrors the sky (run qa/low_spec.py)')
      elif sp.get('specularFactor', 1.0) > 0.4: add('spec', 'FAIL', 'specularFactor %.2f > 0.4' % sp.get('specularFactor', 1.0))
      if rough < 0.3: add('rough', 'FAIL', 'roughness %.2f < 0.3 on a dry material (wet sheen, white patches)' % rough)
    sp_ = ext.get('KHR_materials_specular'); spf = sp_.get('specularFactor', 1.0) if sp_ else 1.0
    # a per-part sheen map (invent/craft.py, 12 Dec) carries the factor in its texture ALPHA (glTF: factor x alpha): judge
    # the glossiest part the map really has (p99), not the bare factor the map multiplies
    st_ = tex(J, B, sp_.get('specularTexture'), cache) if sp_ else None
    if st_ is not None and st_.ndim == 3 and st_.shape[-1] == 4: spf = spf * float(np.percentile(st_[..., 3], 99))
    if nonmetal and sp_ and spf > (0.52 if st_ is not None else 0.5) and cls != 'dielectric':   # 8-bit map: 0.5 bakes as 0.502-0.51
      add('spec', 'FAIL', 'specularFactor %.2f above the natural-sheen cap 0.5: reads as a wet/plastic film' % spf)
    if nonmetal and cls == 'dielectric' and spf < 0.8:
      add('dulled', 'WARN', 'specularFactor %.2f on a dielectric finish: a real one is 1.0 (IOR 1.5), this reads dull' % spf)
    sh = ext.get('KHR_materials_sheen')
    if sh and min(sh.get('sheenColorFactor', [0, 0, 0])) > 0.9 and sh.get('sheenColorTexture') is None:
      add('sheen', 'FAIL', 'sheen colour white %s: tint it with the base colour' % sh.get('sheenColorFactor'))
    bc = tex(J, B, pbr.get('baseColorTexture'), cache)
    f = np.asarray(pbr.get('baseColorFactor', [1, 1, 1, 1]), np.float32)
    if bc is not None and nonmetal and not emissive:
      a = bc[..., 3] > 0.5
      if mi in masks:
        mk = np.asarray(Image.fromarray(masks[mi].astype(np.uint8) * 255).resize(a.shape[::-1])) > 0
        if mk.mean() > 0.02: a = a & mk
      if a.mean() > 0.05:
        l = (lin(bc[..., :3]) * f[:3]) @ np.array([0.2126, 0.7152, 0.0722], np.float32); l = l[a]
        w, d = float((l > 0.3).mean()), float((l < 0.01).mean())
        if w >= 0.5 and not WHITE.search(name) and not item_white: add('albedo', 'FAIL', '%.0f%% texels brighter than linear 0.3 (mean %.2f)' % (100 * w, l.mean()))
        if d >= 0.5: add('dark', 'FAIL' if mi in masks else 'WARN', '%.0f%% texels near black (mean %.3f): failed bake?' % (100 * d, l.mean()))
    if m.get('alphaMode') == 'BLEND' and not TRANSP.search(name):
      opaque = f[3] >= 0.99 and (bc is None or float(bc[..., 3].min()) > 0.98)
      if opaque: add('blend', 'WARN', 'alphaMode BLEND but nothing is transparent')
  for nd in J.get('nodes', []):
    if 'mesh' in nd and HELPER.match(nd.get('name', '')):
      prims = J['meshes'][nd['mesh']]['primitives']
      nv = sum(J['accessors'][p['attributes']['POSITION']]['count'] for p in prims if 'POSITION' in p['attributes'])
      if nv < 2000: out.append({'material': nd.get('name'), 'rule': 'helper', 'sev': 'WARN', 'msg': 'helper-like mesh node (%d verts)' % nv})
  verdict = 'FAIL' if any(o['sev'] == 'FAIL' for o in out) else 'PASS'
  return verdict, out

if __name__ == '__main__':
  a = sys.argv[1:]; js = None
  if '--json' in a: i = a.index('--json'); js = a[i + 1]; del a[i:i + 2]
  res = {}; bad = 0
  for p in a:
    try: v, o = audit(p)
    except Exception as e: v, o = 'ERROR', [{'rule': 'read', 'sev': 'FAIL', 'material': '', 'msg': str(e)[:120]}]
    res[p] = {'verdict': v, 'issues': o}; bad += v != 'PASS'
    print('GLB_AUDIT %s %s %s' % (v, p, '; '.join('%s:%s %s' % (x['rule'], x['material'], x['msg']) for x in o[:4])))
  if js: json.dump(res, open(js, 'w'), indent=1)
  print('glb_audit: %d files, %d not PASS' % (len(a), bad))
  sys.exit(1 if bad else 0)
