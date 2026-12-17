"""Small-detail gate (16 Dec, owner eye review of 20 items: things that read real carry their small parts, the ones
sent back were plain: laptop wear, console vents/seams/buttons, torch knurling and bezel, switch plate screws and wire,
telephone dial and coiled cord). Pure python (reads the glb), runs anywhere, any pipeline.

  python3 detail_gate.py ITEM.glb [--type T] [--json OUT.json]

Two measures on LOD0 (nodes named *_LOD1/2 are skipped):
  details  - every detail group listed for the type in qa/detail_requirements.json must be present: a node, mesh or
             material whose name holds one of the group's words, and (for 'geo' groups, the default) real geometry
             under that node or using that material (>= 1 triangle). A group marked "mat": true may be a material only
             (knurling as a normal map, wear in the texture). Missing group = FAIL.
  small    - separate small parts: connected pieces (shared vertices) whose box is 0.5 mm .. SMALL_FRAC (12 %) of the
             item's largest side. Screws, buttons, feet, keys, rivets, links. Below the type's min_small = FAIL;
             types without a minimum are only reported (calibrate before setting one).
Types not in the file: report only (PASS with 'no detail list'). use_gate.py runs this and FAILS on a detail FAIL.
Each pipeline thread owns its own types' lists; add words the way your builder names parts.
"""
import sys, os, json, struct
HERE = os.path.dirname(os.path.abspath(__file__))
REQ = json.load(open(os.path.join(HERE, 'detail_requirements.json')))
SMALL_FRAC = float(os.environ.get('SMALL_FRAC', '0.12'))
CT = {5120: 'b', 5121: 'B', 5122: 'h', 5123: 'H', 5125: 'I', 5126: 'f'}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

def load(p):
  b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n])
  o = 20 + n; B = b[o + 8:o + 8 + struct.unpack('<I', b[o:o + 4])[0]] if len(b) > o + 8 else b''
  return j, B

def acc(j, B, i):
  import numpy as np
  a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']] if 'bufferView' in a else None
  k = NC[a['type']]; dt = np.dtype('<' + CT[a['componentType']])
  if bv is None or bv.get('extensions'): return None   # meshopt-compressed: decode first (qa/unpack.mjs)
  off = bv.get('byteOffset', 0) + a.get('byteOffset', 0); st = bv.get('byteStride', 0)
  if st and st != k * dt.itemsize:
    raw = np.frombuffer(B, dtype=np.uint8, count=st * (a['count'] - 1) + k * dt.itemsize, offset=off)
    return np.stack([np.frombuffer(raw[r * st:r * st + k * dt.itemsize].tobytes(), dtype=dt) for r in range(a['count'])])
  return np.frombuffer(B, dtype=dt, count=a['count'] * k, offset=off).reshape(a['count'], k)

def world(j):
  import numpy as np
  def m4(n):
    if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
    t = n.get('translation', [0, 0, 0]); r = n.get('rotation', [0, 0, 0, 1]); s = n.get('scale', [1, 1, 1])
    x, y, z, w = r
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    M = np.eye(4); M[:3, :3] = R * np.array(s); M[:3, 3] = t; return M
  par = {}
  for i, n in enumerate(j.get('nodes', [])):
    for c in n.get('children', []): par[c] = i
  W = {}
  def get(i):
    if i not in W: W[i] = (get(par[i]) if i in par else np.eye(4)) @ m4(j['nodes'][i])
    return W[i]
  for i in range(len(j.get('nodes', []))): get(i)
  return W, par

def islands(idx, nv):
  import numpy as np
  p = np.arange(nv)
  def f(a):
    while p[a] != a: p[a] = p[p[a]]; a = p[a]
    return a
  for t in idx.reshape(-1, 3):
    a, b, c = f(t[0]), f(t[1]), f(t[2]); p[b] = a; p[f(c)] = a
  return np.array([f(i) for i in range(nv)])

def check(glb, typ=None):
  import numpy as np
  j, B = load(glb); nodes = j.get('nodes', []); mats = j.get('materials', []); W, par = world(j)
  def tw(n):
    e = (n.get('extras') or {}).get('tw')
    if isinstance(e, str):
      try: e = json.loads(e)
      except Exception: e = {}
    return e or {}
  # 16 Dec u3aduz: a building's rooms carry 'type' too; its parentless root (kind + id) is the item
  root = next((tw(nodes[i]) for i in range(len(nodes)) if i not in par and tw(nodes[i]).get('kind') and tw(nodes[i]).get('id')), None) or next((tw(n) for n in nodes if tw(n).get('type') and not tw(n).get('content')), None) or next((tw(nodes[i]) for i in range(len(nodes)) if i not in par and tw(nodes[i]).get('kind')), {})
  typ = typ or root.get('type') or os.path.basename(glb).split('_bl')[0].split('.')[0]
  iid = root.get('id') or os.path.basename(glb).split('_bl')[0].split('.')[0]
  spec = REQ.get('items', {}).get(iid) or REQ['types'].get(typ)   # an item's own list wins over its type's
  def lod_skip(i):
    k = i
    while k is not None:
      nm = nodes[k].get('name', '')
      if nm.endswith('_LOD1') or nm.endswith('_LOD2') or '_LOD1_' in nm or '_LOD2_' in nm: return True
      k = par.get(k)
    return False
  parts = []   # (node index, node name chain, material names, tris, extents of islands)
  allp = []
  for i, n in enumerate(nodes):
    if 'mesh' not in n or lod_skip(i): continue
    chain = []; k = i
    while k is not None: chain.append(nodes[k].get('name', '')); k = par.get(k)
    mesh = j['meshes'][n['mesh']]; tri = 0; mn = []; isl = []
    for pr in mesh.get('primitives', []):
      if pr.get('mode', 4) != 4 or 'POSITION' not in pr.get('attributes', {}): continue
      if 'material' in pr: mn.append(mats[pr['material']].get('name', ''))
      P = acc(j, B, pr['attributes']['POSITION'])
      if P is None: continue
      P = (W[i] @ np.c_[P, np.ones(len(P))].T).T[:, :3]; allp.append(P)
      I = acc(j, B, pr['indices']).ravel() if 'indices' in pr else np.arange(len(P))
      if I is None: continue
      tri += len(I) // 3
      # vertices split at UV/normal seams share a position, not an index: weld by position (0.05 mm) first
      q = np.round(P / 5e-5).astype(np.int64); _, inv = np.unique(q, axis=0, return_inverse=True); inv = inv.ravel()
      lab = islands(inv[I], inv.max() + 1)[inv]
      used = np.unique(inv[I]); labs = lab[np.isin(inv, used)]
      for L in np.unique(labs):
        Q = P[(lab == L)]; isl.append(float((Q.max(0) - Q.min(0)).max()))
    parts.append((i, ' '.join([n.get('name', ''), mesh.get('name', '')] + chain).lower(), [m.lower() for m in mn], tri, isl))
  if not allp: return {'file': glb, 'type': typ, 'verdict': 'SKIP', 'why': 'no readable geometry (meshopt? run qa/unpack.mjs)'}
  A = np.concatenate(allp); size = float((A.max(0) - A.min(0)).max())
  ext = [e for p in parts for e in p[4]]
  small = sum(1 for e in ext if 0.0005 <= e <= SMALL_FRAC * size)
  fails = []; got = {}
  if spec:
    for g, d in spec.get('details', {}).items():
      words = [w.lower() for w in (d if isinstance(d, list) else d.get('words', []))]
      mat_ok = isinstance(d, dict) and d.get('mat')
      hit = None
      for (i, nm, mn, tri, isl) in parts:
        if tri <= 0: continue
        if any(w in nm for w in words): hit = nodes[i].get('name'); break
        if any(w in m for m in mn for w in words): hit = 'material ' + next(m for m in mn if any(w in m for w in words)); break
      if hit is None and mat_ok:
        hit = next(('material ' + m.get('name', '') for m in mats if any(w in m.get('name', '').lower() for w in words)), None)
      got[g] = hit
      if hit is None: fails.append('missing detail: %s (%s)' % (g, '/'.join(words)))
    if spec.get('min_small') and small < spec['min_small']:
      fails.append('only %d small separate parts (type needs %d: screws, buttons, feet, keys...)' % (small, spec['min_small']))
  return {'file': glb, 'type': typ, 'item': iid, 'size_m': round(size, 3), 'small_parts': small, 'pieces': len(ext), 'details': got,
          'fails': fails, 'verdict': ('PASS' if not fails else 'FAIL') if spec else 'REPORT', 'note': None if spec else 'no detail list for this type in qa/detail_requirements.json'}

if __name__ == '__main__':
  a = sys.argv[1:]; typ = a[a.index('--type') + 1] if '--type' in a else None
  out = a[a.index('--json') + 1] if '--json' in a else None
  r = check(a[0], typ)
  print('DETAIL_GATE', r['verdict'], os.path.basename(a[0]), 'type', r['type'], 'small', r.get('small_parts'), 'of', r.get('pieces'), '; '.join(r.get('fails', []))[:500])
  if out: json.dump(r, open(out, 'w'), indent=1)
