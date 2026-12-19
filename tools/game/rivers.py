#!/usr/bin/env python3
"""River channels for a game region (the terrain pipeline's gate says "drainage not channelised": its rivers.png is a
flow map, the DEM has no carved beds). Carves a bed under every channel and writes the water surface:
  python3 tools/game/rivers.py TERRAIN_OUT_DIR game/public/regions/<name> [--trunk-width 26]
- channels = rivers.png >= 0.5 (>= ~0.5 km2 local catchment); width 3 m -> 7 m with flow; the saturated trunk that
  crosses the region (the real main river; its catchment lies mostly outside the 4 km tile) gets --trunk-width.
- water level along each channel = the DEM's own channel height (a big river's DEM IS its water surface), smoothed;
  depth 0.35 m + 5% of width, parabolic bed, a soft bank to 0.15 m above the water.
Writes height.bin (carved, same encoding as region.py), water.bin (uint16, 0 = dry, else level in height units + 1),
flow.bin (int8 x,z downstream direction * 127 per cell), and region.json "water"."""
import sys, os, json
import numpy as np
from PIL import Image
from scipy import ndimage
src, dst = sys.argv[1], sys.argv[2]
TRUNK = float(sys.argv[sys.argv.index('--trunk-width') + 1]) if '--trunk-width' in sys.argv else 26.0
reg = json.load(open(os.path.join(dst, 'region.json'))); cell = reg['cell_m']; lo, hi = reg['height_min_m'], reg['height_max_m']
UP = int(sys.argv[sys.argv.index('--up') + 1]) if '--up' in sys.argv else 2   # finer grid so a 3-7 m stream has a real bed
h16 = np.asarray(Image.open(os.path.join(src, 'height.png'))).astype(np.float64); N0 = h16.shape[0]
R0 = np.asarray(Image.open(os.path.join(src, 'rivers.png')).convert('L')).astype(np.float64) / 255
N = (N0 - 1) * UP + 1; cell = reg['size_m'] / (N - 1)
yy, xx = np.mgrid[0:N, 0:N] / UP
h = ndimage.map_coordinates(h16, [yy, xx], order=3, mode='nearest') / 65535 * (hi - lo)   # metres above the tile minimum (the game's y)
R = ndimage.map_coordinates(R0, [yy, xx], order=1, mode='nearest')
# one-cell centrelines on the fine grid: each coarse channel cell, plus the midpoints between channel neighbours
c0 = R0 >= 0.5; centre = np.zeros((N, N), bool); centre[::UP, ::UP] = c0
for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
  a = c0 & np.roll(np.roll(c0, -dy, 0), -dx, 1)
  if dx == -1: a[:, 0] = False
  if dx == 1: a[:, -1] = False
  if dy == 1: a[-1, :] = False
  for k in range(1, UP):
    ys, xs = np.nonzero(a); centre[ys * UP + k * dy, xs * UP + k * dx] = True
    R[ys * UP + k * dy, xs * UP + k * dx] = np.minimum(R0[ys, xs], R0[ys + dy, xs + dx])   # flow of the reach it joins, not a blend with the banks
R = np.where(centre, np.maximum(R, 0.5), R)
lab, n = ndimage.label(centre & (R >= 0.99), structure=np.ones((3, 3)))
sz = ndimage.sum(np.ones_like(R), lab, range(1, n + 1)) if n else np.array([])
trunk = (lab == (int(np.argmax(sz)) + 1)) if n and sz.max() * cell > 600 else np.zeros_like(centre)
W = np.where(centre, 3.0 + 4.0 * np.clip((R - 0.5) / 0.5, 0, 1), 0.0); W[trunk] = TRUNK
# the trunk's width also spreads a little up the network where it joins (no 26 m -> 7 m step)
# smoothed channel level: normalised gaussian over channel cells only, then never above the raw channel height
sig = 3.0
num = ndimage.gaussian_filter(np.where(centre, h, 0), sig); den = ndimage.gaussian_filter(centre.astype(float), sig)
lev = num / np.maximum(den, 1e-6)
# a flow line routed over a pit-filled copy can run on cells a few cm ABOVE the plain beside it: the water must sit
# below the lowest ground across its own width plus a bank cell on each side
for wide in (False, True):
  rad = int(np.ceil((TRUNK if wide else 7.0) / 2 / cell)) + 2; fp = np.hypot(*np.mgrid[-rad:rad + 1, -rad:rad + 1]) <= rad
  mn = ndimage.minimum_filter(h, footprint=fp); sel = centre & (trunk if wide else ~trunk); lev[sel] = np.minimum(lev[sel], mn[sel] - 0.2)
lev = np.where(centre, np.minimum(lev, h), 0)
# downstream must not rise: repeat a few passes of "a channel cell's level <= the highest neighbour channel level below it"
dist, (iy, ix) = ndimage.distance_transform_edt(~centre, return_indices=True)
d = dist * cell; Wn = W[iy, ix]; L = lev[iy, ix]; depth = 0.35 + 0.05 * Wn
half = Wn / 2; inside = d <= half
prof = np.sqrt(np.clip(1 - (d / np.maximum(half, 1e-3)) ** 2, 0, 1))
bank = (~inside) & (d <= half + 2.5 * depth + cell)
t = np.clip((d - half) / (2.5 * depth + cell), 0, 1); t = t * t * (3 - 2 * t)
hn = h.copy()
hn[inside] = np.minimum(h[inside], L[inside] - depth[inside] * np.maximum(prof[inside], 0.25))
hn[bank] = np.minimum(h[bank], (L[bank] + 0.15) * (1 - t[bank]) + h[bank] * t[bank])
# water: wet cells plus one cell margin (its triangles reach under the bank; the bank hides the edge)
wet = ndimage.binary_dilation(inside, iterations=1) & (d <= half + cell * 1.5)
lvl = np.where(wet, L, 0)
# downstream direction: minus the gradient of a strongly smoothed level field over the channel network
Ls = ndimage.gaussian_filter(np.where(d < 40, L, 0), 4) / np.maximum(ndimage.gaussian_filter((d < 40).astype(float), 4), 1e-6)
gz, gx = np.gradient(Ls); g = np.hypot(gx, gz) + 1e-9; fx, fz = -gx / g, -gz / g
# write
H = np.clip(np.round(hn / (hi - lo) * 65535), 0, 65535).astype('<u2'); H.tofile(os.path.join(dst, 'height.bin'))
Wt = np.where(wet, np.clip(np.round(lvl / (hi - lo) * 65534), 0, 65534) + 1, 0).astype('<u2'); Wt.tofile(os.path.join(dst, 'water.bin'))
F = np.stack([np.round(fx * 127), np.round(fz * 127)], -1).astype(np.int8); F.tofile(os.path.join(dst, 'flow.bin'))
reg['res'] = N; reg['cell_m'] = cell; reg['up'] = UP
reg['water'] = {'channels': 'rivers >= 0.5', 'width_m': [3, 7], 'trunk_width_m': TRUNK, 'trunk_cells': int(trunk.sum()), 'wet_share': round(float(wet.mean()), 4),
                'files': 'water.bin uint16 (0 dry, else level*65534/(max-min)+1), flow.bin int8 xz*127'}
json.dump(reg, open(os.path.join(dst, 'region.json'), 'w'), indent=1)
print('RIVERS wet', round(float(wet.mean()), 4), 'trunk cells', int(trunk.sum()), 'max carve', round(float((h - hn).max()), 2))
