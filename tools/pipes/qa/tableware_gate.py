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
  clear   (round 2, "milky grey-green plastic cup") the glass/bottle base-colour image at mid height (v 0.4-0.8): mean
          alpha <= 0.12 and alpha x luminance <= 0.05 (a pale or grey fill at alpha reads frosted, not clear).
  eggs    no two *_egg<n>_LOD0 meshes overlap: no vertex of one egg lies inside the other (its own lathe profile about its long axis, 2 % margin)
          ("eggs sinking into each other").
  credit  a material named *scan* needs a node whose tw extras carry a credit and a CC0/CC-BY licence.
  morph   every mesh with morph targets ships default weights 0 (bpy 5.x left a new shape key at 1: the apple, the eggs
          and the juice were exported in their 'eaten/used' state).
"""
import json, struct, sys, re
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
  return np.lib.stride_tricks.as_strided(raw.view(dt) if st == n * np.dtype(dt).itemsize else np.frombuffer(raw.tobytes() + b'\0' * 8, dt), shape=(a['count'], n), strides=(st, np.dtype(dt).itemsize)).astype(np.float64)
def check(p):
  g, bin_ = load(p); out = []; nodes = g['nodes']
  for m in g.get('meshes', []):
    if any(p_.get('targets') for p_ in m['primitives']) and any(w != 0 for w in (m.get('weights') or [])):
      out.append('morph: mesh %s ships default weights %s (food/drink exported in its used state)' % (m.get('name'), m.get('weights')))
  for n in nodes:
    if 'weights' in n and any(w != 0 for w in n['weights']): out.append('morph: node %s weights %s' % (n.get('name'), n['weights']))
  for n in nodes:
    nm = n.get('name', '')
    if 'mesh' not in n or not nm.endswith('_LOD0'): continue
    pr = g['meshes'][n['mesh']]['primitives']
    P = np.vstack([acc(g, bin_, q['attributes']['POSITION']) for q in pr]); t = np.array(n.get('translation', [0, 0, 0]))
    P = P + t   # make.py exports content meshes with identity rotation/scale under their content node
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
        if mat.get('alphaMode') != 'BLEND' or (a >= 1 and not tex_alpha): out.append('glass: %s material %s is not see-through by alpha (mode %s): in the home it renders as a flat film' % (nm, mat.get('name'), mat.get('alphaMode')))
        ti = mat.get('pbrMetallicRoughness', {}).get('baseColorTexture', {}).get('index')
        if ti is not None:
          import io; from PIL import Image
          im = g['images'][g['textures'][ti]['source']]; bv = g['bufferViews'][im['bufferView']]; o_ = bv.get('byteOffset', 0)
          A = np.asarray(Image.open(io.BytesIO(bin_[o_:o_ + bv['byteLength']])).convert('RGBA'), np.float64) / 255.0; h_ = A.shape[0]
          band = A[int(0.2 * h_):int(0.6 * h_)]; al = band[..., 3].mean(); lum = ((band[..., :3] ** 2.2) @ [0.2126, 0.7152, 0.0722]).mean()
          if al > 0.12 or al * lum > 0.05: out.append('clear: %s %s mid-wall alpha %.2f, alpha x luminance %.3f: reads frosted/milky, not clear glass' % (nm, mat.get('name'), al, al * lum))
      r = np.hypot(P[:, 0], P[:, 2]); y = P[:, 1]; mid = np.abs(y - (y.min() + y.max()) / 2) < 0.3 * (y.max() - y.min())
      rs = np.unique(np.round(r[mid], 4))
      if len(rs) < 2 or rs.max() - rs.min() < 0.0015: out.append('glass: %s has no wall thickness (single skin)' % nm)
  eggs = []
  for n in nodes:
    if 'mesh' in n and re.search(r'_egg\d+_LOD0$', n.get('name', '')):
      P = np.vstack([acc(g, bin_, q['attributes']['POSITION']) for q in g['meshes'][n['mesh']]['primitives']]) + np.array(n.get('translation', [0, 0, 0]))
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
