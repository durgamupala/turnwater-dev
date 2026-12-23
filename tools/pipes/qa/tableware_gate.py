#!/usr/bin/env python3
"""Tableware + food-state gate (22 Dec, 1905 home review: "the dinner plate is a flat disc", "the drinking glass barely
reads", eggs/apple/juice shipped already eaten). Reads an UNCOMPRESSED glb (make.py's ID_bl.glb, or unpack.mjs output).
  python3 qa/tableware_gate.py A_bl.glb [B_bl.glb ...]        exit 1 if any FAIL
Rules
  plate   every *_c_plate* LOD0 mesh: height >= 15 mm, a foot ring (vertices within 1.5 mm of the bottom at 30-75 % of
          the radius, none at the centre), and a well: the rim (top surface beyond 85 % of the radius) stands >= 7 mm
          above the well floor (top surface inside 40 %). A lathe disc fails all three.
  glass   every material on a *glass*/*bottle* content mesh named glass: alphaMode BLEND with base alpha < 1 (the home's
          renderer turns transmission into a flat 22 % film, so a transmission-only glass barely reads); walls: the
          mesh has an inner surface (vertices at >= 2 radii at mid height, >= 1.5 mm apart).
          r5: a material named 'coloured glass' may be opaque if dark, mean linear lum <= 0.10: thick green/amber glass
  clear   (round 2, "milky grey-green plastic cup") the glass/bottle base-colour image where the mid-wall (25-50 % of the
          height) samples it (from the mesh UVs; r4, so a denser shoulder/neck/lip is allowed): mean
          alpha <= 0.12 and alpha x luminance <= 0.05 (a pale or grey fill at alpha reads frosted, not clear).
  eggs    no two *_egg<n>_LOD0 meshes overlap: no vertex of one egg lies inside the other (its own lathe profile about its long axis, 2 % margin)
          ("eggs sinking into each other").
  credit  a material named *scan* needs a node whose tw extras carry a credit and a CC0/CC-BY licence.
  soft    (r3, "pillows hard facets in game") every *pillow*/cushion/bolster LOD0: NORMAL attribute present, vertex normals
          smooth (mean dot with the area-weighted face normals >= 0.97), and <= 0.5 % of its edges creased over 40 deg
          (a knife-thin seam or pinched corners). Drapes (duvet/throw/sheet): NORMAL present, flat-shaded share <= 0.4.
          Run it on the GAME file too (unpack.mjs output of the packed glb) so it proves the normals survive packing.
  blown   a metal (metallic >= 0.9) with roughness < 0.45 and a coplanar region over 50 cm2 mirrors the sky flat white in
          game (the cook's knife at 0.38).
  liquid  a liquid material (juice/water/milk/liquid in its name): blended alpha between 0.35 and 0.97 bands the
          background through it (r2 juice: a peach solid with a horizon step); an opaque coloured liquid must be deep
          (linear luminance <= 0.25, saturation >= 0.6), not pastel. Milk / white is exempt from the colour rule.
  morph   every mesh with morph targets ships default weights 0 (bpy 5.x left a new shape key at 1: the apple, the eggs
          and the juice were exported in their 'eaten/used' state).
"""
import json, struct, sys, re, math
import numpy as np
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def load(p):
  b = open(p, 'rb').read(); l = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20 + l]); o = 20 + l; bl = struct.unpack('<I', b[o:o + 4])[0]
  return g, b[o + 8:o + 8 + bl]
def acc(g, bin_, i):
  a = g['accessors'][i]; bv = g['bufferViews'][a['bufferView']]; n = NC[a['type']]; dt = CT[a['componentType']]
  off = bv.get('byteOffset', 0) + a.get('byteOffset', 0); st = bv.get('byteStride', 0) or n * np.dtype(dt).itemsize
  raw = np.frombuffer(bin_, np.uint8, count=st * (a['count'] - 1) + n * np.dtype(dt).itemsize, offset=off)
  v = np.lib.stride_tricks.as_strided(raw.view(dt) if st == n * np.dtype(dt).itemsize else np.frombuffer(raw.tobytes() + b'\0' * 8, dt), shape=(a['count'], n), strides=(st, np.dtype(dt).itemsize)).astype(np.float64)
  if a.get('normalized'): v = np.maximum(v / float(np.iinfo(dt).max), -1.0)   # packed (KHR_mesh_quantization) game files
  return v
def _src(t):   # the packed game file carries webp textures under EXT_texture_webp
  return t['source'] if 'source' in t else t['extensions']['EXT_texture_webp']['source']
def check(p):
  g, bin_ = load(p); out = []; nodes = g['nodes']
  for m in g.get('meshes', []):
    if any(p_.get('targets') for p_ in m['primitives']) and any(w != 0 for w in (m.get('weights') or [])):
      out.append('morph: mesh %s ships default weights %s (food/drink exported in its used state)' % (m.get('name'), m.get('weights')))
  for n in nodes:
    if 'weights' in n and any(w != 0 for w in n['weights']): out.append('morph: node %s weights %s' % (n.get('name'), n['weights']))
  def tex_mean(mat, slot):
    ti = mat.get('pbrMetallicRoughness', {}).get(slot, {}).get('index')
    if ti is None: return None
    import io; from PIL import Image
    im = g['images'][_src(g['textures'][ti])]; bv = g['bufferViews'][im['bufferView']]; o_ = bv.get('byteOffset', 0)
    return np.asarray(Image.open(io.BytesIO(bin_[o_:o_ + bv['byteLength']])).convert('RGBA'), np.float64).reshape(-1, 4).mean(0) / 255.0
  for n in nodes:
    nm = n.get('name', '')
    if 'mesh' not in n or not nm.endswith('_LOD0'): continue
    pr = g['meshes'][n['mesh']]['primitives']
    P = np.vstack([acc(g, bin_, q['attributes']['POSITION']) for q in pr]); t = np.array(n.get('translation', [0, 0, 0]))
    P = P * np.array(n.get('scale', [1, 1, 1])) + t   # packed files quantize positions: the node scale carries the size   # make.py exports content meshes with identity rotation/scale under their content node
    if re.search(r'_c_plate\d*_plate_LOD0$', nm):
      r = np.hypot(P[:, 0], P[:, 2]); y = P[:, 1]; R = r.max(); H = y.max() - y.min()
      if H < 0.015: out.append('plate: %s only %.1f mm high (a flat disc)' % (nm, H * 1000))
      foot = (y < y.min() + 0.0015) & (r > 0.3 * R) & (r < 0.75 * R); centre = (y < y.min() + 0.0015) & (r < 0.2 * R)
      if not foot.any() or centre.any(): out.append('plate: %s has no foot ring (it lies on its whole underside)' % nm)
      well = y[(r < 0.4 * R)].max(); rim = y[(r > 0.85 * R)].max()
      if rim - well < 0.007: out.append('plate: %s rim only %.1f mm above the well (no well, reads flat)' % (nm, (rim - well) * 1000))
    if re.search(r'_c_glass\d*_glass_LOD0$|_c_juice_bottle_LOD0$', nm):
      for q in pr:
        mat = g['materials'][q['material']]; a = mat.get('pbrMetallicRoughness', {}).get('baseColorFactor', [1, 1, 1, 1])[3]
        tex_alpha = 'baseColorTexture' in mat.get('pbrMetallicRoughness', {})
        if re.search(r'coloured glass', (mat.get('name') or '').lower()):
          # r5: thick coloured (green/amber) bottle glass may be OPAQUE - it nearly is in life, and clear glass over an
          # opaque liquid read as a candle in a sleeve for four rounds. It must then be dark (mean linear lum <= 0.10),
          # or it reads as painted plastic.
          tm_ = tex_mean(mat, 'baseColorTexture'); bc_ = np.array(mat.get('pbrMetallicRoughness', {}).get('baseColorFactor', [1, 1, 1, 1]), np.float64)[:3] * (tm_[:3] ** 2.2 if tm_ is not None else 1)
          lum_ = float(bc_ @ [0.2126, 0.7152, 0.0722])
          if lum_ > 0.10: out.append('glass: %s %s opaque coloured glass lum %.2f: too light, reads as plastic' % (nm, mat.get('name'), lum_))
          continue
        if mat.get('alphaMode') != 'BLEND' or (a >= 1 and not tex_alpha): out.append('glass: %s material %s is not see-through by alpha (mode %s): in the home it renders as a flat film' % (nm, mat.get('name'), mat.get('alphaMode')))
        ti = mat.get('pbrMetallicRoughness', {}).get('baseColorTexture', {}).get('index')
        if ti is not None:
          import io; from PIL import Image
          im = g['images'][_src(g['textures'][ti])]; bv = g['bufferViews'][im['bufferView']]; o_ = bv.get('byteOffset', 0)
          A = np.asarray(Image.open(io.BytesIO(bin_[o_:o_ + bv['byteLength']])).convert('RGBA'), np.float64) / 255.0; h_ = A.shape[0]
          # r4: judge the rows the MID-WALL actually samples (UVs of vertices at 25-50 % of the height), not a fixed
          # image band: a bottle's shoulder and neck may be denser on purpose (glass seen at a slant reads as glass from
          # above) and their rows fell inside the old fixed band
          T_ = acc(g, bin_, q['attributes']['TEXCOORD_0']); Pq = acc(g, bin_, q['attributes']['POSITION']); yq = Pq[:, 1]
          sel = (yq > yq.min() + 0.25 * (yq.max() - yq.min())) & (yq < yq.min() + 0.5 * (yq.max() - yq.min()))
          v0, v1 = (np.clip(T_[sel, 1].min(), 0, 1), np.clip(T_[sel, 1].max(), 0, 1)) if sel.any() else (0.2, 0.6)
          band = A[int(v0 * h_):max(int(v1 * h_), int(v0 * h_) + 1)]; al = band[..., 3].mean(); lum = ((band[..., :3] ** 2.2) @ [0.2126, 0.7152, 0.0722]).mean()
          if al > 0.12 or al * lum > 0.05: out.append('clear: %s %s mid-wall alpha %.2f, alpha x luminance %.3f: reads frosted/milky, not clear glass' % (nm, mat.get('name'), al, al * lum))
      r = np.hypot(P[:, 0], P[:, 2]); y = P[:, 1]; mid = np.abs(y - (y.min() + y.max()) / 2) < 0.3 * (y.max() - y.min())
      rs = np.unique(np.round(r[mid], 4))
      if len(rs) < 2 or rs.max() - rs.min() < 0.0015: out.append('glass: %s has no wall thickness (single skin)' % nm)
  for n in nodes:
    nm = n.get('name', '')
    if 'mesh' not in n or not nm.endswith('_LOD0'): continue
    stuffed = re.search(r'pillow|cushion|bolster', nm); drape_ = re.search(r'duvet|throw|knit|topsheet|blanket|counterpane|quilt', nm)
    if not (stuffed or drape_): continue
    for q in g['meshes'][n['mesh']]['primitives']:
      if 'NORMAL' not in q['attributes']: out.append('soft: %s has no NORMAL attribute (flat-shaded in game)' % nm); continue
      P = acc(g, bin_, q['attributes']['POSITION']) * np.array(n.get('scale', [1, 1, 1])); N = acc(g, bin_, q['attributes']['NORMAL']); N = N[:, :3] / (np.linalg.norm(N[:, :3], axis=1, keepdims=True) + 1e-12); I = acc(g, bin_, q['indices']).astype(int).reshape(-1, 3)
      fn = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); key = np.round(P / 1e-4).astype(np.int64); _, vid = np.unique(key, axis=0, return_inverse=True); vid = vid.ravel()
      acc_n = np.zeros((vid.max() + 1, 3)); np.add.at(acc_n, vid[I].ravel(), np.repeat(fn, 3, axis=0)); acc_n /= np.linalg.norm(acc_n, axis=1, keepdims=True) + 1e-12
      fu = fn / (np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12); flat = (np.einsum('ij,ikj->ik', fu, N[I]) > 0.99995).all(1).mean()
      if stuffed:
        sm = float(np.mean(np.einsum('ij,ij->i', N, acc_n[vid])))
        if sm < 0.97: out.append('soft: %s vertex normals not smooth (mean dot %.3f): faceted in game' % (nm, sm))
        E = {}
        for f, tri in enumerate(vid[I]):
          for a_, b_ in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])): E.setdefault((min(a_, b_), max(a_, b_)), []).append(f)
        d = np.array([fu[fs[0]] @ fu[fs[1]] for fs in E.values() if len(fs) == 2]); cr = float((d < math.cos(math.radians(40))).mean()) if len(d) else 0.0
        if cr > 0.005: out.append('soft: %s %.1f %% of edges creased over 40 deg (knife seam / pinched corners)' % (nm, cr * 100))
      elif flat > 0.4: out.append('soft: %s %.0f %% flat-shaded triangles' % (nm, flat * 100))
  for n in nodes:
    nm = n.get('name', '')
    if 'mesh' not in n or not nm.endswith('_LOD0'): continue
    for q in g['meshes'][n['mesh']]['primitives']:
      mat = g['materials'][q['material']] if 'material' in q else {}; pb = mat.get('pbrMetallicRoughness', {}); mname = (mat.get('name') or '').lower()
      met = pb.get('metallicFactor', 1.0); ro = pb.get('roughnessFactor', 1.0); tm = tex_mean(mat, 'metallicRoughnessTexture')
      if tm is not None: met *= tm[2]; ro *= tm[1]
      if met >= 0.9 and ro < 0.45:
        P = acc(g, bin_, q['attributes']['POSITION']) * np.array(n.get('scale', [1, 1, 1])); I = acc(g, bin_, q['indices']).astype(int).reshape(-1, 3)
        fn = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); ar = np.linalg.norm(fn, axis=1) / 2; fu = fn / (2 * ar[:, None] + 1e-12)
        k_ = np.hstack([np.round(fu / 0.03), np.round((np.einsum('ij,ij->i', fu, P[I[:, 0]]) / 0.002))[:, None]]).astype(np.int64)
        _, inv = np.unique(k_, axis=0, return_inverse=True); big = np.bincount(inv.ravel(), ar).max()
        if big > 0.005: out.append('blown: %s %s metal rough %.2f with a %.0f cm2 flat face: mirrors the sky white in game' % (nm, mat.get('name'), ro, big * 1e4))
      if re.search(r'juice|water|milk|liquid', mname):
        bc = np.array(pb.get('baseColorFactor', [1, 1, 1, 1]), np.float64); tb = tex_mean(mat, 'baseColorTexture')
        if tb is not None: bc = bc * np.r_[tb[:3] ** 2.2, tb[3]]
        if mat.get('alphaMode') == 'BLEND' and 0.35 < bc[3] < 0.97: out.append('liquid: %s %s alpha %.2f: half-opaque liquid bands the background through it' % (nm, mat.get('name'), bc[3]))
        elif (mat.get('alphaMode') in (None, 'OPAQUE') or bc[3] >= 0.97) and not re.search(r'milk|white', mname):
          lum = float(bc[:3] @ [0.2126, 0.7152, 0.0722]); sat = float((bc[:3].max() - bc[:3].min()) / max(bc[:3].max(), 1e-6))
          if lum > 0.25 or sat < 0.6: out.append('liquid: %s %s opaque liquid lum %.2f sat %.2f: pastel solid, not a liquid' % (nm, mat.get('name'), lum, sat))
  eggs = []
  for n in nodes:
    if 'mesh' in n and re.search(r'_egg\d+_LOD0$', n.get('name', '')):
      P = np.vstack([acc(g, bin_, q['attributes']['POSITION']) for q in g['meshes'][n['mesh']]['primitives']]) * np.array(n.get('scale', [1, 1, 1])) + np.array(n.get('translation', [0, 0, 0]))
      c = P.mean(0); _, _, Vt = np.linalg.svd(P - c, full_matrices=False); ax_ = Vt[0]   # the egg's long axis
      t = (P - c) @ ax_; rr = np.linalg.norm((P - c) - np.outer(t, ax_), axis=1); bins = np.linspace(t.min(), t.max(), 41)
      idx = np.clip(np.digitize(t, bins) - 1, 0, 39); rp = np.array([rr[idx == b].max() if (idx == b).any() else 0.0 for b in range(40)])
      eggs.append((n['name'], P, c, ax_, bins, rp))
  for i in range(len(eggs)):
    for j in range(len(eggs)):
      if i == j: continue
      _, _, c, ax_, bins, rp = eggs[j]; Q = eggs[i][1] - c; t = Q @ ax_; rr = np.linalg.norm(Q - np.outer(t, ax_), axis=1)
      inside = (t > bins[0]) & (t < bins[-1]) & (rr < 0.98 * np.interp(t, (bins[:-1] + bins[1:]) / 2, rp)); k = int(inside.sum())
      if k: out.append('eggs: %d vertices of %s inside %s (eggs overlap)' % (k, eggs[i][0], eggs[j][0]))
  if any('scan' in (m.get('name') or '').lower() for m in g.get('materials', [])):
    ok = False
    for n in nodes:
      try: t_ = json.loads((n.get('extras') or {}).get('tw', '{}'))
      except Exception: t_ = {}
      if isinstance(t_, dict) and t_.get('credit') and re.match(r'CC0|CC-BY', str(t_.get('licence', ''))): ok = True
    if not ok: out.append('credit: a scan material ships without a node carrying credit + CC0/CC-BY licence')
  return out
if __name__ == '__main__':
  bad = 0
  for p in sys.argv[1:]:
    o = check(p); bad += bool(o)
    print('TABLEWARE_GATE', 'FAIL' if o else 'PASS', p, '; '.join(o))
  sys.exit(1 if bad else 0)
