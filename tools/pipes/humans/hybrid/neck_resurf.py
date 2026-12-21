# The scan throat is shredded where hair hung over the neck at capture (grey hair texels, torn strips, holes showing
# the far side). Rebuild the front/side neck as one clean skin patch: the fitted under-body's neck faces, subdivided,
# projected onto the intact scan skin, with the scan's own skin texels baked onto it (holes inpainted). The scan is
# cut along a plane 1.2 cm under the jaw line (chin + both jaw angles), so the face and under-chin stay the raw scan.
#   blender -b -P neck_resurf.py -- IN.glb LM3D OUT.glb
#   env NR_DROP_CM .4 (plane under the jaw), NR_BACK_ZCUT_CM 3 (back skin above chin-3 cm goes), NR_OVER_CM .6 (patch reaches above the plane, hidden inside the scan),
#       NR_RES 1024, NR_HUE 14 (texels with r-b below this are hair, not skin), NR_REACH_CM 2.5, NR_BACK .03
import bpy, bmesh, sys, os, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; E = os.environ.get
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0]); sc = bpy.context.scene
so = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan'))
db = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('dress_body'))
assert so.matrix_world.is_identity and db.matrix_world.is_identity
L = json.load(open(A[1])); L = L['lm'] if isinstance(L, dict) else L
dz = Vector((0, 0, float(E('NR_DROP_CM', '.4')) / 100))  # .4 (was 1.2): the patch also covers the ragged low-poly jaw underside
# face landmarks were ray-cast from the front (all sit on the face surface), so they give the jaw's roll but not its
# depth: the plane goes through the chin, rises toward the ears by NR_TILT deg, and rolls with the jaw corners
import math
p0 = Vector(L[152]) - dz; ta = math.radians(float(E('NR_TILT', '32')))
roll = (L[288][2] - L[58][2]) / (L[288][0] - L[58][0])
pn = Vector((-roll * math.cos(ta), -math.sin(ta), math.cos(ta))).normalized()
H = lambda p: (p - p0).dot(pn)  # height above the cut plane
OVER = float(E('NR_OVER_CM', '1.5')) / 100
skinmat = {i for i, m in enumerate(so.data.materials) if m and m.name.startswith('skin')}
img = next(n.image for n in so.data.materials[min(skinmat)].node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and 'rough' not in n.image.name)
T = np.array(img.pixels[:], dtype=np.float32).reshape(img.size[1], img.size[0], 4)[::-1, :, :3]; TH, TW = T.shape[:2]
HUE = float(E('NR_HUE', '14')) / 255
uvl = so.data.uv_layers.active.data
def texel(p, ul=None):
  ul = ul or uvl
  u = sum((ul[li].uv for li in p.loop_indices), Vector((0, 0))) / p.loop_total
  return T[min(TH - 1, max(0, int((1 - u[1]) * TH))), min(TW - 1, max(0, int(u[0] * TW)))]
# neck axis from scan skin just under the plane
mid = [v.co for v in so.data.vertices if -.04 < H(v.co) < -.015 and abs(v.co.x - L[152][0]) < .09]
ax = Vector(((min(p.x for p in mid) + max(p.x for p in mid)) / 2, (min(p.y for p in mid) + max(p.y for p in mid)) / 2))
BACK = ax.y + float(E('NR_BACK', '.06'))
def front(p): return p.y < BACK and (Vector((p.x, p.y)) - ax).length < .16 and p.z > 1.15
# 1) source = intact scan skin only (no hair shell/locks/band, no grey hair texels, no inward-facing shards)
src = so.copy(); src.data = so.data.copy(); sc.collection.objects.link(src); src.name = 'nr_src'
for m in src.modifiers[:]: src.modifiers.remove(m)
bm = bmesh.new(); bm.from_mesh(src.data); bm.faces.ensure_lookup_table(); dead = []
for f, p in zip(bm.faces, src.data.polygons):
  c = p.center
  if p.material_index not in skinmat: dead.append(f); continue
  t = texel(p)
  if t[0] - t[2] < HUE or t.sum() < .12: dead.append(f); continue
  out = Vector((c.x - ax.x, c.y - ax.y, 0))
  if front(c) and H(c) < 0 and out.length > 1e-6 and p.normal.dot(out.normalized()) < -.2: dead.append(f)
bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(src.data); bm.free()
nref = np.array([texel(p, src.data.uv_layers.active.data) for p in src.data.polygons if .01 < H(p.center) < .04 and front(p.center)]) * float(E('NR_TONE', '1.02'))  # jaw-side skin, not the under-chin shadow
# real skin grain for the invented texels: a window of her own jaw-side skin from the scan texture (most skin-like one)
sul = src.data.uv_layers.active.data; best = (-1, None); WN = int(E('NR_GRAIN_PX', '192'))
for p in src.data.polygons:
  if not (.01 < H(p.center) < .05 and front(p.center)) or p.index % 7: continue
  u = sum((sul[li].uv for li in p.loop_indices), Vector((0, 0))) / p.loop_total
  y0 = int((1 - u[1]) * TH) - WN // 2; x0 = int(u[0] * TW) - WN // 2
  if y0 < 0 or x0 < 0 or y0 + WN > TH or x0 + WN > TW: continue
  c = T[y0:y0 + WN, x0:x0 + WN]; fr = ((c[..., 0] - c[..., 2]) > HUE).mean() * (c.sum(-1) > .3).mean()
  if fr > best[0]: best = (fr, c.copy())
GRAIN = best[1]; print('NR_GRAIN skin_frac %.2f' % best[0])
print('NR_SRC faces', len(src.data.polygons), 'dropped', len(dead))
bvh = BVHTree.FromObject(src, bpy.context.evaluated_depsgraph_get())
# 2) patch = under-body neck faces below plane+OVER in front, split into their own object
pa = db.copy(); pa.data = db.data.copy(); sc.collection.objects.link(pa); pa.name = 'neck_skin'; pa.data.name = 'neck_skin'
def inpatch(c): return front(c) and H(c) < OVER and H(c) > -.10
def inhead(c): return (front(c) and H(c) >= OVER) or (H(c) > float(E('NR_INHEAD_H', '-.005')) and c.y < BACK + .04 and (Vector((c.x, c.y)) - ax).length < .16 and c.z > 1.15 and not inpatch(c))  # under-body seen between scan and patch at the jaw angle  # under-body/back-skin pieces inside the jaw: seen through scan gaps
for ob, keep in ((pa, True), (db, False)):
  bm = bmesh.new(); bm.from_mesh(ob.data)
  bmesh.ops.delete(bm, geom=[f for f in bm.faces if (inpatch(f.calc_center_median()) != keep) or (not keep and inhead(f.calc_center_median()))], context='FACES')
  bm.to_mesh(ob.data); bm.free()
bk = next((o for o in bpy.data.objects if o.type == 'MESH' and o.name == 'ama_back'), None)
if bk:
  bm = bmesh.new(); bm.from_mesh(bk.data); dd = [f for f in bm.faces if (front(bk.matrix_world @ f.calc_center_median()) and H(bk.matrix_world @ f.calc_center_median()) > -.02) or inhead(bk.matrix_world @ f.calc_center_median()) or (bk.matrix_world @ f.calc_center_median()).z > L[152][2] - float(E('NR_BACK_ZCUT_CM', '3')) / 100]  # back skin above the chin line only ever shows as specks through the neck  # also at the jaw angle (red slivers under the ear)
  bmesh.ops.delete(bm, geom=dd, context='FACES'); bm.to_mesh(bk.data); bm.free(); print('NR_BACK_CUT', len(dd))
bm = bmesh.new(); bm.from_mesh(pa.data)
for _ in range(int(E('NR_SUB', '1'))):
  bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.verts.ensure_lookup_table(); bm.normal_update()
REACH = float(E('NR_REACH_CM', '2.5')) / 100
dn = [bvh.find_nearest(v.co)[3] or 9 for v in bm.verts]; print('NR_NEAREST pct', np.round(np.percentile(dn, [5, 25, 50, 75, 95]), 4))
disp = np.zeros((len(bm.verts), 3)); hit = np.zeros(len(bm.verts), bool)
for i, v in enumerate(bm.verts):
  best = None
  for d in (v.normal, -v.normal):
    loc, nrm, idx, dist = bvh.ray_cast(v.co, d, REACH)
    if loc is not None and (best is None or dist < best[1]): best = (loc, dist)
  if best: disp[i] = best[0] - v.co; hit[i] = True
nb = [[e.other_vert(v).index for e in v.link_edges] for v in bm.verts]
for it in range(60):  # carry displacement into the holes (harmonic fill), keep hits fixed
  nd = disp.copy()
  for i in np.where(~hit)[0]:
    if nb[i]: nd[i] = disp[nb[i]].mean(0)
  disp = nd
# project only near the jaw join (meets the scan there), fading to the fitted body lower down; cap the move
for i, v in enumerate(bm.verts):
  d = Vector(disp[i]); w = min(1, max(0, (H(v.co) + .045) / .03))
  if d.length > .02: d = d * (.02 / d.length)
  v.co += d * w
bm.normal_update()
pv = [v for v in bm.verts if H(v.co) < -.004]
for _ in range(int(E('NR_GSMOOTH', '6'))):
  bmesh.ops.smooth_laplacian_vert(bm, verts=pv, lambda_factor=.3, lambda_border=0, use_x=True, use_y=True, use_z=True, preserve_volume=True)
bm.normal_update()
for v in bm.verts:  # the strip above the plane tucks just under the scan skin: hides the join, no z-fighting
  if H(v.co) > -.002: v.co -= v.normal * .0006
for f in bm.faces: f.smooth = True
bm.to_mesh(pa.data); bm.free()
print('NR_PATCH verts', len(pa.data.vertices), 'hit', int(hit.sum()))
# 3) cut the scan skin below the plane in front (the patch replaces it)
bm = bmesh.new(); bm.from_mesh(so.data)
if E('NR_BISECT', '1') == '1':  # clip the scan skin exactly on the plane: a face-centre cut left a sawtooth jaw silhouette
  zone = [f for f in bm.faces if f.material_index in skinmat and front(f.calc_center_median()) and abs(H(f.calc_center_median())) < .03]
  gz = list({e for f in zone for e in f.edges}) + zone + list({v for f in zone for v in f.verts})
  bmesh.ops.bisect_plane(bm, geom=gz, dist=1e-5, plane_co=p0, plane_no=pn, clear_inner=False, clear_outer=False)
cut = [f for f in bm.faces if f.material_index in skinmat and front(f.calc_center_median()) and H(f.calc_center_median()) < 0]
# behind the neck the scan 'skin' below the chin is hair hanging on the back at capture (black texels): in the arms-down
# pose it lies over the tunic as a flat black sheet. Drop dark scan faces behind the neck axis below the chin.
if E('NR_BACKHAIR', '1') == '1':
  sul_ = bm.loops.layers.uv.active; nb_ = 0
  for f in bm.faces:
    if f.material_index not in skinmat or f in cut: continue
    c = f.calc_center_median()
    if c.z < L[152][2] + float(E('NR_BH_UP_CM', '0')) / 100 and c.y > ax.y - .01 and c.z > 1.0:
      u = sum((l[sul_].uv for l in f.loops), Vector((0, 0))) / len(f.loops)
      t = T[min(TH - 1, max(0, int((1 - u[1]) * TH))), min(TW - 1, max(0, int(u[0] * TW)))]
      if t.sum() < float(E('NR_BH_DARK', '.33')) or t[0] - t[2] < HUE: cut.append(f); nb_ += 1
  SHG = {g.index for g in so.vertex_groups if g.name.startswith(('clavicle_', 'upperarm_', 'lowerarm_'))}
  for f in bm.faces:  # old navy tee texels left on scan faces at the shoulders: blue slivers on the tunic
    if f.material_index not in skinmat or f in cut: continue
    c = f.calc_center_median()
    dl_ = bm.verts.layers.deform.active
    sh = np.mean([sum(x for k, x in v[dl_].items() if k in SHG) for v in f.verts]) if dl_ else 0
    if c.z < L[152][2] - .02 or sh > .2:  # sh: faces carried by the shoulder/arm swing onto the tunic with arms down
      u = sum((l[sul_].uv for l in f.loops), Vector((0, 0))) / len(f.loops)
      t = T[min(TH - 1, max(0, int((1 - u[1]) * TH))), min(TW - 1, max(0, int(u[0] * TW)))]
      if t[2] > t[0] + .02: cut.append(f); nb_ += 1
  print('NR_BACKHAIR cut', nb_)
bmesh.ops.delete(bm, geom=cut, context='FACES')
# the scan's ragged cut edge stood proud of the patch (stepped ledge + jagged silhouette under the jaw): sink the scan
# just above the plane toward the neck axis (radial, so the unwelded duplicate verts move together), fading over NR_EDGE_CM
ET = float(E('NR_EDGE_TUCK_MM', '2.5')) / 1000; EC = float(E('NR_EDGE_CM', '1.2')) / 100; nt_ = 0
if ET > 0:
  sk = {v for f in bm.faces if f.material_index in skinmat for v in f.verts}
  for v in sk:
    h = H(v.co)
    if 0 <= h < EC and front(v.co):
      r = Vector((v.co.x - ax.x, v.co.y - ax.y, 0))
      if r.length > 1e-6: v.co -= r.normalized() * ET * (1 - h / EC); nt_ += 1
bm.to_mesh(so.data); bm.free(); print('NR_SCAN_CUT', len(cut), 'edge_tuck', nt_)
# 4) bake the scan skin colour onto the patch
for o in bpy.context.view_layer.objects: o.select_set(False)
bpy.context.view_layer.objects.active = pa; pa.select_set(True)
while pa.data.uv_layers: pa.data.uv_layers.remove(pa.data.uv_layers[0])
pa.data.uv_layers.new(name='UVMap'); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=1.2, island_margin=.01); bpy.ops.object.mode_set(mode='OBJECT')
RES = int(E('NR_RES', '1024'))
bi = bpy.data.images.new('neck_skin_col', RES, RES)
mat = bpy.data.materials.new('neck_skin'); mat.use_nodes = True; nt = mat.node_tree
bsdf = nt.nodes['Principled BSDF']; tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = bi
nt.links.new(tn.outputs['Color'], bsdf.inputs['Base Color']); nt.nodes.active = tn
bsdf.inputs['Roughness'].default_value = float(E('NR_ROUGH', '.6')); bsdf.inputs['Specular IOR Level'].default_value = .2
pa.data.materials.clear(); pa.data.materials.append(mat)
src.select_set(True); pa.select_set(True); bpy.context.view_layer.objects.active = pa
sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.device = 'CPU'
sc.render.bake.use_selected_to_active = True; sc.render.bake.cage_extrusion = REACH; sc.render.bake.max_ray_distance = REACH * 2
sc.render.bake.use_pass_direct = False; sc.render.bake.use_pass_indirect = False; sc.render.bake.use_pass_color = True
sc.render.bake.margin = int(E('NR_MARGIN', '16'))
for o in (so, db): o.hide_render = True
bpy.ops.object.bake(type='DIFFUSE')
P = np.array(bi.pixels[:], dtype=np.float32).reshape(RES, RES, 4)
np.save('/tmp/nh/bake_raw.npy', P)
miss = P[..., :3].sum(-1) <= 1e-6
import cv2
rgb8 = (np.clip(P[..., :3], 0, 1) * 255).astype(np.uint8)  # byte image pixels are stored as sRGB
ref = np.median(nref, 0) * 255; got = np.median(rgb8[~miss].reshape(-1, 3).astype(np.float32), 0)
gain = ref / np.maximum(got, 1); print('NR_GAIN', np.round(gain, 3), 'ref', np.round(ref))
rgb8 = np.clip(rgb8.astype(np.float32) * gain, 0, 255).astype(np.uint8)
fill = cv2.inpaint(rgb8, miss.astype(np.uint8) * 255, 9, cv2.INPAINT_TELEA)
# fine skin grain where texels were invented (pore-scale noise, scan-like), then back to linear
rng = np.random.default_rng(7); nz = cv2.GaussianBlur(rng.normal(0, 1, (RES, RES)).astype(np.float32), (0, 0), 1.2)
if float(E('NR_BLUR', '10')) > 0:  # the few baked hits are scan fragments of uneven tone: keep only their low-frequency tone
  fill = cv2.GaussianBlur(fill, (0, 0), float(E('NR_BLUR', '10'))); miss = np.ones_like(miss)  # grain everywhere then
if GRAIN is not None:  # multiplicative high-pass of real skin, mirror-tiled (pores, fine tone), on invented texels only
  g = cv2.cvtColor((GRAIN * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32) + 1
  hp = g / cv2.GaussianBlur(g, (0, 0), 6); hp = np.clip(hp, .7, 1.3)
  tile = np.block([[hp, hp[:, ::-1]], [hp[::-1], hp[::-1, ::-1]]]); reps = RES // tile.shape[0] + 1
  hpf = np.tile(tile, (reps, reps))[:RES, :RES]; k = float(E('NR_GRAIN', '1'))
  mult = 1 + (hpf - 1) * k * miss
else:
  mult = 1 + .05 * nz * miss
fl = fill.astype(np.float32) * mult[..., None]
lin = np.clip(fl, 0, 255) / 255
P[..., :3] = lin; P[..., 3] = 1; bi.pixels[:] = P.ravel(); bi.pack()
print('NR_BAKE miss %.3f' % miss.mean())
for o in (so, db): o.hide_render = False
bpy.data.objects.remove(src)
for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('Icosphere')]: bpy.data.objects.remove(o, do_unlink=True)  # importer bone shapes: floating orange specks in renders
bpy.ops.export_scene.gltf(filepath=A[2], export_format='GLB', export_yup=True, export_apply=False)
print('NR_DONE', A[2])
