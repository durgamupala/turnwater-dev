# Era I Ama for the game: the hair thread's shell figure (hair shell/locks/band, lashes) + the people thread's dressed rig
# (hide garments + D body underneath). Scan faces of the shell figure that the dressed rig dropped (old tee/jeans/sneakers)
# are removed (a face survives when a dressed scan face centre lies within MATCH_MM); hair materials always stay. Garments
# and the D body are re-bound to the shell figure's armature. The old backing body is kept only above the collar.
#   env HAND_KEEP .15 keeps the scan hands (hand+finger weight) and drops the D-body hand (DHAND_CUT .5): no doubled fingers
#   env NECK_KEEP_CM (e.g. 14) + CLSNPY (2K class map .npy) keep the scan's own neck skin; BACK_KEEP_CM backing cut
#   blender -b -P compose_dressed.py -- FIG_SHELL.glb DRESSED.glb LM3D.json OUT.glb
import bpy, sys, os, json
import numpy as np
from mathutils.kdtree import KDTree
A = sys.argv[sys.argv.index('--') + 1:]; FIG, DR, LM, OUT = A[:4]; E = lambda k, d: os.environ.get(k, d)
L3 = np.array([p if p is not None else [np.nan] * 3 for p in json.load(open(LM))]); chin = L3[152]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=FIG)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); fig = set(bpy.data.objects)
so = next(o for o in fig if o.type == 'MESH' and o.name.endswith('_scan'))
bpy.ops.import_scene.gltf(filepath=DR); new = [o for o in bpy.data.objects if o not in fig]
ds = next(o for o in new if o.type == 'MESH' and o.name.startswith('ama_scan'))
Md = np.array(ds.matrix_world); kd = KDTree(len(ds.data.polygons))
for p in ds.data.polygons: kd.insert(Md[:3, :3] @ np.array(p.center) + Md[:3, 3], p.index)
kd.balance()
import bmesh
hair = [i for i, m in enumerate(so.data.materials) if m and m.name.split('.')[0] in ('hair_shell', 'hair_lock', 'era_band')]
Ms = np.array(so.matrix_world); bm = bmesh.new(); bm.from_mesh(so.data); dead = []; R = float(E('MATCH_MM', '3')) / 1000
# NECK_KEEP_CM: the dressed rig cuts the scan just under the jaw and shows its plain D-body neck (waxy, no pores).
# Keep the shell scan's own neck skin down to chin - NECK_KEEP_CM when its texel class (CLSNPY, 2K class map) is skin.
NK = float(E('NECK_KEEP_CM', '0')) / 100; cls = np.load(E('CLSNPY', '')) if E('CLSNPY', '') else None
uvl = bm.loops.layers.uv.active; keepneck = []
HK = float(E('HAND_KEEP', '0'))  # keep the scan's own hands (weight on hand+finger bones > HK); the D-body hand is dropped
HB = lambda n: n.startswith(('hand_', 'thumb_', 'index_', 'middle_', 'ring_', 'pinky_'))
def handw(obj, bmx):
  gi = {g.index for g in obj.vertex_groups if HB(g.name)}; dl = bmx.verts.layers.deform.active; w = {}
  for v in bmx.verts: w[v.index] = sum(x for k, x in v[dl].items() if k in gi) if dl else 0.0
  return w
hw = handw(so, bm) if HK else {}
def armw(obj, bmx):
  gi = {g.index for g in obj.vertex_groups if g.name.startswith(('lowerarm_', 'upperarm_'))}; dl = bmx.verts.layers.deform.active
  return {v.index: (sum(x for k, x in v[dl].items() if k in gi) if dl else 0.0) for v in bmx.verts}
aw = armw(so, bm) if HK else {}
FK = float(E('FOREARM_KEEP', '0'))  # keep the whole scan forearm skin (weight lowerarm+hand > FK): its ragged cut edge then sits inside the sleeve
def lw_(obj, bmx):
  gi = {g.index for g in obj.vertex_groups if g.name.startswith('lowerarm_') or HB(g.name)}; dl = bmx.verts.layers.deform.active
  return {v.index: (sum(x for k, x in v[dl].items() if k in gi) if dl else 0.0) for v in bmx.verts}
lw = lw_(so, bm) if FK else {}; keeparm = []
if HK: print('HANDW nonzero', sum(1 for x in hw.values() if x > 0.1), 'armw', sum(1 for x in aw.values() if x > 0.1), 'groups', len(so.vertex_groups), bm.verts.layers.deform.active)
def skin_face(f):
  if cls is None: return True
  u = np.mean([l[uvl].uv[0] for l in f.loops]); v = np.mean([l[uvl].uv[1] for l in f.loops]); H, W = cls.shape
  return cls[min(H - 1, max(0, int((1 - v) * H))), min(W - 1, max(0, int(u * W)))] in (0, 1, 2, 3, 8)
armcut = []
HT = float(E('HAIR_THROAT_CM', '0')) / 100  # shell hair faces in front of/under the jaw (grey glossy shards; coils carry the hair)
for f in bm.faces:
  if f.material_index in hair:
    c0 = Ms[:3, :3] @ np.array(f.calc_center_median()) + Ms[:3, 3]
    if c0[2] < chin[2] - float(E('HAIR_LOW_CM', '35')) / 100: dead.append(f); continue
    if abs(c0[0] - chin[0]) > float(E('HAIR_SIDE_CM', '24')) / 100: dead.append(f); continue  # 'hair' on the arms: black tears in the sleeves  # 'hair' faces at hip height: black holes in the skirt
    if HT and E('HAIR_LOCK_ONLY', '0') != '1' or (HT and so.data.materials[f.material_index].name.startswith('hair_lock')):
      c = Ms[:3, :3] @ np.array(f.calc_center_median()) + Ms[:3, 3]
      if c[2] < chin[2] + 0.015 and abs(c[0] - chin[0]) < HT and c[1] < chin[1] + float(E('HAIR_THROAT_BACK', '0.07')): dead.append(f)
    continue
  c = Ms[:3, :3] @ np.array(f.calc_center_median()) + Ms[:3, 3]
  if NK and kd.find(c)[2] <= R and abs(c[0] - chin[0]) < float(E('NECK_HALF_CM', '12')) / 100 and chin[2] - NK < c[2] < chin[2] + 0.02 and skin_face(f):
    keepneck.append(c)  # scan neck faces kept because a dressed face is near: still cut the D-body neck under them (waxy rings otherwise)
  if kd.find(c)[2] > R:
    if NK and abs(c[0] - chin[0]) < float(E('NECK_HALF_CM', '12')) / 100 and chin[2] - NK < c[2] < chin[2] + float(E('NECK_TOP_CM', '2')) / 100 and (skin_face(f) or c[2] > chin[2] - float(E('NECK_ANYCLS_CM', '0')) / 100): keepneck.append(c); continue
    if FK and np.mean([lw[v.index] for v in f.verts]) > FK and skin_face(f): keeparm.append(c); continue
    if HK:
      fh = np.mean([hw[v.index] for v in f.verts]); fa = np.mean([aw[v.index] for v in f.verts])
      # keep the scan hand, but not the forearm skin just above it (torn shards at the cuff; sleeve + D forearm cover it)
      if fh > HK and not (fh < float(E('SCAN_HAND_MIN', '0')) and fa > float(E('SCAN_ARM_MIN', '0.2'))): continue
    dead.append(f); continue
  if HK and E('ARM_CUT', '0') != '0' and np.mean([aw[v.index] for v in f.verts]) > float(E('ARM_CUT', '0')) and np.mean([hw[v.index] for v in f.verts]) < float(E('ARM_CUT_HAND', '.05')):
    armcut.append(f); dead.append(f); continue  # scan arm skin under the long sleeve pokes through it when the arms move (black tears, blue tee bits)
  if E('CLOTH_CUT', '0') == '1' and cls is not None and c[2] < chin[2] - float(E('CLOTH_TOP_CM', '3')) / 100 and not skin_face(f):
    dead.append(f); continue  # scan tee/jeans texels left under the garments: blue bits and torn shards at cuffs
  if HK and (c[2] < chin[2] - 0.15 or abs(c[0] - chin[0]) > 0.3) and np.mean([hw[v.index] for v in f.verts]) < float(E('SCAN_HAND_MIN', '0')) and np.mean([aw[v.index] for v in f.verts]) > 0.2:
    dead.append(f)  # scan forearm remnant next to the hand: torn shards at the cuff; the D-body forearm covers it
bmesh.ops.delete(bm, geom=dead, context='FACES')
FM = int(E('FRAG_MIN', '0'))  # drop small leftover scan islands below the neck (torn shards at wrists/cuffs)
if FM:
  import collections
  bm.verts.ensure_lookup_table(); key = {}
  for v in bm.verts: key[v.index] = tuple(np.round(np.array(v.co) / 0.0005).astype(int))
  par = {}
  def fnd(a):
    while par.setdefault(a, a) != a: par[a] = par[par[a]]; a = par[a]
    return a
  for f in bm.faces:
    ks = [key[v.index] for v in f.verts]
    for k2 in ks[1:]: par[fnd(ks[0])] = fnd(k2)
  comp = collections.defaultdict(list)
  for f in bm.faces:
    if f.material_index in hair: continue
    comp[fnd(key[f.verts[0].index])].append(f)
  frag = []
  for fs in comp.values():
    zc = np.mean([(Ms[:3, :3] @ np.array(f.calc_center_median()) + Ms[:3, 3])[2] for f in fs[:50]])
    if len(fs) < FM and zc < chin[2] - 0.15: frag += fs
  bmesh.ops.delete(bm, geom=frag, context='FACES'); print('FRAG_DROP', len(frag), 'faces in', sum(1 for fs in comp.values() if len(fs) < FM), 'small islands')
# WELD_W: the scan is unwelded; coincident vertices with different skin weights tear apart when posed (torn shreds at
# wrists/cuffs). Give every coincident group the same averaged weights.
if E('WELD_W', '1') == '1':
  import collections
  dl = bm.verts.layers.deform.active; grp = collections.defaultdict(list)
  for v in bm.verts: grp[tuple(np.round(np.array(v.co) / 0.0004).astype(int))].append(v)
  nfix = 0
  for vs in grp.values():
    if len(vs) < 2: continue
    acc = collections.Counter()
    for v in vs:
      for k, x in v[dl].items(): acc[k] += x / len(vs)
    if all(dict(v[dl].items()) == dict(vs[0][dl].items()) for v in vs[1:]): continue
    nfix += 1
    for v in vs:
      v[dl].clear()
      for k, x in acc.items():
        if x > 1e-4: v[dl][k] = x
  print('WELD_W groups_fixed', nfix)
bm.to_mesh(so.data); bm.free()
new = [o for o in new if o is not ds]; bpy.data.objects.remove(ds, do_unlink=True)
n = 0
for o in new:
  if o.type == 'MESH' and len(o.data.vertices) >= 100:
    mw = o.matrix_world.copy(); o.parent = arm; o.matrix_world = mw
    for m in o.modifiers:
      if m.type == 'ARMATURE': m.object = arm
    n += 1
  else: bpy.data.objects.remove(o, do_unlink=True)
if keepneck:  # drop D-body faces lying under the kept scan neck (else they z-fight / poke through)
  kn = KDTree(len(keepneck))
  for i, c in enumerate(keepneck): kn.insert(c, i)
  kn.balance(); db = next((o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('dress_body')), None)
  if db is not None:
    bm2 = bmesh.new(); bm2.from_mesh(db.data); Mdb = np.array(db.matrix_world); zlo = min(c[2] for c in keepneck) + 0.01
    gone = [f for f in bm2.faces if (lambda c: c[2] > zlo and kn.find(c)[2] < float(E('NECK_D_CM', '2.5')) / 100)(Mdb[:3, :3] @ np.array(f.calc_center_median()) + Mdb[:3, 3])]
    bmesh.ops.delete(bm2, geom=gone, context='FACES'); bm2.to_mesh(db.data); bm2.free(); print('NECK_KEEP', len(keepneck), 'dbody_cut', len(gone))
if FK and keeparm:  # drop D-body forearm faces under the kept scan forearm
  ka = KDTree(len(keeparm))
  for i, c in enumerate(keeparm): ka.insert(c, i)
  ka.balance(); db = next((o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('dress_body')), None)
  if db is not None:
    bm2 = bmesh.new(); bm2.from_mesh(db.data); Mdb = np.array(db.matrix_world)
    gone = [f for f in bm2.faces if ka.find(Mdb[:3, :3] @ np.array(f.calc_center_median()) + Mdb[:3, 3])[2] < float(E('ARM_D_CM', '2')) / 100]
    bmesh.ops.delete(bm2, geom=gone, context='FACES'); bm2.to_mesh(db.data); bm2.free(); print('FOREARM_KEEP', len(keeparm), 'dbody_cut', len(gone))
if E('HAIR_MATTE', '0') == '1':  # scan hair shell/locks under the coils: matte + darker (glossy grey low-poly shards otherwise)
  for m in so.data.materials:
    if m and m.name.split('.')[0] in ('hair_shell', 'hair_lock') and m.node_tree:
      b = next((nd for nd in m.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED'), None)
      if b:
        for l in list(b.inputs['Roughness'].links): m.node_tree.links.remove(l)
        b.inputs['Roughness'].default_value = 0.9
        if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = 0.15
        if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = 0.0
        if 'Sheen Weight' in b.inputs: b.inputs['Sheen Weight'].default_value = 0.0
import re as _re
if E('DROP_OBJ', ''):  # e.g. '_cuffband$' when wrist_wrap covers the wrist
  for o in [o for o in bpy.data.objects if o.type == 'MESH' and _re.search(E('DROP_OBJ', ''), o.name)]: print('DROP_OBJ', o.name); bpy.data.objects.remove(o)
for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.split('.')[0] in ('Cube', 'Icosphere')]:
  bpy.data.objects.remove(o, do_unlink=True)  # make.py helper meshes left in older dressed rigs / shells
if E('DBODY_RGB', ''):  # the D body under the garments renders near-white in gaps: give it Ama's skin colour (sRGB)
  rgb = [float(x) / 255 for x in E('DBODY_RGB', '').split(',')]
  for o in bpy.data.objects:
    if o.type == 'MESH' and o.name.startswith('dress_body'):
      for m in o.data.materials:
        b = next((nd for nd in m.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED'), None) if m and m.node_tree else None
        if b:
          for l in list(b.inputs['Base Color'].links): m.node_tree.links.remove(l)
          b.inputs['Base Color'].default_value = (rgb[0] ** 2.2, rgb[1] ** 2.2, rgb[2] ** 2.2, 1); b.inputs['Roughness'].default_value = float(E('DBODY_ROUGH', '0.62'))
          for nm in ('Subsurface Weight', 'Sheen Weight', 'Coat Weight', 'Specular IOR Level'):
            if nm in b.inputs: b.inputs[nm].default_value = 0.0 if nm != 'Specular IOR Level' else 0.35
          if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = 0.3
if HK:
  db = next((o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('dress_body')), None)
  if db is not None:
    bm3 = bmesh.new(); bm3.from_mesh(db.data); w3 = handw(db, bm3)
    gone = [f for f in bm3.faces if np.mean([w3[v.index] for v in f.verts]) > float(E('DHAND_CUT', '0.7'))]
    bmesh.ops.delete(bm3, geom=gone, context='FACES'); bm3.to_mesh(db.data); bm3.free(); print('HAND_KEEP dbody_hand_cut', len(gone))
bo = next((o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_back')), None)
if E('DROP_DRESSED_BACK', '1') == '1':
  for o in [o for o in bpy.data.objects if o.type == 'MESH' and '_back.' in o.name]: bpy.data.objects.remove(o, do_unlink=True)
if bo is not None:
  bm = bmesh.new(); bm.from_mesh(bo.data); Mb = np.array(bo.matrix_world); cz = chin[2] - float(E('BACK_KEEP_CM', '9')) / 100
  bmesh.ops.delete(bm, geom=[f for f in bm.faces if (Mb[:3, :3] @ np.array(f.calc_center_median()) + Mb[:3, 3])[2] < cz], context='FACES'); bm.to_mesh(bo.data); bm.free()
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_skins=True, export_animations=False, export_image_format='AUTO')
print('ARM_CUT faces', len(armcut)); print('COMPOSE', json.dumps({'scan_removed': len(dead), 'scan_left': len(so.data.polygons), 'garments': n, 'back_left': len(bo.data.polygons) if bo else 0}))
