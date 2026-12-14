#!/usr/bin/env python3
"""Decal gap: is every decal, label or sticker actually ON its surface? (numpy only, no Blender; job 43, 12 Dec)

A decal is a thin mesh laid over a host surface (a painted mark, a maker's plate, a label, a sticker). Three faults make
it read as pasted on in game:
  floating  the decal stands off the surface: a visible gap and a shadow line under it at grazing angles.
            FAIL when its typical gap (75th percentile) > DECAL_GAP_MAX (2 mm).
  sunk      the decal sits behind the host surface: it vanishes or shows only in patches.
            FAIL when more than DECAL_SINK_SHARE (10%) of it is behind the surface by > DECAL_SINK_MAX (0.2 mm).
  zfight    the decal lies exactly in the surface (median gap < DECAL_ZFIGHT, 0.05 mm): the two flicker through each other
            at distance. WARN.
  nohost    nothing under it within DECAL_REACH (5 cm): it hangs in the air. FAIL.
Decals are found by name (node, mesh or material: decal, label, sticker, emblem, badge, logo, insignia, stencil, plate
marking). The gap is measured from each decal vertex along its own normal (both ways) to the nearest other triangle, in
world space (node transforms applied). glbs with EXT_meshopt_compression are reported NOT_READ (unpack first).
  python3 qa/decal_gap.py A.glb [B.glb ...] [--json out.json]     exit 1 if any glb FAILs
"""
import json, os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb_audit import load, acc
E = lambda k, d: float(os.environ.get(k, d))
DECAL = re.compile(r'decal|label|sticker|emblem|badge|logo|insignia|stencil|marking', re.I)

def _trs(n):
  if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
  t = np.array(n.get('translation', [0, 0, 0]), float); x, y, z, w = n.get('rotation', [0, 0, 0, 1]); s = np.array(n.get('scale', [1, 1, 1]), float)
  R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
  M = np.eye(4); M[:3, :3] = R * s[None, :]; M[:3, 3] = t; return M

def meshes(J, B):
  """[(label, is_decal, P world (N,3), T (M,3), Nrm world (N,3) or None)] for every mesh node in the default scene."""
  out = []; nodes = J.get('nodes', [])
  sc = J.get('scenes', [{}])[J.get('scene', 0)] if J.get('scenes') else {'nodes': list(range(len(nodes)))}
  def walk(i, M):
    n = nodes[i]; W = M @ _trs(n)
    if 'mesh' in n:
      me = J['meshes'][n['mesh']]
      for pr in me['primitives']:
        if pr.get('mode', 4) != 4 or 'POSITION' not in pr['attributes']: continue
        P = acc(J, B, pr['attributes']['POSITION']).astype(float); P = P @ W[:3, :3].T + W[:3, 3]
        T = acc(J, B, pr['indices']).astype(np.int64).reshape(-1, 3) if 'indices' in pr else np.arange(len(P)).reshape(-1, 3)
        Nr = None
        if 'NORMAL' in pr['attributes']:
          Nr = acc(J, B, pr['attributes']['NORMAL']).astype(float) @ np.linalg.inv(W[:3, :3])   # inverse-transpose
          Nr /= np.linalg.norm(Nr, axis=1, keepdims=True) + 1e-12
        mat = J['materials'][pr['material']].get('name', '') if pr.get('material') is not None else ''
        names = ' '.join([n.get('name', ''), me.get('name', ''), mat])
        out.append(((n.get('name') or me.get('name') or 'mesh%d' % n['mesh']) + (' / ' + mat if mat else ''), bool(DECAL.search(names)), P, T, Nr))
    for c in n.get('children', []): walk(c, W)
  for i in sc.get('nodes', []): walk(i, np.eye(4))
  return out

def vertex_normals(P, T):
  fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); N = np.zeros_like(P)
  for k in range(3): np.add.at(N, T[:, k], fn)
  return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)

def ray_t(O, D, A, Bv, C):
  """Signed ray parameter of the nearest hit of rays O + t D (each row) on triangles (A,Bv,C), both directions; nan if none."""
  e1, e2 = Bv - A, C - A; out = np.full(len(O), np.nan)
  for i in range(len(O)):
    p = np.cross(D[i], e2); det = (e1 * p).sum(1); ok = np.abs(det) > 1e-14; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    s = O[i] - A; u = (s * p).sum(1) * inv; q = np.cross(s, e1); v = (q @ D[i]) * inv; t = (e2 * q).sum(1) * inv
    h = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
    if h.any(): out[i] = t[h][np.argmin(np.abs(t[h]))]
  return out

def check(path):
  J, B = load(path)
  if 'EXT_meshopt_compression' in J.get('extensionsRequired', []) or 'KHR_draco_mesh_compression' in J.get('extensionsRequired', []):
    return {'glb': path, 'verdict': 'NOT_READ', 'note': 'compressed geometry: unpack first'}
  ms = meshes(J, B); dec = [m for m in ms if m[1]]; res = {'glb': path, 'decals': [], 'issues': [], 'warns': []}
  if not dec: res['verdict'] = 'PASS'; res['note'] = 'no decals'; return res
  reach = E('DECAL_REACH', '0.05')
  for lab, _, P, T, Nr in dec:
    N = Nr if Nr is not None else vertex_normals(P, T)
    host = [m for m in ms if m[0] != lab and not m[1]]
    lo, hi = P.min(0) - reach, P.max(0) + reach; tris = []
    for _, _, HP, HT, _ in host:
      tv = HP[HT]; k = (tv.max(1) >= lo).all(1) & (tv.min(1) <= hi).all(1)
      if k.any(): tris.append(tv[k])
    sel = np.arange(len(P))[:: max(1, len(P) // 1500)]
    if not tris: d = np.full(len(sel), np.nan)
    else:
      tv = np.concatenate(tris); d = -ray_t(P[sel], N[sel], tv[:, 0], tv[:, 1], tv[:, 2])   # host behind the decal: +gap
      d[np.abs(d) > reach] = np.nan
    hit = d[~np.isnan(d)]; info = {'decal': lab, 'verts': int(len(sel)), 'hit_share': round(float(len(hit)) / len(sel), 2)}
    if len(hit) < 0.5 * len(sel):
      res['issues'].append('%s: nohost (only %.0f%% of it has a surface within %.0f cm): hangs in the air' % (lab, 100 * len(hit) / len(sel), reach * 100)); res['decals'].append(info); continue
    p25, med, p75 = (float(np.percentile(hit, q)) for q in (25, 50, 75)); info.update(gap_mm_p25=round(p25 * 1000, 3), gap_mm_median=round(med * 1000, 3), gap_mm_p75=round(p75 * 1000, 3))
    sunk = float((hit < -E('DECAL_SINK_MAX', '0.0002')).mean()); info['sunk_share'] = round(sunk, 3)
    if p75 > E('DECAL_GAP_MAX', '0.002'): res['issues'].append('%s: floating (stands %.1f mm off the surface, limit %.1f mm): a gap and a shadow line under it' % (lab, p75 * 1000, E('DECAL_GAP_MAX', '0.002') * 1000))
    elif sunk > E('DECAL_SINK_SHARE', '0.1'): res['issues'].append('%s: sunk (%.0f%% of it is behind the surface, up to %.1f mm): it shows only in patches' % (lab, sunk * 100, -float(hit.min()) * 1000))
    elif abs(med) < E('DECAL_ZFIGHT', '0.00005'): res['warns'].append('%s: zfight (median gap %.3f mm): flickers through the surface at distance' % (lab, med * 1000))
    res['decals'].append(info)
  res['verdict'] = 'FAIL' if res['issues'] else ('WARN' if res['warns'] else 'PASS'); return res

if __name__ == '__main__':
  a = sys.argv[1:]; out = None
  if '--json' in a: i = a.index('--json'); out = a[i + 1]; a = a[:i] + a[i + 2:]
  rep = [check(p) for p in a]
  for r in rep: print('DECAL', r['verdict'], r['glb'], '; '.join(r.get('issues', []) + r.get('warns', [])) or r.get('note', ''))
  if out: json.dump(rep, open(out, 'w'), indent=1)
  sys.exit(1 if any(r['verdict'] == 'FAIL' for r in rep) else 0)
