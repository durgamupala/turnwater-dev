#!/usr/bin/env python3
"""Era I camp gate (factory round 2, 21 Dec: drying-rack poles read as brass curtain rods, windbreak lashings as brass
zig-zag wire, windbreak hides as rectangular cloth curtains, the fire pit's ash as a raised 12-sided lid, fish as
square-cut rags).
  python3 qa/camp_gate.py A.glb [B.glb ...]          exit 1 if any glb FAILs   (bpy module, or blender -b -P ... -- A.glb)

  natural   cord and pole materials (nodes lashings, hide_ties, fish_ties, poles, log_ends, fire_stick): mean roughness
            >= 0.7, metallic 0, and no brass: linear base colour mean max channel <= 0.25 (cords <= 0.12). FAIL.
  hide      windbreak hide sheets (hide_N_hair): silhouette seen from the windward side fills <= 80 % of its bounding
            box (round-1 curtains draped over the rail: 82-83 %; a hide with leg/neck lobes and a waist ~70 %). FAIL.
  ash       stone_fire_pit: the ash bed's top is below the median ring-stone top, and its outline is irregular (radius
            coefficient of variation >= 0.03; a regular n-gon is ~0). FAIL.
  fish      drying_rack_fish: every fish body (fish_skin piece > 15 cm long) is >= 2 cm thick across its flanks. FAIL.
Reads meshopt game files through glb_audit.unpack_if_needed (GT_DIR=/tmp/gt).
"""
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

CORD = ('lashings', 'hide_ties', 'fish_ties'); WOOD = ('poles', 'log_ends', 'fire_stick')

def mat_stats(m):
  bs = m.node_tree.nodes.get('Principled BSDF') if m and m.node_tree else None
  if not bs: return None
  def img(sock):
    st = [sock]
    while st:
      s = st.pop()
      for l in s.links:
        n = l.from_node
        if n.type == 'TEX_IMAGE' and n.image: return n.image
        st += [i for i in n.inputs if i.is_linked]
    return None
  out = {}
  for key, sock, ch in (('rough', bs.inputs['Roughness'], 1), ('base', bs.inputs['Base Color'], None)):
    im = img(sock)
    if im is not None and im.size[0]:
      a = np.array(im.pixels[:], np.float32).reshape(-1, im.channels)
      if key == 'rough': out[key] = float(a[:, ch].mean()) * (sock.default_value if not sock.is_linked else 1.0)
      else:
        c = a[:, :3]
        if im.colorspace_settings.name == 'sRGB': c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        out[key] = c.mean(0)
    else:
      out[key] = float(sock.default_value) if key == 'rough' else np.array(sock.default_value[:3])
  out['metal'] = float(bs.inputs['Metallic'].default_value)
  return out

def pieces(V, F):
  par = list(range(len(V)))
  def f(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
  for p in F:
    for k in p[1:]: par[f(k)] = f(p[0])
  key = np.round(V / 1e-5).astype(np.int64); seen = {}
  for i, k in enumerate(map(tuple, key)):
    if k in seen: par[f(i)] = f(seen[k])
    else: seen[k] = i
  lab = np.array([f(i) for i in range(len(V))]); return [np.nonzero(lab == u)[0] for u in np.unique(lab)]

def check(path):
  import bpy, glb_audit
  p = glb_audit.unpack_if_needed(path) or path
  bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=p)
  kind = os.path.basename(path).split('.')[0]
  for suf in ('_p', '_pack'):
    if kind.endswith(suf): kind = kind[:-len(suf)]
  obs = {o.name: o for o in bpy.context.scene.objects if o.type == 'MESH'}
  def verts(o): M = np.array(o.matrix_world); return np.array([v.co[:] for v in o.data.vertices]) @ M[:3, :3].T + M[:3, 3]
  issues, info = [], {}
  for n, o in obs.items():
    base = n.split('.')[0]
    if base not in CORD + WOOD: continue
    for m in o.data.materials:
      st = mat_stats(m)
      if not st: continue
      mx = float(np.max(st['base'])); lim = 0.12 if base in CORD else 0.25
      info[base] = {'rough': round(st['rough'], 2), 'base_max': round(mx, 3), 'metal': st['metal']}
      if st['rough'] < 0.7: issues.append('natural: %s roughness %.2f < 0.7 (glossy: reads as metal/varnish)' % (base, st['rough']))
      if st['metal'] > 0.01: issues.append('natural: %s metallic %.2f' % (base, st['metal']))
      if mx > lim: issues.append('natural: %s base colour %.3f > %.2f (pale/gold: reads as brass)' % (base, mx, lim))
  for n, o in obs.items():
    if n.startswith('hide_') and n.endswith('_hair') and kind.startswith('windbreak'):
      V = verts(o); o.data.calc_loop_triangles(); T = np.array([t.vertices[:] for t in o.data.loop_triangles])
      if V[:, 2].min() < 0.05: V = V[V[:, 2] >= -1]
      up = V[:, 2] > np.percentile(V[:, 2], 25)   # the hanging part (the foot lies on the ground)
      xz = V[:, [0, 2]]; g = 0.02; x0, z0 = xz[up].min(0); x1, z1 = xz[up].max(0)
      nx, nz = int((x1 - x0) / g) + 1, int((z1 - z0) / g) + 1; occ = np.zeros((nx, nz), bool)
      for t in T:
        P = xz[list(t)]
        if not up[list(t)].all(): continue
        lo, hi = ((P.min(0) - (x0, z0)) / g).astype(int), ((P.max(0) - (x0, z0)) / g).astype(int)
        occ[max(0, lo[0]):hi[0] + 1, max(0, lo[1]):hi[1] + 1] = True
      fill = float(occ.mean()); info[n + '_fill'] = round(fill, 2)
      if fill > 0.80: issues.append('hide: %s fills %.0f %% of its box: a rectangular curtain, not a hide outline' % (n, fill * 100))
  if kind == 'stone_fire_pit' and 'ash_bed' in obs and 'ring_stones' in obs:
    A = verts(obs['ash_bed']); R = verts(obs['ring_stones']); me = obs['ring_stones'].data
    tops = [float(R[ix, 2].max()) for ix in pieces(R, [p.vertices[:] for p in me.polygons])]
    mt = float(np.median(tops)); info['ash_top'] = round(float(A[:, 2].max()), 3); info['stone_top_median'] = round(mt, 3)
    if A[:, 2].max() >= mt: issues.append('ash: ash bed top %.3f is not below the ring stones (median top %.3f): reads as a slab/lid' % (A[:, 2].max(), mt))
    ang = np.arctan2(A[:, 1], A[:, 0]); r = np.hypot(A[:, 0], A[:, 1]); b = ((ang + np.pi) / (2 * np.pi) * 72).astype(int) % 72
    rim = np.array([r[b == k].max() for k in range(72) if (b == k).any()]); cv = float(rim.std() / rim.mean()); info['ash_rim_cv'] = round(cv, 3)
    if cv < 0.03: issues.append('ash: outline radius CV %.3f < 0.03: a regular disc/polygon' % cv)
  if kind == 'drying_rack_fish' and 'fish_skin' in obs:
    o = obs['fish_skin']; V = verts(o); th = []
    for ix in pieces(V, [p.vertices[:] for p in o.data.polygons]):
      P = V[ix]
      if np.ptp(P[:, 2]) > 0.15: th.append(float(np.ptp(P[:, 1])))
    info['fish_thickness_min'] = round(min(th), 3) if th else None
    if not th: issues.append('fish: no fish bodies found in fish_skin')
    elif min(th) < 0.02: issues.append('fish: a fish is %.1f cm thick: a flat card/rag' % (min(th) * 100))
  return {'file': path, 'kind': kind, 'verdict': 'FAIL' if issues else 'PASS', 'issues': issues, 'info': info}

if __name__ == '__main__':
  a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
  bad = 0
  for f in a:
    r = check(f); bad += r['verdict'] != 'PASS'
    print('CAMP_GATE %s %s %s %s' % (r['verdict'], os.path.basename(f), '; '.join(r['issues']), json.dumps(r['info'])))
  sys.exit(1 if bad else 0)
