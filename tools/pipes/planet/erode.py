# Fluvial shaping of Veyra's land (numpy + heapq): relief from noise has no drainage structure (its rivers branch
# like a comb: Horton ratio ~5.8, Hack exponent ~0.49), while every real landscape is cut by the rivers that drain it.
# Method (stream-power law at steady state, after Cordonnier et al. 2016 "Large scale terrain generation from tectonic
# uplift and fluvial erosion"): the noise relief is read as UPLIFT rate U (ranges rise fastest); rivers cut at
# E = K A^0.5 S (Whipple & Tucker 1999, concavity 0.5); at steady state E = U, so along each river path
#   h(cell) = h(receiver) + step_km * U / (K * A^0.5)
# solved down the drainage tree from the sea, then drainage is re-routed on the new surface and solved again (a few
# passes reach a fixed point). Done at a working grid (~40 km cells, the scale of valleys seen from orbit); the change
# is upsampled onto the full map, whose finer hills stay. veyra_height.py then remaps by rank onto Earth hypsometry,
# so the amount of lowland/highland is unchanged; only WHERE the valleys and ridges run changes. The carved surface is
# blended in by zonal wetness (dry belts keep closed basins). Routing is Rho8 (no 45-degree hatching). infill() then
# fills wet hollows shallower than keep_m with sediment (alluvial plains), so only deep lows stay lakes.
import math, heapq
import numpy as np
from scipy import ndimage
from climate import P_LAT

def _drain(h, land):
  # priority flood from the sea (Barnes et al. 2014); receiver = steepest drop by true distance among flooded cells
  H, W = h.shape; N = H * W; rec = np.full(N, -1, np.int64); done = ~land.ravel().copy(); order = []; pq = []
  coast = land & ndimage.binary_dilation(~land, structure=np.ones((3, 3)))
  for i in np.flatnonzero(coast): heapq.heappush(pq, (float(h.flat[i]), int(i))); done[i] = True
  nb = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
  fill = h.ravel().astype(np.float64).copy()
  while pq:
    z, c = heapq.heappop(pq); order.append(c); i, j = divmod(c, W)
    for di, dj in nb:
      ii = i + di
      if ii < 0 or ii >= H: continue
      n_ = ii * W + (j + dj) % W
      if done[n_]: continue
      done[n_] = True; rec[n_] = c; fill[n_] = max(fill[n_], z + 1e-3); heapq.heappush(pq, (fill[n_], n_))
  return rec, np.array(order, np.int64), fill.reshape(H, W)

def _rho8(f, land, rec, dx, dy, rng):
  # Rho8 receivers (Fairfield & Leymarie 1991): steepest drop, with diagonal steps lengthened by a random 1/(2 - rho),
  # rho ~ U(0, 1), so on average flow follows the true slope instead of the 8 grid directions (plain D8 carves straight
  # parallel valleys at 45 deg: visible hatching). Only strictly lower neighbours, so the flood order stays valid.
  H, W = f.shape; I, J = np.mgrid[0:H, 0:W]; best = np.zeros((H, W)); out = rec.reshape(H, W).copy()
  for di, dj in [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]:
    ii = np.clip(I + di, 0, H - 1); jj = (J + dj) % W; ok = (I + di >= 0) & (I + di < H) & land[ii, jj]
    d = np.sqrt((dj * dx[I]) ** 2 + (di * dy) ** 2)
    if di and dj: d = d * (2.0 - rng.random((H, W))) / np.sqrt(2.0)
    sl = (f - f[ii, jj]) / d; m = ok & (sl > best) & land
    best[m] = sl[m]; out[m] = (ii * W + jj)[m]
  return out.ravel()

def steady(U, land, passes=6, seed=7):
  H, W = U.shape; lat = (0.5 - (np.arange(H) + 0.5) / H) * np.pi
  dx = (40075.0 / W) * np.cos(lat); dy = 20037.5 / H; cell = dx[:, None] * dy * np.ones((1, W))
  rng = np.random.default_rng(seed)
  h = U.astype(np.float64).copy()
  for p in range(passes):
    # tiny jitter: a flat uplift field would otherwise route in straight parallel lines
    rec, order, fz = _drain(h + rng.normal(0, 1e-3 * (np.std(h[land]) + 1e-9), h.shape) * land, land)
    rec = _rho8(fz, land, rec, dx, dy, rng)
    a = (cell * land).ravel().copy()
    for c in order[::-1]:
      r = rec[c]
      if r >= 0: a[r] += a[c]
    ci, cj = np.divmod(np.arange(H * W), W); rr = np.maximum(rec, 0); ri, rj = np.divmod(rr, W)
    dj = np.minimum((cj - rj) % W, (rj - cj) % W); step = np.sqrt((dj * dx[ci]) ** 2 + ((ci - ri) * dy) ** 2)
    s = step * U.ravel() / np.sqrt(np.maximum(a, 1e-9))              # rise over each step at steady state (K = 1: scale is remapped later)
    hn = np.zeros(H * W)
    for c in order:
      r = rec[c]
      hn[c] = s[c] + (hn[r] if r >= 0 else 0.0)
    h = hn.reshape(H, W)
  return h

def shape(m, land, work_w=1024, mix=0.55, passes=6):
  # m: full-resolution land heights (sea ignored); returns m with the drainage-cut coarse relief swapped in
  H, W = m.shape; f = W // work_w
  mc = m.reshape(H // f, f, W // f, f).mean(axis=(1, 3)); lc = land.reshape(H // f, f, W // f, f).mean(axis=(1, 3)) > 0.5
  U = np.where(lc, np.maximum(mc, 0) + 0.05 * np.maximum(mc[lc], 0).mean() + 1.0, 0.0)   # uplift ~ relief, never zero on land
  hs = steady(U, lc, passes)
  # rescale the steady surface onto the coarse relief by rank (same height distribution, new arrangement)
  o1 = np.argsort(hs[lc]); o2 = np.sort(mc[lc]); er = np.zeros_like(mc); tmp = np.empty(o1.size); tmp[o1] = o2; er[lc] = tmp
  # rivers cut only where runoff reaches the sea: in the dry belts (Hadley descent, rain < ~600 mm) basins stay closed
  # (Earth's endorheic land, ~18 %, is nearly all desert/steppe), so the carved surface is blended in by zonal wetness
  latc = (0.5 - (np.arange(H // f) + 0.5) / (H // f)) * 180
  wet = np.clip((np.interp(np.abs(latc), *P_LAT) - 500.0) / 700.0, 0.0, 1.0)[:, None]
  k = mix * wet
  new = np.where(lc, k * er + (1 - k) * mc, mc)
  delta = ndimage.zoom(new - mc, f, order=1, mode='grid-wrap', grid_mode=True)
  return np.where(land, np.maximum(m + delta, 2.0), m)

def infill(m, land, work_w=2048, keep_m=250.0):
  # sediment fills the shallow closed hollows of wet country (alluvial plains: Po, Pannonian, Ganges): rivers carry
  # their load into a low until it spills. Only lows deeper than keep_m stay as lakes (rifts, glacial troughs), and
  # dry (Koppen B) country keeps its closed basins (salt pans, terminal lakes). Done at the river grid (~20 km cells).
  H, W = m.shape; f = max(W // work_w, 1); h = m.reshape(H // f, f, W // f, f).mean(axis=(1, 3))
  lc = land.reshape(H // f, f, W // f, f).mean(axis=(1, 3)) > 0.5; hc = np.where(lc, np.maximum(h, 1.0), -1.0)
  from climate import climate
  wet = climate(np.where(lc, hc, -100.0).astype(np.float32))['aridity']   # rain / Koppen dry threshold (< 1 = B climate)
  # filled surface: flood from the sea, each cell at least its flooding neighbour's level
  fill = _fill(hc, lc)
  dep = lc & (fill - hc > 0.5); lab, n = ndimage.label(dep, structure=np.ones((3, 3)))
  if n == 0: return m
  idx = np.arange(1, n + 1); depth = ndimage.maximum(fill - hc, lab, idx); wm = ndimage.mean(wet, lab, idx)
  go = np.zeros(n + 1, bool); go[1:] = (np.asarray(depth) < keep_m) & (np.asarray(wm) > 1.0)   # not in dry (B) climates
  d = np.where(go[lab], fill - hc, 0.0)
  delta = ndimage.zoom(d, f, order=1, mode='grid-wrap', grid_mode=True) if f > 1 else d
  return np.where(land, m + np.maximum(delta, 0.0), m)

def _fill(h, land):
  H, W = h.shape; N = H * W; done = ~land.ravel().copy(); pq = []; fill = h.ravel().astype(np.float64).copy()
  coast = land & ndimage.binary_dilation(~land, structure=np.ones((3, 3)))
  for i in np.flatnonzero(coast): heapq.heappush(pq, (float(h.flat[i]), int(i))); done[i] = True
  nb = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
  while pq:
    z, c = heapq.heappop(pq); i, j = divmod(c, W)
    for di, dj in nb:
      ii = i + di
      if ii < 0 or ii >= H: continue
      n_ = ii * W + (j + dj) % W
      if done[n_]: continue
      done[n_] = True; fill[n_] = max(fill[n_], z); heapq.heappush(pq, (fill[n_], n_))
  return fill.reshape(H, W)
