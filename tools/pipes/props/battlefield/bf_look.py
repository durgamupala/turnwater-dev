#!/usr/bin/env python3
"""Look gates for the battlefield props (review batch12, 23 Dec), run on the RAW glbs (png atlas, float vertex colour):

  disc   : no saturated flat patch: near-horizontal faces (n.z > 0.9) whose albedo (atlas texel at the face centre x
           vertex colour) lit by sun (1, .93, .82) has S > 0.6, or reads green/teal (hue 60-200) with S > 0.3 in sun or
           S > 0.2 under sky light (.50, .62, .85), or is bright yellow (hue >= 40, S > 0.35, V > 0.55) must total < 0.10 m2. Earth browns pass; the round-2 straw floor
           (yellow, went lime in shade), an orange ember disc or a teal floor fail.
  breakf : walls only: no flat planar face at the broken ends: coplanar groups (same plane within 1 cm / 3 deg) of
           x-facing faces (|n.x| > 0.8) inside the breach zone, 0.25 < z < 0.92 m (below the coping: cope ends between copes are joints), must each be < 0.06 m2 (the stepped core
           risers read as plywood). Field stones (bevelled, jittered) never make a big coplanar group.
  skirt  : no earth-cell faces within 0.15 m of the ground except tent floors, and none near-vertical (hard-edged ground
           blends: no alpha in this material, so prefer none).
  ropes  : tents only: no guy rope through the canvas: every rope edge longer than 0.25 m (guys, not the short tie
           loops) is ray-cast against the canvas triangles; any hit FAILs (ropes must leave the eave outward to pegs).
  shade  : tents only: the canvas must stay a saturated tan in shade under the HALL's lights, calibrated on a hall
           render (sun (1.92, 1.18, 0.57), shade (0.36, 0.35, 0.32) = linear pixel / albedo): shaded hue 18-45 deg,
           S >= 0.42, within 12 deg of the sunlit hue (r3's S 0.36 read grey-olive in review batch15). This checks albedo only (roughness/specular are set by the build:
           0.95 / LOW_SPEC 0.12 for tents).
  python3 bf_look.py OUTDIR id [id ...]   (reads OUTDIR/out/<id>_raw.glb + OUTDIR/atlas/cells.json; exit 1 on FAIL)
"""
import sys, os, json, struct, math, colorsys, io
import numpy as np
from PIL import Image

def load(path):
  b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n])
  o = 20 + n; bn = struct.unpack('<I', b[o:o + 4])[0]; BIN = b[o + 8:o + 8 + bn]
  def acc(i):
    a = J['accessors'][i]; bv = J['bufferViews'][a['bufferView']]
    comp = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}[a['componentType']]
    k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0); cnt = a['count']
    stride = bv.get('byteStride', 0) or np.dtype(comp).itemsize * k
    raw = np.frombuffer(BIN, np.uint8, count=stride * (cnt - 1) + np.dtype(comp).itemsize * k, offset=off)
    arr = np.lib.stride_tricks.as_strided(raw, (cnt, np.dtype(comp).itemsize * k), (stride, 1)).copy().view(comp).reshape(cnt, k)
    if a.get('normalized') and comp != np.float32: arr = arr.astype(np.float32) / np.iinfo(comp).max
    return arr
  img = None   # the base colour atlas: the image behind material 0's baseColorTexture (images[0] can be the normal map)
  ti = J['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['index']; im = J['images'][J['textures'][ti]['source']]
  bv = J['bufferViews'][im['bufferView']]; data = BIN[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]
  img = Image.open(io.BytesIO(data)).convert('RGB')
  # world matrices (TRS)
  def trs(nd):
    M = np.eye(4)
    if 'matrix' in nd: return np.array(nd['matrix']).reshape(4, 4).T
    t = nd.get('translation', [0, 0, 0]); q = nd.get('rotation', [0, 0, 0, 1]); s = nd.get('scale', [1, 1, 1])
    x, y, z, w = q
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    M[:3, :3] = R * np.array(s); M[:3, 3] = t; return M
  tris = []
  def walk(i, P):
    nd = J['nodes'][i]; M = P @ trs(nd)
    if 'mesh' in nd:
      for pr in J['meshes'][nd['mesh']]['primitives']:
        A = pr['attributes']; V = acc(A['POSITION']).astype(np.float64); UV = acc(A['TEXCOORD_0']).astype(np.float64)
        C = acc(A['COLOR_0'])[:, :3].astype(np.float64) if 'COLOR_0' in A else np.ones((len(V), 3))
        I = acc(pr['indices']).ravel().astype(np.int64).reshape(-1, 3)
        W = (np.c_[V, np.ones(len(V))] @ M.T)[:, :3]
        W = np.c_[W[:, 0], -W[:, 2], W[:, 1]]   # glTF Y-up -> Z-up
        tris.append((W[I], UV[I], C[I]))
    for c in nd.get('children', []): walk(c, M)
  for r in J['scenes'][J.get('scene', 0)]['nodes']: walk(r, np.eye(4))
  T = np.concatenate([t[0] for t in tris]); U = np.concatenate([t[1] for t in tris]); C = np.concatenate([t[2] for t in tris])
  return T, U, C, img, J

def srgb(x): x = np.clip(x, 0, 1); return np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)
def lin(x): x = np.clip(x, 0, 1); return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)

def analyse(T, U, C, img, cells):
  e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]; N = np.cross(e1, e2); A = np.linalg.norm(N, axis=1) / 2
  N = N / np.maximum(np.linalg.norm(N, axis=1)[:, None], 1e-12)
  uvc = U.mean(1); W, H = img.size; px = np.asarray(img).astype(np.float64) / 255
  ix = np.clip((uvc[:, 0] * W).astype(int), 0, W - 1); iy = np.clip((uvc[:, 1] * H).astype(int), 0, H - 1)
  tex = lin(px[iy, ix]); alb = tex * C.mean(1)   # linear albedo
  cellof = np.array(['?'] * len(T), dtype=object)
  for nm, c in cells.items():
    x0, y0, w, h = c['px']
    m = (uvc[:, 0] * W >= x0) & (uvc[:, 0] * W < x0 + w) & (uvc[:, 1] * H >= y0) & (uvc[:, 1] * H < y0 + h)
    cellof[m] = nm
  return N, A, alb, cellof, T.mean(1)

def main():
  out, ids = sys.argv[1], sys.argv[2:]
  cj = json.load(open(os.path.join(out, 'atlas', 'cells.json'))); cells = cj.get('cells', cj)
  cells = {k: v for k, v in cells.items() if isinstance(v, (dict, list))}
  ok_all = True; rep = {}
  for id_ in ids:
    T, U, C, img, J = load(os.path.join(out, 'out', id_ + '_raw.glb'))
    N, A, alb, cellof, ctr = analyse(T, U, C, img, cells)
    res = {}
    # disc
    SKY, SUN = np.array([0.50, 0.62, 0.85]) / 0.62, np.array([1.0, 0.93, 0.82])
    hs = np.array([colorsys.rgb_to_hsv(*c) for c in srgb(alb * SKY)]); hu = np.array([colorsys.rgb_to_hsv(*c) for c in srgb(alb * SUN)])
    green = lambda h: (h[:, 0] * 360 >= 60) & (h[:, 0] * 360 <= 200)
    yel = (hu[:, 0] * 360 >= 40) & (hu[:, 1] > 0.35) & (hu[:, 2] > 0.55)   # bright yellow floors went lime in the hall's shade
    sat = (hu[:, 1] > 0.6) | (green(hu) & (hu[:, 1] > 0.3)) | (green(hs) & (hs[:, 1] > 0.2)) | yel
    m = (N[:, 2] > 0.9) & sat & (hu[:, 2] > 0.2)
    area = float(A[m].sum()); res['disc'] = ('PASS' if area < 0.10 else 'FAIL', 'saturated flat area %.3f m2 (limit 0.10)%s' % (area, (' cells ' + str(sorted(set(cellof[m])))) if area else ''))
    # skirt: no ground-blend sheet (earth cell lying within 0.15 m of the ground) outside a tent: without alpha its edge
    # shows hard (plank skirt, cardboard rubble bed, toy post discs, review batch15); and no near-vertical earth face
    ear = np.array([c == 'earth' for c in cellof]) & (T[:, :, 2].max(1) < 0.15)
    vert = ear & (np.abs(N[:, 2]) < 0.5); flat_out = ear if 'tent' not in id_ else np.zeros_like(ear)
    res['skirt'] = ('PASS' if not (vert.any() or flat_out.any()) else 'FAIL', '%d ground-blend faces outside a tent (%.2f m2), %d near-vertical' % (int(flat_out.sum()), float(A[flat_out].sum()), int(vert.sum())))
    # breakf
    if 'breach' in id_:
      tw = {}
      for nd in J['nodes']:
        if 'extras' in nd and 'tw' in nd['extras']: tw = json.loads(nd['extras']['tw'])
      br = tw.get('breach', {}); c0, c1 = br.get('from_x_m', 1.25), br.get('to_x_m', 2.85)
      zone = (ctr[:, 0] > c0 - 0.7) & (ctr[:, 0] < c1 + 0.7) & (ctr[:, 2] > 0.25) & (ctr[:, 2] < 0.92) & (np.abs(N[:, 0]) > 0.8) & (np.abs(ctr[:, 1]) < 0.45)
      groups = {}
      for i in np.nonzero(zone)[0]:
        n = N[i] * np.sign(N[i, 0]); d = float(n @ ctr[i])
        key = (round(n[0] * 20), round(n[1] * 20), round(n[2] * 20), round(d * 100))
        g = groups.setdefault(key, [0.0, ctr[i]]); g[0] += float(A[i])
      wk = max(groups, key=lambda k: groups[k][0]) if groups else None; worst = groups[wk][0] if wk else 0.0
      if wk: print('    breakf worst group at', np.round(groups[wk][1], 2).tolist(), 'normal x', wk[0] / 20)
      res['breakf'] = ('PASS' if worst < 0.06 else 'FAIL', 'largest flat x-facing group at the breach %.3f m2 (limit 0.06)' % worst)
    if 'tent' in id_:
      can = np.array([c == 'canvas' for c in cellof]); rope = np.array([c == 'rope' for c in cellof])
      # shade
      a_ = (alb[can] * A[can][:, None]).sum(0) / max(1e-9, A[can].sum())
      # lights CALIBRATED on a hall render (audit r3, tent_a c_base_b sunlit / c_base_f shaded, linear pixel / albedo):
      # sun (1.92, 1.18, 0.57) is strongly warm, shade (0.36, 0.35, 0.32) nearly neutral, so a dull tan reads grey-olive
      # beside the orange sunlit side. Shade must stay a saturated tan: hue 18-45, S >= 0.42, within 12 deg of the sun hue.
      SUN_H, SKY_H = np.array([1.92, 1.18, 0.57]), np.array([0.36, 0.35, 0.32])
      sh = srgb(a_ * SKY_H); su = srgb(a_ * SUN_H)
      hsh = colorsys.rgb_to_hsv(*sh); hsu = colorsys.rgb_to_hsv(*su); h_ = hsh[0] * 360
      okc = (18 <= h_ <= 45) and hsh[1] >= 0.42 and abs(h_ - hsu[0] * 360) <= 12
      res['shade'] = ('PASS' if okc else 'FAIL', 'canvas albedo lin %s; hall shade sRGB %s hue %.0f S %.2f; hall sun sRGB %s hue %.0f' % (np.round(a_, 3).tolist(), np.round(sh, 3).tolist(), h_, hsh[1], np.round(su, 3).tolist(), hsu[0] * 360))
      # ropes: edges of rope triangles longer than 0.25 m vs canvas triangles (Moller-Trumbore, vectorised)
      CT = T[can]; hits = 0; nseg = 0
      for t in T[rope]:
        for a, b in ((0, 1), (1, 2), (2, 0)):
          p, q = t[a], t[b]; dv = q - p; L = np.linalg.norm(dv)
          if L < 0.25: continue
          nseg += 1; dn = dv / L
          v0 = CT[:, 0]; e1 = CT[:, 1] - v0; e2 = CT[:, 2] - v0
          pv = np.cross(dn, e2); det = (e1 * pv).sum(1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
          tv = p - v0; u = (tv * pv).sum(1) * inv; qv = np.cross(tv, e1); v = (dn * qv).sum(1) * inv; tt = (e2 * qv).sum(1) * inv
          hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (tt > 0.02) & (tt < L - 0.02)
          if hit.any(): hits += 1
      res['ropes'] = ('PASS' if hits == 0 else 'FAIL', '%d of %d guy-rope edges pass through the canvas' % (hits, nseg))
    ok = all(v[0] == 'PASS' for v in res.values()); ok_all &= ok; rep[id_] = res
    print('BF_LOOK', id_, ' '.join('%s=%s' % (k, v[0]) for k, v in res.items()))
    for k, v in res.items(): print('    %s %s' % (k, v[1]))
  json.dump(rep, open(os.path.join(out, 'gates', 'bf_look.json'), 'w'), indent=1)
  print('BF_LOOK', 'PASS' if ok_all else 'FAIL'); sys.exit(0 if ok_all else 1)

if __name__ == '__main__':
  main()
