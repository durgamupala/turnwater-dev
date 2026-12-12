# Dimension look test: render one plain test scene (grey ground, a vertical 18% grey card, a white ball, a 1.75 m
# person-height post) under each dimension's computed sun and sky (dimensions.py: Planck sun, Rayleigh sky, sunset
# sun), at noon and at sunset, and gate that the renderer keeps those colours: sky pixels must have the sky's
# chromaticity, the card must have the chromaticity physics predicts for sun + sky + ground bounce on it. It catches a
# light/tonemap/colour-management path that shifts a dimension's colours (the same check the game's renderer must
# pass), not whether a dimension looks "nice". Then the air: far cards must dim by the dimension's computed clean-air
# extinction (haze_test). Linear EXR is measured; a sRGB sheet is written for people.
#   /tmp/bpyenv/bin/python dim_render.py OUT_DIR [--size 320] [--samples 24]
#   blender -b -P dim_render.py -- OUT_DIR
import json, math, os, sys
import numpy as np
import bpy

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import dimensions as DM

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT = argv[0]; os.makedirs(OUT, exist_ok=True)
SIZE = int(argv[argv.index('--size') + 1]) if '--size' in argv else 320
SPP = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 24
E_SUN, SKY_FRAC = 3.0, 0.2          # sun irradiance (scene units) and sky's share of it on the ground (clear day ~0.15-0.25)
A_CARD, A_GROUND, A_BALL = 0.18, 0.20, 0.80
TOL = 0.03                           # chromaticity (r, g, b share) tolerance


def chroma(c):
  c = np.asarray(c, float); return c / max(c.sum(), 1e-12)


def lum(c): return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def scene(sun_rgb, sky_rgb, elev_deg, sun_scale):
  bpy.ops.wm.read_factory_settings(use_empty=True)
  sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP
  sc.cycles.use_denoising = False; sc.render.resolution_x = SIZE; sc.render.resolution_y = int(SIZE * 0.625)
  sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0.0
  sky = np.asarray(sky_rgb, float); sky = sky / max(lum(sky), 1e-9)      # unit-luminance sky colour
  L_sky = SKY_FRAC * E_SUN / math.pi * sun_scale                        # uniform dome radiance giving that irradiance
  w = bpy.data.worlds.new('dim'); sc.world = w; w.use_nodes = True
  bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (*sky, 1); bg.inputs[1].default_value = L_sky
  sun = np.asarray(sun_rgb, float); sun = sun / max(lum(sun), 1e-9)
  ld = bpy.data.lights.new('sun', 'SUN'); ld.energy = E_SUN * sun_scale; ld.color = tuple(sun); ld.angle = math.radians(0.53)
  lo = bpy.data.objects.new('sun', ld); sc.collection.objects.link(lo)
  lo.rotation_euler = (math.radians(90 - elev_deg), 0, 0)   # sun behind the camera, shining toward +y onto the card
  def mat(name, a):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (a, a, a, 1); b.inputs['Roughness'].default_value = 1.0
    b.inputs['Specular IOR Level'].default_value = 0.0; return m
  bpy.ops.mesh.primitive_plane_add(size=400); g = bpy.context.object; g.data.materials.append(mat('ground', A_GROUND))
  bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, 0, 0.75), rotation=(math.radians(90), 0, 0))
  card = bpy.context.object; card.data.materials.append(mat('card', A_CARD)); card.name = 'card'
  bpy.ops.mesh.primitive_uv_sphere_add(radius=0.25, location=(1.0, 0.3, 0.25)); bpy.context.object.data.materials.append(mat('ball', A_BALL))
  bpy.ops.mesh.primitive_cylinder_add(radius=0.03, depth=1.75, location=(-1.0, 0.3, 0.875)); bpy.context.object.data.materials.append(mat('post', A_CARD))
  cd = bpy.data.cameras.new('cam'); cd.lens = 28; cd.clip_start = 0.05; cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
  cam.location = (0, -4.2, 0.75); cam.rotation_euler = (math.radians(90), 0, 0)   # card centred, horizon mid-frame
  return sky, sun, L_sky


def render(path):
  sc = bpy.context.scene; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'
  sc.render.filepath = path; bpy.ops.render.render(write_still=True)
  im = bpy.data.images.load(path); W, H = im.size; px = np.array(im.pixels[:], dtype=np.float32).reshape(H, W, 4)[::-1, :, :3]
  return px


def expected_card(sky, sun, L_sky, elev_deg, sun_scale):
  """Vertical card facing the sun's azimuth: direct sun at cos(elev), half the sky dome, half the lit ground below."""
  e = math.radians(elev_deg); E_s = E_SUN * sun_scale
  direct = sun * E_s * math.cos(e); dome = sky * L_sky * math.pi
  ground_rad = A_GROUND * (sun * E_s * math.sin(e) + dome) / math.pi
  E = direct + 0.5 * dome + 0.5 * ground_rad * math.pi
  return A_CARD * E / math.pi


def run_one(d, tag, sun_rgb, sky_rgb, elev, scale):
  sky, sun, L_sky = scene(sun_rgb, sky_rgb, elev, scale)
  px = render(os.path.join(OUT, '%s_%s.exr' % (d, tag)))
  H, W, _ = px.shape
  sky_px = px[: int(0.12 * H), :, :].reshape(-1, 3).mean(0)
  card_px = px[int(0.42 * H): int(0.58 * H), int(0.44 * W): int(0.56 * W), :].reshape(-1, 3).mean(0)
  exp_card = expected_card(sky, sun, L_sky, elev, scale)
  ds = float(np.abs(chroma(sky_px) - chroma(sky)).max()); dc = float(np.abs(chroma(card_px) - chroma(exp_card)).max())
  dl = float(lum(card_px) / max(lum(exp_card), 1e-9))
  ok = ds <= TOL and dc <= TOL and 0.8 <= dl <= 1.25
  srgb = np.clip(px / max(np.percentile(lum(px.reshape(-1, 3).T), 99), 1e-6), 0, 1) ** (1 / 2.2)
  return dict(dim=d, shot=tag, ok=ok, sky_chroma_err=round(ds, 4), card_chroma_err=round(dc, 4), card_lum_ratio=round(dl, 3),
              sky_px=[round(float(v), 4) for v in sky_px], card_px=[round(float(v), 4) for v in card_px],
              card_expected=[round(float(v), 4) for v in exp_card]), (srgb * 255).astype(np.uint8)


D = json.load(open(os.path.join(HERE, 'dimensions.json')))
dims = [DM.derive({}, D['home'])] + [DM.derive(x, D['home']) for x in D['dimensions']]
seen, res, tiles = set(), [], []
for x in dims:
  key = (tuple(x['sun_rgb']), tuple(x['sky_rgb']), tuple(x['sunset_sun_rgb']))
  if key in seen: res.append(dict(dim=x['id'], shot='same light as an earlier dimension', ok=True)); continue
  seen.add(key)
  for tag, sun_rgb, elev, scale in (('noon', x['sun_rgb'], 55.0, 1.0), ('sunset', x['sunset_sun_rgb'], 6.0, 0.35)):
    r, img = run_one(x['id'], tag, sun_rgb, x['sky_rgb'], elev, scale); res.append(r); tiles.append((x['id'] + ' ' + tag, img))
    print('DIM_RENDER %-15s %-6s %s sky err %.3f card err %.3f lum x%.2f' % (x['id'], tag, 'PASS' if r['ok'] else 'FAIL', r['sky_chroma_err'], r['card_chroma_err'], r['card_lum_ratio']))
def haze_test(x):
  """Clean-air dimming: a black and a glowing card side by side at 5, 20 and 50 km, inside air whose extinction is the
  dimension's computed Rayleigh value. Light scattered into the view is the same for both, so glow minus black is the
  transmittance, which must be exp(-beta d) within 0.03."""
  bpy.ops.wm.read_factory_settings(use_empty=True)
  sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = max(SPP, 32)
  sc.cycles.use_denoising = False; sc.render.resolution_x = SIZE; sc.render.resolution_y = int(SIZE * 0.5)
  sc.view_settings.view_transform = 'Standard'; sc.cycles.volume_bounces = 1
  beta = x['air_ext_550_per_km'] / 1000.0
  w = bpy.data.worlds.new('air'); sc.world = w; w.use_nodes = True; nt = w.node_tree
  nt.nodes['Background'].inputs[0].default_value = (*np.asarray(x['sky_rgb']) / max(lum(np.asarray(x['sky_rgb'])), 1e-9), 1)
  nt.nodes['Background'].inputs[1].default_value = 0.2
  vs = nt.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Density'].default_value = beta; vs.inputs['Color'].default_value = (1, 1, 1, 1)
  nt.links.new(vs.outputs[0], nt.nodes['World Output'].inputs['Volume'])
  ld = bpy.data.lights.new('sun', 'SUN'); ld.energy = 3.0; lo = bpy.data.objects.new('sun', ld); sc.collection.objects.link(lo)
  lo.rotation_euler = (math.radians(35), 0, math.radians(30))
  def card(name, at, size, glow):
    bpy.ops.mesh.primitive_plane_add(size=size, location=at, rotation=(math.radians(90), 0, 0)); o = bpy.context.object
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.remove(t.nodes['Principled BSDF'])
    if glow:
      e = t.nodes.new('ShaderNodeEmission'); e.inputs[1].default_value = 1.0; t.links.new(e.outputs[0], t.nodes['Material Output'].inputs[0])
    else:
      h = t.nodes.new('ShaderNodeBsdfDiffuse'); h.inputs[0].default_value = (0, 0, 0, 1)
      t.links.new(h.outputs[0], t.nodes['Material Output'].inputs[0])
    o.data.materials.append(m); return o
  dists = [5000.0, 20000.0, 50000.0]; ang = math.radians(4.0); objs = {}
  for i, d in enumerate(dists):
    yaw = math.radians(-14 + 14 * i); size = 2 * d * math.tan(ang / 2)
    for k, glow in enumerate((False, True)):
      off = (k - 0.5) * 1.05 * size
      cx, cy = d * math.sin(yaw) + off * math.cos(yaw), d * math.cos(yaw) - off * math.sin(yaw)
      o = card('c%d%d' % (i, k), (cx, cy, 0), size, glow); o.rotation_euler[2] = -yaw; objs[(i, k)] = o
  cd = bpy.data.cameras.new('cam'); cd.lens = 35; cd.clip_start = 0.1; cd.clip_end = 2e5; cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam)
  sc.camera = cam; cam.rotation_euler = (math.radians(90), 0, 0)
  px = render(os.path.join(OUT, '%s_haze.exr' % x['id'])); H, W, _ = px.shape
  out = []
  for i, d in enumerate(dists):
    def at_pt(k):   # project the card centre into the image
      from bpy_extras.object_utils import world_to_camera_view
      v = world_to_camera_view(sc, cam, objs[(i, k)].location); return int((1 - v.y) * H), int(v.x * W)
    vals = []
    for k in (0, 1):
      r, c = at_pt(k); vals.append(px[max(r - 1, 0): r + 2, max(c - 1, 0): c + 2, 1].mean())
    T = float(vals[1] - vals[0]); want = math.exp(-beta * d)
    out.append(dict(km=d / 1000, transmit=round(T, 3), expected=round(want, 3), ok=abs(T - want) <= TOL))
  ok = all(o['ok'] for o in out)
  print('DIM_HAZE %-15s %s %s' % (x['id'], 'PASS' if ok else 'FAIL', ' '.join('%gkm %.3f/%.3f' % (o['km'], o['transmit'], o['expected']) for o in out)))
  return dict(dim=x['id'], shot='haze', ok=ok, cards=out)


def falloff_test(x):
  """Lamp falloff: in a dimension with n space dimensions a field thins as 1/r^(n-1). A point lamp lights matte cards
  facing it at 1, 2 and 4 m; the renderer gets the extra powers of r from the light's own node tree (Light Falloff
  driven by the shading point's distance, Light Path ray length), and the exponent read back from the cards must be
  n-1 within 0.1. Home (n = 3) checks the plain inverse square."""
  n = int(x['field_falloff'].split('^')[1]) + 1
  bpy.ops.wm.read_factory_settings(use_empty=True)
  sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = max(SPP, 32)
  sc.cycles.use_denoising = False; sc.render.resolution_x = SIZE; sc.render.resolution_y = int(SIZE * 0.5)
  sc.view_settings.view_transform = 'Standard'; sc.cycles.max_bounces = 0
  w = bpy.data.worlds.new('dark'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0.0
  ld = bpy.data.lights.new('lamp', 'POINT'); ld.shadow_soft_size = 0.0; ld.energy = 100.0; ld.use_nodes = True
  nt = ld.node_tree; em = nt.nodes['Emission']; fo = nt.nodes.new('ShaderNodeLightFalloff'); fo.inputs['Strength'].default_value = 1.0
  extra = n - 3
  if extra:   # strength / r^extra on top of the inverse square
    lp = nt.nodes.new('ShaderNodeLightPath'); pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = -extra
    nt.links.new(lp.outputs['Ray Length'], pw.inputs[0]); nt.links.new(pw.outputs[0], fo.inputs['Strength'])
  nt.links.new(fo.outputs['Quadratic'], em.inputs['Strength'])
  lo = bpy.data.objects.new('lamp', ld); sc.collection.objects.link(lo); lo.location = (0, 0, 1.0)
  objs = []
  for i, d in enumerate((1.0, 2.0, 4.0)):
    a = math.radians(-30 + 30 * i)
    bpy.ops.mesh.primitive_plane_add(size=0.08 * d, location=(d * math.sin(a), d * math.cos(a), 1.0), rotation=(math.radians(90), 0, -a))
    o = bpy.context.object; m = bpy.data.materials.new('c%d' % i); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.5, 0.5, 0.5, 1); b.inputs['Roughness'].default_value = 1.0; b.inputs['Specular IOR Level'].default_value = 0.0
    o.data.materials.append(m); objs.append((d, o))
  cd = bpy.data.cameras.new('cam'); cd.lens = 18; cd.clip_start = 0.05; cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
  cam.location = (0, -0.3, 1.0); cam.rotation_euler = (math.radians(90), 0, 0)
  px = render(os.path.join(OUT, '%s_falloff.exr' % x['id'])); H, W, _ = px.shape
  from bpy_extras.object_utils import world_to_camera_view
  vals = []
  for d, o in objs:
    v = world_to_camera_view(sc, cam, o.location); r, c = int((1 - v.y) * H), int(v.x * W)
    vals.append((d, float(px[max(r - 1, 0): r + 2, max(c - 1, 0): c + 2, 1].mean())))
  ds = np.log([v[0] for v in vals]); ls = np.log([max(v[1], 1e-12) for v in vals]); k = -float(np.polyfit(ds, ls, 1)[0])
  ok = abs(k - (n - 1)) <= 0.1
  print('DIM_FALLOFF %-15s %s measured 1/r^%.2f, rule 1/r^%d' % (x['id'], 'PASS' if ok else 'FAIL', k, n - 1))
  return dict(dim=x['id'], shot='falloff', ok=ok, exponent=round(k, 3), rule=n - 1)


hz = set()
for x in dims:
  if x['air_ext_550_per_km'] in hz: continue
  hz.add(x['air_ext_550_per_km']); res.append(haze_test(x))
fs = set()
for x in dims:
  if x['field_falloff'] in fs: continue
  fs.add(x['field_falloff']); res.append(falloff_test(x))
verdict = 'PASS' if all(r['ok'] for r in res) else 'FAIL'
json.dump(dict(verdict=verdict, tol=TOL, results=res), open(os.path.join(OUT, 'dim_render.json'), 'w'), indent=1)
try:
  from PIL import Image, ImageDraw
  h, w = tiles[0][1].shape[:2]; cols = 2; rows = (len(tiles) + 1) // 2
  sheet = Image.new('RGB', (w * cols, (h + 18) * rows), (16, 16, 16)); dr = ImageDraw.Draw(sheet)
  for i, (name, img) in enumerate(tiles):
    x0, y0 = (i % cols) * w, (i // cols) * (h + 18); sheet.paste(Image.fromarray(img), (x0, y0 + 18)); dr.text((x0 + 4, y0 + 3), name, fill=(230, 230, 230))
  sheet.save(os.path.join(OUT, 'dim_render_sheet.jpg'), quality=90)
except Exception as e:
  print('sheet skipped:', e)
print('DIM_RENDER_VERDICT', verdict)
