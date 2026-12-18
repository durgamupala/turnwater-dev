#!/usr/bin/env python3
"""One material/scene audit for every shipped .glb, whatever pipeline made it (numpy + PIL, no Blender).

Each rule is a bug class that one pipeline found and fixed for itself (LESSONS.md); this runs all of them on all glbs.
  python3 qa/glb_audit.py A.glb [B.glb ...] [--json out.json]     exit 1 if any glb FAILs

  uvcollapse  faces with real 3D area whose UVs collapse to a point (boolean cut walls keep the cutter's UVs; works
          13 Dec): > 0.5 % of a material's area FAIL, > 0.2 % WARN. Fix: common/cut_uv.py cut_uv().
  vcol    a mesh exported with COLOR_1+ beside a WHITE (or no) COLOR_0: the intended wear/dirt colours were not the
          active colour attribute, so nothing reads them: FAIL. Extra layers beside a coloured (or compressed,
          unreadable) COLOR_0, or COLOR_0 all white alone: WARN.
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
          white_ok materials (material_words.json: white paint, pale stone, chalk, frost, salt, bone, 'white' in the name;
          NOT plain 'plastic') and items in white_ok.json are left out, but even they FAIL above mean linear WHITE_OK_MAX
          (0.9, brighter than white paint or fresh snow: a blown stand-in). See-through finishes (transmission) are not
          judged. A crafted atlas (one textured material) with craft.py's raw_N.matid.png beside it (or MATID=) is judged
          per source material: white_ok texels left out, the rest must pass. GLB_AUDIT_ITEM_WHITE=0 ignores white_ok.json.
  dark    >= 50% texels below linear 0.01 on non-metal: black bakes (UV layer not 'src', metallic node baked).
  blend   alphaMode BLEND on a material with no transparency in it (sorting/fade bugs in game). WARN.
  helper  stray helper mesh (Icosphere/Cube/Empty-like names, < 200 verts): 'figure sinks 1 m'. WARN.
  normal  normal map with its green channel flipped (DirectX convention; glTF is OpenGL, +Y up): every bump lit from
          the wrong side. Read from the map itself: the slopes a real height field gives are integrable (curl 0); a
          flipped green makes the flipped twin integrable instead. FAIL when the map is clearly flipped
          (NORMAL_FLIP_FAIL 1.6), WARN when it leans that way (NORMAL_FLIP_WARN 1.2). Poly Haven / MakeHuman maps read
          0.35-1.13. Maps with no slope signal (flat, or noise with no height field behind it) are not judged.
  nonmetal  material named as bare metal (iron, steel, bronze, blade, nail ...) with metalness < 0.5: reads as grey
          plastic or painted stone. Painted, rusted, oxidised, coated or enamelled names are allowed (they are dielectrics).
  uvstretch  faces whose UVs jump across a seam (the texture squeezed into a smear across the face): a face whose
          largest UV stretch is > UVSTRETCH_X (8) x its neighbours' (faces sharing a corner, seams welded by position),
          or a face spanning > half the texture (UVSTRETCH_SPAN) at > UVSTRETCH_X x the material's median stretch (a seam
          never split), over > UVSTRETCH_SHARE (2%) of the material's area. Poly Haven trees (bark tiled down thin
          branches): <= 0.75%.
  inverted  closed shells wound inside-out (qa/inverted.py, devices 18 Dec: bmesh recalc_face_normals on moved/mirrored
          verts without bm.normal_update() first). A single-sided engine draws them hollow/black and exact booleans on them
          cut nothing. FAIL when > INVERTED_FAIL (1%) of a mesh's closed volume is inside-out, else WARN. Open shells
          (cards, planes, cloth sheets) are not judged; a mirrored node's det < 0 is applied. Fix: bm.normal_update()
          before recalc, or flip closed shells with negative signed volume before export (devices make._outward_all).
  albedo/dark on a material with no base-colour texture (baseColorFactor only): WARN, same limits.
Allowed by name: qa/material_words.json (metal / dielectric / dry / semi, shared with low_spec and glb_fix; white_ok for
albedo), hair/fur (blend). uvstretch/uvcollapse read the UV set the material's textures use (texCoord), not always TEXCOORD_0.
"""
import io, json, re, struct, sys
import numpy as np
from PIL import Image
import os as _os; sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import material_words as MW
METAL = MW.METAL   # pyrite and galena have metallic lustre (opaque, high extinction coefficient): metallic 1 is the right PBR for them
# straw, reed, thatch, rush: dry stems are really pale (VIS albedo about 0.3-0.4, as bright as dry sand)
WHITE = MW.WHITE_OK   # qa/material_words.json 'white_ok' (15 Dec: shared, white paint / pale stone / chalk added, plastic left out)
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
      if mi is None: continue
      # the UV set the base colour is read through (a baked layer such as common/weathering.py's 'wx' is TEXCOORD_1;
      # masking it with TEXCOORD_0 judged the empty atlas space as a black bake, minds 12 Dec)
      tc = 'TEXCOORD_%d' % (J['materials'][mi].get('pbrMetallicRoughness', {}).get('baseColorTexture') or {}).get('texCoord', 0)
      if tc not in at: tc = 'TEXCOORD_0'
      if tc not in at: continue
      uv = acc(J, B, at[tc]) * res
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
WHITE_IDS = _white_ok() if _os.environ.get('GLB_AUDIT_ITEM_WHITE', '1') != '0' else set()   # =0: judge without the item list (does the white_ok class alone clear it?)

def find_matid(path):
  """craft.py's material-ID map for a crafted atlas (raw_N.matid.png + .json, same UV as the baked textures; not shipped).
  MATID=<png> wins (as qa/delight.py); else looked for beside the glb and up to 3 folders up (invent/run.sh: props/<id>/
  c<N>/fit/<id>_bl.glb -> props/<id>/raw_<N>.matid.png; highward build_items.sh: <id>/fit -> <id>/raw_5.matid.png).
  Returns (png, json) or None: several maps and no c<N> folder to choose by -> None (never a guess)."""
  import glob
  e = _os.environ.get('MATID')
  if e: return (e, e[:-4] + '.json') if _os.path.exists(e) and _os.path.exists(e[:-4] + '.json') else None
  d = _os.path.dirname(_os.path.abspath(path)); cand = None
  for _ in range(4):
    c = re.fullmatch(r'c(\d+)', _os.path.basename(d)); cand = c.group(1) if c and cand is None else cand
    hits = sorted(glob.glob(_os.path.join(d, 'raw_*.matid.png')))
    if hits:
      pick = [h for h in hits if cand and _os.path.basename(h) == 'raw_%s.matid.png' % cand] or (hits if len(hits) == 1 else [])
      if pick and _os.path.exists(pick[0][:-4] + '.json'): return pick[0], pick[0][:-4] + '.json'
      return None
    d = _os.path.dirname(d)
  return None

def matid_white(mid, shape):
  """bool mask (shape) of atlas texels whose SOURCE material is white_ok, and the white_ok names found"""
  png, js = mid
  names = json.load(open(js)); im = Image.open(png).convert('RGB').resize(shape[::-1], Image.NEAREST)
  q = (np.asarray(im, np.float32) / 255 * 7 + 0.5).astype(np.int32); k = q[..., 0] * 64 + q[..., 1] * 8 + q[..., 2]
  wk = {int(round(c[0] * 7)) * 64 + int(round(c[1] * 7)) * 8 + int(round(c[2] * 7)): n for n, c in names.items() if MW.white_ok(n)}
  return np.isin(k, list(wk)), sorted(wk.values())

E = lambda k, d: float(_os.environ.get(k, d))
NONMETAL_OK = re.compile(r'paint|rust|oxid|patina|verdigris|corro|coat|enamel|lacquer|varnish|plastic|rubber|wood|handle|grip|leather|cloth|insul|jacket|sleeve|label|print|ceramic|stone|blade.*(?:grass|leaf)|grass|leaf|leaves|wire.?grass', re.I)
DARK_OK = re.compile(r'char|coal|soot|burn|black|obsidian|ink|tar\b|pitch|tyre|tire|rubber|neoprene|hair|fur|brow|lash|iris|pupil|eye|mouth|shadow|hole|void|inside|interior|cavity|asphalt|bitumen|glass|visor|oil|grease', re.I)

def normal_flip(n):
  """n: HxWx3 normal map in 0..1. Returns (ratio, signal): ratio = curl of the slopes as read (OpenGL, +Y up) over the
  curl of the green-flipped reading. A real map of a height field reads < 1 (it IS integrable as read), a flipped one > 1.
  signal = mean curl magnitude; under 0.004 the map has no slope structure to judge."""
  x = n[..., 0] * 2 - 1; y = n[..., 1] * 2 - 1; z = np.clip(n[..., 2] * 2 - 1, 0.2, 1)
  p = -x / z; q = y / z   # dh/dcolumn, dh/drow (image rows run down, +Y up in tangent space)
  dp_dr = (p[2:, 1:-1] - p[:-2, 1:-1]) / 2; dq_dc = (q[1:-1, 2:] - q[1:-1, :-2]) / 2
  a = float(np.abs(dp_dr - dq_dc).mean()); b = float(np.abs(dp_dr + dq_dc).mean())
  return a / max(b, 1e-9), max(a, b)

def tri_stretch(P, UV, T):
  """per triangle: 3D area, ok (non-degenerate in 3D), largest singular value of the 3D->UV map (UV units per metre)"""
  a = P[T[:, 0]]; e1, e2 = P[T[:, 1]] - a, P[T[:, 2]] - a
  nrm = np.cross(e1, e2); A2 = np.linalg.norm(nrm, axis=1); ok = A2 > 1e-12
  u = e1 / np.maximum(np.linalg.norm(e1, axis=1, keepdims=True), 1e-12); w = np.cross(nrm / np.maximum(A2[:, None], 1e-12), u)
  X = np.stack([np.stack([(e1 * u).sum(1), (e2 * u).sum(1)], 1), np.stack([(e1 * w).sum(1), (e2 * w).sum(1)], 1)], 1)
  ua = UV[T[:, 0]]; d1, d2 = UV[T[:, 1]] - ua, UV[T[:, 2]] - ua
  Uv = np.stack([np.stack([d1[:, 0], d2[:, 0]], 1), np.stack([d1[:, 1], d2[:, 1]], 1)], 1)
  det = X[:, 0, 0] * X[:, 1, 1] - X[:, 0, 1] * X[:, 1, 0]; det = np.where(np.abs(det) < 1e-18, 1e-18, det)
  Xi = np.stack([np.stack([X[:, 1, 1], -X[:, 0, 1]], 1), np.stack([-X[:, 1, 0], X[:, 0, 0]], 1)], 1) / det[:, None, None]
  s1 = np.linalg.svd(Uv @ Xi, compute_uv=False)[:, 0]
  return A2 / 2, ok, s1

def stretch_outliers(P, T, s1, ok):
  """each face's largest UV stretch over the median of its neighbours' (faces sharing a corner position)"""
  key = np.round(P / max(float(np.ptp(P, 0).max()), 1e-9) * 2e5).astype(np.int64)
  _, vid = np.unique(key, axis=0, return_inverse=True); vid = vid.ravel(); TV = vid[T]
  ls = np.where(ok, np.log(np.maximum(s1, 1e-12)), np.nan); flat = TV.ravel(); vals = np.repeat(ls, 3)
  o = np.lexsort((vals, flat)); fs, vs = flat[o], vals[o]; med = np.full(vid.max() + 1, np.nan)
  st = np.r_[0, np.flatnonzero(np.diff(fs)) + 1]; en = np.r_[st[1:], len(fs)]
  for s_, e_ in zip(st, en):
    v = vs[s_:e_]; v = v[~np.isnan(v)]
    if len(v): med[fs[s_]] = np.median(v)
  with np.errstate(all='ignore'):
    import warnings
    with warnings.catch_warnings():
      warnings.simplefilter('ignore'); nb = np.nanmedian(med[TV], axis=1)
  return np.exp(ls - nb)

def tex_coord(m):
  """the UV set a material's textures read: base colour first, then normal, then the other maps; 0 if none says"""
  p_ = m.get('pbrMetallicRoughness', {})
  for t_ in (p_.get('baseColorTexture'), m.get('normalTexture'), p_.get('metallicRoughnessTexture'), m.get('occlusionTexture'), m.get('emissiveTexture')):
    if t_: return int(t_.get('texCoord', 0))
  return 0

def uv_stretch(J, B):
  """material index -> share of its area on faces stretched across a UV seam, worst ratio"""
  acc_ = {}
  lodn = {}   # mesh index -> LOD number from its node name (props/lod.py packs _LOD0/1/2 in one file)
  for nd in J.get('nodes', []):
    if 'mesh' in nd and '_LOD' in nd.get('name', ''):
      t_ = nd['name'].rsplit('_LOD', 1)[1][:1]
      if t_.isdigit(): lodn[nd['mesh']] = int(t_)
  for me_i, me in enumerate(J.get('meshes', [])):
    nm_ = me.get('name', '')
    lod_ = lodn.get(me_i, int(nm_.rsplit('_LOD', 1)[1][:1]) if '_LOD' in nm_ and nm_.rsplit('_LOD', 1)[1][:1].isdigit() else 0)
    for pr in me['primitives']:
      at = pr['attributes']; mi = pr.get('material')
      if mi is None or pr.get('mode', 4) != 4: continue
      # the UV set the textures are read through (15 Dec, clay pot: the baked normal map sits on TEXCOORD_1 'bake';
      # judging TEXCOORD_0 checked a layer no texture uses, and missed a smeared bake layer)
      tc = 'TEXCOORD_%d' % tex_coord(J['materials'][mi])
      if tc not in at: tc = 'TEXCOORD_0'
      if tc not in at: continue
      # 14 Dec: a material with no texture at all (factor-only clear glass, KHR transmission) can't smear; its export
      # UVs are per-face unit squares, so 4 mm lens rims read as x250 'stretch' (hatchback tail_glass false FAIL)
      if 'index' not in json.dumps(J['materials'][mi]): continue
      P = acc(J, B, at['POSITION']); UV = acc(J, B, at[tc])
      T = acc(J, B, pr['indices']).astype(np.int64).reshape(-1, 3) if 'indices' in pr else np.arange(len(P)).reshape(-1, 3)
      if len(T) == 0: continue
      area, ok, s1 = tri_stretch(P, UV, T); r = stretch_outliers(P, T, s1, ok)
      bad = ok & (np.nan_to_num(r, nan=0.0) > E('UVSTRETCH_X', '8'))
      # a seam left unsplit: the whole strip along it is stretched, so its neighbours are too and the outlier test above
      # misses it (planted fault 12 Dec: x5.4). Such a face spans most of the texture in one face (UV span > 0.5) and is
      # stretched > UVSTRETCH_X x the material's median face. Real Poly Haven trees: <= 0.2% of a material.
      med_ = float(np.median(s1[ok])) if ok.any() else 1.0
      bad |= ok & (np.ptp(UV[T], axis=1).max(1) > E('UVSTRETCH_SPAN', '0.5')) & (s1 > E('UVSTRETCH_X', '8') * med_)
      # uvcollapse (works 13 Dec, ecc5176c): boolean cut walls take the CUTTER's UVs; a cutter without the part's UV
      # layer name leaves them collapsed to one texel (a flat smear). Face with real 3D area, UV area ~0 (< 1e-4 of the
      # material's median texel density).
      ua_ = UV[T]; uva = 0.5 * np.abs((ua_[:, 1, 0] - ua_[:, 0, 0]) * (ua_[:, 2, 1] - ua_[:, 0, 1]) - (ua_[:, 2, 0] - ua_[:, 0, 0]) * (ua_[:, 1, 1] - ua_[:, 0, 1]))
      dens = uva / np.maximum(area, 1e-12); mdens = float(np.median(dens[ok])) if ok.any() else 0.0
      col_ = ok & (area > 1e-8) & (dens < E('UVCOLLAPSE_K', '1e-4') * max(mdens, 1e-12))
      # a whole primitive on one texel is a flat colour by design (Poly Haven tree_small_02 branches): not a cut wall
      if ok.any() and area[col_].sum() > 0.9 * area[ok].sum(): col_ = np.zeros_like(col_)
      # LOD0 only (highward 13 Dec: lod.py decimation collapses UVs on huge far-LOD triangles; never seen up close)
      if lod_ > 0: col_ = np.zeros_like(col_)
      a0, a1, w0, c0 = acc_.get(mi, (0.0, 0.0, 0.0, 0.0)); acc_[mi] = (a0 + float(area[ok].sum()), a1 + float(area[bad].sum()), max(w0, float(np.nanmax(np.where(ok, r, np.nan))) if ok.any() else 0.0), c0 + float(area[col_].sum()))
  return {k: (b / max(a, 1e-12), w, c / max(a, 1e-12)) for k, (a, b, w, c) in acc_.items()}

def audit(path):
  import os
  J, B = load(path); cache = {}; out = []; masks = {}
  item_white = os.path.basename(path).split('.')[0].replace('_bl', '') in WHITE_IDS   # qa/white_ok.json
  # a crafted atlas (ONE textured material holding every source material) is judged per source material when craft's
  # matid map is found: texels of white_ok materials (hull_white, radiator_white, frost) are left out of the albedo rule
  n_tex = sum(1 for m_ in J.get('materials', []) if (m_.get('pbrMetallicRoughness', {}).get('baseColorTexture')))
  try: mid = find_matid(path) if n_tex == 1 else None
  except Exception: mid = None
  WMAX = E('WHITE_OK_MAX', '0.9')
  up = unpack_if_needed(path)
  if up:
    try: J2, B2 = load(up); masks = uv_masks(J2, B2) if len(J2.get('materials', [])) == len(J.get('materials', [])) else {}
    except Exception: masks = {}
    try: stretch = uv_stretch(J2, B2) if masks else {}
    except Exception: stretch = {}
  else: stretch = {}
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
    if metal < 0.5 and is_metal_name and not NONMETAL_OK.search(name):
      add('nonmetal', 'FAIL', 'named as bare metal but metalness %.2f: reads as grey plastic (paint/rust/coat in the name if it really is a dielectric)' % metal)
    nt = m.get('normalTexture')
    if nt:
      nm_ = tex(J, B, nt, cache)
      if nm_ is not None and min(nm_.shape[:2]) >= 32:
        fr, sig = normal_flip(nm_[..., :3])
        if sig >= 0.004 and fr > E('NORMAL_FLIP_FAIL', '1.6'): add('normal', 'FAIL', 'normal map green channel flipped (DirectX): curl ratio %.2f (> %.1f; real OpenGL maps 0.35-1.13): bumps lit from the wrong side, invert G' % (fr, E('NORMAL_FLIP_FAIL', '1.6')))
        elif sig >= 0.004 and fr > E('NORMAL_FLIP_WARN', '1.2'): add('normal', 'WARN', 'normal map reads as green-flipped (curl ratio %.2f > %.1f): check it against a lit preview' % (fr, E('NORMAL_FLIP_WARN', '1.2')))
    if mi in stretch and stretch[mi][2] > E('UVCOLLAPSE_SHARE', '0.002'):
      add('uvcollapse', 'FAIL' if stretch[mi][2] > E('UVCOLLAPSE_FAIL', '0.005') else 'WARN', '%.2f%% of the surface on faces whose UVs collapse to a point or line (boolean cut walls with the cutter\'s UVs?): a flat smear. Cut with common/cut_uv.py' % (100 * stretch[mi][2]))
    if mi in stretch and stretch[mi][0] > E('UVSTRETCH_SHARE', '0.02'):
      add('uvstretch', 'FAIL', '%.1f%% of the surface on faces stretched across a UV seam (UV stretch up to x%.0f its neighbours): a smeared strip of texture' % (100 * stretch[mi][0], stretch[mi][1]))
    nonmetal = metal < 0.5
    if nonmetal and not gloss_ok and 'KHR_materials_transmission' not in ext:
      sp = ext.get('KHR_materials_specular')
      if sp is None: add('spec', 'FAIL', 'no KHR_materials_specular: glTF default 0.5 mirrors the sky (run qa/low_spec.py)')
      else:   # a per-part sheen map (craft atlas) carries the factor in its ALPHA: judge factor x map p99, not the bare 1.0 it multiplies (13 Dec goods van)
        st0 = tex(J, B, sp.get('specularTexture'), cache); f0 = sp.get('specularFactor', 1.0)
        if st0 is not None and st0.ndim == 3 and st0.shape[-1] == 4: f0 = f0 * float(np.percentile(st0[..., 3], 99))
        if f0 > (0.52 if st0 is not None else 0.4): add('spec', 'FAIL', 'specularFactor %.2f > 0.4' % f0)   # a craft atlas map legitimately holds 0.5 natural-sheen parts (varnish, leather): same 0.52 as the sheen cap below (8-bit 0.5)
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
    clear = float((ext.get('KHR_materials_transmission') or {}).get('transmissionFactor', 0)) > 0.5   # see-through: base colour is a tint, near white by design (household clear water tank, 15 Dec)
    if bc is not None and nonmetal and not emissive and not clear:
      a = bc[..., 3] > 0.5
      if mi in masks:
        mk = np.asarray(Image.fromarray(masks[mi].astype(np.uint8) * 255).resize(a.shape[::-1])) > 0
        if mk.mean() > 0.02 or mk.sum() >= 16: a = a & mk   # a small part with its own copy of the atlas (a weathered mover: plaza gate, <1 % of the image) is judged on its own texels, not the copy's empty space (highward 13 Dec)
      if a.mean() > 0.05:
        L = (lin(bc[..., :3]) * f[:3]) @ np.array([0.2126, 0.7152, 0.0722], np.float32); l = L[a]
        w, d = float((l > 0.3).mean()), float((l < 0.01).mean())
        skin_ = bool(re.search(r'skin|body|face|head', name, re.I)) and not re.search(r'water_?skin|animal|hide|leather', name, re.I)   # people 13 Dec: fair human skin is linear luma ~0.32-0.45 (measured skin reflectance), above the 0.3 dry-material line
        if skin_ and w >= 0.5 and l.mean() <= float(os.environ.get('SKIN_ALBEDO_MAX', 0.45)): pass
        elif w >= 0.5 and not WHITE.search(name) and not item_white:
          rest = None
          if mid is not None:   # crafted atlas: leave out the texels of white_ok source materials, judge the rest
            try:
              wm, wn = matid_white(mid, a.shape); rest = a & ~wm
              # bare-metal texels (MR blue x metallicFactor >= 0.5: steel truss, foil) are judged by the metal rules, not by
              # this dielectric albedo bar (transfer ship 15 Dec: 30% of its atlas was metal read as pale paint)
              if mr is not None: rest &= np.asarray(Image.fromarray((np.clip(mr[..., 2] * mf, 0, 1) * 255).astype(np.uint8)).resize(a.shape[::-1], Image.NEAREST)) < 128
              if wm[a].mean() > 0.0 and float((L[a & wm]).mean()) > WMAX and not any(MW.WHITE_BRIGHT_OK.search(n_) for n_ in wn):
                add('albedo', 'FAIL', 'white_ok parts (%s) mean linear %.2f > %.2f: brighter than white paint or fresh snow, a blown bake or stand-in' % (', '.join(wn), float(L[a & wm].mean()), WMAX))
            except Exception: rest = None
          if rest is None: add('albedo', 'FAIL', '%.0f%% texels brighter than linear 0.3 (mean %.2f)%s' % (100 * w, l.mean(), ' (skin cap %.2f)' % float(os.environ.get('SKIN_ALBEDO_MAX', 0.45)) if skin_ else ''))
          elif rest.sum() >= max(16, 0.05 * a.sum()) and float((L[rest] > 0.3).mean()) >= 0.5:
            add('albedo', 'FAIL', '%.0f%% of the non-white_ok, non-metal texels brighter than linear 0.3 (mean %.2f; white_ok parts %s and bare metal left out by the matid map)' % (100 * float((L[rest] > 0.3).mean()), float(L[rest].mean()), ', '.join(wn) or 'none'))
        elif w >= 0.5 and l.mean() > WMAX and not MW.WHITE_BRIGHT_OK.search(name):   # white_ok by name or item: still not brighter than any real surface (15 Dec, armchair: offline stand-ins came out near white)
          add('albedo', 'FAIL', 'mean linear %.2f > %.2f (WHITE_OK_MAX) on a white_ok material: brighter than white paint or fresh snow, a blown bake or stand-in' % (l.mean(), WMAX))
        if d >= 0.5: add('dark', 'FAIL' if mi in masks else 'WARN', '%.0f%% texels near black (mean %.3f): failed bake?' % (100 * d, l.mean()))
    elif bc is None and nonmetal and not emissive and not clear and pbr.get('baseColorTexture') is None:
      l = float(lin(f[:3]) @ np.array([0.2126, 0.7152, 0.0722], np.float32))
      if l > 0.3 and not WHITE.search(name) and not item_white: add('albedo', 'WARN', 'base colour factor brighter than linear 0.3 (%.2f), no texture' % l)
      elif l > WMAX and not MW.WHITE_BRIGHT_OK.search(name): add('albedo', 'WARN', 'base colour factor linear %.2f > %.2f (WHITE_OK_MAX), no texture: brighter than white paint or fresh snow' % (l, WMAX))
      if l < 0.01 and not DARK_OK.search(name): add('dark', 'WARN', 'base colour factor near black (linear %.4f, no texture): darker than any real dry material (charcoal ~0.02)' % l)
    if m.get('alphaMode') == 'BLEND' and not TRANSP.search(name):
      opaque = f[3] >= 0.99 and (bc is None or float(bc[..., 3].min()) > 0.98)
      if opaque: add('blend', 'WARN', 'alphaMode BLEND but nothing is transparent')
  for nd in J.get('nodes', []):
    if 'mesh' in nd and HELPER.match(nd.get('name', '')):
      prims = J['meshes'][nd['mesh']]['primitives']
      nv = sum(J['accessors'][p['attributes']['POSITION']]['count'] for p in prims if 'POSITION' in p['attributes'])
      if nv < 2000: out.append({'material': nd.get('name'), 'rule': 'helper', 'sev': 'WARN', 'msg': 'helper-like mesh node (%d verts)' % nv})
  # vcol (buildings 13 Dec, 041cee24): bmesh colour layers come out with NO active colour attribute, so the exporter
  # writes a white COLOR_0 and the real wear/dirt/moss colours as COLOR_1, which renderers and the game ignore
  try: JD, BD = (J2, B2) if up else (J, B)
  except NameError: JD, BD = J, B
  for mh in JD.get('meshes', []):
    for pr in mh.get('primitives', []):
      cs = sorted(k for k in pr.get('attributes', {}) if k.startswith('COLOR_'))
      extra = [k for k in cs if k != 'COLOR_0']
      white0 = None
      if 'COLOR_0' in cs:
        try: c0 = acc(JD, BD, pr['attributes']['COLOR_0']); white0 = bool(c0[:, :3].min() > 0.98)
        except Exception: white0 = None   # compressed / unreadable: name rule only
      if extra and white0 is False:
        out.append({'material': mh.get('name', '?'), 'rule': 'vcol', 'sev': 'WARN', 'msg': '%s exported beside a coloured COLOR_0: extra layers nothing reads (check COLOR_0 is the intended one)' % ','.join(extra)})
      elif extra:
        out.append({'material': mh.get('name', '?'), 'rule': 'vcol', 'sev': 'FAIL' if white0 or 'COLOR_0' not in cs else 'WARN', 'msg': '%s exported beside %s: only COLOR_0 is read (set the intended colour attribute active + render before export: qa/vcol_active.py)' % (','.join(extra), 'a WHITE COLOR_0' if white0 else 'COLOR_0' if cs[:1] == ['COLOR_0'] else 'no COLOR_0')})
      elif white0: out.append({'material': mh.get('name', '?'), 'rule': 'vcol', 'sev': 'WARN', 'msg': 'COLOR_0 is all white: a colour layer that carries nothing (or the intended one was not active at export)'})
  if os.environ.get('GLB_AUDIT_INVERTED', '1') != '0':
    try:
      import inverted as INV
      for k, a_, b_, sh_ in INV.find(path):
        out.append({'material': k, 'rule': 'inverted', 'sev': 'FAIL' if sh_ > E('INVERTED_FAIL', '0.01') else 'WARN',
                    'msg': '%d of %d closed shells wound inside-out (%.1f%% of its closed volume): drawn hollow/black single-sided; bm.normal_update() before recalc_face_normals' % (a_, b_, 100 * sh_)})
    except Exception as e_: out.append({'material': '', 'rule': 'inverted', 'sev': 'WARN', 'msg': 'not checked: %s' % str(e_)[:80]})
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
