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
      r = np.hypot(P[:, 0], P[:, 2]); y = P[:, 1]; mid = np.abs(y - (y.min() + y.max()) / 2) < 0.3 * (y.max() - y.min())
      rs = np.unique(np.round(r[mid], 4))
      if len(rs) < 2 or rs.max() - rs.min() < 0.0015: out.append('glass: %s has no wall thickness (single skin)' % nm)
  return out
if __name__ == '__main__':
  bad = 0
  for p in sys.argv[1:]:
    o = check(p); bad += bool(o)
    print('TABLEWARE_GATE', 'FAIL' if o else 'PASS', p, '; '.join(o))
  sys.exit(1 if bad else 0)
