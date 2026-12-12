# WORK IN PROGRESS (11 Dec): third pass, not queued or gated yet. Known fault: a hard edge on one side of the dust fan in the close (head) view.
# Render a comet's coma and tails the way long-exposure telescope photos show them (the nucleus itself is a small
# dark body: render it with render_body.py from body_maps 'comet_nucleus').
#   blender -b -P render_comet.py -- OUT_PREFIX [RES] [Q_GAS] [DUST_BETA]
# Physics (sources: Festou, Keller and Weaver, Comets II, 2004):
#   - gas coma: molecules leave at ~0.8 km/s and are broken up by sunlight in ~1e5 s at 1 AU, so the visible coma is
#     r ~ v tau ~ 1e5 km; column brightness falls as 1/rho (Haser model, inside the scale length)
#   - ion tail: ions picked up by the solar wind stream straight away from the sun at ~400 km/s; narrow, blue (CO+ at
#     ~420 nm), 1e7 km long, with knots and kinks
#   - dust tail: grains pushed by sunlight with beta = radiation force / gravity ~ 0.1-1; they lag the comet's orbital
#     motion, so the tail curves back along the orbit and widens; it shines by scattered sunlight (yellow-white)
#   - the camera is a telescope far away: we see column densities, so the volume is optically thin emission
import bpy, sys, os, math, mathutils
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
OUT = a[0]; RES = int(a[1]) if len(a) > 1 else 1024
Q = float(a[2]) if len(a) > 2 else 5e28; BETA = float(a[3]) if len(a) > 3 else 0.5
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('SAMPLES', '64')); sc.cycles.use_denoising = True
sc.render.resolution_x = RES; sc.render.resolution_y = int(RES * 0.66); sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[1].default_value = 1.0
# faint star field behind (a long exposure records stars down to ~ mag 10: sparse points)
wn = w.node_tree.nodes; wl = w.node_tree.links
vo = wn.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 900.0; vo.feature = 'F1'
mr = wn.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = 0.035
mr.inputs['To Min'].default_value = 1.0; mr.inputs['To Max'].default_value = 0.0; wl.new(vo.outputs['Distance'], mr.inputs['Value'])
pw = wn.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 6.0; wl.new(mr.outputs[0], pw.inputs[0])
sel = wn.new('ShaderNodeMath'); sel.operation = 'GREATER_THAN'; sel.inputs[1].default_value = 0.8; wl.new(vo.outputs['Color'], sel.inputs[0])
mm = wn.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; wl.new(pw.outputs[0], mm.inputs[0]); wl.new(sel.outputs[0], mm.inputs[1])
m2 = wn.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; m2.inputs[1].default_value = 60.0; wl.new(mm.outputs[0], m2.inputs[0])
bg.inputs[1].default_value = 0.0   # stars are added after the render

# scene units: 1 = 1e5 km (the coma scale). Sun along -X, so the tails stream to +X.
rc = 1.6 * (Q / 5e28) ** 0.5          # visible coma radius grows with production (more gas, longer reach)
Lion = 60.0; Ldust = 40.0 * BETA / 0.5
bpy.ops.mesh.primitive_cube_add(size=1.0); dom = bpy.context.object
dom.scale = (Lion + 6, 60, 30); dom.location = (Lion / 2 - 1.5, 18, 0)
mt = bpy.data.materials.new('comet'); mt.use_nodes = True; N = mt.node_tree.nodes; L = mt.node_tree.links
for x_ in list(N): N.remove(x_)
out = N.new('ShaderNodeOutputMaterial'); tc = N.new('ShaderNodeTexCoord')
sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
# object coords run -0.5..0.5: rescale to world units
def M(op, a_=None, b_=None, va=None, vb=None):
  n_ = N.new('ShaderNodeMath'); n_.operation = op
  if a_ is not None: L.new(a_, n_.inputs[0])
  elif va is not None: n_.inputs[0].default_value = va
  if b_ is not None: L.new(b_, n_.inputs[1])
  elif vb is not None: n_.inputs[1].default_value = vb
  return n_.outputs[0]
X = M('ADD', M('MULTIPLY', sep.outputs[0], vb=Lion + 6), vb=Lion / 2 - 1.5)
Y = M('ADD', M('MULTIPLY', sep.outputs[1], vb=60), vb=18); Z = M('MULTIPLY', sep.outputs[2], vb=30)
noise = N.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 3.0; noise.inputs['Detail'].default_value = 6.0; L.new(tc.outputs['Object'], noise.inputs['Vector'])
nz = M('ADD', M('MULTIPLY', noise.outputs[0], vb=1.2), vb=0.4)
r2 = M('ADD', M('ADD', M('MULTIPLY', X, X), M('MULTIPLY', Y, Y)), M('MULTIPLY', Z, Z)); r = M('SQRT', r2)
# coma: column ~ 1/rho inside the scale length -> volume density ~ 1/r^2 softened at the centre, cut beyond rc
coma = M('MULTIPLY', M('DIVIDE', va=1.0, b_=M('ADD', r2, vb=0.003)), M('EXPONENT', M('MULTIPLY', r, vb=-1.0 / rc)))
xp = M('MAXIMUM', X, vb=0.0)
# ion tail: straight down +X, width grows slowly, kinks from the solar wind (noise), fades with length
wi = M('ADD', M('MULTIPLY', xp, vb=0.035), vb=0.3)
offi = M('MULTIPLY', M('SUBTRACT', noise.outputs[0], vb=0.5), M('MULTIPLY', xp, vb=0.06))
perp_i = M('ADD', M('POWER', M('SUBTRACT', Y, offi), vb=2.0), M('POWER', Z, vb=2.0))
ion = M('MULTIPLY', M('EXPONENT', M('DIVIDE', M('MULTIPLY', perp_i, vb=-1.0), M('MULTIPLY', wi, wi))),
        M('MULTIPLY', M('EXPONENT', M('MULTIPLY', xp, vb=-1.0 / (Lion * 0.35))), M('MINIMUM', M('MULTIPLY', xp, vb=2.0), vb=1.0)))
# streamers: ion rays stretched along the solar wind (noise squashed along x)
mp_ = N.new('ShaderNodeMapping'); mp_.inputs['Scale'].default_value = (0.08, 6.0, 6.0); L.new(tc.outputs['Object'], mp_.inputs['Vector'])
nst = N.new('ShaderNodeTexNoise'); nst.inputs['Scale'].default_value = 4.0; nst.inputs['Detail'].default_value = 4.0; L.new(mp_.outputs[0], nst.inputs['Vector'])
ion = M('MULTIPLY', ion, M('ADD', M('MULTIPLY', M('POWER', nst.outputs[0], vb=3.0), vb=3.0), vb=0.15))
# dust tail: grains lag the orbit (+Y is behind the comet's motion) -> centre line curves y = k x^2, width ~ x
k = 0.35 / max(BETA, 0.05) / Ldust
yc = M('MULTIPLY', M('MULTIPLY', xp, xp), vb=k)
wd = M('ADD', M('MULTIPLY', xp, vb=0.12), vb=0.25)
perp_d = M('ADD', M('POWER', M('SUBTRACT', Y, yc), vb=2.0), M('POWER', Z, vb=2.0))
dust = M('MULTIPLY', M('EXPONENT', M('DIVIDE', M('MULTIPLY', perp_d, vb=-1.0), M('MULTIPLY', wd, wd))),
         M('MULTIPLY', M('EXPONENT', M('MULTIPLY', xp, vb=-1.0 / Ldust)), M('MULTIPLY', M('DIVIDE', va=1.0, b_=M('ADD', xp, vb=1.0)), M('MINIMUM', M('MULTIPLY', xp, vb=3.0), vb=1.0))))   # only anti-sunward
vol = N.new('ShaderNodeVolumePrincipled'); vol.inputs['Density'].default_value = 0.0
em = N.new('ShaderNodeEmission')
# emission colours: dust scatters sunlight (yellow-white), ions fluoresce blue, the inner coma green-cyan (C2 / CN)
mix1 = N.new('ShaderNodeMix'); mix1.data_type = 'RGBA'
def col(c): v_ = N.new('ShaderNodeRGB'); v_.outputs[0].default_value = c + (1,); return v_.outputs[0]
sd = M('MULTIPLY', dust, vb=1.4 * (Q / 5e28) ** 0.3); si = M('MULTIPLY', ion, vb=0.5); scm = M('MULTIPLY', coma, vb=0.12 * (Q / 5e28))
tot = M('ADD', M('ADD', sd, si), scm)
# colour = weighted mean of the three components
def scale_rgb(s_, c):
  vm = N.new('ShaderNodeVectorMath'); vm.operation = 'SCALE'; L.new(col(c), vm.inputs[0]); L.new(s_, vm.inputs['Scale']); return vm.outputs[0]
add1 = N.new('ShaderNodeVectorMath'); add1.operation = 'ADD'; L.new(scale_rgb(sd, (1.0, 0.88, 0.70)), add1.inputs[0]); L.new(scale_rgb(si, (0.35, 0.55, 1.0)), add1.inputs[1])
add2 = N.new('ShaderNodeVectorMath'); add2.operation = 'ADD'; L.new(add1.outputs[0], add2.inputs[0]); L.new(scale_rgb(scm, (0.75, 1.0, 0.85)), add2.inputs[1])
L.new(add2.outputs[0], em.inputs['Color']); L.new(M('MULTIPLY', tot, vb=0.05), em.inputs['Strength'])
L.new(em.outputs[0], out.inputs['Volume'])
dom.data.materials.append(mt); sc.cycles.volume_step_rate = 0.5; sc.cycles.volume_max_steps = 2048
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_end = 1e4; cam.data.clip_start = 0.05
VIEWS = {'wide': ((Lion * 0.3, 10, -110), (Lion * 0.3, 10, 0), 50), 'head': ((4.0, 1.0, -26), (4.0, 1.0, 0), 50)}   # from 'above' the orbit plane: the dust tail's curve shows
for vname, (loc, tgt, lens) in VIEWS.items():
  cam.location = loc; d = mathutils.Vector(tgt) - mathutils.Vector(loc); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
  # meter like a long exposure: the brightest 0.5 % (the inner coma) just below white
  rx, ry = sc.render.resolution_x, sc.render.resolution_y; sc.render.resolution_x, sc.render.resolution_y = 160, 106; sc.view_settings.exposure = 0
  sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.filepath = OUT + '_meter.exr'; bpy.ops.render.render(write_still=True)
  im = bpy.data.images.load(OUT + '_meter.exr'); px = np.array(im.pixels[:], np.float32).reshape(-1, 4)[:, :3] @ np.array([0.2126, 0.7152, 0.0722]); bpy.data.images.remove(im); os.remove(OUT + '_meter.exr')
  sc.view_settings.exposure = math.log2(0.6 / max(float(np.percentile(px, 99.5)), 1e-6)); sc.render.resolution_x, sc.render.resolution_y = rx, ry
  sc.render.image_settings.file_format = 'PNG'
  sc.render.filepath = OUT + '_' + vname + '.png'; bpy.ops.render.render(write_still=True)
  # star field added after the render (the denoiser wipes one-pixel stars): counts per magnitude follow the real sky,
  # N(<m) ~ 10^(0.48 m), each star a small gaussian spot whose peak falls 2.512x per magnitude
  im = bpy.data.images.load(sc.render.filepath); W_, H_ = im.size; px = np.array(im.pixels[:], np.float32).reshape(H_, W_, 4)
  rs = np.random.default_rng(7 + len(vname)); n_ = int(W_ * H_ / 1100); m = 6 + np.log10(rs.random(n_) * 0.999 + 0.001) / 0.48 + 4
  ys_, xs_ = rs.integers(2, H_ - 2, n_), rs.integers(2, W_ - 2, n_)
  for x_, y_, mg in zip(xs_, ys_, m):
    pk = min(1.0, 0.9 * 2.512 ** (-(mg - 6))); col_ = np.array([1.0, 0.95 + 0.05 * rs.random(), 0.85 + 0.25 * rs.random()])
    for dy in (-1, 0, 1):
      for dx in (-1, 0, 1):
        f_ = pk * math.exp(-(dx * dx + dy * dy) / 0.6); px[y_ + dy, x_ + dx, :3] = 1 - (1 - px[y_ + dy, x_ + dx, :3]) * (1 - f_ * col_)
  im.pixels.foreach_set(px.ravel()); im.filepath_raw = sc.render.filepath; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im); print('COMET_RENDER', vname, flush=True)
print('COMET_RENDER_DONE')
