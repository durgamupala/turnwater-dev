# Car studio shot (Duet b3 car realism round 2, 16 Dec): a car photographed the way car studios do it, as a thin wrapper
# round a prop_shot.py (the render-realism one: RR_* flags). Review shot only; the scored photo shots are unchanged.
#   blender -b -P car_studio.py -- PROP_SHOT.py PROP_BL.glb TEX SKY OUT.png [time] [res] studio
# Why: in prop_shot's studio a dark car read as clay. Its gloss mirrored one big round overhead softbox (a white blob on
# the bonnet) and a soft grey room, so a clear coat had nothing clean to draw; and the studio exposure is fixed for a
# mid-grey prop, so a navy car sat a stop or more too dark. Each fix is its own flag, on by default, 0 = prop_shot as is:
#   CS_STRIPS  two long overhead strip softboxes along the car and a long low strip down each side: the clean highlight
#              lines a car photo shows along the bonnet, roof, shoulder and doors (thin, so the fill light barely changes)
#   CS_ROOM    the room (prop_shot's grey sky, round softbox, fill strip) dimmed to this share (0.15; 0.3 in round 2): car studios keep
#              the walls dark so the clear coat shows dark reflections cut by bright lines; in a light room every panel at a
#              grazing angle mirrors grey-white (the bonnet read as one white patch)
#   CS_RINGS   (round 3) the low strips become two thin bands right round the horizon, so doors, bonnet and roof each
#              mirror two long crisp lines from eye height (0 = round 2's single side strip)
#   CS_GLASS_LIGHT (round 3) the studio light reaches the cabin through the windows: Cycles treats clear glass as opaque
#              to shadow rays, so the seats and dash behind it sat black and every window read as a black slab; here a
#              glass surface lets shadow rays through, tinted by its colour (as a game engine's see-through glass does);
#              camera and reflection rays still see real glass, so the strips still mirror in it
#   CS_PANEL   (round 3) one big overhead softbox with crisp edges, high over the car (above ~37 deg): the glass and roof
#              mirror it as one clean bright shape, the classic car-studio window reflection (0 = strips only)
#   CS_COVE    (round 3) the cove wall is left out of reflections: it stands 12x the car's size behind it, so glass and
#              paint facing away from the lens mirrored a flat lit-grey wall instead of the studio's dark room and strips
#              (the windows read as grey-black slabs). Lens and floor still see the cove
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
    if _on('CS_RINGS'):   # two thin bands right round the horizon (8-11 and 17-20 deg up): every panel seen at a low angle
      # (doors, bonnet, roof from eye height) mirrors them as two long crisp lines, as car studios light it
      side = mul(add(band(za, 0.14, 0.19, 0.004), band(za, 0.29, 0.34, 0.004)), SDx)
    else:
      side = mul(mul(band(za, 0.16, 0.24, 0.006), lenw), SDx)                   # one long low strip down each side
    tot = add(tot, side)
    if _on('CS_PANEL'):   # a big crisp rectangle overhead: the windscreen, rear glass and roof mirror it
      PE_ = float(os.environ.get('CS_PANEL_E', '3.0')) * k_
      pan = mul(mul(band(za, 0.6, 1.0, 0.01), mul(band(sa, -0.5, 0.5, 0.01), band(aa, -0.42, 0.42, 0.01))), PE_)
      tot = add(tot, pan)
    cc = N.new('ShaderNodeCombineColor'); [L.new(tot, cc.inputs[i_]) for i_ in range(3)]
    if src is not None:
      mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'ADD'; mx.inputs['Factor'].default_value = 1.0
      dm = N.new('ShaderNodeMix'); dm.data_type = 'RGBA'; dm.blend_type = 'MULTIPLY'; dm.inputs['Factor'].default_value = 1.0
      RM_ = float(os.environ.get('CS_ROOM', '0.15')); dm.inputs[7].default_value = (RM_, RM_, RM_, 1); L.new(src, dm.inputs[6])
      L.new(dm.outputs[2], mx.inputs[6]); L.new(cc.outputs[0], mx.inputs[7]); L.new(mx.outputs[2], bg.inputs[0])
    else: L.new(cc.outputs[0], bg.inputs[0])
    sun_ = G.get('sun'); SN_ = float(os.environ.get('CS_SUN', '0.2'))
    if sun_ is not None: sun_.data.energy *= SN_   # the hard key from behind lit the up-facing bonnet a stop over the sides
    print('CAR_STUDIO sun x', SN_)
    print('CAR_STUDIO strips over', round(SBx, 2), 'side', round(SDx, 2), 'axis', tuple(round(x_, 2) for x_ in ax))
  if _on('CS_COVE'):
    cv_ = bpy.data.objects.get('studio_cove')
    if cv_ is not None: cv_.visible_glossy = False; cv_.visible_transmission = False; print('CAR_STUDIO cove out of reflections')
  if _on('CS_GLASS_LIGHT'):
    ng_ = 0
    for m_ in {s_.material for o in subj for s_ in o.material_slots if s_.material and s_.material.use_nodes}:
      nt_ = m_.node_tree; out_n = next((n_ for n_ in nt_.nodes if n_.type == 'OUTPUT_MATERIAL' and n_.is_active_output), None)
      if out_n is None or not out_n.inputs['Surface'].links: continue
      b_ = out_n.inputs['Surface'].links[0].from_node
      if b_.type != 'BSDF_PRINCIPLED' or b_.inputs['Transmission Weight'].is_linked or b_.inputs['Transmission Weight'].default_value < 0.5: continue
      lp = nt_.nodes.new('ShaderNodeLightPath'); tr = nt_.nodes.new('ShaderNodeBsdfTransparent'); mx_ = nt_.nodes.new('ShaderNodeMixShader')
      tr.inputs['Color'].default_value = b_.inputs['Base Color'].default_value
      nt_.links.new(lp.outputs['Is Shadow Ray'], mx_.inputs[0]); nt_.links.new(b_.outputs[0], mx_.inputs[1]); nt_.links.new(tr.outputs[0], mx_.inputs[2])
      nt_.links.new(mx_.outputs[0], out_n.inputs['Surface']); ng_ += 1
    print('CAR_STUDIO glass light', ng_, 'materials')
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
