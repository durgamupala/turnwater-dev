# POSE_HAND_RELAX=1 (Duet 16 Dec; Wavecairn: Ama's hands on her hips splay over the shorts). The scan stance (POSE_SCAN)
# keys only body bones, so the fingers keep the MakeHuman T rest: straight and fanned, which over the hip reads as a
# claw pressed flat on the cloth. A real hand on the hip lies as one soft group: fingers close together, gently bent
# so the pads follow the curve of the hip, the thumb along the index or round the back. This keys a relaxed, gathered
# hand, then for each finger searches its bend so the pads rest on the body or cloth (about a finger's radius off the
# surface) and never sink in. Hands more than HAND_CONTACT_M (0.08 m) from the body keep the relaxed hanging hand.
import math, os
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

FING = ('index', 'middle', 'ring', 'pinky')
# (MCP, PIP, DIP) degrees: a soft cascade, more bend toward the little finger (as HAND_RELAX in motion/hands.py)
BASE = {'index': (14, 14, 6), 'middle': (18, 17, 8), 'ring': (22, 20, 9), 'pinky': (26, 23, 10), 'thumb': (12, 6, 8)}
GATHER = {'index': 8, 'ring': 7, 'pinky': 9}   # degrees each finger leans toward the middle one (closes the T-rest fan)
R_F = float(os.environ.get('HAND_FINGER_R', '0.008'))   # finger radius: pads rest this far off the surface

def _rot(M, axis, deg):
  return (M.inverted() @ Matrix.Rotation(math.radians(deg), 3, Vector(axis).normalized()) @ M).to_quaternion()

def _finger_q(arm, sd, f, flex, gather):
  """rest-relative quaternions for one finger: flex about the rest curl axis, MCP leaned toward the middle finger"""
  sx = 1 if sd == 'l' else -1; ax = (0, sx, 0); out = {}
  R3 = {b.name: b.matrix_local.to_3x3() for b in arm.data.bones}
  mid = R3['middle_01_' + sd].col[1]
  for j, ang in zip(('01', '02', '03'), flex):
    bn = '%s_%s_%s' % (f, j, sd)
    if bn not in R3: continue
    q = _rot(R3[bn], ax, ang)
    if j == '01' and f in gather:
      tm = arm.data.bones['middle_01_' + sd].head_local - arm.data.bones[bn].head_local; tm -= mid * tm.dot(mid)
      d = R3[bn].col[1]; q = _rot(R3[bn], (0, 0, 1), math.copysign(gather[f], d.cross(tm).z)) @ q
    out[bn] = q
  return out

def _thumb_q(arm, sd, flex):
  R3 = {b.name: b.matrix_local.to_3x3() for b in arm.data.bones}; out = {}
  if 'thumb_01_' + sd not in R3: return out
  td = R3['thumb_01_' + sd].col[1].normalized(); th = arm.data.bones['thumb_01_' + sd].head_local
  tax = td.cross((arm.data.bones['middle_02_' + sd].head_local - th).normalized()).normalized()
  for j, ang in zip(('01', '02', '03'), flex):
    bn = 'thumb_%s_%s' % (j, sd)
    if bn in R3: out[bn] = _rot(R3[bn], tuple(tax), ang)
  return out

def _set(arm, Q):
  for bn, q in Q.items():
    pb = arm.pose.bones[bn]; pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = q

def _surface(arm, meshes, dg):
  """BVH of the posed body and clothes without the hands (a hand must not rest on itself)"""
  V, F = [], []
  for o in meshes:
    e = o.evaluated_get(dg); me = e.to_mesh(); W = o.matrix_world
    keep = np.ones(len(me.vertices), bool)
    gi = {g.index: g.name for g in o.vertex_groups}
    for v in o.data.vertices if len(o.data.vertices) == len(me.vertices) else []:
      w = sum(g.weight for g in v.groups if any(k in gi.get(g.group, '') for k in ('hand_', 'thumb', 'index', 'middle', 'ring', 'pinky')))
      if w > 0.3: keep[v.index] = False
    base = len(V); V += [tuple(W @ v.co) for v in me.vertices]
    F += [tuple(base + i for i in p.vertices) for p in me.polygons if all(keep[i] for i in p.vertices)]
    e.to_mesh_clear()
  return BVHTree.FromPolygons(V, F)

def _cost(arm, bvh, chain):
  """penetration (strong) plus pad-to-surface gap along one finger's joints"""
  Wm = arm.matrix_world; c = 0.0; gap_tip = None
  for k, bn in enumerate(chain):
    pb = arm.pose.bones.get(bn)
    if pb is None: continue
    for p in ((pb.head + pb.tail) / 2, pb.tail):
      loc, nrm, _, dist = bvh.find_nearest(Wm @ p, 0.2)
      if loc is None: continue
      s = (Wm @ p - loc).dot(nrm)   # signed: <0 inside
      if s < R_F * 0.85: c += 40 * (R_F * 0.85 - s) / R_F
      if p is pb.tail and k == len(chain) - 1: gap_tip = s
  if gap_tip is not None: c += max(0.0, gap_tip - R_F * 1.4) / 0.01   # pads come to rest on the hip, not hover
  return c

def apply(arm, meshes, scene):
  rep = {}
  dg = bpy_ctx().evaluated_depsgraph_get()
  for sd in ('l', 'r'):
    if 'middle_01_' + sd not in arm.data.bones: continue
    Q = {}
    for f in FING: Q.update(_finger_q(arm, sd, f, BASE[f], GATHER))
    Q.update(_thumb_q(arm, sd, BASE['thumb'])); _set(arm, Q)
  bpy_ctx().view_layer.update(); dg = bpy_ctx().evaluated_depsgraph_get()
  bvh = _surface(arm, meshes, dg); Wm = arm.matrix_world; lim = float(os.environ.get('HAND_CONTACT_M', '0.08'))
  for sd in ('l', 'r'):
    if 'middle_01_' + sd not in arm.data.bones: continue
    hand = Wm @ arm.pose.bones['middle_01_' + sd].head
    loc, nrm, _, dist = bvh.find_nearest(hand, 1.0)
    if loc is None or dist > lim: rep[sd] = 'hanging (%.0f mm off)' % ((dist or 0) * 1000); continue
    picks = {}
    for f in FING + ('thumb',):
      chain = ['%s_%s_%s' % (f, j, sd) for j in ('01', '02', '03')]
      best = None
      for dd in range(-20, 46, 5):   # extra bend, spread over the joints (MCP 50 %, PIP 35 %, DIP 15 %)
        b = BASE[f]; fl = (b[0] + dd * 0.5, b[1] + dd * 0.35, max(0, b[2] + dd * 0.15))
        q = _thumb_q(arm, sd, fl) if f == 'thumb' else _finger_q(arm, sd, f, fl, GATHER)
        _set(arm, q); bpy_ctx().view_layer.update()
        c = _cost(arm, bvh, chain) + abs(dd) * 0.004   # small pull toward the relaxed pose
        if best is None or c < best[0]: best = (c, dd, q)
      _set(arm, best[2]); bpy_ctx().view_layer.update(); picks[f] = best[1]
    tip = Wm @ arm.pose.bones['middle_03_' + sd].tail; l2, n2, _, d2 = bvh.find_nearest(tip, 0.3)
    rep[sd] = {'contact_mm': round(dist * 1000), 'extra_bend_deg': picks,
               'middle_tip_gap_mm': round(float((tip - l2).dot(n2)) * 1000, 1) if l2 is not None else None}
  return rep

def bpy_ctx():
  import bpy
  return bpy.context
