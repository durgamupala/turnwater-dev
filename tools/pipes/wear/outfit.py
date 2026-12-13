# Outfit: several wearables on one body at once (layers), checked together and photographed.
#   blender -b -P outfit.py -- BODY_BL.glb MOTION.glb OUT_PREFIX ITEM_BL.glb [ITEM_BL.glb ...]
# Layer gate: in every clip frame, points of an OUTER layer (tw.layer higher) must not sit inside an INNER garment's
# solid (a belt inside the coat, a coat inside the mantle). Inside test = ray parity against the inner garment's closed
# shell (solidify makes each garment a closed skin). Prints LAYER <outer> <inner> share; pose sheet of the full outfit.
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; BODY, MOTION, OUT = A[:3]; ITEMS = A[3:]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
def imp(p):
  b = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p); return [o for o in bpy.data.objects if o not in b]
ob = imp(BODY); arm = next(o for o in ob if o.type == 'ARMATURE'); body = max((o for o in ob if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
extras = []   # hair, brows, eyes, top band of a textured people body (people thread humans3 D bodies, 13 Dec): kept, shot
for o in ob:
  if o in (arm, body): continue
  if o.type == 'MESH' and len(o.data.vertices) >= 200 and any(m.type == 'ARMATURE' for m in o.modifiers): extras.append(o); continue
  bpy.data.objects.remove(o, do_unlink=True)
garments = []
furs = []
for it in ITEMS:
  new = imp(it); a2 = next((o for o in new if o.type == 'ARMATURE'), None)
  for o in new:
    if o.type != 'MESH': continue
    tw = json.loads(o.get('tw', '{}')) if isinstance(o.get('tw'), str) else (o.get('tw') or {})
    if not tw: continue   # bone display shapes (Icosphere) and anything that isn't a wearable
    mw = o.matrix_world.copy(); o.parent = arm; o.matrix_world = mw
    for m in o.modifiers:
      if m.type == 'ARMATURE': m.object = arm
    if not any(m.type == 'ARMATURE' for m in o.modifiers): m = o.modifiers.new('arm', 'ARMATURE'); m.object = arm
    if tw.get('fur'): furs.append(o); continue   # fur shells (alpha strands) bend under an outer layer: shown, not layer-gated
    garments.append((o, int(tw.get('layer', 1)), tw.get('id') or o.name))
  for o in new:
    if o.type != 'MESH' or not (any(o is g for g, l, i in garments) or o in furs): bpy.data.objects.remove(o, do_unlink=True)
mo = imp(MOTION); acts = {a.name: a for a in bpy.data.actions}
for o in mo: bpy.data.objects.remove(o, do_unlink=True)
arm.animation_data_create()
def play(nm):
  a = next((x for n, x in acts.items() if n.startswith(nm)), None)
  if a:
    arm.animation_data.action = a
    if hasattr(a, 'slots') and len(a.slots): arm.animation_data.action_slot = a.slots[0]
  return a
def mesh_of(o):
  e = o.evaluated_get(dg); me = e.to_mesh(); W = o.matrix_world
  vs = [W @ v.co for v in me.vertices]; fs = [tuple(p.vertices) for p in me.polygons]; e.to_mesh_clear(); return vs, fs
def inside(bt, x):
  d = Vector((0.31, 0.17, 0.93)).normalized(); o = x + d * 1e-4; n = 0
  for _ in range(12):
    hit = bt.ray_cast(o, d, 3.0)
    if hit[0] is None: break
    n += 1; o = hit[0] + d * 1e-4
  return n % 2 == 1
DANGLE_CLIPS = {'Idle_Loop', 'Walk_Loop', 'Sprint_Loop', 'Walk_Carry_Loop', 'Idle_FoldArms_Loop', 'TreeChopping_Loop'}   # as make.py
CALM_CLIPS = {'Idle_Loop', 'Walk_Loop', 'Sitting_Idle_Loop', 'Idle_FoldArms_Loop', 'Walk_Carry_Loop'}
res = {}
for nm in os.environ.get('CLIPS', 'Idle_Loop,Walk_Loop,Sprint_Loop,Sitting_Idle_Loop,Crouch_Idle_Loop,OverhandThrow').split(','):
  a = play(nm)
  if not a: continue
  CF = float(os.environ.get('CLIP_FPS', 0))   # 60: every in-between pose at 60 per second
  FR = np.arange(a.frame_range[0], a.frame_range[1] + 1e-6, sc.render.fps / sc.render.fps_base / CF) if CF else np.linspace(a.frame_range[0], a.frame_range[1], 3).astype(int)
  for f in FR:
    sc.frame_set(int(f), subframe=float(f - int(f))); dg.update(); M = {o.name: mesh_of(o) for o, l, i in garments}
    for oo, lo, io in garments:
      # a pouch on a cord swings aside on its spring in game (tw_dangle): judged only in the clips where it hangs
      if oo.get('tw_dangle') and nm not in DANGLE_CLIPS: continue
      if oo.get('tw_cloth') and nm not in CALM_CLIPS: continue   # a cape is simulated over the clothes in game; its skinned fallback only where it hangs
      for oi, li, ii in garments:
        if li >= lo or oi is oo: continue
        bt = BVHTree.FromPolygons(*M[oi.name]); vs = M[oo.name][0][::4]
        # inside the inner garment's SOLID: a closed shell only tw_thick thick, so a point farther than that (+3 mm)
        # from its surface is not in it, whatever the ray parity says (folds and rims made parity call belt points
        # 1.5 cm off the coat 'inside' it)
        tmax = float(oi.get('tw_thick', 0.004)) + 0.003
        sh = sum(1 for x in vs if bt.find_nearest(x)[3] <= tmax and inside(bt, x)) / max(1, len(vs)); k = '%s>%s' % (oo.name, oi.name)
        if sh > res.get(k, (0, ''))[0]: res[k] = (sh, '%s@%.2f' % (nm, f))
LAYER_MAX = float(os.environ.get('LAYER_MAX', 0.01))   # <= 1% of an outer layer's points inside an inner one in any pose
for k, (v, at) in sorted(res.items(), key=lambda x: -x[1][0]): print('LAYER', k, round(v, 4), at, 'FAIL' if v > LAYER_MAX else 'ok')
bad = {k: v for k, v in res.items() if v[0] > LAYER_MAX}
json.dump({'pairs': {k: {'share': round(v[0], 4), 'worst': v[1]} for k, v in res.items()}, 'layer_max': LAYER_MAX, 'verdict': 'FAIL' if bad else 'PASS'}, open(OUT + '_layers.json', 'w'), indent=1)
print('OUTFIT_LAYERS', 'FAIL' if bad else 'PASS', len(bad), flush=True)
# OUTFIT_IDLE=path.glb: static Idle-posed copy of body + extras + every garment, for qa/prop_shot.py field shots
# (the people photo bar shoots dressed bodies; make.py's idle copy holds one garment only)
if os.environ.get('OUTFIT_IDLE'):
  a_ = play('Idle_Loop')
  if a_:
    sc.frame_set(int(sum(a_.frame_range) / 2)); dg.update(); st_ = []
    for o in [g for g, l, i in garments] + furs + extras + [body]:
      e = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(e, preserve_all_data_layers=True, depsgraph=dg)
      c_ = bpy.data.objects.new(o.name + '_idle', me); sc.collection.objects.link(c_); c_.matrix_world = o.matrix_world.copy(); st_.append(c_)
      c_['tw_type'] = (json.loads(o['tw']) if isinstance(o.get('tw'), str) else (o.get('tw') or {})).get('type', '') if o.get('tw') else ''
    # tops over bottoms for the picture (wear photo_with shots, 13 Dec: the shorts' waistband poked through the tee in
    # patches). Lower-garment points above the top's hem that sit OUTSIDE the top (a ray toward the body axis meets the
    # top within 4 cm) go 6 mm under it. Static photo copy only: the layer gate above judged the real garments.
    ups = [c for c in st_ if str(c.get('tw_type', '')).startswith('garment_upper')]; los = [c for c in st_ if str(c.get('tw_type', '')).startswith('garment_lower')]
    for U in ups:
      uv = [U.matrix_world @ v.co for v in U.data.vertices]; uz = min(v.z for v in uv)
      bu = BVHTree.FromPolygons(uv, [tuple(f.vertices) for f in U.data.polygons])
      AX = [L.matrix_world @ v.co for L in los for v in list(L.data.vertices)[::3]]   # body axis from ALL lower garments: a sewn
      CB = {}
      for q in AX: CB.setdefault(int(q.z // 0.012), []).append((q.x, q.y))
      CB = {kz: (sum(a for a, b in v) / len(v), sum(b for a, b in v) / len(v)) for kz, v in CB.items()}
      for L in los:                                                              # pocket strip alone has its centroid in front
        Wl = L.matrix_world; Wi = Wl.inverted(); P_ = [Wl @ v.co for v in L.data.vertices]; moved = 0
        for k, p in enumerate(P_):
          if p.z < uz + 0.005: continue
          cb = CB.get(int(p.z // 0.012))
          if cb is None: continue
          c = Vector((cb[0], cb[1], p.z)); r = p - c
          if r.length < 1e-4: continue
          r.normalize(); h = bu.ray_cast(p, -r, 0.04)
          if h[0] is not None: L.data.vertices[k].co = Wi @ (h[0] - r * 0.006); moved += 1
        L.data.update(); print('PHOTO_TUCK', L.name, 'under', U.name, moved, flush=True)
    for c_ in st_:   # ship the colour layer that varies (white COLOR_0 + real COLOR_1 bug, hukg42 qa/vcol_active.py)
      ca_ = c_.data.color_attributes
      if len(ca_) > 1:
        def _sp(c):
          a = np.empty(len(c.data) * 4, np.float32); c.data.foreach_get('color', a); return float(a.reshape(-1, 4)[:, :3].std())
        w_ = max(ca_, key=_sp); ca_.active_color = w_; ca_.render_color_index = ca_.active_color_index
    for o in bpy.data.objects: o.select_set(o in st_)
    bpy.ops.export_scene.gltf(filepath=os.environ['OUTFIT_IDLE'], export_format='GLB', use_selection=True, export_extras=True, export_vertex_color='ACTIVE', export_animations=False, export_skins=False)
    for o in st_: bpy.data.objects.remove(o, do_unlink=True)
    print('OUTFIT_IDLE', os.environ['OUTFIT_IDLE'], len(st_), 'meshes', flush=True)
  if os.environ.get('OUTFIT_SHEET', '1') == '0': print('OUTFIT_DONE', OUT); sys.exit(0)
# sheet
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('SHEET_SPP', '24')); sc.cycles.use_denoising = True
try:   # GPU for real on pods (hukg42 qa/cycles_gpu.py: logs CYCLES_DEVICE; the sheets ran on CPU before, 12 Dec)
  sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); from cycles_gpu import use_gpu; use_gpu(sc)
except ImportError: print('CYCLES_DEVICE CPU (qa/cycles_gpu.py missing)')
sc.render.resolution_x, sc.render.resolution_y = 520, 760
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.3, 0.3, 0.3, 1)
s = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); sc.collection.objects.link(s); s.data.energy = 3.5; s.rotation_euler = (math.radians(50), 0, math.radians(-30))
c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c; c.data.lens = 50; c.data.clip_start = 0.05
H = max(v.co.z for v in body.data.vertices); shots = []
for nm, fr, yaw in [('Idle_Loop', 0.5, 20), ('Idle_Loop', 0.5, 160), ('Walk_Loop', 0.3, 35), ('Sitting_Idle_Loop', 0.5, 25), ('Crouch_Idle_Loop', 0.5, 30)]:
  a = play(nm)
  if not a: continue
  sc.frame_set(int(a.frame_range[0] + fr * (a.frame_range[1] - a.frame_range[0]))); dg.update()
  foc = Vector((0, 0, 0.52 * H)); d = 2.5 * H / 1.7; y = math.radians(yaw)
  c.location = foc + Vector((math.sin(y) * d, -math.cos(y) * d, 0.08 * H)); c.rotation_euler = (foc - c.location).to_track_quat('-Z', 'Y').to_euler()
  p = '%s_%s_%d.png' % (OUT, nm, yaw); sc.render.filepath = p; bpy.ops.render.render(write_still=True); shots.append(p)
try:
  from PIL import Image
  ims = [Image.open(p).convert('RGB') for p in shots]; W_, H_ = ims[0].size; S = Image.new('RGB', (W_ * len(ims), H_))
  for i, im in enumerate(ims): S.paste(im, (i * W_, 0))
  S.save(OUT + '_outfit.jpg', quality=88)
except ImportError: print('OUTFIT no PIL: per-pose pngs only', flush=True)   # the pods' Blender has no PIL
print('OUTFIT_DONE', OUT)
