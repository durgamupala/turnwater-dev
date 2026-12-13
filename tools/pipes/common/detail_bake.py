# Fine surface detail baked into glTF textures (13 Dec, clothing thread: a real body scan in jeans scores -0.15 in our
# field shot, the same scan painted one flat colour -4.8, ours -8.3: fine fabric detail is worth ~5 points, and mesh
# points ~1 cm apart can't carry it). For each matching material: a Poly Haven scan (fabric, leather, ...) is laid
# on at REAL scale (Poly Haven tile size in mm vs the mesh's world size per UV unit), its colour used as a luma
# MODULATION of the material's own colour (the garment keeps its colour; only weave/crease/pore detail is added),
# plus its normal map and a short-range cavity/occlusion term, then everything is BAKED (shader-only detail is dropped
# by the glTF exporter: hand axe 13 Dec). Bakes go to a fresh non-overlapping UV map 'detail'.
#   blender -b -P detail_bake.py -- IN.glb OUT.glb 'REGEX=SCAN[:strength[:normal]]' ['REGEX=SCAN...' ...]
#   e.g. 'denim|jeans=denim_fabric_05:0.8:0.6' 'leather|shoe=brown_leather:0.6'      (regex on material names, case-blind)
# env: DB_RES (2048), DB_SCAN_RES (2k), DB_CAVITY (0.6, 0 = off), DB_CAVITY_M (0.01 m), SCAN_CACHE dir, DB_SAMPLES (8)
# 13 Dec first test (wear jeans, posed with body): baked 1 cm cavity on layered cloth went blotchy (AO hits the body
# under the cloth) and a 2k bake of a fine-weave scan moires; no realness gain there. Use DB_CAVITY 0 on garments worn
# over a body; prefer it for single solid soft goods (cushions, bags, upholstery).
import bpy, sys, os, re, json, math, urllib.request, bmesh
a = sys.argv[sys.argv.index('--') + 1:]; IN, OUT, RULES = a[0], a[1], a[2:]
RES = int(os.environ.get('DB_RES', 2048)); SRES = os.environ.get('DB_SCAN_RES', '2k'); CAV = float(os.environ.get('DB_CAVITY', 0.6)); CAVM = float(os.environ.get('DB_CAVITY_M', 0.01))
CACHE = os.environ.get('SCAN_CACHE', '/workspace/scan_cache' if os.path.isdir('/workspace') else '/tmp/scan_cache'); os.makedirs(CACHE, exist_ok=True)
UA = {'User-Agent': 'turnwater-pipeline (https://turnwater.app)'}
def J(u): return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read())
def scan(sid):
  """diffuse / gl normal / rough of a Poly Haven texture + its real tile size (m)"""
  meta = os.path.join(CACHE, sid + '_meta.json')
  if not os.path.exists(meta): json.dump({'info': J('https://api.polyhaven.com/info/' + sid), 'files': J('https://api.polyhaven.com/files/' + sid)}, open(meta, 'w'))
  m = json.load(open(meta)); out = {'tile_m': [d / 1000.0 for d in m['info'].get('dimensions', [1000, 1000])]}
  for k, names in (('diff', ('Diffuse', 'diff')), ('nor', ('nor_gl',)), ('rough', ('Rough', 'rough'))):
    for nm in names:
      f = m['files'].get(nm, {}).get(SRES, {})
      f = f.get('jpg') or f.get('png')
      if f:
        p = os.path.join(CACHE, '%s_%s_%s.%s' % (sid, k, SRES, f['url'].rsplit('.', 1)[1]))
        if not os.path.exists(p): open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(f['url'], headers=UA), timeout=300).read())
        out[k] = p; break
  return out
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=IN)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(os.environ.get('DB_SAMPLES', 8))
try:
  import importlib.util as _iu; _p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'qa', 'cycles_gpu.py')
  if os.path.exists(_p): _s = _iu.spec_from_file_location('cg', _p); _m = _iu.module_from_spec(_s); _s.loader.exec_module(_m)
except Exception as e: print('DETAIL_GPU_SKIP', repr(e)[:80])
rules = []
for r in RULES:
  rx, spec = r.rsplit('=', 1); f = spec.split(':'); rules.append((re.compile(rx, re.I), f[0], float(f[1]) if len(f) > 1 else 0.7, float(f[2]) if len(f) > 2 else 0.6))
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
lod0 = [o for o in meshes if not re.search(r'LOD[12]', o.name)] or meshes
done = {}
for mat in list(bpy.data.materials):
  if not mat.use_nodes: continue
  rule = next((r for r in rules if r[0].search(mat.name)), None)
  if not rule: continue
  _, sid, kst, nst = rule
  users = [o for o in lod0 if any(s.material == mat for s in o.material_slots)]
  if not users: continue
  S = scan(sid)
  nt = mat.node_tree; N = nt.nodes; L = nt.links
  bsdf = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
  # fresh non-overlapping UVs for the bake, ONE projection over every object using the material (two meshes projected
  # separately both filled 0-1 and overlapped in the bake: jeans + sewn seams); world size per UV unit sets the scan scale
  need = [o for o in users if 'detail' not in o.data.uv_layers]
  if need:
    olds = {o.name: o.data.uv_layers.active.name if o.data.uv_layers.active else None for o in need}
    for o in need: uv = o.data.uv_layers.new(name='detail'); o.data.uv_layers.active = uv
    bpy.ops.object.select_all(action='DESELECT')
    for o in need: o.select_set(True)
    bpy.context.view_layer.objects.active = need[0]
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0, area_weight=1.0, scale_to_bounds=True)
    try: bpy.ops.uv.pack_islands(rotate=True, margin=float(os.environ.get('DB_MARGIN', 0.002)))   # smart_project alone left the posed jeans at 1 % of the texture
    except Exception as e: print('DETAIL_PACK_SKIP', repr(e)[:80])
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in need:
      if olds[o.name]: o.data.uv_layers.active = o.data.uv_layers[olds[o.name]]
  bm = bmesh.new(); A3 = AU = 0.0
  for o in users:
    bm.clear(); bm.from_mesh(o.data); bm.transform(o.matrix_world); ul = bm.loops.layers.uv['detail']; mi = [i for i, s in enumerate(o.material_slots) if s.material == mat]
    for f in bm.faces:
      if f.material_index not in mi: continue
      A3 += f.calc_area(); uvs = [l[ul].uv for l in f.loops]
      AU += abs(sum(uvs[i].x * uvs[(i + 1) % len(uvs)].y - uvs[(i + 1) % len(uvs)].x * uvs[i].y for i in range(len(uvs)))) / 2
  bm.free(); print('DETAIL_AREA', mat.name, round(A3, 4), 'm2', round(AU, 4), 'uv2', flush=True); m_per_uv = math.sqrt(A3 / max(AU, 1e-9)); reps = (m_per_uv / S['tile_m'][0], m_per_uv / S['tile_m'][1])
  # shader: own colour x (scan luma / its mean)^k x cavity; normal = scan normal at strength nst (own normal map kept if any and no scan normal)
  uvn = N.new('ShaderNodeUVMap'); uvn.uv_map = 'detail'; mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (reps[0], reps[1], 1); L.new(uvn.outputs['UV'], mp.inputs['Vector'])
  def img(p, cs):
    t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p, check_existing=True); t.image.colorspace_settings.name = cs; L.new(mp.outputs['Vector'], t.inputs['Vector']); return t
  td = img(S['diff'], 'sRGB')
  import numpy as np
  px = np.array(td.image.pixels[:], np.float32).reshape(-1, 4)[::97, :3]; mu = float((px @ np.array([0.2126, 0.7152, 0.0722], np.float32)).mean())
  bw = N.new('ShaderNodeRGBToBW'); L.new(td.outputs['Color'], bw.inputs['Color'])
  dv = N.new('ShaderNodeMath'); dv.operation = 'DIVIDE'; dv.inputs[1].default_value = max(mu, 0.02); L.new(bw.outputs['Val'], dv.inputs[0])
  pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = kst; L.new(dv.outputs[0], pw.inputs[0])
  mod = pw.outputs[0]
  if CAV > 0:
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = CAVM; ao.samples = 16
    cm = N.new('ShaderNodeMath'); cm.operation = 'MULTIPLY_ADD'; cm.inputs[1].default_value = CAV; cm.inputs[2].default_value = 1 - CAV; L.new(ao.outputs['AO'], cm.inputs[0])
    m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; L.new(mod, m2.inputs[0]); L.new(cm.outputs[0], m2.inputs[1]); mod = m2.outputs[0]
  bc = bsdf.inputs['Base Color']; src = bc.links[0].from_socket if bc.links else None; base_val = tuple(bc.default_value)
  if src is not None and src.node.type == 'TEX_IMAGE' and not src.node.inputs['Vector'].links:   # own texture keeps its own UVs
    u0 = N.new('ShaderNodeUVMap'); u0.uv_map = users[0].data.uv_layers[0].name; L.new(u0.outputs['UV'], src.node.inputs['Vector'])
  mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
  A_ = [x for x in mx.inputs if x.name == 'A' and x.type == 'RGBA'][0]; B_ = [x for x in mx.inputs if x.name == 'B' and x.type == 'RGBA'][0]; R_ = [x for x in mx.outputs if x.type == 'RGBA'][0]
  if src is not None: L.new(src, A_)
  else: A_.default_value = base_val
  L.new(mod, B_); L.new(R_, bc)
  # normal: scan normal (own normal map, if present, is replaced only when the scan has one)
  if S.get('nor') and nst > 0:
    tn = img(S['nor'], 'Non-Color'); nm = N.new('ShaderNodeNormalMap'); nm.uv_map = 'detail'; nm.inputs['Strength'].default_value = nst
    L.new(tn.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
  # bake targets
  outs = {}
  for kind, cs in (('albedo', 'sRGB'), ('normal', 'Non-Color')):
    im = bpy.data.images.new('%s_%s' % (mat.name, kind), RES, RES); im.colorspace_settings.name = cs
    t = N.new('ShaderNodeTexImage'); t.image = im; u_ = N.new('ShaderNodeUVMap'); u_.uv_map = 'detail'; L.new(u_.outputs['UV'], t.inputs['Vector']); outs[kind] = t
  bpy.ops.object.select_all(action='DESELECT')
  for o in users: o.select_set(True)
  bpy.context.view_layer.objects.active = users[0]
  # a bake writes into the ACTIVE image node of EVERY material on the selected objects (household lesson): give the
  # other materials a throwaway target
  dummy = bpy.data.images.new('db_dummy', 8, 8)
  for o in users:
    for s in o.material_slots:
      if s.material and s.material != mat and s.material.use_nodes:
        dn = s.material.node_tree.nodes.new('ShaderNodeTexImage'); dn.image = dummy; s.material.node_tree.nodes.active = dn
  for kind in ('albedo', 'normal'):
    for n in N: n.select = False
    outs[kind].select = True; N.active = outs[kind]
    if kind == 'albedo':
      sc.render.bake.use_pass_direct = False; sc.render.bake.use_pass_indirect = False; sc.render.bake.use_pass_color = True
      bpy.ops.object.bake(type='DIFFUSE', margin=8)
    else:
      if not (S.get('nor') and nst > 0): continue
      bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT', margin=8)
    outs[kind].image.pack()
  # rewire: baked albedo (+ normal) on the 'detail' UVs, procedural chain left unlinked (exporter ignores unlinked nodes)
  for l in list(bc.links): L.remove(l)
  L.new(outs['albedo'].outputs['Color'], bc)
  if S.get('nor') and nst > 0 and outs['normal'].image.has_data:
    for l in list(bsdf.inputs['Normal'].links): L.remove(l)
    nm2 = N.new('ShaderNodeNormalMap'); nm2.uv_map = 'detail'; L.new(outs['normal'].outputs['Color'], nm2.inputs['Color']); L.new(nm2.outputs['Normal'], bsdf.inputs['Normal'])
  for o in users:
    for s in o.material_slots:
      if s.material and s.material != mat and s.material.use_nodes:
        for n in [n for n in s.material.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image == dummy]: s.material.node_tree.nodes.remove(n)
  done[mat.name] = {'scan': sid, 'tile_m': S['tile_m'], 'm_per_uv': round(m_per_uv, 4), 'repeats': [round(r, 2) for r in reps], 'colour_k': kst, 'normal': nst, 'cavity': CAV}
  print('DETAIL', mat.name, json.dumps(done[mat.name]), flush=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=False, export_extras=True, export_image_format='AUTO')
json.dump(done, open(OUT + '.detail.json', 'w'), indent=1)
print('DETAIL_DONE', len(done), 'materials', flush=True)
