# Small glTF-binary reader/writer and the game's skinning, in numpy (no Blender). Used by qa/rig_check.py, which
# plays a body the way the game does (three.js: a clip sets each joint's LOCAL rotation outright, not relative to the
# body's own rest; GLTFLoader normalises skin weights), and by qa/tests/rig_faults.py, which plants faults straight
# into a glb's own data (Blender's exporter would quietly normalise weights and rebuild bind matrices, hiding them).
import json, os, struct
import numpy as np

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

class Glb:
  def __init__(self, path):
    b = open(path, 'rb').read()
    magic, ver, total = struct.unpack('<III', b[:12])
    if magic != 0x46546C67: raise ValueError('not a glb: ' + path)
    o = 12; self.J = None; self.bin = b''
    while o < total:
      n, typ = struct.unpack('<II', b[o:o + 8]); chunk = b[o + 8:o + 8 + n]; o += 8 + n
      if typ == 0x4E4F534A: self.J = json.loads(chunk)
      elif typ == 0x004E4942: self.bin = bytearray(chunk)
    self.path = path

  # ---- accessors
  def _view(self, a):
    acc = self.J['accessors'][a]; bv = self.J['bufferViews'][acc['bufferView']]
    if 'EXT_meshopt_compression' in bv.get('extensions', {}):
      raise NotImplementedError('meshopt-compressed buffers (a shipped game asset); check the uncompressed source glb')
    dt = np.dtype(CT[acc['componentType']]); nc = NC[acc['type']]
    off = bv.get('byteOffset', 0) + acc.get('byteOffset', 0); stride = bv.get('byteStride') or dt.itemsize * nc
    return acc, dt, nc, off, stride

  def read(self, a, raw=False):
    acc, dt, nc, off, stride = self._view(a); cnt = acc['count']
    rows = np.ndarray((cnt, nc), dtype=dt, buffer=self.bin, offset=off, strides=(stride, dt.itemsize)).copy()
    if acc.get('normalized') and not raw:
      rows = rows.astype(np.float64) / float(np.iinfo(dt).max)
    if 'sparse' in acc: raise NotImplementedError('sparse accessor')
    return rows[:, 0] if nc == 1 else rows

  def write(self, a, vals):
    """Write values back into an accessor in place (same count and component type)."""
    acc, dt, nc, off, stride = self._view(a); cnt = acc['count']
    v = np.asarray(vals, dtype=np.float64).reshape(cnt, nc)
    if acc.get('normalized'): v = np.round(v * np.iinfo(dt).max)
    v = v.astype(dt)
    view = np.ndarray((cnt, nc), dtype=dt, buffer=self.bin, offset=off, strides=(stride, dt.itemsize)); view[...] = v
    if 'min' in acc and acc['type'] != 'MAT4':
      acc['min'] = [float(x) for x in v.min(0)]; acc['max'] = [float(x) for x in v.max(0)]

  def save(self, path):
    if self.J.get('buffers'): self.J['buffers'][0]['byteLength'] = len(self.bin)
    js = json.dumps(self.J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    bn = bytes(self.bin) + b'\0' * (-len(self.bin) % 4)
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + (8 + len(bn) if bn else 0))
    out += struct.pack('<II', len(js), 0x4E4F534A) + js
    if bn: out += struct.pack('<II', len(bn), 0x004E4942) + bn
    open(path, 'wb').write(out)

  # ---- nodes
  def names(self): return [n.get('name', 'node%d' % i) for i, n in enumerate(self.J['nodes'])]
  def parents(self):
    p = {}
    for i, n in enumerate(self.J['nodes']):
      for c in n.get('children', []): p[c] = i
    return p
  def find(self, name):
    for i, n in enumerate(self.J['nodes']):
      if n.get('name') == name: return i
    return None

# ---- maths (glTF quaternions are x, y, z, w)
def q2m(q):
  x, y, z, w = q; return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                                   [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                                   [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def m2q(m):
  m = np.asarray(m, float); t = np.trace(m)
  if t > 0:
    s = np.sqrt(t + 1) * 2; return np.array([(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, 0.25 * s])
  i = int(np.argmax(np.diag(m))); j, k = (i + 1) % 3, (i + 2) % 3
  s = np.sqrt(1 + m[i, i] - m[j, j] - m[k, k]) * 2; q = np.zeros(4)
  q[i] = 0.25 * s; q[j] = (m[j, i] + m[i, j]) / s; q[k] = (m[k, i] + m[i, k]) / s; q[3] = (m[k, j] - m[j, k]) / s
  return q
def axis_angle(axis, deg):
  a = np.asarray(axis, float); a = a / np.linalg.norm(a); t = np.radians(deg)
  K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
  return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K
def rot_angle(R): return float(np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))))
def trs(n):
  M = np.eye(4)
  if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
  S = np.diag(n.get('scale', [1, 1, 1])); R = q2m(n.get('rotation', [0, 0, 0, 1]))
  M[:3, :3] = R @ S; M[:3, 3] = n.get('translation', [0, 0, 0]); return M
def slerp(a, b, t):
  a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); d = float(a @ b)
  if d < 0: b, d = -b, -d
  if d > 0.9995: q = a + t * (b - a); return q / np.linalg.norm(q)
  th = np.arccos(d); return (np.sin((1 - t) * th) * a + np.sin(t * th) * b) / np.sin(th)

# names of skinned meshes that are worn or carried, never the body
NOT_BODY = ('scan_wear', 'sandal', 'hair', 'cloth', 'thread', 'shoe', 'boot', 'hat', 'tool', 'prop', 'brow', 'lash', 'eye', 'teeth', 'tongue')
def pick_body(g, mi):
  """Which skinned mesh node is the body. Size alone is wrong once a garment is subdivided or a sandal is dense,
  so: RIG_BODY_MESH env (node or mesh name) > a mesh with a skin-named material > drop worn/carried names >
  the mesh whose weights reach the most distinct joints (a body is weighted to every limb, a sandal to the foot) >
  vertex count as the tie-break."""
  J = g.J; nodes = J['nodes']; mats = J.get('materials', [])
  def nm(i): return (nodes[i].get('name', '') + ' ' + J['meshes'][nodes[i]['mesh']].get('name', '')).lower()
  def prims(i): return J['meshes'][nodes[i]['mesh']]['primitives']
  def nv(i): return sum(J['accessors'][p['attributes']['POSITION']]['count'] for p in prims(i))
  want = os.environ.get('RIG_BODY_MESH', '').lower()
  if want:
    hit = [i for i in mi if want in nm(i)]
    if hit: return max(hit, key=nv)
  def skinmat(i):
    for p in prims(i):
      m = p.get('material')
      if m is not None and m < len(mats) and mats[m].get('name', '').lower().startswith('skin'): return True
    return False
  c = [i for i in mi if skinmat(i)] or [i for i in mi if not any(k in nm(i) for k in NOT_BODY)] or list(mi)
  if len(c) == 1: return c[0]
  def reach(i):
    js = set()
    for p in prims(i):
      at = p['attributes']
      for jk, wk in (('JOINTS_0', 'WEIGHTS_0'), ('JOINTS_1', 'WEIGHTS_1')):
        if jk in at and wk in at:
          jj = g.read(at[jk]).astype(np.int64); ww = g.read(at[wk]).astype(np.float64)
          js.update(np.unique(jj[ww > 0.05]).tolist())
    return len(js)
  return max(c, key=lambda i: (reach(i), nv(i)))

class Rig:
  """The skinned body as the game sees it: node tree, skin joints, bind matrices, mesh."""
  def __init__(self, g):
    self.g = g; J = g.J; self.nodes = J['nodes']; self.N = g.names(); self.par = g.parents()
    mi = [i for i, n in enumerate(self.nodes) if 'mesh' in n and 'skin' in n]
    if not mi: raise ValueError('no skinned mesh')
    self.mesh_node = pick_body(g, mi); sk = J['skins'][self.nodes[self.mesh_node]['skin']]
    self.joints = list(sk['joints']); self.jn = [self.N[j] for j in self.joints]
    self.ibm = g.read(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1) if 'inverseBindMatrices' in sk else np.tile(np.eye(4), (len(self.joints), 1, 1))
    P, Nm, Jt, Wt, F = [], [], [], [], []; base = 0; self.prim_ranges = []
    for pr in J['meshes'][self.nodes[self.mesh_node]['mesh']]['primitives']:
      at = pr['attributes']; p = g.read(at['POSITION']).astype(np.float64); n = len(p)
      P.append(p); Nm.append(g.read(at['NORMAL']).astype(np.float64) if 'NORMAL' in at else np.zeros_like(p))
      js = [g.read(at[k]).astype(np.int64) for k in ('JOINTS_0', 'JOINTS_1') if k in at]
      ws = [g.read(at[k]).astype(np.float64) for k in ('WEIGHTS_0', 'WEIGHTS_1') if k in at]
      Jt.append(np.concatenate(js, 1)); Wt.append(np.concatenate(ws, 1))
      idx = g.read(pr['indices']).astype(np.int64).reshape(-1, 3) if 'indices' in pr else np.arange(n).reshape(-1, 3)
      F.append(idx + base); self.prim_ranges.append((base, base + n, pr)); base += n
    self.P = np.concatenate(P); self.Nrm = np.concatenate(Nm); self.F = np.concatenate(F)
    w = max(x.shape[1] for x in Wt)
    self.Jraw = np.concatenate([np.pad(x, ((0, 0), (0, w - x.shape[1]))) for x in Jt])
    self.Wraw = np.concatenate([np.pad(x, ((0, 0), (0, w - x.shape[1]))) for x in Wt])
    # what three.js uses: first 4 influences, normalised (GLTFLoader normalizeSkinWeights; an all-zero vertex -> (1,0,0,0))
    W4 = self.Wraw[:, :4].copy(); s = W4.sum(1)
    W4[s > 0] /= s[s > 0, None]; W4[s <= 0] = [1, 0, 0, 0]; self.W = W4; self.Ji = np.clip(self.Jraw[:, :4], 0, len(self.joints) - 1)
    e = np.concatenate([self.F[:, [0, 1]], self.F[:, [1, 2]], self.F[:, [2, 0]]]); e.sort(1)
    self.E = np.unique(e, axis=0)
    self.rest_local = {i: trs(n) for i, n in enumerate(self.nodes)}

  def world(self, local=None):
    """World matrices of every node; local = {node index: 4x4} overrides."""
    local = local or {}; W = {}
    def w(i):
      if i in W: return W[i]
      L = local.get(i, self.rest_local[i]); W[i] = (w(self.par[i]) @ L) if i in self.par else L; return W[i]
    for i in range(len(self.nodes)): w(i)
    return W

  def skin(self, W, normals=False):
    S = np.stack([W[j] @ self.ibm[k] for k, j in enumerate(self.joints)])   # per joint
    M = np.einsum('vk,vkij->vij', self.W, S[self.Ji])                       # blended per vertex
    p = np.einsum('vij,vj->vi', M[:, :3, :3], self.P) + M[:, :3, 3]
    if not normals: return p
    n = np.einsum('vij,vj->vi', M[:, :3, :3], self.Nrm); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return p, n

class Clips:
  """Animations of a motion glb, sampled the way three.js plays them, by joint name."""
  def __init__(self, g):
    self.g = g; self.N = g.names(); self.rest = {self.N[i]: n for i, n in enumerate(g.J['nodes'])}; self.clips = {}
    for a in g.J.get('animations', []):
      ch = {}
      for c in a['channels']:
        s = a['samplers'][c['sampler']]; t = g.read(s['input']).astype(np.float64); v = g.read(s['output']).astype(np.float64)
        if v.ndim == 1: v = v[:, None]
        if s.get('interpolation') == 'CUBICSPLINE': v = v[1::3]
        ch[(self.N[c['target']['node']], c['target']['path'])] = (t, v, s.get('interpolation', 'LINEAR'))
      self.clips[a.get('name', 'clip%d' % len(self.clips))] = ch
  def span(self, name):
    ts = [t for t, _, _ in self.clips[name].values()]; return min(t[0] for t in ts), max(t[-1] for t in ts)
  def sample(self, name, time):
    out = {}
    for (node, path), (t, v, ip) in self.clips[name].items():
      if time <= t[0]: x = v[0]
      elif time >= t[-1]: x = v[-1]
      else:
        i = int(np.searchsorted(t, time) - 1); f = (time - t[i]) / max(t[i + 1] - t[i], 1e-9)
        if ip == 'STEP': x = v[i]
        elif path == 'rotation': x = slerp(v[i], v[i + 1], f)
        else: x = v[i] * (1 - f) + v[i + 1] * f
      out.setdefault(node, {})[path] = x
    return out
