#!/usr/bin/env python3
"""Field gun + limber gate (town round, 22 Dec; vehicles/field_gun.py). numpy only; meshopt files are decoded with
qa/unpack.mjs (GT_DIR, default /tmp/gt) first.

  python3 qa/gun_gate.py GUN.glb LIMBER.glb [--json out.json]        exit 1 on any FAIL

Gun (root node extras tw, type field_gun):
  nodes    barrel (with a mesh under it), muzzle under barrel, crew_1..crew_4, trail_eye, wheel_left/right present
  bore     muzzle lies on the barrel's documented bore axis (tw.barrel.bore_axis_local) >= 1 m from the trunnions, and
           tw.barrel has recoil_m > 0 with an axis opposite the bore (the game slides the barrel back along it)
  pivots   every animated node (wheels, barrel) is a clean pivot: its mesh's bounding-box centre in the node's frame is
           on the axis (wheels: hub centre within 1 cm; packing must not have baked a quantization offset into it)
  stand    stands on both wheels AND the trail spade: wheel bottoms and a carriage point > 2 m behind the axle all at the
           ground (within 1 cm of the lowest point), and nothing else of the carriage within 3 cm of it
  crew     each crew_N on the ground, facing (node +Z) = tw.crew facing within 5 deg, no gun vertex within 0.22 m of
           the man's axis below 1.7 m (he would stand inside a wheel or the trail), within 4 m of the breech
  budget   3000-5200 triangles, textures <= GUN_TEX_MAX (1024: ONE atlas shared by gun and limber)
Limber (tw type gun_limber): hitch node at tw.tow.hitch_height_m of the gun (1 cm), lid node with a mesh,
  wheels on the ground, tow: the gun's trail eye turned about its axle by tw.tow.tow_pitch_deg reaches the hitch
  height within 2 cm, both glbs share the same wheel radius (they run in one column).
"""
import sys, os, json, struct, math, subprocess, shutil, tempfile
import numpy as np

def load(p):
  b = open(p, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + jl])
  bl = struct.unpack('<I', b[20 + jl:24 + jl])[0]; return j, b[28 + jl:28 + jl + bl]

def unpack(p):
  j, _ = load(p)
  if 'EXT_meshopt_compression' not in j.get('extensionsUsed', []): return p
  gt = os.environ.get('GT_DIR', '/tmp/gt'); here = os.path.dirname(os.path.abspath(__file__))
  if os.path.exists(os.path.join(here, 'unpack.mjs')): shutil.copy(os.path.join(here, 'unpack.mjs'), os.path.join(gt, 'unpack.mjs'))
  out = os.path.join(tempfile.gettempdir(), 'gun_gate_' + os.path.basename(p))
  subprocess.run(['node', os.path.join(gt, 'unpack.mjs'), os.path.abspath(p), out], cwd=gt, check=True, capture_output=True, timeout=120)
  return out

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def acc(j, b, i):
  a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']]; dt = np.dtype(CT[a['componentType']]); n = NC[a['type']]
  st = bv.get('byteStride', dt.itemsize * n); off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
  raw = np.frombuffer(b, np.uint8, count=st * (a['count'] - 1) + dt.itemsize * n, offset=off)
  out = np.lib.stride_tricks.as_strided(raw.view(dt) if st % dt.itemsize == 0 else raw, shape=(a['count'], n), strides=(st, dt.itemsize)).astype(np.float64)
  if a.get('normalized'): out /= float(np.iinfo(dt).max)
  return out

def qmat(q):
  x, y, z, w = q
  return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                   [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])

def local(n):
  M = np.eye(4)
  if 'matrix' in n: return np.array(n['matrix']).reshape(4, 4).T
  S = np.diag(n.get('scale', [1, 1, 1])); R = qmat(n.get('rotation', [0, 0, 0, 1]))
  M[:3, :3] = R @ S; M[:3, 3] = n.get('translation', [0, 0, 0]); return M

class Scene:
  def __init__(self, path):
    self.j, self.b = load(unpack(path)); J = self.j; self.W = {}; self.parent = {}; self.name = {}
    for i, n in enumerate(J['nodes']):
      self.name[i] = n.get('name', '#%d' % i)
      for c in n.get('children', []): self.parent[c] = i
    def walk(i, M):
      self.W[i] = M @ local(J['nodes'][i])
      for c in J['nodes'][i].get('children', []): walk(c, self.W[i])
    for r in J['scenes'][J.get('scene', 0)]['nodes']: walk(r, np.eye(4))
    self.by = {v: k for k, v in self.name.items()}
  def node(self, nm): return self.by.get(nm)
  def under(self, i):
    out = [i]
    for c in self.j['nodes'][i].get('children', []): out += self.under(c)
    return out
  def verts(self, i, frame=None, skip=None):
    """world (or frame-node-local) positions of every mesh at/under node i (not under node skip)"""
    P = []; sk = set(self.under(skip)) if skip is not None else set()
    for k in self.under(i):
      if k in sk: continue
      n = self.j['nodes'][k]
      if 'mesh' not in n: continue
      M = self.W[k] if frame is None else np.linalg.inv(self.W[frame]) @ self.W[k]
      for pr in self.j['meshes'][n['mesh']]['primitives']:
        v = acc(self.j, self.b, pr['attributes']['POSITION']); P.append(v @ M[:3, :3].T + M[:3, 3])
    return np.concatenate(P) if P else np.zeros((0, 3))
  def tris(self, i=None):
    t = 0
    for n in (self.j['nodes'] if i is None else [self.j['nodes'][k] for k in self.under(i)]):
      if 'mesh' in n:
        for pr in self.j['meshes'][n['mesh']]['primitives']: t += self.j['accessors'][pr['indices']]['count'] // 3
    return t
  def tw(self):
    for i, n in self.name.items():
      e = self.j['nodes'][i].get('extras', {})
      if 'tw' in e: return i, json.loads(e['tw']) if isinstance(e['tw'], str) else e['tw']
    return None, {}

def gate(gun, limber):
  out = []
  def add(rule, ok, msg, sev='FAIL'): out.append({'rule': rule, 'sev': 'PASS' if ok else sev, 'msg': msg})
  G = Scene(gun); ri, tw = G.tw()
  add('tw', tw.get('type') == 'field_gun', 'root tw type %s' % tw.get('type'))
  need = ['barrel', 'muzzle', 'trail_eye', 'wheel_left', 'wheel_right', 'carriage'] + ['crew_%d' % k for k in range(1, 5)]
  miss = [n for n in need if G.node(n) is None]; add('nodes', not miss, 'missing nodes %s' % miss if miss else 'all nodes present')
  if miss: return out
  bi, mz = G.node('barrel'), G.node('muzzle')
  add('nodes', mz in G.under(bi) and len(G.verts(bi)) > 0, 'muzzle under barrel, barrel carries a mesh')
  bt = tw.get('barrel', {}); ax = np.array(bt.get('bore_axis_local', [0, 0, 1]), float)
  mloc = (np.linalg.inv(G.W[bi]) @ G.W[mz])[:3, 3]; along = float(mloc @ ax); off = float(np.linalg.norm(mloc - along * ax))
  add('bore', along > 1.0 and off < 0.01, 'muzzle %.3f m along the bore axis, %.4f m off it' % (along, off))
  rax = np.array(bt.get('recoil_axis_local', bt.get('axis', [0, 0, 0])), float)
  add('bore', bt.get('recoil_m', 0) > 0.05 and float(rax @ ax) < -0.99, 'recoil %.2f m along %s (bore %s)' % (bt.get('recoil_m', 0), rax.tolist(), ax.tolist()))
  # pivots: barrel mesh symmetric about its own bore axis (x/y centre of the barrel tube near 0); wheels centred on the hub
  bv = G.verts(bi, frame=bi); core = bv[(bv @ ax > 0.15 * along) & (bv @ ax < 0.9 * along)]   # the plain chase: no sights/lever
  ck = (core.max(0) + core.min(0)) / 2
  ci = G.node('cradle')   # trunnion pins live on the cradle when there is one (the barrel is its child at the same origin)
  if ci is not None:
    add('pivots', bi in G.under(ci) and np.allclose(G.W[bi], G.W[ci], atol=1e-5), 'barrel is the cradle\'s child at the trunnion origin')
  pv_ = G.verts(ci, frame=bi, skip=bi) if ci is not None else bv
  pins = pv_[np.abs(pv_[:, 0]) > 0.15]   # trunnion pins: the only parts that far out sideways
  pc = (pins.max(0) + pins.min(0)) / 2 if len(pins) else np.array([9, 9, 9])
  add('pivots', len(pins) > 0 and abs(pc[1]) < 0.003 and abs(pc[2]) < 0.003, 'barrel node origin on the trunnion axis (pins centred %.4f, %.4f m off)' % (pc[1], pc[2]))
  add('pivots', abs(ck[0]) < 0.003 and abs(ck[1]) < 0.003, 'barrel chase centred on the node origin (off %.4f, %.4f m)' % (ck[0], ck[1]))
  allv = np.concatenate([G.verts(G.node(n)) for n in ('carriage', 'wheel_left', 'wheel_right', 'barrel')]); g0 = allv[:, 1].min()
  rad = []
  for w in ('wheel_left', 'wheel_right'):
    wi = G.node(w); v = G.verts(wi, frame=wi); c = (v.max(0) + v.min(0)) / 2; r = (v[:, 1].max() - v[:, 1].min()) / 2; rad.append(r)
    add('pivots', np.linalg.norm(c[1:]) < 0.01, '%s hub centre %.4f m from its pivot' % (w, np.linalg.norm(c[1:])))
    rr = np.hypot(v[:, 1], v[:, 2]); ring = v[rr > 0.985 * rr.max()]; ang = np.sort(np.unique(np.round(np.degrees(np.arctan2(ring[:, 2], ring[:, 1])), 1)))
    gap = float(np.max(np.diff(np.concatenate([ang, ang[:1] + 360])))) if len(ang) > 2 else 360.0; sag = rr.max() * (1 - math.cos(math.radians(gap / 2)))
    add('round', gap <= 360 / 32 + 0.2 and sag <= 0.004, '%s rim: largest step %.1f deg (%d+ sides), chord sag %.1f mm (round at 3 m: <= 4 mm)' % (w, gap, round(360 / gap), sag * 1000))
    add('stand', abs(G.verts(wi)[:, 1].min() - g0) < 0.01, '%s bottom %.3f m over the lowest point' % (w, G.verts(wi)[:, 1].min() - g0))
  wl, wr = G.W[G.node('wheel_left')][:3, 3], G.W[G.node('wheel_right')][:3, 3]; axle = (wl + wr) / 2
  d = wl - wr; add('stand', abs(d[0]) / np.linalg.norm(d) > 0.9999, 'wheels on one axle line (%.5f)' % (abs(d[0]) / np.linalg.norm(d)))
  cv = G.verts(G.node('carriage')); low = cv[cv[:, 1] < g0 + 0.01]; bwd = -(low[:, 2] - axle[2])
  add('stand', len(low) and bwd.min() > 2.0, 'carriage ground points %.2f-%.2f m behind the axle (the spade)' % (bwd.min() if len(low) else 0, bwd.max() if len(low) else 0))
  near = cv[(cv[:, 1] < g0 + 0.03) & (-(cv[:, 2] - axle[2]) < 2.0)]
  add('stand', len(near) == 0, '%d carriage points near the ground ahead of the spade' % len(near))
  # crew
  crew = {c['node']: c for c in tw.get('crew', [])}; breech = (G.W[bi] @ np.array([0, 0, -0.78, 1]))[:3]
  solid = allv[allv[:, 1] < g0 + 1.7]
  for k in range(1, 5):
    nm = 'crew_%d' % k; i = G.node(nm); M = G.W[i]; p = M[:3, 3]; f = M[:3, :3] @ np.array([0, 0, 1.0]); c = crew.get(nm, {})
    fa = np.array(c.get('facing', [0, 0, 0]), float); ang = math.degrees(math.acos(max(-1, min(1, float(f @ fa) / max(1e-9, np.linalg.norm(fa))))))
    dmin = float(np.min(np.hypot(solid[:, 0] - p[0], solid[:, 2] - p[2])))
    ok = abs(p[1] - g0) < 0.02 and ang < 5 and dmin > 0.22 and np.hypot(*(p - breech)[[0, 2]]) < 4 and c.get('role')
    add('crew', bool(ok), '%s %s: ground %.3f, facing off %.1f deg, clear %.2f m, %.2f m from the breech' % (nm, c.get('role'), p[1] - g0, ang, dmin, np.hypot(*(p - breech)[[0, 2]])))
  lod = tw.get('lod')
  if lod:   # near + far LOD as two root nodes in one glb (dawn battle spec: ~3000 near, ~600 far)
    t = G.tris(ri); add('budget', 2600 <= t <= 3500, 'gun near %d tris (under %s)' % (t, G.name[ri]))
    fi = G.node(lod['far']['node']); add('lod', fi is not None and fi not in G.under(ri), 'far LOD root node %s beside the near root' % lod['far']['node'])
    if fi is not None:
      tl = G.tris(fi); add('lod', 400 <= tl <= 800, 'far LOD %d tris' % tl)
      add('lod', all('_LOD' in G.name[k] for k in G.under(fi)[1:] if 'mesh' in G.j['nodes'][k]), 'far LOD meshes named *_LOD* (factory gates skip them)')
      nv = np.concatenate([G.verts(G.node(n)) for n in ('carriage', 'wheel_left', 'wheel_right', 'barrel', 'cradle')]); fv = G.verts(fi)
      d = np.abs(np.concatenate([nv.min(0) - fv.min(0), nv.max(0) - fv.max(0)]))
      add('lod', d.max() < 0.06, 'far LOD bounds within %.3f m of the near gun (no pop on the switch)' % d.max())
  else:
    t = G.tris(); add('budget', 3000 <= t <= 5200, 'gun %d tris' % t)
  ref = tw.get('size_ref')
  if ref:   # the game's placeholder footprint the art thread asked to match
    wx = abs(G.W[G.node('wheel_left')][0, 3]); mzp = G.W[mz][:3, 3]; cv2 = G.verts(G.node('carriage'))
    got = {'wheel_x': wx, 'wheel_r': float(np.mean(rad)), 'muzzle_z': float(mzp[2]), 'muzzle_y': float(mzp[1]), 'trail_z': float(cv2[:, 2].min())}
    for k, v in ref.items():
      if k in got: add('size', abs(got[k] - v) <= ref.get('tol_m', 0.1), '%s %.3f (placeholder %.3f)' % (k, got[k], v))
  # limber
  Lm = Scene(limber); li, ltw = Lm.tw(); add('tw', ltw.get('type') == 'gun_limber', 'limber tw type %s' % ltw.get('type'))
  miss = [n for n in ('hitch', 'lid', 'wheel_left', 'wheel_right', 'limber_body') if Lm.node(n) is None]; add('nodes', not miss, 'limber missing %s' % miss if miss else 'limber nodes present')
  if miss: return out
  lv = np.concatenate([Lm.verts(Lm.node(n)) for n in ('limber_body', 'wheel_left', 'wheel_right', 'lid')]); l0 = lv[:, 1].min()
  add('nodes', len(Lm.verts(Lm.node('lid'))) > 0, 'lid node carries the chest lid mesh')
  for w in ('wheel_left', 'wheel_right'):
    wi = Lm.node(w); v = Lm.verts(wi, frame=wi); c = (v.max(0) + v.min(0)) / 2
    add('pivots', np.linalg.norm(c[1:]) < 0.01, 'limber %s hub centre %.4f m from its pivot' % (w, np.linalg.norm(c[1:])))
    add('stand', abs(Lm.verts(wi)[:, 1].min() - l0) < 0.01, 'limber %s on the ground' % w)
    add('match', abs((v[:, 1].max() - v[:, 1].min()) / 2 - rad[0]) < 0.005, 'limber wheel radius = gun wheel radius')
  h = Lm.W[Lm.node('hitch')][:3, 3]; tow = tw.get('tow', {})
  add('hitch', abs(h[1] - l0 - tow.get('hitch_height_m', -9)) < 0.01, 'hitch %.3f m up, gun tw.tow says %.3f' % (h[1] - l0, tow.get('hitch_height_m', -9)))
  te = G.W[G.node('trail_eye')][:3, 3] - axle; a = math.radians(tow.get('tow_pitch_deg', 0))
  # pitch about the axle (x axis): trail end up = rotate the -Z arm upward
  zz, yy = te[2], te[1]; y2 = yy * math.cos(a) + (-zz) * math.sin(a)
  add('hitch', abs(axle[1] + y2 - g0 - tow.get('hitch_height_m', -9)) < 0.02, 'trail eye pitched %.1f deg reaches %.3f m (hitch %.3f)' % (tow.get('tow_pitch_deg', 0), axle[1] + y2 - g0, tow.get('hitch_height_m', -9)))
  t = Lm.tris(); add('budget', 2500 <= t <= 5200, 'limber %d tris' % t)
  for S_, nm in ((G, 'gun'), (Lm, 'limber')):
    from PIL import Image; import io
    for im in S_.j.get('images', []):
      bv = S_.j['bufferViews'][im['bufferView']]; o = bv.get('byteOffset', 0); I = Image.open(io.BytesIO(S_.b[o:o + bv['byteLength']]))
      add('budget', max(I.size) <= int(os.environ.get('GUN_TEX_MAX', 1024)), '%s texture %dx%d (one atlas shared by gun + limber)' % (nm, I.size[0], I.size[1]))
  return out

if __name__ == '__main__':
  a = sys.argv[1:]; js = None
  if '--json' in a: js = a[a.index('--json') + 1]; a = a[:a.index('--json')]
  out = gate(a[0], a[1]); bad = [o for o in out if o['sev'] == 'FAIL']
  for o in out: print('%-5s %-7s %s' % (o['sev'], o['rule'], o['msg']))
  print('GUN_GATE', 'FAIL' if bad else 'PASS')
  if js: json.dump({'verdict': 'FAIL' if bad else 'PASS', 'checks': out}, open(js, 'w'), indent=1)
  sys.exit(1 if bad else 0)
