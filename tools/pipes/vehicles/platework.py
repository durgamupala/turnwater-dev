# Plate work pass (21 Dec, factory fix: the era IV loco read as a toy at 8-10 m on a phone: flat boxes, no rivets,
# seams or lining). exec'd by invent/craft.py right after the albedo/normal/rough bakes when the form set PLATEWORK.
# Why not in the shader (bakedetail.paint_wear style): ~100 rivet rows as shader nodes made the CPU bake ~30x slower
# (1k albedo 4.5 min; 4k would take hours), and LOD decimation melts geometry rivets. Here the form's rivet rows, plate
# joints and painted lining are applied in numpy from two cheap EMIT bakes (world position, world normal): rivet heads
# are true-height snap domes turned into the tangent normal map (UVs are metre box projections, so texel steps are
# metric), their rims pick up grime and their crowns a rubbed sheen in the albedo; joints are a sunk dark line; lining
# is a black band with a fine coloured line. No triangles, any vehicle: set PLATEWORK in its form:
#   PLATEWORK = {'rivets': [{'lines': [...], 'r': 0.011, 'h': 0.006, 'rim': (lin rgb), 'rim_k': 0.75, 'crown': (rgb), 'crown_k': 0.3}],
#                'seams': [{'segs': [(p0, p1), ...], 'w': 0.0025, 'col': (rgb), 'k': 0.8}],
#                'lining': [{'rects': [(ax, s, u_ax, u0, u1, z0, z1), ...], 'bands': [(d0, d1, (rgb)), ...]}]}
#   lines: ('row', p0, p1, pitch) rivets p0..p1 evenly at ~pitch; ('ring', c, axis, radius, count)
# Env CRAFT_PLATEWORK=0 skips it (the old build byte for byte).
import numpy as _np
def _pw_emit(kind):
  """bake world Position or Normal of every material through an Emission into a float image (no light: fast)"""
  saved = {}
  im = bpy.data.images.new('pw_' + kind, RES, RES, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
  init = _np.full(RES * RES * 4, -1000.0, _np.float32); im.pixels.foreach_set(init)
  for m in M.values():
    nt_ = m.node_tree; out_ = next(nd for nd in nt_.nodes if nd.type == 'OUTPUT_MATERIAL'); saved[m.name] = [l.from_socket for l in out_.inputs['Surface'].links]
    g = nt_.nodes.new('ShaderNodeNewGeometry'); g.name = 'BAKE_PWG'; em = nt_.nodes.new('ShaderNodeEmission'); em.name = 'BAKE_PWE'
    nt_.links.new(g.outputs['Position' if kind == 'pos' else 'True Normal'], em.inputs[0]); nt_.links.new(em.outputs[0], out_.inputs['Surface'])
    t = nt_.nodes.new('ShaderNodeTexImage'); t.image = im; t.name = 'BAKE'
    uvn = nt_.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'bake'; nt_.links.new(uvn.outputs[0], t.inputs[0]); nt_.nodes.active = t
  s0 = sc.cycles.samples; sc.cycles.samples = 1
  bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.bake(type='EMIT', margin=2)
  sc.cycles.samples = s0
  for m in M.values():
    out_ = next(nd for nd in m.node_tree.nodes if nd.type == 'OUTPUT_MATERIAL')
    for nd in list(m.node_tree.nodes):
      if nd.name.startswith('BAKE') or (nd.type == 'UVMAP' and nd.uv_map == 'bake'): m.node_tree.nodes.remove(nd)
    for so_ in saved[m.name]: m.node_tree.links.new(so_, out_.inputs['Surface'])
  px = _np.empty(RES * RES * 4, _np.float32); im.pixels.foreach_get(px); bpy.data.images.remove(im)
  return px.reshape(-1, 4)[:, :3]

def _pw_frame(axis):
  ax = _np.array(axis, float); ax /= _np.linalg.norm(ax); a_ = _np.cross(ax, (0, 0, 1))
  if _np.linalg.norm(a_) < 1e-4: a_ = _np.cross(ax, (0, 1, 0))
  a_ /= _np.linalg.norm(a_); return ax, a_, _np.cross(ax, a_)

def _pw_points(ln):
  if ln[0] == 'row':
    p0, p1 = _np.array(ln[1], float), _np.array(ln[2], float); k = max(1, int(round(_np.linalg.norm(p1 - p0) / ln[3])))
    return p0[None, :] + (p1 - p0)[None, :] * (_np.arange(k + 1) / k)[:, None]
  c = _np.array(ln[1], float); ax, e1, e2 = _pw_frame(ln[2]); a = 2 * _np.pi * _np.arange(ln[4]) / ln[4]
  return c[None, :] + ln[3] * (_np.cos(a)[:, None] * e1[None, :] + _np.sin(a)[:, None] * e2[None, :])

def _pw_sm(x, a, b):   # smoothstep from a to b (a > b reverses)
  t = _np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def _pw_srgb2lin(c): return _np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def _pw_lin2srgb(c): return _np.where(c <= 0.0031308, c * 12.92, 1.055 * _np.power(_np.clip(c, 0, 1), 1 / 2.4) - 0.055)

class _PwQ:
  """what a zone's fac(Q) reads, per texel of the zone's materials: world x y z, true normal nx ny nz, noise, smoothstep"""
  def __init__(s, P, N): s.x, s.y, s.z = P[:, 0], P[:, 1], P[:, 2]; s.nx, s.ny, s.nz = N[:, 0], N[:, 1], N[:, 2]; s.P = P
  def sm(s, x, a, b): return _pw_sm(x, a, b)
  def noise(s, scale, lo=0.0, hi=1.0, stretch=(1.0, 1.0, 1.0), seed=0, octaves=3):
    """fbm value noise in world space (0..1, ~0.5 mean), smoothstepped lo..hi; stretch scales each axis (runs: small z)"""
    q = s.P * (_np.array(stretch, _np.float32) * scale)[None, :] + seed * 17.31; tot = _np.zeros(len(q), _np.float32); amp, norm = 1.0, 0.0
    for o_ in range(octaves):
      i0 = _np.floor(q).astype(_np.int64); f = (q - i0).astype(_np.float32); f = f * f * (3 - 2 * f); v = _np.zeros(len(q), _np.float32)
      for dx in (0, 1):
        for dy in (0, 1):
          for dz in (0, 1):
            hh = ((i0[:, 0] + dx) * 73856093) ^ ((i0[:, 1] + dy) * 19349663) ^ ((i0[:, 2] + dz) * 83492791) ^ (o_ * 2654435761 + seed * 97)
            hh = ((hh ^ (hh >> 13)) * 1274126177) & 0xFFFFFF; r_ = hh.astype(_np.float32) / float(0xFFFFFF)
            w_ = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2]); v += w_ * r_
      tot += amp * v; norm += amp; amp *= 0.5; q = q * 2.03
    return _pw_sm(tot / norm, lo, hi)

def _pw_matid():
  """material index per texel (an EMIT bake of each material's own flat code): zones apply to their materials only"""
  saved = {}; names = [m.name for m in M.values()]
  im = bpy.data.images.new('pw_mat', RES, RES, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(_np.full(RES * RES * 4, -1.0, _np.float32))
  for k, m in enumerate(M.values()):
    nt_ = m.node_tree; out_ = next(nd for nd in nt_.nodes if nd.type == 'OUTPUT_MATERIAL'); saved[m.name] = [l.from_socket for l in out_.inputs['Surface'].links]
    em = nt_.nodes.new('ShaderNodeEmission'); em.name = 'BAKE_PWM'; em.inputs[0].default_value = (float(k), 0, 0, 1); nt_.links.new(em.outputs[0], out_.inputs['Surface'])
    t = nt_.nodes.new('ShaderNodeTexImage'); t.image = im; t.name = 'BAKE'; t.interpolation = 'Closest'
    uvn = nt_.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'bake'; nt_.links.new(uvn.outputs[0], t.inputs[0]); nt_.nodes.active = t
  s0 = sc.cycles.samples; sc.cycles.samples = 1
  bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.bake(type='EMIT', margin=2)
  sc.cycles.samples = s0
  for m in M.values():
    out_ = next(nd for nd in m.node_tree.nodes if nd.type == 'OUTPUT_MATERIAL')
    for nd in list(m.node_tree.nodes):
      if nd.name.startswith('BAKE') or (nd.type == 'UVMAP' and nd.uv_map == 'bake'): m.node_tree.nodes.remove(nd)
    for so_ in saved[m.name]: m.node_tree.links.new(so_, out_.inputs['Surface'])
  px = _np.empty(RES * RES * 4, _np.float32); im.pixels.foreach_get(px); bpy.data.images.remove(im)
  return _np.rint(px.reshape(-1, 4)[:, 0]).astype(_np.int32), names

def platework(PW):
  import time as _t; t0 = _t.time()
  P = _pw_emit('pos'); Nw = _pw_emit('nrm'); used = P[:, 0] > -999
  ui = _np.nonzero(used)[0]; Pu = P[ui]; Nu = Nw[ui]; n = len(ui)
  order = _np.argsort(Pu[:, 0]); xs = Pu[order, 0]
  def near(lo, hi):   # indices (into ui) of texels inside the box lo..hi
    a, b = _np.searchsorted(xs, lo[0]), _np.searchsorted(xs, hi[0], 'right'); c = order[a:b]
    q = Pu[c]; k = (q[:, 1] >= lo[1]) & (q[:, 1] <= hi[1]) & (q[:, 2] >= lo[2]) & (q[:, 2] <= hi[2]); return c[k]
  H = _np.zeros(n, _np.float32)
  alb = out_imgs['albedo']; A = _np.empty(RES * RES * 4, _np.float32); alb.pixels.foreach_get(A); A = A.reshape(-1, 4); Al = _pw_srgb2lin(A[ui, :3])
  nriv = 0
  for spec in PW.get('rivets', []):
    r = spec.get('r', 0.011); h = spec.get('h', 0.006); rim = _np.array(spec.get('rim', (0.012, 0.011, 0.01))); rk = spec.get('rim_k', 0.75)
    crown = _np.array(spec.get('crown', (0, 0, 0))); ck = spec.get('crown_k', 0.0)
    for ln in spec['lines']:
      pts = _pw_points(ln); nriv += len(pts); c = near(pts.min(0) - 1.7 * r, pts.max(0) + 1.7 * r)
      if not len(c): continue
      d = _np.full(len(c), 9.0)
      for k0 in range(0, len(pts), 64): d = _np.minimum(d, _np.linalg.norm(Pu[c][:, None, :] - pts[None, k0:k0 + 64, :], axis=-1).min(1))
      x = _np.minimum(d / r, 1.0); H[c] = _np.maximum(H[c], h * _np.sqrt(_np.maximum(1 - x * x, 0)))
      f = rk * _pw_sm(d, 0.75 * r, 1.0 * r) * _pw_sm(d, 1.6 * r, 1.0 * r); Al[c] = Al[c] * (1 - f[:, None]) + rim[None, :] * f[:, None]
      if ck > 0: f = ck * _pw_sm(d, 0.55 * r, 0.15 * r); Al[c] = Al[c] * (1 - f[:, None]) + crown[None, :] * f[:, None]
  for spec in PW.get('seams', []):
    w = spec.get('w', 0.0025); col = _np.array(spec.get('col', (0.012, 0.011, 0.01))); kk = spec.get('k', 0.8)
    for p0, p1 in spec['segs']:
      p0, p1 = _np.array(p0, float), _np.array(p1, float); c = near(_np.minimum(p0, p1) - 3 * w, _np.maximum(p0, p1) + 3 * w)
      if not len(c): continue
      dv = p1 - p0; L_ = _np.linalg.norm(dv); dv /= L_; t = _np.clip((Pu[c] - p0) @ dv, 0, L_); d = _np.linalg.norm(Pu[c] - (p0 + t[:, None] * dv), axis=1)
      H[c] -= 0.0008 * _pw_sm(d, w, 0.3 * w); f = kk * _pw_sm(d, 2.5 * w, 0.5 * w); Al[c] = Al[c] * (1 - f[:, None]) + col[None, :] * f[:, None]
  for spec in PW.get('lining', []):
    for ax, s, uax, u0, u1, z0, z1 in spec['rects']:
      lo = [-1e9] * 3; hi = [1e9] * 3; lo[ax], hi[ax] = s - 0.015, s + 0.015; lo[uax], hi[uax] = u0, u1; lo[2], hi[2] = z0, z1
      c = near(lo, hi); c = c[Nu[c, ax] * (1 if s > 0 else -1) > 0.8]
      if not len(c): continue
      q = Pu[c]; dd = _np.minimum(_np.minimum(q[:, uax] - u0, u1 - q[:, uax]), _np.minimum(q[:, 2] - z0, z1 - q[:, 2]))
      for d0, d1, col in spec['bands']:
        f = _pw_sm(dd, d0 - 0.002, d0 + 0.001) * _pw_sm(dd, d1 + 0.002, d1 - 0.001); Al[c] = Al[c] * (1 - f[:, None]) + _np.array(col)[None, :] * f[:, None]
  nz_ = 0
  if PW.get('zones'):   # wear zones (soot, rain runs, oil, rust, tarnish ...): fac(Q) per texel of the zone's materials
    mid, names = _pw_matid(); mid = mid[ui]; rg = out_imgs['rough']; Rg = _np.empty(RES * RES * 4, _np.float32); rg.pixels.foreach_get(Rg); Rg = Rg.reshape(-1, 4); Ru = Rg[ui, 0].copy()
    for z_ in PW['zones']:
      ids = [k for k, nm_ in enumerate(names) if nm_ in z_['mats']]; c = _np.nonzero(_np.isin(mid, ids))[0]
      if not len(c): continue
      f = _np.clip(z_['fac'](_PwQ(Pu[c], Nu[c])), 0, 1) * z_.get('k', 1.0); col = _np.array(z_['col'], _np.float32)
      if z_.get('mul'): Al[c] = Al[c] * (1 - f[:, None] * (1 - col[None, :]))   # darken / tint multiply (mottle)
      else: Al[c] = Al[c] * (1 - f[:, None]) + col[None, :] * f[:, None]
      if z_.get('rough') is not None: Ru[c] = Ru[c] * (1 - f) + z_['rough'] * f
      if z_.get('bump'): H[c] += z_['bump'] * f
      nz_ += 1
    for k_ in range(3): Rg[ui, k_] = Ru
    rg.pixels.foreach_set(Rg.ravel()); rg.update()
  A[ui, :3] = _pw_lin2srgb(Al); alb.pixels.foreach_set(A.ravel()); alb.update()
  # height -> tangent normal: UVs are metre box projections, so one texel step is ~constant metres along U and V
  Hi = _np.zeros(RES * RES, _np.float32); Hi[ui] = H; Hi = Hi.reshape(RES, RES); Pi = P.reshape(RES, RES, 3); Ui = used.reshape(RES, RES)
  def grad(axis):
    dH = _np.zeros_like(Hi); dp = _np.zeros_like(Hi)
    if axis == 1: dH[:, 1:-1] = (Hi[:, 2:] - Hi[:, :-2]) / 2; dp[:, 1:-1] = _np.linalg.norm(Pi[:, 2:] - Pi[:, :-2], axis=-1) / 2; ok = _np.zeros_like(Ui); ok[:, 1:-1] = Ui[:, 2:] & Ui[:, :-2] & Ui[:, 1:-1]
    else: dH[1:-1] = (Hi[2:] - Hi[:-2]) / 2; dp[1:-1] = _np.linalg.norm(Pi[2:] - Pi[:-2], axis=-1) / 2; ok = _np.zeros_like(Ui); ok[1:-1] = Ui[2:] & Ui[:-2] & Ui[1:-1]
    med = float(_np.median(dp[ok])) if ok.any() else 1.0; ok &= (dp < 3 * med) & (dp > 0.2 * med)   # island edges: no slope
    return _np.where(ok, dH / _np.maximum(dp, 1e-6), 0.0), med
  gu, mu = grad(1); gv, mv = grad(0)
  gu, gv = _np.clip(gu, -1.5, 1.5), _np.clip(gv, -1.5, 1.5)
  nm = out_imgs['normal']; Nn = _np.empty(RES * RES * 4, _np.float32); nm.pixels.foreach_get(Nn); Nn = Nn.reshape(RES, RES, 4)
  n0 = Nn[..., :3] * 2 - 1; nx = n0[..., 0] - gu * n0[..., 2]; ny = n0[..., 1] - gv * n0[..., 2]; nz = n0[..., 2]
  ln_ = _np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8; sel = Ui & ((gu != 0) | (gv != 0))
  for k_, v_ in enumerate((nx, ny, nz)): Nn[..., k_] = _np.where(sel, (v_ / ln_) * 0.5 + 0.5, Nn[..., k_])
  nm.pixels.foreach_set(Nn.ravel()); nm.update()
  print('CRAFT_PLATEWORK zones %d rivets %d seams %d lining %d texel %.2f mm relief texels %.1f%% %.0f s' % (nz_, nriv, sum(len(s_['segs']) for s_ in PW.get('seams', [])), sum(len(s_['rects']) for s_ in PW.get('lining', [])),
        1000 * mu, 100 * float((H != 0).mean()), _t.time() - t0), flush=True)

if globals().get('PLATEWORK') and os.environ.get('CRAFT_PLATEWORK', '1') != '0': platework(PLATEWORK)
