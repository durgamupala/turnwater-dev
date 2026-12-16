# Invention assemblies (owner 11 Dec 12:55: every invention becomes a full physical design down to pins, nuts and
# bolts, with a theory page; inventions are NOT compared with real-world objects, because that would limit them to what
# we already know). Run inside invent/craft.py through vehicles/forms.py (form "assembly"): it has bar/finish/panel/
# tube/ring/_mat/feat/USE/parts/F.
#
# Spec (fit.assembly), all metres, z up, ground z = 0:
#   parts:  [{id, shape, material, ...shape args}]
#     rod    p0 p1 r            plank/block/plate  c size [x,y,z] yaw pitch      disc  c r t axis
#     ring   c R r axis         tube  p0 p1 r wall      cord  pts r      cone  p0 p1 r      sheet  c size yaw pitch
#     bowl   c r depth wall  (c = centre of the open top, or of the base with assembly.bowl_c = 'base')
#   joints: [{id, a, b, kind, at, axis, d, material, moves?: {range_deg: [lo, hi]}}]
#     kind: bolt (head + shank + washer + hex nut), pin (head + shank + cotter), axle (pin through, free to turn),
#           peg (wooden dowel, ends proud), rivet (domed both ends), lashing (wraps of cord round the joint),
#           hinge (two leaves + knuckle pin), weld (bead), glue (thin fillet; no fastener part)
#   function: {kind, load_kg, ...}   theory: {principle, how, numbers}   (read by theory.py)
# Writes the assembly record (parts, joints, fasteners, checks) next to the glb: <out>.assembly.json
import json as _json
from mathutils.bvhtree import BVHTree as _BVH
A = F['assembly']
MATS = {   # engine material -> scanned look (Poly Haven scans via _mat) + density for the bill of materials
  'oak': ('oak', 750), 'pine': ('pine', 500), 'ash': ('oak', 680), 'wood': ('oak', 650), 'bamboo': ('pine', 600),
  'hide': (('brown_leather', (0.44, 0.32, 0.19), 0.5, 0.0), 900), 'leather': (('brown_leather', (0.3, 0.18, 0.1), 0.5, 0.0), 900),
  'sinew': (('brown_leather', (0.55, 0.45, 0.32), 0.4, 0.0), 1100),   # rawhide is pale tan; the craft 'hide' (tanned scan x0.62) baked near-black
  'grass_cord': (('brown_leather', (0.42, 0.34, 0.18), 0.5, 0.0), 300), 'cord': (('brown_leather', (0.36, 0.28, 0.16), 0.5, 0.0), 400),
  'flint': (('rock_face', (0.12, 0.11, 0.1), 0.6, 0.0), 2600), 'obsidian': (('rock_face', (0.02, 0.02, 0.025), 0.4, 0.0), 2400),
  'granite': (('rock_face', (0.3, 0.29, 0.27), 0.8, 0.0), 2700), 'limestone': (('rock_face', (0.5, 0.47, 0.4), 0.7, 0.0), 2500),
  'clay': (('brown_mud_02', (0.26, 0.16, 0.1), 0.6, 0.0), 1900), 'bone': (('rough_wood', (0.62, 0.57, 0.47), 0.3, 0.0), 1900),
  'copper': (('metal_plate', (0.55, 0.3, 0.17), 0.5, 1.0), 8960), 'bronze': (('metal_plate', (0.42, 0.3, 0.15), 0.5, 1.0), 8800),
  'iron': (('metal_plate', (0.16, 0.15, 0.14), 0.6, 1.0), 7870), 'steel': (('metal_plate', (0.4, 0.39, 0.37), 0.3, 1.0), 7850),
  'resin': (('brown_leather', (0.25, 0.12, 0.03), 0.3, 0.0), 1100), 'glass': (('metal_plate', (0.05, 0.06, 0.06), 0.0, 0.0), 2500),
  # engine v2 stuff (World Clock open invention): each mapped to the closest real scan, tinted to the stuff's own colour
  'grass': (('thatch_roof_angled', (0.4, 0.33, 0.17), 0.6, 0.0), 200), 'reed': (('thatch_roof_angled', (0.45, 0.38, 0.22), 0.6, 0.0), 250),
  'bast_fibre': (('brown_leather', (0.38, 0.3, 0.18), 0.5, 0.0), 400), 'bark': ('pine_log', 600),
  'honey': (('brown_leather', (0.45, 0.22, 0.03), 0.1, 0.0), 1400), 'animal_fat': (('brown_leather', (0.7, 0.62, 0.45), 0.2, 0.0), 900),
  'beeswax': ('wax', 960), 'tallow': (('brown_leather', (0.68, 0.6, 0.42), 0.2, 0.0), 900), 'soap': (('brown_leather', (0.6, 0.55, 0.4), 0.2, 0.0), 1050),
  'salt': (('rock_face', (0.75, 0.73, 0.7), 0.3, 0.0), 2160), 'rock_salt': (('rock_face', (0.62, 0.55, 0.5), 0.5, 0.0), 2160),
  'sand': (('coast_sand_01', (0.55, 0.47, 0.33), 0.6, 0.0), 1600), 'shell': (('rock_face', (0.7, 0.66, 0.58), 0.4, 0.0), 2700),
  'pyrite': (('metal_plate', (0.45, 0.38, 0.2), 0.5, 1.0), 5000), 'lodestone': (('rock_face', (0.08, 0.08, 0.08), 0.5, 0.0), 5100),
  'malachite': (('rock_face', (0.06, 0.3, 0.16), 0.6, 0.0), 3900), 'cassiterite': (('rock_face', (0.12, 0.09, 0.07), 0.5, 0.0), 6900),
  'hematite': (('rock_face', (0.18, 0.08, 0.06), 0.5, 0.0), 5200), 'ochre': (('brown_mud_02', (0.5, 0.25, 0.08), 0.6, 0.0), 2000),
  'charcoal': (('rough_wood', (0.03, 0.03, 0.03), 0.4, 0.0), 300), 'fired_clay': (('brown_mud_02', (0.45, 0.19, 0.1), 0.5, 0.0), 1900),
  'stoneware': (('rock_face', (0.42, 0.36, 0.3), 0.4, 0.0), 2300), 'quicklime': (('rock_face', (0.8, 0.79, 0.75), 0.2, 0.0), 3300),
  'lime_mortar': (('rock_face', (0.7, 0.68, 0.62), 0.3, 0.0), 1800), 'tin': (('metal_plate', (0.55, 0.55, 0.53), 0.3, 1.0), 7300),
  'lye': (('metal_plate', (0.3, 0.3, 0.28), 0.0, 0.0), 1100), 'plant_ash': (('brown_mud_02', (0.38, 0.36, 0.33), 0.4, 0.0), 500),
  'seawater': (('metal_plate', (0.03, 0.06, 0.07), 0.0, 0.0), 1025),
}
# a spec may add its own materials (space/rocket.py: aluminium-lithium, ablative shield, foil...):
#   fit.assembly.materials = {name: [scan, [r, g, b] linear target, contrast, metal, density]}
#   optional 6th item {"smooth": true, "rough": 0.5, "metal": 0.0}: painted / coated / glazed surfaces carry no scan
#   relief and their own roughness (13 Dec: white paint on the metal_plate scan read as quilted plaster on every craft)
MOPT = {}
for _k, _m in (A.get('materials') or {}).items():
  MATS[_k] = ((_m[0], tuple(_m[1]), _m[2], _m[3]), _m[4])
  if len(_m) > 5 and isinstance(_m[5], dict): MOPT[_k] = _m[5]
def amat(name):
  m = MATS.get(name, MATS['wood'])[0]
  if isinstance(m, str): return m
  o_ = MOPT.get(name, {}); mt_ = o_.get('metal', m[3])
  if 'asm_' + name not in M: _mat('asm_' + name, None, m[0], o_.get('scale', 3.0), metal=mt_, target=m[1], contrast=m[2], rough=o_.get('rough', 0.45 if mt_ else None), smooth=bool(o_.get('smooth', False)), spec=o_.get('spec'))
  return 'asm_' + name
def dens(name): return (A.get('densities') or {}).get(name) or MATS.get(name, MATS['wood'])[1]   # the engine's own densities win (from_world.py)
def v(x): return V3(tuple(x))
def _new(): bpy.context.view_layer.update(); return bpy.context.object
REV_UV = os.environ.get('ASM_REV_UV', '1') == '1'   # 0: the old metre box projection (log_uv) on every part
def rev_uv(o, p0, p1, r=None, off=None):
  """revolved UVs in metres, made at build time (duet b2, 15 Dec). The box projection (log_uv) on a tube or cone lying
  round a horizontal axis jumps plane every quarter turn: the scan's grain flips at each jump, faces near 45 deg stretch,
  and thin slivers collapsed (craft._uv_repair patched them afterwards). Here the side is unrolled round the part's own
  axis p0 -> p1: a cylinder as u = angle x radius, v = along the axis (grain along the part, as craft.grain_uv 'bar'); a
  cone (r = base radius at p0, tip at p1) as its exact flat sector, the grain running base to tip; end faces planar in the
  part's frame. A face the unrolled map would still squeeze or swell (< 0.5x or > 2x its true area: boolean rims,
  slivers) keeps the metre box projection. Same two random offsets as log_uv, so a build's random stream is unchanged;
  off = the offsets of an earlier call (re-run after a boolean cut: the bore and end rings get the same map; the
  cutter's own box UVs at 0.5 m gave a tube's bore 4x the atlas area per square metre and a scan tiled twice as fine)."""
  if off is None: off = (rnd.random(), rnd.random())
  o['uv_off'] = list(off); ou, ov = off
  me = o.data; uvl = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(); uvl.name = 'src'
  mw = o.matrix_world; m3 = mw.to_3x3(); ax = p1 - p0; L = ax.length
  if L < 1e-9: return log_uv(o)
  ax = ax / L; e1 = ax.orthogonal().normalized(); e2 = ax.cross(e1)
  k_ = (r / math.hypot(r, L)) if r else 0.0   # a cone's sector: unrolled angle = angle round the axis x r / slant
  W = [mw @ x.co for x in me.vertices]
  def box(q):
    nn = m3 @ q.normal; a_ = max(range(3), key=lambda i: abs(nn[i])); out = []
    for li in q.loop_indices:
      co = W[me.loops[li].vertex_index]; out.append((ou + (co.y if a_ != 1 else co.z), ov + co.x) if a_ != 0 else (ou + co.y, ov + co.z))
    return out
  for q in me.polygons:
    nn = (m3 @ q.normal).normalized(); vs = [W[me.loops[li].vertex_index] for li in q.loop_indices]
    if abs(nn.dot(ax)) > 0.9:   # an end face: flat, laid out in the part's own frame
      uv = [(ou + (c - p0).dot(e1), ov + (c - p0).dot(e2)) for c in vs]
    else:
      ph = []
      for c in vs:
        d_ = c - p0; a_ = math.atan2(d_.dot(e2), d_.dot(e1))
        if ph:   # keep the face whole across the seam
          while a_ - ph[0] > math.pi: a_ -= 2 * math.pi
          while a_ - ph[0] < -math.pi: a_ += 2 * math.pi
        ph.append(a_)
      if k_:
        uv = []
        for c, a_ in zip(vs, ph): s_ = (c - p1).length; uv.append((ou + s_ * math.sin(a_ * k_), ov - s_ * math.cos(a_ * k_)))
      else:
        uv = [(ou + a_ * (c - p0 - ax * (c - p0).dot(ax)).length, ov + (c - p0).dot(ax)) for c, a_ in zip(vs, ph)]
    a3 = 0.5 * sum(((vs[i] - vs[0]).cross(vs[i + 1] - vs[0]) for i in range(1, len(vs) - 1)), V3((0, 0, 0))).length; au = 0.0
    for i in range(1, len(uv) - 1): au += 0.5 * abs((uv[i][0] - uv[0][0]) * (uv[i + 1][1] - uv[0][1]) - (uv[i + 1][0] - uv[0][0]) * (uv[i][1] - uv[0][1]))
    if a3 > 1e-12 and not (0.5 < au / a3 < 2.0): uv = box(q)
    for li, t_ in zip(q.loop_indices, uv): uvl.data[li].uv = t_
def cyl(p0, p1, r, mat, sides=16):
  d = p1 - p0; bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=r, depth=d.length, location=(p0 + p1) / 2)
  o = _new(); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); bpy.ops.object.transform_apply(rotation=True)
  rev_uv(o, p0, p1) if REV_UV else log_uv(o); return finish(o, mat)
def cone(p0, p1, r, mat, sides=16):
  d = p1 - p0; bpy.ops.mesh.primitive_cone_add(vertices=sides, radius1=r, radius2=0.0005, depth=d.length, location=(p0 + p1) / 2)
  o = _new(); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); bpy.ops.object.transform_apply(rotation=True)
  rev_uv(o, p0, p1, r=r) if REV_UV else log_uv(o); return finish(o, mat)
def recut_uv(o, p0, p1):   # after a boolean bore: the bore and the end rings take the part's own revolved map
  if REV_UV and o.get('uv_off'): rev_uv(o, p0, p1, off=tuple(o['uv_off']))
def hexnut(c, axis, d, h, mat):   # six-sided head or nut, a flat across of about 1.6 d
  return cyl(c - axis * h / 2, c + axis * h / 2, d * 0.92, mat, sides=6)

# first-placement fixes (the engine stacks parts on z; the build check may re-place them, engine thread 11 Dec):
#  - loose contents (a lump named in no joint) go onto the floor of a bowl they fit in
#  - a cord lashed to a part is itself the lashing: it is wound as a tight helix round that part
# bowl 'c': the engine (World Clock v2, from_world.py sets bowl_c 'base') gives the centre of the base; older specs
# (space/rocket.py) give the centre of the open top. Everything below works on the base.
if A.get('bowl_c', 'top') == 'top':
  for q in A['parts']:
    if q['shape'] == 'bowl': q['c'] = [q['c'][0], q['c'][1], q['c'][2] - q['depth']]
spec_p = {q['id']: q for q in A['parts']}; jointed = {x for j in A['joints'] for x in (j['a'], j['b'])}; contents_of = {}
bowls = [q for q in A['parts'] if q['shape'] == 'bowl']
for q in A['parts']:
  if q['shape'] == 'block' and q['id'] not in jointed:
    for b_ in bowls:
      inner = b_['r'] - b_.get('wall', 0.01)
      if max(q['size'][0], q['size'][1]) * 0.71 < inner and q['size'][2] < b_['depth']:
        # the floor's inner face is at the base c (the wall grows outward)
        fl_ = b_.get('wall', 0.01) if A.get('bowl_c') == 'base' else 0.0
        q['c'] = [b_['c'][0], b_['c'][1], b_['c'][2] + fl_ + q['size'][2] / 2 - 0.0005]; contents_of[q['id']] = b_['id']; break
# a loose fibre named in no joint is a binding: it is wound round the part listed before it
for i_, q in enumerate(A['parts']):
  if q['shape'] == 'cord' and q.get('flexible') and q['id'] not in jointed:
    host = next((h for h in reversed(A['parts'][:i_]) if h['shape'] != 'cord'), None) or next((h for h in A['parts'] if h['shape'] != 'cord'), None)
    if host is not None:
      A['joints'].append({'id': 'J%d' % (len(A['joints']) + 1), 'a': host['id'], 'b': q['id'], 'kind': 'lashing', 'at': [0, 0, 0], 'axis': [0, 0, 1], 'd': 2 * q['r'], 'material': q['material'], 'added_by': 'build check'})
      jointed |= {host['id'], q['id']}
def box_of(q):
  s_ = q['shape']
  if s_ in ('block', 'plank', 'plate', 'sheet'): c = q['c']; h = [x / 2 for x in q['size']]; return [c[k] - h[k] for k in range(3)], [c[k] + h[k] for k in range(3)]
  if s_ == 'bowl': c = q['c']; return [c[0] - q['r'], c[1] - q['r'], c[2]], [c[0] + q['r'], c[1] + q['r'], c[2] + q['depth']]
  if s_ == 'disc':
    ax_ = [abs(x) for x in q.get('axis', (0, 1, 0))]; e_ = [q['t'] / 2 * ax_[k] + q['r'] * (1 - ax_[k]) for k in range(3)]; c = q['c']
    return [c[k] - e_[k] for k in range(3)], [c[k] + e_[k] for k in range(3)]
  if s_ in ('rod', 'tube'): a, b = q['p0'], q['p1']; return [min(a[k], b[k]) - q['r'] for k in range(3)], [max(a[k], b[k]) + q['r'] for k in range(3)]
  return None
# a hide/skin 'head' lashed to a vessel is a drum head: stretched over the mouth with an overhang, the lashing round the
# vessel just under the rim (soha: the engine laid the head on the ground under a granite vessel)
for j in A['joints']:
  if j['kind'] != 'lashing': continue
  pa, pb = spec_p[j['a']], spec_p[j['b']]
  hd, bw = (pa, pb) if pa['shape'] == 'sheet' and 'head' in pa.get('name', '') and pb['shape'] == 'bowl' else (pb, pa) if pb['shape'] == 'sheet' and 'head' in pb.get('name', '') and pa['shape'] == 'bowl' else (None, None)
  if hd is None: continue
  bz = bw['c'][2] + (0.0 if A.get('bowl_c') == 'base' else -bw['depth']); top = bz + bw['depth']; ov = 2 * bw['r'] + 0.06
  hd['size'] = [max(hd['size'][0], ov), max(hd['size'][1], ov), hd['size'][2]]   # the whole hide, overhanging (the engine weighed all of it)
  hd['c'] = [bw['c'][0], bw['c'][1], top + hd['size'][2] / 2 - 0.0003]; hd['bevel'] = 0.05; jointed.add(hd['id'])
  j['at'] = [bw['c'][0], bw['c'][1], top - 0.025]; j['width'] = 0.03; j['drum'] = True
# a cord lashed to two rods is a splice: the second rod is brought down beside the first (overlap 0.3 m) and the cord
# wound round both (a sheer lashing), instead of a cord spanning a gap between two pole ends
for cd in [q for q in A['parts'] if q['shape'] == 'cord' and q.get('flexible')]:
  js = [j for j in A['joints'] if j['kind'] == 'lashing' and cd['id'] in (j['a'], j['b'])]
  rods = [spec_p[j['b'] if j['a'] == cd['id'] else j['a']] for j in js]
  if len(js) == 2 and all(r_['shape'] in ('rod', 'tube') for r_ in rods):
    ra, rb = sorted(rods, key=lambda r_: min(r_['p0'][2], r_['p1'][2])); at_ = V3(ra['p1'] if ra['p1'][2] > ra['p0'][2] else ra['p0'])
    ov = min(0.3, 0.3 * (V3(ra['p1']) - V3(ra['p0'])).length); dx = ra['r'] + rb['r']; bz0 = min(rb['p0'][2], rb['p1'][2]); sh = at_.z - ov - bz0
    rb['p0'] = [rb['p0'][0] + dx, rb['p0'][1], rb['p0'][2] + sh]; rb['p1'] = [rb['p1'][0] + dx, rb['p1'][1], rb['p1'][2] + sh]
    cx = at_.x + dx / 2; z0, z1 = at_.z - ov * 0.85, at_.z - ov * 0.15; n_ = 160; tn = 8; pts_ = []
    for i in range(n_):   # each turn runs tight round the outside of both poles (the hull of the two circles)
      t_ = 2 * math.pi * tn * i / (n_ - 1); u_ = (math.cos(t_), math.sin(t_))
      c_, r_ = max(((at_.x, ra['r']), (at_.x + dx, rb['r'])), key=lambda e: e[0] * u_[0] + e[1])
      rr_ = r_ + cd['r'] * 0.6; pts_.append([c_ + rr_ * u_[0], at_.y + rr_ * u_[1], z0 + (z1 - z0) * i / (n_ - 1)])
    cd['pts'] = pts_
    for j in js: j['self'] = True; j['at'] = [cx, at_.y, (z0 + z1) / 2]
for j in A['joints']:
  if j['kind'] != 'lashing' or j.get('self'): continue
  pa, pb = spec_p[j['a']], spec_p[j['b']]
  cd, X = (pa, pb) if pa['shape'] == 'cord' and pa.get('flexible') else (pb, pa) if pb['shape'] == 'cord' and pb.get('flexible') else (None, None)
  if cd is None or X['shape'] == 'cord' or box_of(X) is None: continue
  if cd.get('wound'):   # a cord lashed to two parts is wound on one (a rod first) and binds the other where they meet
    j['self'] = True; continue
  oth = [jj for jj in A['joints'] if jj is not j and jj['kind'] == 'lashing' and cd['id'] in (jj['a'], jj['b'])]
  if oth and X['shape'] not in ('rod', 'tube'):
    X2 = spec_p[oth[0]['b'] if oth[0]['a'] == cd['id'] else oth[0]['a']]
    if X2['shape'] not in ('rod', 'tube'): continue   # a rope run from one part to a load (drum -> hook): keep its drawn path, it is not a binding
    j['self'] = True; X, j = X2, oth[0]   # this joint is bound by the same cord, wound on the rod
  elif oth:
    X2 = spec_p[oth[0]['b'] if oth[0]['a'] == cd['id'] else oth[0]['a']]
    if X2['shape'] not in ('rod', 'tube', 'cord') and len(cd.get('pts', [])) >= 3: continue   # same, wound end on a rod (kovaru rope on its drum)
  if X['shape'] == 'disc':   # a binding round a wheel's rim (a cord tyre): turns laid across the rim's width
    ax_ = v(X.get('axis', (0, 1, 0))).normalized(); u_ = ax_.orthogonal().normalized(); w_ = ax_.cross(u_); c_ = v(X['c']); rr = X['r'] + cd['r'] * 0.2; tn = 4; n_ = 48 * tn + 1
    cd['pts'] = [list(c_ + ax_ * (X['t'] * 0.8 * (i / (n_ - 1) - 0.5)) + (u_ * math.cos(2 * math.pi * tn * i / (n_ - 1)) + w_ * math.sin(2 * math.pi * tn * i / (n_ - 1))) * rr) for i in range(n_)]
    j['self'] = True; j['at'] = list(c_); cd['wound'] = True; cd['wound_on'] = X['id']; continue
  lo3, hi3 = box_of(X); cx, cy = (lo3[0] + hi3[0]) / 2, (lo3[1] + hi3[1]) / 2
  z0, z1 = lo3[2] + 0.15 * (hi3[2] - lo3[2]), hi3[2] - 0.15 * (hi3[2] - lo3[2])
  if X['shape'] in ('rod', 'tube'): z0, z1 = lo3[2] + X['r'] + cd['r'], hi3[2] - X['r'] - cd['r']   # a pole is bound right at its end, where the other part sits
  zm = min(max(j['at'][2], z0), z1); hz = min((z1 - z0) / 2, 0.1); z0, z1 = max(z0, zm - hz), min(z1, zm + hz)
  tn = max(3, min(8, int((z1 - z0) / max(cd["r"] * 4, 0.004)))); n_ = 24 * tn + 1   # 24 points a turn: fewer cut chords into the part
  if X['shape'] in ('rod', 'tube') and abs((v(X['p1']) - v(X['p0'])).normalized().z) < 0.9:   # a lying or slanted pole: turns round ITS axis, at the joint
    a0, a1 = v(X['p0']), v(X['p1']); L_ = (a1 - a0).length; ax_ = (a1 - a0) / L_; u_ = ax_.orthogonal().normalized(); w_ = ax_.cross(u_)
    tj = min(max((v(j['at']) - a0).dot(ax_), X['r'] + cd['r']), L_ - X['r'] - cd['r']); hw = min(0.1, L_ / 2); t0, t1 = max(0.0, tj - hw), min(L_, tj + hw)
    tn = max(3, min(8, int((t1 - t0) / max(cd['r'] * 4, 0.004)))); n_ = 24 * tn + 1; rr = X['r'] + cd['r'] * 0.2
    cd['pts'] = [list(a0 + ax_ * (t0 + (t1 - t0) * i / (n_ - 1)) + (u_ * math.cos(2 * math.pi * tn * i / (n_ - 1)) + w_ * math.sin(2 * math.pi * tn * i / (n_ - 1))) * rr) for i in range(n_)]
    j['self'] = True; j['at'] = list(a0 + ax_ * tj); cd['wound'] = True; cd['wound_on'] = X['id']; continue
  if X['shape'] in ('bowl', 'rod', 'tube'):   # round: just outside the faceted outer face (a bowl's wall grows outward)
    rr = (hi3[0] - lo3[0]) / 2 + (X.get('wall', 0.01) if X['shape'] == 'bowl' and A.get('bowl_c') != 'base' else 0.0) + cd['r'] * 0.2   # pressed onto the facets: in contact all round
    cd['pts'] = [[cx + rr * math.cos(2 * math.pi * tn * i / (n_ - 1)), cy + rr * math.sin(2 * math.pi * tn * i / (n_ - 1)), z0 + (z1 - z0) * i / (n_ - 1)] for i in range(n_)]
  else:   # square: tight round the four edges, straight along each face (a cord pulled round a box)
    hx, hy = (hi3[0] - lo3[0]) / 2 + cd['r'] * 0.6, (hi3[1] - lo3[1]) / 2 + cd['r'] * 0.6; cn = [(hx, hy), (-hx, hy), (-hx, -hy), (hx, -hy)]; m_ = 4 * tn + 1
    cd['pts'] = [[cx + cn[i % 4][0], cy + cn[i % 4][1], z0 + (z1 - z0) * i / (m_ - 1)] for i in range(m_)]
  j['self'] = True; j['at'] = [cx, cy, zm]; cd['wound'] = True; cd['wound_on'] = X['id']
for j in A['joints']:   # a thin film (paint, ochre, size) glued on is a coating: laid on the top face of what it is glued to
  if j['kind'] != 'glue': continue
  pa, pb = spec_p[j['a']], spec_p[j['b']]
  fm_, X = (pa, pb) if pa['shape'] == 'sheet' and pa['size'][2] < 0.001 else (pb, pa) if pb['shape'] == 'sheet' and pb['size'][2] < 0.001 else (None, None)
  if fm_ is None: continue
  if X['shape'] == 'cord':   # a film on a binding cord: coat what the cord binds
    hj = next((jj for jj in A['joints'] if jj is not j and X['id'] in (jj['a'], jj['b'])), None)
    if hj:
      cid = X['id']; X = spec_p[hj['b'] if hj['a'] == cid else hj['a']]; j['coats_over'] = cid
      if j['a'] == cid: j['a'] = X['id']
      else: j['b'] = X['id']
  if box_of(X) is None: continue
  lo3, hi3 = box_of(X); t_ = max(fm_['size'][2], 0.0004)
  fm_['size'] = [min(fm_['size'][0], (hi3[0] - lo3[0]) * 0.96), min(fm_['size'][1], (hi3[1] - lo3[1]) * 0.96), t_]
  fm_['c'] = [(lo3[0] + hi3[0]) / 2, (lo3[1] + hi3[1]) / 2, hi3[2] + t_ / 2 - 0.0002]; fm_['bevel'] = 0.05; j['at'] = list(fm_['c'])
for j in A['joints']:   # a cord glued to a part is set into it (a wick in wax, a fibre bedded in resin): straight up through its middle
  if j['kind'] != 'glue': continue
  pa, pb = spec_p[j['a']], spec_p[j['b']]
  cd, X = (pa, pb) if pa['shape'] == 'cord' and pa.get('flexible') else (pb, pa) if pb['shape'] == 'cord' and pb.get('flexible') else (None, None)
  if cd is None or X['shape'] == 'cord' or box_of(X) is None or cd.get('wound') or (X['shape'] == 'sheet' and X['size'][2] < 0.001): continue
  lo3, hi3 = box_of(X); cx, cy = (lo3[0] + hi3[0]) / 2, (lo3[1] + hi3[1]) / 2; zb = lo3[2] + 0.1 * (hi3[2] - lo3[2])
  if X['shape'] == 'bowl': zb = lo3[2] + (X.get('wall', 0.01) if A.get('bowl_c') == 'base' else 0.0) - 0.001   # stands on the vessel's floor
  L_ = sum((V3(cd['pts'][i + 1]) - V3(cd['pts'][i])).length for i in range(len(cd['pts']) - 1)); top = hi3[2] + min(0.05, max(0.01, L_ * 0.1))
  cd['pts'] = [[cx, cy, zb], [cx, cy, (zb + hi3[2]) / 2], [cx, cy, hi3[2]], [cx + 0.003, cy, top]]; j['at'] = [cx, cy, hi3[2]]

built = {}; part_rec = []
for p in A['parts']:
  s_ = p['shape']; mt = amat(p['material']); n0 = len(parts)
  if s_ == 'rod': cyl(v(p['p0']), v(p['p1']), p['r'], mt, sides=p.get('sides', 14))
  elif s_ == 'sheet' and 'mesh' in p.get('name', ''):   # a net is cords with open meshes, not a solid sheet (lale: 20 m net, 0.57 kg)
    c0 = v(p['c']); sx, sy, t_ = p['size']; rr = max(t_ / 2, 0.0008); dn = dens(p['material'])
    sp = 2 * sx * sy * math.pi * rr * rr * dn / F['mass_kg'] if len(A['parts']) == 1 else 0.1; sp = min(max(sp, 0.03), 0.3)
    if p.get('true_length_m'): rr = 0.0025; sp = 2 * sx * sy / p['true_length_m']   # the engine's own net: 5 mm cord, its mesh from the cord length
    nx, ny = max(2, int(sx / sp) + 1), max(2, int(sy / sp) + 1)
    for i in range(nx): x_ = -sx / 2 + sx * i / (nx - 1); cyl(c0 + V3((x_, -sy / 2, 0)), c0 + V3((x_, sy / 2, 0)), rr, mt, sides=6)
    for i in range(ny): y_ = -sy / 2 + sy * i / (ny - 1); cyl(c0 + V3((-sx / 2, y_, rr * 0.8)), c0 + V3((sx / 2, y_, rr * 0.8)), rr, mt, sides=6)   # crossing over: knotted where they meet
  elif s_ in ('plank', 'block', 'plate', 'sheet'): panel(v(p['c']), tuple(p['size']), mt, yaw=math.radians(p.get('yaw', 0)), pitch=math.radians(p.get('pitch', 0)), bevel=p.get('bevel', 0.15))
  elif s_ == 'disc':
    ax = v(p.get('axis', (0, 1, 0))).normalized(); c = v(p['c']); o = cyl(c - ax * p['t'] / 2, c + ax * p['t'] / 2, p['r'], mt, sides=p.get('sides', 32))
    if p.get('bore'):   # a wheel cut across a log / pecked / thrown: the bore its axle runs in
      bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=p['bore'] / 2, depth=p['t'] + 0.02, location=c); cu = _new(); cu.rotation_euler = ax.to_track_quat('Z', 'Y').to_euler(); _cut(o, cu)
      recut_uv(o, c - ax * p['t'] / 2, c + ax * p['t'] / 2)
  elif s_ == 'ring':
    o = ring(V3((0, 0, 0)), p['R'], p['r'], mt, seg=48, rseg=10); ax = v(p.get('axis', (0, 1, 0))).normalized()
    o.matrix_world = Matrix.Translation(v(p['c'])) @ V3((0, 1, 0)).rotation_difference(ax).to_matrix().to_4x4()
  elif s_ == 'tube' and p.get('courses'):   # a dry-laid ring wall: real courses of separate blocks, joints broken course to course
    p0, p1 = v(p['p0']), v(p['p1']); nC = int(p['courses']); nB = int(p.get('blocks_per_course', 12)); hC = (p1 - p0).length / nC; rm = p['r'] - p['wall'] / 2
    for ci in range(nC):
      for bi in range(nB):
        a0 = 2 * math.pi * (bi + 0.5 * (ci % 2)) / nB; ln = 2 * math.pi * rm / nB * rnd.uniform(0.86, 0.95)
        panel(p0 + V3((rm * math.cos(a0), rm * math.sin(a0), hC * (ci + 0.5))), (p['wall'] * rnd.uniform(0.85, 1.0), ln, hC * rnd.uniform(0.9, 0.99)), mt, yaw=a0, bevel=0.12)
  elif s_ == 'tube':
    p0, p1 = v(p['p0']), v(p['p1']); o = cyl(p0, p1, p['r'], mt, sides=24)
    if p.get('wall'):
      bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=p['r'] - p['wall'], depth=(p1 - p0).length + 0.02, location=(p0 + p1) / 2); cu = _new(); cu.rotation_euler = (p1 - p0).to_track_quat('Z', 'Y').to_euler(); _cut(o, cu)
      recut_uv(o, p0, p1)
  elif s_ == 'cord' and p['r'] >= 0.004 and not p.get('wound'):
    # a laid rope: three strands twisted round each other (asm4 crops: one smooth tube read as a pale plastic rod).
    # Strands of 0.55 r on a 0.48 r helix, one turn per ~7 r of length; frames carried along the path (no flips)
    P_ = [v(q) for q in p['pts']]; D_ = []
    for i in range(len(P_) - 1):
      a_, b_ = P_[i], P_[i + 1]; n_ = max(1, int((b_ - a_).length / max(p['r'] * 0.8, 0.002)))
      D_ += [a_.lerp(b_, t / n_) for t in range(n_)]
    D_.append(P_[-1]); T0 = (D_[1] - D_[0]).normalized(); N0 = T0.orthogonal().normalized(); L_ = 0.0; FR = []
    for i, q in enumerate(D_):
      T_ = (D_[min(i + 1, len(D_) - 1)] - D_[max(i - 1, 0)]).normalized()
      N0 = (N0 - T_ * N0.dot(T_)).normalized(); FR.append((q, N0, T_.cross(N0), L_))
      if i + 1 < len(D_): L_ += (D_[i + 1] - q).length
    for k_ in range(3):
      pts_ = [q + (n * math.cos(2 * math.pi * (l / (7 * p['r']) + k_ / 3)) + b * math.sin(2 * math.pi * (l / (7 * p['r']) + k_ / 3))) * p['r'] * 0.48 for q, n, b, l in FR]
      tube(pts_, p['r'] * 0.55, mt, taper=0.0, seg=6)
  elif s_ == 'cord': tube([v(q) for q in p['pts']], p['r'], mt, taper=0.0, seg=6)
  elif s_ == 'cone': cone(v(p['p0']), v(p['p1']), p['r'], mt)
  elif s_ == 'lathe':   # a profile [[r, z], ...] turned round the axis p0 -> p1 (nozzle bells, domes, fairings, bells)
    prof = p['profile']; segs = p.get('sides', 48); p0 = v(p.get('p0', (0, 0, 0))); ax = v(p.get('axis', (0, 0, 1))).normalized()
    me = bpy.data.meshes.new(p['id']); vs_ = []; fs_ = []
    for i, (r_, z_) in enumerate(prof):
      for k_ in range(segs):
        a_ = 2 * math.pi * k_ / segs; vs_.append((r_ * math.cos(a_), r_ * math.sin(a_), z_))
    for i in range(len(prof) - 1):
      for k_ in range(segs): fs_.append((i * segs + k_, i * segs + (k_ + 1) % segs, (i + 1) * segs + (k_ + 1) % segs, (i + 1) * segs + k_))
    me.from_pydata(vs_, [], fs_); me.update(); o = bpy.data.objects.new(p['id'], me); bpy.context.collection.objects.link(o)
    o.matrix_world = Matrix.Translation(p0) @ V3((0, 0, 1)).rotation_difference(ax).to_matrix().to_4x4()
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.transform_apply(location=True, rotation=True)
    if p.get('wall'):
      md = o.modifiers.new('wall', 'SOLIDIFY'); md.thickness = p['wall']; md.offset = -1; bpy.ops.object.modifier_apply(modifier='wall')
    for pl in o.data.polygons: pl.use_smooth = True
    log_uv(o); finish(o, mt)
  elif s_ == 'bowl' and A.get('bowl_c') == 'base':   # engine bowls: r and depth are OUTSIDE sizes (r = inner + wall), so the wall grows inward
    w_ = p.get('wall', 0.01); open_vessel(v(p['c']) + V3((0, 0, p['depth'])), (p['r'] - w_, p['r'] - w_, p['depth'] - w_), mt, wall=w_, round_=True)
  elif s_ == 'bowl': open_vessel(v(p['c']) + V3((0, 0, p['depth'])), (p['r'], p['r'], p['depth']), mt, wall=p.get('wall', 0.01), round_=True)   # c = base (converted above)
  else: raise ValueError('unknown part shape %s' % s_)
  built[p['id']] = parts[n0:]
# a bare ring set on an axle (engine v2 gives rim + axle only) cannot carry load to the axle: complete it as a wheel
# with a bored hub and spokes in the ring's own material (added to the ring part, so the BOM carries their mass), and
# move a fixing peg to pass radially through hub and axle
completed = []
for j in A['joints']:
  if j['kind'] not in ('axle', 'pin', 'peg', 'lashing'): continue
  pr_, pa_ = spec_p.get(j['a']), spec_p.get(j['b'])
  if pr_ and pr_['shape'] == 'ring': pr_, pa_ = pa_, pr_
  if pr_ and pr_['shape'] == 'disc': pr_, pa_ = pa_, pr_
  if pr_ and pa_ and pr_['shape'] == 'rod' and pa_['shape'] == 'disc':   # a solid wheel already has its bore: only seat the fixing on it
    a0_, a1_ = v(pr_['p0']), v(pr_['p1']); cc_ = v(pa_['c']); rx_ = v(pa_.get('axis', (0, 1, 0))).normalized()
    through = ((a0_ - cc_).dot(rx_)) * ((a1_ - cc_).dot(rx_)) < 0 and pr_['r'] < 0.5 * pa_['r']
    if not through: continue   # a disc set against a thick rod's end (a drum's flange), not a wheel on an axle: the joint stays as drawn
    c_ = v(pa_['c']); rax = v(pa_.get('axis', (0, 1, 0))).normalized(); w2 = rax.cross(rax.orthogonal().normalized())
    if j['kind'] == 'peg': j['at'] = list(c_ + w2 * (pr_['r'] + 0.01)); j['axis'] = list(w2)   # through the wheel's hub and the axle
    elif j['kind'] == 'lashing' and not j.get('self'): j['at'] = list(c_ + rax * (pa_['t'] / 2 + 0.012)); j['width'] = 0.02
    continue
  if not (pr_ and pa_ and pr_['shape'] == 'rod' and pa_['shape'] == 'ring'): continue
  a0, a1 = v(pr_['p0']), v(pr_['p1']); ra = (a1 - a0).normalized(); c_ = v(pa_['c']); rax = v(pa_.get('axis', (0, 1, 0))).normalized()
  off = (c_ - a0) - ra * (c_ - a0).dot(ra)
  if abs(ra.dot(rax)) < 0.95 or off.length > pa_['R'] * 0.3: continue
  mt = amat(pa_['material']); turns = j['kind'] == 'axle'; bore = pr_['r'] + (0.0015 if turns else 0.0); hr = max(bore * 2.2, bore + 0.02); hl = max(0.06, pa_['r'] * 3)
  n0 = len(parts); hub = cyl(c_ - rax * hl / 2, c_ + rax * hl / 2, hr, mt, sides=24)
  bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=bore, depth=hl + 0.02, location=c_); cu = _new(); cu.rotation_euler = rax.to_track_quat('Z', 'Y').to_euler(); _cut(hub, cu)
  recut_uv(hub, c_ - rax * hl / 2, c_ + rax * hl / 2)
  u_ = rax.orthogonal().normalized(); w2 = rax.cross(u_); ns = 6 if pa_['R'] < 0.5 else 8
  for i in range(ns):
    t_ = 2 * math.pi * i / ns; dr = u_ * math.cos(t_) + w2 * math.sin(t_)
    cyl(c_ + dr * (hr - 0.004), c_ + dr * (pa_['R'] + pa_['r'] * 0.3), max(pa_['r'] * 0.55, 0.008), mt, sides=8)
  built[pa_['id']] = built[pa_['id']] + parts[n0:]; completed.append(pa_['id'])
  if j['kind'] == 'lashing': j['at'] = list(c_ + rax * (hl / 2 + 0.03)); j['width'] = 0.04   # bound tight against the hub's face
  elif not turns: j['at'] = list(c_); j['axis'] = list(w2)   # a peg through hub and axle locks the wheel to its axle
for o in parts: o['asm_part'] = ''
for k_, os_ in built.items():
  for o in os_: o['asm_part'] = k_

def bvh_of(objs):
  bpy.context.view_layer.update(); vs, fs = [], []
  for o in objs:
    mw = o.matrix_world; b0 = len(vs); vs += [mw @ x.co for x in o.data.vertices]; fs += [[b0 + i for i in pl.vertices] for pl in o.data.polygons]
  return _BVH.FromPolygons(vs, fs) if fs else None
def grip(at, ax, objs, reach=0.6):
  """thickness the fastener passes through: farthest surface of the joined parts along +/- axis from the joint point"""
  t_ = bvh_of(objs); lo_, hi_ = 0.0, 0.0
  for sgn in (1, -1):
    o_ = at + ax * sgn * reach; h = t_.ray_cast(o_, -ax * sgn, reach)
    if h[0] is not None:
      d_ = (h[0] - at).dot(ax)
      if sgn > 0: hi_ = max(hi_, d_)
      else: lo_ = min(lo_, d_)
  return lo_, hi_
# settle: the engine stacks parts by number, so a part can hang in the air (a lump under its bowl, a blade above a
# beveled tip). Joined parts move as one rigid group (contents with their bowl); groups drop in order of height onto
# what has already settled or the ground, ending 0.5 mm into it so the contact is real
def _groups(bind=False):   # rigid groups: joined parts (flexible cords ride with their host), contents with their bowl
  ids_ = [q['id'] for q in A['parts']]; grp = {i: {i} for i in ids_}
  flexc = {q['id'] for q in A['parts'] if q['shape'] == 'cord' and q.get('flexible')}
  rigid = [(j['a'], j['b']) for j in A['joints'] if not (j['a'] in flexc or j['b'] in flexc)]
  for cid in flexc:   # a cord rides with the first part it is bound to; what it ties on settles onto that part
    jj = next((j for j in A['joints'] if cid in (j['a'], j['b'])), None)
    if spec_p[cid].get('wound_on'): rigid.append((cid, spec_p[cid]['wound_on']))
    elif jj: rigid.append((cid, jj['b'] if jj['a'] == cid else jj['a']))
    tied = [j['b'] if j['a'] == cid else j['a'] for j in A['joints'] if j['kind'] == 'lashing' and cid in (j['a'], j['b'])]
    if bind: rigid += [(tied[0], t_) for t_ in tied[1:] if t_ not in flexc and tied[0] not in flexc]   # a cord lashing two parts binds them together (a pole lashed onto a mat)
  for a_, b_ in rigid + list(contents_of.items()):
    if grp[a_] is not grp[b_]:
      m_ = grp[a_] | grp[b_]
      for i in m_: grp[i] = m_
  groups = []
  for i in ids_:
    if grp[i] not in groups: groups.append(grp[i])
  return groups
def _settle():
  groups = _groups()
  objs = lambda g: [o for i in g for o in built[i]]
  def zr(os_): bpy.context.view_layer.update(); return min((o.matrix_world @ x.co).z for o in os_ for x in o.data.vertices)
  groups.sort(key=lambda g: zr(objs(g))); done = []; moved = {}
  for g in groups:
    os_ = objs(g); z0_ = zr(os_); drop = z0_ - 0.0
    if done:
      ts_ = bvh_of(done); tg_ = bvh_of(os_)
      for src, tgt, dv in ((os_, ts_, V3((0, 0, -1))), (done, tg_, V3((0, 0, 1)))):
        for o in src:
          mw = o.matrix_world
          for x in list(o.data.vertices)[::max(1, len(o.data.vertices) // 300)]:
            h_ = tgt.ray_cast(mw @ x.co - dv * 0.002, dv, drop + 0.002)
            if h_[0] is not None: drop = min(drop, h_[3] - 0.002)
      # a grid of rays as well: long faces have no vertices mid-span (a block above the middle of an axle)
      xs_ = [(o.matrix_world @ x.co) for o in os_ for x in o.data.vertices]; x0_, x1_ = min(q.x for q in xs_), max(q.x for q in xs_); y0_, y1_ = min(q.y for q in xs_), max(q.y for q in xs_); ztop_ = max(q.z for q in xs_) + 0.01
      for gi in range(17):
        for gj in range(17):
          o_ = V3((x0_ + (x1_ - x0_) * gi / 16, y0_ + (y1_ - y0_) * gj / 16, ztop_)); hg = tg_.ray_cast(o_, V3((0, 0, -1)), ztop_ - z0_ + 0.02)
          if hg[0] is None: continue
          hs = ts_.ray_cast(hg[0] + V3((0, 0, 0.002)), V3((0, 0, -1)), drop + 0.002)
          if hs[0] is not None: drop = min(drop, hs[3] - 0.002)
    drop = drop + 0.0005 if drop > 0.002 else 0.0
    if drop > 0:
      for o in os_: o.matrix_world = Matrix.Translation((0, 0, -drop)) @ o.matrix_world
      for j in A['joints']:
        if j['a'] in g and j['b'] in g: j['at'] = [j['at'][0], j['at'][1], j['at'][2] - drop]
      for i in g: moved[i] = round(drop, 4)
    done += os_
  bpy.context.view_layer.update(); return moved
settled = _settle()
# a tall pole standing on the ground on its end is planted: real poles that carry a sail, a shade or a net are set into
# the ground (a third of a metre or more), never balanced on their tips (world_rules 11 Dec: teto 'tips over at 0.4 deg')
planted = 0.0
bpy.context.view_layer.update(); gz0 = min((o.matrix_world @ x.co).z for os_ in built.values() for o in os_ for x in o.data.vertices)
for q in A['parts']:
  if q['shape'] not in ('rod', 'tube') or q.get('courses'): continue
  zs_ = [(o.matrix_world @ x.co).z for o in built[q['id']] for x in o.data.vertices]; L_ = max(zs_) - min(zs_)
  d_ = (v(q['p1']) - v(q['p0'])).normalized()
  if abs(d_.z) > 0.95 and L_ >= 1.5 and min(zs_) <= gz0 + 0.02:   # on the ground, or on a ground sheet/mat under it (gatisa 12 Dec: a 3 m mast stood on a hide, world_rules settle)
    xs_ = [(o.matrix_world @ x.co) for o in built[q['id']] for x in o.data.vertices]; cx_ = sum(p_.x for p_ in xs_) / len(xs_); cy_ = sum(p_.y for p_ in xs_) / len(xs_)
    pd = max(0.35, L_ * 0.15); n0 = len(parts); cyl(V3((cx_, cy_, gz0 - pd)), V3((cx_, cy_, gz0 + 0.01)), q['r'], amat(q['material']), sides=14)
    for o in parts[n0:]: o['asm_part'] = q['id']
    built[q['id']] = built[q['id']] + parts[n0:]; planted = max(planted, pd); q['planted_m'] = round(pd, 2)
# come to rest (world_rules 11 Dec: 14 builds 'balanced on an edge' or 'COM outside its footprint'): a thing set down
# where gravity would not leave it topples over its tipping edge until it rests on a footprint that holds its centre of
# mass with margin, exactly as it would fall (quasi-static: turn about the edge until the next point touches ground).
# Both the mass-weighted COM (real) and the uniform-solid COM (what world_rules measures) must sit inside.
def _xform_spec(T4, ids=None):   # later steps (lashings, motion checks) read the spec's points and axes: they turn with the build
  for q in A['parts']:
    if ids is not None and q['id'] not in ids: continue
    for k_ in ('p0', 'p1', 'c'):
      if q.get(k_) is not None: q[k_] = list(T4 @ V3(q[k_]))
    if q.get('pts'): q['pts'] = [list(T4 @ V3(x)) for x in q['pts']]
    if q.get('axis'): q['axis'] = list((T4.to_3x3() @ V3(q['axis'])).normalized())
def _rest(whole=False):
  import numpy as _np
  # the heaviest rigid group comes to rest; loose things (not joined to it) are set down again afterwards
  bpy.context.view_layer.update(); G_ = _groups(bind=True)   # after settling, a lashing holds what it binds
  def _v(o):
    me = o.data; me.calc_loop_triangles(); M = o.matrix_world
    return abs(sum((M @ me.vertices[t.vertices[0]].co).dot((M @ me.vertices[t.vertices[1]].co).cross(M @ me.vertices[t.vertices[2]].co)) for t in me.loop_triangles) / 6)
  def gm(g): return sum(_v(o) * dens(spec_p.get(i, {}).get('material', 'wood')) for i in g for o in built.get(i, []))
  main_ = set().union(*G_) if whole else max(G_, key=gm); obs_ = [(pid, o) for pid, os_ in built.items() if pid in main_ for o in os_]
  jin = [j for j in A['joints'] if j['a'] in main_ and j['b'] in main_]
  P = []; cw = _np.zeros(3); mw_ = 0.0; TR = []
  for pid, o in obs_:
    M = o.matrix_world; me = o.data; me.calc_loop_triangles(); X = _np.array([(M @ x.co)[:] for x in me.vertices], float)
    if not len(X): continue
    P.append(X)
    if not len(me.loop_triangles): continue
    Tt = _np.array([t.vertices[:] for t in me.loop_triangles]); a_, b_, c_ = X[Tt[:, 0]], X[Tt[:, 1]], X[Tt[:, 2]]
    v6 = _np.einsum('ij,ij->i', a_, _np.cross(b_, c_)); V_ = v6.sum() / 6
    if abs(V_) < 1e-9: continue
    cen = ((a_ + b_ + c_) * v6[:, None]).sum(0) / (4 * v6.sum()); m_ = abs(V_) * dens(spec_p.get(pid, {}).get('material', 'wood')) * (spec_p.get(pid, {}).get('weave_fill') or 1)
    cw += cen * m_; mw_ += m_; TR.append((a_, b_, c_))
  if not P or mw_ <= 0: return 0.0, None
  # the uniform COM exactly as qa/world_rules.py measures it (signed-volume centroid, area centroid for open shells)
  a_ = _np.vstack([t[0] for t in TR]); b_ = _np.vstack([t[1] for t in TR]); c_ = _np.vstack([t[2] for t in TR]); v6 = _np.einsum('ij,ij->i', a_, _np.cross(b_, c_))
  if abs(v6.sum()) > 1e-9 and abs(v6.sum()) / (_np.abs(v6).sum() + 1e-12) > 0.5: cu_ = ((a_ + b_ + c_) * v6[:, None]).sum(0) / (4 * v6.sum())
  else: ar = _np.linalg.norm(_np.cross(b_ - a_, c_ - a_), axis=1); cu_ = ((a_ + b_ + c_) / 3 * ar[:, None]).sum(0) / ar.sum()
  P = _np.vstack(P); coms = [cw / mw_, cu_]; Rt = _np.eye(3); turned = 0.0
  def hull2(Q):
    Q = sorted(set(map(tuple, _np.round(Q, 4))))
    if len(Q) < 3: return Q
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]); lo, up = [], []
    for q in Q:
      while len(lo) >= 2 and cr(lo[-2], lo[-1], q) <= 0: lo.pop()
      lo.append(q)
    for q in reversed(Q):
      while len(up) >= 2 and cr(up[-2], up[-1], q) <= 0: up.pop()
      up.append(q)
    return lo[:-1] + up[:-1]
  for it_ in range(24):
    z0 = P[:, 2].min(); H = hull2(P[P[:, 2] < z0 + 0.01][:, :2]); worst = None
    for c in coms:
      c2 = c[:2]; h_ = max(c[2] - z0, 1e-4)
      if len(H) >= 3:
        for i in range(len(H)):
          p_, q_ = _np.array(H[i]), _np.array(H[(i + 1) % len(H)]); e_ = q_ - p_; n_ = _np.array([e_[1], -e_[0]]) / (_np.linalg.norm(e_) + 1e-12)
          d = float((c2 - p_) @ -n_); tip = math.degrees(math.atan2(d, h_))
          if tip < 6 and (worst is None or tip < worst[0]): worst = (tip, p_, e_ / (_np.linalg.norm(e_) + 1e-12), n_)
      else:
        p_ = _np.array(H[0]); e_ = (_np.array(H[1]) - p_) if len(H) == 2 else None
        if e_ is not None and _np.linalg.norm(e_) > 1e-4:
          u_ = e_ / _np.linalg.norm(e_); n_ = _np.array([u_[1], -u_[0]])
          if (c2 - p_) @ n_ < 0: n_ = -n_
        else:
          off = c2 - p_; n_ = off / _np.linalg.norm(off) if _np.linalg.norm(off) > 1e-5 else _np.array([1.0, 0.0]); u_ = _np.array([-n_[1], n_[0]])
        worst = (-90, p_, u_, n_); break
    if os.environ.get('ASM_DEBUG'): print('ASM_REST_IT', it_, len(H), worst and round(worst[0], 1), [list(_np.round(c, 3)) for c in coms], round(float(z0), 4))
    if worst is None: break
    _, p_, u_, n_ = worst   # n_ = horizontal outward normal of the tipping edge (the side the COM falls to)
    piv = _np.array([p_[0], p_[1], z0]); R_ = P - piv; s_ = R_[:, :2] @ n_; z_ = R_[:, 2]
    k = (s_ > 1e-4) & (z_ > 0.003); th = float(_np.arctan2(z_[k], s_[k]).min()) if k.any() else math.pi / 2
    th = max(th, math.radians(0.5)); u3 = _np.array([u_[0], u_[1], 0.0]); w3 = _np.array([n_[0], n_[1], 0.0])
    if _np.cross(w3, _np.array([0, 0, 1.0])) @ u3 < 0: u3 = -u3   # right-handed turn that brings +z toward the outward side
    K = _np.array([[0, -u3[2], u3[1]], [u3[2], 0, -u3[0]], [-u3[1], u3[0], 0]]); Rm = _np.eye(3) + math.sin(-th) * K + (1 - math.cos(th)) * K @ K
    if ((Rm @ _np.array([0, 0, 1.0])) @ w3) < 0: Rm = _np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K
    P = (P - piv) @ Rm.T + piv; coms = [(c - piv) @ Rm.T + piv for c in coms]; turned += math.degrees(th)
    T4 = Matrix.Translation(V3(piv.tolist())) @ Matrix([list(r) + [0] for r in Rm.tolist()] + [[0, 0, 0, 1]]) @ Matrix.Translation(V3((-piv).tolist()))
    for _, o in obs_: o.matrix_world = T4 @ o.matrix_world
    for j in jin: j['at'] = list(T4 @ V3(j['at']))
    for j in jin:
      if j.get('axis'): j['axis'] = list((T4.to_3x3() @ V3(j['axis'])).normalized())
    _xform_spec(T4, main_)
  if turned:
    z0 = P[:, 2].min()
    for _, o in obs_: o.matrix_world = Matrix.Translation((0, 0, -z0)) @ o.matrix_world
    for j in jin: j['at'] = [j['at'][0], j['at'][1], j['at'][2] - z0]
    _xform_spec(Matrix.Translation((0, 0, -z0)), main_)
    # loose things: lifted clear, then set down again by the same settle (onto the build or the ground)
    oth = [o for pid, os_ in built.items() if pid not in main_ for o in os_]
    if oth:
      zt = max((o.matrix_world @ x.co).z for _, o in obs_ for x in o.data.vertices) + 0.05; zl = min((o.matrix_world @ x.co).z for o in oth for x in o.data.vertices)
      for o in oth: o.matrix_world = Matrix.Translation((0, 0, zt - zl)) @ o.matrix_world
      _settle()
  bpy.context.view_layer.update(); return round(turned, 1), [round(float(x), 3) for x in coms[0]]
rest_turn, rest_com = (0.0, None) if planted else _rest()
if not planted and len(_groups(bind=True)) > 1:   # loose things piled on it: the whole pile must also stand (they tip together)
  t2_, c2_ = _rest(whole=True); rest_turn = round(rest_turn + t2_, 1); rest_com = c2_ or rest_com
if rest_turn: print('ASM_REST turned %.1f deg to a stable footprint, com %s' % (rest_turn, rest_com))
if os.environ.get('ASM_DEBUG'):
  for pid_, os_ in built.items():
    bpy.context.view_layer.update(); vs_ = [o.matrix_world @ x.co for o in os_ for x in o.data.vertices]
    tb_ = bvh_of([o for o in parts if o.get('asm_part') != pid_ and o not in os_]); dmin = min((tb_.find_nearest(q, 1.0)[3] for q in vs_[::max(1, len(vs_) // 300)] if tb_.find_nearest(q, 1.0)[0] is not None), default=-1) if tb_ else -1
    print('ASM_PART', pid_, len(os_), 'nearest_other_mm', round(dmin * 1000, 2), [round(min(q[k] for q in vs_), 4) for k in range(3)], [round(max(q[k] for q in vs_), 4) for k in range(3)])
fast_rec = []
for j in A['joints']:
  at = v(j['at']); ax = v(j.get('axis', (0, 1, 0))).normalized(); d = j.get('d', 0.012); fm = amat(j.get('material', 'iron')); k = j['kind']
  lo_, hi_ = grip(at, ax, built.get(j['a'], []) + built.get(j['b'], [])); n0 = len(parts); g_ = hi_ - lo_
  if k == 'bolt':
    h = 0.7 * d; cyl(at + ax * (lo_ - h * 0.2), at + ax * (hi_ + 0.08 * d + 0.8 * d + 0.4 * d), d / 2, fm, sides=12)   # shank: through, past the nut by a few threads
    hexnut(at + ax * (lo_ - h / 2), ax, d, h, fm)                                                          # head
    cyl(at + ax * hi_, at + ax * (hi_ + 0.08 * d), d * 1.05, fm, sides=20)                                  # washer
    hexnut(at + ax * (hi_ + 0.08 * d + 0.4 * d), ax, d, 0.8 * d, fm)                                        # nut
  elif k in ('pin', 'axle'):
    cyl(at + ax * (lo_ - 0.3 * d), at + ax * (hi_ + 0.9 * d), d / 2, fm, sides=16)   # shank starts INSIDE the head: a shank end
    cyl(at + ax * (lo_ - 0.4 * d), at + ax * (lo_ - 0.05 * d), d * 0.9, fm, sides=20)   # flush with the head face z-fights (station 12 Dec)  # head
    o = ring(V3((0, 0, 0)), d * 0.35, d * 0.08, fm, seg=16, rseg=6); o.matrix_world = Matrix.Translation(at + ax * (hi_ + 0.45 * d)) @ V3((0, 1, 0)).rotation_difference(ax.orthogonal().normalized()).to_matrix().to_4x4()   # cotter through the end
  elif k == 'peg': cyl(at + ax * (lo_ - 0.01), at + ax * (hi_ + 0.01), d / 2, amat(j.get('material', 'oak')), sides=10)
  elif k == 'rivet':
    cyl(at + ax * lo_, at + ax * hi_, d / 2, fm, sides=12)
    for e_, sg in ((lo_, -1), (hi_, 1)):
      bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=d * 0.8, location=at + ax * e_); o = _new(); o.scale = (1, 1, 0.55); bpy.ops.object.transform_apply(scale=True); log_uv(o); finish(o, fm)
  elif k == 'lashing' and j.get('self'): pass   # the cord part is wound round the other part: it is the lashing
  elif k == 'lashing':
    cm = amat(j.get('material', 'sinew')); R_ = j.get('wrap_r', 0.03); n_ = j.get('wraps', 6); w_ = j.get('width', 0.06); cr_ = j.get('cord_r', 0.004)
    # a lashing hugs the slimmer member and runs along it across the junction (engine v2 gives a first placement with
    # a fixed axis; cord wrapped across a rod's axis at its tip touches nothing)
    spec_ = {q['id']: q for q in A['parts']}; pa, pb = spec_.get(j['a'], {}), spec_.get(j['b'], {})
    core = next((q for q in (pa, pb) if q.get('shape') in ('rod', 'tube', 'cord')), None) or next((q for q in (pa, pb) if q.get('shape') in ('bowl', 'disc', 'ring')), None)
    if core is not None:
      if core['shape'] in ('rod', 'tube'): ax = (v(core['p1']) - v(core['p0'])).normalized(); R_ = core['r'] + cr_
      elif core['shape'] == 'cord': ax = (v(core['pts'][-1]) - v(core['pts'][0])).normalized(); R_ = core['r'] + cr_
      elif core['shape'] == 'bowl':
        ax = V3((0, 0, 1)); R_ = core['r'] + (0.0 if A.get('bowl_c') == 'base' else core.get('wall', 0.01)) + cr_
        if not j.get('drum'): at = at + V3((0, 0, min(core['depth'] * 0.3, w_ / 2)))
      else: ax = v(core.get('axis', (0, 1, 0))).normalized(); R_ = core['r'] + cr_ if core['shape'] == 'disc' else core['R'] + core['r'] + cr_
      w_ = max(w_, 2.5 * R_ * 0 + 0.03); n_ = max(n_, 4)
    oth_ = pb if core is pa else pa
    if core is not None and core['shape'] in ('disc', 'ring') and oth_.get('shape') not in ('rod', 'tube', 'cord', None) and built.get(oth_.get('id')):
      # a wheel or disc lashed to a flat part (a mat, a plank): the cord is laced through the flat part and round the
      # rim where they meet, in small loops across the rim; never one band the size of the wheel round the joint point
      # (forest_flats_davuzo: a 0.4 m band hung 0.38 m below the ground)
      bpy.context.view_layer.update(); cc_ = v(core['c']); dax = v(core.get('axis', (0, 1, 0))).normalized()
      rim_r = core['r'] if core['shape'] == 'disc' else core['R'] + core['r']; th_ = core.get('t', 2 * core.get('r', 0.02)) if core['shape'] == 'disc' else 2 * core['r']
      rd_ = (at - cc_) - dax * (at - cc_).dot(dax); rd_ = rd_.normalized() if rd_.length > 1e-6 else V3((0, 0, -1))
      tg_ = dax.cross(rd_).normalized(); rp_ = cc_ + rd_ * rim_r
      ovs_ = [o.matrix_world @ x.co for o in built[oth_['id']] for x in o.data.vertices]; zb_ = min(q_.z for q_ in ovs_); zt_ = max(q_.z for q_ in ovs_)
      Rl = max(th_ / 2 + 2 * cr_, (zt_ - zb_) / 2 + 0.02, 0.02); ctr = V3((rp_.x, rp_.y, zb_ + cr_ + Rl)) if rd_.z < -0.5 else rp_
      for i in range(max(3, min(n_, 6))):
        o = ring(V3((0, 0, 0)), Rl, cr_, cm, seg=24, rseg=5); f_ = (i / max(1, max(3, min(n_, 6)) - 1) - 0.5) * min(w_, 0.08)
        o.matrix_world = Matrix.Translation(ctr + tg_ * f_) @ V3((0, 1, 0)).rotation_difference(tg_).to_matrix().to_4x4()
      core = None
    else:
     for i in range(n_):
      o = ring(V3((0, 0, 0)), R_, cr_, cm, seg=24, rseg=5); f_ = (i / max(1, n_ - 1) - 0.5) * w_
      o.matrix_world = Matrix.Translation(at + ax * f_) @ V3((0, 1, 0)).rotation_difference(ax).to_matrix().to_4x4()
    # the wraps grip the core; a part they miss (a hide sheet under a pole, a bowl seated on its top) is tied to the
    # band by a cord run from the nearest wrap to the nearest face of that part (laced through it: ends 1 cm inside)
    wr_ = bvh_of(parts[n0:])
    for pid_ in (j['a'], j['b']):
      if core is not None and pid_ == core.get('id'): continue
      tp_ = bvh_of(built.get(pid_, []))
      if tp_ is None or tp_.overlap(wr_): continue
      best = None
      for o in parts[n0:]:
        for x in list(o.data.vertices)[::4]:
          q_ = o.matrix_world @ x.co; h_ = tp_.find_nearest(q_)
          if h_[0] is not None and (best is None or h_[3] < best[2]): best = (q_, h_[0], h_[3], h_[1])
      if best is None or best[2] > 1.0: continue
      q_, e_, _, nrm_ = best; e_ = e_ - nrm_.normalized() * min(0.01, cr_ * 2)
      tube([q_, (q_ + e_) / 2, e_], cr_, cm, taper=0.0, seg=6)
  elif k == 'hinge':
    cyl(at + ax * (lo_ - 0.15 * d), at + ax * (hi_ + 0.15 * d), d / 2, fm, sides=14)   # pin ends stand proud: flush ends z-fight
    # two leaves off the knuckle, long along the hinge axis, each reaching across the axis into its own part: toward the
    # nearest point of that part's surface, as wide as it takes to get there (a hinge line set off the hatch plane, as on
    # the hop's frame, needs a wider leaf). The old axis-aligned leaves lay along x for any axis: on a y hinge both
    # overlapped in one plane and z-fought (station 12 Dec); on tilted hatches they only touched by luck.
    def _reach(pid_):
      t_ = bvh_of(built.get(pid_, []))
      if t_ is None: return None, 0.0
      h_ = t_.find_nearest(at)
      if h_[0] is None: return None, 0.0
      w_ = (h_[0] - at) - ax * (h_[0] - at).dot(ax)
      if w_.length < d:   # the knuckle sits on the part: lean toward its middle
        vs_ = [o.matrix_world @ x.co for o in built.get(pid_, []) for x in o.data.vertices]; cc_ = sum(vs_, V3((0, 0, 0))) / len(vs_)
        w2_ = (cc_ - at) - ax * (cc_ - at).dot(ax); return (w2_.normalized() if w2_.length > 1e-4 else None), 0.0
      return w_.normalized(), w_.length
    base_ = ax.cross(V3((0, 0, 1))) if abs(ax.z) < 0.9 else ax.cross(V3((0, 1, 0))); base_.normalize()
    sb_, rb_ = _reach(j['b']); sa_, ra_ = _reach(j['a'])
    if sb_ is None: sb_ = base_
    if sa_ is None or sa_.dot(sb_) > 0.9: sa_, ra_ = -sb_, 0.0   # both parts on one side: leaves still go opposite ways
    for side, r_ in ((sa_, ra_), (sb_, rb_)):
      wd_ = max(d * 4, r_ + 0.02); nz = ax.cross(side).normalized(); bpy.ops.mesh.primitive_cube_add(size=1.0); o = _new()
      o.matrix_world = Matrix(((ax.x, side.x, nz.x, 0), (ax.y, side.y, nz.y, 0), (ax.z, side.z, nz.z, 0), (0, 0, 0, 1))) @ Matrix.Diagonal((abs(g_) * 0.9 + 0.01, wd_, 0.004, 1))
      o.matrix_world.translation = at + side * (d * 0.5 + wd_ / 2)
      bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); log_uv(o); finish(o, fm)
  elif k == 'bearing':   # a bush round a turning shaft, set into the part it turns in
    cyl(at - ax * j.get('len', 0.05) / 2, at + ax * j.get('len', 0.05) / 2, d / 2 + j.get('wall', 0.008), fm, sides=24)
  elif k == 'weld': tube([at - ax * 0.03, at, at + ax * 0.03], d / 2, fm, taper=0.0, seg=8)
  elif k == 'glue': pass
  else: raise ValueError('unknown joint kind %s' % k)
  for o in parts[n0:]: o['asm_part'] = 'fastener:' + j['id']
  fast_rec.append({'joint': j['id'], 'kind': k, 'a': j['a'], 'b': j['b'], 'grip_m': round(g_, 4), 'd_m': d, 'material': j.get('material', 'iron' if k in ('bolt', 'pin', 'axle', 'rivet', 'hinge', 'weld', 'bearing') else 'sinew'), 'objects': len(parts) - n0, 'self': bool(j.get('self'))})

# build checks (before the bake joins everything): every part touches the build, every joint's fastener touches both
# its parts, the parts are one connected structure through the joints, moving joints sweep their range without the
# moving side passing through the fixed side
TOL = A.get('touch_mm', 3.0) / 1000.0; issues = []
def touch(objs_a, objs_b, tol=TOL):
  ta, tb = bvh_of(objs_a), bvh_of(objs_b)
  if ta is None or tb is None: return False
  if ta.overlap(tb): return True
  for os_, t_ in ((objs_a, tb), (objs_b, ta)):   # both ways (a pole end on a wide sheet: the sheet's verts are all far off)
    for o in os_:
      mw = o.matrix_world
      for x in list(o.data.vertices)[::max(1, len(o.data.vertices) // 400)]:
        q_ = mw @ x.co; h_ = t_.find_nearest(q_, 0.05)
        if h_[0] is not None and (h_[3] <= tol or (q_ - h_[0]).dot(h_[1]) < 0): return True   # near, or set into it
  return False
fast_objs = {f['joint']: [o for o in parts if o.get('asm_part') == 'fastener:' + f['joint']] for f in fast_rec}
def zmin_(os_): bpy.context.view_layer.update(); return min((o.matrix_world @ x.co).z for o in os_ for x in o.data.vertices)
gz = min(zmin_(os_) for os_ in built.values())
held = {}   # parts held by gravity: resting on the ground, or lying in / on another part (contents, a load on a frame)
for pid, os_ in built.items():
  others = [o for o in parts if o.get('asm_part') != pid]
  on_ground = zmin_(os_) <= gz + 0.003
  rests_on = [q for q, qs in built.items() if q != pid and touch(os_, qs)]
  if rests_on: held[pid] = rests_on
  if len(built) > 1 and not on_ground and not touch(os_, others): issues.append('part %s touches nothing: it would fall off' % pid)
for f in fast_rec:
  if f['kind'] == 'glue' or (f['kind'] == 'lashing' and f.get('self')):
    if not touch(built[f['a']], built[f['b']]): issues.append('joint %s: %s' % (f['joint'], 'the binding cord does not grip its part' if f['kind'] == 'lashing' else 'glued faces do not meet'))
    continue
  for side in ('a', 'b'):
    if os.environ.get('ASM_DEBUG') and not touch(fast_objs[f['joint']], built[f[side]]): print('ASM_FAST', f['joint'], [[round(min((o.matrix_world @ x.co)[k] for o in fast_objs[f['joint']] for x in o.data.vertices), 3) for k in range(3)], [round(max((o.matrix_world @ x.co)[k] for o in fast_objs[f['joint']] for x in o.data.vertices), 3) for k in range(3)]])
    if not touch(fast_objs[f['joint']], built[f[side]]): issues.append('joint %s: %s does not reach part %s' % (f['joint'], f['kind'], f[side]))
  if f['kind'] in ('bolt', 'pin', 'axle', 'rivet', 'peg') and f['grip_m'] < 0.002: issues.append('joint %s: nothing for the %s to pass through (grip %.1f mm)' % (f['joint'], f['kind'], f['grip_m'] * 1000))
ids = [p['id'] for p in A['parts']]; adj = {i: set() for i in ids}
for j in A['joints']: adj[j['a']].add(j['b']); adj[j['b']].add(j['a'])
for pid, qs in held.items():   # resting contact joins too: gravity holds a part that sits on another from above
  for q in qs:
    if not any(pid in (j['a'], j['b']) for j in A['joints']) or zmin_(built[pid]) > zmin_(built[q]) + 0.001: adj[pid].add(q); adj[q].add(pid)
seen = {ids[0]}; st = [ids[0]]
while st:
  for n_ in adj[st.pop()]:
    if n_ not in seen: seen.add(n_); st.append(n_)
for i in ids:
  if i not in seen: issues.append('part %s is not joined to the rest' % i)
motion_rep = []
for j in A['joints']:
  mv = j.get('moves')
  if not mv: continue
  # the moving side: part b and everything joined to it without crossing this joint back to a
  side = {j['b']}; st = [j['b']]
  while st:
    cur = st.pop()
    for jj in A['joints']:
      if jj is j or jj.get('moves'): continue   # other bearings on the same shaft turn with it
      for x_, y_ in ((jj['a'], jj['b']), (jj['b'], jj['a'])):
        if x_ == cur and y_ not in side and y_ != j['a']: side.add(y_); st.append(y_)
  mov = [o for o in parts if o.get('asm_part') in side or o.get('asm_part') in {'fastener:' + jj['id'] for jj in A['joints'] if jj['a'] in side and jj['b'] in side}]
  bear = {'fastener:' + jj['id'] for jj in A['joints'] if jj.get('moves')} | {jj['a'] for jj in A['joints'] if jj.get('moves')}
  flex = {p['id'] for p in A['parts'] if p.get('flexible')}   # ropes and cords follow, they do not sweep
  flexf = {'fastener:' + jj['id'] for jj in A['joints'] if jj['a'] in flex or jj['b'] in flex}
  mov = [o for o in mov if o.get('asm_part') not in flex | flexf]
  fix = [o for o in parts if o not in mov and o.get('asm_part') not in bear and o.get('asm_part') not in flex | flexf]
  at = v(j['at']); ax = v(j.get('axis', (0, 1, 0))).normalized(); lo, hi = mv.get('range_deg', [0, 360]); hits = []
  base = {o.name: o.matrix_world.copy() for o in mov}
  for st_ in range(13):
    a_ = math.radians(lo + (hi - lo) * st_ / 12); Rm = Matrix.Translation(at) @ Matrix.Rotation(a_, 4, ax) @ Matrix.Translation(-at)
    for o in mov: o.matrix_world = Rm @ base[o.name]
    if fix and mov and bvh_of(mov).overlap(bvh_of(fix)):
      hits.append(round(math.degrees(a_)))
      if os.environ.get('ASM_DEBUG'):
        bm_ = bvh_of(mov); print('ASM_HIT', round(math.degrees(a_)), sorted({o.get('asm_part') for o in fix if bm_.overlap(bvh_of([o]))}), sorted({o.get('asm_part') for o in mov if bvh_of([o]).overlap(bvh_of(fix))}))
  for o in mov: o.matrix_world = base[o.name]
  motion_rep.append({'joint': j['id'], 'moving_parts': sorted(side), 'range_deg': [lo, hi], 'collides_at_deg': hits})
  if hits: issues.append('joint %s: moving side runs into the frame at %s deg' % (j['id'], hits[:4]))
bpy.context.view_layer.update()
def vol(o):
  import bmesh as _bm
  b = _bm.new(); b.from_mesh(o.data); b.transform(o.matrix_world); r_ = abs(b.calc_volume(signed=True)); b.free(); return r_
bom = []
bpy.context.view_layer.update(); _all = [o.matrix_world @ x.co for o in parts for x in o.data.vertices]; _lo = [min(q[k] for q in _all) for k in range(3)]
def _samp(os_, n=12):   # points on the part's surface (relative, as bbox_rel): crops aim at them (a rope is a thin diagonal in its box)
  vs_ = [o.matrix_world @ x.co for o in os_ for x in o.data.vertices]
  return [[round(q[k] - _lo[k], 4) for k in range(3)] for q in vs_[::max(1, len(vs_) // n)][:n]]
def _rel(os_):   # part bounds relative to the whole build's min corner (fit moves the build, never turns or scales it): crops aim by it
  vs_ = [o.matrix_world @ x.co for o in os_ for x in o.data.vertices]
  return [[round(min(q[k] for q in vs_) - _lo[k], 4) for k in range(3)], [round(max(q[k] for q in vs_) - _lo[k], 4) for k in range(3)]] if vs_ else None
for p in A['parts']:
  vv = sum(vol(o) for o in built[p['id']]); k_ = p.get('weave_fill', 1.0)   # cloth: half fibre, half the gaps of the weave
  if p['shape'] == 'cord' and p.get('true_length_m'):   # the engine draws long cords/wires capped at 2 m: weigh the true length
    dl = sum((v(p['pts'][i + 1]) - v(p['pts'][i])).length for i in range(len(p['pts']) - 1)); k_ *= max(1.0, p['true_length_m'] / max(dl, 1e-6))
  mk = vv * dens(p['material']) * k_
  bom.append({'id': p['id'], 'name': p.get('name', p['id']), 'shape': p['shape'], 'material': p['material'], 'volume_l': round(vv * 1000, 3), 'mass_kg': round(mk, 3), 'bbox_rel': _rel(built[p['id']]), 'samples_rel': _samp(built[p['id']]),
              **({'engine_mass_kg': p['mass_kg'], 'vs_engine': round(mk / max(p['mass_kg'], 1e-9), 2)} if p.get('mass_kg') else {})})
for f in fast_rec:
  vv = sum(vol(o) for o in fast_objs[f['joint']]); f['mass_kg'] = round(vv * dens(f['material']), 4)
for fe in A.get('features', []): feat(fe['name'], fe['kind'], v(fe['at']), **{k_: v_ for k_, v_ in fe.items() if k_ not in ('name', 'kind', 'at')})
for u in A.get('uses', []): USE.append((u['kind'], *u['at']))
ASM_REPORT = {'parts': bom, 'fasteners': fast_rec, 'motion': motion_rep, 'issues': issues, 'verdict': 'PASS' if not issues else 'FIX',
              'completed_wheels': completed, 'planted_m': round(planted, 2), 'rest_turn_deg': rest_turn, 'settled_m': settled, 'contents': contents_of, 'n_parts': len(bom), 'n_fasteners': sum(f['objects'] > 0 for f in fast_rec), 'mass_kg': round(sum(b['mass_kg'] for b in bom) + sum(f['mass_kg'] for f in fast_rec), 3)}
print('ASSEMBLY', ASM_REPORT['verdict'], ASM_REPORT['n_parts'], 'parts', ASM_REPORT['n_fasteners'], 'fasteners', '; '.join(issues[:6]))
