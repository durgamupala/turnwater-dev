#!/usr/bin/env python3
"""Town house gate (town round 22 Dec night): what the game needs from each house, read back from the SHIPPED glbs
(JSON chunk only; works on meshopt/webp packed files).
  glass    a 'window_glass' material with >= 2 triangles per window opening counted in tw (front/back/sides) - a window
           with no pane reads as a hole at 2 m
  door     node 'door' with tw use 'door' (hinge_axis, open_deg) that owns a leaf mesh; an empty 'use_enter' with tw use
           'enter' naming that door, within 1.2 m of the hinge (the game walks the player in there)
  street   root tw street_z_m given, and it is the glb's lowest point (+-1 cm): the hall and the town place that on the
           terrain (grounded.py honours it too)
  budget   LOD0 6000-10000 tris, LOD1 <= 1700 tris, LOD1 height within 3 % of LOD0, LOD1 named in tw.lod
  atlas    every house (and every LOD1) binds the SAME atlas: one base-colour image, identical bytes across all the glbs
           given at one size (2048 LOD0, 1024 LOD1), one opaque material + glass
  python3 house_gate.py OUT.json a.glb a_lod1.glb [b.glb b_lod1.glb ...]     (pairs: LOD0 then its LOD1)
"""
import sys, json, struct, hashlib, math

def load(p):
  b = open(p, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + jl])
  bl = struct.unpack('<I', b[20 + jl:24 + jl])[0] if len(b) > 28 + jl else 0
  return j, b[28 + jl:28 + jl + bl]

def tw(n):
  e = (n.get('extras') or {}).get('tw'); return json.loads(e) if isinstance(e, str) else e

def tris_by_mat(j):
  out = {}
  for m in j.get('meshes', []):
    for p in m['primitives']:
      n = j['accessors'][p['indices']]['count'] // 3 if 'indices' in p else j['accessors'][p['attributes']['POSITION']]['count'] // 3
      mn = j['materials'][p['material']]['name'] if 'material' in p else '?'
      out[mn] = out.get(mn, 0) + n
  return out

def world_mats(j):
  import numpy as np
  M = {}
  def local(n):
    if 'matrix' in n: return np.array(n['matrix']).reshape(4, 4).T
    t = n.get('translation', [0, 0, 0]); r = n.get('rotation', [0, 0, 0, 1]); s = n.get('scale', [1, 1, 1])
    x, y, z, w = r
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    A = np.eye(4); A[:3, :3] = R * np.array(s); A[:3, 3] = t; return A
  def walk(i, P):
    n = j['nodes'][i]; W = P @ local(n); M[i] = W
    for c in n.get('children', []): walk(c, W)
  for r in j['scenes'][j.get('scene', 0)]['nodes']: walk(r, np.eye(4))
  return M

def yrange(j):
  """glTF y (up) range over all mesh nodes, from accessor min/max (decoded positions; KHR_mesh_quantization aware)"""
  import numpy as np
  M = world_mats(j); lo, hi = 1e9, -1e9
  for i, n in enumerate(j['nodes']):
    if 'mesh' not in n: continue
    for p in j['meshes'][n['mesh']]['primitives']:
      a = j['accessors'][p['attributes']['POSITION']]; mn, mx = a.get('min'), a.get('max')
      if mn is None: continue
      if a.get('normalized'):
        q = {5120: 127.0, 5121: 255.0, 5122: 32767.0, 5123: 65535.0}[a['componentType']]; mn = [max(v / q, -1.0) for v in mn]; mx = [max(v / q, -1.0) for v in mx]
      for cx in (mn[0], mx[0]):
        for cy in (mn[1], mx[1]):
          for cz in (mn[2], mx[2]):
            v = M[i] @ np.array([cx, cy, cz, 1.0]); lo = min(lo, v[1]); hi = max(hi, v[1])
  return lo, hi

def base_image_hash(j, bin_):
  hs = []
  for m in j.get('materials', []):
    t = (m.get('pbrMetallicRoughness') or {}).get('baseColorTexture')
    if not t: continue
    tex = j['textures'][t['index']]; src = tex.get('source')
    for e in (tex.get('extensions') or {}).values(): src = e.get('source', src)
    im = j['images'][src]; bv = j['bufferViews'][im['bufferView']]
    d = bin_[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]
    hs.append((m['name'], hashlib.sha256(d).hexdigest()[:16], im.get('mimeType')))
  return hs

def main():
  out = sys.argv[1]; files = sys.argv[2:]; rep = {'houses': {}, 'issues': []}; I = rep['issues']
  atl = {0: set(), 1: set()}
  for k in range(0, len(files), 2):
    f0, f1 = files[k], files[k + 1]; j0, b0 = load(f0); j1, b1 = load(f1)
    root = next((n for n in j0['nodes'] if (tw(n) or {}).get('kind') == 'building'), None); R = tw(root) or {}
    hid = R.get('id', f0); h = rep['houses'][hid] = {}
    tm0, tm1 = tris_by_mat(j0), tris_by_mat(j1); t0, t1 = sum(tm0.values()), sum(tm1.values()); h['lod0_tris'] = t0; h['lod1_tris'] = t1
    if not (6000 <= t0 <= 10000): I.append('%s: LOD0 %d tris outside 6000-10000' % (hid, t0))
    if t1 > 1700: I.append('%s: LOD1 %d tris > 1700' % (hid, t1))
    if (R.get('lod') or {}).get('lod1') != hid + '_lod1.glb': I.append('%s: tw.lod.lod1 does not name %s_lod1.glb' % (hid, hid))
    # glass
    g = tm0.get('window_glass', 0); h['glass_tris'] = g
    nopen = R.get('openings_glazed', 0); h['glazed_openings'] = nopen
    if not g or g < 2 * max(1, nopen): I.append('%s: %d glass tris for %d glazed openings (want >= 2 each)' % (hid, g, nopen))
    # door + enter
    nodes = {n.get('name'): (i, n) for i, n in enumerate(j0['nodes'])}
    d = nodes.get('door'); D = tw(d[1]) if d else None
    if not d or (D or {}).get('use') != 'door' or 'hinge_axis' not in (D or {}) or 'open_deg' not in (D or {}): I.append('%s: no node "door" with tw use door / hinge_axis / open_deg' % hid)
    else:
      kids = d[1].get('children', [])
      if not any('mesh' in j0['nodes'][c] for c in kids): I.append('%s: door node owns no leaf mesh' % hid)
      e = nodes.get('use_enter'); E = tw(e[1]) if e else None
      if not e or (E or {}).get('use') != 'enter' or E.get('door') != 'door': I.append('%s: no empty use_enter (tw use enter, door "door")' % hid)
      else:
        M = world_mats(j0); import numpy as np
        dist = float(np.linalg.norm(M[e[0]][:3, 3] - M[d[0]][:3, 3])); h['enter_to_hinge_m'] = round(dist, 2)
        if dist > 1.2: I.append('%s: use_enter %.2f m from the door hinge (> 1.2)' % (hid, dist))
    # street level = lowest point
    lo0, hi0 = yrange(j0); lo1, hi1 = yrange(j1); zst = R.get('street_z_m'); h['lowest_m'] = round(lo0, 3); h['street_z_m'] = zst
    if zst is None or abs(lo0 - zst) > 0.01: I.append('%s: lowest point %.3f m but street_z_m %s' % (hid, lo0, zst))
    h['height_m'] = [round(hi0 - lo0, 2), round(hi1 - lo1, 2)]
    if abs((hi1 - lo1) - (hi0 - lo0)) > 0.03 * (hi0 - lo0): I.append('%s: LOD1 height %.2f vs LOD0 %.2f (> 3 %%)' % (hid, hi1 - lo1, hi0 - lo0))
    # one atlas material (+ glass)
    mats0 = set(tm0); mats1 = set(tm1)
    if mats0 - {'house_atlas', 'window_glass'}: I.append('%s: LOD0 materials %s (want house_atlas + window_glass)' % (hid, sorted(mats0)))
    if mats1 - {'house_atlas', 'window_glass'}: I.append('%s: LOD1 materials %s' % (hid, sorted(mats1)))
    for L, jj, bb in ((0, j0, b0), (1, j1, b1)):
      for (mn, hsh, mt) in base_image_hash(jj, bb): atl[L].add(hsh)
    h['atlas'] = [base_image_hash(j0, b0), base_image_hash(j1, b1)]
    # round 2 (review 23 Dec): glass not a mirror; every hinged leaf owns a mesh; weathering on every sill and stack; a shop
    # window must not look straight through to a back window (the 'white square'); door / fanlight / step / sash variety (set)
    for m in j0.get('materials', []):
      if m.get('name') == 'window_glass' and (m.get('pbrMetallicRoughness') or {}).get('roughnessFactor', 1.0) < 0.1:
        I.append('%s: window_glass roughness %.2f < 0.10 (blown mirror reflection)' % (hid, m['pbrMetallicRoughness']['roughnessFactor']))
    for n in j0['nodes']:
      Dn = tw(n) or {}
      if Dn.get('use') == 'door' and not any('mesh' in j0['nodes'][c] for c in n.get('children', [])): I.append('%s: door node %s owns no leaf' % (hid, n.get('name')))
    Wt = R.get('weathering') or {}
    if Wt.get('sill_streaks', 0) < Wt.get('windows', 1): I.append('%s: %s of %s windows have a rain streak under the sill' % (hid, Wt.get('sill_streaks'), Wt.get('windows')))
    if Wt.get('sooted_stacks', 0) < Wt.get('stacks', 0): I.append('%s: unsooted chimney stacks' % hid)
    if not Wt.get('roof_moss'): I.append('%s: no roof moss / lichen' % hid)
    if (R.get('shop') or {}).get('see_through_back_windows'): I.append('%s: shop glass looks through to a ground-floor back window' % hid)
    # round 3 (review batch13): steps and pots read as albedo outliers; ridges ruler-straight; blown sky panes
    Al = R.get('albedo') or {}; sl = Al.get('step_lin'); pl_ = Al.get('pot_lin'); h['albedo'] = Al
    if not sl or max(sl) > 0.25: I.append('%s: step albedo %s lin (want <= 0.25: worn stone, not a near-white slab)' % (hid, sl))
    if pl_:
      sat = (max(pl_) - min(pl_)) / max(1e-6, max(pl_))
      if sat > 0.72 or max(pl_) > 0.3: I.append('%s: chimney pot albedo %s (saturation %.2f > 0.72 or too light): desaturate, soot' % (hid, pl_, sat))
    else: I.append('%s: no pot albedo record' % hid)
    rs = R.get('ridge_sag_measured_m', 0.0); h['ridge_sag_m'] = rs
    if rs < 0.02: I.append('%s: ridge sag %.3f m measured (< 0.02: ruler-straight)' % (hid, rs))
    for m in j0.get('materials', []):
      if m.get('name') == 'window_glass':
        sp = ((m.get('extensions') or {}).get('KHR_materials_specular') or {}).get('specularFactor', 1.0)
        if sp > 0.5: I.append('%s: window_glass specular %.2f > 0.5 (panes blow out white against the sky)' % (hid, sp))
    # round 4 (review batch16): sky between a straight ridge cap and sagging slopes; near-mirror glass; LOD pop in height
    gp, dr = R.get('ridge_cap_gap_m'), R.get('ridge_cap_drift_m'); h['ridge_cap'] = [gp, dr]
    if gp is None or gp > 0.005: I.append('%s: ridge cap underside %s m above the slope apex (> 0.005: sky shows under the cap)' % (hid, gp))
    if dr is None or dr > 0.03: I.append('%s: ridge cap seating drifts %s m along the span (> 0.03: a straight cap over sagging slopes)' % (hid, dr))
    for m in j0.get('materials', []):
      if m.get('name') == 'window_glass' and (m.get('pbrMetallicRoughness') or {}).get('roughnessFactor', 1.0) < 0.4:
        I.append('%s: window_glass roughness %.2f < 0.40 (mirrors the bright sky: the blown pane)' % (hid, m['pbrMetallicRoughness']['roughnessFactor']))
    if abs((hi1 - lo1) - (hi0 - lo0)) > 0.015 * (hi0 - lo0): I.append('%s: LOD1 height %.2f vs LOD0 %.2f (> 1.5 %%: pops at the switch)' % (hid, hi1 - lo1, hi0 - lo0))
    # round 5 (review batch19): LOD1 cards baked from the LOD0 joinery; no tile-sized tone steps in the render; stone treads
    B = R.get('lod1_bake') or {}; h['lod1_bake'] = B
    for k_ in ('frame_lin', 'door_lin'):
      v_ = B.get(k_)
      if not v_ or abs(v_[1] / max(1e-4, v_[0]) - 1) > 0.15: I.append('%s: LOD1 %s %s differs from LOD0 by > 15 %% (pops at the switch)' % (hid, k_, v_))
    if B.get('window_card') not in ('6/6', '2/2', '1/1', 'casement'): I.append('%s: LOD1 window card %s does not match a LOD0 glazing pattern' % (hid, B.get('window_card')))
    lf = R.get('render_tile_lowfreq_std')
    if lf is not None and lf > 0.02: I.append('%s: render tile low-frequency std %.3f > 0.02 (broad tone in the tile: a hard-edged checker at tile seams)' % (hid, lf))
    sc = R.get('step_cells') or []
    if not sc or any(not c_.startswith('dressed') for c_ in sc): I.append('%s: step treads on %s (want laid dressed stone, not a smooth cell)' % (hid, sc))
    Dd = R.get('door') or {}; h['door'] = Dd; h['windows'] = R.get('windows')
    rep.setdefault('_alb', []).append((tuple(sl or ()), Al.get('pot_shape'), tuple(Al.get('sash') or ())))
    rep.setdefault('_set', []).append((Dd.get('style'), Dd.get('fan'), Dd.get('step'), R.get('windows'), R.get('sill'), R.get('head')))
  for L in (0, 1):
    if len(atl[L]) > 1: I.append('LOD%d: %d different atlas images across the houses (want one shared)' % (L, len(atl[L])))
  rep['atlas_images'] = {L: sorted(v) for L, v in atl.items()}
  al = rep.pop('_alb', [])
  if len(al) >= 6:
    for i, (k, want) in enumerate((('step stones', 3), ('pot shapes', 2), ('sash colours', 3))):
      n = len({x[i] for x in al}); rep.setdefault('variety', {})[k] = n
      if n < want: I.append('set: %d %s (want >= %d)' % (n, k, want))
  st = rep.pop('_set', [])
  if len(st) >= 6:   # the whole street: the reviewer's variety minimums
    v = {k: len({x[i] for x in st if x[i]}) for i, k in enumerate(('door_styles', 'fanlights', 'steps', 'windows', 'sills', 'heads'))}; rep.setdefault('variety', {}).update(v)
    for k, want in (('door_styles', 4), ('fanlights', 3), ('steps', 3), ('windows', 3), ('sills', 2), ('heads', 3)):
      if v[k] < want: I.append('set: %d %s (want >= %d)' % (v[k], k, want))
  rep['verdict'] = 'FAIL' if I else 'PASS'
  json.dump(rep, open(out, 'w'), indent=1)
  print('HOUSE_GATE', rep['verdict'], ' '.join('%s:%d/%d' % (k, v['lod0_tris'], v['lod1_tris']) for k, v in rep['houses'].items()), '; '.join(I[:8]))
  sys.exit(1 if I else 0)

if __name__ == '__main__': main()
