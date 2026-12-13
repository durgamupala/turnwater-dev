# The hearth under a fire card, for judging fire IN CONTEXT. fx14/fx21 (12 Dec): our campfire flames stood on bare
# grass with nothing burning under them; every real campfire clip shows the fuel (logs, a stone ring, glowing coals),
# so CLIP read ours as CGI (realness z -3.5) whatever the flame did. The game draws the flipbook over a real log prop,
# so the fair test is the same: real scans (Poly Haven CC0 stone fire pit + dry branches as the log ring the solver
# burns, fluid.py source 'logs') rendered with the SAME camera backplate.composite uses for the card, lit by the
# place's HDRI and by the fire itself, the log ends glowing as embers. Written as an RGBA cut-out the size of the plate.
#   /tmp/bpyenv/bin/python fire_bed.py EFFECTS.json ID OUT.png
# judge.context.bed = {"pit": model, "pit_d": m, "logs": model, "n_logs", "log_len": m, "log_tilt_deg", "ember_r": m,
#   "ember_K", "ember_strength", "fire_W", "fire_K", "samples"}
# Camera: the card is a vertical plane through the fire, card bottom at row bottom*H, top at (bottom-height)*H, so with
# the plate's horizontal fov and pitch the eye sits at distance D and height h solving
#   h / D = tan(pitch_down + a_bottom),  (h - Hm) / D = tan(pitch_down + a_top),  Hm = sim domain height.
import sys, os, json, math, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
SPEC, ID, OUTP = sys.argv[1:4]
E = next(e for e in json.load(open(SPEC))['effects'] if e['id'] == ID); C = E['judge']['context']; B = C['bed']
cache = os.path.expanduser('~/.cache/tw_models'); os.makedirs(cache, exist_ok=True)
import bpy, mathutils
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'qa')); import cycles_gpu as CYG
import urllib.request
def hdr_file(hid, res='2k'):   # same cache + source as unmake_render.py
  p = os.path.join(cache, hid + '_' + res + '.hdr')
  if not os.path.exists(p):
    get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'tw-pipes/1.0'}), timeout=120).read()
    info = json.loads(get('https://api.polyhaven.com/files/' + hid)); open(p + '.part', 'wb').write(get(info['hdri'][res]['hdr']['url'])); os.replace(p + '.part', p)
  return p

from backplate import camera_solve

def model(mid):
  md = os.path.join(cache, mid)
  if not os.path.exists(os.path.join(md, mid + '.gltf')):
    subprocess.run([sys.executable, os.path.join(HERE, '..', 'invent', 'polyhaven.py'), mid, md], check=True)
  before = set(bpy.context.scene.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(md, mid + '.gltf'))
  return [o for o in bpy.context.scene.objects if o not in before and o.type == 'MESH']

bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; CYG.use_gpu(sc)
W, H = C.get('W', 640), C.get('H', 640)
sc.cycles.samples = int(B.get('samples', 64)); sc.cycles.use_denoising = True; sc.render.film_transparent = True
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'AgX'
if C.get('look'): sc.view_settings.look = C['look']   # e.g. 'AgX - Medium High Contrast' (13 Dec: flat AgX read as a render)
# world: the place's HDR, darkened by the plate's ev (night plates are long exposures, footage is not)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(hdr_file(C['hdri']))
mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(-C.get('yaw', 0)))
nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0])
bg = nt.nodes['Background']; nt.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 2 ** C.get('ev', 0)
STAKE = B.get('kind') == 'stake'
if STAKE:
  # a staked torch (era I): one branch scan stood upright, its top where the flame card starts (card bottom = torch
  # head, not the ground), the top ember_r of it glowing; the ground is the plate's, stake_len below the head
  src = model(B.get('logs', 'dry_branches_medium_01')); s = next((o for o in src if o.name.endswith(B.get('stake_piece', '_b'))), src[0]); Ll = B.get('stake_len', 0.9); th = B.get('log_thick', 1.0)
  o = s.copy(); sc.collection.objects.link(o); mats = {m.material for m in o.material_slots if m.material}
  bb = [mathutils.Vector(c) for c in s.bound_box]; ly = max(c.y for c in bb) - min(c.y for c in bb); cy = min(c.y for c in bb)
  sx = sum(c.x for c in bb) / 8; sz0 = sum(c.z for c in bb) / 8
  o.matrix_world = (mathutils.Matrix.Translation((0, 0, B.get('stake_top_z', 0.0))) @ mathutils.Matrix.Rotation(math.radians(B.get('stake_lean_deg', 6)), 4, 'Y') @ mathutils.Matrix.Rotation(-math.pi / 2, 4, 'X')
                    @ mathutils.Matrix.Diagonal((th * Ll / ly, Ll / ly, th * Ll / ly, 1)) @ mathutils.Matrix.Translation((-sx, -cy, -sz0)))
  for s_ in src: bpy.data.objects.remove(s_)
  floor = 0.0; k = 1.0
else:
  # stone ring, scaled to pit_d across, base on z = 0, centred
  # pit 'none': logs straight on the plate's ground (a stone ring seen from above read as an orange bowl, 13 Dec)
  # pit 'stones' (13 Dec): a ring of LOOSE stones, each a separate Poly Haven rock scan scaled to stone_d (jittered),
  # set into the ground on a circle of pit_d. The stone_fire_pit scan is one fused stone dish with its own floor: it
  # read as an orange bowl beside a fire and as a stone dish in the fire-scar view.
  ring = []
  if B.get('pit') == 'stones':
    import random; rg = random.Random(B.get('seed', 1209)); kinds = B.get('stones', ['namaqualand_boulder_02', 'namaqualand_boulder_04', 'rock_07', 'rock_09', 'stone_01'])
    lib = {kd: model(kd) for kd in kinds}
    for kd, objs in lib.items():
      for o in objs: o.hide_render = True
    ns = int(B.get('n_stones', 12)); Rr = B.get('pit_d', 1.0) / 2
    for i in range(ns):
      src_o = rg.choice(lib[rg.choice(kinds)]); o = src_o.copy(); o.data = src_o.data.copy(); o.hide_render = False; sc.collection.objects.link(o)
      bb = [mathutils.Vector(c) for c in src_o.bound_box]; ext = max(max(c[j] for c in bb) - min(c[j] for c in bb) for j in range(3))
      d = B.get('stone_d', 0.22) * rg.uniform(0.7, 1.3); kk = d / ext
      cx, cy_, cz = (sum(c[j] for c in bb) / 8 for j in range(3)); zmin = min(c[2] for c in bb)
      a = 2 * math.pi * (i + rg.uniform(-0.25, 0.25)) / ns; rr = Rr * rg.uniform(0.92, 1.08)
      o.matrix_world = (mathutils.Matrix.Translation((rr * math.cos(a), rr * math.sin(a), -B.get('sink', 0.25) * d)) @ mathutils.Matrix.Rotation(rg.uniform(0, 2 * math.pi), 4, 'Z')
                        @ mathutils.Matrix.Scale(kk, 4) @ mathutils.Matrix.Translation((-cx, -cy_, -zmin)))
      ring.append(o)
    for objs in lib.values():
      for o in objs: bpy.data.objects.remove(o)
    pit = []
  else:
    pit = model(B.get('pit', 'stone_fire_pit')) if B.get('pit', 'stone_fire_pit') != 'none' else []
  if not pit: floor = 0.0; k = 1.0
  PIT_NAMES = {o.name for o in pit} | {o.name for o in ring}
  pts = [o.matrix_world @ mathutils.Vector(c) for o in pit for c in o.bound_box]
  if pit:
    lo = mathutils.Vector([min(p[i] for p in pts) for i in range(3)]); hi = mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
    # pit_h_scale: squash the ring's height (the scan's tall walls, seen from a crouch, read as a bowl, 13 Dec)
    k = B.get('pit_d', 1.0) / max(hi.x - lo.x, hi.y - lo.y); ctr = (lo + hi) / 2
    for o in pit:
      o.matrix_world = mathutils.Matrix.Translation((0, 0, 0)) @ mathutils.Matrix.Diagonal((k, k, k * B.get('pit_h_scale', 1.0), 1)) @ mathutils.Matrix.Translation((-ctr.x, -ctr.y, -lo.z)) @ o.matrix_world
    bpy.context.view_layer.update()
    hit = sc.ray_cast(bpy.context.view_layer.depsgraph, (0, 0, 3), (0, 0, -1)); floor = hit[1].z if hit[0] else 0.0
  # the log ring: branch scans laid radially, inner ends raised and meeting over the centre (a star / lean-to fire)
  src = model(B.get('logs', 'dry_branches_medium_01')); n = int(B.get('n_logs', 6)); Ll = B.get('log_len', 0.6); tilt = math.radians(B.get('log_tilt_deg', 18))
  th = B.get('log_thick', 1.0)   # the branch scans are thin; firewood is split thicker (girth factor, length kept)
  mats = set()
  for i in range(n):
    s = src[i % len(src)]
    o = s.copy(); sc.collection.objects.link(o); mats |= {m.material for m in o.material_slots if m.material}
    bb = [mathutils.Vector(c) for c in s.bound_box]; ly = max(c.y for c in bb) - min(c.y for c in bb); cy = sum(c.y for c in bb) / 8
    sx = sum(c.x for c in bb) / 8; sz = min(c.z for c in bb)
    rz = 2 * math.pi * i / n + (0.21 * ((i * 7) % 5 - 2)); r_in = B.get('r_in', 0.06)
    # local Y = log axis; put its middle at radius r_in + Ll/2 cos(tilt), inner end (+Y) towards the centre, raised
    M = (mathutils.Matrix.Translation((0, 0, floor)) @ mathutils.Matrix.Rotation(rz, 4, 'Z')
         @ mathutils.Matrix.Translation((0, -(r_in + 0.5 * Ll * math.cos(tilt)), 0.5 * Ll * math.sin(tilt)))
         @ mathutils.Matrix.Rotation(tilt, 4, 'X') @ mathutils.Matrix.Diagonal((th * Ll / ly, Ll / ly, th * Ll / ly, 1)) @ mathutils.Matrix.Translation((-sx, -cy, -sz)))
    o.matrix_world = M
  for s in src: bpy.data.objects.remove(s)
  # ash bed: real hearths are grey-black ash and charcoal inside the ring, not the pit scan's sand lit orange (which read
  # as a glowing bowl, 13 Dec); the ember shader below makes its centre glow as coals
  if B.get('ash_r', 0):
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=B['ash_r'], fill_type='TRIFAN', location=(0, 0, floor + 0.004))
    ash = bpy.context.active_object; am = bpy.data.materials.new('ash'); am.use_nodes = True
    bs = am.node_tree.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value = 1.0
    an = am.node_tree.nodes.new('ShaderNodeTexNoise'); an.inputs['Scale'].default_value = 40.0; an.inputs['Detail'].default_value = 8.0
    ar = am.node_tree.nodes.new('ShaderNodeValToRGB'); ar.color_ramp.elements[0].color = (0.02, 0.02, 0.02, 1); ar.color_ramp.elements[1].color = tuple(B.get('ash_rgb', [0.22, 0.21, 0.2])) + (1,)
    am.node_tree.links.new(an.outputs['Fac'], ar.inputs['Fac']); am.node_tree.links.new(ar.outputs['Color'], bs.inputs['Base Color'])
    ash.data.materials.append(am); mats.add(am)
# embers: where the logs meet (r < ember_r) the wood glows; noise breaks it into coals and cracks
for m in mats:
  t = m.node_tree; out = next(nd for nd in t.nodes if nd.type == 'OUTPUT_MATERIAL'); surf = out.inputs['Surface'].links[0].from_socket
  geo = t.nodes.new('ShaderNodeNewGeometry'); sep = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(geo.outputs['Position'], sep.inputs[0])
  vx = t.nodes.new('ShaderNodeVectorMath'); vx.operation = 'LENGTH'; cmb = t.nodes.new('ShaderNodeCombineXYZ')
  t.links.new(sep.outputs[0], cmb.inputs[0]); t.links.new(sep.outputs[1], cmb.inputs[1])
  t.links.new((geo.outputs['Position'] if STAKE else cmb.outputs[0]), vx.inputs[0])   # stake: distance from the head (3D), ring: from the axis
  mr = t.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = B.get('ember_r', 0.18); mr.inputs['From Max'].default_value = 0.0
  t.links.new(vx.outputs['Value'], mr.inputs['Value'])
  nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 60.0; nz.inputs['Detail'].default_value = 6.0
  t.links.new(geo.outputs['Position'], nz.inputs['Vector'])
  ramp = t.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[1].position = 0.7
  t.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
  mul = t.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; t.links.new(mr.outputs['Result'], mul.inputs[0]); t.links.new(ramp.outputs['Color'], mul.inputs[1])
  em = t.nodes.new('ShaderNodeEmission'); bb_ = t.nodes.new('ShaderNodeBlackbody'); bb_.inputs['Temperature'].default_value = B.get('ember_K', 1050)
  t.links.new(bb_.outputs[0], em.inputs['Color'])
  st = t.nodes.new('ShaderNodeMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = B.get('ember_strength', 6.0)
  t.links.new(mul.outputs[0], st.inputs[0]); t.links.new(st.outputs[0], em.inputs['Strength'])
  add = t.nodes.new('ShaderNodeAddShader'); t.links.new(surf, add.inputs[0]); t.links.new(em.outputs[0], add.inputs[1]); t.links.new(add.outputs[0], out.inputs['Surface'])
# the flame's light: a warm sphere light where the flame body is (blackbody of the luminous soot)
li = bpy.data.lights.new('fire', 'POINT'); li.energy = B.get('fire_W', 120.0); li.shadow_soft_size = 0.15
li.use_nodes = True; lbb = li.node_tree.nodes.new('ShaderNodeBlackbody'); lbb.inputs[0].default_value = B.get('fire_K', 1500)
li.node_tree.links.new(lbb.outputs[0], li.node_tree.nodes['Emission'].inputs['Color'])
lo_ = bpy.data.objects.new('fire', li); lo_.location = (0, 0, floor + B.get('fire_z', 0.3)); sc.collection.objects.link(lo_)
# char (0..1): burnt-out logs of a cold hearth (fire_scar decal): wood albedo darkened toward charcoal
if B.get('char', 0):
  for m in mats:
    t = m.node_tree; bsdf = next((nd for nd in t.nodes if nd.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is None: continue
    mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
    mx.inputs['B'].default_value = (1 - B['char'] * 0.92,) * 3 + (1,)
    lk = bsdf.inputs['Base Color'].links
    if lk: t.links.new(lk[0].from_socket, mx.inputs['A'])
    else: mx.inputs['A'].default_value = bsdf.inputs['Base Color'].default_value
    t.links.new(mx.outputs['Result'], bsdf.inputs['Base Color'])
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
if C.get('ground_tex'):
  # ground_tex (13 Dec, fire_scar): make_scorch's game maps (albedo + height) on a ground plane under the stones and logs,
  # so ground, ash, stones and logs share one Cycles light (a numpy-shaded ground under Cycles stones read as a render)
  gd = C['ground_tex']; gm = C.get('ground_m', 1.8)
  bpy.ops.mesh.primitive_plane_add(size=gm, location=(0, 0, 0)); gp = bpy.context.active_object
  mt = bpy.data.materials.new('ground'); mt.use_nodes = True; t = mt.node_tree; bs = t.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value = 0.95
  ia = t.nodes.new('ShaderNodeTexImage'); ia.image = bpy.data.images.load(gd + '_albedo.png'); ia.image.alpha_mode = 'CHANNEL_PACKED'; t.links.new(ia.outputs['Color'], bs.inputs['Base Color'])
  ih = t.nodes.new('ShaderNodeTexImage'); ih.image = bpy.data.images.load(gd + '_height.png'); ih.image.colorspace_settings.name = 'Non-Color'
  bmp = t.nodes.new('ShaderNodeBump'); bmp.inputs['Distance'].default_value = C.get('ground_relief_m', 0.06); t.links.new(ih.outputs['Color'], bmp.inputs['Height'])
  t.links.new(bmp.outputs['Normal'], bs.inputs['Normal']); gp.data.materials.append(mt)
  sc.render.film_transparent = False
if C.get('view'):
  # oblique photo view: a person standing looking down at the hearth (pitch degrees below horizontal, distance to centre)
  V = C['view']; pdv = math.radians(V.get('pitch', 50)); dv = V.get('dist', 1.6)
  cam.data.angle = math.radians(V.get('fov', 50)); cam.location = (0, -dv * math.cos(pdv), dv * math.sin(pdv)); cam.rotation_euler = (math.pi / 2 - pdv, 0, math.radians(0))
elif C.get('ortho_m'):
  # top-down orthographic over ortho_m (the fire_scar decal: the cold hearth laid over make_scorch's ground, same scale)
  cam.data.type = 'ORTHO'; cam.data.ortho_scale = C['ortho_m']; cam.location = (0, 0, 4); cam.rotation_euler = (0, 0, 0); cam.data.clip_end = 10
else:
  # camera matched to the card
  Hm = E['sim']['domain_m'][2]; D, h, pd = camera_solve(C, Hm)
  cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = min(0.1, 0.02 * D); cam.data.angle = math.radians(C.get('fov', 60))
  cam.location = (0, -D, h); cam.rotation_euler = (math.pi / 2 - pd, 0, 0)
sc.render.filepath = os.path.abspath(OUTP); bpy.ops.render.render(write_still=True)
# front pass: the logs between the flame and the camera hide its base (a flame card standing on a flat cut line read
# as a glowing box, 13 Dec). Same render with every other object as holdout -> OUT_front.png, composited OVER the card.
if B.get('front', True) and B.get('kind', 'ring') != 'stake' and not C.get('ortho_m') and not C.get('view'):
  fr = 0
  for o in sc.objects:
    if o.type != 'MESH': continue
    cy = sum((o.matrix_world @ mathutils.Vector(c)).y for c in o.bound_box) / 8
    o.is_holdout = not (cy < -B.get('front_y', 0.05) and o.name not in PIT_NAMES)
    fr += 0 if o.is_holdout else 1
  sc.render.filepath = os.path.abspath(OUTP[:-4] + '_front.png'); bpy.ops.render.render(write_still=True)
  print('FIRE_BED_FRONT', ID, fr, 'objects in front', flush=True)
print('FIRE_BED', ID, json.dumps({'D_m': round(D, 3) if 'D' in globals() else None, 'eye_h_m': round(h, 3) if 'D' in globals() else None, 'floor_m': round(floor, 3), 'pit_scale': round(k, 3)}), flush=True)
