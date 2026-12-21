# Rebuild ears on a rigged image-to-3D quad (21 Dec wolf wb21 c2: image-to-3D ears sat one in front of the other on a
# yawed skull and read as a 'crown' at 30 m). The old ears/tufts are pressed down onto a skull dome (surface kept, so no
# holes), then two clean ears are added: a curved triangular shell, open to the front, skinned by copying the weights of
# the nearest skull vertex, with their own material (outer coat, paler inner).
#   blender -b -P beast_ears.py -- IN_bl.glb OUT_bl.glb SPEC.json
# SPEC: skull_c [x,y] (top centre), fwd2 [x,y] (head forward in plan), z_cap, dome_k (z drop per r^2), dome_r (m),
#       ear: {sep, back, z, h, w, d, tilt_out, tilt_back, outer_srgb, inner_srgb}
import bpy, bmesh, sys, json, os, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]; S = json.load(open(a[2]))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 60
bpy.ops.import_scene.gltf(filepath=SRC)
for o in list(bpy.data.objects):
  if o.type == 'MESH' and o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); body = next(o for o in bpy.data.objects if o.type == 'MESH' and o.parent == arm)
if arm.animation_data: arm.animation_data.action = None
for pb in arm.pose.bones: pb.matrix_basis.identity()
bpy.context.view_layer.update()
me = body.data; mw = body.matrix_world; mwi = mw.inverted()
co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
M = np.array(mw); W = co @ M[:3, :3].T + M[:3, 3]
c = np.array(S['skull_c'], float); f2 = np.array(S['fwd2'], float); f2 /= np.linalg.norm(f2); l2 = np.array([-f2[1], f2[0]])
r = np.linalg.norm(W[:, :2] - c, axis=1); zcap = S['z_cap']; dome = zcap - S.get('dome_k', 3.8) * r ** 2
inside = (r < S.get('dome_r', 0.17)) & (((W[:, :2] - c) @ f2) > -S.get('nape', 0.06)); over = inside & (W[:, 2] > dome)
W[over, 2] = dome[over] - 0.002 * np.random.default_rng(1).random(over.sum())   # pressed flat onto the dome (tiny jitter: no z-fight)
if S.get('smooth_iters', 0):   # soften the pressed cap's rim (pressing left a lid edge): welded laplacian over the cap + 3 cm
  key = np.round(co / 1e-5).astype(np.int64); _, wid = np.unique(key, axis=0, return_inverse=True); wid = wid.ravel(); nw = wid.max() + 1
  ev = np.zeros(len(me.edges) * 2, int); me.edges.foreach_get('vertices', ev); ev = wid[ev.reshape(-1, 2)]; ev = np.unique(np.sort(ev[ev[:, 0] != ev[:, 1]], 1), axis=0)
  P = np.zeros((nw, 3)); np.add.at(P, wid, W); P /= np.bincount(wid, minlength=nw)[:, None]
  sel = (r < S.get('dome_r', 0.17) + 0.03) & (W[:, 2] > zcap - S.get('smooth_dz', 0.12)) & (((W[:, :2] - c) @ f2) > -S.get('nape', 0.06) - 0.03)
  sw = np.zeros(nw); np.maximum.at(sw, wid, sel.astype(float)); deg = np.bincount(ev.ravel(), minlength=nw).astype(float) + 1e-9
  for _ in range(S['smooth_iters']):
    sm = np.zeros((nw, 3)); np.add.at(sm, ev[:, 0], P[ev[:, 1]]); np.add.at(sm, ev[:, 1], P[ev[:, 0]])
    P = P + 0.6 * sw[:, None] * (sm / deg[:, None] - P)
  W = P[wid]
co2 = (W - M[:3, 3]) @ np.linalg.inv(M[:3, :3]).T; me.vertices.foreach_set('co', co2.ravel()); me.update()
print('EARS pressed', int(over.sum()))
# skull top height at the ear roots (post-press), for placement
kd = KDTree(len(W)); [kd.insert(Vector(p), i) for i, p in enumerate(W)]; kd.balance()
E = S['ear']
IMG = next(n.image for n in me.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE' and any(l.to_socket.name == 'Base Color' for l in n.outputs[0].links))
PW, PH = IMG.size; PX = np.array(IMG.pixels[:], np.float32).reshape(PH, PW, IMG.channels)
VUV = {}
for lp in me.loops: VUV.setdefault(lp.vertex_index, tuple(me.uv_layers.active.data[lp.index].uv))
def lin(cc): cc = np.array(cc, float) / 255; return tuple(np.where(cc <= 0.04045, cc / 12.92, ((cc + 0.055) / 1.055) ** 2.4)) + (1.0,)
def mat(name, rgb, rough=0.9):
  m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
  b.inputs['Base Color'].default_value = lin(rgb); b.inputs['Roughness'].default_value = rough
  b.inputs['Specular IOR Level'].default_value = 0.2; return m
def swatch():   # flattest coat-tone window of the body texture -> its own small image + material for the ears
  Lm = PX[..., :3].mean(2); k = 96; best = None
  for y in range(0, PH - k, 48):
    for x in range(0, PW - k, 48):
      win = Lm[y:y + k, x:x + k]; sc = abs(float(win.mean()) - E.get('swatch_luma', 0.16)) + 0.5 * float(win.std()) + (1.0 if (win < 0.01).mean() > 0.02 else 0)
      if best is None or sc < best[0]: best = (sc, x, y)
  _, x, y = best; crop = PX[y:y + k, x:x + k].copy()
  if E.get('flat_srgb'):   # one coat tone + fine grain (the best window still carried a pale band)
    tgt = np.array(E['flat_srgb'], np.float32) / 255;   # byte-image pixels are sRGB-encoded: no linearising (2.2 drew near-black ears)
    g = np.random.default_rng(3).normal(1, 0.08, (k, k, 1)).astype(np.float32)
    crop[..., :3] = tgt[None, None] * g
  from scipy.ndimage import uniform_filter   # streaky flake texels -> soft fur tone (an ear reads as one tone at range)
  for ch in range(3): crop[..., ch] = uniform_filter(crop[..., ch], E.get('swatch_blur', 9), mode='wrap') * (1.0 if E.get('flat_srgb') else E.get('swatch_gain', 0.85))
  im = bpy.data.images.new('ear_fur', k, k); im.pixels.foreach_set(crop.ravel()); im.pack()
  m = bpy.data.materials.new('ear_fur'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
  tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = im; nt.links.new(tx.outputs['Color'], b.inputs['Base Color'])
  b.inputs['Roughness'].default_value = 0.9; b.inputs['Specular IOR Level'].default_value = 0.2
  m.use_backface_culling = False   # thin shell: both sides drawn (glTF doubleSided)
  print('EAR swatch', x, y, round(float(Lm[y:y + k, x:x + k].mean()), 3)); return m
EARMAT = swatch()
m_out, m_in = mat('ear_outer', E.get('outer_srgb', [92, 84, 74])), mat('ear_inner', E.get('inner_srgb', [150, 136, 118]))
ears = []
for side in (-1, 1):
  root2 = c - f2 * E.get('back', 0.02) + l2 * side * E.get('sep', 0.065)
  rz = zcap - S.get('dome_k', 3.8) * float(np.linalg.norm(root2 - c)) ** 2 + E.get('z', -0.01)
  root = Vector((root2[0], root2[1], rz))
  h, w, d = E.get('h', 0.11), E.get('w', 0.075), E.get('d', 0.022)
  # local frame: x = lateral (outward), y = forward, z = up; shell = curved triangle, concave towards +y (front)
  bm = bmesh.new(); n = 7; rows = []
  for j in range(n + 1):   # rows from base (j=0) to tip (j=n)
    t = j / n; half = w / 2 * (1 - t) ** E.get('taper', 0.7); z = h * t; ring = []
    for i in range(5):
      u = i / 4 * 2 - 1; x = u * half; y = -d * (1 - u * u) * (1 - t)   # cupped: centre sits back
      ring.append(bm.verts.new((x, y, z)))
    rows.append(ring)
  back = [[bm.verts.new((v.co.x, v.co.y - 0.012 * (1 - j / n) - 0.003, v.co.z)) for v in ring] for j, ring in enumerate(rows)]
  for j in range(n):
    for i in range(4):
      f_ = bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i])); f_.material_index = 1
      g_ = bm.faces.new((back[j][i + 1], back[j][i], back[j + 1][i], back[j + 1][i + 1])); g_.material_index = 0
  for j in range(n):   # rims
    for ed in ((0, 0), (4, 4)):
      bm.faces.new((rows[j][ed[0]], rows[j + 1][ed[0]], back[j + 1][ed[1]], back[j][ed[1]])[::(1 if ed[0] == 0 else -1)]).material_index = 0
  bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.normal_update()
  em = bpy.data.meshes.new('ear'); bm.to_mesh(em); bm.free()
  ob = bpy.data.objects.new('ear', em); bpy.context.scene.collection.objects.link(ob)
  if E.get('coat_uv', True): em.materials.append(EARMAT)
  else: em.materials.append(m_out); em.materials.append(m_in)
  ang = math.atan2(f2[0], f2[1])   # yaw so local +y = head forward (plan)
  R = Matrix.Rotation(-ang, 4, 'Z') @ Matrix.Rotation(math.radians(E.get('tilt_back', 12)), 4, 'X') @ Matrix.Rotation(math.radians(-side * E.get('tilt_out', 14)), 4, 'Y')
  if side < 0: R = R @ Matrix.Scale(-1, 4, Vector((1, 0, 0)))
  ob.matrix_world = Matrix.Translation(root) @ R
  bpy.context.view_layer.update()
  if side < 0:   # mirrored: flip normals back
    bm = bmesh.new(); bm.from_mesh(em); bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(em); bm.free()
  # weights: nearest skull vertex's groups for every ear vertex (ear moves with the head)
  base_i = kd.find(root)[1]; src_v = me.vertices[base_i]
  for g in src_v.groups:   # same blend as the skull under the root (rigid 'head' only made the ears float off the skull in posed clips)
    vg = ob.vertex_groups.new(name=body.vertex_groups[g.group].name); vg.add(list(range(len(em.vertices))), g.weight, 'REPLACE')
  uvl = em.uv_layers.new(name=me.uv_layers.active.name)
  if E.get('coat_uv', True):   # textured with the head's own fur: each ear vertex takes the UV of the skull vertex under a shrunk copy of the ear
    for p_ in em.polygons: p_.material_index = 0; p_.use_smooth = True
    u0 = Vector((0.0, 0.0)); sc_ = 1.0 / max(h, w)   # own fur swatch image (EARMAT) spans the ear
    for lp in em.loops:
      lc = em.vertices[lp.vertex_index].co; uvl.data[lp.index].uv = (0.5 + lc.x * sc_, 0.05 + lc.z * sc_ * 0.9)
  else:
    for lp in em.loops: uvl.data[lp.index].uv = me.uv_layers.active.data[0].uv
  ears.append(ob)
  print('EAR', side, [round(x, 3) for x in root], 'groups', [(body.vertex_groups[g.group].name, round(g.weight, 2)) for g in src_v.groups])
if E.get('coat_uv', True) and EARMAT.name not in [x.name for x in me.materials]: me.materials.append(EARMAT)
for ob in ([] if E.get('coat_uv', True) else ears):
  for m_ in (m_out, m_in):
    if m_.name not in [x.name for x in me.materials]: me.materials.append(m_)
# join keeps material slots by name
bpy.ops.object.select_all(action='DESELECT')
for ob in ears: ob.select_set(True)
body.select_set(True); bpy.context.view_layer.objects.active = body; bpy.ops.object.join()
for ac in bpy.data.actions: ac.use_frame_range = True; ac.frame_start, ac.frame_end = ac.frame_range
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True, export_animations=True, export_animation_mode='ACTIONS', export_skins=True,
                          export_def_bones=True, export_force_sampling=True, export_frame_range=False)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa'))
try:
  import low_spec; print('low_spec', str(low_spec.fix(OUT))[:200])
except Exception as ex: print('low_spec failed', ex)
print('EARS_DONE')
