# Car studio shot (Duet b3 car realism round 2, 16 Dec): a car photographed the way car studios do it, as a thin wrapper
# round a prop_shot.py (the render-realism one: RR_* flags). Review shot only; the scored photo shots are unchanged.
#   blender -b -P car_studio.py -- PROP_SHOT.py PROP_BL.glb TEX SKY OUT.png [time] [res] studio
# Why: in prop_shot's studio a dark car read as clay. Its gloss mirrored one big round overhead softbox (a white blob on
# the bonnet) and a soft grey room, so a clear coat had nothing clean to draw; and the studio exposure is fixed for a
# mid-grey prop, so a navy car sat a stop or more too dark. Each fix is its own flag, on by default, 0 = prop_shot as is:
#   CS_STRIPS  two long overhead strip softboxes along the car and a long low strip down each side: the clean highlight
#              lines a car photo shows along the bonnet, roof, shoulder and doors (thin, so the fill light barely changes)
#   CS_ROOM    the room (prop_shot's grey sky, round softbox, fill strip) dimmed to this share (0.3): car studios keep
#              the walls dark so the clear coat shows dark reflections cut by bright lines; in a light room every panel at a
#              grazing angle mirrors grey-white (the bonnet read as one white patch)
#   CS_SUN     prop_shot's hard key lamp scaled to this share (0.2): a car studio lights from soft boxes; the hard key from
#              behind lit the up-facing bonnet far over the sides, which the meter then pushed to white
#   CS_METER   expose for the car, not the room: small preview renders, the car's own pixels (mask from a second preview
#              with only the car, on a transparent film) metered to CS_TARGET (display luma), like a photographer's spot meter
# The hook runs just before prop_shot's final render; prop_shot's code is not changed (its source is exec'd here).
import bpy, sys, os, math
a_ = sys.argv[sys.argv.index('--') + 1:]; PS = a_[0]
sys.argv = [sys.argv[0], '--'] + a_[1:]
def _on(k): return os.environ.get(k, '1') != '0'

def _car_studio_hook(G):
  sc, cam, STUDIO = G['sc'], G['cam'], G.get('STUDIO')
  if not STUDIO: print('CAR_STUDIO skip (not studio)'); return
  g = G['g']; subj = [o for o in bpy.data.objects if o.type == 'MESH' and o != g and not o.get('tw_aux') and not o.hide_render]
  from mathutils import Vector as V
  pts = [o.matrix_world @ V(c_) for o in subj for c_ in o.bound_box]
  lo = V([min(p[i] for p in pts) for i in range(3)]); hi = V([max(p[i] for p in pts) for i in range(3)])
  big = max(subj, key=lambda o: len(o.data.vertices)); d_ = big.dimensions   # the car's own long axis (the shot turns it)
  ax = big.matrix_world.to_3x3() @ (V((1, 0, 0)) if d_.x >= max(d_.y, d_.z) else V((0, 1, 0)) if d_.y >= d_.z else V((0, 0, 1)))
  ax.z = 0; ax = ax.normalized() if ax.length > 1e-6 else V((1, 0, 0)); sd = V((-ax.y, ax.x, 0))
  if _on('CS_STRIPS'):
    nt = sc.world.node_tree; N = nt.nodes; L = nt.links; bg = N['Background']
    src = bg.inputs[0].links[0].from_socket if bg.inputs[0].links else None
    tc = N.new('ShaderNodeTexCoord'); nv = N.new('ShaderNodeVectorMath'); nv.operation = 'NORMALIZE'; L.new(tc.outputs['Generated'], nv.inputs[0])
    def dot(vec):
      d_ = N.new('ShaderNodeVectorMath'); d_.operation = 'DOT_PRODUCT'; d_.inputs[1].default_value = tuple(vec); L.new(nv.outputs[0], d_.inputs[0]); return d_.outputs['Value']
    def band(sock, a, b, soft=0.004):   # 1 inside [a, b], smooth edges
      m1 = N.new('ShaderNodeMapRange'); m1.interpolation_type = 'SMOOTHSTEP'; m1.inputs['From Min'].default_value = a - soft; m1.inputs['From Max'].default_value = a + soft; L.new(sock, m1.inputs['Value'])
      m2 = N.new('ShaderNodeMapRange'); m2.interpolation_type = 'SMOOTHSTEP'; m2.inputs['From Min'].default_value = b + soft; m2.inputs['From Max'].default_value = b - soft; L.new(sock, m2.inputs['Value'])
      mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; L.new(m1.outputs['Result'], mm.inputs[0]); L.new(m2.outputs['Result'], mm.inputs[1]); return mm.outputs[0]
    def mul(x, y):
      mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'
      for i_, v_ in enumerate((x, y)):
        if isinstance(v_, float): mm.inputs[i_].default_value = v_
        else: L.new(v_, mm.inputs[i_])
      return mm.outputs[0]
    def add(x, y):
      mm = N.new('ShaderNodeMath'); mm.operation = 'ADD'; L.new(x, mm.inputs[0]); L.new(y, mm.inputs[1]); return mm.outputs[0]
    k_ = float(G.get('_k', 1.0)); SBx = float(os.environ.get('CS_STRIP_E', '7.0')) * k_; SDx = float(os.environ.get('CS_SIDE_E', '5.0')) * k_
    za, sa, aa = dot((0, 0, 1)), dot(tuple(sd)), dot(tuple(ax))
    lenw = band(aa, -0.62, 0.62, 0.03)   # finite strips: they end before the horizon, as real ones do
    over = mul(band(za, 0.45, 1.0, 0.02), lenw)
    tot = mul(mul(add(band(sa, -0.27, -0.2), band(sa, 0.2, 0.27)), over), SBx)   # two overhead strips either side of the ridge
    side = mul(mul(band(za, 0.16, 0.24, 0.006), lenw), SDx)                     # one long low strip right round the car
    tot = add(tot, side)
    cc = N.new('ShaderNodeCombineColor'); [L.new(tot, cc.inputs[i_]) for i_ in range(3)]
    if src is not None:
      mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'ADD'; mx.inputs['Factor'].default_value = 1.0
      dm = N.new('ShaderNodeMix'); dm.data_type = 'RGBA'; dm.blend_type = 'MULTIPLY'; dm.inputs['Factor'].default_value = 1.0
      RM_ = float(os.environ.get('CS_ROOM', '0.3')); dm.inputs[7].default_value = (RM_, RM_, RM_, 1); L.new(src, dm.inputs[6])
      L.new(dm.outputs[2], mx.inputs[6]); L.new(cc.outputs[0], mx.inputs[7]); L.new(mx.outputs[2], bg.inputs[0])
    else: L.new(cc.outputs[0], bg.inputs[0])
    sun_ = G.get('sun'); SN_ = float(os.environ.get('CS_SUN', '0.2'))
    if sun_ is not None: sun_.data.energy *= SN_   # the hard key from behind lit the up-facing bonnet a stop over the sides
    print('CAR_STUDIO sun x', SN_)
    print('CAR_STUDIO strips over', round(SBx, 2), 'side', round(SDx, 2), 'axis', tuple(round(x_, 2) for x_ in ax))
  if _on('CS_METER'):
    import numpy as np
    out_ = G['OUT']; rx, smp, ex0 = sc.render.resolution_percentage, sc.cycles.samples, sc.view_settings.exposure
    sc.render.resolution_percentage = 25; sc.cycles.samples = 16
    hid = [o for o in bpy.data.objects if o not in subj and o.type in ('MESH', 'CURVE') and not o.hide_render]
    for o in hid: o.hide_render = True
    ft = sc.render.film_transparent; sc.render.film_transparent = True; sc.render.filepath = out_ + '.mask.png'; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(out_ + '.mask.png'); msk = np.array(im.pixels[:], np.float32).reshape(-1, 4)[:, 3] > 0.5; bpy.data.images.remove(im)
    for o in hid: o.hide_render = False
    sc.render.film_transparent = ft; T = float(os.environ.get('CS_TARGET', '0.3')); lum = None
    for _ in range(3):
      sc.render.filepath = out_ + '.cs.png'; bpy.ops.render.render(write_still=True)
      im = bpy.data.images.load(out_ + '.cs.png'); px = np.array(im.pixels[:], np.float32).reshape(-1, 4)[:, :3]; bpy.data.images.remove(im)
      lum = float((px[msk] @ np.array([0.2126, 0.7152, 0.0722])).mean()) if msk.any() else T
      st = max(-1.5, min(1.5, 1.4 * math.log2(T / max(lum, 1e-3))))
      if abs(st) < 0.06: break
      sc.view_settings.exposure += st
    for f_ in (out_ + '.mask.png', out_ + '.cs.png'):
      try: os.remove(f_)
      except OSError: pass
    sc.render.resolution_percentage = rx; sc.cycles.samples = smp
    print('CAR_STUDIO meter car luma', round(lum, 3), 'exposure', round(ex0, 2), '->', round(sc.view_settings.exposure, 2), 'mask px', int(msk.sum()))

src_ = open(PS).read(); key_ = '\nsc.render.filepath = OUT; bpy.ops.render.render(write_still=True)\n'
if src_.count(key_) != 1: raise SystemExit('CAR_STUDIO: final render line not found once in %s' % PS)
src_ = src_.replace(key_, '\n_car_studio_hook(globals())' + key_)
G_ = {'__name__': '__main__', '__file__': os.path.abspath(PS), '_car_studio_hook': _car_studio_hook}
exec(compile(src_, os.path.abspath(PS), 'exec'), G_)
