# Veyra's rivers from its relief and climate (numpy + heapq): where rain runs, how big each river is, which basins
# never reach the sea. Writes rivers_W.npz: receiver (flat index, -1 at an outlet), area_km2, discharge_m3s, order
# (Strahler), endorheic (bool), outlet kind.
#   python3 rivers.py CLIMATE.npz OUT.npz
# Method:
#   - runoff = P - ET, ET by Turc (1954): ET = P / sqrt(0.9 + (P / E0)^2), E0 = 300 + 25 T + 0.05 T^3 (mm/yr)
#   - drainage by priority flood (Barnes, Lehman & Mulla 2014): every land cell is reached from an outlet over the
#     lowest possible pass; the cell it was reached from is where it drains. Outlets are the sea and closed basins:
#     a low in dry country (aridity < 0.75) stays closed only if a lake as large as its hollow could evaporate the
#     whole basin's runoff (terminal-lake balance); otherwise it fills, spills and joins its neighbour's river.
#   - rivers: >= 10 m3/s mean flow from >= 8 cells (>= 2,000 km2) of catchment, none on ice caps (T_warm < 0)
#   - area and discharge accumulate from the far ends down (reverse flood order); Strahler order on the tree.
import sys, heapq, math
import numpy as np
from scipy import ndimage

ROUGH_M = 4.0   # m
SINK_DEPTH_M = 30.0
def lat_of(H): return (0.5 - (np.arange(H) + 0.5) / H) * 180

def runoff(P, T):
  E0 = np.maximum(300 + 25 * T + 0.05 * T ** 3, 50.0); ET = P / np.sqrt(0.9 + (P / E0) ** 2)
  return np.maximum(P - ET, 0.0)

def candidate_sinks(h, arid, sink_arid=0.75):
  # lows in dry country that MAY hold a terminal lake or salt pan; the water balance in network() decides
  land = h > 0; hs = ndimage.uniform_filter(h, 3, mode=('nearest', 'wrap'))
  mn = ndimage.minimum_filter(hs, 3, mode=('nearest', 'wrap'))
  return land & (hs <= mn) & (arid < sink_arid) & (ndimage.uniform_filter(arid, 9, mode=('nearest', 'wrap')) < sink_arid)

def drain(h, arid, sink_arid=0.5, sinks=None):
  H, W = h.shape; N = H * W; land = h > 0
  if sinks is None: sinks = candidate_sinks(h, arid, sink_arid)
  rec = np.full(N, -1, np.int64); done = np.zeros(N, bool); order = []; pq = []; fill = h.ravel().astype(np.float64).copy()
  sea = ~land
  # seeds: land cells touching the sea (outlet = the sea), dry sinks (outlet = themselves)
  coast = land & ndimage.binary_dilation(sea, structure=np.ones((3, 3)))
  for idx in np.flatnonzero(coast): heapq.heappush(pq, (float(h.flat[idx]), int(idx))); done[idx] = True
  for idx in np.flatnonzero(sinks):
    if not done[idx]: heapq.heappush(pq, (float(h.flat[idx]), int(idx))); done[idx] = True
  done[np.flatnonzero(sea)] = True
  nb = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
  while pq:
    z, c = heapq.heappop(pq); order.append(c); i, j = divmod(c, W)
    for di, dj in nb:
      ii = i + di
      if ii < 0 or ii >= H: continue
      n_ = ii * W + (j + dj) % W
      if done[n_]: continue
      done[n_] = True; rec[n_] = c; fill[n_] = max(float(h.flat[n_]), z + 1e-3)
      heapq.heappush(pq, (fill[n_], n_))
  return rec, np.array(order, np.int64), sinks, fill.reshape(H, W)

def network(C):
  h = C['height'].astype(np.float32); H, W = h.shape; land = h > 0
  lat = lat_of(H); cell = (40075.0 / W) * (20037.5 / H) * np.cos(np.radians(lat))[:, None] * np.ones((1, W))   # km2
  R = runoff(C['P'], C['T_mean'])
  # fine roughness (a few metres: boulders, levees, dunes, swales) that a coarse map leaves out: without it a filled
  # flat drains in straight parallel lines (Horton ratio 6.7); with it, in branching trees as real flats do
  rough = np.random.default_rng(31).normal(0, ROUGH_M, h.shape).astype(np.float32) * land
  # closed basins by water balance (terminal-lake balance, e.g. Mason et al. 1994): a dry low stays closed only if
  # the basin's whole runoff can evaporate from a lake no larger than the low itself at its spill height
  # (runoff * basin <= (E0 - P) * depression area); otherwise the lake rises, spills, and the basin joins its
  # neighbour's river (flood again without that sink). Shallow lows in wet country therefore always spill.
  R0 = runoff(C['P'], C['T_mean']); T = C['T_mean']; E0 = np.maximum(300 + 25 * T + 0.05 * T ** 3, 50.0)
  _, _, _, fill0 = drain(h + rough, C['aridity'], sinks=np.zeros_like(land))
  dlab, nd = ndimage.label(land & (fill0 - (h + rough) > 1.0), structure=np.ones((3, 3)))
  dep_area = np.bincount(dlab.ravel(), cell.ravel(), nd + 1); dep_area[0] = 0.0
  dep_depth = np.zeros(nd + 1); dep_depth[1:] = ndimage.maximum(fill0 - (h + rough), dlab, np.arange(1, nd + 1))
  dep_area[dep_depth < SINK_DEPTH_M] = 0.0   # a low must be deep enough to hold a terminal lake (as the lake rule below)
  sinks = candidate_sinks(h + rough, C['aridity'])
  for _ in range(6):
    rec, order, sinks, fill = drain(h + rough, C['aridity'], sinks=sinks)
    root = np.arange(H * W)
    for c in order:
      r = rec[c]
      if r >= 0: root[c] = root[r]
    vol = np.bincount(root, (R0 * cell * land).ravel(), H * W)
    si = np.flatnonzero(sinks.ravel()); evap = np.maximum(E0.ravel()[si] - C['P'].ravel()[si], 0.0)
    keep = vol[si] <= evap * dep_area[dlab.ravel()[si]]
    if keep.all(): break
    sinks = sinks.copy(); sinks.flat[si[~keep]] = False
  icecap = C['T_warm'] < 0                                  # ice sheets: water leaves as ice, not rivers (Koppen EF)
  lake = land & ~icecap & (fill - h > 30.0)                 # a deep low (>= 30 m) in a wet basin holds a lake up to its spill height; shallower
  # lows on unweathered generated relief would be silted or cut through on a real world (Earth lakes 1.8-3.7 % of land)
  area = (cell * land).ravel().astype(np.float64); Q = (R * cell * land).ravel() * 1e-3 * 1e6 / 3.156e7   # m3/s
  Lup = np.zeros(H * W)                                     # longest channel length upstream (km), for Hack's law
  # true length of each step: east-west spacing shrinks with cos(lat), diagonal steps are longer
  dx = (40075.0 / W) * np.cos(np.radians(lat)); dy = 20037.5 / H
  ci, cj = np.divmod(np.arange(H * W), W); rr = np.maximum(rec, 0); ri, rj = np.divmod(rr, W)
  dj = np.minimum((cj - rj) % W, (rj - cj) % W)
  step = np.sqrt((dj * dx[ci]) ** 2 + ((ci - ri) * dy) ** 2)
  for c in order[::-1]:
    r = rec[c]
    if r >= 0: area[r] += area[c]; Q[r] += Q[c]; Lup[r] = max(Lup[r], Lup[c] + step[c])
  # outlet of every cell (follow receivers): sea or dry sink
  root = np.arange(H * W)
  for c in order:
    r = rec[c]
    if r >= 0: root[c] = root[r]
  endo = land.ravel() & sinks.ravel()[root]
  # Strahler order on the river cells only (drainage area >= A_MIN km2)
  Q_MIN = 10.0; A_MIN = max(2000.0, 8 * float(np.median(cell[land])))   # a channel needs a catchment of several cells: at
  # coarse scales one wet cell alone makes 10 m3/s and every hillside would count as a river (Horton ratio 9)
  riv = (Q >= Q_MIN) & (area >= A_MIN) & land.ravel() & ~icecap.ravel()   # perennial rivers, none on ice caps
  order_s = np.zeros(H * W, np.int16); top = np.zeros(H * W, np.int16); cnt = np.zeros(H * W, np.int16)
  for c in order[::-1]:
    if not riv[c]: continue
    s = 1 if cnt[c] == 0 else (top[c] + 1 if cnt[c] >= 2 else top[c]); order_s[c] = s
    r = rec[c]
    if r >= 0 and riv[r]:
      if s > top[r]: top[r] = s; cnt[r] = 1
      elif s == top[r]: cnt[r] += 1
  return dict(receiver=rec, order_flood=order, area_km2=area.reshape(H, W).astype(np.float32), discharge_m3s=Q.reshape(H, W).astype(np.float32),
              length_km=Lup.reshape(H, W).astype(np.float32), strahler=order_s.reshape(H, W), endorheic=endo.reshape(H, W), river=riv.reshape(H, W), lake=lake, icecap=icecap, sinks=sinks, cell_km2=cell.astype(np.float32), runoff=R.astype(np.float32))

if __name__ == '__main__':
  C = dict(np.load(sys.argv[1])); N = network(C)
  np.savez_compressed(sys.argv[2], **{k: v for k, v in N.items() if k != 'order_flood'}, order_flood=N['order_flood'])
  land = C['height'] > 0; cell = N['cell_km2']
  print('RIVERS_DONE', sys.argv[2], 'endorheic %.3f' % float((cell * N['endorheic']).sum() / (cell * land).sum()),
        'largest basin %.2e km2' % float(N['area_km2'].max()), 'top discharge %.0f m3/s' % float(N['discharge_m3s'].max()), 'max order', int(N['strahler'].max()), 'lakes %.3f' % float((cell * N['lake']).sum() / (cell * land).sum()))
