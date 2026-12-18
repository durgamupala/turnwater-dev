# Wearables pipeline (clothes, footwear, jewellery, bags) - Blender, CPU is enough.
#   blender -b -P make.py -- BODY_BL.glb WEAR.json ITEM_ID OUT_DIR [MOTION.glb]
# BODY_BL.glb = a rigged person on the shared 65-joint skeleton (people/assets/skeleton.glb), rest pose, skin weights
# (people pipeline's <id>_bl.glb or humans pipeline's <id>_base_bl.glb). MOTION.glb = the game's shared clips.
#
# How a garment is made (and why):
#  * shell: the body is voxel-remeshed into a smooth watertight ENVELOPE (image-to-3D bodies are many loose shells,
#    hands and hair spikes), pushed out along its normals by the garment's EASE, then cut to the garment's region by
#    bone ownership + half-space cuts placed on the skeleton (hem 8 cm under the pelvis head, cuff on the forearm ...).
#    The cut therefore follows the person it is made for: the same recipe fits Ama, Walker or a child.
#  * cloth: the hem gets a natural edge (cut hide wavers, woven cloth is straight), the shell is solidified to the
#    material's real thickness, UVs are unwrapped at real-world scale (texture metres from Poly Haven's dimensions).
#  * drape (optional per recipe): Blender cloth on the shell, pinned where it rests on the body (shoulders, waist),
#    colliding with the body, so loose parts hang under gravity instead of floating as an offset copy of the skin.
#  * skin: weights are copied from the body surface under each garment point (nearest face, interpolated), so cloth
#    moves with the skin it lies on; loose parts get smoothed weights (they follow the bone mix, not one bone).
#  * fit loop + CLIP GATE: every test clip is played (5 frames each); garment points that end inside the posed body
#    (signed distance < -POKE_MM along the body normal) are measured. Where they poke, the rest-pose ease is raised
#    there by the worst depth + margin and the clips are run again (up to FIT_ITERS). The verdict reads the final run.
#  * rigid wearables (beads, pouches, bags, buckles) ride ONE bone each (no stretching), placed on the envelope, and
#    the same clip gate checks they never sink into the body.
#  * uses: root tw carries the item's real uses (wear, plus open/store/carry/tie...), slot + layer + warmth (clo),
#    pocket/bag capacity and the contents that belong with it (qa/use_gate.py, ITEM_CHECKLIST.md).
import bpy, time, bmesh, sys, os, json, math, random
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils import noise as mnoise
A = sys.argv[sys.argv.index('--') + 1:]
BODY, CAT, IID, OUT = A[:4]; MOTION = A[4] if len(A) > 4 else None
os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)   # footwear.py
cat = json.load(open(CAT)); R = next(x for x in cat['items'] if x['id'] == IID)
MATS = cat.get('materials', {})
TEX = os.environ.get('WEAR_TEX', '/tmp/wear_tex'); os.makedirs(TEX, exist_ok=True)
POKE_MM = float(os.environ.get('POKE_MM', '3'))
FIT_ITERS = int(os.environ.get('FIT_ITERS', '0'))   # the push loop made pokes worse on every garment tried (11 Dec): off until it moves points along the posed separation
CLIPS = os.environ.get('CLIPS', 'Idle_Loop,Walk_Loop,Sprint_Loop,Sitting_Idle_Loop,Crouch_Idle_Loop,OverhandThrow,Jump_Start,TreeChopping_Loop,Walk_Carry_Loop,Farm_Harvest,Idle_FoldArms_Loop,Roll').split(',')
rep = {'id': IID, 'body': os.path.basename(BODY), 'slot': R.get('slot'), 'era': R.get('era')}
random.seed(R.get('seed', 7))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()

def vcol_pick(objs):
  """ship the colour layer that carries the colour (hukg42 qa/vcol_active.py, 13 Dec: bmesh-made layers left no
  active attribute, so glTF wrote a WHITE COLOR_0 and the real weathering as an ignored COLOR_1; fur shells and
  necklace beads had two layers). With several layers, the one that varies most wins."""
  for o in objs:
    if getattr(o, 'type', '') != 'MESH' or not len(o.data.color_attributes): continue
    ca = o.data.color_attributes
    def spread(c):
      a = np.empty(len(c.data) * 4, np.float32); c.data.foreach_get('color', a); a = a.reshape(-1, 4)[:, :3]
      return float(a.std()) + float(1.0 - a.mean()) * 0.01
    want = max(ca, key=spread) if len(ca) > 1 else ca[0]
    ca.active_color = want; ca.render_color_index = ca.active_color_index
def imp(p):
  before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p); return [o for o in bpy.data.objects if o not in before]
def sel(objs, active=None):
  bpy.ops.object.select_all(action='DESELECT')
  for o in objs: o.select_set(True)
  bpy.context.view_layer.objects.active = active or objs[0]

# ---- body + skeleton
ob = imp(BODY); arm = next(o for o in ob if o.type == 'ARMATURE')
body = max((o for o in ob if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
for o in ob:
  if o not in (arm, body): bpy.data.objects.remove(o, do_unlink=True)
arm.animation_data_create(); arm.animation_data.action = None
for pb in arm.pose.bones: pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0); pb.scale = (1, 1, 1)
dg.update()
def bh(n, t=0.0):
  """world point on bone n: t=0 head, 1 tail"""
  b = arm.data.bones[n]; return arm.matrix_world @ (b.head_local.lerp(b.tail_local, t))
BW = body.matrix_world.copy()
bv = np.array([BW @ v.co for v in body.data.vertices]); H = float(bv[:, 2].max() - bv[:, 2].min()); Z0 = float(bv[:, 2].min())
rep['height'] = round(H, 3)
gname = {g.index: g.name for g in body.vertex_groups}
def body_bvh(evaluated=True, proxy=None):
  src = proxy or body; W_ = src.matrix_world
  o = src.evaluated_get(dg) if evaluated else src; me = o.to_mesh()
  vs = [W_ @ v.co for v in me.vertices]; fs = [tuple(p.vertices) for p in me.polygons]
  o.to_mesh_clear(); return BVHTree.FromPolygons(vs, fs, all_triangles=False, epsilon=0.0), np.array(vs)

# ---- envelope: smooth watertight skin of the body (rest pose)
def envelope(voxel=0.012, smooth=8):
  me = body.data.copy(); env = bpy.data.objects.new('envelope', me); sc.collection.objects.link(env); env.matrix_world = BW
  env.modifiers.clear(); env.vertex_groups.clear()
  if env.data.shape_keys: env.shape_key_clear()   # G bodies (GNM face keys): modifier_apply refuses meshes with shape keys (people thread 5a9cf49)
  r = env.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = voxel; r.use_smooth_shade = True
  # volume-preserving smooth (a plain Smooth shrinks the shoulders and chest inside the real body)
  s = env.modifiers.new('s', 'LAPLACIANSMOOTH'); s.iterations = smooth; s.lambda_factor = 0.5; s.use_volume_preserve = True; s.use_normalized = True
  sel([env]); bpy.ops.object.modifier_apply(modifier='r'); bpy.ops.object.modifier_apply(modifier='s')
  bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
  return env
# per item: footwear sits on a LAST (toes merged, 11 Dec trainers showed every toe), so its envelope is coarser/smoother
_E = R.get('env', {})
ENV = envelope(float(os.environ.get('ENV_VOXEL', _E.get('voxel', 0.008))), int(os.environ.get('ENV_SMOOTH', _E.get('smooth', 3))))
# the bone that owns each envelope point = the body's strongest bone at the nearest body point
def owners(points):
  bt, _ = body_bvh(False); own = []
  me = body.data; vg = [max(v.groups, key=lambda g: g.weight).group if len(v.groups) else -1 for v in me.vertices]
  for p in points:
    loc, nrm, fi, d = bt.find_nearest(Vector(p))
    if fi is None: own.append(None); continue
    poly = me.polygons[fi]; vi = min(poly.vertices, key=lambda i: ((BW @ me.vertices[i].co) - loc).length)
    own.append(gname.get(vg[vi]))
  return own

def cut_side(p, c):
  """half-space cut c = {"at": [bone, t], "dir": [bone, t] | [x,y,z], "offset": m, "keep": "below"|"above"} ->
  signed distance of p along the cut normal (keep where >= 0)"""
  o = bh(*c['at']) + Vector(c.get('shift', (0, 0, 0)))
  d = c['dir']
  n = (bh(*d[1]) - bh(*d[0])).normalized() if isinstance(d[0], list) else Vector(d).normalized()
  return (Vector(p) - o).dot(n) + c.get('offset', 0.0)

def body_region(spec, margin=0.0):
  """body vertices the garment must cover: kept-bone weight share >= 0.6 and inside every cut by margin (m)"""
  keep_b = set(spec['bones']); names = {vg.index: vg.name for vg in body.vertex_groups}; m = np.zeros(len(body.data.vertices), bool)
  for v in body.data.vertices:
    sh = sum(g.weight for g in v.groups if names.get(g.group) in keep_b); tot = sum(g.weight for g in v.groups) or 1
    if sh / tot < 0.6: continue
    x = BW @ v.co
    if all(cut_side(x, c) >= margin for c in spec.get('cuts', [])): m[v.index] = True
  return m
def cut_ok(x, c):
  return cut_side(x, c) >= 0
def hull_source(spec):
  """footwear LAST: convex hull of each foot (toes merged, arch bridged, as a shoe last is), remeshed, skinned from the
  body. The smoothed body envelope kept every toe and the toes came through the shoe (11 Dec trainers)."""
  # hull_split: one hull PER BONE (heel+arch, toes, ankle band), unioned by the voxel remesh. A single hull from the
  # ankle band to the toe tips ran one straight slope over the instep: a blobby wedge, not a shoe (owner, 11 Dec)
  # last='skin': the real foot itself (body skin cut at the ankle and capped) + hulls of the TOES only (ball bones),
  # unioned by a fine voxel remesh: heel, arch, instep and ankle keep their real shape, the toes merge into one toe
  # box. Per-bone hulls of heel and ankle still made a puffy block with a fat collar.
  objs = []; grps = spec['hull']; SKIN = spec.get('last') == 'skin'
  if spec.get('hull_split') or SKIN: grps = [[b] for grp in grps for b in grp]
  if SKIN: grps = [g_ for g_ in grps if g_[0].startswith('ball')]
  for grp in grps:
    sp = dict(spec, bones=grp); m = body_region(sp, -0.01)
    pts = [BW @ body.data.vertices[i].co for i in np.nonzero(m)[0]]
    if len(pts) < 10: continue
    bm = bmesh.new()
    for q in pts: bm.verts.new(q)
    bmesh.ops.convex_hull(bm, input=bm.verts[:]); me = bpy.data.meshes.new('last'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('last', me); sc.collection.objects.link(o); objs.append(o)
  if SKIN:
    me = GATE.data.copy(); bm = bmesh.new(); bm.from_mesh(me); bm.transform(GATE.matrix_world)
    for c in spec.get('cuts', []):
      n = Vector(c['dir']).normalized(); o_ = bh(*c['at']) - n * c.get('offset', 0.0)
      bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=o_, plane_no=-n, clear_outer=True)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    bm.to_mesh(me); bm.free(); me.materials.clear(); o = bpy.data.objects.new('last_skin', me); sc.collection.objects.link(o); objs.append(o)
  if spec.get('hull_split') or SKIN:   # union each foot's pieces into one closed last
    sel(objs); bpy.ops.object.join(); objs = [bpy.context.view_layer.objects.active]
  for o in list(objs):
    objs.remove(o)
    r = o.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = spec.get('voxel', 0.006)
    s_ = o.modifiers.new('s', 'LAPLACIANSMOOTH'); s_.iterations = 1; s_.lambda_factor = 0.3; s_.use_volume_preserve = True   # 4 iterations shrank the last under the little toes
    sel([o]); bpy.ops.object.modifier_apply(modifier='r'); bpy.ops.object.modifier_apply(modifier='s'); objs.append(o)
  sel(objs); bpy.ops.object.join(); o = bpy.context.view_layer.objects.active
  skin(o, 1); o.hide_render = True; return o

def shell(spec):
  """region of the envelope pushed out by ease: bones (owner sets) + cuts"""
  # cut from the SKINNED proxy: every garment point carries exactly the weights of the skin point it lies over, so under
  # skinning it stays ease-outside the moving skin and can only poke where the skin itself folds (armpit, crotch)
  DESIGNED = spec.get('last') == 'designed'
  if DESIGNED:   # designed footwear (footwear.py): a shoe last drawn to a recipe over the measured foot, collar cut on its curve
    import footwear; footwear.G = globals(); src = footwear.last_source(spec, R)
  elif spec.get('hull'): src = hull_source(spec)
  else: src = PROXY
  me = src.data.copy(); g = bpy.data.objects.new(IID, me); sc.collection.objects.link(g)
  for vg in src.vertex_groups: g.vertex_groups.new(name=vg.name)
  bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
  pts = [v.co.copy() for v in bm.verts]; own = owners(pts); keep_b = set(spec['bones'])
  # half-space cuts first: each cut runs a clean plane through the mesh so hems are straight edge loops, not jagged
  for c in ([] if DESIGNED else spec.get('cuts', [])):   # designed shoes: the cuts only mark the cover region
    d = c['dir']; n = (bh(*d[1]) - bh(*d[0])).normalized() if isinstance(d[0], list) else Vector(d).normalized()
    o = bh(*c['at']) + Vector(c.get('shift', (0, 0, 0))) - n * c.get('offset', 0.0)
    if c.get('local'):   # only cut near the bone (a cuff plane must not slice the other arm or the legs)
      geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
      r = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=o, plane_no=n)
      bm.verts.ensure_lookup_table()
      dead = [v for v in bm.verts if (v.co - o).dot(n) < -1e-5 and (v.co - o).length < c['local']]
    else:
      r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=o, plane_no=n, clear_inner=True)
      dead = []
    if dead: bmesh.ops.delete(bm, geom=dead, context='VERTS')
    bm.verts.ensure_lookup_table()
  # bone region: share of each point's skin weight that belongs to the kept bones (the shell carries the proxy's
  # weights), smoothed over the surface and thresholded at 0.5. Per-point "strongest bone" ownership left speckled
  # holes all over the shell that the hem and solidify steps turned into shards (11 Dec, first mantle).
  dl = bm.verts.layers.deform.active; names = [vg.name for vg in src.vertex_groups]
  def kept(nm): return nm in keep_b or any(k.endswith('*') and nm.startswith(k[:-1]) for k in keep_b)
  kidx = {i for i, nm in enumerate(names) if kept(nm)}
  sc_ = {v: sum(w for gi, w in v[dl].items() if gi in kidx) for v in bm.verts} if dl else {v: 1.0 for v in bm.verts}
  for _ in range(spec.get('region_smooth', 4)):
    sc_ = {v: 0.5 * sc_[v] + 0.5 * (sum(sc_[e.other_vert(v)] for e in v.link_edges) / max(1, len(v.link_edges))) for v in bm.verts}
  bmesh.ops.delete(bm, geom=[v for v in bm.verts if sc_[v] < 0.5], context='VERTS')
  # fill pin holes left inside the region (small boundary loops), keep the real openings (neck, cuffs, hem)
  bm.edges.ensure_lookup_table()
  # by PERIMETER, not side count (13 Dec): a wrist opening of the coarse envelope has < 24 sides, so every long
  # sleeve was capped shut at the wrist (pullover cuffs found no edge to gather; hands came out through a lid)
  be = [e for e in bm.edges if e.is_boundary]; seen_e = set(); small = []
  for e0 in be:
    if e0 in seen_e: continue
    loop = []; st = [e0]
    while st:
      e = st.pop()
      if e in seen_e: continue
      seen_e.add(e); loop.append(e)
      for v in e.verts:
        st.extend(x for x in v.link_edges if x.is_boundary and x not in seen_e)
    if sum(e.calc_length() for e in loop) < spec.get('fill_perim', 0.08): small.extend(loop)
  if small: bmesh.ops.holes_fill(bm, edges=small, sides=0)
  bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
  # keep the biggest connected piece(s) (stray islands from ownership noise)
  bm.verts.ensure_lookup_table(); seen = set(); comps = []
  for v in bm.verts:
    if v in seen: continue
    st = [v]; comp = []; seen.add(v)
    while st:
      x = st.pop(); comp.append(x)
      for e in x.link_edges:
        y = e.other_vert(x)
        if y not in seen: seen.add(y); st.append(y)
    comps.append(comp)
  comps.sort(key=len, reverse=True); nkeep = spec.get('pieces', R.get('pieces', 1))
  if os.environ.get('SHELLDBG'): print('SHELLDBG comps', [len(c) for c in comps[:6]], 'groups', sorted({names[gi] for v in bm.verts for gi in (v[dl].keys() if dl else [])})[:30])
  bmesh.ops.delete(bm, geom=[v for c in comps[nkeep:] for v in c], context='VERTS')
  # smooth the ownership edge (zig-zag of voxel faces) along the boundary
  for _ in range(spec.get('edge_smooth', 6)):
    bnd = [v for v in bm.verts if v.is_boundary]
    for v in bnd:
      nb = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
      if len(nb) == 2: v.co = v.co * 0.5 + (nb[0].co + nb[1].co) * 0.25
  bm.to_mesh(me); bm.free()
  return g

def bridge(g, iters):
  """cloth spans hollows instead of following them (abs, breastbone, small of the back read as body paint):
  Laplacian steps that may move a point OUT along its normal or along the surface, never in"""
  if iters <= 0: return
  bm = bmesh.new(); bm.from_mesh(g.data); bm.verts.ensure_lookup_table()
  for _ in range(iters):
    bm.normal_update(); new = []
    for v in bm.verts:
      if v.is_boundary or not v.link_edges: new.append(v.co.copy()); continue
      c = sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges); d = c - v.co
      dn = d.dot(v.normal); new.append(v.co + (d - v.normal * dn) * 0.5 + v.normal * max(0.0, dn) * 0.8)
    for v, x in zip(bm.verts, new): v.co = x
  bm.to_mesh(g.data); bm.free(); g.data.update()

def smooth_out(g, n, ease):
  """CLOTH BRIDGES SMALL BUMPS (12 Dec field shot: the tee showed the body's nipples and every small skin dip,
  an offset surface reads as a sculpt). n Laplacian passes over the torso cloth (sleeves, hems kept); a point may sink
  at most ease - 3 mm along its normal, so it stays >= ~3 mm off the skin it was pushed out from."""
  if n <= 0: return
  bm = bmesh.new(); bm.from_mesh(g.data); bm.normal_update(); bm.verts.ensure_lookup_table()
  P0 = np.array([v.co[:] for v in bm.verts]); N = np.array([v.normal[:] for v in bm.verts])
  armw = np.zeros(len(P0)); dl = bm.verts.layers.deform.active
  if dl:
    ai = {vg.index for vg in g.vertex_groups if vg.name.startswith(('upperarm', 'lowerarm', 'hand'))}
    for v in bm.verts: armw[v.index] = sum(w for k, w in v[dl].items() if k in ai)
  w = np.clip(1 - armw / 0.3, 0, 1) * np.array([0.0 if v.is_boundary else 1.0 for v in bm.verts])
  adj = [[e.other_vert(v).index for e in v.link_edges] for v in bm.verts]
  P = P0.copy(); lim = np.maximum(0.0, np.broadcast_to(np.asarray(ease, float), (len(P0),)) - 0.003) if np.size(ease) in (1, len(P0)) else max(0.0, float(np.min(ease)) - 0.003)
  for _ in range(n):
    M_ = np.array([P[a].mean(0) if a else P[i] for i, a in enumerate(adj)])
    P = P + 0.5 * w[:, None] * (M_ - P)
    d = ((P - P0) * N).sum(1); sink = np.minimum(0, d + lim)   # sank deeper than lim: lift back along the normal
    P = P - N * sink[:, None]
  for v in bm.verts: v.co = Vector(P[v.index])
  bm.to_mesh(g.data); bm.free(); g.data.update()
  print('SMOOTH_OUT', g.name, n, 'moved mm p50/p99', np.round(np.percentile(np.linalg.norm(P - P0, axis=1) * 1000, [50, 99]), 1).tolist(), flush=True)

def drape(g, slope, col=0.012):
  """cloth hangs from what is above it: going DOWN the front, the cloth may come back toward the body by at most
  slope per metre, so a tunic falls from the bust and the belly instead of tracing them (Ama's coat read as body
  paint, 11 Dec). Front-facing points only, per 1.2 cm vertical column; points only move forward (outward)."""
  if not slope: return
  bm = bmesh.new(); bm.from_mesh(g.data); bm.normal_update(); bm.verts.ensure_lookup_table(); W = g.matrix_world; Wi = W.inverted()
  P = np.array([W @ v.co for v in bm.verts]); N = np.array([(W.to_3x3() @ v.normal).normalized() for v in bm.verts])
  armw = np.zeros(len(P)); dl = bm.verts.layers.deform.active
  if dl:
    ai = {vg.index for vg in g.vertex_groups if vg.name.startswith(('upperarm', 'lowerarm', 'hand'))}
    for v in bm.verts: armw[v.index] = sum(w for k, w in v[dl].items() if k in ai)
  wfr = np.clip((-N[:, 1] - 0.25) / 0.35, 0, 1) * np.clip(1 - armw / 0.3, 0, 1)   # fades in from the sides, not on sleeves
  # the UNDERSIDE of the bust (cloth facing down, on the front half) hangs too: left out, it traced the bust's
  # underside and made a shelf with a hard shadow line under it (tee/sweatshirt close-ups, 12 Dec)
  wdn = np.clip((-N[:, 2] - 0.15) / 0.3, 0, 1) * (P[:, 1] < np.median(P[:, 1])) * np.clip(1 - armw / 0.3, 0, 1)
  wfr = np.maximum(wfr, wdn)
  fr = np.nonzero(wfr > 0)[0]; P0 = P.copy()
  cols = {}
  for i in fr: cols.setdefault(int(math.floor(P[i, 0] / col)), []).append(i)
  moved = 0
  # below the waist the cloth may come back faster (item key drape_low): a tee hanging straight from the chest all
  # the way down stood off the belly and folded into the lap when sitting (Walker, 12 Dec)
  lo_ = R.get('drape_low', slope); zw = bh('spine_01').z
  S = lambda z: slope * z if z >= zw else slope * zw + lo_ * (z - zw)
  for idx in cols.values():
    idx = sorted(idx, key=lambda i: -P[i, 2]); m = 1e9
    for i in idx:
      env = m - S(P[i, 2])
      if P[i, 1] > env: P[i, 1] = env; moved += 1
      m = min(m, P[i, 1] + S(P[i, 2]))
  P[:, 1] = P0[:, 1] + (P[:, 1] - P0[:, 1]) * wfr
  ci = R.get('cinch')   # belted: the cloth is pulled back in to the body at the belt line, then hangs again below it
  if ci:
    zc_ = bh(ci.get('bone', 'pelvis')).z + ci.get('dz', 0.12); band = ci.get('band', 0.03); fade = ci.get('fade', 0.06)
    dz_ = np.abs(P0[:, 2] - zc_); wc = np.clip(1 - (dz_ - band) / fade, 0, 1)
    P[:, 1] = P[:, 1] + (P0[:, 1] - P[:, 1]) * wc
  for v, x in zip(bm.verts, P): v.co = Wi @ Vector(x)
  bm.to_mesh(g.data); bm.free(); g.data.update(); print('DRAPE', g.name, moved, flush=True)
  bridge(g, 8)   # smooth the column steps (outward/tangential only)

def push(g, ease):
  """move every garment point out along its surface normal: ease (m) scalar or per-vertex array. Normals from a fresh
  bmesh normal_update, averaged once over neighbours (Mesh.vertices[].normal on a just-written mesh was stale and
  pushed points in random directions: the whole first mantle turned to shards, 11 Dec)"""
  bm = bmesh.new(); bm.from_mesh(g.data); bm.normal_update(); bm.verts.ensure_lookup_table()
  N = [v.normal.copy() for v in bm.verts]
  N2 = [(N[v.index] + sum((N[e.other_vert(v).index] for e in v.link_edges), Vector())).normalized() for v in bm.verts]
  e = np.broadcast_to(np.asarray(ease, float), (len(bm.verts),))
  for v, x, n in zip(bm.verts, e, N2): v.co = v.co + n * float(x)
  bm.to_mesh(g.data); bm.free(); g.data.update()

CONVEX_SHIFT = {}
def reweight_bridged(g, pose, min_shift=0.003):
  """cloth the silhouette moved off the skin (spanning under the bust, across the small of the back) takes the bone
  weights of the skin NEAREST to where it now is, not of the skin it was cut from: under-bust cloth weighted to the
  lower spine was entered by the bust when the torso flexed (elder woman, Jump_Start 0.54%, 12 Dec)"""
  sh = CONVEX_SHIFT.get(g.name)
  if sh is None or not (sh > min_shift).any(): return
  from mathutils.kdtree import KDTree
  set_pose(pose) if pose and pose != 'rest' else rest_pose()
  e = GATE.evaluated_get(dg); me = e.to_mesh(); PV = [GATE.matrix_world @ v.co for v in me.vertices]; e.to_mesh_clear(); rest_pose()
  kd = KDTree(len(PV))
  for i, x in enumerate(PV): kd.insert(x, i)
  kd.balance(); gn = {vg.index: vg.name for vg in GATE.vertex_groups}; W = g.matrix_world; n = 0
  for i in np.nonzero(sh > min_shift)[0]:
    v = g.data.vertices[int(i)]; _, bi, _ = kd.find(W @ v.co)
    ws = {gn[x.group]: x.weight for x in GATE.data.vertices[bi].groups if x.weight > 1e-4}
    if not ws: continue
    k = min(1.0, float(sh[i]) / 0.01)   # fully re-weighted once moved 1 cm off its skin
    old = {g.vertex_groups[x.group].name: x.weight for x in v.groups}
    for nm in set(old) | set(ws):
      w_ = (1 - k) * old.get(nm, 0.0) + k * ws.get(nm, 0.0)
      if nm.startswith('tw_'): continue
      vg = g.vertex_groups.get(nm) or g.vertex_groups.new(name=nm)
      if w_ > 1e-4: vg.add([int(i)], w_, 'REPLACE')
      elif nm in old: vg.remove([int(i)])
    n += 1
  sel([g]); bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4); bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
  print('REWEIGHT', g.name, n, 'bridged points', flush=True)

def hull2d(Q):
  """indices of the 2D convex hull of Q (n x 2), counter-clockwise (monotone chain). Own code: the pods' Blender
  Python has no scipy (wph1 on p56, 13 Dec: every convex() garment died there)."""
  o = np.lexsort((Q[:, 1], Q[:, 0])); cr = lambda a, b, c: (Q[b, 0] - Q[a, 0]) * (Q[c, 1] - Q[a, 1]) - (Q[b, 1] - Q[a, 1]) * (Q[c, 0] - Q[a, 0])
  lo, up = [], []
  for i in o:
    while len(lo) >= 2 and cr(lo[-2], lo[-1], i) <= 0: lo.pop()
    lo.append(i)
  for i in o[::-1]:
    while len(up) >= 2 and cr(up[-2], up[-1], i) <= 0: up.pop()
    up.append(i)
  return np.array(lo[:-1] + up[:-1], int)
def convex(g, amt, dz=0.02, M_CV=None):
  """PATTERN SILHOUETTE (12 Dec): a cut garment is flat panels sewn into tubes; across any horizontal slice of a leg
  or the torso it is convex (it spans the gap between the breasts, the hollow above the knee, the small of the back)
  where the skin is not. Each 2 cm slice of each tube (torso above the crotch, each leg below it; sleeves left as
  they are) is pushed OUT toward its 2D convex hull by amt (0..1). Outward only: never closer to the skin."""
  if not amt: return
  W = g.matrix_world; Wi = W.inverted(); P = np.array([W @ v.co for v in g.data.vertices])
  ch = np.array([chain(top_bone(g, v.index)) for v in g.data.vertices])
  zc = float(bh('thigh_l').z) - 0.02 * H / 1.75   # crotch: below it the torso cloth belongs to a leg (by side)
  lab = ch.copy(); low = (lab == 'core') & (P[:, 2] < zc)
  lab[(lab == 'core') & (P[:, 2] > float(bh('upperarm_l').z) - 0.06 * H / 1.75)] = 'top'   # shoulders keep their own shape
  lab[low] = np.where(P[low, 0] > 0, 'leg_l', 'leg_r')
  # which side is _l: decide from the thigh bone itself
  if float(bh('thigh_l').x) < 0: lab[low] = np.where(P[low, 0] < 0, 'leg_l', 'leg_r')
  out = P.copy(); moved = 0
  SH_ = [np.array(M_CV[n] @ bh(n)) if M_CV else np.array(bh(n)) for n in ('upperarm_l', 'upperarm_r')]
  ZP = float(bh('pelvis').z) + 0.02 * H / 1.75; KZ = [float(bh('calf_l').z)]; STRAIGHT = [float(R.get('straight_leg', 0)), {}]   # fraction of the knee girth kept below it
  for part in ('core', 'leg_l', 'leg_r'):
    m = np.nonzero(lab == part)[0]
    if part.startswith('leg') and not R.get('convex_legs', True): m = m[P[m, 2] < KZ[0] + dz]   # leg tubes only from the knee down (straight_leg): above it, cloth spanning the seat fold tore when sitting (2.8x)
    if len(m) < 30: continue
    zb = np.floor(P[m, 2] / dz).astype(int)
    for b in sorted(np.unique(zb), reverse=True):   # top-down: the knee slice is measured before the ones below it
      idx = m[(zb >= b - 0) & (zb <= b + 0)]; ring = m[np.abs(zb - b) <= 1]
      if len(ring) < 8: continue
      Q = P[ring, :2]
      hv = hull2d(Q)
      if len(hv) < 3: continue
      c = Q.mean(0); H_ = Q[hv]; E_ = np.roll(H_, -1, 0)
      for i in idx:
        d = P[i, :2] - c; r = np.linalg.norm(d)
        if r < 1e-4: continue
        u = d / r; best = r
        for a_, b_ in zip(H_, E_):   # ray from the centre through the point to the hull edge
          e_ = b_ - a_; M_ = np.array([[u[0], -e_[0]], [u[1], -e_[1]]])
          if abs(np.linalg.det(M_)) < 1e-9: continue
          t, s_ = np.linalg.solve(M_, a_ - c)
          if t > 0 and -1e-6 <= s_ <= 1 + 1e-6: best = max(best, t) if t < r * 3 else best; break
        if part == 'core': a_k = amt * min(1.0, max(0.0, (P[i, 2] - ZP) / (0.08 * H / 1.75))) * min(1.0, max(0.0, (min(np.linalg.norm(P[i] - SH_[0]), np.linalg.norm(P[i] - SH_[1])) - 0.14 * H / 1.75) / (0.08 * H / 1.75)))   # and near the armpits: side cloth pushed out met the hanging arm (sleeve_pit, 12 Dec)   # fades out over the hips: a seat or hem spanning the hip crease stood off the lap and tore (sitting, 12 Dec)
        else: a_k = amt
        if best > r and a_k > 0: out[i, :2] = c + u * (r + (best - r) * a_k); moved += 1
      # straight leg (jeans, chinos): from the knee down a cut leg is a near-cylinder that falls from the knee, not a
      # sleeve around the calf and ankle
      if part.startswith('leg') and STRAIGHT[0] and (b + 0.5) * dz < KZ[0]:
        rk = STRAIGHT[1].get(part)
        if rk:
          for i in idx:
            d = out[i, :2] - c; r = np.linalg.norm(d)
            if 1e-4 < r < rk * STRAIGHT[0]: out[i, :2] = c + d / r * (r + (rk * STRAIGHT[0] - r) * amt)
      elif part.startswith('leg') and STRAIGHT[0] and abs((b + 0.5) * dz - KZ[0]) < dz:
        STRAIGHT[1][part] = float(np.mean(np.linalg.norm(Q - c, axis=1)))
  # slices are 2 cm apart: smooth the outward shift over the surface (else the steps show as bricks, 12 Dec)
  adj = [[] for _ in range(len(P))]
  for ed in g.data.edges: a_, b_ = ed.vertices; adj[a_].append(b_); adj[b_].append(a_)
  D = out - P
  for _ in range(12): D = np.maximum(0.0, 1.0) * (0.5 * D + 0.5 * np.array([D[a].mean(0) if a else D[i] for i, a in enumerate(adj)]))
  out = P + D
  for v, x in zip(g.data.vertices, out): v.co = Wi @ Vector(x)
  CONVEX_SHIFT[g.name] = np.linalg.norm(out - P, axis=1)
  g.data.update(); print('CONVEX', g.name, moved, 'points out, mm p95', round(float(np.percentile(np.linalg.norm(out - P, axis=1), 95) * 1000), 1), flush=True)

def edge_smooth(g, n):
  """CLEAN CUT EDGES (12 Dec): sewn cloth has a smooth neckline/cuff/hem line; the envelope cut + decimation left
  a saw-toothed edge that read as torn paper on the tee (elder sheet). Boundary points relax along their own loop
  (n passes, half toward the mean of their two loop neighbours), then the first inner ring follows half the move.
  Cut hide edges (hem_amp > 0) keep their wander: not called for them."""
  if n <= 0: return
  bm = bmesh.new(); bm.from_mesh(g.data); bm.verts.ensure_lookup_table()
  B = [v for v in bm.verts if v.is_boundary]
  nb = {v.index: [e.other_vert(v) for e in v.link_edges if e.is_boundary] for v in B}
  orig = {v.index: v.co.copy() for v in B}
  for _ in range(n):
    new = {}
    for v in B:
      o = nb[v.index]
      if len(o) == 2: new[v.index] = v.co * 0.5 + (o[0].co + o[1].co) * 0.25
    for v in B:
      if v.index in new: v.co = new[v.index]
  for v in B:
    d = v.co - orig[v.index]
    for e in v.link_edges:
      w = e.other_vert(v)
      if not w.is_boundary: w.co += d * 0.5
  bm.to_mesh(g.data); bm.free(); g.data.update()

def cuff_gather(g, C, ease0):
  """RIBBED CUFFS / WAISTBAND GATHER (13 Dec field shot: the pullover's sleeves ended as wide open tubes and read
  puffy; a knit sleeve is gathered into a rib at the wrist). Cloth within h of a sleeve-end edge (edge points weighted
  to C['bones'] prefixes) comes in toward the skin by up to ease0 - C['ease'], smoothly over the length."""
  if not C: return
  import heapq
  h = C.get('h', 0.05); keep = C.get('ease', 0.004); pull = max(0.0, ease0 - keep)
  pre = tuple(C.get('bones', ['lowerarm', 'hand']))
  bm = bmesh.new(); bm.from_mesh(g.data); bm.normal_update(); bm.verts.ensure_lookup_table()
  dl = bm.verts.layers.deform.active; gi = {vg.index for vg in g.vertex_groups if vg.name.startswith(pre)}
  seeds = [v for v in bm.verts if v.is_boundary and dl and sum(w for k, w in v[dl].items() if k in gi) > 0.5]
  if os.environ.get('CUFF_DEBUG'):
    B_ = [v for v in bm.verts if v.is_boundary]; W_ = g.matrix_world
    xs = sorted([(round(abs((W_ @ v.co).x), 2), round((W_ @ v.co).z, 2)) for v in B_])[-5:]
    print('CUFF_DBG', len(B_), 'widest boundary pts', xs, 'lowerarm-weighted verts', sum(1 for v in bm.verts if dl and sum(w for k, w in v[dl].items() if k in gi) > 0.5), flush=True)
  D = {v.index: 0.0 for v in seeds}; pq = [(0.0, v.index) for v in seeds]; heapq.heapify(pq)
  while pq:
    d, i = heapq.heappop(pq)
    if d > D.get(i, 9) or d > h: continue
    v = bm.verts[i]
    for e in v.link_edges:
      o = e.other_vert(v); nd = d + e.calc_length()
      if nd < D.get(o.index, 9): D[o.index] = nd; heapq.heappush(pq, (nd, o.index))
  n = 0
  for i, d in D.items():
    if d > h: continue
    v = bm.verts[i]; v.co -= v.normal * pull * (1.0 - smooth01(d / h)); n += 1
  bm.to_mesh(g.data); bm.free(); g.data.update(); print('CUFF', g.name, n, 'points pull mm', round(pull * 1000, 1), flush=True)

def hem_band(g, H_):
  """SEWN HEMS (12 Dec, tops read CG: real hems, cuffs and necklines are folded back and top-stitched, a band
  slightly proud of the cloth with a stitch crease above it). Near every open edge the mesh is refined, then the
  band (width h) is raised by 'raise', a narrow crease (stitch line) sits at its top, and the very edge rolls in a
  little (the fold). H_: {h, raise, crease, refine} (m)."""
  if not H_: return
  import heapq
  h = H_.get('h', 0.018); rs = H_.get('raise', 0.0012); cr = H_.get('crease', 0.0008)
  bm = bmesh.new(); bm.from_mesh(g.data)
  def dist():
    bm.verts.ensure_lookup_table(); D = {v.index: 0.0 for v in bm.verts if v.is_boundary}; pq = [(0.0, i) for i in D]; heapq.heapify(pq)
    while pq:
      d, i = heapq.heappop(pq)
      if d > D.get(i, 9) or d > 3 * h: continue
      v = bm.verts[i]
      for e in v.link_edges:
        o = e.other_vert(v); nd = d + e.calc_length()
        if nd < D.get(o.index, 9): D[o.index] = nd; heapq.heappush(pq, (nd, o.index))
    return D
  for _ in range(int(os.environ.get('HEM_REFINE', H_.get('refine', 2)))):   # edges near the hem split until ~h/4 long
    D = dist(); es = [e for e in bm.edges if D.get(e.verts[0].index, 9) < 1.6 * h and D.get(e.verts[1].index, 9) < 1.6 * h and e.calc_length() > h / 4]
    if not es: break
    bmesh.ops.subdivide_edges(bm, edges=es, cuts=1, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
  D = dist(); bm.normal_update(); bm.verts.ensure_lookup_table(); n = 0
  for v in bm.verts:
    d = D.get(v.index)
    if d is None or d > 1.5 * h: continue
    band = rs * (1.0 - smooth01((d - 0.75 * h) / (0.25 * h)))      # proud band, eases out at its top
    roll = -rs * H_.get('roll', 0.0) * max(0.0, 1.0 - d / 0.003)    # edge roll-in: off by default (rolled hems poked into the lap when sitting, 12 Dec)
    stitch = -cr * math.exp(-((d - 0.8 * h) / 0.0025) ** 2)        # stitch crease near the band's top
    v.co += v.normal * (band + roll + stitch); n += 1
  bm.to_mesh(g.data); bm.free(); g.data.update(); print('HEM_BAND', g.name, n, 'points', len(g.data.vertices), 'verts', flush=True)
def smooth01(x):
  x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

def settle(g, S, pose):
  """CLOTH SETTLE (12 Dec, clothing still read CG: an offset of the skin with noise folds is a wetsuit). The eased
  shell is let fall as real cloth for a moment on the body in the build pose: pinned where real garments hang from
  (shoulders/collar for tops, the waistband for bottoms: points within pin_h of the top), a little longer than the
  skin under it (slack, the ease a cut garment has) so gravity and the body make real drag folds, bunching at
  bends and hems that hang. Collides with the body (and the result keeps outside it). Then the shape is the cloth's."""
  W = g.matrix_world; P0 = np.array([W @ v.co for v in g.data.vertices])
  set_pose(pose) if pose and pose != 'rest' else rest_pose()
  e = GATE.evaluated_get(dg); cme = bpy.data.meshes.new_from_object(e, depsgraph=dg); col = bpy.data.objects.new('settle_collider', cme)
  sc.collection.objects.link(col); col.matrix_world = GATE.matrix_world.copy(); col.hide_render = True
  rest_pose(); arm.animation_data.action = None
  col.modifiers.new('col', 'COLLISION'); col.collision.thickness_outer = S.get('gap', 0.004); col.collision.cloth_friction = S.get('friction', 6)
  zt = P0[:, 2].max(); ph = S.get('pin_h', 0.06)
  w_ = np.clip((P0[:, 2] - (zt - ph)) / max(1e-3, 0.35 * ph), 0, 1)
  if S.get('pin_y_max') is not None: pass
  vg = g.vertex_groups.new(name='tw_settle_pin')
  for i, x in enumerate(w_):
    if x > 0: vg.add([i], float(x), 'REPLACE')
  cl = g.modifiers.new('settle', 'CLOTH'); st = cl.settings; st.quality = S.get('quality', 8); st.mass = S.get('mass', 0.15)
  st.tension_stiffness = st.compression_stiffness = S.get('stiff', 15); st.shear_stiffness = S.get('shear', 5); st.bending_stiffness = S.get('bend', 0.5)
  st.air_damping = 1.0; st.vertex_group_mass = 'tw_settle_pin'; st.shrink_min = -S.get('slack', 0.03)
  try: st.use_pressure = False
  except Exception: pass
  cs = cl.collision_settings; cs.distance_min = S.get('gap', 0.004); cs.collision_quality = 4; cs.use_self_collision = bool(S.get('self', True)); cs.self_distance_min = 0.003
  NF = int(S.get('frames', 30)); cl.point_cache.frame_start = 1; cl.point_cache.frame_end = NF
  t0 = time.time()
  for f in range(1, NF + 1): sc.frame_set(f)
  sel([g]); bpy.ops.object.modifier_apply(modifier='settle'); sc.frame_set(1)
  g.vertex_groups.remove(g.vertex_groups['tw_settle_pin']); bpy.data.objects.remove(col, do_unlink=True)
  P1 = np.array([W @ v.co for v in g.data.vertices])
  # keep the cloth's large drag folds, drop its small dents: Blender cloth on a decimated (uneven) triangle shell
  # buckles into fist-sized lumps (crumpled paper, 12 Dec) where a real knit just lies smooth. The displacement
  # field is smoothed over the mesh (smooth iterations), then re-applied.
  k = int(S.get('smooth', 8))
  if k > 0:
    adj = [[] for _ in range(len(P1))]
    for ed in g.data.edges: a_, b_ = ed.vertices; adj[a_].append(b_); adj[b_].append(a_)
    D = P1 - P0
    # a worn garment hangs from where it is held: it does not lengthen. The settle let a tee slide 5 cm down over the
    # crotch, and that hem went into the lap when sitting (poke 0.9%, 12 Dec)
    D[:, 2] = np.maximum(D[:, 2], -S.get('max_drop', 0.01))
    for _ in range(k): D = 0.5 * D + 0.5 * np.array([D[a].mean(0) if a else D[i] for i, a in enumerate(adj)])
    P1 = P0 + D; Wi = W.inverted()
    for v, x in zip(g.data.vertices, P1): v.co = Wi @ Vector(x)
    g.data.update()
  d = np.linalg.norm(P1 - P0, axis=1)
  print('SETTLE', g.name, len(P1), 'verts', NF, 'frames', round(time.time() - t0, 1), 's moved mm p50/p95/max', np.round(np.percentile(d * 1000, [50, 95, 100]), 1).tolist(), flush=True)

def folds(g, spec, M=None):
  if os.environ.get('FOLDS', '1') != '1': return
  """soft folds of real worn cloth: bunching rings around each limb (strongest near the listed joints: knees, ankles,
  elbows, waist) plus a few long drape lines, as surface displacement along the normal. Cloth that is an exact offset
  of the skin reads as paint or a wetsuit (leggings, 11 Dec)."""
  if not spec: return
  amp, wave = spec.get('amp', 0.006), spec.get('wave', 0.06); J = [(M[j] @ bh(j)) if M else bh(j) for j in spec.get('joints', [])]
  bm = bmesh.new(); bm.from_mesh(g.data); bm.normal_update(); ph = random.random() * 6.28
  dl = bm.verts.layers.deform.active; names = [vg.name for vg in g.vertex_groups]
  for v in bm.verts:
    # axis of the bone that carries this point: rings run across it
    b = None
    if dl and v[dl]:
      gi = max(v[dl].items(), key=lambda x: x[1])[0]; b = arm.data.bones.get(names[gi]) if gi < len(names) else None
    ax = (arm.matrix_world.to_3x3() @ (b.tail_local - b.head_local)).normalized() if b else Vector((0, 0, 1))
    if b and M: ax = (M[b.name].to_3x3() @ ax).normalized()
    # anisotropic noise: squeezed along the bone (creases run across the limb and wander), ridged so a crease is
    # a sharp fold between soft bulges, not a sine ring (the first sine version read as a quilted tube)
    q = v.co + Vector((ph, ph * 0.7, ph * 1.3))
    along = q.dot(ax); side = q - ax * along
    c = Vector((along / wave * 2.0, side.x / (wave * 3.0), side.y / (wave * 3.0) + side.z / (wave * 3.0)))
    r = 1.0 - abs(mnoise.noise(c))
    r = r * r
    lumpy = mnoise.noise(q * (1.0 / (wave * 4)))
    near = max([math.exp(-((v.co - j).length / 0.10) ** 2) for j in J] or [0.0])
    v.co += v.normal * amp * (r * (0.25 + 1.1 * near) + spec.get('lumpy', 0.35) * lumpy)
  bm.to_mesh(g.data); bm.free(); g.data.update()

def pucker(g, Pk):
  """moccasin toe seam: a U-shaped seam on top of the toe box where the vamp is sewn to the gathered upper; small
  gathers (bumps along the seam) and a raised welt. Per foot (x sign); -Y is the front."""
  if not Pk: return
  bm = bmesh.new(); bm.from_mesh(g.data); bm.normal_update(); bm.verts.ensure_lookup_table(); W = g.matrix_world; Wi = W.inverted()
  P = np.array([W @ v.co for v in bm.verts]); N = np.array([(W.to_3x3() @ v.normal).normalized() for v in bm.verts])
  moved = 0
  for sgn in (1, -1):
    m = P[:, 0] * sgn > 0
    if m.sum() < 20: continue
    Q = P[m]; zb = Q[:, 2].min(); ymin, ymax = Q[:, 1].min(), Q[:, 1].max(); Lf = ymax - ymin
    toe = m & (P[:, 1] < ymin + 0.45 * Lf) & (P[:, 2] > zb + 0.02) & (N[:, 2] > 0.2)
    if toe.sum() < 10: continue
    T_ = P[toe]; cx = T_[:, 0].mean(); hw = (T_[:, 0].max() - T_[:, 0].min()) / 2
    a = hw * Pk.get('w', 0.62); cy = ymin + Pk.get('back', 0.36) * Lf; b = Pk.get('len', 0.28) * Lf   # U opens backwards
    for i in np.nonzero(toe)[0]:
      dx = (P[i, 0] - cx) / a; dy = (P[i, 1] - cy) / b
      if dy > 0.15: continue
      rr_ = math.hypot(dx, min(dy, 0.0)) if dy < 0 else abs(dx)
      d = (rr_ - 1.0) * min(a, b)   # ~ metres from the seam line
      if abs(d) > 0.006: continue
      t = math.atan2(min(dy, 0.0), dx) * min(a, b) if dy < 0 else (P[i, 1] - cy)   # position along the seam
      gather = max(0.0, math.sin(t / Pk.get('pitch', 0.007) * 2 * math.pi)) * Pk.get('amp', 0.0016) * (1 if d > 0 else 0.4)   # gathers on the upper side of the seam
      welt = Pk.get('welt', 0.0012) * math.exp(-(d / 0.0018) ** 2)
      bm.verts[int(i)].co = Wi @ Vector(P[i] + N[i] * (gather + welt)); moved += 1
  bm.to_mesh(g.data); bm.free(); g.data.update(); print('PUCKER', g.name, moved, flush=True)

def hem_edge(g, amp, freq):
  """natural cut-hide edge: boundary points wander in and out along the surface"""
  if amp <= 0: return
  bm = bmesh.new(); bm.from_mesh(g.data); bm.verts.ensure_lookup_table()
  ph = random.random() * 10
  for v in bm.verts:
    if not v.is_boundary: continue
    e = [e for e in v.link_edges if not e.is_boundary]
    if not e: continue
    inward = (e[0].other_vert(v).co - v.co).normalized()
    u = v.co.x * 7.1 + v.co.y * 5.3 + v.co.z * 3.7
    k = 0.5 * math.sin(u * freq + ph) + 0.3 * math.sin(u * freq * 2.3 + 1.7 * ph) + 0.2 * random.uniform(-1, 1)
    v.co += inward * amp * max(0.0, k + 0.5)
  bm.to_mesh(g.data); bm.free()

# ---- materials: real scans regraded to the material's real colour (hide/fur/cloth colours from real garments)
def srgb2lin(x): return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
def lin2srgb(x): return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(np.clip(x, 0, None), 1 / 2.4) - 0.055)
def fetch(i):
  import urllib.request as u
  out = {}
  for k, kk in (('Diffuse', 'd'), ('nor_gl', 'n'), ('arm', 'arm')):
    p = '%s/%s_%s.jpg' % (TEX, i, kk); out[kk] = p
    if os.path.exists(p): continue
    f = json.loads(u.urlopen(u.Request('https://api.polyhaven.com/files/' + i, headers={'User-Agent': 'tidewright-pipeline'}), timeout=60).read())
    open(p, 'wb').write(u.urlopen(u.Request(f[k]['2k']['jpg']['url'], headers={'User-Agent': 'tidewright-pipeline'}), timeout=300).read())
  return out
def img_read(path):
  """uint8 H x W x 3 (sRGB, top row first). PIL when there, else Blender's own loader: the pod's Blender 4.5 Python
  has no PIL and every make.py died on it (wearshoes2 on p49, 12 Dec)."""
  try:
    from PIL import Image
    return np.asarray(Image.open(path).convert('RGB'))
  except ImportError: pass
  im = bpy.data.images.load(path, check_existing=False); im.colorspace_settings.name = 'Non-Color'
  w, h = im.size; px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); bpy.data.images.remove(im)
  return (np.clip(px.reshape(h, w, 4)[::-1, :, :3], 0, 1) * 255 + 0.5).astype(np.uint8)
def img_write(path, a, quality=90):
  """a: uint8 H x W x 3|4, top row first. Format from the extension (png / jpg)."""
  try:
    from PIL import Image
    Image.fromarray(a, 'RGBA' if a.shape[2] == 4 else 'RGB').save(path, **({'quality': quality} if path.endswith('.jpg') else {})); return
  except ImportError: pass
  h, w, c = a.shape; f = np.ones((h, w, 4), np.float32); f[..., :c] = a / 255.
  im = bpy.data.images.new('tw_out', w, h, alpha=(c == 4)); im.colorspace_settings.name = 'Non-Color'
  im.pixels.foreach_set(f[::-1].ravel()); im.filepath_raw = path
  im.file_format = 'JPEG' if path.endswith('.jpg') else 'PNG'
  if path.endswith('.jpg'): bpy.context.scene.render.image_settings.quality = quality
  im.save(); bpy.data.images.remove(im)
def graded(i, m):
  """scan albedo -> its own pattern around the target mean linear colour (contrast keeps the scan's grain)"""
  src = fetch(i); key = '%s_%s' % (i, '_'.join('%.3f' % c for c in m.get('albedo', [0, 0, 0])) + '_%.2f' % m.get('contrast', 1))
  p = '%s/%s_g.png' % (TEX, key)
  if not os.path.exists(p):
    a = srgb2lin(img_read(src['d']).astype(np.float32) / 255.)
    if 'albedo' in m:
      lum = a @ np.array([0.2126, 0.7152, 0.0722]); rel = lum / max(1e-4, lum.mean())
      rel = 1 + (rel - 1) * m.get('contrast', 1.0)
      t = np.array(m['albedo'], np.float32)
      # keep a share of the scan's own colour variation (hide is never one flat tint)
      cv = a / np.maximum(1e-4, lum[..., None]); cv = cv / np.maximum(1e-4, cv.reshape(-1, 3).mean(0))
      a = rel[..., None] * t * (1 + (cv - 1) * m.get('colour_var', 0.3))
    img_write(p, (np.clip(lin2srgb(np.clip(a, 0, 1)), 0, 1) * 255).astype(np.uint8))
  return p, src
def material(name):
  m = MATS[name]; mat = bpy.data.materials.new('wear_' + name); mat.use_nodes = True; nt = mat.node_tree
  bsdf = nt.nodes['Principled BSDF']; tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
  nt.links.new(tc.outputs['UV'], mp.inputs[0])
  pd, src = graded(m['scan'], m)
  def tex(p, non_color):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p)
    if non_color: t.image.colorspace_settings.name = 'Non-Color'
    nt.links.new(mp.outputs[0], t.inputs[0]); return t
  # COLOR_0 ('Col': mottle, then weathering) multiplies the scan, in our own sheets as in the game (glTF spec); the
  # exporter writes COLOR_0 only when the material uses it. Every part gets a 'Col' (white if nothing else)
  vcn = nt.nodes.new('ShaderNodeVertexColor'); vcn.layer_name = 'Col'; mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
  nt.links.new(tex(pd, False).outputs[0], mul.inputs[6]); nt.links.new(vcn.outputs['Color'], mul.inputs[7]); nt.links.new(mul.outputs[2], bsdf.inputs['Base Color'])
  ta = tex(src['arm'], True); spx = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(ta.outputs[0], spx.inputs[0])
  # dry hide/cloth: roughness floor (qa/delight ROUGH_MIN 0.45), no metal, low specular (qa/low_spec.py)
  mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; mx.inputs[1].default_value = m.get('rough_min', 0.55)
  nt.links.new(spx.outputs['Green'], mx.inputs[0]); nt.links.new(mx.outputs[0], bsdf.inputs['Roughness'])
  bsdf.inputs['Metallic'].default_value = 0.0
  try: bsdf.inputs['Specular IOR Level'].default_value = m.get('spec', 0.15)
  except KeyError: pass
  tn = tex(src['n'], True); nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = m.get('normal', 1.0)
  nt.links.new(tn.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bsdf.inputs['Normal'])
  if m.get('sheen'):
    # sheen is tinted by the hide's own colour: glTF exports KHR_materials_sheen sheenColor from the TINT, and the
    # default white tint at weight 0.4 came out as sheenColor 1.0, a pale silvery film over a dark suede coat in the
    # outfit render (11 Dec)
    try:
      al = m.get('albedo', [0.2, 0.15, 0.1]); k = min(1.0, m['sheen'] * 2.0)
      bsdf.inputs['Sheen Weight'].default_value = 1.0
      bsdf.inputs['Sheen Tint'].default_value = (min(1, al[0] * k * 2), min(1, al[1] * k * 2), min(1, al[2] * k * 2), 1.0)
    except KeyError: pass
  mat['tw_tex_m'] = m.get('tex_m', 0.5)
  return mat
def uv_real_scale(g, tex_m):
  """real-scale planar UVs per face on its dominant axis (1 UV unit = tex_m metres, the scan's real size): no
  stretching, no smart-project islands at odd scales; seams sit where the surface turns past 45 degrees"""
  me = g.data
  if not me.uv_layers: me.uv_layers.new(name='UVMap')
  uv = me.uv_layers.active.data; W = g.matrix_world
  for p in me.polygons:
    n = p.normal; ax = max(range(3), key=lambda i: abs(n[i]))
    u_, v_ = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[ax]; sgn = 1 if n[ax] >= 0 else -1
    for li in p.loop_indices:
      co = W @ me.vertices[me.loops[li].vertex_index].co
      uv[li].uv = (sgn * co[u_] / tex_m if ax != 2 else co[u_] / tex_m, co[v_] / tex_m)
  me.uv_layers.active.name = 'UVMap'
def mottle(g, amp, scale):
  """large-scale tone variation of real hides/cloth (smoke, wear, sun) as vertex colour (glTF COLOR_0 multiplies
  base colour, so it survives export; shader noise would not)"""
  if amp <= 0: return
  me = g.data; ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER'); W = g.matrix_world; ph = random.random() * 100
  for li, l in enumerate(me.loops):
    c = W @ me.vertices[l.vertex_index].co; x = c * (1.0 / scale)
    n = (math.sin(x.x * 2.1 + ph) * math.sin(x.y * 1.7 + 0.3 * ph) + 0.6 * math.sin(x.z * 2.9 + x.x * 1.3 + ph) + 0.4 * math.sin((x.y - x.z) * 4.3)) / 2.0
    k = max(0.0, min(1.0, 1.0 + amp * n))
    ca.data[li].color = (k, k * (1 + 0.15 * amp * n), k * (1 + 0.3 * amp * n), 1.0)
  me.color_attributes.active_color = ca
  for mat in me.materials:
    nt = mat.node_tree; b = nt.nodes['Principled BSDF']
    if not b.inputs['Base Color'].links: continue   # plain hardware (zips, buckles): flat colour, no scan to mottle
    lk = b.inputs['Base Color'].links[0]; src = lk.from_socket
    at = nt.nodes.new('ShaderNodeVertexColor'); at.layer_name = 'Col'; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
    mx.inputs['Factor'].default_value = 1.0; nt.links.new(src, mx.inputs[6]); nt.links.new(at.outputs['Color'], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])

# ---- skin: weights from the body surface under each point
def skin(g, smooth=0):
  g.vertex_groups.clear()
  for vg in body.vertex_groups: g.vertex_groups.new(name=vg.name)
  dt = g.modifiers.new('dt', 'DATA_TRANSFER'); dt.object = body; dt.use_vert_data = True; dt.data_types_verts = {'VGROUP_WEIGHTS'}
  dt.vert_mapping = 'POLYINTERP_NEAREST'; dt.layers_vgroup_select_src = 'ALL'; dt.layers_vgroup_select_dst = 'NAME'
  sel([g]); bpy.ops.object.modifier_apply(modifier='dt')
  if smooth:
    bpy.ops.object.mode_set(mode='WEIGHT_PAINT')
    bpy.ops.object.vertex_group_smooth(group_select_mode='ALL', factor=0.5, repeat=smooth, expand=0.0)
    bpy.ops.object.mode_set(mode='OBJECT')
  bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
  bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
  used = {x.group for v in g.data.vertices for x in v.groups if x.weight > 0}
  for vg in [vg for vg in g.vertex_groups if vg.index not in used]: g.vertex_groups.remove(vg)
  g.parent = arm; g.matrix_parent_inverse = arm.matrix_world.inverted()
  m = g.modifiers.new('arm', 'ARMATURE'); m.object = arm
def adopt(g):
  """garment cut from the proxy: keep its weights, drop empty groups, bind to the skeleton"""
  sel([g]); bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
  bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
  used = {x.group for v in g.data.vertices for x in v.groups if x.weight > 0}
  for vg in [vg for vg in g.vertex_groups if vg.index not in used]: g.vertex_groups.remove(vg)
  g.parent = arm; g.matrix_parent_inverse = arm.matrix_world.inverted()
  m = g.modifiers.new('arm', 'ARMATURE'); m.object = arm
def conform_rigid(o, bone, gap=0.008):
  """a rigid item resting on the body (pack on the back) takes the body's shape where it would sink in: points inside
  the Idle-posed skin (seen from the bone it rides) go out to gap. A flat pack top cut 3-4.6 cm into the shoulder
  blades and the old fold excuse hid it (planted-fault tests, 12 Dec)."""
  a_ = play('Idle_Loop')
  if not a_: return
  sc.frame_set(int(a_.frame_range[0])); dg.update()
  pb = arm.pose.bones[bone]; D = arm.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted() @ arm.matrix_world.inverted(); Di = D.inverted()
  _, PV = body_bvh(True, GATE); bt_ = BVHTree.FromPolygons([Di @ Vector(p) for p in PV], [tuple(p.vertices) for p in GATE.data.polygons])
  W = o.matrix_world; Wi = W.inverted(); n_ = 0
  for v in o.data.vertices:
    x = W @ v.co; loc, nrm, fi, d = bt_.find_nearest(x)
    if fi is None: continue
    sd = (x - loc).dot(nrm)
    if sd < gap and (x - loc).length < 0.08: v.co = Wi @ (x + nrm * (gap - sd)); n_ += 1
  o.data.update(); rest_pose(); print('CONFORM', o.name, n_, 'points moved out to the back', flush=True)
def rigid(o, bone):
  """rigid wearable: one bone, weight 1"""
  o.vertex_groups.clear(); vg = o.vertex_groups.new(name=bone); vg.add(range(len(o.data.vertices)), 1.0, 'REPLACE')
  o.parent = arm; o.matrix_parent_inverse = arm.matrix_world.inverted(); m = o.modifiers.new('arm', 'ARMATURE'); m.object = arm

# ---- collision proxy: the envelope skinned like the body. Image-to-3D bodies are many loose shells with mixed face
# winding, so a signed distance to the raw body flips sign at random (the first fit loop pushed points INTO the body).
# The proxy is one watertight, outward-facing surface that moves like the skin: poke = garment point inside the proxy.
PROXY = bpy.data.objects.new('proxy', ENV.data.copy()); sc.collection.objects.link(PROXY); PROXY.data.materials.clear()
skin(PROXY, R.get('weight_smooth', 0)); PROXY.hide_render = True
# GATE surface: base-layer bodies are watertight once their glTF UV-seam splits are merged; gate against that skin
# itself. The voxel envelope (kept for cutting shells and for image-to-3D bodies with loose shells) fills creases and
# carried thigh weights onto the lower belly: it read a belt 3x deeper in the thigh than the real skin (Ama, 11 Dec).
GATE = PROXY
if os.environ.get('GATE_SRC', 'auto') != 'envelope':
  _me = body.data.copy(); _bm = bmesh.new(); _bm.from_mesh(_me); bmesh.ops.remove_doubles(_bm, verts=_bm.verts, dist=1e-4)
  if not any(not e.is_manifold for e in _bm.edges):
    _bm.to_mesh(_me); _bm.free(); GATE = bpy.data.objects.new('gate_skin', _me); sc.collection.objects.link(GATE)
    GATE.matrix_world = body.matrix_world.copy(); _me.materials.clear(); GATE.hide_render = True
    for vg in body.vertex_groups: GATE.vertex_groups.new(name=vg.name)   # same order: the mesh's deform weights index them
    GATE.parent = arm; GATE.matrix_parent_inverse = arm.matrix_world.inverted(); _m = GATE.modifiers.new('arm', 'ARMATURE'); _m.object = arm
    print('GATE body skin (seam-merged, watertight)', len(_me.vertices), flush=True)
  else: _bm.free(); print('GATE voxel envelope (body not watertight)', flush=True)
# ---- clip gate
mo = imp(MOTION) if MOTION else []
acts = {a.name: a for a in bpy.data.actions}
# children and other body types are shorter than the clips' adult pelvis height: the people pipeline stores
# tw.pelvis_scale on the armature; the pelvis translation track is scaled by it (people thread, 12 Dec)
try: PELVIS_S = float(json.loads(arm.get('tw', '{}')).get('pelvis_scale', 1.0))
except Exception: PELVIS_S = 1.0
if abs(PELVIS_S - 1.0) > 1e-4 and os.environ.get('PELVIS_PRESCALED', '0') != '1':
  for a_ in acts.values():
    for fc in a_.fcurves:
      if fc.data_path == 'pose.bones["pelvis"].location':
        for kp in fc.keyframe_points: kp.co[1] *= PELVIS_S; kp.handle_left[1] *= PELVIS_S; kp.handle_right[1] *= PELVIS_S
  print('PELVIS_SCALE', PELVIS_S, flush=True)
for o in mo: bpy.data.objects.remove(o, do_unlink=True)
def play(nm):
  a = next((x for n, x in acts.items() if n == nm or n.startswith(nm + '_') or n.startswith(nm)), None)
  if not a: return None
  arm.animation_data.action = a
  if hasattr(a, 'slots') and len(a.slots): arm.animation_data.action_slot = a.slots[0]
  return a
def rest_pose():
  arm.animation_data.action = None
  for pb in arm.pose.bones: pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
  dg.update()
def pose_spec(spec):
  """'Clip@fraction[*amount]' -> (clip, fraction, amount). amount < 1 = that share of the way from the bind pose to
  the clip's pose (bone rotations slerped from identity, locations scaled): 'Idle_Loop@0.5*0.6' = arms 60% of the way
  down from the A rest to Idle"""
  nm, _, am = spec.partition('*'); nm, fr = (nm.split('@') + ['0.5'])[:2]
  return nm, float(fr), float(am or 1.0)
def set_pose(spec):
  """pose the skeleton at a build-pose spec (see pose_spec); returns the action or None (left in the bind pose)"""
  nm, fr, am = pose_spec(spec); a = play(nm)
  if not a: rest_pose(); return None
  sc.frame_set(int(a.frame_range[0] + fr * (a.frame_range[1] - a.frame_range[0]))); dg.update()
  if am < 1.0:
    vals = {pb.name: (pb.rotation_quaternion.copy(), pb.location.copy()) for pb in arm.pose.bones}
    arm.animation_data.action = None
    from mathutils import Quaternion
    for pb in arm.pose.bones:
      q, l = vals[pb.name]; pb.rotation_quaternion = Quaternion((1, 0, 0, 0)).slerp(q.normalized(), am); pb.location = l * am
    dg.update()
  return a
PINIDX = {}
def clip_gate(parts, frames=5):
  """parts: garment objects (skinned/rigid). Returns per-clip poke share, depth p99, worst per-vertex depth (rest
  vertex index order of the first part), stretch p99 of soft parts."""
  per = {}; worst = {p.name: np.zeros(len(p.data.vertices)) for p in parts}; TARGET.clear()
  # CLOTH parts (capes, cloaks: tw_cloth) are judged as cloth, not as skinned shells: the game simulates them (pinned
  # where tw_pin says, colliding with the body). Skinned, a cape over the arms tore 4.7x when an arm went up and the
  # arm went through it (11 Dec). Here each clip is played frame by frame with Blender cloth on the skinned cape
  # (pins ride the skin) colliding with the moving body, and the gates read the simulated cloth.
  CLOTHP = [p for p in parts if p.get('tw_cloth')]
  def add_cloth(p):   # a FRESH cloth modifier per clip: touching settings did not free the cache, and the clip
    # before (same frame numbers) was played back instead of simulated (the cape stayed where Idle left it)
    if 'gcloth' in p.modifiers: p.modifiers.remove(p.modifiers['gcloth'])
    cfg = json.loads(p['tw_cloth']); cl_ = p.modifiers.new('gcloth', 'CLOTH'); st_ = cl_.settings; st_.quality = int(os.environ.get('CLOTH_Q', 24)); st_.mass = cfg.get('mass', 0.6); st_.air_damping = 2.0   # quality 12 let a fast knockback fall slip the cape through the collarbones (Ama, 12 Dec)
    st_.tension_stiffness = st_.compression_stiffness = 200; st_.shear_stiffness = 60   # leather barely stretches
    st_.bending_stiffness = cfg.get('bend', 4.0); st_.vertex_group_mass = 'tw_pin'
    cs_ = cl_.collision_settings; cs_.distance_min = 0.004; cs_.use_self_collision = False; cs_.collision_quality = 4
    return cl_
  for p in CLOTHP:
    if 'gcol' not in GATE.modifiers:
      GATE.modifiers.new('gcol', 'COLLISION'); GATE.collision.thickness_outer = 0.004; GATE.collision.cloth_friction = 2
    if 'cloth_ground' not in bpy.data.objects:   # the ground is a solid too: a cape lands on it when the wearer lies down
      bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0)); gp_ = bpy.context.active_object; gp_.name = 'cloth_ground'; gp_.hide_render = True
      gp_.modifiers.new('gcol', 'COLLISION'); gp_.collision.thickness_outer = 0.004; gp_.collision.cloth_friction = 5
  def pose_at(act, t): return {(fc.data_path, fc.array_index): fc.evaluate(t) for fc in act.fcurves if fc.data_path.startswith('pose.bones')}
  def apply_pose(vals):
    for pb in arm.pose.bones: pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
    for (path, i), v in vals.items():
      try: arm.path_resolve(path)[i] = v
      except Exception: pass
    for pb in arm.pose.bones:
      q = pb.rotation_quaternion
      if q.magnitude > 1e-6: pb.rotation_quaternion = q.normalized()
  def blend(v0, v1, w):
    v1 = dict(v1)
    for path in {k[0] for k in v1 if k[0].endswith('rotation_quaternion')}:   # q and -q are one rotation: a plain lerp
      d_ = sum(v0.get((path, i), 1.0 if i == 0 else 0.0) * v1.get((path, i), 1.0 if i == 0 else 0.0) for i in range(4))   # through
      if d_ < 0:                                                                   # zero spun bones 360 deg and flung the cape
        for i in range(4): v1[(path, i)] = -v1.get((path, i), 1.0 if i == 0 else 0.0)
    return {k: (1 - w) * v0.get(k, v1.get(k, 1.0 if k[0].endswith('rotation_quaternion') and k[1] == 0 else 0.0)) + w * v1.get(k, v0.get(k, 0.0)) for k in set(v0) | set(v1)}
  PRE_SETTLE, PRE_BLEND = int(os.environ.get('CLOTH_SETTLE', 20)), int(os.environ.get('CLOTH_BLEND', 12))
  CFPS = float(os.environ.get('CLIP_FPS', 0))   # e.g. 60: every in-between pose at 60 per second (sub-frames), not 5 per clip
  def _frames(f0, f1):
    S_ = sorted(set(int(x) for x in np.linspace(f0, f1, frames)))
    if CFPS:
      st_ = sc.render.fps / sc.render.fps_base / CFPS; S_ = list(np.arange(f0, f1 + 1e-6, st_)) if not CLOTHP else list(range(f0, f1 + 1))   # cloth steps whole frames (12 substeps each)
    if not CLOTHP:
      for f in S_: sc.frame_set(int(f), subframe=float(f - int(f))); yield f
      return
    # cloth: every clip starts from the settled Idle drape and blends into the clip's first pose, as the game does
    # (a cape started in a clip's first pose took that skinned, already stretched shape as its rest: 'stretch 4.7')
    act = arm.animation_data.action; arm.animation_data.action = None
    nm_i, fr_i = (BUILD_POSE.split('*')[0].split('@') + ['0.5'])[:2]; ia = next((x for n_, x in acts.items() if n_.startswith(nm_i)), None)
    v_idle = pose_at(ia, ia.frame_range[0] + float(fr_i) * (ia.frame_range[1] - ia.frame_range[0])) if ia else {}
    v_0 = pose_at(act, f0); K = PRE_SETTLE + PRE_BLEND
    for p in CLOTHP:
      pc = add_cloth(p).point_cache; pc.frame_start = 1; pc.frame_end = K + (f1 - f0) + 2
    apply_pose(v_idle); sc.frame_set(0); sc.frame_set(1)
    for k in range(2, K + 1):
      apply_pose(v_idle if k <= PRE_SETTLE else blend(v_idle, v_0, (k - PRE_SETTLE) / PRE_BLEND)); sc.frame_set(k)
    for f in range(f0, f1 + 1):
      apply_pose(blend(pose_at(act, f), pose_at(act, f), 1.0)); sc.frame_set(K + 1 + f - f0)
      if f in S_: yield f
    for p in CLOTHP: p.modifiers.remove(p.modifiers['gcloth'])
    arm.animation_data.action = act
  for p in parts: TARGET[p.name] = np.full(len(p.data.vertices), -1)
  # reference = the BUILD pose (the shape the garment was made in, arms down), not the T rest: stretch and coverage
  # are judged against how the cloth hangs when worn
  def ref_pose():
    rest_pose()
    if BUILD_POSE and BUILD_POSE != 'rest': set_pose(BUILD_POSE)
  ref_pose(); rest = {}
  for p in parts:
    e = p.evaluated_get(dg); me = e.to_mesh(); rest[p.name] = np.array([p.matrix_world @ v.co for v in me.vertices]); e.to_mesh_clear()
  edges = {p.name: np.array([e.vertices[:] for e in p.data.edges]) for p in parts}
  # rest baseline: garment points already under a loose body shell at rest (hair over the shoulders, a baked flap)
  # count only if a pose pushes them deeper; the outward direction for the fit loop = body normal under each point
  ref_pose(); bt0, PV0 = body_bvh(True, GATE); sd0 = {}; OUTN.clear()
  from mathutils.kdtree import KDTree
  kd = KDTree(len(PV0))
  for i, x in enumerate(PV0): kd.insert(Vector(x), i)
  kd.balance(); SRC = {p.name: np.array([kd.find(Vector(x))[1] for x in rest[p.name]]) for p in parts}
  pme = GATE.data; PE = np.array([e.vertices[:] for e in pme.edges]); PL0 = np.linalg.norm(PV0[PE[:, 0]] - PV0[PE[:, 1]], axis=1)
  under = np.zeros(len(PV0), bool)
  for p in parts: under[SRC[p.name]] = True
  PEu = under[PE[:, 0]] & under[PE[:, 1]] & (PL0 > 1e-3)
  for p in parts:
    s0 = np.empty(len(rest[p.name])); nn = np.zeros((len(rest[p.name]), 3))
    for i, x in enumerate(rest[p.name]):
      loc, n, fi, d = bt0.find_nearest(Vector(x)); s0[i] = (Vector(x) - loc).dot(n) if fi is not None else 1.0; nn[i] = n if fi is not None else (0, 0, 1)
    # REST_BASELINE=1 only for image-to-3D bodies with baked clothes/hair shells; base-layer bodies count every point
    sd0[p.name] = np.minimum(s0, 0.0) if os.environ.get('REST_BASELINE') == '1' else np.zeros(len(s0)); OUTN[p.name] = nn
  # COVERAGE: body points the garment must cover (its region, 1.5 cm inside every hem) must have garment above them
  # along their normal within 6 cm, at rest and in every clip. The poke gate alone passed shoes with the toes out.
  cov_parts = [p for p in parts if p.get('tw_soft')]
  cov_mask = np.zeros(len(body.data.vertices), bool)
  for spc in COVER_SPECS: cov_mask |= body_region(spc, R.get('cover_margin', 0.015))   # long trouser legs ride up the shin when the knees tuck (roll): 'cover_margin' per item
  cov_idx = np.nonzero(cov_mask)[0][::3]
  def coverage():
    if not len(cov_idx) or not cov_parts: return 1.0
    vs, fs = [], []
    for p in cov_parts:
      e = p.evaluated_get(dg); me = e.to_mesh(); o_ = len(vs); vs += [p.matrix_world @ v.co for v in me.vertices]; fs += [tuple(o_ + i for i in pl.vertices) for pl in me.polygons]; e.to_mesh_clear()
    gt = BVHTree.FromPolygons(vs, fs); btb, _ = body_bvh(True)
    eb = body.evaluated_get(dg); bme = eb.to_mesh(); bme.calc_normals_split() if hasattr(bme, 'calc_normals_split') else None
    hit = 0
    for i in cov_idx:
      v = bme.vertices[int(i)]; x = BW @ v.co; n = (BW.to_3x3() @ v.normal).normalized()
      if gt.ray_cast(x + n * 0.001, n, R.get('cover_reach', 0.06))[0] is not None: hit += 1   # a cape hangs off the back: its own reach
      elif btb.ray_cast(x + n * 0.002, n, 0.06)[0] is not None: hit += 1   # faces another body part (between toes, under the arm): not visible
      elif gt.ray_cast(x + n * 0.008, -n, 0.02)[0] is not None: hit += 1   # cloth squeezed flat to the skin (or just under it in a pinch) still covers it
      elif os.environ.get('COVDBG'): MISS.append((int(i), tuple(round(c, 3) for c in x), tuple(round(c, 2) for c in n)))
    eb.to_mesh_clear(); return hit / len(cov_idx)
  # HIDDEN SKIN (people thread's hide_covered, 12 Dec; as shipped games do): body skin that stays under this garment in
  # EVERY gated frame (garment over it along its normal within 5 cm, or skin just poking through cloth <= 8 mm) and
  # sits more than hide_margin (6 cm) inside every hem is not drawn while the item is worn (exported as tw.hide_skin).
  # Cloth pressed into hidden skin then shows as cloth: such pokes (<= HIDE_DEPTH deep) are not failures. The mask is
  # the AND over all frames, so skin a hem uncovers in any clip (shorts riding up) is never hidden.
  HIDE_ON = os.environ.get('HIDE_SKIN', '1') == '1' and bool(COVER_SPECS)
  hide_parts = [p for p in parts if p.get('tw_soft') and not p.get('tw_cloth') and not p.get('tw_dangle')]
  HIDE['cand'] = None; HIDE['rec'] = {}
  if HIDE_ON and hide_parts:
    hm = np.zeros(len(body.data.vertices), bool)
    for spc in COVER_SPECS: hm |= body_region(spc, R.get('hide_margin', 0.06))
    HIDE['cand'] = hm
    kdb = KDTree(len(body.data.vertices))
    for v in body.data.vertices: kdb.insert(BW @ v.co, v.index)
    kdb.balance(); HIDE['g2b'] = np.array([kdb.find(GATE.matrix_world @ v.co)[1] for v in GATE.data.vertices])
  HIDE_DEPTH = float(os.environ.get('HIDE_DEPTH', R.get('hide_depth', 0.02)))
  def hide_track():
    c = HIDE['cand']
    if c is None or not c.any(): return
    vs, fs = [], []
    for p in hide_parts:
      e = p.evaluated_get(dg); me = e.to_mesh(); o_ = len(vs); vs += [p.matrix_world @ v.co for v in me.vertices]; fs += [tuple(o_ + i for i in pl.vertices) for pl in me.polygons]; e.to_mesh_clear()
    gt = BVHTree.FromPolygons(vs, fs); eb = body.evaluated_get(dg); bme = eb.to_mesh(); R3 = BW.to_3x3()
    for i in np.nonzero(c)[0]:
      v = bme.vertices[int(i)]; x = BW @ v.co; n = (R3 @ v.normal).normalized()
      if gt.ray_cast(x + n * 0.001, n, 0.05)[0] is None and gt.ray_cast(x + n * 0.008, -n, 0.02)[0] is None: c[i] = False
    eb.to_mesh_clear()
  # LEG COLLISION (the game's rule, people/rig.py collide + tw.collide): garment points in the band below the hip are
  # pushed out of the posed thigh/calf capsules, as the game's vertex shader does. Without it a belt or hem at the hip
  # crease read as poking when the flexed thigh rose into it (crouch, throw), though in game the thigh shoves it aside.
  LEG = ('thigh_l', 'thigh_r', 'calf_l', 'calf_r', 'upperarm_l', 'upperarm_r', 'lowerarm_l', 'lowerarm_r')
  def segs_now(): return [(np.array(arm.matrix_world @ arm.pose.bones[n].head), np.array(arm.matrix_world @ arm.pose.bones[n].tail)) for n in LEG]
  def seg_t(p, a_, b_):
    ab = b_ - a_; t_ = np.clip(((p - a_) @ ab) / (ab @ ab), 0, 1); return t_, np.linalg.norm(p - (a_ + t_[:, None] * ab), axis=1)
  ref_pose(); S0 = segs_now(); NB = 8; LR = np.zeros((len(LEG), NB))
  gi = {g.name: g.index for g in GATE.vertex_groups}
  for si_, n in enumerate(LEG):
    w_ = np.zeros(len(PV0))
    if n in gi:
      for v in GATE.data.vertices:
        for g in v.groups:
          if g.group == gi[n]: w_[v.index] = g.weight
    t_, d_ = seg_t(PV0, *S0[si_]); m_ = (w_ > 0.5) & (d_ < 0.2)
    for bi in range(NB):
      mm = m_ & (np.minimum((t_ * NB).astype(int), NB - 1) == bi)
      LR[si_, bi] = np.percentile(d_[mm], 75) if mm.sum() > 5 else (LR[si_, bi - 1] if bi else 0.05)
  kk = H / 1.75; hipz = float((arm.matrix_world @ arm.pose.bones['thigh_l'].head).z) + 0.04 * kk
  CF = {p.name: np.clip((hipz + 0.15 * kk - rest[p.name][:, 2]) / (0.13 * kk), 0, 1) for p in parts}
  LEGC['R'] = LR; LEGC['hipz'] = hipz; LEGC['kk'] = kk
  def leg_push(nm_, P_):
    # legs: items with "leg_collide" (hems, skirts; faded out over the hip like the game). arms: "arm_collide"
    # (capes and mantles the swinging arm would shove aside; narrower at the shoulder socket). Exported as tw.collide.
    on_l = os.environ.get('LEG_COLLIDE', '1' if R.get('leg_collide') else '0') == '1'; on_a = bool(R.get('arm_collide'))
    if not (on_l or on_a): return P_
    p = P_; best = np.full(len(p), np.inf); tgt = p.copy(); fade = np.ones(len(p))
    for si_, (a_, b_) in enumerate(segs_now()):
      if (si_ < 4 and not on_l) or (si_ >= 4 and not on_a): continue
      t_, d_ = seg_t(p, a_, b_); r_ = LR[si_][np.minimum((t_ * NB).astype(int), NB - 1)]
      if si_ in (0, 1, 4, 5): r_ = r_ * (0.8 + 0.2 * np.clip(t_ / 0.3, 0, 1))   # narrower at the hip/shoulder socket (rig.py CHIP/CHMIN)
      q = a_ + t_[:, None] * (b_ - a_); de = d_ / r_; inn = (de < 1) & (de < best); best = np.minimum(best, de)
      tgt[inn] = q[inn] + (p[inn] - q[inn]) / (d_[inn][:, None] + 1e-9) * r_[inn][:, None]
      if si_ < 4: fade[inn] = CF[nm_][inn]
      else: fade[inn] = 1.0
    return p + (tgt - p) * fade[:, None]
  ref_pose(); MISS.clear(); COVER['rest'] = round(coverage(), 4)
  if os.environ.get('COVDBG'):
    ow = owners([Vector(m[1]) for m in MISS]); cnt = {}
    for o_ in ow: cnt[o_] = cnt.get(o_, 0) + 1
    print('COVDBG rest miss', len(MISS), sorted(cnt.items(), key=lambda x: -x[1])[:6], MISS[:12])
  for nm in CLIPS:
    a = play(nm)
    if not a: continue
    sq_n = [0]; covv = 1.0; fold_n = [0]; hid_n = [0]; gnd = [0.0]; pin_d = [0.0]
    f0, f1 = map(int, a.frame_range); pk = 0.0; dp = 0.0; st = 1.0; sk = 1.0; xs = 1.0
    if CLOTHP: print('CLOTH clip', nm, f0, f1, time.strftime('%H:%M:%S'), flush=True)
    for f in _frames(f0, f1):
      dg.update(); bt, PV = body_bvh(True, GATE)
      buried = {}
      if not CLOTHP or nm in CALM_CLIPS: hide_track()
      MISS.clear()
      # a cape swings off the back in a throw, a roll or a sprint (as a real one does): cloth coverage is judged only
      # in the clips where it hangs (standing, walking, sitting, arms folded)
      if not CLOTHP or nm in CALM_CLIPS: covv = min(covv, coverage())
      if os.environ.get('COVDBG') and MISS:
        cb = {}
        for m in MISS:
          tb_ = top_bone(body, m[0]); cb[tb_] = cb.get(tb_, 0) + 1
        print('COVDBG', nm, int(f), len(MISS), sorted(cb.items(), key=lambda x: -x[1])[:6])
      # the skin's own stretch under the garment in this frame: cloth that follows skin stretches as much as it does
      if PEu.any(): sk = max(sk, float(np.percentile(np.linalg.norm(PV[PE[PEu, 0]] - PV[PE[PEu, 1]], axis=1) / PL0[PEu], 99)))
      for p in parts:
        # dangling things (pouches, bags, pendants on a cord) swing aside in deep crouches and rolls; the game hangs
        # them on a spring (tw.dangle), so only the clips where they rest against the body are gated for them
        if p.get('tw_dangle') and nm not in DANGLE_CLIPS: continue
        e = p.evaluated_get(dg); me = e.to_mesh(); P = np.array([p.matrix_world @ v.co for v in me.vertices]); e.to_mesh_clear()
        if p.get('tw_cloth'): gnd[0] = max(gnd[0], float(-P[:, 2].min()))   # cloth below the ground plane
        if os.environ.get('CLOTHDBG') and p.get('tw_cloth'):
          nk = np.array(arm.matrix_world @ arm.pose.bones['neck_01'].head)
          print('CLOTHDBG', nm, int(f), 'centroid-neck', np.round(P.mean(0) - nk, 3), 'zmin-neck', round(float(P[:, 2].min() - nk[2]), 3), 'spread', np.round(P.std(0), 3), flush=True)
          np.savez('/tmp/w/clothdbg_%s_%d.npz' % (nm, int(f)), P=P, B=np.array(PV), F=np.array([pl.vertices[:3] for pl in p.data.polygons]))
        if not p.get('tw_rigid') and not p.get('tw_cloth'): P = leg_push(p.name, P)
        P = [Vector(x) for x in P]
        sd = np.empty(len(P)); fis = np.full(len(P), -1)
        for i, x in enumerate(P):
          loc, n, fi, d = bt.find_nearest(x)
          sd[i] = (x - loc).dot(n) if fi is not None else 1.0; fis[i] = fi if fi is not None else -1
        sd = sd - sd0[p.name]          # relative to the rest baseline (0 for points outside the body at rest)
        # PIN DEPTH (Wavecairn job 49, 12 Dec): a cape's pinned points ride the skin; one pinned at the throat ends
        # was pulled 14 mm into the chin/chest in knockback (Ama) and dragged the cloth through the collarbones. No
        # pinned point may sit more than PIN_MM (3) inside the body in any frame; no excuse (squeezed, fold) applies.
        if p.get('tw_cloth') and p.vertex_groups.get('tw_pin') is not None:
          if p.name not in PINIDX:
            gi_ = p.vertex_groups['tw_pin'].index
            PINIDX[p.name] = np.array([v.index for v in p.data.vertices if any(x.group == gi_ and x.weight > 0.5 for x in v.groups)], int)
          pi_ = PINIDX[p.name][PINIDX[p.name] < len(sd)]
          if len(pi_): pin_d[0] = max(pin_d[0], float(-sd[pi_].min()))
        # squeezed, not seen: a point pressed between two body parts (cloth under a lowered arm, behind a bent knee) is
        # enclosed by body in almost every direction. Real cloth is squeezed flat there and no camera sees it.
        EXC = np.zeros(len(P), bool)   # points excused below (squeezed, pinched, folded, hidden): their edges are not seen, not stretch-gated
        for i in np.nonzero(sd < -POKE_MM / 1000)[0]:
          x = P[i]; hits = 0
          for dv in DIRS:
            r = bt.ray_cast(x + dv * 0.002, dv, 0.08)
            if r[0] is not None: hits += 1
          if hits >= len(DIRS) - 1: sd[i] = 0.0; sq_n[0] += 1; EXC[i] = True; continue
          # skin fold: the skin point under this garment point is itself inside the body (back of the knee in a deep
          # crouch, armpit). The body rig made that fold; cloth that follows its skin cannot avoid it. Counted apart
          # (body_fold) and reported to the people pipeline, not failed here.
          sv = int(SRC[p.name][i])
          # tested from 0.5 mm OUTSIDE the skin along its own normal, by 3 fixed rays (2 of 3 odd = inside another part).
          # It used the direction to the garment point: a garment sunk into the body (planted fault, 12 Dec) made every
          # skin point under it read 'buried' and 28k sunk points were excused as folds.
          if sv not in buried:
            sl_, sn_, sf_, _ = bt.find_nearest(Vector(PV[sv])); o_ = Vector(PV[sv]) + (sn_ * float(os.environ.get("FOLD_OUT", "0.0005")) if sf_ is not None else Vector((0, 0, 0)))
            buried[sv] = sum(inside_parity(bt, o_, dv) for dv in PAR_DIRS) >= 2
          if buried[sv]: sd[i] = 0.0; fold_n[0] += 1; EXC[i] = True; continue
          # pinched in a crease: the point is still close to its own skin (<= 4.5 cm) and only shallowly (<= 15 mm) inside
          # ANOTHER body part (a squatting thigh against the waist, a lowered arm against the side). Real cloth there is
          # pressed flat between the two and covered by the flesh around it; counted with the squeezed points.
          fi_ = int(fis[i])
          if fi_ >= 0 and -sd[i] <= PINCH_D and (x - Vector(PV[sv])).length <= 0.045:
            if chain(top_bone(GATE, GATE.data.polygons[fi_].vertices[0])) != chain(top_bone(GATE, sv)): sd[i] = 0.0; sq_n[0] += 1; EXC[i] = True; continue
          # body overlap: the nearest face says inside, but rays cross the proxy an EVEN number of times (3 of 3 dirs):
          # the point sits where two body parts already overlap (a squatting thigh sunk into the belly), a fold the
          # body rig made, or a crease where the nearest-face sign flips. Counted as body_fold and reported.
          if not any(inside_parity(bt, x, dv) for dv in PAR_DIRS): sd[i] = 0.0; fold_n[0] += 1; EXC[i] = True; continue
          # hidden: the skin that pokes through here can't be seen from any camera around the person (tucked behind
          # a bent leg or arm). A real poke shows from at least 2 of 12 views.
          loc, nrm, fi, d = bt.find_nearest(x)
          if loc is not None:
            o = loc + nrm * 0.002; seen = 0
            for cv in CAMS:
              if bt.ray_cast(o, cv, 4.0)[0] is None: seen += 1
              if seen >= 2: break
            if seen < 2: sd[i] = 0.0; hid_n[0] += 1; EXC[i] = True
        inside = -sd; inside[sd > 0] = 0
        # tiny loose body shells (hair strands, fingers) can sit over a garment at rest: only count points that
        # were outside at rest pose (rest check runs as the first clip frame of Idle)
        deeper = inside > worst[p.name]; TARGET[p.name][deeper] = fis[deeper]
        worst[p.name] = np.maximum(worst[p.name], inside)
        pk = max(pk, float((sd < -POKE_MM / 1000).mean())); dp = max(dp, float(np.percentile(inside, 99)))
        if HIDE['cand'] is not None:
          bad_ = np.nonzero(sd < -POKE_MM / 1000)[0]; okh = bad_[(fis[bad_] >= 0) & (-sd[bad_] <= HIDE_DEPTH)]
          bvh_ = HIDE['g2b'][[GATE.data.polygons[int(fis[i])].vertices[0] for i in okh]] if len(okh) else np.zeros(0, int)
          HIDE['rec'].setdefault(nm, []).append((len(P), len(bad_), bvh_))
        if p.get('tw_soft') and len(edges[p.name]):
          Pn = np.array(P); E = edges[p.name]; L0 = np.linalg.norm(rest[p.name][E[:, 0]] - rest[p.name][E[:, 1]], axis=1)
          ok = L0 > max(1e-3, min(0.008, 1.5 * p.get('tw_thick', 0.003)))   # not the solidify rim (thickness edges shear when the shell bends)
          ok &= ~(EXC[E[:, 0]] | EXC[E[:, 1]])   # cloth squeezed in a crease (back of a bent knee) is pinched flat and unseen
          if not ok.any(): continue
          r = np.linalg.norm(Pn[E[:, 0]] - Pn[E[:, 1]], axis=1)[ok] / L0[ok]
          st = max(st, float(np.percentile(r, 99)))
          if os.environ.get('STRDBG') and (r > 1.8).any():
            bad_ = np.nonzero(ok)[0][r > 1.8]; mp = rest[p.name][E[bad_, 0]]
            print('STRDBG', nm, int(f), p.name, len(bad_), 'of', int(ok.sum()), 'z/H', np.round(np.percentile((mp[:, 2] - Z0) / H, [5, 50, 95]), 3), 'x', np.round(np.percentile(mp[:, 0], [5, 50, 95]), 3), 'y', np.round(np.percentile(mp[:, 1], [5, 50, 95]), 3), 'L0mm', np.round(np.percentile(L0[bad_] * 1000, [5, 50, 95]), 1))
          # the same point pairs on the skin under them (same scale: decimated garment edges are long chords, so
          # comparing with the fine skin mesh's own edges read every garment as over-stretched)
          sa, sb = SRC[p.name][E[ok, 0]], SRC[p.name][E[ok, 1]]; S0 = np.linalg.norm(PV0[sa] - PV0[sb], axis=1); okk = S0 > 5e-3
          rs = np.linalg.norm(PV[sa] - PV[sb], axis=1)[okk] / S0[okk]
          if okk.any(): xs = max(xs, float(np.percentile(r[okk] / np.maximum(rs, 1.0), 99)))   # skin that COMPRESSES (hunched shoulders) under cloth that keeps its length is not tearing: divide by max(skin, 1)
    per[nm] = {'poke': round(pk, 4), 'depth_p99_mm': round(dp * 1000, 1), 'stretch_p99': round(st, 3), 'skin_stretch_p99': round(sk, 3), 'excess_p99': round(xs, 3), 'squeezed': sq_n[0], 'body_fold': fold_n[0], 'hidden': hid_n[0], 'cover': round(covv, 4), 'ground_mm': round(gnd[0] * 1000, 1)}
    if CLOTHP: per[nm]['pin_depth_mm'] = round(pin_d[0] * 1000, 1)
  if HIDE['cand'] is not None:
    mk = HIDE['cand']
    for nm_, recs in HIDE['rec'].items():
      if nm_ not in per: continue
      ph = max([(nb - int(mk[bv_].sum())) / max(n_, 1) for n_, nb, bv_ in recs] or [0.0])
      per[nm_]['poke_raw'] = per[nm_]['poke']; per[nm_]['poke'] = round(min(per[nm_]['poke'], ph), 4)
    HIDE['mask'] = mk.copy(); print('HIDE_SKIN', IID, int(mk.sum()), 'of', len(mk), 'body verts hidden while worn', flush=True)
  rest_pose()
  if os.environ.get('POKEDBG'):
    for p in parts:
      bad = np.nonzero(worst[p.name] > POKE_MM / 1000)[0]
      if len(bad):
        P0 = rest[p.name][bad]; ow = owners(P0); cnt = {}
        for o in ow: cnt[o] = cnt.get(o, 0) + 1
        tc = {}
        for i in bad:
          fi = int(TARGET[p.name][i]); tb = top_bone(GATE, GATE.data.polygons[fi].vertices[0]) if fi >= 0 else None
          kk = chain(top_bone(p, int(i))) + '>' + str(tb); tc[kk] = tc.get(kk, 0) + 1
        print('POKETGT', sorted(tc.items(), key=lambda x: -x[1])[:10])
        print('POKEDBG', p.name, len(bad), 'of', len(rest[p.name]), sorted(cnt.items(), key=lambda x: -x[1])[:8], 'z/H', np.round(np.percentile((P0[:, 2] - Z0) / H, [10, 50, 90]), 3), 'x', np.round(np.percentile(P0[:, 0], [10, 50, 90]), 3), 'y', np.round(np.percentile(P0[:, 1], [10, 50, 90]), 3))
  return per, worst

def chain(bn):
  """body part a bone belongs to: a poke into ANOTHER part (torso cloth inside a lowered arm) is fixed by letting the
  point follow that part a little (armpit weight blending, as games do), a poke into its OWN part by more ease"""
  if not bn: return 'core'
  for k in ('_l', '_r'):
    if bn.endswith(k) and not bn.startswith('clavicle'):
      return ('leg' if any(bn.startswith(x) for x in ('thigh', 'calf', 'foot', 'ball')) else 'arm') + k
  return 'core'
def top_bone(o, vi):
  gs = o.data.vertices[vi].groups
  if not len(gs): return None
  return o.vertex_groups[max(gs, key=lambda g: g.weight).group].name
PAR_DIRS = [Vector((0.3, -1, 0.2)), Vector((-0.7, 0.4, 0.6)), Vector((0.5, 0.6, -0.6))]
def inside_parity(bt, x, d):
  """is point x inside the closed proxy? count crossings along a ray (start 1 mm out along d)"""
  d = d.normalized() if d.length > 1e-6 else Vector((0, 0, 1)); o = x + d * 0.001; n = 0
  for _ in range(16):
    loc, nrm, fi, dist = bt.ray_cast(o, d, 3.0)
    if loc is None: break
    n += 1; o = loc + d * 1e-4
  return n % 2 == 1
def fit_loop(parts, soft, base_ease):
  """fix pokes on soft parts and run the clips again; returns the last gate"""
  it = []
  for k in range(FIT_ITERS + 1):
    per, worst = clip_gate(parts)
    pk = max([v['poke'] for v in per.values()] or [0]); it.append({'iter': k, 'poke_max': pk})
    print('FIT', IID, k, json.dumps(per), flush=True)
    if pk <= GATE_POKE or k == FIT_ITERS or not soft: break
    for p in soft:
      w = worst[p.name]; bad = np.nonzero(w > POKE_MM / 1000)[0]
      if not len(bad): continue
      me = p.data; adj = [[] for _ in me.vertices]
      for e in me.edges: a_, b_ = e.vertices; adj[a_].append(b_); adj[b_].append(a_)
      push_ = np.zeros(len(me.vertices)); blend = {}
      for i in bad:
        fi = int(TARGET[p.name][i]); tb = None
        if fi >= 0: tb = top_bone(GATE, GATE.data.polygons[fi].vertices[0])
        if BLEND and chain(tb) != chain(top_bone(p, int(i))) and fi >= 0: blend[int(i)] = GATE.data.polygons[fi].vertices[0]
        else: push_[i] = min(w[i] + 0.002, PUSH_MAX)
      for _ in range(2): push_ = np.maximum(push_, np.array([0.8 * max([push_[j] for j in n] or [0]) for n in adj]))
      # blend: the point and its ring take 50% of the weights of the part it went into
      ring = dict(blend)
      for i, tv in blend.items():
        for j in adj[i]: ring.setdefault(j, tv)
      gn_p = {g.name: g for g in p.vertex_groups}
      for i, tv in ring.items():
        f = 0.5 if i in blend else 0.25
        own = {p.vertex_groups[g.group].name: g.weight * (1 - f) for g in me.vertices[i].groups}
        for g in GATE.data.vertices[tv].groups:
          nm_ = GATE.vertex_groups[g.group].name; own[nm_] = own.get(nm_, 0) + g.weight * f
        top = sorted(own.items(), key=lambda x: -x[1])[:4]; tot = sum(x[1] for x in top) or 1
        for g in list(me.vertices[i].groups): p.vertex_groups[g.group].remove([i])
        for nm_, wt in top:
          if nm_ not in gn_p: gn_p[nm_] = p.vertex_groups.new(name=nm_)
          gn_p[nm_].add([i], wt / tot, 'REPLACE')
      p.modifiers['arm'].show_viewport = False; dg.update()
      inv = p.matrix_world.inverted().to_3x3()
      for v, x, n in zip(me.vertices, push_, OUTN[p.name]):
        if x > 0: v.co = v.co + inv @ Vector(n) * float(x)
      p.modifiers['arm'].show_viewport = True; dg.update()
      print('FIXED', p.name, 'pushed', int((push_ > 0).sum()), 'blended', len(blend), flush=True)
  return per, it

OUTN = {}; TARGET = {}; LEGC = {}; COVER = {}; MISS = []; HIDE = {}
BUILD_POSE = os.environ.get('BUILD_POSE_ALL') or R.get('build_pose', os.environ.get('BUILD_POSE', 'Idle_Loop@0.5'))
PIT_POSE = os.environ.get('PIT_POSE', 'Idle_Loop@0.5,Walk_Loop@0.25,Walk_Loop@0.75,Jump_Start@0.05')   # arms-down poses the underarm ease is fitted to
COVER_SPECS = []
CALM_CLIPS = {'Idle_Loop', 'Walk_Loop', 'Sitting_Idle_Loop', 'Idle_FoldArms_Loop', 'Walk_Carry_Loop'}
DANGLE_CLIPS = {'Idle_Loop', 'Walk_Loop', 'Sprint_Loop', 'Walk_Carry_Loop', 'Idle_FoldArms_Loop', 'TreeChopping_Loop'}   # sitting pushes a hip pouch aside too
CAMS = [Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) for e in (math.radians(-10), math.radians(25)) for a in np.linspace(0, 2 * math.pi, 6, endpoint=False)]
BLEND = os.environ.get('BLEND', '0') == '1'   # weight blending toward the part a point went into tore the shell (stretch 7, 11 Dec): off
PUSH_MAX = float(os.environ.get('PUSH_MAX', '0.006'))   # a deep poke is a weighting problem, not an ease one: never balloon the cloth
DIRS = [Vector(d) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (0.577, 0.577, 0.577), (-0.577, -0.577, 0.577))]
# pinch depth: cloth pressed between two body parts can be squeezed into the other part by its own distance from the
# skin (ease + layer gaps) plus 5 mm; a fixed 15 mm failed layer-2 sweatshirts (19 mm off the skin) under a forearm
# resting on the thigh (Ama Sitting_Idle on the repaired clips, 11 Dec)
PINCH_D = max(0.015, R.get('ease', 0.012) + float(os.environ.get('LAYER_GAP', '0.007')) * (max(1, R.get('layer', 1)) - 1) + 0.005)
GATE_POKE = float(os.environ.get('GATE_POKE', '0.005'))   # <= 0.5% of points ever inside the body by > 3 mm


# ---- fur: shell texturing (as games draw fur): N copies of the outer surface stepped out along the normal, each an
# alpha-MASK layer of one strand map cut at a rising threshold, so strands taper and vary in length. A smooth scan
# on a dome read as a helmet, not a fur cap (outfit sheet, 11 Dec). Strand map + colours are made here (no scan of
# fur exists on Poly Haven); colour per strand around the material's target albedo, tips lighter.
def fur_texture(name, F, alb):
  p = '%s/fur_%s_%d.png' % (TEX, name, F.get('seed', 7))
  if os.path.exists(p): return p
  rng = np.random.default_rng(F.get('seed', 7)); N = 1024; A = np.zeros((N, N), np.float32); C = np.zeros((N, N, 3), np.float32)
  base = np.array(alb, np.float32); ns = int(F.get('strands', 9000))
  yy, xx = np.mgrid[-8:9, -8:9]
  for _ in range(ns):
    cx, cy = rng.integers(0, N, 2); r = rng.uniform(3.0, 7.0); ln = rng.uniform(0.45, 1.0)
    tint = base * rng.uniform(0.6, 1.35) * (1 + rng.normal(0, 0.06, 3))
    d = np.sqrt(xx ** 2 + yy ** 2) / r; a = np.clip(1 - d, 0, 1) * ln
    ys, xs = (yy + cy) % N, (xx + cx) % N
    m = a > A[ys, xs]; A[ys[m], xs[m]] = a[m]; C[ys[m], xs[m]] = tint
  C[A <= 0] = base * 0.5     # skin between strands (only the first shell shows it)
  rgb = np.clip(lin2srgb(np.clip(C, 0, 1)), 0, 1)
  img_write(p, np.dstack([(rgb * 255).astype(np.uint8), (np.clip(A, 0, 1) * 255).astype(np.uint8)]))
  return p
def fur_mat(name, tex_p, cutoff, k):
  mat = bpy.data.materials.new('fur_%s_%d' % (name, k)); mat.use_nodes = True; nt = mat.node_tree; b = nt.nodes['Principled BSDF']
  t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.get(os.path.basename(tex_p)) or bpy.data.images.load(tex_p)
  nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
  lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = cutoff
  sb = nt.nodes.new('ShaderNodeMath'); sb.operation = 'SUBTRACT'; sb.inputs[0].default_value = 1.0
  nt.links.new(t.outputs['Alpha'], lt.inputs[0]); nt.links.new(lt.outputs[0], sb.inputs[1]); nt.links.new(sb.outputs[0], b.inputs['Alpha'])
  b.inputs['Roughness'].default_value = 0.8; b.inputs['Metallic'].default_value = 0.0
  try: b.inputs['Specular IOR Level'].default_value = 0.1
  except KeyError: pass
  try: mat.surface_render_method = 'DITHERED'
  except Exception: pass
  return mat
def add_fur(g, R):
  m = MATS[R['material']]; F = m.get('fur')
  if not F: return []
  ln = F.get('len_mm', 14) / 1000; n = int(F.get('shells', 8)); um = F.get('tex_m', 0.04)
  tp = fur_texture(R['material'], F, F.get('albedo', m.get('albedo', [0.3, 0.2, 0.12])))
  rest_pose(); btr, _ = body_bvh(True, PROXY); out = []
  for k in range(n):
    c = g.copy(); c.data = g.data.copy(); sc.collection.objects.link(c); c.name = g.name + '_fur%d' % k
    for mo_ in list(c.modifiers):
      if mo_.type != 'ARMATURE': c.modifiers.remove(mo_)
    bm = bmesh.new(); bm.from_mesh(c.data); bm.normal_update(); W = c.matrix_world; Wi = W.inverted()
    drop = []
    for f in bm.faces:
      cw = W @ f.calc_center_median(); loc, nn, fi, d = btr.find_nearest(cw)
      if loc is None or (W.to_3x3() @ f.normal).normalized().dot((cw - loc).normalized()) < 0.3: drop.append(f)
    bmesh.ops.delete(bm, geom=drop, context='FACES'); bm.normal_update()
    off = ln * (k + 1) / n
    for v in bm.verts: v.co = v.co + v.normal * off
    uvl = bm.loops.layers.uv.active
    if uvl:
      sc_ = m.get('tex_m', 0.5) / um; sh = 0.004 * k     # strands lean a little down-grain
      for f in bm.faces:
        for l in f.loops: l[uvl].uv = (l[uvl].uv.x * sc_, l[uvl].uv.y * sc_ - sh)
    bm.to_mesh(c.data); bm.free()
    c.data.materials.clear(); c.data.materials.append(fur_mat(R['material'], tp, (k + 1) / (n + 1), k))
    c['tw_fur'] = True; out.append(c)
  return out
FURS = []
# ---- build by kind
parts, soft = [], []
kind = R['kind']
tw = {'kind': 'wearable', 'type': R['type'], 'name': R['name'], 'era': R.get('era'), 'slot': R['slot'], 'layer': R.get('layer', 1),
      'uses': [{'use': u} for u in R.get('uses', ['wear'])], 'warmth_clo': R.get('warmth_clo', 0.0), 'material': R.get('material'),
      'features': R.get('features', []), 'contents': R.get('contents', []), 'body_fit': os.path.basename(BODY)}
if R.get('off_for'):   # moves the wearer can't do with it on: the game takes it off first (a pack is slipped off to lie down)
  tw['off_for'] = R['off_for']
def bone_mats(pose):
  """per-bone skinning matrices (world) for 'Clip@fraction' (None = rest)"""
  if pose: set_pose(pose)
  W_ = arm.matrix_world; Wi = W_.inverted()
  M = {pb.name: W_ @ pb.matrix @ pb.bone.matrix_local.inverted() @ Wi for pb in arm.pose.bones}
  rest_pose(); return M
def lbs(g, M, inverse=False):
  """move every point of g by linear blend skinning with bone matrices M (or back: inverse=True)"""
  names = {vg.index: vg.name for vg in g.vertex_groups}
  for v in g.data.vertices:
    acc = Matrix(((0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0))); tw_ = 0.0
    for gr in v.groups:
      m_ = M.get(names.get(gr.group))
      if m_ is None or gr.weight <= 0: continue
      acc = acc + m_ * gr.weight; tw_ += gr.weight
    if tw_ <= 0: continue
    acc = acc * (1.0 / tw_)
    v.co = (acc.inverted_safe() @ v.co) if inverse else (acc @ v.co)
  g.data.update()

LAYER_GAP = float(os.environ.get('LAYER_GAP', '0.007'))   # per layer above skin layer 1: inner cloth thickness + folds
def plant_fault(g):
  """PLANTED FAULTS (fault_test.sh): WEAR_FAULT=shrink[:mm] sinks the garment into the body, hole cuts a 7 cm hole in
  its front, onebone pins every point to its heaviest bone (rigid: pokes), scramble mirrors every 3rd point's weights. A gate that still passes the item has a blind spot."""
  f = os.environ.get('WEAR_FAULT', '')
  if not f: return
  kind, _, arg = f.partition(':'); me = g.data
  if kind == 'pinsink':   # a cape's pinned collar points pushed into the body (the Ama knockback cause, 12 Dec)
    d = float(arg or 10) / 1000; bt_, _ = body_bvh(False, GATE); Wi = g.matrix_world.inverted(); W = g.matrix_world
    vg_ = g.vertex_groups.get('tw_pin')
    if vg_ is None: return
    for v in me.vertices:
      if any(x.group == vg_.index and x.weight > 0.5 for x in v.groups):
        x = W @ v.co; loc, n, fi, dd = bt_.find_nearest(x)
        if fi is not None: v.co = Wi @ (loc - n * d)
  elif kind == 'shrink':
    # along the BODY's normal under each point (both shell layers move in together; vertex normals of the closed
    # solidified shell point opposite ways on its two layers and cancelled the fault out)
    d = float(arg or 20) / 1000; bt_, _ = body_bvh(False, GATE); Wi = g.matrix_world.inverted(); W = g.matrix_world
    for v in me.vertices:
      x = W @ v.co; loc, n, fi, dd = bt_.find_nearest(x)
      if fi is not None: v.co = Wi @ (x - n * d)
  elif kind == 'hole':
    W = g.matrix_world; P = np.array([W @ v.co for v in me.vertices]); zm = np.median(P[:, 2])
    band = np.abs(P[:, 2] - zm) < 0.05; c = P[band][np.argmin(P[band][:, 1])] if band.any() else P[np.argmin(P[:, 1])]
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[fc for fc in bm.faces if ((W @ fc.calc_center_median()) - Vector(c)).length < float(arg or 0.07)], context='FACES')
    bm.to_mesh(me); bm.free()
  elif kind == 'onebone':
    tot = {vg.index: 0.0 for vg in g.vertex_groups}
    for v in me.vertices:
      for gr in v.groups: tot[gr.group] = tot.get(gr.group, 0) + gr.weight
    top = max(tot, key=tot.get)
    for vg in g.vertex_groups:
      if vg.name.startswith('tw_'): continue
      vg.remove([v.index for v in me.vertices]) if vg.index != top else vg.add([v.index for v in me.vertices], 1.0, 'REPLACE')
  elif kind == 'scramble':   # every 3rd point follows the OTHER side's bones (a mirrored weight paint): tears in motion
    names = [vg.name for vg in g.vertex_groups]; W8 = []
    for v in me.vertices:
      ws = {names[gr.group]: gr.weight for gr in v.groups}
      if v.index % 3 == 0: ws = {(n_[:-2] + ('_r' if n_.endswith('_l') else '_l')) if n_[-2:] in ('_l', '_r') else n_: w_ for n_, w_ in ws.items()}
      W8.append(ws)
    need = sorted({n_ for ws in W8 for n_ in ws}); keep_ = {n_: g.vertex_groups[n_].lock_weight for n_ in names}
    for vg in list(g.vertex_groups):
      if not vg.name.startswith('tw_'): g.vertex_groups.remove(vg)
    vgs = {n_: (g.vertex_groups.get(n_) or g.vertex_groups.new(name=n_)) for n_ in need}
    for i, ws in enumerate(W8):
      for n_, w_ in ws.items(): vgs[n_].add([i], w_, 'REPLACE')
  me.update(); print('FAULT planted', f, IID, flush=True)

def pit_gap_ease(g, ease, thick):
  """UNDERARM EASE (Wavecairn job 44, 12 Dec): cloth over the torso near a hanging arm, and sleeve cloth near the
  torso, may take at most half the free gap between the two body parts (less its own thickness) in the arms-down
  poses (PIT_POSE, comma list; the gap is the smallest over them). The inner sleeve and the side panel then meet in
  the middle instead of passing through each other: a layer-2 sweatshirt's 19 mm ease is wider than Walker's
  arm-to-side gap, and its inner sleeve went up to 20 mm into the chest (and its side panel into the arm) in Idle,
  throws, jumps and rolls. Gap = distance from the garment point to the nearest skin of the OTHER part (arm <-> torso
  only; legs keep their ease). The cap fades smoothly over the surface (no step in the cloth)."""
  e = np.full(len(g.data.vertices), float(ease))
  if os.environ.get('PIT_GAP', '1') != '1' or not acts or ease <= 0: return e
  own = np.array([chain(top_bone(g, v.index)) for v in g.data.vertices])
  if not (own == 'core').any() or not np.isin(own, ['arm_l', 'arm_r']).any(): return e
  gpart = np.array([chain(top_bone(GATE, v.index)) for v in GATE.data.vertices])
  fpart = gpart[[p_.vertices[0] for p_ in GATE.data.polygons]]
  gap = np.full(len(e), 9.0)
  for spec in PIT_POSE.split(','):
    Mi = bone_mats(spec)
    t = g.copy(); t.data = g.data.copy(); sc.collection.objects.link(t)
    for mo_ in list(t.modifiers): t.modifiers.remove(mo_)
    lbs(t, Mi); X = np.array([t.matrix_world @ v.co for v in t.data.vertices]); bpy.data.objects.remove(t, do_unlink=True)
    set_pose(spec); _, PV = body_bvh(True, GATE); rest_pose()
    for part in ('core', 'arm_l', 'arm_r'):
      fs = [tuple(p_.vertices) for p_, fp in zip(GATE.data.polygons, fpart) if fp == part]
      if not fs: continue
      bt = BVHTree.FromPolygons([Vector(x) for x in PV], fs)
      who = np.nonzero((own == 'core') if part != 'core' else np.isin(own, ['arm_l', 'arm_r']))[0]
      for i in who:
        loc, n_, fi, d = bt.find_nearest(Vector(X[i]), 0.2)
        if fi is not None: gap[i] = min(gap[i], d)
  cap = np.maximum(float(os.environ.get('PIT_MIN', '0.002')), float(os.environ.get('PIT_FRAC', R.get('pit_frac', 0.5))) * gap - thick)
  e = np.minimum(e, cap); capped = int((cap < ease).sum())
  # soften the edge of the capped patch: a point takes at most its neighbours' mean + 30% of the step
  adj = [[] for _ in g.data.vertices]
  for ed in g.data.edges: a_, b_ = ed.vertices; adj[a_].append(b_); adj[b_].append(a_)
  for _ in range(int(os.environ.get('PIT_SOFT', '6'))):
    m_ = np.array([e[a].mean() if len(a) else e[i] for i, a in enumerate(adj)])
    e = np.minimum(e, m_ + 0.3 * np.abs(e - m_))
  lo = e < ease - 1e-4
  print('PIT_GAP', g.name, 'capped', capped, 'eased less', int(lo.sum()), 'ease mm p5/p50 there', np.round(np.percentile(e[lo] * 1000, [5, 50]), 1).tolist() if lo.any() else [], flush=True)
  return e

def build_shell(R):
  # layers stack outward: a mantle (layer 2) cut from the same skin as the coat (layer 1) sat 39% INSIDE it (outfit
  # check, 11 Dec). ease = the garment's own fit + LAYER_GAP per layer under it
  g = shell(R['shell']); ease = R.get('ease', 0.012) + LAYER_GAP * (max(1, R.get('layer', 1)) - 1)
  if os.environ.get('STAGE') == 'shell': ease = 0.0
  if not R['shell'].get('hull') and R['shell'].get('last') != 'designed': ease = pit_gap_ease(g, ease, R.get('thickness', 0.003))
  if R.get('sleeve_ease') is not None:   # knit sleeves sit closer than the body of the garment (13 Dec: the layer-2 pullover's 19 mm sleeves read as a puffer)
    ai_ = {vg.index for vg in g.vertex_groups if vg.name.startswith(('upperarm', 'lowerarm', 'hand'))}
    aw_ = np.array([sum(x.weight for x in v.groups if x.group in ai_) for v in g.data.vertices])
    ease = np.broadcast_to(np.asarray(ease, float), (len(aw_),)).copy()
    ease = np.where(aw_ > 0.5, np.minimum(ease, ease * (1 - aw_) + R['sleeve_ease'] * aw_), ease)
    print('SLEEVE_EASE', R['sleeve_ease'], 'arm points', int((aw_ > 0.5).sum()), flush=True)
  # BUILD POSE: cloth is shaped where people wear it (arms down, Idle), then un-skinned back to the T rest. Shaped in
  # T, a sleeve over the shoulder stretched ~1.4x its skin once the arms came down (11 Dec coat).
  BP_ = BUILD_POSE
  M = bone_mats(BP_) if BP_ and BP_ != 'rest' and acts else None
  # final weights FIRST (limit 4 + normalise, as adopt() does): un-skinning with one set of weights and playing with
  # another put the coat 1.7% inside the body in its own build pose
  if R.get('weight_bones'):
    # stiff bands (a leather belt) ride only these bones: thigh weights from the skin under a belt dragged it into the
    # belly when the thigh flexed (Ama crouch, 11 Dec)
    keep = set(R['weight_bones']); first = g.vertex_groups.get(R['weight_bones'][0]) or g.vertex_groups.new(name=R['weight_bones'][0])
    drop = [vg for vg in g.vertex_groups if vg.name not in keep]; di = {vg.index for vg in drop}
    for v in g.data.vertices:
      if sum(x.weight for x in v.groups if x.group not in di) <= 1e-4: first.add([v.index], 1.0, 'REPLACE')
    for vg in drop: g.vertex_groups.remove(vg)
  sel([g]); bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4); bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
  if M: lbs(g, M)
  bridge(g, R.get('bridge', 12))
  push(g, ease)
  convex(g, R.get('convex', 0) if os.environ.get('CONVEX', '1') == '1' else 0, M_CV=M)
  drape(g, float(os.environ.get('DRAPE', R.get('drape', 0))))   # after the silhouette: cloth falls straight from the bust (drape before it left a shelf + shadow under the bust, 12 Dec)
  smooth_out(g, int(os.environ.get('SMOOTH_OUT', R.get('smooth_out', 0))), ease)   # after the drape: relaxes the kink where the hang starts (under the bust, 12 Dec)
  if os.environ.get('REWEIGHT', '1') == '1' and R.get('reweight', R.get('type', '').startswith('garment_upper')): reweight_bridged(g, BP_)   # tops only: on trousers it made the seat tear when sitting (2.5)
  folds(g, R.get('folds') if not (R.get('settle') and os.environ.get('SETTLE', '1') == '1') else None, M)   # settled cloth: folds after the settle
  hem_edge(g, R.get('hem_amp', 0.0), R.get('hem_freq', 6.0))
  pucker(g, R.get('pucker'))
  # game budget: decimate the single-sided shell before thickness (weights are interpolated by the collapse)
  tris = R.get('tris', int(os.environ.get('WEAR_TRIS', '28000'))) // 2   # 28000 (12 Dec): folds and vertex-colour weathering need ~1 cm points; 6000 cut chords through the skin at bends (pokes 0.7% -> 0.3%)
  nt_ = sum(len(f.vertices) - 2 for f in g.data.polygons)
  if nt_ > tris:
    dm = g.modifiers.new('dm', 'DECIMATE'); dm.ratio = tris / nt_; sel([g]); bpy.ops.object.modifier_apply(modifier='dm')
  if R.get('hem_amp', 0.0) <= 0: edge_smooth(g, int(R.get('edge_smooth', os.environ.get('EDGE_SMOOTH', '12'))))
  for C_ in R.get('cuffs', []): cuff_gather(g, C_, R.get('ease', 0.012) + LAYER_GAP * (max(1, R.get('layer', 1)) - 1))
  if os.environ.get('HEM', '1') == '1': hem_band(g, R.get('hem_band'))
  if R.get('settle') and os.environ.get('SETTLE', '1') == '1':
    settle(g, R['settle'], BP_)
    if R.get('folds'): folds(g, dict(R['folds'], amp=R['folds'].get('amp', 0.006) * R['settle'].get('fold_gain', 1.0)), M)
  uv_real_scale(g, MATS[R['material']].get('tex_m', 0.5))
  if M: lbs(g, M, inverse=True)
  if R.get('shoe'): import footwear; footwear.features(g, R)
  g.data.materials.clear(); g.data.materials.append(material(R['material'])); mottle(g, MATS[R['material']].get('mottle', 0.25), MATS[R['material']].get('mottle_m', 0.25))
  if R.get('shoe'): import footwear; footwear.panels(g, R)
  if R.get('sewn') and os.environ.get('SEWN', '1') == '1':   # waistbands, loops, pockets, fly, rib bands, top-stitching (wear/sewn.py, 13 Dec)
    import sewn; sewn.G = globals(); FURS.extend(sewn.details(g, R))
  if os.environ.get('STAGE') in ('shell', 'push'): R['thickness'] = 0.0001
  sd = g.modifiers.new('sd', 'SOLIDIFY'); sd.thickness = R.get('thickness', 0.003); sd.offset = 1.0; sd.use_rim = True
  sel([g]); bpy.ops.object.modifier_apply(modifier='sd'); bpy.ops.object.shade_smooth()
  import sewn; sewn._rim_uv(g, MATS.get(R.get('material'), {}).get('tex_m', 0.5))   # rim walls: real-scale planar UVs, not collapsed
  if R.get('sole'):
    if R.get('shoe'): import footwear; footwear.sole(g, R['sole'])
    elif R['sole'].get('mode') == 'outsole': add_outsole(g, R['sole'])
    else: add_sole(g, R['sole'])
  if R.get('tie'): FURS.extend(add_tie(g, R['tie']))
  if R.get('shoe'): import footwear; FURS.extend(footwear.trims(g, R))
  plant_fault(g)
  adopt(g); g['tw_soft'] = True; g['tw_thick'] = R.get('thickness', 0.003)
  FURS.extend(add_fur(g, R))
  return g

def add_tie(g, T):
  """a thong tied round a footwear cuff (or any opening): per side (x sign) a ring T.drop m under the top edge, laid
  on the outside of the shell + T.r, wrapped T.turns times with a small rise, plus two loose ends hanging from a knot
  at the front-outer side. Same weights as the shell under it, so it rides the cuff."""
  W = g.matrix_world; P = np.array([W @ v.co for v in g.data.vertices]); outs = []
  BT_ = BVHTree.FromPolygons([Vector(x) for x in P], [tuple(f.vertices) for f in g.data.polygons])
  for sgn in (1, -1):
    Q = P[P[:, 0] * sgn > 0]
    if len(Q) < 20: continue
    ztop = Q[:, 2].max(); z = ztop - T.get('drop', 0.02); band = Q[np.abs(Q[:, 2] - z) < 0.006]
    if len(band) < 8: continue
    cx, cy = band[:, 0].mean(), band[:, 1].mean(); ang = np.arctan2(band[:, 1] - cy, band[:, 0] - cx); rad = np.hypot(band[:, 0] - cx, band[:, 1] - cy)
    nb = 36; rr = np.zeros(nb)
    for k in range(nb):
      m = np.abs(((ang - (-math.pi + 2 * math.pi * (k + 0.5) / nb)) + math.pi) % (2 * math.pi) - math.pi) < math.pi / nb * 1.5
      rr[k] = np.percentile(rad[m], 70) if m.any() else np.median(rad)
    rr = np.convolve(np.r_[rr[-2:], rr, rr[:2]], np.ones(5) / 5, 'valid') + T.get('r', 0.0025) * 0.9   # laid ON the hide, pulled snug
    cu = bpy.data.curves.new('tie', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = T.get('r', 0.0025); cu.bevel_resolution = 2
    sp = cu.splines.new('POLY'); turns = T.get('turns', 2); n = nb * turns + 1; sp.points.add(n - 1)
    a0 = math.atan2(-1.0, 0.6 * sgn)   # knot at the front-outer side (-Y front)
    for i in range(n):
      a = a0 + 2 * math.pi * i / nb; k = int(((a + math.pi) % (2 * math.pi)) / (2 * math.pi) * nb) % nb
      r_ = rr[k]; q_ = Vector((cx + r_ * math.cos(a), cy + r_ * math.sin(a), z + 0.004 * i / n))
      loc_, nrm_, _, _ = BT_.find_nearest(q_)   # laid ON the hide surface, pulled snug (a circle stood off the cuff)
      if loc_ is not None: q_ = loc_ + nrm_ * (T.get('r', 0.0025) * 1.05 + 0.0008 * (i // nb))
      sp.points[i].co = (*q_, 1)
    kx, ky = cx + rr[int(((a0 + math.pi) / (2 * math.pi)) * nb) % nb] * math.cos(a0), cy + rr[int(((a0 + math.pi) / (2 * math.pi)) * nb) % nb] * math.sin(a0)
    for j, L in enumerate((T.get('end', 0.07), T.get('end', 0.07) * 0.8)):   # two loose ends hang from the knot
      s2 = cu.splines.new('POLY'); s2.points.add(5); o_ = 0.004 * (1 if j else -1)
      for i in range(6):
        t = i / 5; s2.points[i].co = (kx * (1 + 0.04 * t) + o_ * sgn, ky * (1 + 0.04 * t) - 0.01 * t, z + 0.006 - L * t, 1)
    o = bpy.data.objects.new('%s_tie_%s' % (IID, 'l' if sgn > 0 else 'r'), cu); sc.collection.objects.link(o)
    sel([o]); bpy.ops.object.convert(target='MESH'); o = bpy.context.view_layer.objects.active
    o.data.materials.append(plain_mat('thong', tuple(T.get('col', (0.14, 0.09, 0.05))), 0.7, 0.2))
    for vg in g.vertex_groups: o.vertex_groups.new(name=vg.name)
    dt = o.modifiers.new('dt', 'DATA_TRANSFER'); dt.object = g; dt.use_vert_data = True; dt.data_types_verts = {'VGROUP_WEIGHTS'}
    dt.vert_mapping = 'NEAREST'; dt.layers_vgroup_select_src = 'ALL'; dt.layers_vgroup_select_dst = 'NAME'
    sel([o]); bpy.ops.object.modifier_apply(modifier='dt'); bpy.ops.object.shade_smooth(); adopt(o); outs.append(o)
  return outs

def add_outsole(g, S):
  """footwear OUTSOLE as its own clean part (S.mode == 'outsole'): each foot's footprint (shoe points within 2 cm of
  the bottom, 2D convex hull, Chaikin-rounded, out by S.welt) extruded from S.rise above the upper's bottom down to
  S.mm below it (+ S.heel_mm under the heel), toe spring S.spring_mm over the front 15%, edges bevelled. The old
  path (extruding the upper's down-facing voxel faces) gave a crumpled, torn-looking rim under every shoe (12 Dec)."""
  W = g.matrix_world; P = np.array([W @ v.co for v in g.data.vertices]); zmin = float(P[:, 2].min())
  T = S.get('mm', 12) / 1000; Hh = S.get('heel_mm', 0) / 1000; rise = S.get('rise_mm', 6) / 1000; welt = S.get('welt_mm', 2) / 1000
  spring = S.get('spring_mm', 6) / 1000; bev = S.get('bevel_mm', 2) / 1000
  low = P[P[:, 2] < zmin + 0.02]; objs = []
  for side in (-1, 1):
    Q = low[np.sign(low[:, 0]) == side][:, :2]
    if len(Q) < 10: continue
    pts = sorted(set(map(tuple, np.round(Q, 4))))
    def cr(o, a_, b_): return (a_[0] - o[0]) * (b_[1] - o[1]) - (a_[1] - o[1]) * (b_[0] - o[0])
    lo_, up_ = [], []
    for p in pts:
      while len(lo_) >= 2 and cr(lo_[-2], lo_[-1], p) <= 0: lo_.pop()
      lo_.append(p)
    for p in reversed(pts):
      while len(up_) >= 2 and cr(up_[-2], up_[-1], p) <= 0: up_.pop()
      up_.append(p)
    hull = np.array(lo_[:-1] + up_[:-1])
    for _ in range(3):   # Chaikin: rounded toe and heel
      nx = np.roll(hull, -1, 0); hull = np.concatenate([0.75 * hull + 0.25 * nx, 0.25 * hull + 0.75 * nx], 1).reshape(-1, 2)
    c = hull.mean(0); d = hull - c; hull = c + d * (1 + welt / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-4))
    ymin, ymax = hull[:, 1].min(), hull[:, 1].max(); Lf = ymax - ymin
    bm = bmesh.new(); vs = [bm.verts.new((x, y, zmin + rise)) for x, y in hull]; top = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[top]); nv = [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]
    for v in nv:
      heel = min(1.0, max(0.0, (v.co.y - (ymin + 0.65 * Lf)) / (0.35 * Lf)))   # +Y = back of the foot
      toe = min(1.0, max(0.0, ((ymin + 0.15 * Lf) - v.co.y) / (0.15 * Lf)))
      v.co.z = zmin - T - Hh * heel + spring * toe * toe
    for v in vs:
      toe = min(1.0, max(0.0, ((ymin + 0.15 * Lf) - v.co.y) / (0.15 * Lf))); v.co.z += spring * toe * toe
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new('outsole'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(g.name + '_sole', me); sc.collection.objects.link(o)
    if bev > 0:
      b_ = o.modifiers.new('b', 'BEVEL'); b_.width = bev; b_.segments = 3; b_.limit_method = 'ANGLE'
    sb = o.modifiers.new('s', 'SUBSURF'); sb.levels = 1; sb.render_levels = 1
    sel([o]); bpy.ops.object.modifier_apply(modifier='b') if bev > 0 else None; bpy.ops.object.modifier_apply(modifier='s'); bpy.ops.object.shade_smooth()
    objs.append(o)
  if not objs: return
  sel(objs, objs[0]); bpy.ops.object.join(); o = bpy.context.view_layer.objects.active
  bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.cube_project(cube_size=0.3); bpy.ops.object.mode_set(mode='OBJECT')
  o.data.materials.append(plain_mat('sole_' + S.get('name', 'rubber'), tuple(S.get('col', (0.05, 0.05, 0.05))), S.get('rough', 0.75), 0.25))
  for vg in g.vertex_groups: o.vertex_groups.new(name=vg.name)
  dt = o.modifiers.new('dt', 'DATA_TRANSFER'); dt.object = g; dt.use_vert_data = True; dt.data_types_verts = {'VGROUP_WEIGHTS'}
  dt.vert_mapping = 'NEAREST'; dt.layers_vgroup_select_src = 'ALL'; dt.layers_vgroup_select_dst = 'NAME'
  sel([o]); bpy.ops.object.modifier_apply(modifier='dt')
  # one part with the upper (same weights at the bottom): joined, so every gate and the export treat it as the shoe
  sel([g, o], g); bpy.ops.object.join()

def add_sole(g, S):
  """footwear sole: the down-facing part of the shoe under the foot pushed down to a flat tread S.mm thick (heel
  S.heel_mm), own material (rubber / rawhide). Weights stay those of the foot it sits under."""
  me = g.data; zmin = min((g.matrix_world @ v.co).z for v in me.vertices)
  bm = bmesh.new(); bm.from_mesh(me); bm.normal_update()
  bot = [f for f in bm.faces if f.normal.z < -0.7 and f.calc_center_median().z < zmin + S.get('band', 0.012)]   # 3 cm took the curved toe/heel in: a 2 cm wall under every shoe
  if not bot: bm.free(); return
  r = bmesh.ops.extrude_face_region(bm, geom=bot); nv = [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]
  T = S.get('mm', 12) / 1000; Hh = S.get('heel_mm', 0) / 1000
  ys = [v.co.y for v in nv] or [0]; ymin, ymax = min(ys), max(ys)
  for v in nv:
    heel = max(0.0, (v.co.y - (ymin + 0.65 * (ymax - ymin))) / max(1e-3, 0.35 * (ymax - ymin)))   # +Y = back of foot
    v.co.z = zmin - T - Hh * min(1.0, heel)
  mat = plain_mat('sole_' + S.get('name', 'rubber'), tuple(S.get('col', (0.05, 0.05, 0.05))), S.get('rough', 0.75), 0.25)
  me.materials.append(mat); mi = len(me.materials) - 1
  nvset = set(nv); rim = {v: [e.other_vert(v) for e in v.link_edges if e.other_vert(v) in nvset] for v in nv}
  out_ = set(v for v in nv if len(rim[v]) < len(v.link_edges))   # rim of the tread (joined to the wall)
  top_ = set(e.other_vert(v) for v in out_ for e in v.link_edges if e.other_vert(v) not in nvset)   # wall top on the upper
  for _ in range(S.get('edge_smooth', 12)):   # the face selection's edge steps on the voxel grid: a toothed sole rim
    for L_ in (out_, top_):
      for v in L_:
        nb = [e.other_vert(v) for e in v.link_edges if e.other_vert(v) in L_]
        if len(nb) == 2: v.co.xy = v.co.xy * 0.5 + (nb[0].co.xy + nb[1].co.xy) * 0.25
  nvs = set(nv)   # the walls bmesh makes round the extruded region kept the upper's UVs: vertical texture streaks
  for f in bm.faces:
    if any(v in nvs for v in f.verts): f.material_index = mi
  for f in bot: f.material_index = mi
  bm.to_mesh(me); bm.free()

def surface_point(z, yaw_deg, out=0.0, axis=None):
  """point on the envelope at height z in direction yaw from the front (-Y), found from INSIDE (a ray from the body
  axis outward: from outside, T-pose arms are hit first and the necklace ran along the arms, 11 Dec); with normal"""
  bt = BVHTree.FromObject(ENV, dg); y = math.radians(yaw_deg); d = Vector((math.sin(y), -math.cos(y), 0))
  c = Vector((0, 0, z))
  if axis is not None: c = Vector((axis.x, axis.y, z))
  hit = bt.ray_cast(c, d, 1.0)
  if hit[0] is None: return c, d
  n = hit[1] if hit[1].dot(d) > 0 else -hit[1]
  return hit[0] + n * out, n

def plain_mat(name, col, rough=0.6, spec=0.2):
  m = bpy.data.materials.new('wear_' + name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
  b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
  try: b.inputs['Specular IOR Level'].default_value = spec
  except KeyError: pass
  if 'metal' in name: b.inputs['Metallic'].default_value = 1.0
  # surface grain so it isn't a CG-flat colour: noise bump (shading only in Blender; glTF keeps colour + roughness)
  nt = m.node_tree; nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 180; bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.15
  nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
  return m

def build_pouch(P):
  """drawstring hide pouch hanging from the belt: sack body (subdivided box, bulged, sagging bottom), gathered neck,
  thong loop over the belt. Rides the pelvis bone."""
  w, d_, h = P.get('size', [0.14, 0.05, 0.13])
  zb = bh(P.get('belt_bone', 'pelvis')).z + P.get('belt_dz', 0.07)
  at, n = surface_point(zb, P.get('yaw', 35), out=R.get('belt_out', 0.012) + LAYER_GAP * (max(1, R.get('layer', 1)) - 1))
  bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
  bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=6, use_grid_fill=True)
  hang = P.get('hang', 0.05)   # pouch top sits this far (x h) below its belt point; the thong loops up over the belt
  lup = P.get('loop_up', 0.05)   # thong loop top above the belt point (belt band ~3 cm sits a little above it)
  for v in bm.verts:
    x, y, z = v.co
    # sack: round belly and bottom, gathered at a drawstring neck (z 0.3), short pleated ruffle above it
    r = Vector((x, y, z)); r = r.normalized() * 0.5 * 0.8 + r * 0.2
    g_ = float(np.interp(z, [-0.5, -0.1, 0.2, 0.3, 0.36, 0.5], [0.9, 1.0, 0.55, 0.32, 0.34, 0.5]))
    if z > 0.3: g_ *= 1 + 0.18 * math.sin(9 * math.atan2(y, x)) * (z - 0.3) / 0.2   # pleats of the gathered hide
    v.co = Vector((r.x * w * g_, r.y * d_ * (1.15 - 0.3 * abs(z)) * g_, r.z * h - 0.012 * max(0.0, 1 - 4 * x * x) * max(0.0, -2 * z)))   # weight sags the middle of the bottom
    v.co += Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1))) * 0.0015
  me = bpy.data.meshes.new('pouch'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(IID + '_pouch', me); sc.collection.objects.link(o)
  # drawstring round the neck + the thong: a loop up from the neck and over the belt (lies in the body-normal plane)
  bm = bmesh.new(); zn = 0.3 * h; rn = 0.5 * 0.32 * w * 0.95
  def _ring(bm_, cen, ax, ra, rb, r_, seg=24, ss=6):
    """elliptic tube ring: semi-axes ra, rb in the plane normal to ax ('z' or 'x'), tube radius r_"""
    vs_ = []
    for i_ in range(seg):
      a_ = 2 * math.pi * i_ / seg; c_ = Vector((ra * math.cos(a_), rb * math.sin(a_))); rd = Vector((rb * math.cos(a_), ra * math.sin(a_))).normalized()
      row = []
      for j_ in range(ss):
        b_ = 2 * math.pi * j_ / ss; u_ = c_ + rd * r_ * math.cos(b_); k_ = r_ * math.sin(b_)
        p_ = Vector((u_.x, u_.y, k_)) if ax == 'z' else Vector((k_, u_.y, u_.x))   # 'x': ra along z, rb along y
        row.append(bm_.verts.new(cen + p_))
      vs_.append(row)
    for i_ in range(seg):
      for j_ in range(ss):
        bm_.faces.new((vs_[i_][j_], vs_[(i_ + 1) % seg][j_], vs_[(i_ + 1) % seg][(j_ + 1) % ss], vs_[i_][(j_ + 1) % ss]))
  _ring(bm, Vector((0, 0, zn)), 'z', rn, rn * d_ / w * 1.1, 0.0025)
  lz = h * (0.5 + hang) + lup   # loop top above the pouch centre
  _ring(bm, Vector((0, d_ * 0.2, (zn + lz) / 2)), 'x', (lz - zn) / 2, d_ * 0.5 + 0.012, 0.003, seg=28)
  me2 = bpy.data.meshes.new('thong'); bm.to_mesh(me2); bm.free(); t = bpy.data.objects.new(IID + '_thong', me2); sc.collection.objects.link(t)
  # orient: pouch back against the body normal, hanging down from the belt
  rot = (-n).to_track_quat('Y', 'Z').to_matrix().to_4x4()
  for ob_ in (o, t):
    ob_.matrix_world = Matrix.Translation(at + n * (d_ * 0.5 + 0.004) - Vector((0, 0, h * (0.5 + hang)))) @ rot
    sel([ob_]); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
  uv_real_scale(o, MATS[P['material']].get('tex_m', 0.5)); o.data.materials.append(material(P['material'])); sel([o]); bpy.ops.object.shade_smooth()
  t.data.materials.append(o.data.materials[0])
  sel([o, t], o); bpy.ops.object.join(); rigid(o, 'pelvis')
  # a pouch hanging at the hip is pushed by the thigh: its lower part follows the thigh on that side by up to
  # P.swing (no dangle joint on the shared skeleton; riding the pelvis alone, the sprinting thigh went through it)
  side = 'thigh_l' if (at.x > 0) == (bh('thigh_l').x > 0) else 'thigh_r'
  vt = o.vertex_groups.new(name=side); vp = o.vertex_groups['pelvis']; zt = max(v.co.z for v in o.data.vertices); zb_ = min(v.co.z for v in o.data.vertices)
  for v in o.data.vertices:
    f = P.get('swing', 0.6) * min(1.0, max(0.0, (zt - v.co.z) / max(1e-3, zt - zb_)))
    vp.add([v.index], 1 - f, 'REPLACE'); vt.add([v.index], f, 'REPLACE')
  o['tw_dangle'] = True; return o


def soft_box(w, d_, h, cuts=5, round_=0.55, jitter=0.001):
  """rounded box (stuffed bag body): cube subdivided and pulled toward a sphere by round_"""
  bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
  bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
  for v in bm.verts:
    r = Vector(v.co); q = Vector((max(-0.5, min(0.5, r.x)), max(-0.5, min(0.5, r.y)), max(-0.5, min(0.5, r.z))))
    sp = r.normalized() * 0.5 * 1.2
    sp = Vector((max(-0.5, min(0.5, sp.x)), max(-0.5, min(0.5, sp.y)), max(-0.5, min(0.5, sp.z))))
    r = q.lerp(sp, round_ * 0.5)
    v.co = Vector((r.x * w, r.y * d_, r.z * h)) + Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1))) * jitter
  return bm
def _tube_obj(name, pts, r, mat, closed=False):
  cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 2; cu.use_fill_caps = True
  sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1); sp.use_cyclic_u = closed
  for i, x in enumerate(pts): sp.points[i].co = (x.x, x.y, x.z, 1)
  t = bpy.data.objects.new(name, cu); sc.collection.objects.link(t); sel([t]); bpy.ops.object.convert(target='MESH')
  t = bpy.context.view_layer.objects.active; t.data.materials.append(mat); return t

def _box_obj(name, size, M, mat):
  bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
  for v in bm.verts: v.co = M @ Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
  o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o

def pack_zips(o, pk, P):
  """zip runs on a day pack (16 Dec owner review: plain items lacked their small parts): the main zip arcs over the
  top of the bag from one side to the other, the pocket zip runs across the pocket's top; each is a tape of coil
  teeth (a fine ridge of little boxes) with a slider and a pull tab. Found by casting rays out of the bag in a plane
  (local frame, -Y = out from the back), so they sit on the stuffed surface whatever its shape."""
  from mathutils.bvhtree import BVHTree
  tape = plain_mat('zip_tape_nylon', (0.04, 0.04, 0.045), 0.55, 0.2); metal = plain_mat('zip_pull_metal', (0.32, 0.32, 0.33), 0.35, 0.25)
  outs = []; w, d_, h = P.get('size', [0.29, 0.13, 0.42])
  def run(ob_, c, a0, a1, axis_u, axis_v, name):
    bm = bmesh.new(); bm.from_mesh(ob_.data); bt = BVHTree.FromBMesh(bm); bm.free(); pts = []
    for a in np.linspace(math.radians(a0), math.radians(a1), 90):
      dv = (axis_u * math.cos(a) + axis_v * math.sin(a)).normalized(); hit = bt.ray_cast(c + dv * 0.5, -dv)
      if hit[0] is not None: pts.append(hit[0] + hit[1] * 0.0015)
    if len(pts) < 10: return
    outs.append(_tube_obj(name + '_zip_tape', pts, 0.0028, tape))
    q = pts[len(pts) // 5]; t_ = (pts[len(pts) // 5 + 1] - q).normalized(); nrm = (q - c).normalized()
    M = Matrix.Translation(q + nrm * 0.003) @ Matrix((t_, nrm.cross(t_), nrm)).transposed().to_4x4()
    outs.append(_box_obj(name + '_zip_slider_metal', (0.012, 0.007, 0.004), M, metal))
    side = nrm.cross(t_); down = Vector((0, 0, -1)); down -= nrm * down.dot(nrm); down.normalize()
    M2 = Matrix.Translation(q + nrm * 0.0045 + down * 0.016) @ Matrix((down.cross(nrm), down, nrm)).transposed().to_4x4()
    outs.append(_box_obj(name + '_zip_pull_metal', (0.008, 0.024, 0.0018), M2, metal))
  # main zip: plane parallel to the back, a little out from the middle, from low on one side over the top to the other
  run(o, Vector((0, -d_ * 0.18, h * 0.1)), -15, 195, Vector((1, 0, 0)), Vector((0, 0, 1)), 'main')
  # pocket zip: across the pocket's top, plane through the pocket's middle facing out
  pw, pd_, ph = w * 0.72, d_ * 0.42, h * 0.38
  run(pk, Vector((0, -(d_ * 0.5 + pd_ * 0.35), -h * 0.22 + ph * 0.1)), 30, 150, Vector((1, 0, 0)), Vector((0, -0.6, 1)), 'pocket')
  return outs

def strap_buckles(R):
  """ladder-lock buckle + webbing tail at the low front end of each shoulder strap: a trim (tw_detail, not gated,
  weights from the strap like the sewn details)"""
  res = []
  for spec in R.get('hardware', []):
    g = next((p_ for p_ in parts if p_.name == IID + '_' + spec['part']), None)
    if g is None: continue
    W = g.matrix_world; P_ = [W @ v.co for v in g.data.vertices]; N_ = [(W.to_3x3() @ v.normal).normalized() for v in g.data.vertices]
    ymin = min(p_.y for p_ in P_)   # the strap's chest end: the forward-most outer surface (inner faces of the back
    # half also face -y; picking them put the buckle inside the chest)
    fr = [i for i, p_ in enumerate(P_) if N_[i].y < -0.3 and p_.y < ymin + 0.02]
    if not fr: continue
    zlo = min(P_[i].z for i in fr); band = [i for i in fr if abs(P_[i].z - zlo - spec.get('up', 0.02)) < 0.012]
    if not band: continue
    c = sum((P_[i] for i in band), Vector()) / len(band); n = sum((N_[i] for i in band), Vector()).normalized()
    up = Vector((0, 0, 1)); up -= n * up.dot(n); up.normalize(); side = up.cross(n)
    M = Matrix((side, up, n)).transposed().to_4x4(); mat = plain_mat(spec.get('name', 'buckle') + '_plastic', tuple(spec.get('col', (0.1, 0.1, 0.105))), 0.45, 0.5)
    th = spec.get('th', 0.0035); bw, bh_ = spec.get('w', 0.032), spec.get('h', 0.024); lift = spec.get('lift', 0.006)
    bits = []
    for k_, (sx, sy, ox, oy) in enumerate(((bw, 0.004, 0, bh_ / 2 - 0.002), (bw, 0.004, 0, -bh_ / 2 + 0.002), (bw, 0.003, 0, 0),
                                           (0.004, bh_, bw / 2 - 0.002, 0), (0.004, bh_, -bw / 2 + 0.002, 0))):
      bits.append(_box_obj('%s_%s_%d' % (g.name, spec.get('name', 'buckle'), k_), (sx, sy, th),
                           Matrix.Translation(c + n * lift + side * ox + up * oy) @ M, mat))
    # webbing tail hanging below the buckle
    web = plain_mat(spec.get('name', 'buckle') + '_webbing_nylon', tuple(spec.get('web_col', (0.05, 0.05, 0.055))), 0.6, 0.2)
    bits.append(_box_obj('%s_webbing' % g.name, (bw * 0.75, spec.get('tail', 0.09), 0.0016), Matrix.Translation(c + n * (lift - 0.002) - up * (spec.get('tail', 0.09) / 2 + bh_ / 2)) @ M, web))
    sel(bits, bits[0]); bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = '%s_%s' % (g.name, spec.get('name', 'buckle'))
    for vg in g.vertex_groups: o.vertex_groups.new(name=vg.name)
    dt = o.modifiers.new('dt', 'DATA_TRANSFER'); dt.object = g; dt.use_vert_data = True; dt.data_types_verts = {'VGROUP_WEIGHTS'}
    dt.vert_mapping = 'NEAREST'; dt.layers_vgroup_select_src = 'ALL'; dt.layers_vgroup_select_dst = 'NAME'
    sel([o]); bpy.ops.object.modifier_apply(modifier='dt'); adopt(o); o['tw_detail'] = True; res.append(o)
    print('HARDWARE', o.name, len(o.data.vertices), flush=True)
  return res

def build_pack(P):
  """backpack / carry pack: stuffed main body against the upper back, front pocket, top grab loop; rides spine_03
  (shoulder straps are shell parts of the same set, cut from the skin over each shoulder)"""
  w, d_, h = P.get('size', [0.29, 0.13, 0.42])
  zc = bh(P.get('bone', 'spine_03')).z + P.get('dz', -0.10)
  at, n = surface_point(zc, 180, out=0.012 + LAYER_GAP * (max(1, R.get('layer', 1)) - 1))
  bm = soft_box(w, d_, h, round_=P.get('round', 0.8)); me = bpy.data.meshes.new('pack'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(IID + '_pack', me); sc.collection.objects.link(o)
  pw, pd_, ph = w * 0.72, d_ * 0.42, h * 0.38
  bm = soft_box(pw, pd_, ph, cuts=4, round_=0.45)
  for v in bm.verts: v.co += Vector((0, -(d_ * 0.5 + pd_ * 0.35), -h * 0.22))
  me2 = bpy.data.meshes.new('pocket'); bm.to_mesh(me2); bm.free(); pk = bpy.data.objects.new(IID + '_pocket', me2); sc.collection.objects.link(pk)
  bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=8, radius1=0.006, radius2=0.006, depth=0.08, matrix=Matrix.Translation((0, d_ * 0.1, h * 0.5 + 0.012)) @ Matrix.Rotation(math.radians(90), 4, 'Y'))
  me3 = bpy.data.meshes.new('loop'); bm.to_mesh(me3); bm.free(); lp = bpy.data.objects.new(IID + '_loop', me3); sc.collection.objects.link(lp)
  # local -Y of the pack faces OUT (away from the back); +Y side lies against the back
  rot = (n).to_track_quat('-Y', 'Z').to_matrix().to_4x4()
  zips = pack_zips(o, pk, P) if P.get('zips', True) else []   # local frame, before the pack is placed
  for ob_ in [o, pk, lp] + zips:
    ob_.matrix_world = Matrix.Translation(at + n * (d_ * 0.5)) @ rot
    sel([ob_]); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
  mat = material(P['material'])
  for ob_, lab in ((o, None), (pk, 'pocket'), (lp, 'grabloop')):   # own named copies: the shared small-detail gate
    uv_real_scale(ob_, MATS[P['material']].get('tex_m', 0.5)); m_ = mat if not lab else mat.copy()
    if lab: m_.name = '%s_%s' % (mat.name, lab)
    ob_.data.materials.append(m_)
  sel([o, pk, lp] + zips, o); bpy.ops.object.join(); bpy.ops.object.shade_smooth()
  mottle(o, MATS[P['material']].get('mottle', 0.2), MATS[P['material']].get('mottle_m', 0.2))
  conform_rigid(o, P.get('bone', 'spine_03'), P.get('conform_gap', 0.008))
  rigid(o, P.get('bone', 'spine_03')); o['tw_pack'] = True
  o['tw_mass_kg'] = float(P.get('mass_kg', 2.5))   # loaded day pack (bottle, notebook, apple, jacket): the world check weighs it so
  # the pack's bottom rests on the lower back: it follows spine_01 by up to P.low (rigid on spine_03 alone, a roll
  # drove the lower back 1.4% into it)
  vb = o.vertex_groups.new(name=P.get('low_bone', 'spine_01')); vt_ = o.vertex_groups[P.get('bone', 'spine_03')]
  zs_ = [v.co.z for v in o.data.vertices]; zt, zb_ = max(zs_), min(zs_)
  for v in o.data.vertices:
    f = P.get('low', 0.5) * min(1.0, max(0.0, (zt - v.co.z) / max(1e-3, zt - zb_))) ** 1.5
    vt_.add([v.index], 1 - f, 'REPLACE'); vb.add([v.index], f, 'REPLACE')
  return o

def build_necklace(P):
  """string of beads round the base of the neck with a pendant resting on the breastbone. Rides spine_03."""
  zc = bh('neck_01').z + P.get('dz', -0.02)
  NA = bh('neck_01')
  pts = []
  for a_ in np.linspace(0, 360, 72, endpoint=False):
    front = math.cos(math.radians(a_)) ** 2 if abs(((a_ + 180) % 360) - 180) < 90 else 0.0
    # droop to the front: follow the chest surface down
    q2, n2 = surface_point(zc - P.get('droop', 0.06) * front, a_, out=P.get('out', 0.005) + LAYER_GAP * (max(1, R.get('layer', 1)) - 1), axis=NA)
    pts.append(q2)
  L = 0; segs = []
  for i in range(len(pts)):
    a, b = pts[i], pts[(i + 1) % len(pts)]; segs.append((a, b, L)); L += (b - a).length
  sp = P.get('bead_mm', 9) / 1000; nb = int(L / sp); bm = bmesh.new()
  for k in range(nb):
    s_ = k * sp
    a, b, l0 = next(sg for sg in segs if sg[2] <= s_ < sg[2] + (sg[1] - sg[0]).length)
    c = a.lerp(b, (s_ - l0) / max(1e-6, (b - a).length)); dirv = (b - a).normalized()
    r = sp * 0.42 * (0.85 + 0.3 * random.random())
    m_ = Matrix.Translation(c) @ dirv.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=r, radius2=r, depth=sp * 0.8, matrix=m_)
  me = bpy.data.meshes.new('beads'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(IID + '_beads', me); sc.collection.objects.link(o)
  o.data.materials.append(plain_mat('bone_bead', P.get('bead_col', (0.55, 0.47, 0.36)), 0.55, 0.25))
  if P.get('pendant'):
    q, n = surface_point(zc - P.get('droop', 0.06) - 0.03, 0, out=P.get('out', 0.005) + 0.001 + LAYER_GAP * (max(1, R.get('layer', 1)) - 1), axis=NA); bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.018)
    for v in bm.verts: v.co = Vector((v.co.x * 1.0, v.co.y * 0.35, v.co.z * 1.3))
    me = bpy.data.meshes.new('pend'); bm.to_mesh(me); bm.free(); pd = bpy.data.objects.new(IID + '_pendant', me); sc.collection.objects.link(pd)
    pd.matrix_world = Matrix.Translation(q + n * 0.004) @ (-n).to_track_quat('Y', 'Z').to_matrix().to_4x4(); sel([pd]); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    pd.data.materials.append(plain_mat('pendant_stone', P.get('pendant_col', (0.12, 0.13, 0.12)), 0.45, 0.3))
    sel([o, pd], o); bpy.ops.object.join()
  sel([o]); bpy.ops.object.shade_smooth(); rigid(o, P.get('bone', 'spine_03')); return o

def build_cape(R):
  """CAPE: a cut hide laid over the shoulders and let fall. A body-cut shell hugs the chest and back and reads as a
  vest (owner, 11 Dec). Here a flat sector of hide (open at the front, neck hole) is dropped by Blender cloth
  simulation onto the Idle-posed body, pinned round the neck, so it hangs, flares and folds by itself. Weights: the
  body skin under each point, kept to the shoulder girdle and spine (a hanging panel must not follow the thighs);
  points over the upper arm follow it near the shoulder. The game can re-simulate it from tw.cloth (pin group)."""
  C = R['cape']; s = H / 1.75
  nm, fr = (BUILD_POSE.split('*')[0].split('@') + ['0.5'])[:2]; a_ = play(nm)
  if a_: sc.frame_set(int(a_.frame_range[0] + float(fr) * (a_.frame_range[1] - a_.frame_range[0])))
  dg.update(); M = {pb.name: arm.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted() @ arm.matrix_world.inverted() for pb in arm.pose.bones}
  e = GATE.evaluated_get(dg); cme = bpy.data.meshes.new_from_object(e, depsgraph=dg); col = bpy.data.objects.new('cape_collider', cme)
  sc.collection.objects.link(col); col.matrix_world = GATE.matrix_world.copy(); col.hide_render = True
  rest_pose(); arm.animation_data.action = None
  PB = np.array([col.matrix_world @ v.co for v in cme.vertices])
  c = M['neck_01'] @ bh('neck_01', 0.0) + Vector((0, C.get('back', 0.02) * s, C.get('lift', 0.015) * s))
  r0 = C.get('neck_r', 0.075) * s; r1 = C.get('radius', 0.5) * s; span = math.radians(C.get('span_deg', 250)); step = C.get('step', 0.022) * s
  nr = max(4, int((r1 - r0) / step)); na = max(12, int(span * r1 / step))
  bm = bmesh.new(); grid = []
  slope = math.tan(math.radians(C.get('cone_deg', 22)))
  for i in range(nr + 1):
    r = r0 + (r1 - r0) * i / nr; row = []
    for j in range(na + 1):
      a = math.pi / 2 - span / 2 + span * j / na   # +Y = back: the sector is centred on the back, open at the front (-Y)
      row.append(bm.verts.new(c + Vector((r * math.cos(a), r * math.sin(a), -(r - r0) * slope))))
    grid.append(row)
  for i in range(nr):
    for j in range(na): bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
  me = bpy.data.meshes.new(IID); bm.to_mesh(me); bm.free(); g = bpy.data.objects.new(IID, me); sc.collection.objects.link(g)
  # pinned over the shoulders and back only (pin_span_deg about the back, Wavecairn job 49, 12 Dec): pins round the
  # throat ends were dragged 14 mm into chin and chest when the head pitched forward (Ama knockback); the collar
  # ends now hang free and drape over the collarbones like a real cape's tie ends
  npin = C.get('pin_rows', 2); ps = math.radians(C.get('pin_span_deg', 190)) / 2
  pj = [j for j in range(na + 1) if abs(-span / 2 + span * j / na) <= ps + 1e-6]
  pin = g.vertex_groups.new(name='pin'); pin.add([i * (na + 1) + j for i in range(npin + 1) for j in pj], 1.0, 'REPLACE')
  cm = col.modifiers.new('col', 'COLLISION'); col.collision.thickness_outer = R.get('ease', 0.012) * 1.0 + LAYER_GAP * (max(1, R.get('layer', 1)) - 1); col.collision.cloth_friction = 8
  cl = g.modifiers.new('cloth', 'CLOTH'); st = cl.settings; st.quality = 6; st.mass = C.get('mass', 0.6); st.air_damping = 2.0
  st.tension_stiffness = st.compression_stiffness = 60; st.shear_stiffness = 20; st.bending_stiffness = C.get('bend', 4.0)   # leather: stiff, heavy folds
  st.vertex_group_mass = 'pin'; cs = cl.collision_settings; cs.distance_min = 0.004; cs.use_self_collision = False; cs.collision_quality = 4
  NF = C.get('frames', 60); cl.point_cache.frame_start = 1; cl.point_cache.frame_end = NF
  for f in range(1, NF + 1): sc.frame_set(f)
  ev = g.evaluated_get(dg); sim = bpy.data.meshes.new_from_object(ev, depsgraph=dg)
  g.modifiers.clear(); g.data = sim; sc.frame_set(1); dg.update()
  print('CAPE sim', len(sim.vertices), 'verts', NF, 'frames', flush=True)
  # weights from the posed skin under each point, restricted to the shoulder girdle + spine (+ upper arm near it)
  from mathutils.kdtree import KDTree
  kd = KDTree(len(PB))
  for i, p in enumerate(PB): kd.insert(Vector(p), i)
  kd.balance(); gn = {vg.index: vg.name for vg in GATE.vertex_groups}
  OK = ('spine_', 'pelvis', 'clavicle_', 'neck_01', 'upperarm_')
  zc = c.z
  for v in g.data.vertices:
    p = v.co; _, bi, d = kd.find(p); w = {}
    for x in GATE.data.vertices[bi].groups:
      n_ = gn[x.group]
      if n_.startswith(OK) and (not n_.startswith('upperarm_') or (d < 0.05 * s and zc - p.z < 0.25 * s)): w[n_] = w.get(n_, 0) + x.weight
    if not w:   # hanging panel: rides the spine by height
      t = min(1.0, max(0.0, (zc - p.z) / (0.45 * s))); w = {'spine_03': 1 - t, 'spine_02': t}
    tot = sum(w.values())
    for n_, x in w.items():
      vg = g.vertex_groups.get(n_) or g.vertex_groups.new(name=n_); vg.add([v.index], x / tot, 'REPLACE')
  if g.vertex_groups.get('pin'): g.vertex_groups['pin'].name = 'tw_pin'   # kept: the cloth gate (and the game) pin these to the skin
  pinv = [v.index for v in g.data.vertices if any(x.group == g.vertex_groups['tw_pin'].index and x.weight > 0.5 for x in v.groups)]
  g.vertex_groups.remove(g.vertex_groups['tw_pin'])
  sel([g]); bpy.ops.object.mode_set(mode='WEIGHT_PAINT'); bpy.ops.object.vertex_group_smooth(group_select_mode='ALL', factor=0.5, repeat=R.get('weight_smooth', 3), expand=0.0); bpy.ops.object.mode_set(mode='OBJECT')
  bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4); bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
  bpy.data.objects.remove(col, do_unlink=True)
  g.vertex_groups.new(name='tw_pin').add(pinv, 1.0, 'REPLACE')
  hem_edge(g, R.get('hem_amp', 0.0), R.get('hem_freq', 6.0))
  uv_real_scale(g, MATS[R['material']].get('tex_m', 0.5))
  lbs(g, M, inverse=True)   # back to the T rest the skeleton binds in
  g.data.materials.clear(); g.data.materials.append(material(R['material'])); mottle(g, MATS[R['material']].get('mottle', 0.25), MATS[R['material']].get('mottle_m', 0.25))
  sd = g.modifiers.new('sd', 'SOLIDIFY'); sd.thickness = R.get('thickness', 0.003); sd.offset = 1.0; sd.use_rim = True
  sel([g]); bpy.ops.object.modifier_apply(modifier='sd'); bpy.ops.object.shade_smooth()
  pinv = [v.index for v in g.data.vertices if any(x.group == g.vertex_groups['tw_pin'].index and x.weight > 0.5 for x in v.groups)]
  g.vertex_groups.remove(g.vertex_groups['tw_pin'])   # out of limit/normalise: mixed into the bone weights it shrank the pinned ring (cloth gate blew up)
  adopt(g); g['tw_soft'] = True; g['tw_thick'] = R.get('thickness', 0.003)
  g.vertex_groups.new(name='tw_pin').add(pinv, 1.0, 'REPLACE')
  plant_fault(g)
  g['tw_cloth'] = json.dumps({'pin': 'tw_pin', 'solver_steps_per_frame': 24, 'frames_settle': NF, 'pin_r_m': round(r0 + (r1 - r0) * npin / nr, 3), 'bend': st.bending_stiffness, 'mass': st.mass})
  return g

if kind == 'shell':
  g = build_shell(R); parts.append(g); soft.append(g); COVER_SPECS.append(R['shell'])
elif kind == 'cape':
  g = build_cape(R); parts.append(g); soft.append(g); COVER_SPECS.append(R['shell'])
elif kind == 'set':
  for P in R['parts']:
    if P['kind'] == 'shell':
      P2 = dict(R); P2.update(P); g = build_shell(P2); g.name = IID + '_' + P.get('name', 'shell'); parts.append(g); soft.append(g); COVER_SPECS.append(P['shell'])
    elif P['kind'] == 'pouch': parts.append(build_pouch(P))
    elif P['kind'] == 'necklace': parts.append(build_necklace(P))
    elif P['kind'] == 'pack': parts.append(build_pack(P))
  if R.get('hardware'): FURS.extend(strap_buckles(R))
rep['verts'] = sum(len(p.data.vertices) for p in parts)

if any(p_.get('tw_cloth') for p_ in parts) and os.environ.get('CLOTH_ALL_CLIPS') == '1':
  # cloth items: every game clip (their world check is this simulation, with the body and the ground as colliders)
  CLIPS[:] = sorted({n_.split('_Armature')[0] for n_ in acts})
per, it = fit_loop(parts, soft, None) if acts else ({}, [])
for p_ in parts:
  if 'gcloth' in p_.modifiers: p_.modifiers.remove(p_.modifiers['gcloth'])
rep['motion'] = per; rep['fit_iters'] = it
pk = max([v['poke'] for v in per.values()] or [1]); stv = max([v['stretch_p99'] for v in per.values()] or [9])
# stretch: never more than the skin under it stretches (x1.1 + 0.05) and never past 2.6 (crouch belly skin of a clean body reaches 2.42)
cover_min = min([COVER.get('rest', 0)] + [v.get('cover', 1) for v in per.values()]); rep['cover_rest'] = COVER.get('rest'); rep['cover_min'] = round(cover_min, 4)
# stretch: absolute p99 <= 2.4 (the people rig's own body limit) and excess (garment edge stretch / stretch of the skin
# between the same two points) p99 <= SF (default 2.0: tearing, not the ~1.4-1.8 a shell shaped arms-down shows when
# the arms go overhead; footwear sets its own). Both are reported per clip.
SF = R.get('stretch_factor', 2.0)
st_ok = all(v['stretch_p99'] <= min(3.0, max(2.4, 1.15 * v.get('skin_stretch_p99', 0))) and v.get('excess_p99', 9) <= SF for v in per.values())   # arms overhead stretch the SKIN 2.9x from the arms-down build pose; a shell eased off the skin runs on a larger radius over a bending joint, so it may stretch 10% more than the skin under it (mantle 2.77 vs skin 2.62), never past 3.0
PIN_MM = float(os.environ.get('PIN_MM', 3))
G = {'pins': all(v.get('pin_depth_mm', 0) <= PIN_MM for v in per.values()), 'ground': all(v.get('ground_mm', 0) <= 10 for v in per.values()), 'clips': len(per) >= 8, 'poke': pk <= GATE_POKE, 'stretch': bool(per) and st_ok, 'cover': (not COVER_SPECS) or (COVER.get('rest', 0) >= float(os.environ.get('GATE_COVER', '0.98')) and cover_min >= float(os.environ.get('GATE_COVER_MOVE', '0.95')))}   # moving, real sleeves and hems ride up a little
rep['gates'] = G; rep['verdict'] = 'PASS' if all(G.values()) else 'FIX'
print('WEAR', IID, rep['verdict'], json.dumps(G), 'poke', pk, 'stretch', stv, flush=True)

def outward_all(objs):
  """closed shells wound inside-out (negative signed volume) are flipped before export: shared qa/inverted.py
  (hukg42 11458100) FAILs them; the pouch's drawstring/thong rings came out wound inward (18 Dec). Open sheets
  (single-sided cloth before solidify) are left alone."""
  n = 0
  for o in objs:
    if o.type != 'MESH' or not o.data.polygons: continue
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); seen = set(); flip = []
    for f0 in bm.faces:
      if f0.index in seen: continue
      comp = []; stack = [f0]; seen.add(f0.index)
      while stack:
        f = stack.pop(); comp.append(f)
        for e in f.edges:
          for g in e.link_faces:
            if g.index not in seen: seen.add(g.index); stack.append(g)
      if any(not e.is_manifold for f in comp for e in f.edges): continue
      vol = 0.0
      for f in comp:
        vs = [v.co for v in f.verts]
        for i in range(1, len(vs) - 1): vol += vs[0].dot(vs[i].cross(vs[i + 1]))
      if vol < 0: flip.extend(comp)
    if flip:
      bmesh.ops.reverse_faces(bm, faces=flip, flip_multires=True); bm.to_mesh(o.data); o.data.update(); n += len(flip)
      print('OUTWARD', o.name, len(flip), 'faces flipped', flush=True)
    bm.free()
  return n

# ---- pose sheet (grey room, the same clips as the people rig sheet) for the eye
def sheet():
  sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('SHEET_SPP', '24')); sc.cycles.use_denoising = True
  try:   # GPU for real on pods (hukg42 qa/cycles_gpu.py: logs CYCLES_DEVICE; the sheets ran on CPU before, 12 Dec)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); from cycles_gpu import use_gpu; use_gpu(sc)
  except ImportError: print('CYCLES_DEVICE CPU (qa/cycles_gpu.py missing)')
  try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
  except Exception: pass
  sc.render.resolution_x, sc.render.resolution_y = 480, 640
  w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.25, 0.25, 0.25, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
  sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3.5; sun.rotation_euler = (math.radians(50), 0, math.radians(-30))
  cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50; cam.data.clip_start = 0.05
  ENV.hide_render = True
  shots = []
  POSES = [('rest', 0, 0), ('rest', 0, 180), ('Walk_Loop', 0.3, 30), ('Sprint_Loop', 0.5, 60), ('Sitting_Idle_Loop', 0.5, 20), ('Crouch_Idle_Loop', 0.5, 20), ('OverhandThrow', 0.45, 0)]
  if os.environ.get('SHEET_POSES'):   # debugging a clip: SHEET_POSES='Jump_Start:0.4:20,Jump_Start:0.6:90'
    POSES = [(a_.split(':')[0], float(a_.split(':')[1]), float(a_.split(':')[2])) for a_ in os.environ['SHEET_POSES'].split(',')]
  for nm, frac, yaw in POSES:
    if nm == 'rest': rest_pose()
    else:
      a = play(nm)
      if not a: continue
      sc.frame_set(int(a.frame_range[0] + frac * (a.frame_range[1] - a.frame_range[0]))); dg.update()
    focus = Vector((0, 0, Z0 + R.get('focus_z', 0.55) * H)); dist = R.get('cam_dist', 2.4) * H / 1.7
    y = math.radians(yaw); cam.location = focus + Vector((math.sin(y) * dist, -math.cos(y) * dist, 0.05 * H))
    cam.rotation_euler = (focus - cam.location).to_track_quat('-Z', 'Y').to_euler()
    p = '%s/pose_%s_%d.png' % (OUT, nm, yaw); sc.render.filepath = p; bpy.ops.render.render(write_still=True); shots.append(p)
  rest_pose()
  try:
    img_write('%s/%s_sheet.jpg' % (OUT, IID), np.concatenate([img_read(s_) for s_ in shots], 1), 88)
  except Exception as e: print('sheet', e)
def hide_in_render(on):
  if HIDE.get('mask') is None: return
  me = body.data
  if on:
    at = me.attributes.get('tw_hidden') or me.attributes.new('tw_hidden', 'FLOAT', 'POINT'); at.data.foreach_set('value', HIDE['mask'].astype(np.float32))
  for slot in body.material_slots:
    m = slot.material
    if m is None or not m.use_nodes: continue
    nt = m.node_tree; out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None)
    if out is None or not out.inputs['Surface'].is_linked: continue
    if on:
      src = out.inputs['Surface'].links[0].from_socket; at_ = nt.nodes.new('ShaderNodeAttribute'); at_.attribute_name = 'tw_hidden'; at_.name = 'twh_a'
      mx = nt.nodes.new('ShaderNodeMixShader'); mx.name = 'twh_m'; tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.name = 'twh_t'
      nt.links.new(at_.outputs['Fac'], mx.inputs['Fac']); nt.links.new(src, mx.inputs[1]); nt.links.new(tr.outputs['BSDF'], mx.inputs[2]); nt.links.new(mx.outputs['Shader'], out.inputs['Surface'])
    elif 'twh_m' in nt.nodes:
      mx = nt.nodes['twh_m']; src = mx.inputs[1].links[0].from_socket if mx.inputs[1].is_linked else None
      for k in ('twh_a', 'twh_m', 'twh_t'): nt.nodes.remove(nt.nodes[k])
      if src is not None: nt.links.new(src, out.inputs['Surface'])
  if not on and me.attributes.get('tw_hidden'): me.attributes.remove(me.attributes['tw_hidden'])
if os.environ.get('SHEET', '1') == '1':
  hide_in_render(True); sheet(); hide_in_render(False)

# hidden skin while worn (game: skip these body vertices' triangles, or alpha 0 via a per-vertex mask, for this body)
if HIDE.get('mask') is not None and HIDE['mask'].any():
  ix = np.nonzero(HIDE['mask'])[0]; br = np.nonzero(np.diff(ix) > 1)[0]
  rg = [[int(a_), int(b_)] for a_, b_ in zip(np.r_[ix[0], ix[br + 1]], np.r_[ix[br], ix[-1]])]
  tw['hide_skin'] = {'body': os.path.basename(BODY), 'body_verts': len(HIDE['mask']), 'ranges': rg,
                     'rule': 'body vertices (inclusive ranges, body mesh order) that stay under this item in every gated clip frame and >= 6 cm inside its hems: not drawn while worn'}
  rep['hide_skin_verts'] = int(len(ix))
# ---- export: the garment + skeleton (game attaches it to the person's skeleton by joint names), and worn = body + garment
for p in parts:
  t_ = dict(tw, part=p.name)
  if p.get('tw_dangle'): t_['dangle'] = {'spring': True, 'rest_clips': sorted(DANGLE_CLIPS)}
  if p.get('tw_mass_kg') is not None: t_['mass_kg'] = round(float(p['tw_mass_kg']), 2)   # world check weighs the part at its real mass
  p['tw'] = json.dumps(t_)
for fo in FURS: fo['tw'] = json.dumps(dict(tw, part=fo.name, fur=True))
if R.get('leg_collide') or R.get('arm_collide'):
  tw['collide'] = {'bones': (['thigh_l', 'thigh_r', 'calf_l', 'calf_r'] if R.get('leg_collide') else []) + (['upperarm_l', 'upperarm_r', 'lowerarm_l', 'lowerarm_r'] if R.get('arm_collide') else []),
                   'radius_m': {n: [round(float(x), 4) for x in LEGC['R'][i]] for i, n in enumerate(('thigh_l', 'thigh_r', 'calf_l', 'calf_r', 'upperarm_l', 'upperarm_r', 'lowerarm_l', 'lowerarm_r'))} if 'R' in LEGC else {},
                   'rule': 'push cloth points out of the posed bone capsules to radius_m[bin of t along the bone] (8 bins), x0.8 at the socket end; legs fade out from hip+0.02 to hip+0.15 m x H/1.75 (people/rig.py collide)'}
for p in parts: p['tw'] = json.dumps(dict(json.loads(p['tw']), collide=tw.get('collide')) if 'collide' in tw else json.loads(p['tw']))
arm['tw'] = json.dumps(tw)
rest_pose(); arm.animation_data.action = None
# ---- WEATHERING (owner gap sheet 12 Dec: "too clean" was the common cause): shared tools/pipes/common/weathering.py
# bakes use history into each part's own base colour (grime in folds and seams, worn lighter edges and hems, low
# frequency tone drift). Leather/hide parts take its 'leather' preset; cloth a softer one (cloth wears paler and
# duller at hems, not scuffed); fur shells keep their alpha strands untouched. Run after every gate: geometry is the
# same, only the colour changes. WEATHER=0 or item "weather": "none" turns it off; "weather": {preset, key: value}.
def ensure_col(o):
  me = o.data
  if 'Col' not in me.color_attributes:
    ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER'); ca.data.foreach_set('color', [1.0] * (4 * len(me.loops)))
  me.color_attributes.active_color = me.color_attributes['Col']; me.color_attributes.render_color_index = me.color_attributes.active_color_index
DETAILS = [f for f in FURS if f.get('tw_detail')]   # sewn strips: same fabric as their garment, weathered with it
for p in parts + DETAILS:
  if p.type == 'MESH': ensure_col(p)
WX = R.get('weather', {})
if os.environ.get('WEATHER', '1') == '1' and WX != 'none':
  try:
    sys.path.insert(0, os.path.join(HERE, '..', 'common')); import weathering
    FABRIC = dict(grime=0.35, gtint=(0.50, 0.46, 0.42), edge=0.14, etint=(1.12, 1.10, 1.07), var=0.14, vscale=5.0, hue=0.03)
    LEATHER_W = ('hide', 'buckskin', 'leather', 'suede', 'boot', 'lace', 'thong', 'strap')
    rep['weather'] = []
    for p in parts + DETAILS:
      mn = ' '.join(m.name.lower() for m in p.data.materials if m)
      if 'fur' in mn or not p.data.materials: continue
      pre = (WX.get('preset') if isinstance(WX, dict) else None) or ('leather' if any(w in mn for w in LEATHER_W) else 'fabric')
      over = dict(FABRIC) if pre == 'fabric' else {}
      over.update({k: v for k, v in (WX.items() if isinstance(WX, dict) else []) if k != 'preset'})
      # vertex colour (default): the tiled scan's weave stays sharp; WEATHER_MODE=bake re-bakes the albedo instead
      if os.environ.get('WEATHER_MODE', 'vc') == 'vc':
        info = weathering.apply_vc([p], 'leather' if pre == 'fabric' else pre, samples=int(os.environ.get('WEATHER_SPP', 16)), **over)
        rep['weather'].append({'part': p.name, 'preset': pre, 'mode': 'vertex colour', 'vc': info.get('vc')})
        print('WEATHER', IID, p.name, pre, 'vc', info.get('vc'), flush=True)
      else:
        info = weathering.apply([p], 'leather' if pre == 'fabric' else pre, samples=int(os.environ.get('WEATHER_SPP', 16)), **over)
        rep['weather'].append({'part': p.name, 'preset': pre, 'baked': [b['image'] for b in info.get('baked', [])], 'relayout': info.get('relayout', [])})
        print('WEATHER', IID, p.name, pre, [b['size'] for b in info.get('baked', [])], flush=True)
  except Exception as e_:
    import traceback; traceback.print_exc(); print('WEATHER FAIL', IID, repr(e_), flush=True); rep['weather_error'] = repr(e_)
outward_all(parts + FURS)   # before the idle copy and both exports
# idle-posed static copy (body + garment) for the photo bar field shot (qa/prop_shot.py photographs static meshes)
a_ = play('Idle_Loop')
if a_:
  sc.frame_set(int(sum(a_.frame_range) / 2)); dg.update(); st_ = []
  for o in parts + FURS + [body]:
    e = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(e, preserve_all_data_layers=True, depsgraph=dg)
    c = bpy.data.objects.new(o.name + '_idle', me); sc.collection.objects.link(c); c.matrix_world = o.matrix_world.copy(); st_.append(c)
  for o in st_:
    for m_ in list(o.modifiers): o.modifiers.remove(m_)
  # how far worn soles reach below the bare skin when standing (Idle): the worn figure is lifted by this
  zmin_ = lambda L: min([min((c.matrix_world @ v.co).z for v in c.data.vertices) for c in L if len(c.data.vertices)] or [9])
  IDLE_DROP = max(0.0, zmin_([st_[-1]]) - zmin_(st_[:len(parts)])) if R.get('sole') else 0.0
  vcol_pick(st_); sel(st_); bpy.ops.export_scene.gltf(filepath='%s/%s_idle_posed.glb' % (OUT, IID), export_format='GLB', use_selection=True, export_extras=True, export_vertex_color='ACTIVE', export_animations=False, export_skins=False)
  for o in st_: bpy.data.objects.remove(o, do_unlink=True)
rest_pose(); arm.animation_data.action = None
# footwear lifts the wearer by its sole (or by how far the worn soles reach below the bare skin in Idle, if more):
# the game raises the person's root by tw.lift_m, and the worn figure is exported standing on its soles
LIFT = ((R.get('sole') or {}).get('mm', 0) + (R.get('sole') or {}).get('heel_mm', 0)) / 1000.0
LIFT = round(max(LIFT, globals().get('IDLE_DROP', 0.0)), 4)
if LIFT: tw['lift_m'] = LIFT; arm['tw'] = json.dumps(tw); rep['lift_m'] = LIFT
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
bpy.data.objects.remove(ENV, do_unlink=True)
sel(parts + FURS + [arm], parts[0])
vcol_pick([o for o in bpy.data.objects if o.type == 'MESH'])
bpy.ops.export_scene.gltf(filepath='%s/%s_bl.glb' % (OUT, IID), export_format='GLB', use_selection=True, export_extras=True, export_vertex_color='ACTIVE', export_animations=False, export_skins=True, export_yup=True)
if LIFT:
  arm.location.z += LIFT; dg.update()
sel(parts + FURS + [arm, body], parts[0])
bpy.ops.export_scene.gltf(filepath='%s/%s_worn_bl.glb' % (OUT, IID), export_format='GLB', use_selection=True, export_extras=True, export_vertex_color='ACTIVE', export_animations=False, export_skins=True, export_yup=True)
json.dump(rep, open('%s/%s_wear.json' % (OUT, IID), 'w'), indent=1)
print('WEAR_DONE', IID, flush=True)
