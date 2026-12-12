# Vehicles pipeline, boat stability (12 Dec): does the boat float upright and, for a self-righting boat, come back up from
# any heel, measured on the built model (no hand-set hull coefficients).
#   envelope : every surface of LOD0 rasterised onto a voxel grid, then flooded from outside: what the water cannot reach
#              (solid parts, the watertight hull and a closed wheelhouse with its doors shut) is the buoyant envelope.
#              Doors shut with real 3-4 mm gaps seal at the voxel step, like their gaskets; an open hole floods.
#   weight   : the built parts' own volume centroid (fit_vehicle.py) plus named heavy items from the spec
#              (fit.extra_kg entries with 'at' = position as a fraction of the box; each must sit inside the envelope)
#   heel     : the envelope turned about the length axis through G, sunk until it displaces the mass in sea water;
#              righting arm GZ = horizontal distance from G to the centre of buoyancy (positive = turns it back up).
#   rules    : fit.stability.range_deg (30 = upright stability; 180 = self-righting: GZ > 0 at every heel to 175 deg
#              both ways), in the light and the loaded state (payload at fit.stability.payload_at).
# Pure numpy, so tests/test_stability.py runs it on plain boxes without Blender.
import math
import numpy as np

RHO_SEA = 1025.0


def rasterise(tris, lo, step, shape):
  """mark every voxel a triangle passes through (points sampled at <= step/2 over each triangle)"""
  wall = np.zeros(shape, bool); tris = np.asarray(tris, float)
  if not len(tris): return wall
  a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
  edge = np.maximum(np.maximum(np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1)), np.linalg.norm(a - c, axis=1))
  k = np.maximum(1, np.ceil(edge / (step * 0.5))).astype(int)
  for kk in np.unique(k):
    sel = k == kk; A, B, C = a[sel], b[sel], c[sel]
    uv = np.array([(i / kk, j / kk) for i in range(kk + 1) for j in range(kk + 1 - i)])
    P = A[:, None, :] + uv[None, :, 0:1] * (B - A)[:, None, :] + uv[None, :, 1:2] * (C - A)[:, None, :]
    idx = np.floor((P.reshape(-1, 3) - lo) / step).astype(int) + 1   # one empty voxel of padding all round
    idx = np.clip(idx, 0, np.array(shape) - 1); wall[idx[:, 0], idx[:, 1], idx[:, 2]] = True
  return wall


def flood_outside(wall):
  """voxels water reaches from the grid border through 6-connected empty voxels"""
  out = np.zeros_like(wall); out[0, :, :] = out[-1, :, :] = out[:, 0, :] = out[:, -1, :] = out[:, :, 0] = out[:, :, -1] = True
  out &= ~wall; free = ~wall
  while True:
    g = out.copy()
    g[1:] |= out[:-1]; g[:-1] |= out[1:]; g[:, 1:] |= out[:, :-1]; g[:, :-1] |= out[:, 1:]; g[:, :, 1:] |= out[:, :, :-1]; g[:, :, :-1] |= out[:, :, 1:]
    g &= free
    if g.sum() == out.sum(): return g
    out = g


def envelope_points(tris, lo, hi, step):
  lo = np.asarray(lo, float); hi = np.asarray(hi, float)
  shape = tuple(int(x) for x in np.ceil((hi - lo) / step).astype(int) + 3)
  wall = rasterise(tris, lo, step, shape); env = ~flood_outside(wall)
  ii = np.argwhere(env); w = np.where(wall[env], 0.5, 1.0)   # a surface voxel is about half inside (unweighted they added 8 % buoyancy to a box)
  return lo + (ii - 1 + 0.5) * step, w, env


def gz(pts, w, G, mass, step, theta_deg):
  """righting arm (m) at heel theta about the x axis through G; None if it sinks"""
  t = math.radians(theta_deg); y = pts[:, 1] - G[1]; z = pts[:, 2] - G[2]
  yr = y * math.cos(t) - z * math.sin(t); zr = y * math.sin(t) + z * math.cos(t)
  need = mass / RHO_SEA / step ** 3
  if need >= w.sum(): return None
  o = np.argsort(zr, kind='stable'); n = int(np.searchsorted(np.cumsum(w[o]), need)) + 1; sub = o[:n]
  return float(-(yr[sub] * w[sub]).sum() / w[sub].sum())   # positive: buoyancy on the side that turns it back toward upright


def check(tris, lo, hi, G_light, mass, cfg, payload_kg=0.0, payload_at=None, step=None, weights=()):
  """returns (report, issues)"""
  rng = float(cfg.get('range_deg', 30)); step = step or float(cfg.get('step_m', max(0.04, max(np.asarray(hi) - np.asarray(lo)) / 160)))
  pts, w, env = envelope_points(tris, lo, hi, step); issues = []
  for nm_, p_ in weights:   # a named heavy item must sit inside the boat's watertight envelope (not floated outside to fake a low G)
    ix = np.floor((np.asarray(p_, float) - np.asarray(lo, float)) / step).astype(int) + 1
    if not (np.all(ix >= 0) and np.all(ix < env.shape) and env[tuple(ix)]): issues.append('%s placed outside the hull envelope' % nm_)
  vol = float(w.sum()) * step ** 3; rep = {'step_m': round(step, 3), 'envelope_m3': round(vol, 2), 'range_deg': rng, 'states': {}}
  angles = [a for a in (5, 10, 15, 20, 30, 40, 50, 60, 75, 90, 105, 120, 135, 150, 165, 175) if a <= rng]
  states = [('light', np.asarray(G_light, float), mass)]
  if payload_kg and payload_at is not None:
    Gl = (np.asarray(G_light, float) * mass + np.asarray(payload_at, float) * payload_kg) / (mass + payload_kg)
    states.append(('loaded', Gl, mass + payload_kg))
  for nm, G, m in states:
    curve = {}
    for sgn in (1, -1):
      for a in angles:
        v = gz(pts, w, G, m, step, sgn * a); curve[sgn * a] = None if v is None else round(sgn * v, 3)   # righting arm, positive = rights
        if v is None: issues.append('%s: sinks (envelope %.1f m3 < %.1f m3 of sea water)' % (nm, vol, m / RHO_SEA)); break
        if sgn * v <= 0.0: issues.append('%s: capsizes at %d deg heel (GZ %.3f m)' % (nm, sgn * a, sgn * v)); break
      if issues and issues[-1].startswith(nm): break
    rep['states'][nm] = {'G_m': [round(float(x), 3) for x in G], 'mass_kg': round(m, 1),
                         'gz_m': {str(k): v for k, v in sorted(curve.items())}}
  return rep, issues
