"""Fur as real fibres on an animal skin (shared fibre method, fur side; hair core lives with the people thread).

Builds the fur INPUTS on a skin mesh -- area-weighted roots, groom direction field (head to tail, down the legs),
length map (short face/legs, long ridge), root colour sampled from the skin's own albedo (scan / coat.py texture) --
and grows Blender hair curves (Cycles Principled Hair, per-point colour: darker roots, lighter tips) with clumps.

Use as a prop_shot hook:  PS_HOOK=tools/pipes/fibres/fur.py FUR='{"len_m":0.035,...}'  (prop_shot exec()s it with obs)
or import: from fur import fur_on; fur_on(mesh_obj, **opts)
grow(roots, dirs, normals, lengths, colours, opts) keeps the call shape of the shared grower.
"""
import bpy, bmesh, math, os, json
import numpy as np

DEF = dict(len_m=0.03, density_cm2=30.0, seed=7, pts=6, lift_deg=28.0, tip_lift_deg=4.0, jitter_deg=16.0,
           len_jit=0.3, clump_m=0.012, clump=0.45, r_root_mm=0.22, r_tip_mm=0.05, root_dark=0.72, tip_light=1.18,
           legs_len=0.35, head_len=0.4, ridge_len=1.35, belly_len=1.15, leg_z=0.42, head_share=0.2, down_w=0.55,
           smooth_iter=0, skin_dark=0.75, col_gain=0.55, horn_z=None, hoof_z=0.04, rough=0.38, radial_rough=0.55, max_strands=900000, fwd=None, sat=1.0, gravity=0.0, kink_m=0.0, clump_col=0.0, layers=None, col_blur=0, bare_luma=0.0, parts=None)

def _albedo_image(o):
  for ms in o.material_slots:
    m = ms.material
    if not m or not m.use_nodes: continue
    for n in m.node_tree.nodes:
      if n.type == 'BSDF_PRINCIPLED':
        l = n.inputs['Base Color'].links
        while l:
          fn = l[0].from_node
          if fn.type == 'TEX_IMAGE': return fn.image
          l = next((i.links for i in fn.inputs if i.links), None)
  return None

def _samples(o, opts, rng):
  me = o.data; me.calc_loop_triangles()
  mw = np.array(o.matrix_world)
  co = np.array([v.co[:] for v in me.vertices]); co = co @ mw[:3, :3].T + mw[:3, 3]
  tri = np.array([t.vertices[:] for t in me.loop_triangles]); tl = np.array([t.loops[:] for t in me.loop_triangles])
  a, b, c = co[tri[:, 0]], co[tri[:, 1]], co[tri[:, 2]]
  cr = np.cross(b - a, c - a); area = np.linalg.norm(cr, axis=1) / 2
  n = int(min(opts['max_strands'], area.sum() * 1e4 * opts['density_cm2']))
  f = rng.choice(len(tri), n, p=area / area.sum())
  u, v = rng.random(n), rng.random(n); s = u + v > 1; u[s], v[s] = 1 - u[s], 1 - v[s]; w = 1 - u - v
  P = a[f] * w[:, None] + b[f] * u[:, None] + c[f] * v[:, None]
  N = cr[f] / (np.linalg.norm(cr[f], axis=1)[:, None] + 1e-12)
  uvl = me.uv_layers.active
  col = np.full((n, 3), 0.25)
  img = _albedo_image(o)
  if uvl is not None and img is not None:
    uv = np.zeros(len(me.loops) * 2); uvl.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    UV = uv[tl[f, 0]] * w[:, None] + uv[tl[f, 1]] * u[:, None] + uv[tl[f, 2]] * v[:, None]
    W, H = img.size; px = np.zeros(W * H * img.channels, dtype=np.float32); img.pixels.foreach_get(px); px = px.reshape(H, W, img.channels)
    X = (np.mod(UV[:, 0], 1) * (W - 1)).astype(int); Y = (np.mod(UV[:, 1], 1) * (H - 1)).astype(int)
    col = px[Y, X, :3].astype(float)
    raw_l = col.mean(1)   # eyes, nose, lips and pads are the near-black texels: they stay bare (bare_luma, sRGB)
    if opts.get('col_blur', 0):   # image-to-3D bakes carved fur shading into the texture: blur colour over the mesh, take roots from that
      Xl = (np.mod(uv[:, 0], 1) * (W - 1)).astype(int); Yl = (np.mod(uv[:, 1], 1) * (H - 1)).astype(int)
      lc = px[Yl, Xl, :3].astype(float); lv = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', lv)
      nv = len(me.vertices); vc = np.zeros((nv, 3)); np.add.at(vc, lv, lc); cnt = np.bincount(lv, minlength=nv)[:, None]; vc /= np.maximum(cnt, 1)
      ed = np.zeros(len(me.edges) * 2, int); me.edges.foreach_get('vertices', ed); ed = ed.reshape(-1, 2)
      deg = np.bincount(ed.ravel(), minlength=nv)[:, None]
      for _ in range(int(opts['col_blur'])):
        acc = np.zeros_like(vc); np.add.at(acc, ed[:, 0], vc[ed[:, 1]]); np.add.at(acc, ed[:, 1], vc[ed[:, 0]])
        vc = 0.5 * vc + 0.5 * acc / np.maximum(deg, 1)
      col = vc[tri[f, 0]] * w[:, None] + vc[tri[f, 1]] * u[:, None] + vc[tri[f, 2]] * v[:, None]
      sk = me.color_attributes.new('fur_skin', 'FLOAT_COLOR', 'POINT')
      vl = vc if not (img.colorspace_settings.name == 'sRGB') else np.where(vc <= 0.04045, vc / 12.92, ((vc + 0.055) / 1.055) ** 2.4)
      sk.data.foreach_set('color', np.concatenate([vl, np.ones((nv, 1))], 1).ravel().astype(np.float32))
    if not img.is_float and img.colorspace_settings.name == 'sRGB':   # bpy gives 8-bit sRGB pixels still sRGB-encoded
      col = np.where(col <= 0.04045, col / 12.92, ((col + 0.055) / 1.055) ** 2.4)
  if not (uvl is not None and img is not None): raw_l = np.ones(n)
  bare = raw_l < opts.get('bare_luma', 0)
  return P, N, col, n, bare, raw_l

def _frame(P, opts):
  lo, hi = P.min(0), P.max(0); ext = hi - lo
  if opts.get('fwd') is not None: F = np.array(opts['fwd'], float)
  else:
    ax = 0 if ext[0] > ext[1] else 1   # long horizontal axis; head end = the end whose top is higher (raised head)
    t = (P[:, ax] - lo[ax]) / ext[ax]
    zA = np.percentile(P[t < 0.15, 2], 95); zB = np.percentile(P[t > 0.85, 2], 95)
    F = np.zeros(3); F[ax] = 1.0 if zB > zA else -1.0
  return lo, hi, F

def groom(P, N, opts, rng):
  lo, hi, F = _frame(P, opts); H = hi[2] - lo[2]
  rel = (P - lo) / np.maximum(hi - lo, 1e-6)
  zf = rel[:, 2]
  along = (P @ F - (lo @ F if F.sum() > 0 else hi @ F)) / max(abs((hi - lo) @ F), 1e-6)   # 0 = tail end, 1 = nose end
  along = np.clip(along if F.sum() > 0 else -along, 0, 1)
  up = np.array([0, 0, 1.0])
  legw = np.clip((opts['leg_z'] - zf) / opts['leg_z'], 0, 1)
  d = -F[None, :] * (1 - legw[:, None]) + (-up[None, :]) * (opts['down_w'] + 1.6 * legw[:, None])
  d = d - N * (d * N).sum(1)[:, None]
  bad = np.linalg.norm(d, axis=1) < 1e-4; d[bad] = np.cross(N[bad], F)
  d /= np.linalg.norm(d, axis=1)[:, None] + 1e-12
  ja = np.radians(opts['jitter_deg']) * rng.standard_normal(len(P))
  bt = np.cross(N, d); d = d * np.cos(ja)[:, None] + bt * np.sin(ja)[:, None]
  L = np.full(len(P), opts['len_m'])
  L *= 1 - (1 - opts['legs_len']) * legw
  head = along > 1 - opts['head_share']; L[head] *= opts['head_len']
  ridge = (N[:, 2] > 0.75) & (zf > 0.6) & ~head; L[ridge] *= opts['ridge_len']
  belly = (N[:, 2] < -0.6) & (legw < 0.5); L[belly] *= opts['belly_len']
  L *= 1 + opts['len_jit'] * (rng.random(len(P)) * 2 - 1)
  return d, L

def grow(roots, dirs, normals, lengths, colours, opts, name='fur'):
  rng = np.random.default_rng(opts.get('seed', 7) + 1); n, k = len(roots), opts['pts']
  # clumps: roots hashed to clump_m cells; tips pulled toward the clump's mean tip
  cell = np.floor(roots / opts['clump_m']).astype(np.int64); key = cell[:, 0] * 73856093 ^ cell[:, 1] * 19349663 ^ cell[:, 2] * 83492791
  _, inv = np.unique(key, return_inverse=True)
  a0, a1 = np.radians(opts['lift_deg']), np.radians(opts['tip_lift_deg'])
  s = np.linspace(0, 1, k)
  pts = np.zeros((n, k, 3)); p = roots.copy()
  seg = lengths / (k - 1)
  for i in range(k):
    pts[:, i] = p
    if i == k - 1: break
    ang = a0 + (a1 - a0) * s[i]
    step = dirs * np.cos(ang) + normals * np.sin(ang)
    p = p + step * seg[:, None]
  if opts.get('gravity', 0):   # long hair sags under its own weight, more toward the tip
    pts[:, :, 2] -= opts['gravity'] * lengths[:, None] * (s ** 2)[None, :]
  if opts.get('kink_m', 0):   # coarse guard hairs are not straight: a small random bend per strand
    kv = rng.standard_normal((n, 3)) * opts['kink_m']; pts += kv[:, None, :] * np.sin(np.pi * s)[None, :, None]
  tips = pts[:, -1]
  cnt = np.bincount(inv); ct = np.stack([np.bincount(inv, tips[:, j]) for j in range(3)], 1) / cnt[:, None]
  pull = opts['clump'] * (s ** 1.5)
  pts += (ct[inv] - tips)[:, None, :] * pull[None, :, None]
  cv = bpy.data.hair_curves.new(name); cv.add_curves([k] * n)
  cv.attributes['position'].data.foreach_set('vector', pts.reshape(-1).astype(np.float32))
  rad = (opts['r_root_mm'] + (opts['r_tip_mm'] - opts['r_root_mm']) * s) * 1e-3
  ra = cv.attributes.new('radius', 'FLOAT', 'POINT'); ra.data.foreach_set('value', np.tile(rad, n).astype(np.float32))
  if opts.get('clump_col', 0):   # whole locks differ in shade (sun bleach, dirt): one factor per clump
    cf = 1 + opts['clump_col'] * rng.standard_normal(inv.max() + 1); colours = colours * np.clip(cf[inv], 0.5, 1.6)[:, None]
  if opts.get('strand_col', 0):   # every fibre its own shade (real coats are a mix of lighter and darker hairs)
    colours = colours * np.clip(1 + opts['strand_col'] * rng.standard_normal(n), 0.4, 1.8)[:, None]
  tone = opts['root_dark'] + (opts['tip_light'] - opts['root_dark']) * np.sqrt(s)
  c = np.clip(colours[:, None, :] * tone[None, :, None], 0, 1)
  ca = cv.attributes.new('fcol', 'FLOAT_COLOR', 'POINT')
  ca.data.foreach_set('color', np.concatenate([c, np.ones((n, k, 1))], 2).reshape(-1).astype(np.float32))
  ob = bpy.data.objects.new(name, cv); bpy.context.scene.collection.objects.link(ob)
  m = bpy.data.materials.new('fur_fibre'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
  out = nt.nodes.new('ShaderNodeOutputMaterial'); hb = nt.nodes.new('ShaderNodeBsdfHairPrincipled')
  try: hb.parametrization = 'COLOR'
  except Exception: pass
  at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'fcol'
  nt.links.new(at.outputs['Color'], hb.inputs['Color'])
  for k_, v_ in (('Roughness', opts['rough']), ('Radial Roughness', opts['radial_rough']), ('Coat', 0.0), ('IOR', 1.55)):
    if k_ in hb.inputs: hb.inputs[k_].default_value = v_
  nt.links.new(hb.outputs[0], out.inputs['Surface']); cv.materials.append(m)
  return ob

def fur_on(o, **kw):
  opts = dict(DEF); opts.update(kw); rng = np.random.default_rng(opts['seed'])
  if opts['smooth_iter'] or opts.get('col_blur'):   # image-to-3D meshes are split at every UV seam: weld first, or smoothing tears the islands apart
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(o.data); bm.free()
  if opts['smooth_iter']:
    md = o.modifiers.new('fur_smooth', 'SMOOTH'); md.factor = 0.5; md.iterations = int(opts['smooth_iter'])
    bpy.context.view_layer.objects.active = o
    with bpy.context.temp_override(object=o): bpy.ops.object.modifier_apply(modifier=md.name)
  for fl in (opts.get('flatten') or []):   # sculpt away image-to-3D hair lumps (mane, forelock): dark verts in a zone, relaxed into the skin around them
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(o.data); bm.free()
    me = o.data; img = _albedo_image(o); uvl = me.uv_layers.active
    W, H = img.size; px = np.zeros(W * H * img.channels, dtype=np.float32); img.pixels.foreach_get(px); px = px.reshape(H, W, img.channels)
    uv = np.zeros(len(me.loops) * 2); uvl.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    lum = px[(np.mod(uv[:, 1], 1) * (H - 1)).astype(int), (np.mod(uv[:, 0], 1) * (W - 1)).astype(int), :3].mean(1)
    lv = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', lv); nv = len(me.vertices)
    vl = np.bincount(lv, lum, nv) / np.maximum(np.bincount(lv, minlength=nv), 1)
    co = np.zeros(nv * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); mw = np.array(o.matrix_world); cw = co @ mw[:3, :3].T + mw[:3, 3]
    lo0, hi0, F0 = _frame(cw, opts); al0 = cw @ F0; al0 = (al0 - al0.min()) / max(np.ptp(al0), 1e-6); zf0 = (cw[:, 2] - lo0[2]) / max(hi0[2] - lo0[2], 1e-6)
    sel = (al0 >= fl['al'][0]) & (al0 <= fl['al'][1]) & (zf0 >= fl['z'][0]) & (zf0 <= fl['z'][1]) & (vl < fl.get('dark', 0.12))
    ed = np.zeros(len(me.edges) * 2, int); me.edges.foreach_get('vertices', ed); ed = ed.reshape(-1, 2)
    for _ in range(int(fl.get('grow_rings', 2))):
      g = sel.copy(); g[ed[sel[ed[:, 0]], 1]] = True; g[ed[sel[ed[:, 1]], 0]] = True; sel = g
    if fl.get('mode') == 'ellipse':   # colour-blind: per slice, fit the neck/head as an ellipse from its lower half; every upper vert outside it (mesh mane, forelock) is pulled onto it
      lat = np.cross(F0, [0, 0, 1.0]); lat /= np.linalg.norm(lat); Mi = np.linalg.inv(mw[:3, :3])
      zon = (al0 >= fl['al'][0]) & (al0 <= fl['al'][1]) & (zf0 >= fl['z'][0]) & (zf0 <= fl['z'][1])
      nb = int(fl.get('slices', 60)); edges_ = np.linspace(fl['al'][0], fl['al'][1], nb + 1); moved = 0
      for k in range(nb):
        sl = zon & (al0 >= edges_[k]) & (al0 < edges_[k + 1])
        if sl.sum() < 30: continue
        X = cw[sl] @ lat; Z = cw[sl, 2]
        cx = np.median(X); zlo = np.percentile(Z, 2); zmid = np.percentile(Z, 50)
        low = Z <= zmid
        a = np.percentile(np.abs(X[low] - cx), 97); cz = zmid; b = (cz - zlo) * fl.get('top_mul', 1.0)
        if a < 1e-3 or b < 1e-3: continue
        up = Z > cz; e = np.hypot((X - cx) / a, (Z - cz) / b)
        m = up & (e > 1.0)
        if not m.any(): continue
        ids = np.where(sl)[0][m]; f = 1.0 / e[m]
        nx = cx + (X[m] - cx) * f; nz = cz + (Z[m] - cz) * f
        cw[ids] += lat[None, :] * (nx - X[m])[:, None]; cw[ids, 2] = nz; moved += int(m.sum())
      co = (cw - mw[:3, 3]) @ Mi.T
      me.vertices.foreach_set('co', co.ravel()); me.update()
      if fl.get('relax', 0):   # smooth the pulled surface a little so it is not a hard shell
        co = co.reshape(-1, 3); deg = np.bincount(ed.ravel(), minlength=nv)[:, None]; zs = zon.copy()
        for _ in range(int(fl['relax'])):
          acc = np.zeros_like(co); np.add.at(acc, ed[:, 0], co[ed[:, 1]]); np.add.at(acc, ed[:, 1], co[ed[:, 0]])
          co[zs] = 0.5 * co[zs] + 0.5 * (acc[zs] / np.maximum(deg[zs], 1))
        me.vertices.foreach_set('co', co.ravel()); me.update()
      print('FUR ellipse-flattened verts', moved); continue
    if fl.get('mode') == 'radial':   # per slice along the body: the skin's radius by angle from the non-hair verts; hair verts pulled onto it
      lat = np.cross(F0, [0, 0, 1.0]); lat /= np.linalg.norm(lat); Mi = np.linalg.inv(mw[:3, :3])
      nb = int(fl.get('slices', 40)); a0_, a1_ = fl['al']; edges_ = np.linspace(a0_, a1_, nb + 1)
      for k in range(nb):
        sl = (al0 >= edges_[k]) & (al0 < edges_[k + 1])
        if not (sl & sel).any() or (sl & ~sel).sum() < 20: continue
        X = cw[sl] @ lat; Z = cw[sl, 2]; ns = ~sel[sl]
        cx, cz = np.median(X[ns]), np.median(Z[ns])
        th = np.arctan2(Z - cz, X - cx); r = np.hypot(X - cx, Z - cz)
        tb = ((th + np.pi) / (2 * np.pi) * 36).astype(int) % 36
        rr = np.full(36, np.nan)
        for b in range(36):
          mm = ns & (tb == b)
          if mm.sum() >= 3: rr[b] = np.percentile(r[mm], 90)
        if np.isnan(rr).all(): continue
        ok = ~np.isnan(rr); idx = np.arange(36)
        rr = np.interp(idx, np.concatenate([idx[ok] - 36, idx[ok], idx[ok] + 36]), np.tile(rr[ok], 3))
        rr[~ok] *= fl.get('fill_mul', 1.0)   # bins with no skin verts (all hair) were filled from the sides: a neck crest is fuller than its sides
        ids = np.where(sl)[0][sel[sl]]; s_ = sel[sl]
        tgt = rr[tb[s_]] * fl.get('r_mul', 0.98)
        scale = np.minimum(1.0, tgt / np.maximum(r[s_], 1e-6))
        nx = cx + (X[s_] - cx) * scale; nz = cz + (Z[s_] - cz) * scale
        cw[ids] += lat[None, :] * (nx - X[s_])[:, None]; cw[ids, 2] = nz
      co = (cw - mw[:3, 3]) @ Mi.T
      me.vertices.foreach_set('co', co.ravel()); me.update(); print('FUR radial-flattened verts', int(sel.sum())); continue
    deg = np.bincount(ed.ravel(), minlength=nv)[:, None]
    for _ in range(int(fl.get('iters', 80))):
      acc = np.zeros_like(co); np.add.at(acc, ed[:, 0], co[ed[:, 1]]); np.add.at(acc, ed[:, 1], co[ed[:, 0]])
      co[sel] = 0.5 * co[sel] + 0.5 * (acc[sel] / np.maximum(deg[sel], 1))
    me.vertices.foreach_set('co', co.ravel()); me.update()
    print('FUR flattened verts', int(sel.sum()))
  if opts.get('cut_thin'):   # image-to-3D manes/forelocks are thin solid sheets: cut faces whose mesh is thinner than cut_thin m, in a zone
    import mathutils.bvhtree as _bvh
    ct = opts['cut_thin']; bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); bm.normal_update()
    tree = _bvh.BVHTree.FromBMesh(bm); mw = np.array(o.matrix_world)
    vv = np.array([v.co[:] for v in bm.verts]); lo0, hi0, F0 = _frame(vv @ mw[:3, :3].T + mw[:3, 3], opts)
    a0 = vv @ mw[:3, :3].T @ F0; amin, aptp = a0.min(), max(np.ptp(a0), 1e-6)
    kill = []
    for f in bm.faces:
      c = f.calc_center_median(); cw = np.array(mw[:3, :3]) @ np.array(c[:]) + mw[:3, 3]
      al = (cw @ F0 - amin) / aptp; zf = (cw[2] - lo0[2]) / max(hi0[2] - lo0[2], 1e-6)
      if not (ct['al'][0] <= al <= ct['al'][1] and ct['z'][0] <= zf <= ct['z'][1]): continue
      h = tree.ray_cast(c - f.normal * 1e-3, -f.normal, ct['thick_m'])
      if h[0] is not None: kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context='FACES_ONLY')
    # drop loose bits left hanging
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bm.to_mesh(o.data); bm.free()
    print('FUR cut thin faces', len(kill))
  P, N, col, n, bare, raw_l = _samples(o, opts, rng)
  if opts['sat'] != 1.0:
    g = col.mean(1, keepdims=True); col = np.clip(g + (col - g) * opts['sat'], 0, 1)
  if opts.get('coat_srgb'):   # recolour toward a field-guide coat colour, keeping the scan's light/dark pattern (black Heck ox -> brown shaggy beast)
    tgt = np.array(opts['coat_srgb'], float) / 255.0; tgt = np.where(tgt <= 0.04045, tgt / 12.92, ((tgt + 0.055) / 1.055) ** 2.4)
    lum = col.mean(1, keepdims=True); rel = lum / max(float(np.median(lum)), 1e-4)
    col = col * (1 - opts.get('coat_mix', 0.8)) + np.clip(tgt[None, :] * rel ** 0.6, 0, 1) * opts.get('coat_mix', 0.8)
  # fibre colour: dense fur scatters light many times, so a fibre must be darker than the coat it makes (col_gain)
  col = col * opts['col_gain']
  lo, hi, F = _frame(P, opts); zf = (P[:, 2] - lo[2]) / max(hi[2] - lo[2], 1e-6)
  _alb = (P @ F); _alb = (_alb - _alb.min()) / max(np.ptp(_alb), 1e-6)
  bare = bare & (_alb > 1 - opts.get('bare_share', 0.25))   # eyes/nose/lips are in the head end: dark coat marks elsewhere keep their fur
  if opts.get('bare_r', 0) and bare.any():   # eyes/nostrils: a ring round each dark spot stays bare too, or fur closes over the eye
    from mathutils.kdtree import KDTree
    kd = KDTree(int(bare.sum())); [kd.insert(p_, i) for i, p_ in enumerate(P[bare])]; kd.balance()
    near = np.array([kd.find(p_)[2] < opts['bare_r'] for p_ in P])
    bare = bare | near
  keep = (zf > opts['hoof_z']) & ~bare
  if opts.get('hoof_srgb'):   # bare hooves below the fur: image-to-3D paints them chalk-white; real hooves are dark horn
    hz = lo[2] + (hi[2] - lo[2]) * opts.get('hoof_band', 0.06); hc = np.array(opts['hoof_srgb'], float) / 255.0; hc = np.where(hc <= 0.04045, hc / 12.92, ((hc + 0.055) / 1.055) ** 2.4)
    for ms in o.material_slots:
      m_ = ms.material
      if not m_ or not m_.use_nodes: continue
      nt_ = m_.node_tree; bsdf = next((x for x in nt_.nodes if x.type == 'BSDF_PRINCIPLED'), None)
      if not bsdf or not bsdf.inputs['Base Color'].links: continue
      src_ = bsdf.inputs['Base Color'].links[0].from_socket
      geo = nt_.nodes.new('ShaderNodeNewGeometry'); sep = nt_.nodes.new('ShaderNodeSeparateXYZ'); mr = nt_.nodes.new('ShaderNodeMapRange')
      mr.inputs['From Min'].default_value = hz; mr.inputs['From Max'].default_value = hz - 0.03; mr.inputs['To Min'].default_value = 0; mr.inputs['To Max'].default_value = 1
      mx = nt_.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['B'].default_value = (*hc, 1)
      nt_.links.new(geo.outputs['Position'], sep.inputs[0]); nt_.links.new(sep.outputs['Z'], mr.inputs['Value']); nt_.links.new(mr.outputs['Result'], mx.inputs['Factor'])
      nt_.links.new(src_, mx.inputs['A']); nt_.links.new(mx.outputs['Result'], bsdf.inputs['Base Color'])
    print('FUR hooves darkened below z', round(hz, 3))
  if opts.get('horn_thin'):   # horns/antlers = thin tubes above horn_z in the head end (by shape: colour failed, a zone left the face bare)
    import mathutils, mathutils.bvhtree as _bvh
    bm_ = bmesh.new(); bm_.from_mesh(o.data); bm_.transform(o.matrix_world); tree_ = _bvh.BVHTree.FromBMesh(bm_)
    al = (P @ F); al = (al - al.min()) / max(np.ptp(al), 1e-6)
    cand = np.where(keep & (al > 1 - opts.get('horn_share', 0.4)) & (zf > (opts.get('horn_z') or 0.6)))[0]
    th = opts['horn_thin']
    for i in cand:
      h_ = tree_.ray_cast(mathutils.Vector(P[i] - N[i] * 1e-3), mathutils.Vector(-N[i]), th)
      h2 = tree_.ray_cast(mathutils.Vector(P[i] + N[i] * 1e-3), mathutils.Vector(N[i]), th)   # image-to-3D horns often have flipped normals
      if h_[0] is not None or h2[0] is not None: keep[i] = False
    bm_.free(); print('FUR horn roots bare', int(len(cand) - keep[cand].sum()), 'of', len(cand))
  elif opts['horn_z'] is not None:   # horns / antlers: above horn_z in the head end stay bare
    al = (P @ F); al = (al - al.min()) / max(np.ptp(al), 1e-6)
    keep &= ~((zf > opts['horn_z']) & (al > 1 - opts.get('horn_share', opts['head_share'])))
  for pi, pt in enumerate(opts['parts'] or []):   # mane / tail / beard: long hair grown on the dark mesh lump it replaces, hanging
    al_ = (P @ F); al_ = (al_ - al_.min()) / max(np.ptp(al_), 1e-6)
    m_ = (al_ >= pt['al'][0]) & (al_ <= pt['al'][1]) & (zf >= pt['z'][0]) & (zf <= pt['z'][1])
    if pt.get('crest'):   # roots along the top of the zone (neck crest): within crest m of each slice's highest point, near the midline
      b_ = np.floor(al_ * 200).astype(int); top = np.full(201, -1e9); np.maximum.at(top, b_[m_], P[m_, 2])
      side = np.abs(P @ np.cross(F, [0, 0, 1.0]) - np.median(P[m_] @ np.cross(F, [0, 0, 1.0])))
      m_ &= (P[:, 2] > top[b_] - pt['crest']) & (side < pt.get('half_w', 0.04))
    else: m_ &= raw_l < pt.get('dark', 0.12)
    r_ = np.random.default_rng(opts['seed'] + 101 + pi); m_ &= r_.random(len(P)) < pt.get('share', 0.5)
    po = dict(opts); po.update(pt); po['seed'] = opts['seed'] + 101 + pi
    Pp, Np = P[m_], N[m_]
    d_ = np.array([0, 0, -float(pt.get('down', 0.0 if pt.get('crest') else 1.0))]) + F * pt.get('back', 0.3) * -1; d_ = np.tile(d_, (len(Pp), 1)); d_ -= Np * (d_ * Np).sum(1)[:, None]
    d_ /= np.linalg.norm(d_, axis=1)[:, None] + 1e-9
    Lp = pt['len_m'] * (1 + 0.35 * (r_.random(len(Pp)) * 2 - 1))
    if pt.get('taper_al'):   # mane shortens toward the withers end instead of stopping dead
      a0_, a1_ = pt['taper_al']; Lp *= np.clip(0.25 + 0.75 * (al_[m_] - a0_) / max(a1_ - a0_, 1e-6), 0.25, 1.0)
    cp = col[m_] * pt.get('col_mul', 1.0)
    if pt.get('colour') == 'dark_median':   # one hair colour for the whole mane: the median of the mesh mane's own dark texels
      zone = (al_ >= pt['al'][0]) & (al_ <= pt['al'][1]) & (raw_l < pt.get('dark', 0.12))
      mc = np.median(col[zone], 0) if zone.any() else np.median(cp, 0)
      cp = np.tile(mc * pt.get('col_mul', 1.0), (len(Pp), 1))
    obp = grow(Pp, d_, Np, Lp, cp, po, name='fur_part_%d' % pi)
    obp.parent = o; obp.matrix_parent_inverse = o.matrix_world.inverted()
    print('FUR part', pi, len(Pp), 'len', pt['len_m'])
  _del = [pt for pt in (opts['parts'] or []) if pt.get('delete')]
  if _del:   # remove the mesh lump the part's hair replaces (image-to-3D manes are solid ribbons): dark faces in the part's zone
    me = o.data; img = _albedo_image(o); uvl = me.uv_layers.active
    W, H = img.size; px = np.zeros(W * H * img.channels, dtype=np.float32); img.pixels.foreach_get(px); px = px.reshape(H, W, img.channels)
    uv = np.zeros(len(me.loops) * 2); uvl.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    lum = px[(np.mod(uv[:, 1], 1) * (H - 1)).astype(int), (np.mod(uv[:, 0], 1) * (W - 1)).astype(int), :3].mean(1)
    mw = np.array(o.matrix_world); bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    fc = np.array([f.calc_center_median()[:] for f in bm.faces]) @ mw[:3, :3].T + mw[:3, 3]
    fl = np.array([np.mean([lum[l.index] for l in f.loops]) for f in bm.faces])
    afc = (fc @ F); afc = (afc - (P @ F).min()) / max(np.ptp(P @ F), 1e-6); zfc = (fc[:, 2] - lo[2]) / max(hi[2] - lo[2], 1e-6)
    kill = np.zeros(len(fc), bool)
    for pt in _del: kill |= (afc >= pt['al'][0]) & (afc <= pt['al'][1]) & (zfc >= pt.get('del_z', pt['z'])[0]) & (zfc <= pt.get('del_z', pt['z'])[1]) & (fl < pt.get('dark', 0.12))
    bmesh.ops.delete(bm, geom=[f for f, k in zip(bm.faces, kill) if k], context='FACES_ONLY'); bm.to_mesh(me); bm.free()
    print('FUR deleted mesh faces', int(kill.sum()))
  P, N, col = P[keep], N[keep], col[keep]; n = len(P)
  layers = opts['layers'] or [{}]
  for li, lay in enumerate(layers):   # e.g. dense short undercoat + sparse long guard hairs, each its own density/length/radius
    lo_ = dict(opts); lo_.update(lay); lo_['len_m'] = opts['len_m'] * lay.get('len_m', 1.0); lo_['seed'] = opts['seed'] + 11 * li
    r_ = np.random.default_rng(lo_['seed']); share = min(1.0, lo_['density_cm2'] / opts['density_cm2'])
    pick = r_.random(n) < share
    d, L = groom(P[pick], N[pick], lo_, r_)
    ob = grow(P[pick], d, N[pick], L, col[pick] * lo_.get('col_mul', 1.0), lo_, name='fur_%d' % li)
    ob.parent = o; ob.matrix_parent_inverse = o.matrix_world.inverted()   # turns with the subject (prop_shot SIDE_ON)
    print('FUR layer', li, int(pick.sum()), 'len', round(float(np.median(L)), 4))
  for ms in o.material_slots:   # skin under the fur = dense undercoat: darker
    m = ms.material
    if not m or not m.use_nodes: continue
    for nd in m.node_tree.nodes:
      if nd.type == 'BSDF_PRINCIPLED':
        bc = nd.inputs['Base Color']
        if 'fur_skin' in o.data.color_attributes:
          an = m.node_tree.nodes.new('ShaderNodeAttribute'); an.attribute_name = 'fur_skin'
          for l_ in list(bc.links): m.node_tree.links.remove(l_)
          m.node_tree.links.new(an.outputs['Color'], bc)
        if bc.links:
          mx = m.node_tree.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
          src = bc.links[0].from_socket; m.node_tree.links.new(src, mx.inputs[6]); mx.inputs[7].default_value = (opts['skin_dark'],) * 3 + (1,)
          m.node_tree.links.new(mx.outputs[2], bc)
  print('FUR strands', n, 'len_m', round(float(np.median(L)), 4))
  return ob

if 'obs' in globals() and os.environ.get('PS_HOOK', '').endswith('fur.py'):   # prop_shot PS_HOOK: fur on every subject mesh
  _o = json.loads(os.environ.get('FUR', '{}'))
  _sc = bpy.context.scene   # the denoiser smears single fibres into felt: render fur with more samples and no denoising
  _sc.cycles.samples = int(_o.pop('samples', 256)); _sc.cycles.use_denoising = bool(_o.pop('denoise', False))
  for _m in [x for x in obs if x.type == 'MESH']: fur_on(_m, **_o)
