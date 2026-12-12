# Ground settling for things (owner 12 Dec: "people sticking to ground is applicable to things that look pasted on
# ground"). The people pipeline gives each body a height offset so its lowest point just touches the floor. A rigid thing
# that only touches with its lowest vertex still looks pasted or balanced: a real pot, stone or log settles into soil and
# litter until it bears on enough of its underside. This finds, from the geometry alone, how far it settles:
#   underside height map (lowest skin per cell over the footprint) -> smallest embed d (1 mm steps, d <= cap) at which the
#   seated cells (air gap <= d + SEAT_GAP) carry the centre of mass inside their hull AND cover >= SEAT_MIN of the
#   footprint, or form >= 3 separate patches (legs, tyres, runners) around it.
# Used by world_rules.py (rule 'settle': FAIL when even the cap can't seat it = balanced on a point/edge, reads pasted)
# and prop_shot.py (shots embed the thing by settle_m instead of a fixed 1 cm). Pure numpy.
#   from settle import settle; r = settle(V, com=None, cap=0.02)     V: (N,3) world verts, z up
import os, math
import numpy as np
E = lambda k, d: float(os.environ.get(k, d))

def _hull(P):
  P = sorted(set(map(tuple, np.round(P, 5))))
  if len(P) < 3: return P
  def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
  lo, up = [], []
  for p in P:
    while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
    lo.append(p)
  for p in reversed(P):
    while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
    up.append(p)
  return lo[:-1] + up[:-1]

def _margin(H, c):   # signed distance of point c to convex polygon H (positive inside)
  if len(H) < 3: return -1.0
  d = 1e9
  for i in range(len(H)):
    p, q = np.array(H[i]), np.array(H[(i + 1) % len(H)]); e = q - p; n = np.array([e[1], -e[0]]) / (np.linalg.norm(e) + 1e-12)
    d = min(d, float((c - p) @ -n))
  return d

def _area(H):
  if len(H) < 3: return 0.0
  x = np.array([p[0] for p in H]); y = np.array([p[1] for p in H]); return 0.5 * abs(float(x @ np.roll(y, -1) - y @ np.roll(x, -1)))

def _patches(mask):
  lab = np.zeros(mask.shape, int); n = 0
  for s in zip(*np.nonzero(mask)):
    if lab[s]: continue
    n += 1; st = [s]; lab[s] = n
    while st:
      i, j = st.pop()
      for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
        if 0 <= a < mask.shape[0] and 0 <= b < mask.shape[1] and mask[a, b] and not lab[a, b]: lab[a, b] = n; st.append((a, b))
  return n, lab

def settle(V, com=None, cap=None):
  V = np.asarray(V, np.float64); cap = E('SETTLE_MAX', '0.02') if cap is None else cap
  seat_gap, seat_min = E('SETTLE_GAP', '0.003'), E('SETTLE_SEAT_MIN', '0.12')
  zmin = V[:, 2].min(); xy = V[:, :2]; lo, hi = xy.min(0), xy.max(0); ext = float((hi - lo).max())
  if ext < 1e-4: return {'verdict': 'ERROR', 'issues': ['no extent']}
  g = max(0.003, ext / 60); nx, ny = int((hi[0] - lo[0]) / g) + 1, int((hi[1] - lo[1]) / g) + 1
  ij = ((xy - lo) / g).astype(int); under = np.full((nx, ny), np.inf)
  np.minimum.at(under, (ij[:, 0], ij[:, 1]), V[:, 2] - zmin)
  have = np.isfinite(under)   # cells under some part of the thing (footprint seen from above)
  c = (np.asarray(com, float)[:2] if com is not None else V[:, :2].mean(0))
  res = None
  for k in range(int(round(cap * 1000)) + 1):
    d = k / 1000.0; seat = have & (under <= d + seat_gap)
    if seat.sum() == 0: continue
    ci, cj = np.nonzero(seat); P = np.c_[lo[0] + (ci + 0.5) * g, lo[1] + (cj + 0.5) * g]
    H = _hull(P); m = _margin(H, c); share = seat.sum() / max(1, have.sum())
    npatch = _patches(seat)[0] if share < seat_min else 0
    # separate feet (legs, tyres, runners) count only when they spread over the footprint: specks of noise under a
    # round pot's crown are not feet (12 Dec: a 1%-seated pot passed on 13 specks)
    spread = _area(H) / max(_area(_hull(np.c_[lo[0] + (np.nonzero(have)[0] + 0.5) * g, lo[1] + (np.nonzero(have)[1] + 0.5) * g])), 1e-9)
    if m > 0 and (share >= seat_min or (npatch >= 3 and (spread >= E('SETTLE_SPREAD', '0.25') or m >= E('SETTLE_MARGIN', '0.03') * ext))):
      res = {'settle_m': d, 'seated_share': round(float(share), 3), 'patches': int(npatch), 'spread': round(float(spread), 2), 'com_margin_m': round(m, 4)}; break
  if res is None:
    seat = have & (under <= cap + seat_gap); share = seat.sum() / max(1, have.sum())
    return {'settle_m': None, 'cap_m': cap, 'seated_share_at_cap': round(float(share), 3), 'verdict': 'FAIL',
            'issues': ['even settled %.0f mm into the ground it bears on only %.0f%% of its underside around its centre of mass: '
                       'balanced on a point or edge, reads pasted' % (cap * 1000, share * 100)]}
  res.update({'cap_m': cap, 'verdict': 'PASS', 'issues': []}); return res
