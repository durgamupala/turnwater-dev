# Invention assemblies (owner 11 Dec 12:55: every invention becomes a full physical design down to pins, nuts and
# bolts, with a theory page; inventions are NOT compared with real-world objects, because that would limit them to what
# we already know). Run inside invent/craft.py through vehicles/forms.py (form "assembly"): it has bar/finish/panel/
# tube/ring/_mat/feat/USE/parts/F.
#
# Spec (fit.assembly), all metres, z up, ground z = 0:
#   parts:  [{id, shape, material, ...shape args}]
#     rod    p0 p1 r            plank/block/plate  c size [x,y,z] yaw pitch      disc  c r t axis
#     ring   c R r axis         tube  p0 p1 r wall      cord  pts r      cone  p0 p1 r      sheet  c size yaw pitch
#     bowl   c r depth wall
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
  'hide': ('hide', 900), 'leather': ('hide', 900), 'sinew': ('hide', 1100),
  'grass_cord': (('brown_leather', (0.42, 0.34, 0.18), 0.5, 0.0), 300), 'cord': (('brown_leather', (0.36, 0.28, 0.16), 0.5, 0.0), 400),
  'flint': (('rock_face', (0.12, 0.11, 0.1), 0.6, 0.0), 2600), 'obsidian': (('rock_face', (0.02, 0.02, 0.025), 0.4, 0.0), 2400),
  'granite': (('rock_face', (0.3, 0.29, 0.27), 0.8, 0.0), 2700), 'limestone': (('rock_face', (0.5, 0.47, 0.4), 0.7, 0.0), 2500),
  'clay': (('brown_mud_02', (0.42, 0.24, 0.14), 0.6, 0.0), 1900), 'bone': (('rough_wood', (0.62, 0.57, 0.47), 0.3, 0.0), 1900),
  'copper': (('metal_plate', (0.55, 0.3, 0.17), 0.5, 1.0), 8960), 'bronze': (('metal_plate', (0.42, 0.3, 0.15), 0.5, 1.0), 8800),
  'iron': (('metal_plate', (0.16, 0.15, 0.14), 0.6, 1.0), 7870), 'steel': (('metal_plate', (0.4, 0.39, 0.37), 0.3, 1.0), 7850),
  'resin': (('brown_leather', (0.25, 0.12, 0.03), 0.3, 0.0), 1100), 'glass': (('metal_plate', (0.05, 0.06, 0.06), 0.0, 0.0), 2500),
}
# a spec may add its own materials (space/rocket.py: aluminium-lithium, ablative shield, foil...):
#   fit.assembly.materials = {name: [scan, [r, g, b] linear target, contrast, metal, density]}
for _k, _m in (A.get('materials') or {}).items(): MATS[_k] = ((_m[0], tuple(_m[1]), _m[2], _m[3]), _m[4])
def amat(name):
  m = MATS.get(name, MATS['wood'])[0]
  if isinstance(m, str): return m
  if 'asm_' + name not in M: _mat('asm_' + name, None, m[0], 3.0, metal=m[3], target=m[1], contrast=m[2], rough=0.45 if m[3] else None)
  return 'asm_' + name
def dens(name): return MATS.get(name, MATS['wood'])[1]
def v(x): return V3(tuple(x))
def _new(): bpy.context.view_layer.update(); return bpy.context.object
def cyl(p0, p1, r, mat, sides=16):
  d = p1 - p0; bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=r, depth=d.length, location=(p0 + p1) / 2)
  o = _new(); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); bpy.ops.object.transform_apply(rotation=True); log_uv(o); return finish(o, mat)
def cone(p0, p1, r, mat, sides=16):
  d = p1 - p0; bpy.ops.mesh.primitive_cone_add(vertices=sides, radius1=r, radius2=0.0005, depth=d.length, location=(p0 + p1) / 2)
  o = _new(); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); bpy.ops.object.transform_apply(rotation=True); log_uv(o); return finish(o, mat)
def hexnut(c, axis, d, h, mat):   # six-sided head or nut, a flat across of about 1.6 d
  return cyl(c - axis * h / 2, c + axis * h / 2, d * 0.92, mat, sides=6)

built = {}; part_rec = []
for p in A['parts']:
  s_ = p['shape']; mt = amat(p['material']); n0 = len(parts)
  if s_ == 'rod': cyl(v(p['p0']), v(p['p1']), p['r'], mt, sides=p.get('sides', 14))
  elif s_ in ('plank', 'block', 'plate', 'sheet'): panel(v(p['c']), tuple(p['size']), mt, yaw=math.radians(p.get('yaw', 0)), pitch=math.radians(p.get('pitch', 0)), bevel=p.get('bevel', 0.15))
  elif s_ == 'disc':
    ax = v(p.get('axis', (0, 1, 0))).normalized(); c = v(p['c']); cyl(c - ax * p['t'] / 2, c + ax * p['t'] / 2, p['r'], mt, sides=p.get('sides', 32))
  elif s_ == 'ring':
    o = ring(V3((0, 0, 0)), p['R'], p['r'], mt, seg=48, rseg=10); ax = v(p.get('axis', (0, 1, 0))).normalized()
    o.matrix_world = Matrix.Translation(v(p['c'])) @ V3((0, 1, 0)).rotation_difference(ax).to_matrix().to_4x4()
  elif s_ == 'tube':
    p0, p1 = v(p['p0']), v(p['p1']); o = cyl(p0, p1, p['r'], mt, sides=24)
    if p.get('wall'):
      bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=p['r'] - p['wall'], depth=(p1 - p0).length + 0.02, location=(p0 + p1) / 2); cu = _new(); cu.rotation_euler = (p1 - p0).to_track_quat('Z', 'Y').to_euler(); _cut(o, cu)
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
  elif s_ == 'bowl': open_vessel(v(p['c']), (p['r'], p['r'], p['depth']), mt, wall=p.get('wall', 0.01), round_=True)
  else: raise ValueError('unknown part shape %s' % s_)
  built[p['id']] = parts[n0:]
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
    cyl(at + ax * (lo_ - 0.4 * d), at + ax * (hi_ + 0.9 * d), d / 2, fm, sides=16)
    cyl(at + ax * (lo_ - 0.4 * d), at + ax * (lo_ - 0.05 * d), d * 0.9, fm, sides=20)                       # head
    o = ring(V3((0, 0, 0)), d * 0.35, d * 0.08, fm, seg=16, rseg=6); o.matrix_world = Matrix.Translation(at + ax * (hi_ + 0.45 * d)) @ V3((0, 1, 0)).rotation_difference(ax.orthogonal().normalized()).to_matrix().to_4x4()   # cotter through the end
  elif k == 'peg': cyl(at + ax * (lo_ - 0.01), at + ax * (hi_ + 0.01), d / 2, amat(j.get('material', 'oak')), sides=10)
  elif k == 'rivet':
    cyl(at + ax * lo_, at + ax * hi_, d / 2, fm, sides=12)
    for e_, sg in ((lo_, -1), (hi_, 1)):
      bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=d * 0.8, location=at + ax * e_); o = _new(); o.scale = (1, 1, 0.55); bpy.ops.object.transform_apply(scale=True); log_uv(o); finish(o, fm)
  elif k == 'lashing':
    cm = amat(j.get('material', 'sinew')); R_ = j.get('wrap_r', 0.03); n_ = j.get('wraps', 6); w_ = j.get('width', 0.06)
    for i in range(n_):
      o = ring(V3((0, 0, 0)), R_, j.get('cord_r', 0.004), cm, seg=24, rseg=5); f_ = (i / max(1, n_ - 1) - 0.5) * w_
      o.matrix_world = Matrix.Translation(at + ax * f_) @ V3((0, 1, 0)).rotation_difference(ax).to_matrix().to_4x4()
  elif k == 'hinge':
    cyl(at + ax * lo_, at + ax * hi_, d / 2, fm, sides=14)
    for sg in (-1, 1): panel(at + ax.cross(V3((0, 0, 1))).normalized() * sg * d * 2.5, (abs(g_) * 0.9 + 0.01, d * 4, 0.004), fm, bevel=0.2)
  elif k == 'bearing':   # a bush round a turning shaft, set into the part it turns in
    cyl(at - ax * j.get('len', 0.05) / 2, at + ax * j.get('len', 0.05) / 2, d / 2 + j.get('wall', 0.008), fm, sides=24)
  elif k == 'weld': tube([at - ax * 0.03, at, at + ax * 0.03], d / 2, fm, taper=0.0, seg=8)
  elif k == 'glue': pass
  else: raise ValueError('unknown joint kind %s' % k)
  for o in parts[n0:]: o['asm_part'] = 'fastener:' + j['id']
  fast_rec.append({'joint': j['id'], 'kind': k, 'a': j['a'], 'b': j['b'], 'grip_m': round(g_, 4), 'd_m': d, 'material': j.get('material', 'iron' if k in ('bolt', 'pin', 'axle', 'rivet', 'hinge', 'weld', 'bearing') else 'sinew'), 'objects': len(parts) - n0})

# build checks (before the bake joins everything): every part touches the build, every joint's fastener touches both
# its parts, the parts are one connected structure through the joints, moving joints sweep their range without the
# moving side passing through the fixed side
TOL = A.get('touch_mm', 3.0) / 1000.0; issues = []
def touch(objs_a, objs_b, tol=TOL):
  ta, tb = bvh_of(objs_a), bvh_of(objs_b)
  if ta is None or tb is None: return False
  if ta.overlap(tb): return True
  for o in objs_a:
    mw = o.matrix_world
    for x in list(o.data.vertices)[::max(1, len(o.data.vertices) // 400)]:
      if tb.find_nearest(mw @ x.co, tol)[0] is not None: return True
  return False
fast_objs = {f['joint']: [o for o in parts if o.get('asm_part') == 'fastener:' + f['joint']] for f in fast_rec}
for pid, os_ in built.items():
  others = [o for o in parts if o.get('asm_part') != pid]
  if not touch(os_, others): issues.append('part %s touches nothing: it would fall off' % pid)
for f in fast_rec:
  if f['kind'] == 'glue':
    if not touch(built[f['a']], built[f['b']]): issues.append('joint %s: glued faces do not meet' % f['joint'])
    continue
  for side in ('a', 'b'):
    if not touch(fast_objs[f['joint']], built[f[side]]): issues.append('joint %s: %s does not reach part %s' % (f['joint'], f['kind'], f[side]))
  if f['kind'] in ('bolt', 'pin', 'axle', 'rivet', 'peg') and f['grip_m'] < 0.002: issues.append('joint %s: nothing for the %s to pass through (grip %.1f mm)' % (f['joint'], f['kind'], f['grip_m'] * 1000))
ids = [p['id'] for p in A['parts']]; adj = {i: set() for i in ids}
for j in A['joints']: adj[j['a']].add(j['b']); adj[j['b']].add(j['a'])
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
for p in A['parts']:
  vv = sum(vol(o) for o in built[p['id']]); bom.append({'id': p['id'], 'name': p.get('name', p['id']), 'shape': p['shape'], 'material': p['material'], 'volume_l': round(vv * 1000, 3), 'mass_kg': round(vv * dens(p['material']), 3)})
for f in fast_rec:
  vv = sum(vol(o) for o in fast_objs[f['joint']]); f['mass_kg'] = round(vv * dens(f['material']), 4)
for fe in A.get('features', []): feat(fe['name'], fe['kind'], v(fe['at']), **{k_: v_ for k_, v_ in fe.items() if k_ not in ('name', 'kind', 'at')})
for u in A.get('uses', []): USE.append((u['kind'], *u['at']))
ASM_REPORT = {'parts': bom, 'fasteners': fast_rec, 'motion': motion_rep, 'issues': issues, 'verdict': 'PASS' if not issues else 'FIX',
              'n_parts': len(bom), 'n_fasteners': sum(f['objects'] > 0 for f in fast_rec), 'mass_kg': round(sum(b['mass_kg'] for b in bom) + sum(f['mass_kg'] for f in fast_rec), 3)}
print('ASSEMBLY', ASM_REPORT['verdict'], ASM_REPORT['n_parts'], 'parts', ASM_REPORT['n_fasteners'], 'fasteners', '; '.join(issues[:6]))
