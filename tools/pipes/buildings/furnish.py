# Furnish a building: put household-pipeline items into the building's item slots (empties slot_N_<kind>, tw use
# 'slot'). Each item keeps its real size (never scaled to fit); an item larger than its slot is reported and left
# out. Items' fronts are taken to face local -Y (household pipeline convention, FRONT env to change); the slot's
# 'face' is the side a person uses, so the item turns to face it. Items stacked 'on' another slot (coffee machine on
# the counter, lamp on the side table) sit on the host's top (slot tw 'on' + its z).
#   blender -b -P furnish.py -- BUILDING.glb ITEMDIR OUT.glb
# ITEMDIR holds <kind>.glb (or ALIAS env 'kind=file,kind=file'). Writes OUT.furnish.json.
import bpy, sys, os, json, math
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; IN, DIR, OUT = A[0], A[1], A[2]
TURN = {k: float(v) for k, v in (x.split('=') for x in os.environ.get('ITEM_TURN', '').split(',') if '=' in x)}   # kind=deg: items modelled facing another way (works printing press faces +Y)
ALIAS = dict(x.split('=') for x in os.environ.get('ALIAS', '').split(',') if '=' in x)
FLAT_ = {'rug', 'hide_rug'}; RUG_LIFT = float(os.environ.get('RUG_LIFT', '0.003'))   # plan.FLAT: lie on the floor
FRONT = float(os.environ.get('FRONT', '-90'))   # item front direction in degrees (atan2 of the local front vector)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN); sc = bpy.context.scene
def tw(o):
  v = o.get('tw'); return json.loads(v) if isinstance(v, str) else None
FACE = {'+x': 0.0, '+y': 90.0, '-x': 180.0, '-y': -90.0, 'all': -90.0}
slots = [(o, tw(o)) for o in list(sc.objects) if tw(o) and tw(o).get('use') == 'slot']
root = next(o for o in sc.objects if tw(o) and tw(o).get('kind') == 'building')
rep = []; tops = {}; PROTO = {}; PW = {}; BB = {}; PH = {}; BUSY = {}; PS = {}
for o, t in sorted(slots, key=lambda s: 1 if s[1].get('on') else 0):
  kind = t['holds']; nm_ = ALIAS.get(kind, kind); f = next((p for p in (os.path.join(DIR, nm_), os.path.join(DIR, nm_ + '.glb'), os.path.join(DIR, nm_ + '_bl.glb')) if os.path.isfile(p)), os.path.join(DIR, nm_ + '.glb'))
  if t.get('on') and t['on'] not in tops: rep.append({'slot': o.name, 'kind': kind, 'placed': False, 'why': 'host %s not placed' % t['on']}); continue
  if not os.path.exists(f): rep.append({'slot': o.name, 'kind': kind, 'placed': False, 'why': 'no item glb'}); continue
  if f not in PROTO:   # import each item glb once; later slots get linked copies (13 Dec: 712 slots x ~16 s imports in a growing scene timed out the Highward tower)
    before = set(sc.objects); bpy.ops.import_scene.gltf(filepath=f); new = [x for x in sc.objects if x not in before]
    for x in [x for x in new if x.type == 'MESH' and ('_LOD1' in x.name or '_LOD2' in x.name)]: new.remove(x); bpy.data.objects.remove(x)   # the building keeps LOD0 only
    PROTO[f] = new; PW[f] = {x: x.matrix_world.copy() for x in new}
    pts = [PW[f][x] @ Vector(c) for x in new if x.type == 'MESH' for c in x.bound_box]   # bounds in the import pose, shared by every copy
    BB[f] = (Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])) if pts else None
    # 13 Dec bld30: things set ON a host sit on its 'place' surface (root tw uses height), not its bounding top: the dining
    # table's 0.86 m bound includes its glasses, so the runner and fruit bowl floated 11 cm above the top
    ph_ = [u.get('height') for x in new for u in ((tw(x) or {}).get('uses') or []) if isinstance(u, dict) and u.get('use') == 'place' and u.get('height')]
    PH[f] = max(ph_) if ph_ else None
    # 15 Dec more rooms: spots for things set ON a host come from its 'place' surface, not its bounds: the low table's
    # 1.52 m bound includes the water skin laid on the floor beside it, and an oil lamp set over the skin floated 17 cm
    su_ = next((u.get('surface') for x in new for u in ((tw(x) or {}).get('uses') or []) if isinstance(u, dict) and u.get('use') == 'place' and u.get('surface')), None)
    pe_ = next((x for x in new if x.type == 'EMPTY' and x.name.split('.')[0].endswith('use_place')), None)
    PS[f] = (PW[f][pe_].translation.copy(), su_) if su_ and pe_ is not None and os.environ.get('HOST_SURFACE', '1') != '0' else None
  else:   # linked duplicates (mesh data, materials, images shared) of the first import, in its pose before placement
    mp = {}
    for x in PROTO[f]: c = x.copy(); sc.collection.objects.link(c); mp[x] = c   # copy() keeps tw extras, local basis, parent inverse
    for x, c in mp.items():
      if x.parent in mp: c.parent = mp[x.parent]
      else: c.parent = None; c.matrix_parent_inverse.identity(); c.matrix_world = PW[f][x]
    new = list(mp.values())
  tops_ = [x for x in new if x.parent is None or x.parent not in new]
  grp = bpy.data.objects.new('item_%s_%s' % (kind, o.name), None); sc.collection.objects.link(grp)
  for x in tops_: x.parent = grp
  if BB[f] is None: rep.append({'slot': o.name, 'kind': kind, 'placed': False, 'why': 'empty glb'}); continue
  lo, hi = BB[f]   # no view_layer.update() per slot: it re-evaluates the whole scene, so the loop went quadratic (~1 s a slot at 11k objects)
  ctr = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
  ang = math.radians(FACE.get(t.get('face', 'all'), -90.0) - FRONT)
  if t.get('face', 'all') == 'all':   # free-standing (tables): long side along the slot's long side
    ang = 0.0 if ((hi.x - lo.x) >= (hi.y - lo.y)) == (t['size'][0] >= t['size'][1]) else math.pi / 2
  ang += math.radians(TURN.get(kind, 0.0))
  wd = (hi - lo); w_, d_ = (wd.x, wd.y)
  rw, rd = (abs(w_ * math.cos(ang)) + abs(d_ * math.sin(ang)), abs(w_ * math.sin(ang)) + abs(d_ * math.cos(ang)))
  sw, sd, sh = t['size']; fits = rw <= sw + 0.08 and rd <= sd + 0.08 and wd.z <= sh + 0.15
  z0 = o.matrix_world.translation.z
  if t.get('on'):   # its own host: the one of that kind under it (13 Dec: tops was keyed by kind, so every lamp sat at the LAST side table's height, floor-0 lamps floated on floor 1)
    p_ = o.matrix_world.translation; hs_ = [h_ for h_ in tops.get(t['on'], []) if abs(h_[0] - p_.x) <= h_[2] / 2 + 0.05 and abs(h_[1] - p_.y) <= h_[3] / 2 + 0.05]
    if hs_: z0 = min(hs_, key=lambda h_: abs(h_[4] - p_.z))[4]
  off_ = Vector((0, 0, 0))
  if t.get('face', 'all') in ('+x', '+y', '-x', '-y') and not t.get('on') and t.get('mount') != 'wall':   # 6 mm off the wall it backs onto: a strap or back panel flush with the plaster shares its plane (renders black; copper workshop chest 12 Dec)
    fa_ = math.radians(FACE[t['face']]); off_ = Vector((math.cos(fa_), math.sin(fa_), 0)) * float(os.environ.get('WALL_GAP', '0.006'))
  if kind in FLAT_: z0 += RUG_LIFT   # 15 Dec: a rug's underside on the floor plane z-fights (world_rules surfaces: 10-20 coplanar pairs per rug)
  at_ = Vector((o.matrix_world.translation.x, o.matrix_world.translation.y, z0)) + off_
  host_ = min(hs_, key=lambda h_: abs(h_[4] - o.matrix_world.translation.z)) if t.get('on') and hs_ else None
  if host_ is not None:   # 15 Dec sparse rooms: hosts come dressed (trestle table: cups, jug, loaf, trencher; shop counter: scale,
    # cash box, jars): a bowl set ON the slot's spot cut 3-4 cm into them. Move it to the nearest free spot on the host's
    # top (its own dressing and things already set there count as taken), or leave it out when the top is full.
    hx_, hy_, hw_, hd_ = host_[5] if len(host_) > 5 else host_[:4]; taken_ = BUSY.setdefault(id(host_), [])
    def free_(cx_, cy_): return all(cx_ + rw / 2 + 0.01 <= a_ or cx_ - rw / 2 - 0.01 >= c_ or cy_ + rd / 2 + 0.01 <= b_ or cy_ - rd / 2 - 0.01 >= d_ for a_, b_, c_, d_ in taken_)
    def span_(c_, h_, r_): return [c_ + k_ * 0.04 for k_ in range(-60, 61) if abs(c_ + k_ * 0.04 - c_) <= max(0.0, h_ / 2 - r_ / 2 - 0.01)] or [c_]
    cands_ = sorted(((x_, y_) for x_ in span_(hx_, hw_, rw) for y_ in span_(hy_, hd_, rd)), key=lambda q_: (q_[0] - at_.x) ** 2 + (q_[1] - at_.y) ** 2)
    spot_ = next((q_ for q_ in cands_ if free_(*q_)), None)
    if spot_ is None:
      rep.append({'slot': o.name, 'kind': kind, 'placed': False, 'why': 'no free spot on its %s' % t['on']})
      for x_ in [grp] + list(grp.children_recursive): sc.collection.objects.unlink(x_)   # kept in bpy.data (later copies of a first import still copy it), left out of the export
      continue
    at_ = Vector((spot_[0], spot_[1], z0)); taken_.append((spot_[0] - rw / 2, spot_[1] - rd / 2, spot_[0] + rw / 2, spot_[1] + rd / 2))
  W_ = Matrix.Translation(at_) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Translation(-ctr); grp.matrix_world = W_
  grp.parent = root; grp.matrix_parent_inverse = root.matrix_world.inverted()
  ent_ = (o.matrix_world.translation.x, o.matrix_world.translation.y, rw, rd, z0 + (PH[f] - lo.z if PH.get(f) and PH[f] - lo.z <= wd.z + 1e-3 else wd.z))
  if PS.get(f):   # the place surface in the world: centre through the item's pose, size turned with it
    c_ = W_ @ PS[f][0]; sx_, sy_ = PS[f][1][0], PS[f][1][1]
    ent_ = ent_ + ((c_.x, c_.y, abs(sx_ * math.cos(ang)) + abs(sy_ * math.sin(ang)), abs(sx_ * math.sin(ang)) + abs(sy_ * math.cos(ang))),)
  tops.setdefault(kind, []).append(ent_)
  if PH.get(f):   # what already stands on this host's place surface (its own dressing), as world rects on the top
    bs_ = []
    for x in PROTO[f]:
      if x.type != 'MESH': continue
      cs_ = [PW[f][x] @ Vector(c) for c in x.bound_box]
      if min(c.z for c in cs_) < PH[f] - 0.02: continue
      ws_ = [W_ @ c for c in cs_]; bs_.append((min(c.x for c in ws_), min(c.y for c in ws_), max(c.x for c in ws_), max(c.y for c in ws_)))
    BUSY[id(ent_)] = bs_
  rep.append({'slot': o.name, 'kind': kind, 'placed': True, 'fits_slot': fits, 'item_size': [round(rw, 2), round(rd, 2), round(wd.z, 2)], 'slot_size': t['size']})
for x in sc.objects: x.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True, export_vertex_color='ACTIVE')
json.dump(rep, open(OUT.replace('.glb', '.furnish.json'), 'w'), indent=1)
print('FURNISH', sum(r['placed'] for r in rep), 'of', len(rep), 'placed;', sum(1 for r in rep if r.get('placed') and not r.get('fits_slot')), 'oversize')
