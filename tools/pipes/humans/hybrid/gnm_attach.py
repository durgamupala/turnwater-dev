# Track G: put the fitted GNM head (gnm_head.py) on the rigged hybrid body in place of its MakeHuman head.
# The GNM head was fitted in the body's own rest space, so it drops straight in: body faces above the GNM neck cut
# (and inside the head) go, every GNM vertex takes the skin weights of the nearest body vertex (head -> Head,
# neck stub -> the body's own neck blend), and the GNM skin texture rides along. Optional hair glb is bound too.
#   blender -b -P gnm_attach.py -- BODY_bl.glb GNM_HEAD.glb OUT_bl.glb [HAIR_bl.glb]
import bpy, bmesh, sys, json
import numpy as np
from mathutils.kdtree import KDTree
A = sys.argv[sys.argv.index('--') + 1:]; BODY, HEAD, OUT = A[:3]; HAIR = A[3] if len(A) > 3 else ''
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=BODY); mine = set(bpy.data.objects)
for o in [o for o in list(mine) if o.type == 'MESH' and len(o.data.vertices) < 200]: mine.discard(o); bpy.data.objects.remove(o, do_unlink=True)
arm = [o for o in mine if o.type == 'ARMATURE'][0]; body = max([o for o in mine if o.type == 'MESH'], key=lambda o: len(o.data.vertices))
bpy.ops.import_scene.gltf(filepath=HEAD); new = [o for o in bpy.data.objects if o not in mine]
head = max([o for o in new if o.type == 'MESH'], key=lambda o: len(o.data.vertices))
for o in new:
  if o != head: bpy.data.objects.remove(o, do_unlink=True)
bpy.context.view_layer.objects.active = head
for o in bpy.data.objects: o.select_set(o == head)
# bake the object transform into the mesh AND every expression key by hand (transform_apply refuses meshes with shape keys)
M_ = head.matrix_world.copy()
if head.data.shape_keys:
  for kb in head.data.shape_keys.key_blocks:
    for d_ in kb.data: d_.co = M_ @ d_.co
for v in head.data.vertices: v.co = M_ @ v.co
head.matrix_world = M_.__class__.Identity(4)
KEYS = [kb.name for kb in head.data.shape_keys.key_blocks[1:]] if head.data.shape_keys else []
# drop GNM loose vertices (the bust below the cut is kept as unconnected points by gnm_head.py)
bm = bmesh.new(); bm.from_mesh(head.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bm.to_mesh(head.data); bm.free()
Mb = np.array(body.matrix_world); PB = (Mb @ np.c_[np.array([v.co[:] for v in body.data.vertices]), np.ones(len(body.data.vertices))].T).T[:, :3]
PH = np.array([v.co[:] for v in head.data.vertices])
gi = {g.index: g.name for g in body.vertex_groups}
wH = np.array([max([g.weight for g in v.groups if gi.get(g.group) == 'Head'] or [0]) for v in body.data.vertices])
eyem = [i for i, m in enumerate(body.data.materials) if m and 'eye' in m.name.lower()]
cut = float(np.percentile(PH[:, 2], 1.5)) + 0.015   # just above the bottom of the GNM neck stub: the seam hides under its rim
ctr = PH.mean(0); rad = np.linalg.norm(PH - ctr, axis=1).max()
rm = set(i for i, v in enumerate(PB) if v[2] > cut and np.linalg.norm(v - ctr) < rad * 1.05 and (wH[i] > 0.05 or v[2] > cut + 0.03))
# blend the GNM neck stub onto the body's own neck: a parametric (B) neck is thinner than the scan-fitted D neck the
# head was cut for, and the stub's rim stood out as a jagged collar (13 Dec B+G test). Bottom 3 cm eased onto the
# original body surface (+0.5 mm), same offset on every expression key.
from mathutils.bvhtree import BVHTree
from mathutils import Vector
bvb = BVHTree.FromPolygons([Vector(p) for p in PB], [list(p.vertices) for p in body.data.polygons])
z0 = float(PH[:, 2].min()); BAND = 0.03; n_blend = 0
kbs = head.data.shape_keys.key_blocks if head.data.shape_keys else []
# band = distance from the stub's own open rim (a tilted head puts the back rim far above the lowest point: a flap
# stood out at the back of tall30f's neck, 13 Dec)
ec = {}
for p_ in head.data.polygons:
  for e in p_.edge_keys: ec[e] = ec.get(e, 0) + 1
bnd = [e for e, c in ec.items() if c == 1]; adj = {}
for a_, b_ in bnd: adj.setdefault(a_, []).append(b_); adj.setdefault(b_, []).append(a_)
st = [min(adj, key=lambda v: PH[v, 2])]; rim = set(st)   # only the neck loop (the mouth/eye openings are boundaries too)
while st:
  for u in adj[st.pop()]:
    if u not in rim: rim.add(u); st.append(u)
rim = sorted(rim)
krim = KDTree(len(rim)); [krim.insert(PH[v], k) for k, v in enumerate(rim)]; krim.balance()
for i, p in enumerate(PH):
  if p[2] > z0 + 0.12: continue
  t = min(krim.find(p)[2], p[2] - z0) / BAND   # height band (front, sides) or distance from the rim (tilted back)
  if t >= 1: continue
  loc, nrm, fi, d = bvb.find_nearest(Vector(p))
  if loc is None or d > 0.08: continue
  w = 1 - t * t * (3 - 2 * t); off = 0.0005 if t > 0.3 else -0.0015 + 0.002 * t / 0.3   # rim's stair-stepped edge dips 1.5 mm under the body skin
  dv = (loc + nrm * off - Vector(p)) * w
  head.data.vertices[i].co += dv
  for kb in kbs: kb.data[i].co += dv
  n_blend += 1
PH = np.array([v.co[:] for v in head.data.vertices])
print('NECK_BLEND', n_blend)
bm = bmesh.new(); bm.from_mesh(body.data); bm.faces.ensure_lookup_table()
dead = [f for f in bm.faces if f.material_index in eyem or all(v.index in rm for v in f.verts)]
n_dead = len(dead); bmesh.ops.delete(bm, geom=dead, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bm.to_mesh(body.data); bm.free()
# tuck the body's cut edge (and any body skin overlapping the stub) 2 mm UNDER the GNM neck: where the body neck
# is wider than the stub it poked out as dark slits under the chin (13 Dec heavy45m)
hbv = BVHTree.FromPolygons([Vector(p) for p in PH], [list(p.vertices) for p in head.data.polygons])
Mbi = body.matrix_world.inverted(); Mbm = body.matrix_world; n_tuck = 0
bkb = body.data.shape_keys.key_blocks if body.data.shape_keys else []
for v in body.data.vertices:
  w_ = Mbm @ v.co
  if w_.z < z0 + 0.012 or krim.find(w_)[2] < 0.012: continue   # leave the band where the stub rim sinks under the body skin
  loc, nrm, fi, d = hbv.find_nearest(w_)
  if loc is None or d > 0.03 or (w_ - loc).dot(nrm) < -0.002: continue
  dl = (Mbi @ (loc - nrm * 0.002)) - v.co; v.co += dl; n_tuck += 1
  for kb in bkb: kb.data[v.index].co += dl
print('NECK_TUCK', n_tuck)
# weights for the head from the nearest (remaining + original) body skin
kd = KDTree(len(PB)); [kd.insert(p, i) for i, p in enumerate(PB)]; kd.balance()
bpy.ops.import_scene.gltf(filepath=BODY); ref = max([o for o in bpy.data.objects if o.type == 'MESH' and o not in (body, head)], key=lambda o: len(o.data.vertices))
rgi = {g.index: g.name for g in ref.vertex_groups}; RW = [{rgi[g.group]: g.weight for g in v.groups} for v in ref.data.vertices]
for o in [o for o in bpy.data.objects if o not in (body, head, arm) and o not in mine]: bpy.data.objects.remove(o, do_unlink=True)
head.vertex_groups.clear(); groups = {}
for i, p in enumerate(PH):
  near = kd.find_n(p, 4); tot = {}
  for co, j, d in near:
    w = 1.0 / max(d, 1e-4)
    for g, x in RW[j].items(): tot[g] = tot.get(g, 0) + w * x
  s = sum(tot.values()) or 1
  for g, x in tot.items():
    if x / s < 0.01: continue
    if g not in groups: groups[g] = head.vertex_groups.new(name=g)
    groups[g].add([i], x / s, 'REPLACE')
# one skin object (body + GNM head): wear/make.py and outfit.py take the LARGEST mesh as the body, and the 17k-vertex
# head alone outnumbers the headless body (13 Dec)
mb_ = body.matrix_world.copy(); bi = mb_.inverted()
if head.data.shape_keys:
  for kb in head.data.shape_keys.key_blocks:
    for d_ in kb.data: d_.co = bi @ d_.co
for v in head.data.vertices: v.co = bi @ v.co
head.matrix_world = mb_
for o in bpy.data.objects: o.select_set(o in (body, head))
bpy.context.view_layer.objects.active = body; bpy.ops.object.join(); head = body
n_h = 0; springs = 0
if HAIR:
  b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=HAIR); hn = [o for o in bpy.data.objects if o not in b0]
  nb = len(body.data.vertices)
  harm = next((o for o in hn if o.type == 'ARMATURE' and any(b.name.startswith('hair_c') for b in o.data.bones)), None)
  if harm is not None and any(b.name not in harm.data.bones for b in arm.data.bones): harm = None   # must hold the whole body skeleton
  if harm is not None:
    # spring hair (scan_hair.py / groom chains): its armature = the body skeleton + hair_cK_J chains + tw_springs extras.
    # Rebinding the hair to Head (as before) dropped the chains -> no air movement on the winner (13 Dec). The whole
    # figure moves onto the hair armature instead; same bone names, so body weights stay valid.
    springs = sum(b.name.startswith('hair_c') for b in harm.data.bones)
    for o in list(bpy.data.objects):
      if o.type == 'MESH' and o not in hn:
        for m in o.modifiers:
          if m.type == 'ARMATURE' and m.object == arm: m.object = harm
        if o.parent == arm: mw = o.matrix_world.copy(); o.parent = harm; o.matrix_world = mw
    for k in arm.keys():
      if k not in harm.keys(): harm[k] = arm[k]   # keep body extras (tw.pelvis_scale ...)
    bpy.data.objects.remove(arm, do_unlink=True); arm = harm
  for o in hn:
    if o.type == 'MESH' and len(o.data.vertices) >= 200 and abs(len(o.data.vertices) - len(RW)) > 0.02 * len(RW):   # not the hair file's copy of the body
      mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
      for m in list(o.modifiers): o.modifiers.remove(m)
      # the GNM skull is not the hybrid scalp the hair was groomed on: push hair that is inside / on the GNM head out to 2.5 mm
      from mathutils.bvhtree import BVHTree
      hb = BVHTree.FromPolygons([v.co for v in head.data.vertices], [list(p.vertices) for p in head.data.polygons])
      Mo = o.matrix_world; Mi = Mo.inverted(); moved = 0
      for v in o.data.vertices:
        w_ = Mo @ v.co; loc, nrm, fi, d = hb.find_nearest(w_)
        if loc is None or d > 0.04: continue
        if (w_ - loc).dot(nrm) < 0.0025: v.co = Mi @ (loc + nrm * 0.0025); moved += 1
      print('HAIR_PUSHED', moved)
      if not springs:
        o.vertex_groups.clear(); g = o.vertex_groups.new(name='Head'); g.add(list(range(len(o.data.vertices))), 1.0, 'REPLACE')
      o.parent = arm; o.matrix_parent_inverse = arm.matrix_world.inverted(); m_ = o.modifiers.new('Armature', 'ARMATURE'); m_.object = arm; n_h += 1
    elif o.type == 'MESH' or (o.type != 'ARMATURE') or o != arm: bpy.data.objects.remove(o, do_unlink=True)
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True, export_animations=False, export_morph=True)
# dress copy (wear/make.py + outfit.py take the LARGEST mesh as the body; scan hair 34.7k verts > body 27.6k): hair
# decimated below body size in <OUT>_dress, the main glb keeps the full hair (decimating it there left holes, 14 Dec)
big = [o for o in bpy.data.objects if o.type == 'MESH' and o != body and len(o.data.vertices) > 0.85 * len(body.data.vertices)]
if big:
  for o in big:
    bpy.context.view_layer.objects.active = o; arm_m = [m for m in o.modifiers if m.type == 'ARMATURE']
    dm = o.modifiers.new('dec', 'DECIMATE'); dm.ratio = 0.55 * len(body.data.vertices) / len(o.data.vertices)
    while o.modifiers[0].name != 'dec': bpy.ops.object.modifier_move_up(modifier='dec')
    bpy.ops.object.modifier_apply(modifier='dec')
  for o in bpy.data.objects: o.select_set(True)
  bpy.ops.export_scene.gltf(filepath=OUT.replace('_bl.glb', '_dress_bl.glb') if OUT.endswith('_bl.glb') else OUT[:-4] + '_dress.glb', export_format='GLB', use_selection=True, export_extras=True, export_animations=False, export_morph=True)
  print('GNM_ATTACH_DRESS', len(big))
print('GNM_ATTACH', OUT, json.dumps({'body_faces_removed': n_dead, 'skin_verts': len(body.data.vertices), 'cut_z': round(cut, 3), 'head_verts': len(PH), 'groups': len(groups), 'hair': n_h, 'spring_bones': springs, 'morphs': [k.name for k in body.data.shape_keys.key_blocks[1:]] if body.data.shape_keys else []}))
