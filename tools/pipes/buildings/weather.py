# Shared weathering layer (tools/pipes/common/weathering.py, asset thread) applied to a building glb, part by part.
# Coordinator 12 Dec (owner gap sheet: things read spotless): every building gets use history.
#   blender -b -P weather.py -- in.glb out.glb
# Walls, roofs, plinths and garden walls already carry vertex-colour weathering from house.py/hut.py on their tiled
# scans: baking them into one unique layout would blur the scan grain (a 10 m wall at 4k = 2.4 px/cm vs 10 px/cm), so
# they are left alone. The layer goes on the small parts people touch and look at closely: door leaves, shutters,
# casements, posts, lintels, wattle, joinery, chimneys, hearth stones. Glass, items placed from the household pipeline
# (already weathered there), floors, ceilings, lights and soft furnishings are never touched.
# Prints WEATHER_DONE (Blender exits 0 on script errors: callers check it).
import bpy, sys, os, re, json, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'common')); import weathering as WX
a = sys.argv[sys.argv.index('--') + 1:]; SRC, DST = a[0], a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
PAINT = re.compile(r'paint|white|enamel|lacquer|frame', re.I); HIDE = re.compile(r'hide|leather|skin|fur', re.I)
RULES = [   # (object name regex, preset or None = by material, overrides)
  (r'^(door_front_door|door_back_door|shutter_).*leaf$|^door_panel$', None, {}),   # outside doors only: each part bakes its own image at the scan's size (2k, ~40 s CPU); interior doors x10 put +12 MB on a house
  (r'^door_post_|^lintel$|^wattle$|^windbreak_wattle$|^post_[ns]\d+$|^pole_\d+$|^firewood_stack$', 'wood', {}),
  (r'^f\d+_joinery$', None, {}),
  (r'^roof_chimney$', 'stone', {'lichen': 0.25}),
  (r'^hearth_stones(_\d+)?$', 'stone', {'lichen': 0.0, 'soot': 0.8, 'soot_h': 0.25}),
  (r'^(hem_stones|fallen_stones)$', 'stone', {}),
]
def preset_of(o, pr):
  if pr: return pr
  names = ' '.join(m.name for m in o.data.materials if m)
  return 'leather' if HIDE.search(names) else 'paint' if PAINT.search(names) else 'wood'
groups = {}
for o in bpy.context.scene.objects:
  if o.type != 'MESH' or not o.data.materials or not o.data.uv_layers: continue
  # flat-colour parts (painted joinery as a factor, no texture) are left flat: baking white paint into a texture turns
  # glb_audit's albedo WARN for an untextured factor into a FAIL (e4 terrace 12 Dec)
  def _flat(m): bs, src, im = WX._base_src(m); return bs is not None and im is None and not (bs.inputs.get('Transmission Weight') and bs.inputs['Transmission Weight'].default_value > 0.5)
  if any(m and m.use_nodes and _flat(m) for m in o.data.materials): continue   # any flat material on the part would be baked too (e5 joinery 12 Dec)
  for rx, pr, ov in RULES:
    if re.search(rx, o.name):
      k = (preset_of(o, pr), json.dumps(ov, sort_keys=True)); groups.setdefault(k, []).append(o); break
report = []
# bake with only the weathered parts in the scene: each bake re-syncs the whole scene in Cycles, and the walls' 2k scans
# made a family house take 25+ min on CPU; crevice grime on a door or post comes from the part itself
parts = {o for objs in groups.values() for o in objs}
for o in bpy.context.scene.objects:
  if o.type == 'MESH' and o not in parts: o.hide_render = True
for (pr, ov), objs in sorted(groups.items()):
  baked = []
  for o in objs:   # one part at a time, timed (WX_LOG=1)
    t0 = time.time(); info = WX.apply([o], pr, size=float(os.environ.get('WX_SIZE', '1024')), **json.loads(ov)); baked += [b['object'] for b in info.get('baked', [])]
    if os.environ.get('WX_LOG'): print('WX_PART', o.name, pr, len(o.data.polygons), round(time.time() - t0, 1), flush=True)
  report.append({'preset': pr, 'over': json.loads(ov), 'objects': [o.name for o in objs], 'baked': baked})
for o in bpy.context.scene.objects: o.hide_render = False
bpy.ops.export_scene.gltf(filepath=DST, export_format='GLB', export_image_format='AUTO', export_extras=True, export_vertex_color='ACTIVE')
json.dump(report, open(DST + '.weather.json', 'w'), indent=1)
print('WEATHER_DONE', DST, json.dumps([(r['preset'], len(r['baked'])) for r in report]))
