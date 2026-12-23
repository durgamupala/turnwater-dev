#!/usr/bin/env python3
"""Era I stone gate (factory fix 21 Dec: quern shipped as a round rotary millstone with a loose rod beside it and a pale
glossy top; hand_axe as a glossy flat oval with vertical sides; knapping_kit core as a smooth black ball).
  python3 qa/stone_gate.py A.glb [B.glb ...] [--json out.json]        exit 1 if any glb FAILs

  gloss   stone/flint material (name, or the item id when the material name says nothing: Material_0) whose roughness
          (factor x metallicRoughness G, over the texels its UVs use) is < GLOSS_MIN (0.35) on more than GLOSS_SHARE
          (50 %) of the surface: wet/polished sheen, stone reads as soap, agate, plastic. Fresh flint scars are waxy, not
          glossy (0.4-0.5); cortex, ground stone and cobbles 0.7-0.9. FAIL. Mean < 0.45 on ground stone: WARN.
  stray   a connected piece of mesh (LOD0 or single-level part) whose nearest vertex is more than STRAY_GAP (5 cm) from
          every other piece's and that holds < 10 % of the vertices: a loose helper/rod/debris lying beside the item. FAIL.
  form    era I forms (ids from the file name or tw.type):
            quern     must be a SADDLE quern: footprint length/width >= 1.35 (a round one is a rotary quern, Iron Age),
                      and tw.form must not say rotary. FAIL.
            hand_axe  biface: plan length/width 1.2-2.3, thickness/width 0.2-0.6, and no straight vertical side band
                      (vertex normals within 15 deg of horizontal on > 25 % of the area = an extruded slab). FAIL.
            knapping_kit  has a mesh node for each working part: core, flake(s), hammer(stone), billet/antler, hide. FAIL.
          Note: the gate cannot see flake scars; the reviewer still checks c_top/c_mid for conchoidal facets.
Reads meshopt game files through qa/unpack.mjs (glb_audit.unpack_if_needed, GT_DIR=/tmp/gt).
"""
import sys, os, re, json, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glb_audit as GA

STONE = re.compile(r'stone|rock|flint|chert|quern|granite|sandstone|basalt|quartzite|pebble|cobble|hand_?axe|biface|knapp|scan', re.I)
GLOSS_MIN = float(os.environ.get('GLOSS_MIN', 0.35)); GLOSS_SHARE = float(os.environ.get('GLOSS_SHARE', 0.5))
STRAY_GAP = float(os.environ.get('STRAY_GAP', 0.05))

def quat_m(q):
  x, y, z, w = q
  return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                   [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def node_mats(J):
  M = {}
  def walk(i, P):
    n = J['nodes'][i]
    if 'matrix' in n: L = np.array(n['matrix']).reshape(4, 4).T
    else:
      L = np.eye(4); L[:3, :3] = quat_m(n.get('rotation', [0, 0, 0, 1])) * np.array(n.get('scale', [1, 1, 1]))[None]; L[:3, 3] = n.get('translation', [0, 0, 0])
    W = P @ L; M[i] = W
    for c in n.get('children', []): walk(c, W)
  for s in J.get('scenes', [{}])[J.get('scene', 0)].get('nodes', []): walk(s, np.eye(4))
  return M

def meshes_world(J, B):
  """(name, world verts, tris) for every LOD0 / single-level mesh node"""
  out = []
  for i, W in node_mats(J).items():
    n = J['nodes'][i]
    if 'mesh' not in n or re.search(r'_LOD[12]$', n.get('name', '')): continue
    for pr in J['meshes'][n['mesh']]['primitives']:
      V = GA.acc(J, B, pr['attributes']['POSITION']); V = V @ W[:3, :3].T + W[:3, 3]
      T = GA.acc(J, B, pr['indices']).astype(np.int64).reshape(-1, 3) if 'indices' in pr else np.arange(len(V)).reshape(-1, 3)
      out.append((n.get('name', ''), V, T))
  return out

def components(V, T):
  p = np.arange(len(V))
  def f(a):
    while p[a] != a: p[a] = p[p[a]]; a = p[a]
    return a
  # weld by position first (meshes are split at UV seams)
  key = np.round(V / 1e-4).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
  rep = {}
  for v, k in enumerate(inv): rep.setdefault(k, v); p[v] = rep[k]
  for a, b, c in T:
    ra, rb, rc = f(a), f(b), f(c)
    p[rb] = ra; p[f(rc)] = ra
  return np.array([f(i) for i in range(len(V))])

def item_id(path, J):
  for n in J.get('nodes', []):
    tw = (n.get('extras') or {}).get('tw')
    if tw:
      try: t = json.loads(tw) if isinstance(tw, str) else tw; return t.get('type') or os.path.basename(path)[:-4], t
      except Exception: pass
  return os.path.basename(path)[:-4], {}

def check(path):
  src = GA.unpack_if_needed(path)
  if not src: return {'file': path, 'verdict': 'FAIL', 'issues': ['cannot decode (meshopt): set GT_DIR']}
  J, B = GA.load(src); iid, tw = item_id(path, J); iss, warn = [], []
  # gloss
  masks = GA.uv_masks(J, B, 256); cache = {}
  for mi, m in enumerate(J.get('materials', [])):
    nm = m.get('name') or ''
    if not (STONE.search(nm) or STONE.search(iid)): continue
    pbr = m.get('pbrMetallicRoughness', {}); rf = float(pbr.get('roughnessFactor', 1.0)); im = GA.tex(J, B, pbr.get('metallicRoughnessTexture'), cache)
    if im is None: r = np.full(1, rf)
    else:
      g = im[..., 1] * rf; mk = masks.get(mi)
      if mk is not None and mk.shape != g.shape:
        from PIL import Image as _I; mk = np.asarray(_I.fromarray(mk.astype(np.uint8) * 255).resize(g.shape[::-1])) > 0
      r = g[mk] if mk is not None and mk.any() else g.ravel()
    share = float((r < GLOSS_MIN).mean())
    if share > GLOSS_SHARE: iss.append('gloss: %s roughness < %.2f on %d%% of it (mean %.2f): stone reads polished/wet' % (nm, GLOSS_MIN, share * 100, r.mean()))
    elif r.mean() < 0.45 and not re.search(r'flint|chert|obsidian|axe|knapp', nm + iid, re.I): warn.append('gloss: %s mean roughness %.2f' % (nm, r.mean()))
  # stray pieces
  ms = meshes_world(J, B); pieces = []; total = 0
  for nm, V, T in ms:
    c = components(V, T); total += len(V)
    for k in np.unique(c): pieces.append((nm, V[c == k]))
  for i, (nm, s) in enumerate(pieces):
    if len(s) > 0.1 * total or len(pieces) < 2: continue
    o = np.concatenate([q for j, (_, q) in enumerate(pieces) if j != i]); o = o[:: max(1, len(o) // 6000)]; s_ = s[:: max(1, len(s) // 400)]
    gap = min(np.linalg.norm(s_[k:k + 100, None] - o[None], axis=2).min() for k in range(0, len(s_), 100))   # nearest vertex of anything else
    if gap > STRAY_GAP:
      ext = s.max(0) - s.min(0); iss.append('stray: a loose piece of %s (%d verts, %.0f x %.0f x %.0f cm) lies %.0f cm from everything else' % (nm, len(s), *(ext * 100), gap * 100))
  # era I form
  if ms:
    A = np.concatenate([V for _, V, _ in ms]); lo, hi = A.min(0), A.max(0); ext = hi - lo   # glTF: y up
    hx, hz = sorted((ext[0], ext[2]), reverse=True)
    if re.search(r'quern', iid, re.I):
      if hx / max(hz, 1e-6) < 1.35: iss.append('form: quern footprint %.0f x %.0f cm is round (rotary quern, Iron Age); era I is a saddle quern (long oval slab, L/W >= 1.35)' % (hx * 100, hz * 100))
      if re.search(r'rotary', json.dumps(tw), re.I): iss.append('form: tw says rotary quern (Iron Age) in era I')
    if re.search(r'hand_?axe|biface', iid, re.I):
      th = ext[1]; lw = hx / max(hz, 1e-6); tw_ = th / max(hz, 1e-6)
      if not 1.2 <= lw <= 2.3: iss.append('form: hand axe plan L/W %.2f (biface 1.2-2.3)' % lw)
      if not 0.2 <= tw_ <= 0.6: iss.append('form: hand axe thickness/width %.2f (biface 0.2-0.6)' % tw_)
      side = 0; tot = 0
      for nm, V, T in ms:
        a = V[T[:, 1]] - V[T[:, 0]]; b = V[T[:, 2]] - V[T[:, 0]]; nn = np.cross(a, b); ar = np.linalg.norm(nn, axis=1); ok = ar > 0
        ny = np.abs(nn[ok, 1]) / ar[ok]; side += ar[ok][ny < math.sin(math.radians(15))].sum(); tot += ar[ok].sum()
      if tot and side / tot > 0.25: iss.append('form: %d%% of the hand axe faces stand vertical: an extruded slab (soap bar), not a lenticular biface' % (100 * side / tot))
  if re.search(r'knapping', iid, re.I):   # the kit's working parts (brief: core, flakes, hammerstone, antler billet, hide)
    names = ' '.join(n.get('name', '') for n in J.get('nodes', []) if 'mesh' in n)
    for part, rx in (('flint core', r'core'), ('flakes', r'flake'), ('hammerstone', r'hammer'), ('antler billet', r'billet|antler'), ('hide', r'hide')):
      if not re.search(rx, names, re.I): iss.append('form: knapping kit has no %s mesh (node names: %s)' % (part, names[:80]))
  return {'file': path, 'item': iid, 'verdict': 'FAIL' if iss else ('WARN' if warn else 'PASS'), 'issues': iss, 'warn': warn}

if __name__ == '__main__':
  a = sys.argv[1:]; js = None
  if '--json' in a: k = a.index('--json'); js = a[k + 1]; a = a[:k] + a[k + 2:]
  R = [check(p) for p in a]
  for r in R: print('STONE_GATE', r['verdict'], r['file'], '; '.join(r['issues'] + r['warn']))
  if js: json.dump(R, open(js, 'w'), indent=1)
  sys.exit(1 if any(r['verdict'] == 'FAIL' for r in R) else 0)
