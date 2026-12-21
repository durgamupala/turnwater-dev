#!/usr/bin/env python3
"""Sea for a coastal game region (era III). Run after region.py + rivers.py:
  python3 tools/game/coast.py TERRAIN_OUT_DIR game/public/regions/<name>
GLO-30 reads the sea as a flat ~0 m sheet. Every cell at or below SEA_CUT (absolute metres) that touches the region
edge through other such cells is sea (inland pools under SEA_CUT too, they are sea lochs here). The sea bed is carved
from the shoreline: a short steep shelf (rocky west-coast shore), then a gentle slope to MAX_DEPTH, with low noise.
The shore band just above the water gets the mud/rock layers (wet, weed-dark), not meadow.
Writes height.bin (re-encoded with the new minimum), water.bin (sea cells wet at level 0 m absolute, rivers kept),
layers/rock webp, and region.json 'sea': {level_m (in game y), cells}. Game: src/world/sea.ts draws one coarse sea
plane instead of per-cell river quads for these cells (water.bin flag: sea cells carry level SEA_Y and flow 0,0)."""
import sys, os, json
import numpy as np
from PIL import Image
from scipy import ndimage
src, dst = sys.argv[1], sys.argv[2]
SEA_CUT, MAX_DEPTH, SMOOTH_M = 0.6, 14.0, 14.0
reg = json.load(open(os.path.join(dst, 'region.json'))); N = reg['res']; cell = reg['cell_m']; lo, hi = reg['height_min_m'], reg['height_max_m']
h = np.fromfile(os.path.join(dst, 'height.bin'), '<u2').reshape(N, N).astype(np.float64) / 65535 * (hi - lo) + lo   # absolute metres
W0 = np.fromfile(os.path.join(dst, 'water.bin'), '<u2').reshape(N, N)
riv = W0 > 0; rivlvl = np.where(riv, (W0.astype(np.float64) - 1) / 65534 * (hi - lo) + lo, 0)
low = ndimage.binary_opening(h <= SEA_CUT, iterations=2)
lab, n = ndimage.label(low); edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
sea = np.isin(lab, list(edge)) | (low & (ndimage.sum(np.ones_like(h), lab, range(n + 1))[lab] * cell * cell > 40000))
sea = ndimage.binary_closing(sea, iterations=3) & (h <= SEA_CUT + 0.8)
# GLO-30 is 30 m pixels: the mask above follows them, and the coast came out as 30 m stair-steps. Smooth the outline.
sea = ndimage.gaussian_filter(sea.astype(np.float32), SMOOTH_M / cell) > 0.5
# distance from the shore into the sea (m), and from the sea onto the land
dsea = ndimage.distance_transform_edt(sea) * cell; dland = ndimage.distance_transform_edt(~sea) * cell
rng = np.random.default_rng(56); nz = ndimage.gaussian_filter(rng.standard_normal((N, N)), 6); nz /= np.abs(nz).max()
# a gentle shore both ways (6 cm per m): the terrain's far LOD (31 m triangles) cuts a sharp 1.2 m shore step into a zig-zag
# coastline where it meets the flat sea; a smooth ramp keeps the crossing where it really is
bed = -(np.minimum(0.05 + dsea * 0.06, 4.5) + np.clip(dsea - 75, 0, None) * 0.035)   # 4.5 m at 75 m out, then 3.5 m per 100 m
bed = np.maximum(bed, -MAX_DEPTH) + nz * 0.8 * np.clip(dsea / 30, 0, 1)
hn = np.where(sea, np.minimum(h, bed), h)
# land right at the waterline rises out of the sea: the 0.6 m DEM shelf would leave flat wet plates at sea level
shore = (~sea) & (dland < 30)
hn = np.where(shore, np.maximum(hn, 0.05 + dland * 0.06 + nz * 0.1 * np.clip(dland / 10, 0, 1)), hn)
lo2 = min(lo, float(hn.min()) - 0.5)
H = np.clip(np.round((hn - lo2) / (hi - lo2) * 65535), 0, 65535).astype('<u2'); H.tofile(os.path.join(dst, 'height.bin'))
lvl = np.where(sea, 0.0, rivlvl); wet = sea | riv
Wt = np.where(wet, np.clip(np.round((lvl - lo2) / (hi - lo2) * 65534), 0, 65534) + 1, 0).astype('<u2'); Wt.tofile(os.path.join(dst, 'water.bin'))
F = np.fromfile(os.path.join(dst, 'flow.bin'), np.int8).reshape(N, N, 2); F[sea] = 0; F.tofile(os.path.join(dst, 'flow.bin'))
# ground layers on the region's own (coarser) grid: wet weedy rock + mud along the shore, sand-mud below the tide line
L = np.asarray(Image.open(os.path.join(dst, 'layers.webp')).convert('RGB')).astype(np.float64); R = np.asarray(Image.open(os.path.join(dst, 'rock.webp')).convert('L')).astype(np.float64)
M = L.shape[0]; zoom = M / N
dl = ndimage.zoom(dland, zoom, order=1)[:M, :M]; ss = ndimage.zoom(sea.astype(float), zoom, order=1)[:M, :M] > 0.5
band = np.clip(1 - dl / 9, 0, 1); band[ss] = 1
L[..., 0] *= 1 - band; L[..., 1] *= 1 - band; L[..., 2] = np.maximum(L[..., 2], band * 255 * 0.55)
R = np.maximum(R, band * 255 * 0.6 * (0.5 + 0.5 * ndimage.zoom(nz, zoom, order=1)[:M, :M] ** 0))
Image.fromarray(np.clip(L, 0, 255).astype(np.uint8)).save(os.path.join(dst, 'layers.webp'), lossless=True)
Image.fromarray(np.clip(R, 0, 255).astype(np.uint8)).save(os.path.join(dst, 'rock.webp'), lossless=True)
# no woods in the sea
C = np.asarray(Image.open(os.path.join(dst, 'cover.webp')).convert('RGB')).copy(); MC = C.shape[0]
sc = ndimage.zoom(ndimage.binary_dilation(sea, iterations=2).astype(float), MC / N, order=1)[:MC, :MC] > 0.3; C[sc] = 0
Image.fromarray(C).save(os.path.join(dst, 'cover.webp'), lossless=True)
reg['height_min_m'] = lo2; reg['sea'] = {'level_m': -lo2, 'cells': int(sea.sum()), 'share': round(float(sea.mean()), 3), 'max_depth_m': MAX_DEPTH}
reg['water']['wet_share'] = round(float(wet.mean()), 4)
json.dump(reg, open(os.path.join(dst, 'region.json'), 'w'), indent=1)
print('COAST sea share', round(float(sea.mean()), 3), 'game sea y', round(-lo2, 2), 'min bed', round(float(hn.min()), 1))
