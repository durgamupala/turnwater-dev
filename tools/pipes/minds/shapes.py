# Signed distance fields for the parts of a build design (minds pipeline). One small set of shapes the invention
# engine can describe any device with: a part is stuff in a shape, placed and turned. The physics gate uses the SDFs
# to test contact, joints, fastener grip and edge distance, support and mass; build.py makes the same shapes in
# Blender. Pure numpy. Local frame: centred on the origin, round shapes about +z. Units: metres.
#
# kinds and dims:
#   box / plate / sheet   x, y, z
#   cylinder / disc       r, h
#   tube / ring           r_out, r_in, h
#   sphere                r
#   cone                  r1 (bottom), r2 (top), h
#   lens                  r (aperture), t (centre thickness), R1, R2 (surface radii; null = flat)
#   gear                  r (pitch radius), h, teeth, tooth_h (default 2.25 * module)
#   rod_path              points [[x,y,z]...] (local), r
#   coil                  r_coil, r_wire, pitch, turns, layers (helix about z, centred; close-wound turns and extra
#                         layers make a solid winding, which the gate treats as a tube from r_coil - r_wire outwards)
import math
import numpy as np


def euler(rot):
  """XYZ Euler degrees -> 3x3 (same convention as Blender's default 'XYZ')."""
  x, y, z = [math.radians(v) for v in (rot or (0, 0, 0))]
  cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
  Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
  Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
  return Rz @ Ry @ Rx


def _seg_dist(p, a, b):
  ab = b - a; t = np.clip(((p - a) @ ab) / max(float(ab @ ab), 1e-18), 0, 1)
  return np.linalg.norm(p - (a + t[:, None] * ab), axis=1)


def coil_points(d, n_per_turn=24):
  turns = float(d['turns']); n = max(2, int(turns * n_per_turn) + 1); L = d['pitch'] * turns
  t = np.linspace(0, turns * 2 * math.pi, n)
  return np.stack([d['r_coil'] * np.cos(t), d['r_coil'] * np.sin(t), -L / 2 + L * t / (turns * 2 * math.pi)], 1)


def path_points(kind, d):
  return np.asarray(d['points'], float) if kind == 'rod_path' else coil_points(d)


def _box(p, hx, hy, hz):
  q = np.abs(p) - np.array([hx, hy, hz])
  return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0)


def _rz(rad, z, hz):
  """2D box in (radial, z): rad = signed radial distance."""
  q = np.stack([rad, np.abs(z) - hz], 1)
  return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0)


def sdf_local(kind, d, p):
  rxy = np.linalg.norm(p[:, :2], axis=1); z = p[:, 2]
  if kind in ('box', 'plate', 'sheet'): return _box(p, d['x'] / 2, d['y'] / 2, d['z'] / 2)
  if kind in ('cylinder', 'disc'): return _rz(rxy - d['r'], z, d['h'] / 2)
  if kind == 'gear': return _rz(rxy - d['r'] - 0.5 * tooth_h(d) * 0.5, z, d['h'] / 2)   # mean of root and tip circles
  if kind in ('tube', 'ring'):
    mid = (d['r_out'] + d['r_in']) / 2; hw = (d['r_out'] - d['r_in']) / 2
    return _rz(np.abs(rxy - mid) - hw, z, d['h'] / 2)
  if kind == 'sphere': return np.linalg.norm(p, axis=1) - d['r']
  if kind == 'cone':
    h = d['h']; r = d['r1'] + (d['r2'] - d['r1']) * np.clip(z / h + 0.5, 0, 1)
    c = 1 / math.sqrt(1 + ((d['r1'] - d['r2']) / h) ** 2)
    return np.maximum((rxy - r) * c, np.abs(z) - h / 2)
  if kind == 'lens':
    t = d['t']; out = rxy - d['r']
    for sgn, R in ((1, d.get('R1')), (-1, d.get('R2'))):
      if R is None: s = sgn * z - t / 2                                  # flat face
      else: c = np.array([0, 0, sgn * (t / 2 - R)]); s = np.linalg.norm(p - c, axis=1) - R
      out = np.maximum(out, s)
    return out
  if kind == 'coil' and (d['pitch'] <= 2.5 * d['r_wire'] or d.get('layers', 1) > 1):
    ri, ro = winding(d); mid = (ri + ro) / 2; hw = (ro - ri) / 2
    return _rz(np.abs(rxy - mid) - hw, z, d['pitch'] * d['turns'] / 2 + wire_r(d))
  if kind in ('rod_path', 'coil'):
    pts = path_points(kind, d); r = d['r'] if kind == 'rod_path' else wire_r(d)
    return np.min([_seg_dist(p, pts[i], pts[i + 1]) for i in range(len(pts) - 1)], axis=0) - r
  raise ValueError('unknown shape kind %s' % kind)


def wire_r(d):
  """Outside radius of a coil's wire: the copper plus any thread or varnish wound over it (cover_t, from the part's
  'covered'), which is what lies against the next turn and the next layer."""
  return d['r_wire'] + d.get('cover_t', 0.0)


def winding(d):
  """Inner and outer radius of a coil's winding (all layers), each layer one covered wire thick."""
  rw = wire_r(d); return d['r_coil'] - rw, d['r_coil'] + (2 * d.get('layers', 1) - 1) * rw


def coil_turns(d): return d['turns'] * d.get('layers', 1)


def coil_wire_length(d):
  ri, ro = winding(d); return 2 * math.pi * (ri + ro) / 2 * coil_turns(d)


def tooth_h(d):
  m = 2 * d['r'] / max(1, d['teeth']); return d.get('tooth_h', 2.25 * m)


def half_extent_local(kind, d):
  """Half sizes of the local bounding box."""
  if kind in ('box', 'plate', 'sheet'): return np.array([d['x'], d['y'], d['z']]) / 2
  if kind in ('cylinder', 'disc'): return np.array([d['r'], d['r'], d['h'] / 2])
  if kind == 'gear': r = d['r'] + tooth_h(d) / 2; return np.array([r, r, d['h'] / 2])
  if kind in ('tube', 'ring'): return np.array([d['r_out'], d['r_out'], d['h'] / 2])
  if kind == 'sphere': return np.array([d['r']] * 3)
  if kind == 'cone': r = max(d['r1'], d['r2']); return np.array([r, r, d['h'] / 2])
  if kind == 'lens': return np.array([d['r'], d['r'], d['t'] / 2])
  if kind == 'coil':
    ro = winding(d)[1] + wire_r(d); return np.array([ro, ro, d['pitch'] * d['turns'] / 2 + wire_r(d)])
  if kind == 'rod_path':
    pts = path_points(kind, d); return np.maximum(np.abs(pts.min(0)), np.abs(pts.max(0))) + d['r']
  raise ValueError(kind)


def volume(kind, d):
  """Solid volume (m3): exact where the shape allows, else Monte Carlo on the SDF."""
  if kind in ('box', 'plate', 'sheet'): return d['x'] * d['y'] * d['z']
  if kind in ('cylinder', 'disc'): return math.pi * d['r'] ** 2 * d['h']
  if kind in ('tube', 'ring'): return math.pi * (d['r_out'] ** 2 - d['r_in'] ** 2) * d['h']
  if kind == 'sphere': return 4 / 3 * math.pi * d['r'] ** 3
  if kind == 'cone': return math.pi * d['h'] / 3 * (d['r1'] ** 2 + d['r1'] * d['r2'] + d['r2'] ** 2)
  if kind == 'coil': return math.pi * d['r_wire'] ** 2 * coil_wire_length(d)
  if kind == 'rod_path':
    pts = path_points(kind, d); return math.pi * d['r'] ** 2 * float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum())
  he = half_extent_local(kind, d); rng = np.random.default_rng(1)
  p = (rng.random((200000, 3)) * 2 - 1) * he
  return float((sdf_local(kind, d, p) < 0).mean() * np.prod(2 * he))


def length_and_area(kind, d):
  """Conducting length (m) and cross-section (m2) of a part used as a conductor or line."""
  if kind == 'coil': return coil_wire_length(d), math.pi * d['r_wire'] ** 2
  if kind == 'rod_path':
    pts = path_points(kind, d); return float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()), math.pi * d['r'] ** 2
  if kind in ('cylinder', 'disc'): return d['h'], math.pi * d['r'] ** 2
  if kind in ('tube', 'ring'): return d['h'], math.pi * (d['r_out'] ** 2 - d['r_in'] ** 2)
  if kind in ('box', 'plate', 'sheet'):
    s = sorted([d['x'], d['y'], d['z']]); return s[2], s[0] * s[1]
  he = half_extent_local(kind, d); s = sorted(2 * he); return s[2], s[0] * s[1]


class Part:
  def __init__(self, spec):
    self.spec = spec; self.id = spec['id']; sh = spec['shape']; self.kind = sh['kind']
    self.d = {k: v for k, v in sh.items() if k != 'kind'}
    if self.kind == 'coil' and spec.get('covered'): self.d['cover_t'] = spec['covered'].get('t_m', 0.0003)   # covered magnet wire
    self.at = np.asarray(spec.get('at', (0, 0, 0)), float); self.R = euler(spec.get('rot'))
    he = half_extent_local(self.kind, self.d); corners = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]) * he
    w = corners @ self.R.T + self.at; self.lo, self.hi = w.min(0), w.max(0)
    if self.kind == 'rod_path':   # its points are where it runs: bound those, not a box mirrored about its origin
      w = path_points(self.kind, self.d) @ self.R.T + self.at; self.lo, self.hi = w.min(0) - self.d['r'], w.max(0) + self.d['r']
    self.mid = (self.lo + self.hi) / 2; self.centroid = self.at
    if self.kind == 'rod_path':   # mass centre of a rod: its segments' midpoints weighted by their lengths
      w = path_points(self.kind, self.d) @ self.R.T + self.at; seg = np.linalg.norm(np.diff(w, axis=0), axis=1)
      self.centroid = ((w[1:] + w[:-1]) / 2 * seg[:, None]).sum(0) / max(seg.sum(), 1e-12)

  def sdf(self, p):
    p = np.atleast_2d(p); return sdf_local(self.kind, self.d, (p - self.at) @ self.R)

  def volume(self): return volume(self.kind, self.d)


def gap(a, b, tol=0.002, cap=250000):
  """Smallest max(dA, dB) over the shared region: <= 0 means touching/overlapping, > 0 is the air gap (to within the
  grid step, reported). SDFs are 1-Lipschitz, so a grid of step s finds the true value within s*sqrt(3)/2."""
  lo = np.maximum(a.lo, b.lo) - tol; hi = np.minimum(a.hi, b.hi) + tol
  if np.any(hi < lo):   # boxes apart: the gap is at least the box separation
    return float(np.linalg.norm(np.maximum(np.maximum(a.lo - b.hi, b.lo - a.hi), 0))), 0.0, None
  ext = hi - lo; s = max(float((np.prod(ext) / cap) ** (1 / 3)), 1e-4)
  axes = [np.linspace(lo[i], hi[i], max(2, int(math.ceil(ext[i] / s)) + 1)) for i in range(3)]
  g = np.stack(np.meshgrid(*axes, indexing='ij'), -1).reshape(-1, 3)
  m = np.maximum(a.sdf(g), b.sdf(g)); i = int(np.argmin(m)); step = max(float(ax[1] - ax[0]) for ax in axes)
  return float(m[i]), step * math.sqrt(3) / 2, g[i]


def chord_inside(part, origin, axis, reach):
  """Length of the line origin + t*axis (|t| <= reach) inside the part: how much a pin through here grips."""
  t = np.linspace(-reach, reach, 801); p = origin[None] + t[:, None] * axis[None]
  return float((part.sdf(p) < 0).sum() * (t[1] - t[0]))


def hull2d(pts):
  pts = sorted(set(map(tuple, np.round(pts, 5))))
  if len(pts) < 3: return pts
  def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
  lo, up = [], []
  for p in pts:
    while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0: lo.pop()
    lo.append(p)
  for p in reversed(pts):
    while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0: up.pop()
    up.append(p)
  return lo[:-1] + up[:-1]


def inside_margin(poly, q):
  """Signed distance of q inside a convex CCW polygon (negative = outside)."""
  if len(poly) < 3: return -1.0
  best = 1e9
  for i in range(len(poly)):
    a = np.array(poly[i]); b = np.array(poly[(i + 1) % len(poly)]); e = b - a; n = np.array([-e[1], e[0]]) / max(np.linalg.norm(e), 1e-12)
    best = min(best, float((np.asarray(q) - a) @ n))
  return best
