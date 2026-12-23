#!/usr/bin/env python3
"""Clock tower gate (town round 22 Dec): what the game needs from the tower, read back from the SHIPPED glbs.
  lookout   empty 'lookout' with tw use 'look'; a floor 1.5-1.75 m under it (standing eye height); the walkway is railed
            all round: from the eye's foot, rays at top-rail height (deck + 1.05 m) and bottom-rail height in every
            direction hit something within 3.5 m (rail or drum), and at mid height no gap between bars is wider than
            GAP_MAX (0.17 m) where the rays pass out over the edge
  clock     per face: nodes clock_hour_<f> and clock_minute_<f>; both pivot at one point (< 1 mm apart); the pivot is the
            dial centre: rays from in front, at the pivot and at 8 points 0.9 x the dial radius round it, all hit the dial
            plate at the same depth (+-15 mm); the node's local glTF +Y is the dial normal (|dot| > 0.999); every hand
            vertex lies inside the dial (< 0.98 R from the pivot) so any time fits; the tw 'clock' rule turns the hands
            clockwise seen from the street (minute at 0.25 turns points right along the face)
  budget    LOD0 <= 15000 tris, LOD1 <= 2900 tris, LOD1 height within 2 % of LOD0; LOD1 has every clock_* and vane node of LOD0, same pose, with a mesh
  door      a node with tw use 'door' that owns a leaf mesh
  python3 tower_gate.py LOD0.glb LOD1.glb OUT.json      (bpy module; QA env = dir of qa/glb_audit.py for meshopt unpack)
"""
import sys, os, json, math
import bpy
from mathutils import Vector, Quaternion, Matrix
from mathutils.bvhtree import BVHTree
QA = os.environ.get('QA', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'qa')); sys.path.insert(0, QA)
import glb_audit
GAP_MAX = float(os.environ.get('GAP_MAX', '0.17'))
LOD1_MAX = 2900   # ~2k shell + hands, 24-segment bezels, vane, corbel row and louvre boards kept for the swap

def load(p):
  p2 = glb_audit.unpack_if_needed(p) or p
  bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=p2)
  return {o.name: o for o in bpy.context.scene.objects}

def tw(o):
  v = o.get('tw') if o else None
  return json.loads(v) if isinstance(v, str) else (dict(v) if v else None)

def tris(objs): return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs.values() if o.type == 'MESH')

def bvh(objs, skip=()):
  dg = bpy.context.evaluated_depsgraph_get(); vs, fs = [], []
  for o in objs.values():
    if o.type != 'MESH' or o.name in skip: continue
    e = o.evaluated_get(dg); me = e.to_mesh(); M = o.matrix_world; b = len(vs)
    vs += [M @ v.co for v in me.vertices]; fs += [[b + i for i in p.vertices] for p in me.polygons]; e.to_mesh_clear()
  return BVHTree.FromPolygons(vs, fs)

def zrange(objs):
  zs = [(o.matrix_world @ Vector(c)).z for o in objs.values() if o.type == 'MESH' for c in o.bound_box]
  return min(zs), max(zs)

def main():
  g0, g1, out = sys.argv[1:4]; rep = {'checks': {}, 'issues': []}; I = rep['issues']
  O = load(g0); B = bvh(O); B_noglass = bvh(O, skip=('tower_glass',))
  root = next((o for o in O.values() if (tw(o) or {}).get('kind') == 'building'), None)
  RT = tw(root) or {}
  t0 = tris(O); rep['checks']['lod0_tris'] = t0
  if t0 > 15000: I.append('budget: LOD0 %d tris > 15000' % t0)
  z0 = zrange(O)
  # ---- lookout
  lk = O.get('lookout'); L = tw(lk) or {}
  if not lk or L.get('use') != 'look': I.append('lookout: no empty "lookout" with tw use look')
  else:
    p = lk.matrix_world.translation.copy(); hit = B.ray_cast(p, Vector((0, 0, -1)), 5.0)
    eye = hit[3] if hit[0] else None; rep['checks']['lookout_eye_m'] = round(eye, 3) if eye else None
    if eye is None or not (1.5 <= eye <= 1.75): I.append('lookout: floor %s m below the eye (want 1.5-1.75)' % (None if eye is None else round(eye, 2)))
    deck = p.z - (eye or 1.62); foot = Vector((p.x, p.y, deck))
    for hname, h in (('top_rail', 1.05), ('bottom_rail', 0.14)):
      miss = 0
      for k in range(72):
        a = 2 * math.pi * k / 72; d = Vector((math.cos(a), math.sin(a), 0))
        r = B_noglass.ray_cast(foot + Vector((0, 0, h)), d, 3.5)
        if r[0] is None: miss += 1
      rep['checks']['rays_missing_' + hname] = miss
      if miss: I.append('lookout: %d of 72 rays at %s height (deck + %.2f m) leave the walkway unrailed' % (miss, hname, h))
    # bar gaps at mid height, where the rays go out over the edge
    n = 1440; hits = []
    for k in range(n):
      a = 2 * math.pi * k / n; d = Vector((math.cos(a), math.sin(a), 0)); r = B_noglass.ray_cast(foot + Vector((0, 0, 0.6)), d, 6.0)
      hits.append((a, r[3] if r[0] else None))
    worst = 0.0; k = 0
    while k < n:
      if hits[k][1] is None:
        j = k
        while j < n and hits[j][1] is None: j += 1
        da = (j - k + 1) * 2 * math.pi / n; dist = min(x for x in (hits[k - 1][1], hits[j % n][1]) if x) if (hits[k - 1][1] or hits[j % n][1]) else 9
        worst = max(worst, dist * da); k = j
      else: k += 1
    rep['checks']['widest_bar_gap_m'] = round(worst, 3)
    if worst > GAP_MAX: I.append('lookout: a %.2f m gap in the railing (max %.2f)' % (worst, GAP_MAX))
  # ---- clock
  clock = (RT.get('clock') or {}).get('hands') or {}
  faces = sorted({v['face'] for v in clock.values()}); rep['checks']['clock_faces'] = faces
  if len(faces) < 4: I.append('clock: %d dial faces with hands (want 4)' % len(faces))
  for f in faces:
    nh, nm = O.get('clock_hour_' + f), O.get('clock_minute_' + f)
    if not nh or not nm: I.append('clock %s: hand node missing' % f); continue
    ph, pm = nh.matrix_world.translation, nm.matrix_world.translation
    axis = (nh.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()   # glTF local +Y = Blender local +Z after import
    axm = (nm.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    if abs(axis.dot(axm)) < 0.999: I.append('clock %s: hour and minute axes differ' % f)
    off = (pm - ph); inplane = off - axis * off.dot(axis)
    if inplane.length > 0.001: I.append('clock %s: hands pivot %.1f mm apart' % (f, inplane.length * 1000))
    # dial plate: hit depth at the pivot and round it
    side = axis.cross(Vector((0, 0, 1))).normalized(); up = side.cross(axis).normalized()
    # dial radius: walk out from the pivot (past the arbor) until the plate depth jumps (bezel / wall); hands left out
    dc = depth_at_nohands(O, ph + up * 0.06, axis)
    rad = 0.0
    for k in range(6, 200):
      d_ = depth_at_nohands(O, ph + up * (0.01 * k), axis)
      if d_ is None or abs(d_ - dc) > 0.015: break
      rad = 0.01 * k
    ring = [depth_at_nohands(O, ph + (side * math.cos(2 * math.pi * j / 8) + up * math.sin(2 * math.pi * j / 8)) * 0.9 * rad, axis) for j in range(8)]
    bad = [round(x - dc, 3) if x is not None else None for x in ring if x is None or abs(x - dc) > 0.015]
    rep['checks']['dial_' + f] = {'plate_depth_m': round(dc, 3) if dc else None, 'radius_m': round(rad, 2), 'ring_off': bad}
    if dc is None or rad < 0.5 or bad: I.append('clock %s: pivot is not the dial centre (radius %.2f, ring %s)' % (f, rad, bad))
    for nd in (nh, nm):
      ch = [c for c in nd.children if c.type == 'MESH']
      if not ch: I.append('clock %s: %s has no hand mesh' % (f, nd.name)); continue
      far = max(((c.matrix_world @ v.co) - nd.matrix_world.translation).length for c in ch for v in c.data.vertices)
      if far > 0.98 * max(rad, 0.01): I.append('clock %s: %s reaches %.2f m, past the dial (%.2f)' % (f, nd.name, far, rad))
      rep['checks'].setdefault('hand_reach_m', {})[nd.name] = round(far, 3)
    # the documented rule, in glTF terms, gives clockwise motion seen from the street
    e = clock.get('clock_minute_' + f)
    if e:
      q12 = e['q12_gltf']; qg = Quaternion((q12[3], q12[0], q12[1], q12[2]))
      def tip(turns):
        q = qg @ Quaternion((0, 1, 0), -2 * math.pi * turns)
        v = q @ Vector((0, 0, -1))            # glTF local -Z = Blender local +Y = 12 o'clock
        return Vector((v.x, -v.z, v.y))       # glTF -> Blender world
      t0_, t3 = tip(0.0), tip(0.25)
      rep['checks'].setdefault('rule', {})[f] = {'12': [round(c, 2) for c in t0_], '3': [round(c, 2) for c in t3]}
      if t0_.z < 0.99: I.append('clock %s: rule does not put the minute hand at 12 at 0 turns' % f)
      if t3.dot(side) < 0.99 and t3.dot(-side) < 0.99: I.append('clock %s: rule at 0.25 turns is not horizontal' % f)
      right = (-axis).cross(Vector((0, 0, 1))).normalized()   # the street viewer looks along -axis: right = forward x up
      if t3.dot(right) < 0.99: I.append('clock %s: rule turns the hands anticlockwise seen from the street' % f)
  # ---- door
  doors = [o for o in O.values() if (tw(o) or {}).get('use') == 'door']
  if not doors or not any(c.type == 'MESH' for d in doors for c in d.children_recursive): I.append('door: no door node with its leaf')
  # ---- LOD1
  P0 = {n: (o.matrix_world.translation.copy(), o.matrix_world.to_quaternion()) for n, o in O.items() if o.type == 'EMPTY' and (n.startswith('clock_') or n == 'vane')}
  O1 = load(g1); t1 = tris(O1); z1 = zrange(O1); rep['checks']['lod1_tris'] = t1
  if t1 > LOD1_MAX: I.append('budget: LOD1 %d tris > %d' % (t1, LOD1_MAX))
  # the far tower keeps its hands and vane as the same nodes (a blank dial at the LOD swap: review batch8 BLOCK)
  for n, (p, q) in P0.items():
    o = O1.get(n)
    if not o or not any(c.type == 'MESH' for c in o.children_recursive): I.append('lod1: node %s missing or empty' % n); continue
    if (o.matrix_world.translation - p).length > 0.005 or q.rotation_difference(o.matrix_world.to_quaternion()).angle > 0.01:
      I.append('lod1: node %s pose differs from LOD0' % n)
  rep['checks']['lod1_nodes'] = sorted(n for n in P0 if n in O1)
  hh0, hh1 = z0[1] - z0[0], z1[1] - z1[0]
  if abs(hh1 - hh0) > 0.02 * hh0: I.append('lod1: height %.2f vs LOD0 %.2f' % (hh1, hh0))
  rep['verdict'] = 'FAIL' if I else 'PASS'
  json.dump(rep, open(out, 'w'), indent=1)
  print('TOWER_GATE', rep['verdict'], json.dumps(rep['checks'])[:600])
  for s in I: print('  FAIL', s)
  sys.exit(1 if I else 0)

_NH = {}
def depth_at_nohands(O, q, axis):
  if 'b' not in _NH:
    _NH['b'] = bvh(O, skip=tuple(n for n in O if n.startswith('clock_')) + tuple(c.name for n, o in O.items() if n.startswith('clock_') for c in o.children) + ('tower_glass',))
  r = _NH['b'].ray_cast(q + axis * 0.6, -axis, 1.2)
  return r[3] if r[0] else None

if __name__ == '__main__': main()
