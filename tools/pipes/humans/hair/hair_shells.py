# Soft hair volume for phones (20 Dec, launch lead: card outline = saw-tooth paper, flat black). Fur-style SHELLS over the
# figure's baked hair shell: N offset layers of the decimated shell, each alpha-tested against one tiling "coil" texture
# rendered top-down from real strands (fibres/core.ringlets), the cutoff rising outward so the outer layers are sparse
# fuzz -> soft volumetric outline + coil texture; the ringlet cards stay on top for the hanging spirals.
#   blender -b -P hair_shells.py -- FIG.blend (coil_fibres OUT, shell faces = material hair_shell) OUT_DIR
#        [--layers 4] [--tris 2000] [--step 0.004] [--tile 0.035] [--style coils --colour black] [--name hair_shells]
import bpy, sys, os, json
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; FIGB, OUTD = A[:2]
def opt(k, d): return A[A.index(k) + 1] if k in A else d
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', 'fibres'))
from core import ringlets, to_curves, hair_material
os.makedirs(OUTD, exist_ok=True); rep = {}; NAME = opt('--name', 'hair_shells')
J = json.load(open(os.path.join(HERE, 'hair_styles.json'))); P = J[opt('--style', 'coils')]; CC = J['colours'][opt('--colour', 'black')]
# ---- 1. tiling coil texture (numpy, no render): each curl = a short projected helix (loops seen side-on, how a coil reads on
# a head) drawn as several thin strands, colour from melanin + a sheen on strands crossing the light; alpha = per-curl HEIGHT
# (fur-shell trick: layer k keeps curls taller than its cutoff -> dense inner layers, sparse fuzzy outer tufts).
TL = float(opt('--tile', '0.045')); TX = int(opt('--tex', '512')); SS = 2; NN = TX * SS
from PIL import Image, ImageDraw
from scipy import ndimage
rng = np.random.default_rng(4); M = int(opt('--curls', '150'))
sig = np.array([0.419, 0.697, 1.37]); base = 0.5 * np.exp(-sig * CC['mel'] * 9.0) + 0.018
if CC.get('grey', 0): base = base * (1 - CC['grey']) + 0.55 * CC['grey']
col = np.zeros((NN, NN, 3), np.float32); alp = np.zeros((NN, NN), np.float32); cnt = np.zeros((NN, NN), np.float32)
cr = max(P['coil_r'], 0.0015) / TL * NN; per = max(P['period'], 0.006) / TL * NN; L = min(P['len'], 0.03) / TL * NN * 0.6
ld = np.array([0.6, -0.8])
for i in range(M):
  c0 = rng.uniform(0, NN, 2); th = rng.normal(np.pi / 2, 0.5); t = np.array([np.cos(th), np.sin(th)]); n = np.array([-t[1], t[0]])
  h = rng.uniform(0.3, 1.0); ph = rng.uniform(0, 2 * np.pi); Li = L * rng.uniform(0.6, 1.2)
  im = Image.new('L', (NN, NN)); dr = ImageDraw.Draw(im); sh_ = Image.new('L', (NN, NN)); ds = ImageDraw.Draw(sh_)
  for j in range(5):
    o = rng.normal(0, cr * 0.12, 2); s_ = np.linspace(0, Li, 90); w_ = 2 * np.pi * s_ / per + ph
    q = c0 + o + np.outer(s_, t) + np.outer(cr * np.cos(w_), n) + np.outer(cr * 0.35 * np.sin(w_), t)
    q += np.cumsum(rng.normal(0, 0.06, q.shape), 0)
    dq = np.gradient(q, axis=0); dq /= np.linalg.norm(dq, axis=1, keepdims=True) + 1e-9; sheen = (1 - np.abs(dq @ ld)) ** 4
    for dx in (-NN, 0, NN):
      for dy in (-NN, 0, NN):
        pts = [tuple(p_) for p_ in q + [dx, dy]]
        dr.line(pts, fill=255, width=SS)
        for k_ in range(len(pts) - 1): ds.line(pts[k_:k_ + 2], fill=int(255 * sheen[k_]), width=SS)
  m_ = np.asarray(im, np.float32) / 255; sv = np.asarray(sh_, np.float32) / 255
  v = rng.uniform(0.75, 1.25); sc_ = ((base * v)[None, None, :]  + 0.05 * sv[..., None]) * m_[..., None]
  col += sc_; cnt += m_; alp = np.maximum(alp, h * m_)
col = col / np.maximum(cnt, 1e-6)[..., None]
cov = cnt > 0; _, (iy, ix) = ndimage.distance_transform_edt(~cov, return_indices=True); col = col[iy, ix]
col = col.reshape(TX, SS, TX, SS, 3).mean((1, 3)); alp = alp.reshape(TX, SS, TX, SS).mean((1, 3))
alp = np.clip(ndimage.gaussian_filter(alp, 0.5, mode='wrap') * 1.3, 0, 1)
srgb = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.power(np.clip(col, 0, 1), 1 / 2.4) - 0.055)
TEXP = os.path.join(OUTD, NAME + '_tile.png')
Image.fromarray(np.dstack([np.clip(srgb, 0, 1) * 255, alp * 255]).astype(np.uint8), 'RGBA').save(TEXP)
rep['tile_cover'] = round(float((alp > 0.15).mean()), 3); rep['outer_cover'] = round(float((alp > 0.85).mean()), 3)
# ---- 2. shells from the figure's hair_shell faces
bpy.ops.wm.open_mainfile(filepath=FIGB)
so = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan')); arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
mats = [m_.name for m_ in so.data.materials]; hs = mats.index('hair_shell')
sh = so.copy(); sh.data = so.data.copy(); bpy.context.scene.collection.objects.link(sh); sh.name = NAME
import bmesh
bm = bmesh.new(); bm.from_mesh(sh.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != hs], context='FACES')
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005); bm.to_mesh(sh.data); bm.free()
for o in list(bpy.context.selected_objects): o.select_set(False)
bpy.context.view_layer.objects.active = sh; sh.select_set(True)
dm = sh.modifiers.new('dec', 'DECIMATE'); dm.ratio = min(1.0, float(opt('--tris', '2000')) / max(1, len(sh.data.polygons))); bpy.ops.object.modifier_apply(modifier='dec')
sm_ = sh.modifiers.new('sm', 'SMOOTH'); sm_.factor = 0.5; sm_.iterations = 4; bpy.ops.object.modifier_apply(modifier='sm')
me = sh.data; rep['tris_per_layer'] = sum(len(p_.vertices) - 2 for p_ in me.polygons)
V = np.array([sh.matrix_world @ v.co for v in me.vertices]); cen = V.mean(0); me.calc_normals_split() if hasattr(me, 'calc_normals_split') else None
Nv = np.array([v.normal for v in me.vertices]) @ np.array(sh.matrix_world)[:3, :3].T; Nv /= np.maximum(np.linalg.norm(Nv, axis=1, keepdims=True), 1e-9)
out_ = V - cen; Nv = np.where(((Nv * out_).sum(1) < 0)[:, None], -Nv, Nv)
# cylindrical UVs about the head axis, one tile = TL metres
ang = np.arctan2(V[:, 1] - cen[1], V[:, 0] - cen[0]); rr = np.linalg.norm(V[:, :2] - cen[:2], axis=1).mean()
U = ang * rr / TL; Vv = V[:, 2] / TL
LAY = int(opt('--layers', '4')); STEP = float(opt('--step', '0.004')); BASE = float(opt('--base', '0.004'))
layers = []
for k in range(LAY):
  ob = sh.copy(); ob.data = me.copy(); bpy.context.scene.collection.objects.link(ob); ob.name = '%s_%d' % (NAME, k)
  off = BASE + STEP * k; Mi = np.linalg.inv(np.array(ob.matrix_world)[:3, :3])
  co = (V + Nv * off - np.array(ob.matrix_world)[:3, 3]) @ Mi.T; ob.data.vertices.foreach_set('co', co.ravel().astype(np.float32))
  uvl = ob.data.uv_layers.active or ob.data.uv_layers.new(); lv = np.array([l_.vertex_index for l_ in ob.data.loops])
  ul_ = np.c_[U[lv] + 0.37 * k, Vv[lv] + 0.61 * k]   # each layer samples another part of the tile (no stacked identical loops)
  # seam: faces crossing the atan2 wrap get their u unwrapped per face
  for p_ in ob.data.polygons:
    li = list(p_.loop_indices); u_ = ul_[li, 0]
    if u_.max() - u_.min() > 0.5 * np.pi * rr / TL: ul_[li, 0] = np.where(u_ < u_.mean(), u_ + 2 * np.pi * rr / TL, u_)
  uvl.data.foreach_set('uv', ul_.ravel())
  mt = bpy.data.materials.new('%s_mat_%d' % (NAME, k)); mt.use_nodes = True; nt = mt.node_tree; bs = nt.nodes['Principled BSDF']
  tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(TEXP)
  mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1.0
  tone = float(opt('--tone', '1.0')) * (0.75 + 0.25 * k / max(1, LAY - 1)); mul.inputs[7].default_value = (tone, tone, tone, 1)   # inner layers darker (self-shadow)
  nt.links.new(tx.outputs['Color'], mul.inputs[6]); nt.links.new(mul.outputs[2], bs.inputs['Base Color'])
  gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.15 + 0.7 * k / max(1, LAY - 1)
  nt.links.new(tx.outputs['Alpha'], gt.inputs[0]); nt.links.new(gt.outputs[0], bs.inputs['Alpha'])
  bs.inputs['Roughness'].default_value = 0.8; bs.inputs['Specular IOR Level'].default_value = 0.0; mt.use_backface_culling = False
  ob.data.materials.clear(); ob.data.materials.append(mt)
  if ob.data.color_attributes: [ob.data.color_attributes.remove(c_) for c_ in list(ob.data.color_attributes)]
  ca = ob.data.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', np.tile([1, 1, 1, 0.35 + 0.15 * k], len(ob.data.vertices)).astype(np.float32))   # a = small sway
  layers.append(ob)
bpy.data.objects.remove(sh, do_unlink=True)
for o in [o for o in bpy.data.objects if o not in layers and o != arm]: bpy.data.objects.remove(o, do_unlink=True)
GLB = os.path.join(OUTD, opt('--glb', NAME + '.glb'))
bpy.ops.export_scene.gltf(filepath=GLB, export_format='GLB', export_yup=True, export_vertex_color='ACTIVE')
rep['layers'] = LAY; rep['tris'] = rep['tris_per_layer'] * LAY; rep['glb_kb'] = os.path.getsize(GLB) >> 10; print('HAIR_SHELLS', json.dumps(rep))
