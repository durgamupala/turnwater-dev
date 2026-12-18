# Build-design -> glb (minds pipeline). Every part of the design becomes real geometry at its size and place, every
# joint gets the fastener it names (hex bolts with nuts, pins, rivets, pegs, hinge pins, cord lashings, solder beads),
# and every surface gets a photo-scanned material graded to the stuff's real colour (looks.json). Nothing here
# decides what the thing is: the invention engine designed it and physics_gate.py has already judged that it works.
#   blender -b -P build.py -- DESIGN.json OUT.glb [--preview OUT.png] [--gate GATE.json]
#   python (with the bpy module) build.py DESIGN.json OUT.glb ...
# Output: one node per part (name = part id, extras tw {part, stuff}), fasteners under their joint's name, moving parts
# pivot at their hinge, root extras tw {kind: 'invention', design, uses, moves, nets, physics}.
import sys, os, json, math
import bpy, bmesh, mathutils
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import shapes as S
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
D = json.load(open(a[0])); OUT = a[1]
PREVIEW = a[a.index('--preview') + 1] if '--preview' in a else None
GATE = json.load(open(a[a.index('--gate') + 1])) if '--gate' in a else None
LOOKS = json.load(open(os.path.join(HERE, 'looks.json')))
TEXDIR = os.path.join(os.path.dirname(os.path.abspath(OUT)), 'tex'); os.makedirs(TEXDIR, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
MATS = {}


# ------------------------------------------------------------------ materials
def scan_path(scan, suffix):
  for d in LOOKS['scan_dirs']:
    p = os.path.normpath(os.path.join(HERE, d, scan + suffix))
    if os.path.exists(p): return p
  return None


def graded(scan, target, contrast, tag):
  """The scan made grey, its detail scaled by contrast around its mean, then scaled to the target mean linear albedo."""
  from PIL import Image
  import hashlib   # the grade is in the name: a looks.json change must not reuse an old grade (13 Dec: it silently did)
  h = hashlib.sha1(json.dumps([scan, [round(float(c), 4) for c in target], round(float(contrast), 3)]).encode()).hexdigest()[:8]
  out = os.path.join(TEXDIR, '%s_%s_%s_d.png' % (tag, scan, h))
  if os.path.exists(out): return out
  im = np.asarray(Image.open(scan_path(scan, '_d.webp')).convert('RGB'), np.float32) / 255
  lin = np.where(im <= 0.04045, im / 12.92, ((im + 0.055) / 1.055) ** 2.4)
  lum = lin @ np.array([0.2126, 0.7152, 0.0722], np.float32); m = float(lum.mean())
  rel = 1 + contrast * (lum / max(m, 1e-4) - 1)
  col = np.clip(rel[..., None] * np.asarray(target, np.float32)[None, None], 0, 1)
  srgb = np.where(col <= 0.0031308, col * 12.92, 1.055 * col ** (1 / 2.4) - 0.055)
  Image.fromarray((srgb * 255 + 0.5).astype(np.uint8)).save(out)   # native scan size (2k): a 1k grade gave 4x upsampled texels in 10 cm close-ups of logs (fire relay, CPU 13 Dec)
  return out



def insul(m):
  """The thread over a covered wire, as its own material named '<stuff>_insul': weathering names its per-part copy
  '<material>_<part>_wx', and a part called 'wire_*' then reads as bare metal to qa/glb_audit (pod minds8a, 12 Dec)."""
  n = m.name + '_insul'
  return bpy.data.materials.get(n) or _named_copy(m, n)


def _named_copy(m, n):
  c = m.copy(); c.name = n; return c

def material(stuff, finish=None):
  key = stuff + ('|' + finish if finish else '')
  if key in MATS: return MATS[key]
  L = LOOKS['looks'].get(stuff)
  if L is None: raise SystemExit('BUILD_FAIL no look for stuff %s: add it to looks.json' % stuff)
  if finish == 'corroded':   # iron eaten by an electrolyte (a cell's anode): a crust of iron oxide-hydroxide, the ochre
    O = LOOKS['looks']['ochre']   # look (goethite's orange-brown); rust is not metal. NOT rusty_metal_02's raw colour: that scan is white paint
    L = dict(L, scan=O['scan'], albedo=O['albedo'], metal=0.0, rough=0.9, contrast=0.4, name=L.get('name', stuff) + ' corroded')
  if finish == 'tarnished':   # cuprite (Cu2O) skin: reflectance falls most in the blue (darker, redder), the surface less smooth
    tgt = L.get('albedo'); L = dict(L, rough=max(L.get('rough', 0.4), 0.6), contrast=max(L.get('contrast', 0.2), 0.35), name=L.get('name', stuff) + ' tarnished')
    if tgt == 'f0':
      import materials as MM
      L['albedo'] = [c * L.get('dim', 1.0) * k for c, k in zip(MM.get(stuff)['f0_rgb'], (0.54, 0.50, 0.51))]
  if finish == 'raw':   # the scan as captured (its own colour, ungraded): the real-material CONTROL that pod_gates.sh
    L = dict(L, albedo=None, contrast=1.0, name=L.get('name', stuff) + ' raw scan')   # renders through the same crops as the build
  if finish == 'polished':   # ground and rubbed bright (a mirror): smooth, the scan's wear kept faint
    L = dict(L, rough=0.08, contrast=min(0.15, L.get('contrast', 1.0)), name=L.get('name', stuff) + ' polished')
  m = bpy.data.materials.new(L.get('name', stuff)); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
  b.inputs['Roughness'].default_value = L.get('rough', 0.7); b.inputs['Metallic'].default_value = L.get('metal', 0.0)
  if L.get('clear'):
    b.inputs['Base Color'].default_value = (*L['albedo'], 1); b.inputs['Transmission Weight'].default_value = 1.0
    b.inputs['IOR'].default_value = L.get('ior', 1.5)
  else:
    tgt = L.get('albedo')
    if tgt == 'f0':
      import materials as MM
      f0 = MM.get(stuff)['f0_rgb']; tgt = [c * L.get('dim', 1.0) for c in f0]
    if tgt is None: dpath = scan_path(L['scan'], '_d.webp')
    else: dpath = graded(L['scan'], tgt, L.get('contrast', 1.0), key.replace('|', '_'))
    td = nt.nodes.new('ShaderNodeTexImage'); td.image = bpy.data.images.load(dpath); nt.links.new(td.outputs[0], b.inputs['Base Color'])
    npath = scan_path(L['scan'], '_n.webp')
    if npath and L.get('contrast', 1.0) > 0.2:
      tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(npath); tn.image.colorspace_settings.name = 'Non-Color'
      nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = L.get('normal', 0.8 * min(1.0, L.get('contrast', 1.0)))   # look 'normal': relief strength (glTF normalTexture.scale)
      nt.links.new(tn.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
  if not L.get('metal') and not L.get('clear'):
    b.inputs['Specular IOR Level'].default_value = 0.15     # dry stuff: low sheen (LESSONS: tops went white)
  m['tile_m'] = L.get('tile_m', 1.0); MATS[key] = m; return m


def box_uv(bm, tile, round_=False):
  # round_ (shapes turned about local z: cylinders, tubes, rings, discs, cones): side faces get a cylinder wrap
  # (u = arc length, v = height) so the grain runs round unbroken. Box projection switched axis every 90 deg and drew
  # four vertical seams down a pot wall (13 Dec CPU pre-check: tally store crops read as render, z -4 vs control -2).
  import math
  uv = bm.loops.layers.uv.verify()
  for f in bm.faces:
    n = f.normal
    if round_ and abs(n.z) < 0.7:
      us = []
      for l in f.loops:
        co = l.vert.co; a = math.atan2(co.y, co.x); r = math.hypot(co.x, co.y)
        if us and a - us[0][0] > math.pi: a -= 2 * math.pi   # one face never straddles the wrap
        elif us and us[0][0] - a > math.pi: a += 2 * math.pi
        us.append((a, r, co.z))
      rm = max(sum(r for _, r, _ in us) / len(us), 1e-4)
      for l, (a, r, z) in zip(f.loops, us): l[uv].uv = (a * rm / tile, z / tile)
      continue
    ax = max(range(3), key=lambda i: abs(n[i])); u, v = [i for i in range(3) if i != ax]
    for l in f.loops: l[uv].uv = (l.vert.co[u] / tile, l.vert.co[v] / tile)


# ------------------------------------------------------------------ geometry
def lathe(bm, prof, seg):
  """Profile [(r, z)...] (open polyline from axis to axis or a closed ring) spun about z."""
  rings = []
  for r, z in prof:
    if r < 1e-7: rings.append([bm.verts.new((0, 0, z))])
    else: rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
  closed = len(rings[0]) > 1 and len(rings[-1]) > 1
  pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
  for A, B in pairs:
    for i in range(seg):
      j = (i + 1) % seg
      if len(A) == 1: bm.faces.new((A[0], B[i], B[j]))
      elif len(B) == 1: bm.faces.new((A[i], A[j], B[0]))
      else: bm.faces.new((A[i], A[j], B[j], B[i]))


def seg_for(r): return int(min(96, max(16, 2 * math.pi * r / 0.004)))


def bevel(prof_r, prof_z, r, h, e):
  return prof_r, prof_z


def _kind(stuff):
  try:
    import materials as _M; return _M.get(stuff).get('kind')
  except Exception: return None

def log_shape(bm, d, seed):
  """A pole or log is never a lathe-perfect cylinder (13 Dec CPU pre-check: fire relay log crib read as a render, z -5
  vs the same scan on a slab -1.2): slow swell and taper along the length, a little ovality, and fine knobbly relief.
  Inward only (radius x 0.95..1.0), so a log never grows into the logs or pegs it touches."""
  import math, random
  rnd = random.Random(seed); r, h = d['r'], d['h']
  ph = [rnd.uniform(0, 6.283) for _ in range(6)]; k1 = rnd.uniform(0.7, 1.4); k2 = rnd.uniform(2.0, 3.5)
  for v in bm.verts:
    rr = math.hypot(v.co.x, v.co.y)
    if rr < 0.5 * r: continue
    t = (v.co.z / h + 0.5); a = math.atan2(v.co.y, v.co.x)
    w = (0.5 + 0.5 * math.sin(6.283 * k1 * t + ph[0])) * 0.022 + (0.5 + 0.5 * math.sin(6.283 * k2 * t + ph[1])) * 0.01 \
        + (0.5 + 0.5 * math.cos(2 * a + ph[2])) * 0.012 + (0.5 + 0.5 * math.sin(3 * a + 6.283 * 4 * t + ph[3])) * 0.006
    f = 1 - w   # 0.95..1.0
    v.co.x *= f; v.co.y *= f

def make_shape(kind, d, name):
  bm = bmesh.new()
  if kind in ('box', 'plate', 'sheet'):
    bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(d['x'], d['y'], d['z']), verts=bm.verts)
    e = min(0.003, 0.08 * min(d['x'], d['y'], d['z']))
    if e > 2e-4: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=e, segments=2, affect='EDGES', profile=0.5)
  elif kind in ('cylinder', 'disc'):
    r, h = d['r'], d['h']; e = min(0.002, 0.1 * min(r, h))
    mid = [(r, -h / 2 + e + (h - 2 * e) * k / 16) for k in range(1, 16)] if d.get('_log') else []   # rings for log_shape
    lathe(bm, [(0, -h / 2), (r - e, -h / 2), (r, -h / 2 + e)] + mid + [(r, h / 2 - e), (r - e, h / 2), (0, h / 2)], seg_for(r))
  elif kind in ('tube', 'ring'):
    ro, ri, h = d['r_out'], d['r_in'], d['h']
    e = min(0.002, 0.25 * (ro - ri), 0.1 * h)   # eased rims: no knife edges (a thrown pot's lip is rounded)
    lathe(bm, [(ri + e, -h / 2), (ro - e, -h / 2), (ro, -h / 2 + e), (ro, h / 2 - e), (ro - e, h / 2), (ri + e, h / 2), (ri, h / 2 - e), (ri, -h / 2 + e)], seg_for(ro))
  elif kind == 'sphere':
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=d['r'])
  elif kind == 'cone':
    lathe(bm, [(0, -d['h'] / 2), (d['r1'], -d['h'] / 2), (d['r2'], d['h'] / 2), (0, d['h'] / 2)], seg_for(max(d['r1'], d['r2'])))
  elif kind == 'lens':
    r, t = d['r'], d['t']; prof = []
    for sgn, R in ((-1, d.get('R2')), (1, d.get('R1'))):
      pts = []
      for i in range(17):
        rr = r * i / 16
        z = sgn * t / 2 if R is None else sgn * (t / 2 - R + math.sqrt(max(R * R - rr * rr, 0)))
        pts.append((rr, z))
      prof += pts if sgn < 0 else pts[::-1]
    lathe(bm, prof, 64)
  elif kind == 'gear':
    r, h, n = d['r'], d['h'], d['teeth']; m = 2 * r / n; ra, rf = r + m, r - 1.25 * m; ring = []
    for i in range(n):
      a0 = 2 * math.pi * i / n; w = 2 * math.pi / n
      for frac, rr in ((0.0, rf), (0.15, rf), (0.3, ra), (0.5, ra), (0.65, rf), (1.0, rf)):
        if frac == 1.0: continue
        ring.append((rr * math.cos(a0 + frac * w), rr * math.sin(a0 + frac * w)))
    bot = [bm.verts.new((x, y, -h / 2)) for x, y in ring]; top = [bm.verts.new((x, y, h / 2)) for x, y in ring]
    bm.faces.new(bot[::-1]); bm.faces.new(top)
    for i in range(len(ring)):
      j = (i + 1) % len(ring); bm.faces.new((bot[i], bot[j], top[j], top[i]))
  elif kind == 'coil':
    ri, ro = S.winding(d); L = d['pitch'] * d['turns']
    lathe(bm, [(ri, -L / 2), (ro - d['r_wire'], -L / 2), (ro - d['r_wire'], L / 2), (ri, L / 2)], 64)
  elif kind != 'rod_path':
    raise SystemExit('BUILD_FAIL shape %s not buildable' % kind)
  if kind in ('rod_path', 'coil'):     # the wire itself (for a winding: its outer layer, so the turns show)
    pts = S.path_points('rod_path', d) if kind == 'rod_path' else None
    rw = d['r'] if kind == 'rod_path' else S.wire_r(d)   # a covered winding shows its thread
    if kind == 'coil':
      ro = S.winding(d)[1]; L = d['pitch'] * d['turns']; n = int(d['turns'] * 16) + 1
      t = np.linspace(0, d['turns'] * 2 * math.pi, n); pts = np.stack([ro * np.cos(t), ro * np.sin(t), -L / 2 + L * t / t[-1]], 1)
    cu = bpy.data.curves.new(name + '_c', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = rw; cu.bevel_resolution = 2; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (*p, 1)
    co = bpy.data.objects.new(name + '_c', cu); bpy.context.collection.objects.link(co)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(co.evaluated_get(dg)); bpy.data.objects.remove(co)
    bm.from_mesh(me)
    if kind == 'rod_path':   # rounded ends, as the physics gate's capsule: a pole's foot meets the ground where the gate says it does
      for p in (pts[0], pts[-1]):
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=6, radius=rw, matrix=mathutils.Matrix.Translation(mathutils.Vector([float(v) for v in p])))
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])   # lathe/extrude order can leave closed shells inside out (glass then refracts wrong)
  me = bpy.data.meshes.new(name); bm.normal_update(); return bm, me


def place(obj, at, rot):
  obj.location = at; obj.rotation_euler = [math.radians(v) for v in (rot or (0, 0, 0))]


# ------------------------------------------------------------------ fasteners
def cyl_between(name, p0, p1, r, seg=16, hexa=False):
  bm = bmesh.new(); L = float(np.linalg.norm(p1 - p0))
  bmesh.ops.create_cone(bm, cap_ends=True, segments=6 if hexa else seg, radius1=r, radius2=r, depth=L)
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
  ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
  z = mathutils.Vector((p1 - p0) / max(L, 1e-9)); ob.location = mathutils.Vector((p0 + p1) / 2)
  ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = z.to_track_quat('Z', 'Y'); return ob


def dome(name, c, axis, r):
  bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=r)
  bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -1e-6], context='VERTS')
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
  ob.location = mathutils.Vector(c); ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = mathutils.Vector(axis).to_track_quat('Z', 'Y'); ob.scale = (1, 1, 0.6); return ob


def through_span(j, parts):
  f = j['fastener']; ax = np.asarray(j.get('axis', (0, 0, 1)), float); ax /= np.linalg.norm(ax); at = np.asarray(j['at'], float)
  span = 1.0; t = np.linspace(-span, span, 4001); line = at[None] + t[:, None] * ax[None]
  inside = np.zeros(len(t), bool)
  for q in f.get('through', [j['a'], j['b']]): inside |= parts[q].sdf(line) < 0
  if not inside.any(): return at, at, ax
  return at + ax * t[inside].min(), at + ax * t[inside].max(), ax


def fastener(j, parts, root):
  k = j['kind']; f = j.get('fastener') or {}; obs = []
  if k in ('pin', 'bolt', 'rivet', 'peg', 'hinge'):
    p0, p1, ax = through_span(j, parts); d = f['d_m']; m = material(f['material'])
    if k == 'bolt':
      obs.append(cyl_between(j['id'] + '_shank', p0 - ax * 0.0, p1 + ax * 0.8 * d, d / 2))
      obs.append(cyl_between(j['id'] + '_head', p0 - ax * 0.7 * d, p0, 0.9 * d, hexa=True))
      obs.append(cyl_between(j['id'] + '_nut', p1, p1 + ax * 0.8 * d, 0.9 * d, hexa=True))
    elif k == 'rivet':
      obs.append(cyl_between(j['id'] + '_shank', p0, p1, d / 2)); obs.append(dome(j['id'] + '_head', p0, -ax, 0.9 * d)); obs.append(dome(j['id'] + '_tail', p1, ax, 0.9 * d))
    elif k == 'hinge' and f.get('through'):     # a wheel on its own axle: show a collar washer on top
      obs.append(cyl_between(j['id'] + '_collar', p1, p1 + ax * 0.002, 0.8 * d))
    else:
      proud = 0.3 * d if k == 'peg' else 0.12 * d
      obs.append(cyl_between(j['id'] + '_pin', p0 - ax * proud, p1 + ax * proud, d / 2))
      if k == 'hinge': obs.append(cyl_between(j['id'] + '_head', p0 - ax * proud - ax * 0.4 * d, p0 - ax * proud, 0.8 * d))
    for o in obs: o.data.materials.append(m)
  elif k == 'lash':
    P = parts[j['a']]; m = material(f['material']); d = f['d_m']; wr = f.get('wraps', 6)
    ax = P.R[:, 2] if P.kind in ('cylinder', 'tube', 'disc', 'ring', 'rod_path') else P.R[:, 0]
    r = (P.d.get('r') or P.d.get('r_out') or 0.5 * min(P.d.get('y', 0.02), P.d.get('z', 0.02))) + d / 2
    at = np.asarray(j['at'], float); t0 = float((at - P.at) @ ax)
    span = float((P.hi - P.lo) @ np.abs(ax)) / 2; half = wr / 2 * d * 1.05   # keep the whole binding on the part (never below the ground)
    if span > half: t0 = min(max(t0, -span + half), span - half)
    c0 = P.at + ax * t0
    if P.kind == 'tube' and P.d['h'] <= 2 * (P.d['r_out'] - P.d['r_in']):   # an eye or ring: the cord goes through the hole
      # and round the bar where it is tied, not round the whole ring (12 Dec close-up: guys looked bound round the eye)
      ax_r = P.R[:, 2] / np.linalg.norm(P.R[:, 2]); rad = (at - P.at) - ((at - P.at) @ ax_r) * ax_r
      rad = rad / max(np.linalg.norm(rad), 1e-9); rm = (P.d['r_out'] + P.d['r_in']) / 2
      c0 = P.at + rad * rm; ax = np.cross(ax_r, rad); r = max((P.d['r_out'] - P.d['r_in']), P.d['h']) / 2 + d / 2
    if P.kind == 'rod_path':   # a rod laid along points: bind round the segment nearest the joint (12 Dec: wraps sat at the
      # origin, hidden inside whatever stood there, for every brace, guy and thong given in absolute points)
      pts = S.path_points(P.kind, P.d) @ P.R.T + P.at; best = None
      for i_ in range(len(pts) - 1):
        a_, b_ = pts[i_], pts[i_ + 1]; L_ = float(np.linalg.norm(b_ - a_))
        if L_ < 1e-9: continue
        u_ = (b_ - a_) / L_; t_ = min(max(float((at - a_) @ u_), half), max(half, L_ - half))
        q_ = a_ + u_ * t_; dd_ = float(np.linalg.norm(at - q_))
        if best is None or dd_ < best[0]: best = (dd_, u_, q_)
      if best is not None: ax, c0 = best[1], best[2]
    for i in range(wr):
      bm = bmesh.new(); seg = 24; R2 = r
      vs = []
      for s in range(seg):
        a_ = 2 * math.pi * s / seg; vs.append(np.array([R2 * math.cos(a_), R2 * math.sin(a_), 0.0]))
      cu = bpy.data.curves.new('lash', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = d / 2; cu.bevel_resolution = 1
      sp = cu.splines.new('POLY'); sp.points.add(seg - 1); sp.use_cyclic_u = True
      for s, v in enumerate(vs): sp.points[s].co = (*v, 1)
      co = bpy.data.objects.new(j['id'] + '_wrap%d' % i, cu); bpy.context.collection.objects.link(co)
      co.location = mathutils.Vector(c0 + ax * (i - wr / 2 + 0.5) * d * 1.05); co.rotation_mode = 'QUATERNION'
      co.rotation_quaternion = mathutils.Vector(ax).to_track_quat('Z', 'Y'); co.data.materials.append(m); obs.append(co); bm.free()
  elif k == 'solder':
    m = material(f.get('material', 'tin')); ob = dome(j['id'] + '_bead', np.asarray(j['at'], float), (0, 0, 1), 0.0025); ob.data.materials.append(m); obs.append(ob)
  for o in obs: o.parent = root; o['tw'] = json.dumps({'fastener': j['id'], 'joint': k})
  return obs


# ------------------------------------------------------------------ assemble
root = bpy.data.objects.new(D['id'], None); bpy.context.collection.objects.link(root)
parts = {}; objs = {}
hinge_at = {}
for j in D.get('joints', []):
  if j['kind'] == 'hinge': hinge_at.setdefault(j['a'], np.asarray(j['at'], float))
moving = {mv['part']: mv for mv in D.get('moves', [])}
anodes = {c['anode'] for n in D.get('nets', []) for c in n.get('cells', [])}   # a cell's anode dissolves: iron ones rust
for p in D['parts']:
  fin = p.get('finish') or ('corroded' if p['id'] in anodes and p['material'] in ('iron', 'steel') else None)
  # copper and its alloys in air grow a cuprite skin within weeks: dull reddish brown, not the pink-white of fresh metal
  # (12 Dec close-up: a ground-station earth plate read near white under the sky). 'bright' keeps fresh metal.
  if fin is None and p['material'] in ('copper', 'bronze', 'brass'): fin = 'tarnished'
  if fin == 'bright': fin = None
  P = S.Part(p); parts[p['id']] = P; m = material(p['material'], fin); dd = P.d
  cov = p.get('covered')
  if cov and P.kind == 'rod_path':   # a wire wound over with thread (cotton-covered hook-up wire): the thread is what shows
    m = insul(material(cov['material'])); dd = dict(P.d, r=P.d['r'] + cov.get('t_m', 0.0003))
  elif cov and P.kind == 'coil':     # a winding of covered magnet wire: the thread shows (P.d carries cover_t for its size)
    m = insul(material(cov['material']))
  if p.get('role') == 'coating' and P.kind == 'tube' and P.d['r_out'] - P.d['r_in'] < 0.0012:
    # a paint coat 20-200 um thick sits within a mm of the host's face: drawn that close it z-fights in the game and renders
    # black in Cycles (qa/coincident.py). Drawn 1.2 mm proud; the gate weighs the coat at its real thickness.
    dd = dict(P.d, r_out=P.d['r_in'] + 0.0012)
  islog = P.kind == 'cylinder' and dd['h'] > 4 * dd['r'] and _kind(p['material']) in ('wood', 'plant')
  if islog: dd = dict(dd, _log=True)
  bm, me = make_shape(P.kind, dd, p['id'])
  if islog: log_shape(bm, dd, p['id'])
  box_uv(bm, m['tile_m'], P.kind in ('cylinder', 'tube', 'ring', 'disc', 'cone')); bm.to_mesh(me); bm.free()
  for poly in me.polygons: poly.use_smooth = P.kind not in ('box', 'plate', 'sheet', 'gear')
  ob = bpy.data.objects.new(p['id'], me); bpy.context.collection.objects.link(ob); me.materials.append(m)
  place(ob, P.at, p.get('rot'))
  if p['id'] in moving and p['id'] in hinge_at:   # pivot where it turns
    bpy.context.view_layer.update()               # matrix_world is stale until the depsgraph updates
    piv = mathutils.Vector(hinge_at[p['id']]); off = ob.matrix_world.inverted() @ piv
    me.transform(mathutils.Matrix.Translation(-off)); ob.matrix_world = ob.matrix_world @ mathutils.Matrix.Translation(off)
  ob.parent = root; info = {'part': p['id'], 'stuff': p['material']}
  if p['id'] in moving: info['move'] = moving[p['id']]
  ob['tw'] = json.dumps(info); objs[p['id']] = ob
fobs = {j['id']: fastener(j, parts, root) for j in D.get('joints', [])}


# ------------------------------------------------------------------ real holes and sockets (qa/world_rules: no solid inside another)
CUT_KINDS = ('pin', 'bolt', 'rivet', 'peg', 'hinge', 'press', 'thread', 'wedge', 'mortar', 'fused')
def cut(target, cutters):
  """Boolean-subtract the cutters from a part's mesh, baked in (a drilled hole, a socket, liquid pushed aside)."""
  if not cutters: return
  for c in cutters:
    md = target.modifiers.new('cut_' + c.name, 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = c
  dg = bpy.context.evaluated_depsgraph_get(); ev = target.evaluated_get(dg); me = bpy.data.meshes.new_from_object(ev)
  target.modifiers.clear(); old = target.data; target.data = me
  for m_ in old.materials:
    if m_.name not in [x.name for x in me.materials if x]: me.materials.append(m_)
  # the bore's inner faces come from the cutter, which has no UVs (a long pintle hole read as a 1e12 UV-stretch smear
  # in qa/glb_audit, 12 Dec): box-project the whole cut mesh again at the material's tile size
  m0 = next((x for x in me.materials if x), None); bm = bmesh.new(); bm.from_mesh(me)
  box_uv(bm, (m0.get('tile_m') if m0 is not None and m0.get('tile_m') else 1.0)); bm.to_mesh(me); bm.free()
def bore(name, p0, p1, r):
  o = cyl_between(name, p0, p1, r, seg=16); o.hide_render = True; return o
tmp = []; cuts = {}
for j in D.get('joints', []):
  k = j['kind']; f = j.get('fastener') or {}
  if k in ('pin', 'bolt', 'rivet', 'peg') or (k == 'hinge' and f.get('d_m')):
    p0, p1, ax = through_span(j, parts)
    if np.allclose(p0, p1): continue
    c = bore(j['id'] + '_bore', p0 - ax * 0.001, p1 + ax * 0.001, f['d_m'] / 2 + 0.0002); tmp.append(c)
    for q in f.get('through', [j['a'], j['b']]): cuts.setdefault(q, []).append(c)
  if k in CUT_KINDS and j['a'] in parts and j['b'] in parts:   # a tenon, axle or core set into the other part: cut its socket
    A, B = parts[j['a']], parts[j['b']]; g, err, _ = S.gap(A, B)
    if g < -0.002:
      small, big = (j['a'], j['b']) if A.volume() <= B.volume() else (j['b'], j['a'])
      if not (k == 'hinge' and f.get('through') and small not in f.get('through', [])):
        cuts.setdefault(big, []).append(objs[small])
for p in D['parts']:   # a liquid is pushed aside by whatever stands in it
  import materials as MM
  if MM.get(p['material'])['kind'] in ('water', 'liquid') or p.get('loose'):
    L = parts[p['id']]
    for q, Q in parts.items():
      if q != p['id'] and not np.any(np.minimum(L.hi, Q.hi) < np.maximum(L.lo, Q.lo)) and S.gap(L, Q)[0] < -0.001: cuts.setdefault(p['id'], []).append(objs[q])
bpy.context.view_layer.update()
for pid, cs in cuts.items(): cut(objs[pid], cs)
for c in tmp: bpy.data.objects.remove(c)
print('BUILD_CUTS', {k: len(v) for k, v in cuts.items()})
root['tw'] = json.dumps({'kind': 'invention', 'type': D.get('type', 'invention'), 'name': D.get('name'), 'design': D['id'], 'era': D.get('era'),
                         'uses': [u if isinstance(u, dict) else {'use': u} for u in D.get('uses', [])], 'moves': D.get('moves', []), 'nets': D.get('nets', []),
                         'physics': (GATE or {}).get('verdict'), 'computed': (GATE or {}).get('computed', {})})
# use history baked into each part's colour (owner gap sheet 12 Dec: 'too clean' everywhere): common/weathering.py, the
# preset by the part's stuff; sun-greying and lichen only on things left out, soot only where the build holds a fire
if os.environ.get('WEATHER', '1') != '0':
  sys.path.insert(0, os.path.join(HERE, '..', 'common')); import weathering as WX
  import materials as MM
  outdoor = bool((D.get('site') or {}).get('left_out', any(n['kind'] in ('span', 'radio', 'sight', 'messenger') for n in D.get('nets', []))))
  fire = 'fire_C' in (D.get('claims') or {}) or any(n['kind'] == 'sight' for n in D.get('nets', []))
  KIND = {'wood': 'wood', 'plant': 'wood', 'stone': 'stone', 'ceramic': 'clay', 'earth': 'clay', 'metal': 'metal'}
  groups = {}
  for p in D['parts']:
    o = objs.get(p['id']); P = parts[p['id']]
    if o is None or o.type != 'MESH' or float(np.linalg.norm(P.hi - P.lo)) < 0.03: continue   # pegs, beads, small bits stay as they are
    k = MM.get(p['material'])['kind']; pre = 'leather' if p['material'] in ('hide', 'leather', 'rawhide') else KIND.get(k)
    if pre is None: continue   # cords, wax, fat, liquids, glass: no wear layer
    big = float(np.linalg.norm(P.hi - P.lo)) > 0.4
    groups.setdefault((pre, big), []).append(o)
  for (pre, big), obs_ in groups.items():
    over = {'size': 1024 if big else 512}
    if pre == 'wood': over['grey'] = 0.2 if outdoor else 0   # pod minds10a 13 Dec: preset 0.45 silvered a new loft roof fully grey (top sat 0.02 vs sides 0.35); a season out leaves wood silver-brown
    if pre == 'stone' and not outdoor: over['lichen'] = 0
    if pre == 'clay' and not fire: over['soot'] = 0
    r_ = WX.apply(obs_, pre, **over); print('WEATHER', pre, len(obs_), len(r_.get('baked', [])))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True, export_apply=True, export_yup=True)
try:   # low sheen lives in the glb itself (LESSONS: dry tops went white)
  sys.path.insert(0, os.path.join(HERE, '..', 'qa')); import low_spec; low_spec.fix(OUT)
except Exception as e: print('LOW_SPEC_FAIL', e)
print('BUILD_OK', OUT, len(D['parts']), 'parts', len(D.get('joints', [])), 'joints')

if PREVIEW:   # quick CPU look (not a gate): sky HDRI light, camera framing the bounds from 3/4 above
  sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('SAMPLES', '48')); sc.cycles.use_denoising = True
  sc.render.resolution_x, sc.render.resolution_y = 1200, 900; sc.view_settings.view_transform = 'AgX'
  w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
  hdr = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'public', 'sky', os.environ.get('HDRI', 'env_afternoon.hdr')))
  if os.path.exists(hdr):
    te = nt.nodes.new('ShaderNodeTexEnvironment'); te.image = bpy.data.images.load(hdr); nt.links.new(te.outputs[0], nt.nodes['Background'].inputs[0])
  lo = np.min([P.lo for P in parts.values()], 0); hi = np.max([P.hi for P in parts.values()], 0); c = (lo + hi) / 2; size = max(0.25, float(np.linalg.norm(hi - lo)))
  bpy.ops.mesh.primitive_plane_add(size=max(6.0, size * 8), location=(c[0], c[1], 0)); fl = bpy.context.object
  fm = bpy.data.materials.new('floor'); fm.use_nodes = True; fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.18, 0.17, 0.15, 1); fl.data.materials.append(fm)
  sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3.0; sun.rotation_euler = (math.radians(50), 0, math.radians(35))
  cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
  dirv = np.array([0.75, -1.0, 0.65]); dirv /= np.linalg.norm(dirv); cam.location = mathutils.Vector(c + dirv * size * 1.45)
  cam.data.clip_start = min(0.1, 0.02 * size * 1.45); cam.data.clip_end = max(100.0, size * 20)   # small builds are not cut
  cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = (mathutils.Vector(c) - cam.location).to_track_quat('-Z', 'Y')
  sc.render.filepath = PREVIEW; bpy.ops.render.render(write_still=True); print('PREVIEW_OK', PREVIEW)
