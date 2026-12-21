#!/usr/bin/env python3
"""Close-up finish gate (21 Dec factory round 2, Unmaking household/devices; numpy + PIL, no Blender).

Bug classes the fresh reviewer found at the game's 3-3.5x close-ups that glb_audit did not catch:
  mirror  metal with effective roughness < 0.15 (factor x MR-texture green mean): mirrors the hall's brown ground and
          reads as orange plastic / wood streaks (coffee machine group head 0.07). FAIL. Names with 'mirror' are exempt.
  micro   a glossy dielectric (roughness < 0.3) whose normal map jitters texel to texel (mean |dN| between neighbours
          > 0.008): per-texel white-noise height reads as blocky pixel dents at close-up (desk telephone bakelite: 0.023
          at 256 px). Smooth orange peel (< 0.003) passes at any size. FAIL.
  blown   opaque, non-metal, non-emissive base colour with linear mean > 0.78: renders as a paper-white cut-out with
          no shading (phone charger 0.80, gauge face 0.90). FAIL. Glazed ceramics / porcelain (real white ~0.8-0.9) and
          lamps are exempt.
  python3 qa/finish_gate.py A.glb [B.glb ...] [--json out.json]     exit 1 if any FAIL
"""
import sys, json, struct, io, re
import numpy as np
from PIL import Image

def load(p):
  b = open(p, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + jl])
  bl = struct.unpack('<I', b[20 + jl:24 + jl])[0]; return j, b[28 + jl:28 + jl + bl]

def img(j, bin_, ti, cache):
  if ti in cache: return cache[ti]
  t = j['textures'][ti]; src = t.get('source')
  for e in t.get('extensions', {}).values(): src = e.get('source', src)
  im = j['images'][src]; bv = j['bufferViews'][im['bufferView']]
  d = bin_[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]
  try: a = Image.open(io.BytesIO(d)); a.load()
  except Exception: a = None
  cache[ti] = a; return a

def lin(a): a = np.asarray(a, np.float32) / 255; return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)

def mesh_extent(j, mats_of_interest):
  """largest accessor extent (m) of any primitive using each material (quantized meshes report min/max in node scale; good enough)"""
  out = {}
  for m in j.get('meshes', []):
    for pr in m['primitives']:
      mi = pr.get('material'); a = j['accessors'][pr['attributes']['POSITION']]
      if mi is None or 'min' not in a: continue
      ext = max(np.array(a['max']) - np.array(a['min'])); out[mi] = max(out.get(mi, 0), float(ext))
  return out

def audit(p):
  j, bin_ = load(p); cache = {}; res = []
  for mi, m in enumerate(j.get('materials', [])):
    nm = m.get('name', '?'); pbr = m.get('pbrMetallicRoughness', {}); ex = m.get('extensions', {})
    metal = pbr.get('metallicFactor', 1.0); rough = pbr.get('roughnessFactor', 1.0)
    mr = pbr.get('metallicRoughnessTexture')
    if mr:
      a = img(j, bin_, mr['index'], cache)
      if a is not None:
        x = np.asarray(a.convert('RGB'), np.float32) / 255; rough *= float(x[..., 1].mean()); metal *= float(x[..., 2].mean())
    transm = ex.get('KHR_materials_transmission', {}).get('transmissionFactor', 0)
    emis = max(m.get('emissiveFactor', [0, 0, 0])) > 0.05
    if metal >= 0.5 and rough < 0.15 and 'mirror' not in nm.lower():
      res.append(('FAIL', 'mirror', nm, 'metal roughness %.2f < 0.15' % rough))
    nt = m.get('normalTexture')
    if nt and metal < 0.5 and rough < 0.28 and not transm:
      a = img(j, bin_, nt['index'], cache)
      if a is not None:
        x = np.asarray(a.convert('RGB'), np.float32)[..., :2] / 127.5 - 1
        jit = float(np.abs(np.diff(x, axis=0)).mean() + np.abs(np.diff(x, axis=1)).mean()) / 2
        if jit > 0.008: res.append(('FAIL', 'micro', nm, 'glossy (%.2f) normal map texel jitter %.4f > 0.008 (%dx%d)' % (rough, jit, a.size[0], a.size[1])))
    if metal < 0.5 and not transm and not emis and not re.search(r'glaz|porcelain|ceramic|china|lamp|emissive', nm, re.I):
      bc = np.array(pbr.get('baseColorFactor', [1, 1, 1, 1])[:3], np.float32); bt = pbr.get('baseColorTexture')
      if bt:
        a = img(j, bin_, bt['index'], cache)
        if a is not None: bc = bc * lin(a.convert('RGB').resize((128, 128))).reshape(-1, 3).mean(0)
      if float(bc.mean()) > 0.78: res.append(('FAIL', 'blown', nm, 'base colour linear mean %.2f > 0.78' % bc.mean()))
  v = 'FAIL' if any(r[0] == 'FAIL' for r in res) else 'PASS'
  return {'glb': p, 'verdict': v, 'findings': [dict(sev=a, rule=b, material=c, what=d) for a, b, c, d in res]}

if __name__ == '__main__':
  a = sys.argv[1:]; js = None
  if '--json' in a: k = a.index('--json'); js = a[k + 1]; a = a[:k] + a[k + 2:]
  out = [audit(p) for p in a]
  for o in out:
    print('FINISH_GATE', o['verdict'], o['glb'])
    for f in o['findings']: print('  ', f['sev'], f['rule'], f['material'], '-', f['what'])
  if js: json.dump(out, open(js, 'w'), indent=1)
  sys.exit(1 if any(o['verdict'] == 'FAIL' for o in out) else 0)
