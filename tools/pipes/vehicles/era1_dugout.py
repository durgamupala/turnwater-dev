# era1_dugout_oak rebuild on CPU (factory review 22 Dec, BLOCK: the image-to-3D bake left the hollow a flat black
# void, the outer hull read as grey speckled granite, and a sawn block + a straight pole floated on the gunwale).
# Same method as props/era1_stone.py (its helpers are imported): procedural high mesh with per-vertex masks -> Blender
# shader detail (procedural nodes, so crackle and grain are baked at texel resolution, not vertex resolution) ->
# decimated low mesh -> Cycles CPU bake (colour x AO, roughness, tangent normal) -> glb (webp + meshopt).
#   hull    : one oak log 4.53 m, beam 0.62 m, 0.43 m high: round-bottomed half log with a flattened belly, blunt
#             rounded ends rising a little (sheer), solid end blocks, walls 4-5 cm, floor 7 cm
#   outside : worked oak (weathered grey-brown, long grain, adze facets) with BARK REMNANTS on the lower flanks
#             (oak bark: deep furrows), radial checks at the ends, mud along the keel
#   inside  : rows of adze scallops cut into the hollowed wood, char from the fire-hollowing in the bottom and lower
#             walls: dark grey-brown with cracked alligator checking and grey ash highlights (albedo >= 0.08, never black)
#   paddle  : a leaf-bladed paddle carved from one piece, lying INSIDE on the floor (no floating block or pole)
# Node layout and extras copied from the shipped glb (era1_dugout_oak root with vehicle/physics/function extras;
# era1_dugout_oak_LOD0-2; glTF frame: length along +x from 0, height +y from 0, beam along -z from 0).
#   python3 era1_dugout.py OUT_DIR ORIG_GLB       (system python, bpy 5.x)
import bpy, bmesh, sys, os, math, json, struct
import numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'props'))
import era1_stone as ES
from era1_stone import fbm, vnoise, mk_obj, vattr, verts_np, normals_np, set_verts, activate, remesh, smooth_verts, make_low, uv_unwrap, bake, game_mat
OUT, ORIG = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
ES.reset(); seed = 5; rnd = np.random.default_rng(seed)
L, B, Hh = 4.53, 0.62, 0.426
WALL, FLOOR = 0.045, 0.07

# ------------------------------------------------------------------ hull as a signed distance on a voxel grid -> mesh
# outer: for station x (0..L), section is a superellipse half: |y/b|^p + |(z - zc)/c|^q <= 1, cut at the gunwale z = g(x)
RL = 0.315                                                                 # log radius (beam 0.63 at the centre line)
def prof(x):
  t = x / L; e = np.minimum(t, 1 - t) / 0.5                                 # 0 at the ends .. 1 mid
  tap = np.clip(e / 0.36, 0, 1) ** 0.55 * (0.97 + 0.03 * e) * (1.04 - 0.08 * t)   # long rounded taper to each end; the log narrows butt -> top
  tap = tap * (1 + 0.015 * np.sin(t * 9.0 + 1.0))                           # a log is not a perfect body of revolution
  zb = 0.10 * np.clip(1 - e / 0.22, 0, 1) ** 2                              # the ends are carved up (rocker)
  g = 0.38 + 0.035 * np.clip(1 - e / 0.3, 0, 1) ** 2 + 0.008 * np.sin(t * 5.0)   # gunwale, a little higher at the ends
  return tap, zb, g
def make_hull_sdf(res):
  xs = np.arange(-0.02, L + 0.02, res); ys = np.arange(-B / 2 - 0.04, B / 2 + 0.04, res); zs = np.arange(-0.02, Hh + 0.04, res)
  X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij')
  tap, zb, g = prof(np.clip(X, 0, L)); zc = 0.28
  rr = np.sqrt(Y ** 2 + (Z - zc) ** 2)
  outer = rr - RL * tap                                                      # the log, round in section
  outer = np.maximum(outer, Z - g)                                           # split off above the heart: gunwale
  outer = np.maximum(outer, zb - Z)                                          # flattened belly, ends carved up
  outer = np.maximum(outer, np.maximum(-X, X - L))
  ri = np.sqrt((Y * 1.05) ** 2 + (Z - zc) ** 2)
  inner = ri - (RL * tap - WALL)
  de = np.minimum(X, L - X)                                                  # distance to the nearer end
  scoop = 0.30 * np.clip(1 - (de - 0.3) / 0.55, 0, 1) ** 2                  # the hollow shoals up toward each end (scooped, no flat end wall)
  inner = np.maximum(inner, zb + FLOOR + scoop - Z)
  inner = np.maximum(inner, 0.3 - de)
  solid = np.maximum(outer, -inner)
  return xs, ys, zs, solid
def mesh_from_sdf(xs, ys, zs, S, name):
  """iso-surface via Blender: points with S<0 become a voxel volume -> we use a cheap trick: build cubes for inside cells
  and voxel-remesh them smooth (no skimage here)"""
  ins = S < 0; res = xs[1] - xs[0]
  # boundary cells only (inside cells with an outside neighbour), as small cubes
  nb = np.zeros_like(ins)
  for ax in range(3):
    for sh in (-1, 1): nb |= ~np.roll(ins, sh, ax)
  cells = np.argwhere(ins & nb)
  V = []; F = []
  cube = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], np.float64) - 0.5
  faces = np.array([[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [2, 3, 7, 6], [1, 2, 6, 5], [0, 4, 7, 3]])
  base = np.stack([xs[cells[:, 0]], ys[cells[:, 1]], zs[cells[:, 2]]], 1)
  Vv = (base[:, None, :] + cube[None] * res * 1.02).reshape(-1, 3); Ff = (faces[None] + 8 * np.arange(len(cells))[:, None, None]).reshape(-1, 4)
  ob = mk_obj(name, Vv, Ff); return ob
xs, ys, zs, S = make_hull_sdf(0.012)
hull = mesh_from_sdf(xs, ys, zs, S, 'hull_hi')
remesh(hull, 0.009); smooth_verts(hull, 6, fac=0.5)
P = verts_np(hull); N = normals_np(hull)
print('HULL hi verts', len(P), 'bbox', P.min(0).round(3), P.max(0).round(3), flush=True)
# masks: inside (the hollow), outside, gunwale top, ends
tp_, zb_, g_ = prof(np.clip(P[:, 0], 0, L)); b_ = RL * tp_
rad_n = np.sqrt(P[:, 1] ** 2 + (P[:, 2] - 0.28) ** 2) / np.maximum(b_, 1e-3)
inside = (rad_n < 0.93) & (P[:, 2] < g_ - 0.008) & (P[:, 2] > zb_ + 0.02)
inside = inside & (P[:, 0] > 0.3) & (P[:, 0] < L - 0.3)
top = (P[:, 2] > g_ - 0.015) & (N[:, 2] > 0.5)
outside = ~inside & ~top
# adze scallops inside: overlapping shallow dishes in rows along the hull, 7 x 5 cm, 3-4 mm deep
# adze scallops inside: irregular overlapping dishes (jittered cells ~6.5 x 4.5 cm, each its own size), 2-3.5 mm deep;
# a regular grid of dishes read as a woven checker in the sun (hall c_top, 22 Dec)
su = P[:, 0] / 0.065; sv = np.arctan2(P[:, 2] - 0.28, P[:, 1]) * 0.30 / 0.045
iu = np.floor(su).astype(np.int64); iv = np.floor(sv).astype(np.int64); best = np.full(len(P), 9.0); bsz = np.ones(len(P))
def h2(a, b, k): x = np.sin(a * 127.1 + b * 311.7 + k * 74.7) * 43758.5453; return x - np.floor(x)
for du in (-1, 0, 1):
  for dv in (-1, 0, 1):
    cu = iu + du; cv = iv + dv; ju = cu + 0.15 + 0.7 * h2(cu, cv, 1); jv = cv + 0.15 + 0.7 * h2(cu, cv, 2); sz = 0.75 + 0.5 * h2(cu, cv, 3)
    d = np.hypot((su - ju) / sz, (sv - jv) / sz); m = d < best; best = np.where(m, d, best); bsz = np.where(m, sz, bsz)
dish = np.clip(1 - best ** 2 / 0.8, 0, 1) * (0.6 + 0.4 * bsz)
P = P - N * (0.0028 * dish * inside)[:, None]
# outside: long adze facets along the grain (shallow flats) + bark remnant patches stand 6-12 mm proud and furrowed
bark = np.clip(fbm(P * np.array([0.35, 1, 1]), 3.0, 3, 11) * 2.4 + 0.1, 0, 1) * outside * (P[:, 2] < g_ - 0.08) * (P[:, 2] > zb_ + 0.04) * (np.abs(N[:, 2]) < 0.8)
bark = np.clip(bark * 3, 0, 1)
furrow = np.clip(np.abs(fbm(P * np.array([0.15, 1, 1]), 22, 2, 12)) * 3, 0, 1)
P = P + N * ((0.006 + 0.006 * furrow) * bark)[:, None]
facet = np.abs(((P[:, 0] * 0.0 + np.arctan2(P[:, 2] - 0.3, P[:, 1]) * 0.33 / 0.05 + 0.2 * fbm(P, 3, 2, 13)) % 1.0) - 0.5)
P = P - N * (0.002 * facet * outside * (1 - bark))[:, None]
set_verts(hull, P); P = verts_np(hull); N = normals_np(hull)
# char: bottom and lower walls of the hollow, patchy (fire-hollowed, then adzed: char left in the low parts)
lowness = np.clip(1 - (P[:, 2] - (zb_ + FLOOR)) / 0.2, 0, 1)
char = np.clip((lowness * 0.8 + fbm(P, 2.5, 3, 21) * 1.5 - 0.55), 0, 1) * inside
endchk = np.clip(1 - np.minimum(P[:, 0], L - P[:, 0]) / 0.45, 0, 1) * outside        # radial checks at the ends
mud = np.clip(1 - (P[:, 2] - zb_) / 0.09, 0, 1) * outside * np.clip(fbm(P, 6, 2, 22) + 0.7, 0, 1)
vattr(hull, 'mask', np.stack([char, bark, mud], 1)); vattr(hull, 'mask2', np.stack([endchk, inside.astype(float), top.astype(float)], 1))
for p_ in hull.data.polygons: p_.use_smooth = True

# ------------------------------------------------------------------ hull hi material: procedural oak, bark, char crackle
def hull_mat():
  m = bpy.data.materials.new('hull_hi'); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']; Ln = nt.links
  def n(t, **kw):
    x = nt.nodes.new(t)
    for k, v in kw.items(): x.inputs[k].default_value = v
    return x
  tc = nt.nodes.new('ShaderNodeTexCoord')
  mk = nt.nodes.new('ShaderNodeAttribute'); mk.attribute_name = 'mask'; sp = nt.nodes.new('ShaderNodeSeparateColor'); Ln.new(mk.outputs['Color'], sp.inputs[0])
  mk2 = nt.nodes.new('ShaderNodeAttribute'); mk2.attribute_name = 'mask2'; sp2 = nt.nodes.new('ShaderNodeSeparateColor'); Ln.new(mk2.outputs['Color'], sp2.inputs[0])
  # oak grain: noise stretched along x (the log), plus fine fibres
  mp = n('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.35, 9, 9); Ln.new(tc.outputs['Object'], mp.inputs['Vector'])
  gr = n('ShaderNodeTexNoise', Scale=3.0, Detail=8.0, Roughness=0.6, Distortion=1.5); Ln.new(mp.outputs['Vector'], gr.inputs['Vector'])
  mp2 = n('ShaderNodeMapping'); mp2.inputs['Scale'].default_value = (1.5, 70, 70); Ln.new(tc.outputs['Object'], mp2.inputs['Vector'])
  fib = n('ShaderNodeTexNoise', Scale=6.0, Detail=4.0); Ln.new(mp2.outputs['Vector'], fib.inputs['Vector'])
  wood_ramp = nt.nodes.new('ShaderNodeValToRGB'); cr = wood_ramp.color_ramp
  cr.elements[0].position = 0.2; cr.elements[0].color = (0.055, 0.048, 0.04, 1); cr.elements[1].position = 0.8; cr.elements[1].color = (0.18, 0.16, 0.135, 1)   # weathered oak, grey-brown (linear)
  mixg = n('ShaderNodeMix'); mixg.data_type = 'FLOAT'; mixg.inputs['Factor'].default_value = 0.35
  Ln.new(gr.outputs['Fac'], mixg.inputs['A']); Ln.new(fib.outputs['Fac'], mixg.inputs['B']); Ln.new(mixg.outputs['Result'], wood_ramp.inputs['Fac'])
  # inside fresher, warmer worked wood
  inner_ramp = nt.nodes.new('ShaderNodeValToRGB'); cr = inner_ramp.color_ramp
  cr.elements[0].position = 0.25; cr.elements[0].color = (0.10, 0.075, 0.052, 1); cr.elements[1].position = 0.8; cr.elements[1].color = (0.23, 0.175, 0.12, 1)
  Ln.new(mixg.outputs['Result'], inner_ramp.inputs['Fac'])
  wood = n('ShaderNodeMix'); wood.data_type = 'RGBA'; Ln.new(sp2.outputs['Green'], wood.inputs['Factor']); Ln.new(wood_ramp.outputs['Color'], wood.inputs['A']); Ln.new(inner_ramp.outputs['Color'], wood.inputs['B'])
  # bark: furrowed oak bark (voronoi elongated along x), dark grey-brown with lighter ridges
  mp3 = n('ShaderNodeMapping'); mp3.inputs['Scale'].default_value = (4, 18, 18); Ln.new(tc.outputs['Object'], mp3.inputs['Vector'])
  vb = nt.nodes.new('ShaderNodeTexVoronoi'); vb.feature = 'DISTANCE_TO_EDGE'; vb.inputs['Scale'].default_value = 1.0; Ln.new(mp3.outputs['Vector'], vb.inputs['Vector'])
  # bark remnants: the CC0 bark_brown_01 scan, box-projected (0.5 m a tile, furrows along the log), darkened/greyed to old oak bark
  mpb = n('ShaderNodeMapping'); mpb.inputs['Scale'].default_value = (2.0, 2.0, 2.0); mpb.inputs['Rotation'].default_value = (0, math.pi / 2, 0)
  Ln.new(tc.outputs['Object'], mpb.inputs['Vector'])
  bimg = nt.nodes.new('ShaderNodeTexImage'); bimg.image = bpy.data.images.load(os.path.join(os.environ.get('BTEX', '/tmp/btex'), 'bark_brown_01_d.jpg')); bimg.projection = 'BOX'; bimg.projection_blend = 0.3
  Ln.new(mpb.outputs['Vector'], bimg.inputs['Vector'])
  bark_ramp = n('ShaderNodeMix'); bark_ramp.data_type = 'RGBA'; bark_ramp.blend_type = 'MULTIPLY'; bark_ramp.inputs['Factor'].default_value = 1.0
  Ln.new(bimg.outputs['Color'], bark_ramp.inputs['A']); bark_ramp.inputs['B'].default_value = (0.42, 0.38, 0.36, 1)
  bark_ramp.outputs['Result'].name
  c1 = n('ShaderNodeMix'); c1.data_type = 'RGBA'; Ln.new(sp.outputs['Green'], c1.inputs['Factor']); Ln.new(wood.outputs['Result'], c1.inputs['A']); Ln.new(bark_ramp.outputs['Result'], c1.inputs['B'])
  # char crackle: alligator checks (voronoi cells ~2.5 cm), cracks dark, blocks dark grey-brown, ash grey on the block tops
  mp4 = n('ShaderNodeMapping'); mp4.inputs['Scale'].default_value = (48, 34, 34); Ln.new(tc.outputs['Object'], mp4.inputs['Vector'])
  vc = nt.nodes.new('ShaderNodeTexVoronoi'); vc.feature = 'DISTANCE_TO_EDGE'; vc.inputs['Scale'].default_value = 1.0; vc.inputs['Randomness'].default_value = 0.8; Ln.new(mp4.outputs['Vector'], vc.inputs['Vector'])
  char_ramp = nt.nodes.new('ShaderNodeValToRGB'); cr = char_ramp.color_ramp
  cr.elements[0].position = 0.0; cr.elements[0].color = (0.02, 0.017, 0.015, 1); cr.elements[1].position = 0.05; cr.elements[1].color = (0.03, 0.026, 0.022, 1)
  e3 = cr.elements.new(0.3); e3.color = (0.042, 0.036, 0.031, 1)       # blocks: dark grey-brown, a little raised
  Ln.new(vc.outputs['Distance'], char_ramp.inputs['Fac'])
  ashn0 = n('ShaderNodeTexNoise', Scale=18.0, Detail=3.0); Ln.new(tc.outputs['Object'], ashn0.inputs['Vector'])
  ashn = n('ShaderNodeMapRange'); ashn.inputs['From Min'].default_value = 0.55; ashn.inputs['From Max'].default_value = 0.7; Ln.new(ashn0.outputs['Fac'], ashn.inputs['Value']); ashn.outputs['Result'].name
  ashn.outputs['Fac'] if False else None
  ashm = n('ShaderNodeMix'); ashm.data_type = 'RGBA'; ashm.blend_type = 'MULTIPLY'; Ln.new(ashn.outputs['Result'], ashm.inputs['Factor']); Ln.new(char_ramp.outputs['Color'], ashm.inputs['A']); ashm.inputs['B'].default_value = (1.9, 1.85, 1.8, 1)
  charf = n('ShaderNodeMapRange'); charf.inputs['From Min'].default_value = 0.3; charf.inputs['From Max'].default_value = 0.75; Ln.new(sp.outputs['Red'], charf.inputs['Value'])
  scf = n('ShaderNodeMapRange'); scf.inputs['From Min'].default_value = 0.08; scf.inputs['From Max'].default_value = 0.4; Ln.new(sp.outputs['Red'], scf.inputs['Value'])
  scm = n('ShaderNodeMix'); scm.data_type = 'RGBA'; scm.blend_type = 'MULTIPLY'; Ln.new(scf.outputs['Result'], scm.inputs['Factor']); Ln.new(c1.outputs['Result'], scm.inputs['A']); scm.inputs['B'].default_value = (0.5, 0.42, 0.36, 1)   # scorched brown fringe round the char
  c2 = n('ShaderNodeMix'); c2.data_type = 'RGBA'; Ln.new(charf.outputs['Result'], c2.inputs['Factor']); Ln.new(scm.outputs['Result'], c2.inputs['A']); Ln.new(ashm.outputs['Result'], c2.inputs['B'])
  # scorched rim between char and wood: browner
  # mud along the keel
  c3 = n('ShaderNodeMix'); c3.data_type = 'RGBA'; Ln.new(sp.outputs['Blue'], c3.inputs['Factor']); Ln.new(c2.outputs['Result'], c3.inputs['A']); c3.inputs['B'].default_value = (0.06, 0.048, 0.035, 1)
  mp5 = n('ShaderNodeMapping'); mp5.inputs['Scale'].default_value = (0.25, 30, 30); Ln.new(tc.outputs['Object'], mp5.inputs['Vector'])
  ck = nt.nodes.new('ShaderNodeTexVoronoi'); ck.feature = 'DISTANCE_TO_EDGE'; ck.inputs['Scale'].default_value = 1.0; Ln.new(mp5.outputs['Vector'], ck.inputs['Vector'])
  ckr = n('ShaderNodeMapRange'); ckr.inputs['From Min'].default_value = 0.0; ckr.inputs['From Max'].default_value = 0.025; Ln.new(ck.outputs['Distance'], ckr.inputs['Value'])
  ckm = n('ShaderNodeTexNoise', Scale=4.0, Detail=2.0); Ln.new(tc.outputs['Object'], ckm.inputs['Vector'])
  ckf = n('ShaderNodeMath'); ckf.operation = 'MULTIPLY'; ivt = n('ShaderNodeMath'); ivt.operation = 'SUBTRACT'; ivt.inputs[0].default_value = 1.0; Ln.new(ckr.outputs['Result'], ivt.inputs[1])
  thr = n('ShaderNodeMapRange'); thr.inputs['From Min'].default_value = 0.5; thr.inputs['From Max'].default_value = 0.62; Ln.new(ckm.outputs['Fac'], thr.inputs['Value'])
  Ln.new(ivt.outputs['Value'], ckf.inputs[0]); Ln.new(thr.outputs['Result'], ckf.inputs[1])
  outm = n('ShaderNodeMath'); outm.operation = 'MULTIPLY'; ivi = n('ShaderNodeMath'); ivi.operation = 'SUBTRACT'; ivi.inputs[0].default_value = 1.0; Ln.new(sp2.outputs['Green'], ivi.inputs[1])
  Ln.new(ckf.outputs['Value'], outm.inputs[0]); Ln.new(ivi.outputs['Value'], outm.inputs[1])
  c4 = n('ShaderNodeMix'); c4.data_type = 'RGBA'; Ln.new(outm.outputs['Value'], c4.inputs['Factor']); Ln.new(c3.outputs['Result'], c4.inputs['A']); c4.inputs['B'].default_value = (0.015, 0.012, 0.01, 1)   # drying checks
  Ln.new(c4.outputs['Result'], bs.inputs['Base Color'])
  # roughness: matte everywhere
  bs.inputs['Roughness'].default_value = 0.9
  # bump: grain + bark furrows + char cracks
  bmp = n('ShaderNodeBump', Strength=0.6, Distance=0.002); Ln.new(mixg.outputs['Result'], bmp.inputs['Height'])
  bmp2 = n('ShaderNodeBump', Strength=1.0, Distance=0.006); Ln.new(bimg.outputs['Color'], bmp2.inputs['Height']); Ln.new(bmp.outputs['Normal'], bmp2.inputs['Normal'])
  bmp3 = n('ShaderNodeBump', Strength=0.45, Distance=0.0015); Ln.new(vc.outputs['Distance'], bmp3.inputs['Height']); Ln.new(bmp.outputs['Normal'], bmp3.inputs['Normal'])
  nm = n('ShaderNodeMix'); nm.data_type = 'VECTOR'; Ln.new(sp.outputs['Green'], nm.inputs['Factor']); Ln.new(bmp.outputs['Normal'], nm.inputs['A']); Ln.new(bmp2.outputs['Normal'], nm.inputs['B'])
  nm2 = n('ShaderNodeMix'); nm2.data_type = 'VECTOR'; Ln.new(charf.outputs['Result'], nm2.inputs['Factor']); Ln.new(nm.outputs['Result'], nm2.inputs['A']); Ln.new(bmp3.outputs['Normal'], nm2.inputs['B'])
  Ln.new(nm2.outputs['Result'], bs.inputs['Normal'])
  return m
hull.data.materials.append(hull_mat())

# ------------------------------------------------------------------ paddle lying inside, on the floor
def floor_z(x, y):
  hit = bvh.ray_cast(Vector((x, y, 1.0)), Vector((0, 0, -1)))
  return hit[0].z if hit[0] is not None else 0.0
from mathutils.bvhtree import BVHTree
bvh = BVHTree.FromObject(hull, bpy.context.evaluated_depsgraph_get())
PL = 1.55; NU, NV = 60, 10; px0, py0, ang = 1.05, -0.06, 0.06
bm = bmesh.new(); rows = []
for i in range(NU + 1):
  s = i / NU; x = s * PL
  if s < 0.62: w = 0.017 + 0.006 * math.exp(-((s - 0.02) / 0.03) ** 2); th = 0.016          # shaft, small knob at the grip end
  else:
    t = (s - 0.62) / 0.38; w = 0.022 + 0.068 * math.sin(math.pi * min(1, t * 1.05)) ** 0.8 * (1 - 0.25 * t); th = 0.016 * (1 - 0.6 * t) + 0.006
  ring = []
  for k in range(NV):
    a = 2 * math.pi * k / NV; yy = math.cos(a) * w; zz = math.sin(a) * th * (1 if s < 0.62 else 0.6) * (1 - 0.6 * abs(math.cos(a)) ** 3 if s >= 0.62 else 1)
    ring.append(bm.verts.new(Vector((x, yy, zz))))
  rows.append(ring)
for i in range(NU):
  for k in range(NV): bm.faces.new((rows[i][k], rows[i][(k + 1) % NV], rows[i + 1][(k + 1) % NV], rows[i + 1][k]))
c0 = bm.verts.new(Vector((-0.004, 0, 0))); c1_ = bm.verts.new(Vector((PL + 0.004, 0, 0)))
for k in range(NV): bm.faces.new((rows[0][(k + 1) % NV], rows[0][k], c0)); bm.faces.new((rows[-1][k], rows[-1][(k + 1) % NV], c1_))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new('paddle_hi'); bm.to_mesh(me); bm.free(); pad = bpy.data.objects.new('paddle_hi', me); bpy.context.scene.collection.objects.link(pad)
Pp = verts_np(pad); ca, sa = math.cos(ang), math.sin(ang)
Pp = np.stack([px0 + Pp[:, 0] * ca - Pp[:, 1] * sa, py0 + Pp[:, 0] * sa + Pp[:, 1] * ca, Pp[:, 2]], 1)
# lie on the hollow floor: each vertex follows the floor under it (blade flat, shaft straight-ish), lowest point touching
fz = np.array([floor_z(x, y) for x, y in Pp[:, :2]])
ctr = np.array([floor_z(x, py0 + (x - px0) * sa / ca) for x in Pp[:, 0]])
Pp[:, 2] = Pp[:, 2] + ctr + 0.0
need = np.max(fz - (Pp[:, 2])); Pp[:, 2] += need + 0.0015; set_verts(pad, Pp)
vattr(pad, 'col', np.tile(np.array((0.11, 0.08, 0.052)), (len(Pp), 1)) * (0.85 + 0.3 * (fbm(Pp * np.array([0.5, 10, 10]), 8, 3, 30)[:, None] * 0.5 + 0.5)))
vattr(pad, 'rgh', np.full(len(Pp), 0.82)); pad.data.materials.append(ES.hi_mat('paddle_hi', None, 0.01, 'noise', 0.0003))
for p_ in pad.data.polygons: p_.use_smooth = True
print('PADDLE lift', round(float(need), 4), flush=True)

# ------------------------------------------------------------------ low, bake, export with the shipped node layout
lo_h = make_low(hull, 21000, 'hull_low'); lo_p = make_low(pad, 1200, 'pad_low')
activate(lo_h); lo_p.select_set(True); bpy.ops.object.join(); lo = bpy.context.view_layer.objects.active; uv_unwrap(lo, 0.002)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, margin=0.003); bpy.ops.object.mode_set(mode='OBJECT')   # smart_project left 30 % of the atlas empty
col, rough, nrm = bake([hull, pad], lo, 2048, 0.012, 'era1_dugout_oak', ao_mix=0.22)   # the game shades the hollow itself; a strong baked AO made it a black void again
col = np.maximum(col, 0.012)                                               # (linear) no black bake texels: char floor >= ~0.1 sRGB
m = game_mat('dugout oak char bark matte', OUT, col, rough, nrm); lo.data.materials.clear(); lo.data.materials.append(m)
bpy.data.objects.remove(hull); bpy.data.objects.remove(pad)
# frame: Blender x = length, Blender y = beam (centre 0), z up -> glTF (x, z, -y). Shipped: x 0..L, y 0..H, z -B..0
Pl = verts_np(lo); Pl[:, 1] += B / 2 + (Pl[:, 1].max() - Pl[:, 1].min() - B) / 2 * 0; Pl[:, 1] -= Pl[:, 1].min() - 0.0; Pl[:, 1] = Pl[:, 1]   # beam 0..B
Pl[:, 2] -= Pl[:, 2].min(); Pl[:, 0] -= Pl[:, 0].min(); set_verts(lo, Pl)
lods = ES.lod_chain(lo, 'era1_dugout_oak', (0.4, 0.14))
b = open(ORIG, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + jl])
ex = [n for n in j['nodes'] if n.get('name') == 'era1_dugout_oak'][0].get('extras', {})
root = bpy.data.objects.new('era1_dugout_oak', None); bpy.context.scene.collection.objects.link(root)
for k, v in ex.items(): root[k] = v
for o in lods: o.parent = root
ES.export([root], 'era1_dugout_oak', None, os.path.join(OUT, 'era1_dugout_oak.glb'), root_obj=(root, ex.get('tw')) if 'tw' in ex else (root, None))
print('DUGOUT dims', [round(x, 3) for x in lods[0].dimensions])
