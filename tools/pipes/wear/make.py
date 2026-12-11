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
import bpy, bmesh, sys, os, json, math, random
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils import noise as mnoise
A = sys.argv[sys.argv.index('--') + 1:]
BODY, CAT, IID, OUT = A[:4]; MOTION = A[4] if len(A) > 4 else None
os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
cat = json.load(open(CAT)); R = next(x for x in cat['items'] if x['id'] == IID)
MATS = cat.get('materials', {})
TEX = os.environ.get('WEAR_TEX', '/tmp/wear_tex'); os.makedirs(TEX, exist_ok=True)
POKE_MM = float(os.environ.get('POKE_MM', '3'))
FIT_ITERS = int(os.environ.get('FIT_ITERS', '3'))
CLIPS = os.environ.get('CLIPS', 'Idle_Loop,Walk_Loop,Sprint_Loop,Sitting_Idle_Loop,Crouch_Idle_Loop,OverhandThrow,Jump_Start,TreeChopping_Loop,Walk_Carry_Loop,Farm_Harvest,Idle_FoldArms_Loop,Roll').split(',')
rep = {'id': IID, 'body': os.path.basename(BODY), 'slot': R.get('slot'), 'era': R.get('era')}
random.seed(R.get('seed', 7))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()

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
  r = env.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = voxel; r.use_smooth_shade = True
  # volume-preserving smooth (a plain Smooth shrinks the shoulders and chest inside the real body)
  s = env.modifiers.new('s', 'LAPLACIANSMOOTH'); s.iterations = smooth; s.lambda_factor = 0.5; s.use_volume_preserve = True; s.use_normalized = True
  sel([env]); bpy.ops.object.modifier_apply(modifier='r'); bpy.ops.object.modifier_apply(modifier='s')
  bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
  return env
ENV = envelope(float(os.environ.get('ENV_VOXEL', '0.008')), int(os.environ.get('ENV_SMOOTH', '3')))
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

def shell(spec):
  """region of the envelope pushed out by ease: bones (owner sets) + cuts"""
  # cut from the SKINNED proxy: every garment point carries exactly the weights of the skin point it lies over, so under
  # skinning it stays ease-outside the moving skin and can only poke where the skin itself folds (armpit, crotch)
  me = PROXY.data.copy(); g = bpy.data.objects.new(IID, me); sc.collection.objects.link(g)
  for vg in PROXY.vertex_groups: g.vertex_groups.new(name=vg.name)
  bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
  pts = [v.co.copy() for v in bm.verts]; own = owners(pts); keep_b = set(spec['bones'])
  # half-space cuts first: each cut runs a clean plane through the mesh so hems are straight edge loops, not jagged
  for c in spec.get('cuts', []):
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
  dl = bm.verts.layers.deform.active; names = [vg.name for vg in PROXY.vertex_groups]
  def kept(nm): return nm in keep_b or any(k.endswith('*') and nm.startswith(k[:-1]) for k in keep_b)
  kidx = {i for i, nm in enumerate(names) if kept(nm)}
  sc_ = {v: sum(w for gi, w in v[dl].items() if gi in kidx) for v in bm.verts} if dl else {v: 1.0 for v in bm.verts}
  for _ in range(spec.get('region_smooth', 4)):
    sc_ = {v: 0.5 * sc_[v] + 0.5 * (sum(sc_[e.other_vert(v)] for e in v.link_edges) / max(1, len(v.link_edges))) for v in bm.verts}
  bmesh.ops.delete(bm, geom=[v for v in bm.verts if sc_[v] < 0.5], context='VERTS')
  # fill pin holes left inside the region (small boundary loops), keep the real openings (neck, cuffs, hem)
  bm.edges.ensure_lookup_table()
  bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=spec.get('fill_sides', 24))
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

def folds(g, spec):
  """soft folds of real worn cloth: bunching rings around each limb (strongest near the listed joints: knees, ankles,
  elbows, waist) plus a few long drape lines, as surface displacement along the normal. Cloth that is an exact offset
  of the skin reads as paint or a wetsuit (leggings, 11 Dec)."""
  if not spec: return
  amp, wave = spec.get('amp', 0.006), spec.get('wave', 0.06); J = [bh(j) for j in spec.get('joints', [])]
  bm = bmesh.new(); bm.from_mesh(g.data); bm.normal_update(); ph = random.random() * 6.28
  dl = bm.verts.layers.deform.active; names = [vg.name for vg in g.vertex_groups]
  for v in bm.verts:
    # axis of the bone that carries this point: rings run across it
    b = None
    if dl and v[dl]:
      gi = max(v[dl].items(), key=lambda x: x[1])[0]; b = arm.data.bones.get(names[gi]) if gi < len(names) else None
    ax = (arm.matrix_world.to_3x3() @ (b.tail_local - b.head_local)).normalized() if b else Vector((0, 0, 1))
    # anisotropic noise: squeezed along the bone (creases run across the limb and wander), ridged so a crease is
    # a sharp fold between soft bulges, not a sine ring (the first sine version read as a quilted tube)
    q = v.co + Vector((ph, ph * 0.7, ph * 1.3))
    along = q.dot(ax); side = q - ax * along
    c = Vector((along / wave * 2.0, side.x / (wave * 3.0), side.y / (wave * 3.0) + side.z / (wave * 3.0)))
    r = 1.0 - abs(mnoise.noise(c))
    r = r * r
    lumpy = mnoise.noise(q * (1.0 / (wave * 4)))
    near = max([math.exp(-((v.co - j).length / 0.10) ** 2) for j in J] or [0.0])
    v.co += v.normal * amp * (r * (0.25 + 1.1 * near) + 0.35 * lumpy)
  bm.to_mesh(g.data); bm.free(); g.data.update()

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
def graded(i, m):
  """scan albedo -> its own pattern around the target mean linear colour (contrast keeps the scan's grain)"""
  from PIL import Image
  src = fetch(i); key = '%s_%s' % (i, '_'.join('%.3f' % c for c in m.get('albedo', [0, 0, 0])) + '_%.2f' % m.get('contrast', 1))
  p = '%s/%s_g.png' % (TEX, key)
  if not os.path.exists(p):
    a = srgb2lin(np.asarray(Image.open(src['d']).convert('RGB'), np.float32) / 255.)
    if 'albedo' in m:
      lum = a @ np.array([0.2126, 0.7152, 0.0722]); rel = lum / max(1e-4, lum.mean())
      rel = 1 + (rel - 1) * m.get('contrast', 1.0)
      t = np.array(m['albedo'], np.float32)
      # keep a share of the scan's own colour variation (hide is never one flat tint)
      cv = a / np.maximum(1e-4, lum[..., None]); cv = cv / np.maximum(1e-4, cv.reshape(-1, 3).mean(0))
      a = rel[..., None] * t * (1 + (cv - 1) * m.get('colour_var', 0.3))
    Image.fromarray((np.clip(lin2srgb(np.clip(a, 0, 1)), 0, 1) * 255).astype(np.uint8)).save(p)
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
  nt.links.new(tex(pd, False).outputs[0], bsdf.inputs['Base Color'])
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
    try: bsdf.inputs['Sheen Weight'].default_value = m['sheen']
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
    nt = mat.node_tree; b = nt.nodes['Principled BSDF']; lk = b.inputs['Base Color'].links[0]; src = lk.from_socket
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
def rigid(o, bone):
  """rigid wearable: one bone, weight 1"""
  o.vertex_groups.clear(); vg = o.vertex_groups.new(name=bone); vg.add(range(len(o.data.vertices)), 1.0, 'REPLACE')
  o.parent = arm; o.matrix_parent_inverse = arm.matrix_world.inverted(); m = o.modifiers.new('arm', 'ARMATURE'); m.object = arm

# ---- collision proxy: the envelope skinned like the body. Image-to-3D bodies are many loose shells with mixed face
# winding, so a signed distance to the raw body flips sign at random (the first fit loop pushed points INTO the body).
# The proxy is one watertight, outward-facing surface that moves like the skin: poke = garment point inside the proxy.
PROXY = bpy.data.objects.new('proxy', ENV.data.copy()); sc.collection.objects.link(PROXY); PROXY.data.materials.clear()
skin(PROXY, R.get('weight_smooth', 0)); PROXY.hide_render = True
# ---- clip gate
mo = imp(MOTION) if MOTION else []
acts = {a.name: a for a in bpy.data.actions}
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
def clip_gate(parts, frames=5):
  """parts: garment objects (skinned/rigid). Returns per-clip poke share, depth p99, worst per-vertex depth (rest
  vertex index order of the first part), stretch p99 of soft parts."""
  per = {}; worst = {p.name: np.zeros(len(p.data.vertices)) for p in parts}; TARGET.clear()
  for p in parts: TARGET[p.name] = np.full(len(p.data.vertices), -1)
  rest = {}
  for p in parts:
    e = p.evaluated_get(dg); me = e.to_mesh(); rest[p.name] = np.array([p.matrix_world @ v.co for v in me.vertices]); e.to_mesh_clear()
  edges = {p.name: np.array([e.vertices[:] for e in p.data.edges]) for p in parts}
  # rest baseline: garment points already under a loose body shell at rest (hair over the shoulders, a baked flap)
  # count only if a pose pushes them deeper; the outward direction for the fit loop = body normal under each point
  rest_pose(); bt0, _ = body_bvh(True, PROXY); sd0 = {}; OUTN.clear()
  for p in parts:
    s0 = np.empty(len(rest[p.name])); nn = np.zeros((len(rest[p.name]), 3))
    for i, x in enumerate(rest[p.name]):
      loc, n, fi, d = bt0.find_nearest(Vector(x)); s0[i] = (Vector(x) - loc).dot(n) if fi is not None else 1.0; nn[i] = n if fi is not None else (0, 0, 1)
    # REST_BASELINE=1 only for image-to-3D bodies with baked clothes/hair shells; base-layer bodies count every point
    sd0[p.name] = np.minimum(s0, 0.0) if os.environ.get('REST_BASELINE') == '1' else np.zeros(len(s0)); OUTN[p.name] = nn
  for nm in CLIPS:
    a = play(nm)
    if not a: continue
    sq_n = [0]
    f0, f1 = map(int, a.frame_range); pk = 0.0; dp = 0.0; st = 1.0
    for f in np.linspace(f0, f1, frames).astype(int):
      sc.frame_set(int(f)); dg.update(); bt, _ = body_bvh(True, PROXY)
      for p in parts:
        e = p.evaluated_get(dg); me = e.to_mesh(); P = [p.matrix_world @ v.co for v in me.vertices]; e.to_mesh_clear()
        sd = np.empty(len(P)); fis = np.full(len(P), -1)
        for i, x in enumerate(P):
          loc, n, fi, d = bt.find_nearest(x)
          sd[i] = (x - loc).dot(n) if fi is not None else 1.0; fis[i] = fi if fi is not None else -1
        sd = sd - sd0[p.name]          # relative to the rest baseline (0 for points outside the body at rest)
        # squeezed, not seen: a point pressed between two body parts (cloth under a lowered arm, behind a bent knee) is
        # enclosed by body in almost every direction. Real cloth is squeezed flat there and no camera sees it.
        for i in np.nonzero(sd < -POKE_MM / 1000)[0]:
          x = P[i]; hits = 0
          for dv in DIRS:
            r = bt.ray_cast(x + dv * 0.002, dv, 0.08)
            if r[0] is not None: hits += 1
          if hits >= len(DIRS) - 1: sd[i] = 0.0; sq_n[0] += 1
        inside = -sd; inside[sd > 0] = 0
        # tiny loose body shells (hair strands, fingers) can sit over a garment at rest: only count points that
        # were outside at rest pose (rest check runs as the first clip frame of Idle)
        deeper = inside > worst[p.name]; TARGET[p.name][deeper] = fis[deeper]
        worst[p.name] = np.maximum(worst[p.name], inside)
        pk = max(pk, float((sd < -POKE_MM / 1000).mean())); dp = max(dp, float(np.percentile(inside, 99)))
        if p.get('tw_soft') and len(edges[p.name]):
          Pn = np.array(P); E = edges[p.name]; L0 = np.linalg.norm(rest[p.name][E[:, 0]] - rest[p.name][E[:, 1]], axis=1)
          ok = L0 > 1e-3; r = np.linalg.norm(Pn[E[:, 0]] - Pn[E[:, 1]], axis=1)[ok] / L0[ok]
          st = max(st, float(np.percentile(r, 99)))
    per[nm] = {'poke': round(pk, 4), 'depth_p99_mm': round(dp * 1000, 1), 'stretch_p99': round(st, 3), 'squeezed': sq_n[0]}
  rest_pose()
  if os.environ.get('POKEDBG'):
    for p in parts:
      bad = np.nonzero(worst[p.name] > POKE_MM / 1000)[0]
      if len(bad):
        P0 = rest[p.name][bad]; ow = owners(P0); cnt = {}
        for o in ow: cnt[o] = cnt.get(o, 0) + 1
        tc = {}
        for i in bad:
          fi = int(TARGET[p.name][i]); tb = top_bone(PROXY, PROXY.data.polygons[fi].vertices[0]) if fi >= 0 else None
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
        if fi >= 0: tb = top_bone(PROXY, PROXY.data.polygons[fi].vertices[0])
        if BLEND and chain(tb) != chain(top_bone(p, int(i))) and fi >= 0: blend[int(i)] = PROXY.data.polygons[fi].vertices[0]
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
        for g in PROXY.data.vertices[tv].groups:
          nm_ = PROXY.vertex_groups[g.group].name; own[nm_] = own.get(nm_, 0) + g.weight * f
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

OUTN = {}; TARGET = {}
BLEND = os.environ.get('BLEND', '1') == '1'
PUSH_MAX = float(os.environ.get('PUSH_MAX', '0.006'))   # a deep poke is a weighting problem, not an ease one: never balloon the cloth
DIRS = [Vector(d) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (0.577, 0.577, 0.577), (-0.577, -0.577, 0.577))]
GATE_POKE = float(os.environ.get('GATE_POKE', '0.005'))   # <= 0.5% of points ever inside the body by > 3 mm

# ---- build by kind
parts, soft = [], []
kind = R['kind']
tw = {'kind': 'wearable', 'type': R['type'], 'name': R['name'], 'era': R.get('era'), 'slot': R['slot'], 'layer': R.get('layer', 1),
      'uses': [{'use': u} for u in R.get('uses', ['wear'])], 'warmth_clo': R.get('warmth_clo', 0.0), 'material': R.get('material'),
      'features': R.get('features', []), 'contents': R.get('contents', []), 'body_fit': os.path.basename(BODY)}
if kind == 'shell':
  g = shell(R['shell']); ease = R.get('ease', 0.012)
  if os.environ.get('STAGE') == 'shell': ease = 0.0
  push(g, ease)
  folds(g, R.get('folds'))
  hem_edge(g, R.get('hem_amp', 0.0), R.get('hem_freq', 6.0))
  uv_real_scale(g, MATS[R['material']].get('tex_m', 0.5))
  g.data.materials.clear(); g.data.materials.append(material(R['material'])); mottle(g, MATS[R['material']].get('mottle', 0.25), MATS[R['material']].get('mottle_m', 0.25))
  if os.environ.get('STAGE') in ('shell', 'push'): R['thickness'] = 0.0001
  sd = g.modifiers.new('sd', 'SOLIDIFY'); sd.thickness = R.get('thickness', 0.003); sd.offset = 1.0; sd.use_rim = True
  sel([g]); bpy.ops.object.modifier_apply(modifier='sd'); bpy.ops.object.shade_smooth()
  adopt(g); g['tw_soft'] = True
  parts.append(g); soft.append(g)
elif kind == 'rigid':
  pass
rep['verts'] = sum(len(p.data.vertices) for p in parts)

per, it = fit_loop(parts, soft, None) if acts else ({}, [])
rep['motion'] = per; rep['fit_iters'] = it
pk = max([v['poke'] for v in per.values()] or [1]); stv = max([v['stretch_p99'] for v in per.values()] or [9])
G = {'clips': len(per) >= 8, 'poke': pk <= GATE_POKE, 'stretch': stv <= float(os.environ.get('GATE_STRETCH', '1.6'))}
rep['gates'] = G; rep['verdict'] = 'PASS' if all(G.values()) else 'FIX'
print('WEAR', IID, rep['verdict'], json.dumps(G), 'poke', pk, 'stretch', stv, flush=True)

# ---- pose sheet (grey room, the same clips as the people rig sheet) for the eye
def sheet():
  sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('SHEET_SPP', '24')); sc.cycles.use_denoising = True
  try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
  except Exception: pass
  sc.render.resolution_x, sc.render.resolution_y = 480, 640
  w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.25, 0.25, 0.25, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
  sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3.5; sun.rotation_euler = (math.radians(50), 0, math.radians(-30))
  cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
  ENV.hide_render = True
  shots = []
  for nm, frac, yaw in [('rest', 0, 0), ('rest', 0, 180), ('Walk_Loop', 0.3, 30), ('Sprint_Loop', 0.5, 60), ('Sitting_Idle_Loop', 0.5, 20), ('Crouch_Idle_Loop', 0.5, 20), ('OverhandThrow', 0.45, 0)]:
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
    from PIL import Image
    ims = [Image.open(s).convert('RGB') for s in shots]; W_, H_ = ims[0].size; s = Image.new('RGB', (W_ * len(ims), H_))
    for i, im in enumerate(ims): s.paste(im, (i * W_, 0))
    s.save('%s/%s_sheet.jpg' % (OUT, IID), quality=88)
  except Exception as e: print('sheet', e)
if os.environ.get('SHEET', '1') == '1': sheet()

# ---- export: the garment + skeleton (game attaches it to the person's skeleton by joint names), and worn = body + garment
for p in parts: p['tw'] = json.dumps(tw)
arm['tw'] = json.dumps(tw)
rest_pose(); arm.animation_data.action = None
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
bpy.data.objects.remove(ENV, do_unlink=True)
sel(parts + [arm], parts[0])
bpy.ops.export_scene.gltf(filepath='%s/%s_bl.glb' % (OUT, IID), export_format='GLB', use_selection=True, export_extras=True, export_animations=False, export_skins=True, export_yup=True)
sel(parts + [arm, body], parts[0])
bpy.ops.export_scene.gltf(filepath='%s/%s_worn_bl.glb' % (OUT, IID), export_format='GLB', use_selection=True, export_extras=True, export_animations=False, export_skins=True, export_yup=True)
json.dump(rep, open('%s/%s_wear.json' % (OUT, IID), 'w'), indent=1)
print('WEAR_DONE', IID, flush=True)
