"""Boolean cut whose new walls get real UVs (works thread 13 Dec, ecc5176c; lifted to common for every pipeline).

A bpy BOOLEAN modifier gives the cut walls the CUTTER's UVs, matched by UV layer NAME. A cutter with no UVs, or a
layer named differently from the part's, leaves the walls with collapsed UVs (one texel): a flat smear, and glb_audit
'uvcollapse' / 'uvstretch' fail (pump drill bar 20 %, drill sockets, notches, castings).

  exec(open(COMMON + '/cut_uv.py').read())
  cut_uv(part, cutter, op='DIFFERENCE', scale_m=0.25)   # cutter gets box-projected metre UVs under EVERY UV layer
                                                       # name the part has, then the cut is applied; cutter removed
scale_m = metres per UV unit on the walls (match the part's texture density: 0.25 = a 1k scan over 25 cm). Uses no
random numbers (keeps a build's jitter stream unchanged)."""
import bmesh as _cb


def box_uv(o, names, scale_m=0.25):
  """box projection in world metres (dominant normal axis) written into UV layers `names` (created if missing)"""
  mw = o.matrix_world; bm = _cb.new(); bm.from_mesh(o.data)
  lays = [bm.loops.layers.uv.get(n) or bm.loops.layers.uv.new(n) for n in names]
  for f in bm.faces:
    n_ = (mw.to_3x3() @ f.normal); ax = max(range(3), key=lambda k: abs(n_[k]))
    for l in f.loops:
      c = mw @ l.vert.co; uv = (c.x, c.y) if ax == 2 else (c.x, c.z) if ax == 1 else (c.y, c.z)
      for ly in lays: l[ly].uv = (uv[0] / scale_m, uv[1] / scale_m)
  bm.to_mesh(o.data); bm.free()


def cut_uv(o, cutter, op='DIFFERENCE', scale_m=0.25, solver='EXACT', self_=False):
  names = [u.name for u in o.data.uv_layers] if getattr(o.data, 'uv_layers', None) else []
  if names:
    for u in list(cutter.data.uv_layers):
      if u.name not in names: cutter.data.uv_layers.remove(u)
    box_uv(cutter, names, scale_m)
  md = o.modifiers.new('cut', 'BOOLEAN'); md.operation = op; md.object = cutter; md.solver = solver
  if self_: md.use_self = True; md.use_hole_tolerant = True
  bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='cut')
  bpy.data.objects.remove(cutter, do_unlink=True)
