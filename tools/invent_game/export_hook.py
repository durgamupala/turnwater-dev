# Runs inside tools/pipes/invent/craft.py (its CRAFT_PLANT hook), right after assembly.py has built and checked the
# invention and before anything is baked. Writes the shapes only: one mesh per stuff (and per turning part), material
# name = the engine's own stuff name, UVs in metres. The game dresses every stuff from one shared set of photo scans,
# so an invention costs kilobytes and a new one needs no new pictures. Then it stops craft.py: no bake.
import os as _o, json as _j, collections as _c, mathutils.noise
out_ = _o.environ['INVENT_GAME_OUT']; rep_ = ASM_REPORT
stuff_ = {p['id']: p['material'] for p in A['parts']}; stuff_.update({'fastener:' + f['joint']: f['material'] for f in rep_['fasteners']})
moving_ = {}; pivots_ = []   # joints that turn: the parts on the moving side get a node of their own, set at the pivot
for j_, m_ in zip([j for j in A['joints'] if j.get('moves')], rep_['motion']):
  if set(m_['moving_parts']) & set(moving_): continue
  k_ = len(pivots_)
  for i_ in m_['moving_parts']: moving_[i_] = k_
  for f_ in A['joints']:
    if f_ is not j_ and f_['a'] in m_['moving_parts'] and f_['b'] in m_['moving_parts']: moving_['fastener:' + f_['id']] = k_
  pivots_.append({'node': 'turn%d' % k_, 'at': [float(x) for x in j_['at']], 'axis': [float(x) for x in v(j_.get('axis', (0, 1, 0))).normalized()], 'range_deg': m_['range_deg']})
bpy.context.view_layer.update()
def round_lump(o, seed):   # a lump is a gathered, hand-shaped thing, not a sawn box: its corners draw in, its faces stay where the joints were checked
  bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
  bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=3 if len(bm.faces) < 40 else 1, use_grid_fill=True); C = [x.co for x in bm.verts]
  lo = V3([min(c[i] for c in C) for i in range(3)]); hi = V3([max(c[i] for c in C) for i in range(3)]); c = (lo + hi) / 2; h = (hi - lo) / 2
  for x in bm.verts:
    q = V3([(x.co[i] - c[i]) / max(h[i], 1e-6) for i in range(3)]); n4 = sum(abs(e) ** 4 for e in q) ** 0.25 or 1.0; m = max(abs(e) for e in q)
    k = (1 - 0.8 * (1 - m / n4)) * (1 - 0.035 * (1 + mathutils.noise.noise(q * 2.3 + V3((seed, 0, 0)))) * min(1.0, (n4 - m) * 6)); x.co = c + V3([q[i] * k * h[i] for i in range(3)])
  bm.to_mesh(o.data); bm.free()
groups_ = _c.defaultdict(list); lost_ = []; form_ = {p['id']: (p.get('form') or p['shape']) for p in A['parts']}; ext_ = {}
for o in parts:
  if o.type != 'MESH' or not len(o.data.polygons): continue
  pid = o.get('asm_part'); st_ = stuff_.get(pid)
  if st_ is None: lost_.append(str(pid)); continue
  if form_.get(pid) == 'lump' and len(o.data.polygons) < 400: round_lump(o, len(groups_) * 1.7)
  groups_[(moving_.get(pid, -1), st_)].append(o)
  if pid in form_:
    e_ = ext_.setdefault(pid, [[1e9] * 3, [-1e9] * 3])
    for x in o.data.vertices:
      q_ = o.matrix_world @ x.co
      for i in range(3): e_[0][i] = min(e_[0][i], q_[i]); e_[1][i] = max(e_[1][i], q_[i])
if lost_: raise SystemExit('INVENT_GAME parts with no stuff: %s' % lost_)
keep_ = []; roots_ = {}
for k_, pv in enumerate(pivots_):
  e = bpy.data.objects.new(pv['node'], None); bpy.context.collection.objects.link(e); e.location = pv['at']; roots_[k_] = e; keep_.append(e)
tris_ = 0; lo_ = [1e9] * 3; hi_ = [-1e9] * 3
for (mv_, st_), os_ in sorted(groups_.items()):
  me = bpy.data.meshes.new(st_); bm = bmesh.new(); uvw = bm.loops.layers.uv.new('UVMap')
  for o in os_:
    src = o.data; ul = src.uv_layers.get('src') or (src.uv_layers[0] if src.uv_layers else None)
    vs = [bm.verts.new(o.matrix_world @ x.co) for x in src.vertices]; flip = o.matrix_world.determinant() < 0
    for p in src.polygons:
      li = list(p.loop_indices); li = li[::-1] if flip else li
      try: f = bm.faces.new([vs[src.loops[l].vertex_index] for l in li])
      except ValueError: continue   # the same face twice
      f.smooth = True
      if ul:
        for l, q in zip(f.loops, li): l[uvw].uv = ul.data[q].uv
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  for e in bm.edges: e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(3.2) < 0.7   # round stays round, an edge stays an edge
  bmesh.ops.triangulate(bm, faces=bm.faces)
  for x in bm.verts:
    for i in range(3): lo_[i] = min(lo_[i], x.co[i]); hi_[i] = max(hi_[i], x.co[i])
  at_ = v(pivots_[mv_]['at']) if mv_ >= 0 else V3((0, 0, 0))
  for x in bm.verts: x.co -= at_
  tris_ += len(bm.faces); bm.to_mesh(me); bm.free()
  m = bpy.data.materials.get('stuff:' + st_) or bpy.data.materials.new('stuff:' + st_); me.materials.append(m)
  n = bpy.data.objects.new('%s%s' % (st_, '' if mv_ < 0 else '_t%d' % mv_), me); bpy.context.collection.objects.link(n); keep_.append(n)
  if mv_ >= 0: n.parent = roots_[mv_]
for o in list(bpy.data.objects):
  if o not in keep_: bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.export_scene.gltf(filepath=out_ + '.glb', export_format='GLB', export_materials='EXPORT', export_image_format='NONE', export_yup=True, export_apply=False)
# where each part ended up, so a flame sits on the fuel and bubbles rise from the metal
yup_ = lambda q: [round(q[0], 4), round(q[2], 4), round(-q[1], 4)]
def box_y(a_, b_): p, q = yup_(a_), yup_(b_); return [[min(p[i], q[i]) for i in range(3)], [max(p[i], q[i]) for i in range(3)]]
_j.dump({'verdict': rep_['verdict'], 'issues': rep_['issues'], 'tris': tris_, 'stuffs': sorted({s for _, s in groups_}), 'ground': round(rep_.get('planted_m') or 0, 3),
         'parts': [{'stuff': stuff_[i], 'form': form_[i], 'box': box_y(*e)} for i, e in ext_.items()], 'box': box_y(lo_, hi_), 'turns': [dict(p, at=yup_(p['at']), axis=yup_(p['axis'])) for p in pivots_]}, open(out_ + '.json', 'w'))
print('INVENT_GAME', rep_['verdict'], tris_, 'triangles'); sys.stdout.flush(); _o._exit(0)
