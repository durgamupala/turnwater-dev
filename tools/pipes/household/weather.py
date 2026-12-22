"""Use history for household items (12 Dec, owner gap sheet: "too clean" was the common cause across pipelines).

Wraps the shared tools/pipes/common/weathering.py colour graph (crevice grime, edge wear, colour variation, soot,
lichen, sun-greying) but bakes ONE texture per material instead of one image per part: a chair is 15 parts, and 15 baked
2k images would blow the game's texture budget. Called by make.py before the LOD copies are made, so LOD1/LOD2 inherit
the 'wx' UV layer and the atlas materials for free.

Per material the preset follows what the material is (by name, like qa/material_words.json):
  wood / metal / clay / stone / plaster / leather / paint (glaze, enamel, plastic: light) / fabric (soft grime only)
  skipped: glass, screens, mirrors, liquids, flames, lights, prints/labels/books/canvas (designed images), food.
Strength follows where the item lives: era homes (room hut) get full use history; modern/bath/bed rooms are kept,
lived-in but cared-for (0.6). Fire items get soot on clay/stone/metal; outdoor camp items get sun-greyed wood and
lichen on stone. Modelled contents (*_c_*) are never weathered (fresh food, new packaging).
WEATHER=0 turns it off; WEATHER_SCALE multiplies the strength.
"""
import bpy, os, sys, math, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
import weathering as W

SKIP = re.compile(r'glass|crystal|lens|screen|display|mirror|liquid|water|milk|juice|oil\b(?!ed)|soup|cream|honey|flame|fire\b|ember|coal|'
                  r'emissive|light|lamp diffuser|\bled\b|print|label|paper|book|magazine|canvas|painting|picture|yarn|roving|thread|'
                  r'apple|orange|cheese|butter|egg|bread|crumb|crust|meat|fish|berry|grain|barley|porridge|pottage|food|fruit|'
                  r'stalk|leaf|leaves|herb|\bnut\b|flesh|\bskin\b|feather|bead|gold|silver|chrome|'
                  r'kettle (body|handle) gloss', re.I)   # 16 Dec review: grime on a new gloss kettle read as plaster
CLASSES = [   # first match wins
  ('metal', r'metal|iron|steel|bronze|copper|brass|\btin\b|alu|zinc|lead\b|alloy|wire|blade|knife|nail|bolt|rivet|spring|hinge'),
  ('leather', r'leather|hide|fur|rawhide|sinew'),
  ('fabric', r'cloth|linen|cotton|wool|fabric|velvet|felt|towel|duvet|cushion|upholster|weave|woven|rug|mat\b|straw|\brush|reed|'
             r'jersey|denim|terry|fleece|blanket|sheet|pillow|mattress|curtain'),
  ('paint', r'glaz|enamel|porcelain|china|plastic|acrylic|lacquer|varnish|paint|powder|gloss|resin|laminate|rubber|silicone|'
            r'melamine|vinyl|formica|graphite|housing|bezel'),
  ('clay', r'clay|terracotta|earthen|daub|adobe|coil|pottery|unglazed|kiln|fired'),
  ('plaster', r'plaster|render|lime|whitewash|concrete|mortar|grout|tile'),
  ('stone', r'stone|brick|rock|granite|marble|slate|flint|chert|quern|pebble|hearth'),
  ('wood', r'wood|oak|pine|ash\b|beech|birch|walnut|teak|elm|maple|cherry|plank|board|log|bark|timber|cane|wicker|rattan|bamboo|'
           r'willow|hazel|stick|pole|post|batten|handle|spoon|ladle|bowl'),
]
CLASSES = [(k, re.compile(v, re.I)) for k, v in CLASSES]
FABRIC = dict(grime=0.35, gtint=(0.55, 0.50, 0.45), edge=0.0, var=0.15, vscale=3.0, hue=0.03)
FIRE = re.compile(r'fire|hearth|oven|pottage|roast|smok|stove|range|lamp|kettle|pot\b', re.I)
OUTDOOR = {'fire_pit', 'fire_ring', 'roast_spit', 'smoking_rack', 'offering_stone', 'grain_bin', 'knapping_kit'}
MODERN_ROOMS = ('modern', 'bath', 'bed')

RECIPE_SCALE = {'hw_cover_bench': 0.35, 'hw_cover_crates': 0.3}   # 23 Dec review: peak-era sky-district street furniture is kept; the 'modern' 0.7 still read as a village park bench
WX_FINE = {'armchair'}   # recipes whose weather unwrap needs a finer angle limit (see smart_project below)
def classify(name):
  if re.search(r'end.?grain', name, re.I): return 'wood'
  if re.search(r'anodi[sz]ed alumin', name, re.I): return None   # 23 Dec crates review: metal grime baked brown smears along 40 mm anodised rails (read as wood grain); hard anodic film sheds grime, the finish is the look
  if re.search(r'powder.?coat|painted (steel|metal|iron|alu)', name, re.I) and not SKIP.search(name): return 'paint'   # 23 Dec bench review: 'powder coat steel' fell to the metal preset, whose bare-metal wear baked the lower legs grey under black coat
  if SKIP.search(name): return None
  for k, rx in CLASSES:
    if rx.search(name): return k
  return 'paint'

def numbers(cls, room, item_id, recipe):
  p = dict(W.DEF); p.update(FABRIC if cls == 'fabric' else W.PRESETS[cls])
  for k in ('soot', 'lichen', 'grey'): p[k] = 0.0   # off unless the item's life says so
  modern = room in MODERN_ROOMS
  if not modern and FIRE.search(item_id + ' ' + recipe) and cls in ('clay', 'stone', 'metal'): p['soot'] = 1.0 if cls == 'clay' else 0.5
  elif not modern and cls in ('wood', 'stone', 'clay', 'leather', 'fabric'):   # floor dirt: earth floors splash and scuff the bottom 10-15 cm
    p['soot'] = 0.55; p['soot_col'] = (0.12, 0.09, 0.065); p['soot_h'] = 0.14
  if item_id in OUTDOOR:
    if cls == 'wood': p['grey'] = W.PRESETS['wood'].get('grey', 0.45)
    if cls == 'stone': p['lichen'] = 0.35
  s = (0.7 if modern else 1.6) * float(os.environ.get('WEATHER_SCALE', '1'))
  s *= RECIPE_SCALE.get(recipe, 1.0)
  if room == 'bath' and cls == 'paint': s *= 0.35   # 13 Dec owner: the bath read as concrete; glazed bathroom ware is wiped daily, grime stays faint
  for k in ('grime', 'edge', 'var', 'hue', 'soot', 'lichen', 'grey'): p[k] = p[k] * s
  return p

def _is_content(o):
  while o is not None:
    if '_c_' in o.name: return True
    o = o.parent
  return False

def weather_item(sc, root, item_id, recipe, room, px_per_m=1100, samples=None):
  if os.environ.get('WEATHER', '1') == '0': return {'off': True}
  samples = int(samples or os.environ.get('WEATHER_SAMPLES', '24')); cap = int(os.environ.get('WEATHER_MAX', '2048'))   # CPU checks: 6 / 1024
  bpy.context.view_layer.update()
  targets = []
  for o in sc.objects:
    if o.type != 'MESH' or not len(o.data.polygons) or _is_content(o) or o.data.shape_keys: continue
    if not any(classify(m.name) for m in o.data.materials if m and m.use_nodes): continue
    targets.append(o)
  if not targets: return {'baked': 0}
  for o in targets:
    if o.data.users > 1: o.data = o.data.copy()
  # one texture per weathered MATERIAL, shared by every part that wears it: per-material gates (glb_audit albedo,
  # blotch_audit) judge only that material's texels, and a chair (15 parts, one oak) still gets one image
  mats = {}   # pointer -> [material, area m2]
  for o in targets:
    s3 = o.matrix_world.to_3x3().determinant() ** (2 / 3)
    for p_ in o.data.polygons:
      m = o.data.materials[p_.material_index] if p_.material_index < len(o.data.materials) else None
      if m and m.use_nodes and classify(m.name): mats.setdefault(m.as_pointer(), [m, 0.0])[1] += p_.area * s3
  bpy.ops.object.select_all(action='DESELECT')
  render_uv = {}
  for o in targets:
    render_uv[o.name] = o.data.uv_layers.active.name if o.data.uv_layers.active else None
    wx = o.data.uv_layers.new(name='wx'); o.data.uv_layers.active = wx
    if render_uv[o.name]: o.data.uv_layers[render_uv[o.name]].active_render = True
    o.select_set(True)
  bpy.context.view_layer.objects.active = targets[0]
  import bmesh
  bpy.ops.object.mode_set(mode='EDIT')
  for key, (m, area) in mats.items():   # each material's faces get their own 0..1 layout
    for o in targets:
      bm = bmesh.from_edit_mesh(o.data); slots = {i for i, s in enumerate(o.data.materials) if s is not None and s.as_pointer() == key}
      for f in bm.faces: f.select_set(f.material_index in slots)
      bm.select_flush_mode(); bmesh.update_edit_mesh(o.data)
    # 15 Dec: swept/rolled upholstery (armchair arm rolls) spans a 66 deg cone per island: up to 2.5x texel stretch, a bold
    # woven check baked through it read as a blurred print. Recipes listed here unwrap at 22 deg (40 still smeared the arm fronts); others unchanged
    bpy.ops.uv.smart_project(angle_limit=math.radians(float(os.environ.get("WX_ANGLE", 22)) if recipe in WX_FINE else 66), island_margin=0.003, scale_to_bounds=False)
    try: bpy.ops.uv.pack_islands(rotate=True, margin=0.003)
    except Exception: pass
  bpy.ops.object.mode_set(mode='OBJECT')
  for o in targets:
    if render_uv[o.name]: o.data.uv_layers[render_uv[o.name]].active_render = True
  imgs = {}
  for key, (m, area) in mats.items():
    size = 2 ** math.ceil(math.log2(max(256, min(cap, math.sqrt(area / 0.6) * px_per_m))))
    imgs[key] = bpy.data.images.new(item_id + '_' + re.sub(r'\W+', '_', m.name)[:40] + '_wx', size, size, alpha=True); imgs[key].colorspace_settings.name = 'sRGB'
  # item box in root space: blotch sizes and soot height are per item, not per part
  inv = root.matrix_world.inverted() if root else None
  pts = [(inv @ (o.matrix_world @ v.co)) if inv else (o.matrix_world @ v.co) for o in targets for v in o.data.vertices]
  box = (tuple(min(q[i] for q in pts) for i in range(3)), tuple(max(q[i] for q in pts) for i in range(3)))
  copies, restore, used = {}, [], {}   # by material pointer
  for o in targets:
    for i, m in enumerate(o.data.materials):
      if not m or not m.use_nodes: continue
      key = m.as_pointer()
      if key not in copies:
        orig = m.name; cls = classify(orig); copies[key] = None
        if cls is None or key not in imgs: continue
        m.name = orig + '_clean'; mc = m.copy(); mc.name = orig   # the baked copy keeps the honest name for the material gates
        nt = mc.node_tree; bs, src, _ = W._base_src(mc)
        if not bs: continue
        copies[key] = mc
        colour = src
        if src is None:
          rgb = W._np(nt, 'ShaderNodeRGB'); rgb.outputs[0].default_value = tuple(bs.inputs['Base Color'].default_value); colour = rgb.outputs[0]
        before = set(n.name for n in nt.nodes)
        p = numbers(cls, room, item_id, recipe); p['samples'] = samples
        outc = W._graph(nt, colour, p, box)
        for n in nt.nodes:   # every part in one space (the item root) so blotches and soot run across joints
          if n.name not in before and n.type == 'TEX_COORD' and root is not None: n.object = root
          if n.name not in before and n.type == 'AMBIENT_OCCLUSION': n.only_local = False   # grime where parts meet (board on post, seat on rail), not only inside one part
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
        old = out.inputs['Surface'].links[0].from_socket if out.inputs['Surface'].is_linked else None
        em = W._np(nt, 'ShaderNodeEmission'); nt.links.new(outc, em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs['Surface'])
        tgt = W._np(nt, 'ShaderNodeTexImage'); tgt.image = imgs[key]; nt.nodes.active = tgt
        restore.append((mc, out, old, em, tgt, bs)); used[orig] = cls
      if copies[key] is not None: o.data.materials[i] = copies[key]
  if not restore: return {'baked': 0}
  sc.render.engine = 'CYCLES'; sc.cycles.samples = samples
  try:
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import cycles_gpu; cycles_gpu.use_gpu(sc)
  except Exception: pass
  sc.render.bake.use_pass_direct = False; sc.render.bake.use_pass_indirect = False; sc.render.bake.margin = 16
  bpy.ops.object.select_all(action='DESELECT')
  for o in targets: o.select_set(True)
  bpy.context.view_layer.objects.active = targets[0]
  # Cycles bakes into the ACTIVE image node of every material on the selected parts: a skipped material (glass, print,
  # bead) on a baked part would get its own texture overwritten with black. Give those a throwaway target.
  dummy = bpy.data.images.new('_wx_dummy', 8, 8); temps = []
  for o in targets:
    for m in o.data.materials:
      if m and m.use_nodes and not any(m is r[0] for r in restore) and m.name not in [t[0].name for t in temps]:
        nt = m.node_tree; prev = nt.nodes.active; t = nt.nodes.new('ShaderNodeTexImage'); t.image = dummy; nt.nodes.active = t; temps.append((m, t, prev))
  bpy.ops.object.bake(type='EMIT')
  for m, t, prev in temps:
    m.node_tree.nodes.remove(t)
    if prev is not None:
      try: m.node_tree.nodes.active = prev
      except Exception: pass
  bpy.data.images.remove(dummy)
  import numpy as np   # empty texture space = the material's mean colour (a black gutter reads as a failed bake and bleeds into mips)
  for img in imgs.values():
    n = img.size[0] * img.size[1]; px = np.empty(n * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(-1, 4)
    hole = px[:, :3].max(1) <= 0.0   # Cycles clears the target to black before baking
    if (~hole).any(): px[hole, :3] = px[~hole, :3].mean(0)
    px[:, 3] = 1.0; img.pixels.foreach_set(px.ravel()); img.alpha_mode = 'NONE'; img.pack()
  for mc, out, old, em, tgt, bs in restore:
    nt = mc.node_tree
    if old is not None: nt.links.new(old, out.inputs['Surface'])
    nt.nodes.remove(em)
    uvn = W._np(nt, 'ShaderNodeUVMap'); uvn.uv_map = 'wx'; nt.links.new(uvn.outputs[0], tgt.inputs['Vector'])
    nt.links.new(tgt.outputs['Color'], bs.inputs['Base Color'])
  # materials no longer used by any baked part (skipped classes keep theirs) stay as they were
  return {'baked': len(targets), 'textures': {m.name: im.size[0] for m, im in ((mats[k][0], imgs[k]) for k in imgs)}, 'room': room, 'materials': used}
