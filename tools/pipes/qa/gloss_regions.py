# Per-region roughness for animals: fur, hide and feathers keep the dry floor, while the eyes, the wet nose and lips,
# a fish's skin and a bird's beak keep their gloss.
#
# Why: qa/delight.py floored roughness over each material's WHOLE texture (ROUGH_MIN, 0.85 for animals in
# nature/run.sh), because image-to-3D bakes broad wet-look sheen into fur (white-patch audit 10 Dec). One floor for
# the whole texture also took the gloss off the eyes and the nose, so every animal looked stuffed: no catchlight in
# the eye, a felt nose. Wavecairn asked (12 Dec) for the floor to apply per region instead.
#
# How: the rig knows where the head is (all three rigs turn the head to -Y, and they know the snout or beak tip and
# the head length), so the regions are found on the mesh itself, in 3D, then painted into texture space:
#   * every head triangle is rasterised into the roughness texture's grid, giving each texel its 3D point
#   * head-local units: f = distance back from the tip over the head length, u = height within the head's section
#   * eyes: the darkest compact, roundish blob on each side of the head inside the eye box, preferring the place
#     eyes sit on that body plan; a side that is missing is mirrored from the other (bodies are bilaterally
#     symmetric), gated by darkness so a mirror never paints fur
#   * nose: the tip of the snout where it differs from the head's own coat (darker, or another colour: pink rat noses)
#   * lips: the dark mouth line along the lower muzzle
#   * beak (birds): the tip of the head where it differs from the feathers; fish: the whole body is wet (lower floor)
# Then roughness = max(source, floor) everywhere, and each region blends toward its own value (never above the
# source: a real scan's own glossy eye stays as glossy as it was). Region values: qa/gloss_regions.json.
#
# The numpy core (raster, regions, compose) has no Blender in it and is unit-tested on CPU
# (qa/gloss_regions_test.py); apply() is the Blender side the rigs call.
import json, os
import numpy as np

CFG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gloss_regions.json')))
LUM = np.array([0.2126, 0.7152, 0.0722])


def srgb2lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def raster(uv, attr, w, h):
  """Rasterise triangles into a texture grid. uv (T,3,2) in Blender UV space (v up, so row 0 is the bottom row, the
  same order as bpy image pixels); attr (T,3,C). Returns (h,w,C) float32 attribute and (h,w) bool coverage.
  Texel (i,j) has its centre at uv ((j+0.5)/w, (i+0.5)/h). A triangle smaller than a texel still marks the texel
  under its centre, so thin features (eyelids) leave no holes."""
  T = len(uv); C = attr.shape[-1]; out = np.zeros((h, w, C), np.float32); cov = np.zeros((h, w), bool)
  X = uv[..., 0] * w - 0.5; Y = uv[..., 1] * h - 0.5
  for t in range(T):
    x, y = X[t], Y[t]
    j0, j1 = max(int(np.floor(x.min())), 0), min(int(np.ceil(x.max())), w - 1)
    i0, i1 = max(int(np.floor(y.min())), 0), min(int(np.ceil(y.max())), h - 1)
    if j1 < j0 or i1 < i0: continue
    den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
    if abs(den) < 1e-12:
      ci, cj = int(round(float(y.mean()))), int(round(float(x.mean())))
      if 0 <= ci < h and 0 <= cj < w: out[ci, cj] = attr[t].mean(0); cov[ci, cj] = True
      continue
    gj, gi = np.meshgrid(np.arange(j0, j1 + 1), np.arange(i0, i1 + 1))
    l0 = ((y[1] - y[2]) * (gj - x[2]) + (x[2] - x[1]) * (gi - y[2])) / den
    l1 = ((y[2] - y[0]) * (gj - x[2]) + (x[0] - x[2]) * (gi - y[2])) / den
    l2 = 1 - l0 - l1; ins = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
    if not ins.any():
      ci, cj = int(round(float(y.mean()))), int(round(float(x.mean())))
      if 0 <= ci < h and 0 <= cj < w: out[ci, cj] = attr[t].mean(0); cov[ci, cj] = True
      continue
    a = attr[t]; L0, L1, L2 = l0[ins][:, None], l1[ins][:, None], l2[ins][:, None]
    out[gi[ins], gj[ins]] = L0 * a[0] + L1 * a[1] + L2 * a[2]; cov[gi[ins], gj[ins]] = True
  return out, cov


def head_local(P, frame):
  """Head-local coordinates for points P (N,3) of an animal whose head points to -Y. frame: tip_y (snout or beak
  tip), length (head length, m), xc (head centre line x), optional zmin (bird: only points above it are head).
  Returns f, u, s (side, -1..1 across the head) and the head mask."""
  L = float(frame['length']); f = (P[:, 1] - frame['tip_y']) / L
  head = (f >= -0.05) & (f <= 1.0)
  if frame.get('zmin') is not None: head &= P[:, 2] >= frame['zmin']
  u = np.zeros(len(P)); s = np.zeros(len(P)); nb = 10
  b = np.clip((f * nb).astype(int), 0, nb - 1); xc = float(frame['xc'])
  for k in range(nb):
    m = head & (b == k)
    if m.sum() < 3:   # empty bin: borrow the whole head's bounds
      m2 = head
    else: m2 = m
    if not m2.any(): continue
    z = P[m2, 2]; z0, z1 = np.percentile(z, 3), np.percentile(z, 85); hw = max(np.percentile(np.abs(P[m2, 0] - xc), 95), 1e-6)
    sel = b == k
    u[sel] = (P[sel, 2] - z0) / max(z1 - z0, 1e-6); s[sel] = (P[sel, 0] - xc) / hw
  return f, u, s, head


def _components(P, cell):
  """Connected components of points on a 3D grid (26-neighbourhood). Returns a component id per point."""
  key = np.floor(P / cell).astype(np.int64); vox = {}
  for i, k in enumerate(map(tuple, key)): vox.setdefault(k, []).append(i)
  cid = {}; n = 0
  for k0 in vox:
    if k0 in cid: continue
    stack = [k0]; cid[k0] = n
    while stack:
      k = stack.pop()
      for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
          for dz in (-1, 0, 1):
            q = (k[0] + dx, k[1] + dy, k[2] + dz)
            if q in vox and q not in cid: cid[q] = n; stack.append(q)
    n += 1
  out = np.zeros(len(P), np.int64)
  for k, idx in vox.items(): out[idx] = cid[k]
  return out, n


def find_eyes(P, lum, f, u, s, head, frame, cfg, medL):
  """The eye on each side: the darkest compact, roundish blob in the eye box, nearest where eyes sit on this body
  plan. Returns a list of eyes {side, centre (3,), r (m), score, mirrored}."""
  L = float(frame['length']); E = cfg['eye']; xc = float(frame['xc'])
  dark = np.clip((0.5 * medL - lum) / (0.25 * medL + 1e-9), 0, 1)
  box = head & (f >= E['f'][0]) & (f <= E['f'][1]) & (u >= E['u'][0]) & (u <= E['u'][1]) & (np.abs(s) > 0.15)
  cand = np.where(box & (dark > 0.2))[0]; best = {}
  if len(cand) >= 6:
    cid, n = _components(P[cand], 0.025 * L)
    for c in range(n):
      idx = cand[cid == c]
      if len(idx) < 6: continue
      wd = dark[idx]; cen = (P[idx] * wd[:, None]).sum(0) / wd.sum()
      d2 = ((P[idx] - cen) ** 2).sum(1); r = float(np.sqrt(2 * (d2 * wd).sum() / wd.sum()))
      if r > E['radius'][1] * L or r < 0.4 * E['radius'][0] * L: continue
      ev = np.sort(np.linalg.eigvalsh(np.cov((P[idx] - cen).T) + 1e-12 * np.eye(3)))[::-1]
      roundness = float(np.sqrt(ev[1] / max(ev[0], 1e-12)))   # a disc on the skin: two equal spreads; ear stripes are long
      fc, uc = float(np.mean(f[idx])), float(np.mean(u[idx]))
      prior = float(np.exp(-((fc - E['expect'][0]) ** 2 + (uc - E['expect'][1]) ** 2) / (2 * 0.22 ** 2)))
      score = float(wd.sum()) * prior * float(np.clip(roundness / 0.5, 0.2, 1.0)) * float(wd.mean())
      side = 'L' if cen[0] > xc else 'R'
      if side not in best or score > best[side]['score']:
        best[side] = {'side': side, 'centre': cen, 'r': r, 'score': score, 'f': fc, 'u': uc, 'mirrored': False, 'texels': int(len(idx))}
  # both sides should agree (bilateral symmetry): a lone blob that does not mirror the other side's is a marking
  if len(best) == 2:
    a, b = best['L'], best['R']
    if abs(a['f'] - b['f']) > 0.18 or abs(a['u'] - b['u']) > 0.25:
      keep = a if a['score'] >= b['score'] else b; best = {keep['side']: keep}
  if len(best) == 1:
    e = next(iter(best.values())); m = dict(e); c = e['centre'].copy(); c[0] = 2 * xc - c[0]
    m.update({'side': 'R' if e['side'] == 'L' else 'L', 'centre': c, 'mirrored': True, 'score': 0.0})
    best[m['side']] = m
  out = []
  for e in best.values():
    e = dict(e); e['r'] = float(np.clip(e['r'], E['radius'][0] * L, E['radius'][1] * L)); out.append(e)
  return out


def regions(P, rgb, cov, frame, kind):
  """Region weights (0..1) for texels with 3D points P (h,w,3), linear albedo rgb (h,w,3), coverage cov (h,w).
  Returns ({region: (h,w) weight}, info)."""
  cfg = CFG['kinds'][kind]; h, w = cov.shape; Pf = P.reshape(-1, 3); idx = np.where(cov.ravel())[0]
  W = {}; info = {'kind': kind}
  if len(idx) < 20: info['head_texels'] = int(len(idx)); return W, info
  p = Pf[idx]; c = rgb.reshape(-1, 3)[idx]; lum = c @ LUM
  f, u, s, head = head_local(p, frame); info['head_texels'] = int(head.sum())
  if head.sum() < 20: return W, info
  medL = float(np.median(lum[head])); chroma = c / np.maximum(c.sum(1, keepdims=True), 1e-6)
  cdist = np.linalg.norm(chroma - np.median(chroma[head], 0), axis=1); info['head_median_lum'] = round(medL, 4)
  def put(name, wt):
    full = np.zeros(h * w, np.float32); full[idx] = np.where(head, wt, 0); W[name] = full.reshape(h, w)
  if 'eye' in cfg:
    eyes = find_eyes(p, lum, f, u, s, head, frame, cfg, medL); we = np.zeros(len(p))
    soft = np.clip((0.8 * medL - lum) / (0.3 * medL + 1e-9), 0, 1)
    for e in eyes:
      # the disc of the eye, gated by darkness at its rim so the gloss stops where the eyelid fur starts (a glossy fur
      # ring caught the light as an orange halo round the eye); the centre stays glossy whatever its colour (amber iris)
      d = np.linalg.norm(p - e['centre'], axis=1); wt = np.clip((1.05 * e['r'] - d) / (0.25 * e['r']), 0, 1)
      core = np.clip((0.7 * e['r'] - d) / (0.2 * e['r']), 0, 1)
      wt = wt * (soft if e['mirrored'] else np.maximum(soft, core))   # a mirrored eye only where the skin is dark
      we = np.maximum(we, wt)
    put('eye', we)
    info['eyes'] = [{'side': e['side'], 'f': round(e['f'], 3), 'u': round(e['u'], 3), 'r_head': round(e['r'] / frame['length'], 3),
                     'score': round(e['score'], 2), 'mirrored': e['mirrored']} for e in eyes]
  wet = {}
  if 'nose' in cfg:
    N = cfg['nose']; tip = np.clip((N['f_end'] - f) / (N['f_end'] - N['f_full']), 0, 1)
    # nose leather differs from the coat: darker (most), another colour or paler (pink rat and hare noses, a cow's
    # pale wet muzzle)
    contrast = np.maximum.reduce([np.clip((0.8 * medL - lum) / (0.35 * medL + 1e-9), 0, 1), np.clip((cdist - 0.12) / 0.15, 0, 1),
                                  np.clip((lum / (medL + 1e-9) - 1.6) / 0.6, 0, 1)])
    upper = np.clip((u - (N['u_min'] - 0.1)) / 0.1, 0, 1); wn = tip * contrast * upper
    if (wn > 0.5).sum() < 4:   # a nose the same colour as the coat: the wet tip itself, softly
      wn = np.maximum(wn, 0.6 * np.clip((N['f_full'] - f) / (0.5 * N['f_full']), 0, 1) * upper); info['nose_fallback'] = True
    wet['nose'] = wn
  if 'lips' in cfg:
    Lp = cfg['lips']
    wet['lips'] = np.clip((Lp['f_end'] - f) / 0.1, 0, 1) * np.clip((Lp['u_max'] - u) / 0.1, 0, 1) * np.clip((0.55 * medL - lum) / (0.25 * medL + 1e-9), 0, 1)
  if 'beak' in cfg:
    Bk = cfg['beak']; tip = np.clip((Bk['f_end'] - f) / (Bk['f_end'] - Bk['f_full']), 0, 1)
    contrast = np.maximum(np.clip((np.abs(lum - medL) / (medL + 1e-9) - 0.25) / 0.3, 0, 1), np.clip((cdist - 0.12) / 0.15, 0, 1))
    wb = tip * contrast
    if (wb > 0.5).sum() < 4: wb = np.maximum(wb, np.clip((Bk['f_full'] - f) / (0.5 * Bk['f_full']), 0, 1)); info['beak_fallback'] = True
    wet['beak'] = wb
  # a dark-faced animal must not turn into a glossy mask: keep only the strongest region texels up to the cap
  if wet:
    tot = np.maximum.reduce(list(wet.values())); share = float(tot[head].sum() / head.sum())
    if share > cfg['region_cap']:
      t = float(np.quantile(tot[head], 1 - cfg['region_cap'])); info['capped'] = round(share, 3)
      for k in wet: wet[k] = np.where(tot >= t, wet[k], 0)
    for k, v in wet.items(): put(k, v)
  return W, info


def dilate(wt, cov, n=2):
  """Grow weights n texels into texels no head triangle covers (UV gutters), so mip levels do not pull the floor
  back over the edge of a small region."""
  out = wt.copy()
  for _ in range(n):
    g = out.copy()
    g[1:] = np.maximum(g[1:], out[:-1]); g[:-1] = np.maximum(g[:-1], out[1:])
    g[:, 1:] = np.maximum(g[:, 1:], out[:, :-1]); g[:, :-1] = np.maximum(g[:, :-1], out[:, 1:])
    out = np.where(cov, out, g)
  return out


def compose(src, floor, W, kind, cov=None):
  """Final roughness (h,w): the floor everywhere, each region blended toward its own value, never rougher than the
  source there. src: (h,w) source roughness or None (scalar material: the region values alone)."""
  cfg = CFG['kinds'][kind]; shape = next(iter(W.values())).shape if W else (src.shape if src is not None else (1, 1))
  base = np.maximum(src, floor) if src is not None else np.full(shape, floor, np.float32)
  R = base.astype(np.float32).copy()
  for name in sorted(W, key=lambda k: -cfg[k]['rough']):   # glossiest last: an eye inside the nose box stays an eye
    t = cfg[name]['rough']; v = np.minimum(src, t) if src is not None else t
    wt = dilate(W[name], cov) if cov is not None else W[name]
    R = R + wt * (v - R)
  return np.clip(R, 0, 1)


# ---------------------------------------------------------------- Blender side
def _upstream(sock):
  """(image node, channel or None, multiply node or None) feeding a socket: TEX_IMAGE through an optional
  SEPARATE_COLOR and the glTF importer's factor MULTIPLY."""
  ch = None; mul = None; stack = [(l, None) for l in sock.links]
  while stack:
    l, c = stack.pop(); n = l.from_node
    if n.type == 'SEPARATE_COLOR': c = {'Red': 0, 'Green': 1, 'Blue': 2}.get(l.from_socket.name, 1)
    if n.type == 'MATH' and n.operation == 'MULTIPLY': mul = n
    if n.type == 'TEX_IMAGE' and n.image: return n, c, mul
    for i in n.inputs: stack += [(l2, c) for l2 in i.links]
  return None, None, None


def floor_all(body, floor):
  """The old behaviour, kept as the fallback when regions cannot be found (no UVs, no texture)."""
  for m in {s.material for s in body.material_slots if s.material and s.material.use_nodes}:
    bs = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not bs: continue
    tn, ch, mul = _upstream(bs.inputs['Roughness'])
    if tn is not None:
      im = tn.image; w, h = im.size; px = np.array(im.pixels[:], np.float32).reshape(h, w, 4); k = 1.0
      if mul is not None: k = next((float(i.default_value) for i in mul.inputs if not i.links), 1.0)
      cs = [ch] if ch is not None else [0, 1, 2]
      for c in cs: px[..., c] = np.maximum(px[..., c] * k, floor)
      im.pixels[:] = px.ravel()
      if mul is not None:
        for i in mul.inputs:
          if not i.links: i.default_value = 1.0
      try: im.pack()
      except Exception: pass
    elif not bs.inputs['Roughness'].links:
      bs.inputs['Roughness'].default_value = max(bs.inputs['Roughness'].default_value, floor)


def apply(body, frame, kind, floor=None, max_size=2048):
  """Floor the roughness of every material on body, except the wet and polished regions of the head. body: a mesh
  object with the head at -Y (rig orientation). Returns a report for fit.json."""
  import bpy
  cfg = CFG['kinds'][kind]; floor = float(cfg['floor'] if floor is None else floor)
  rep = {'kind': kind, 'floor': floor, 'materials': []}
  me = body.data; me.calc_loop_triangles(); T = len(me.loop_triangles)
  if not me.uv_layers or T == 0:
    floor_all(body, floor); rep['fallback'] = 'no UVs'; return rep
  tv = np.zeros(T * 3, np.int64); me.loop_triangles.foreach_get('vertices', tv); tv = tv.reshape(T, 3)
  tl = np.zeros(T * 3, np.int64); me.loop_triangles.foreach_get('loops', tl); tl = tl.reshape(T, 3)
  tm = np.zeros(T, np.int64); me.loop_triangles.foreach_get('material_index', tm)
  co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
  M = np.array(body.matrix_world); co = co @ M[:3, :3].T + M[:3, 3]
  uvd = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uvd); uvd = uvd.reshape(-1, 2)
  # head triangles: any corner inside the head (with a margin) -- the rest of the body only needs the floor
  fv, _, _, hv = head_local(co, dict(frame, length=frame['length'] * 1.15))
  done = set()
  for mi, slot in enumerate(body.material_slots):
    m = slot.material
    if m is None or not m.use_nodes or m.name in done: continue
    done.add(m.name); bs = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not bs: continue
    mr = {'material': m.name}; rep['materials'].append(mr)
    bt, _, _ = _upstream(bs.inputs['Base Color']); rt, ch, mul = _upstream(bs.inputs['Roughness'])
    if bt is None or (rt is None and bs.inputs['Roughness'].links):
      floor_all(body, floor); mr['fallback'] = 'no base colour texture' if bt is None else 'roughness not from a texture'; continue
    bim = bt.image; bw, bh = bim.size
    bpx = np.array(bim.pixels[:], np.float32).reshape(bh, bw, 4)[..., :3]
    if bim.colorspace_settings.name.lower().startswith('srgb'): bpx = srgb2lin(bpx)
    if rt is not None:
      im = rt.image; w, h = im.size; px = np.array(im.pixels[:], np.float32).reshape(h, w, 4)
      k = next((float(i.default_value) for i in mul.inputs if not i.links), 1.0) if mul is not None else 1.0
      src = (px[..., ch] if ch is not None else px[..., :3] @ LUM) * k; mr['source'] = 'texture'
    else:
      w, h = min(bw, max_size), min(bh, max_size); src = None; mr['source'] = 'scalar %.3f' % bs.inputs['Roughness'].default_value
    sel = np.where((tm == mi) & hv[tv].any(1))[0]
    pos, cov = raster(uvd[tl[sel]], co[tv[sel]], w, h)
    bi = np.clip(((np.arange(h) + 0.5) / h * bh).astype(int), 0, bh - 1); bj = np.clip(((np.arange(w) + 0.5) / w * bw).astype(int), 0, bw - 1)
    alb = bpx[bi][:, bj]
    W, info = regions(pos, alb, cov, frame, kind); mr.update(info)
    R = compose(src, floor, W, kind, cov)
    if rt is not None:
      if ch is not None: px[..., ch] = R
      else: px[..., 0] = px[..., 1] = px[..., 2] = R
      im.pixels[:] = px.ravel()
      if mul is not None:
        for i in mul.inputs:
          if not i.links: i.default_value = 1.0
    else:
      im = bpy.data.images.new(m.name + '_rough', w, h, alpha=True); im.colorspace_settings.name = 'Non-Color'
      px = np.ones((h, w, 4), np.float32); px[..., 0] = px[..., 1] = px[..., 2] = R; im.pixels[:] = px.ravel()
      nt = m.node_tree; tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = im; tn.location = bs.location[0] - 500, bs.location[1] - 250
      sp = nt.nodes.new('ShaderNodeSeparateColor'); sp.location = bs.location[0] - 220, bs.location[1] - 250
      uvn = next((n for n in nt.nodes if n.type == 'UVMAP'), None)
      if uvn is not None: nt.links.new(uvn.outputs['UV'], tn.inputs['Vector'])
      nt.links.new(tn.outputs['Color'], sp.inputs['Color']); nt.links.new(sp.outputs['Green'], bs.inputs['Roughness'])
    try: im.pack()
    except Exception: pass
    mr['image'] = im.name; mr['size'] = [w, h]
    for name, wt in W.items():
      sel_ = wt > 0.5; mr.setdefault('regions', {})[name] = {'texels': int(sel_.sum()), 'rough_mean': round(float(R[sel_].mean()), 3) if sel_.any() else None}
    allw = np.maximum.reduce(list(W.values())) if W else np.zeros((h, w))
    rest = cov & (allw < 0.05); mr['head_coat_rough_min'] = round(float(R[rest].min()), 3) if rest.any() else None
    mr['glossy_share'] = round(float((R < 0.3).mean()), 5)
  return rep
