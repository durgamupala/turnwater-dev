#!/usr/bin/env python3
"""Turn a terrain-pipeline region (tools/pipes/terrain/terrain.py output: real Copernicus GLO-30 landform) into the
files the game streams: height.bin (uint16 little-endian, metres = h/65535*(max-min)+min, row 0 = north), layers.webp
(R meadow, G dry grass, B mud/riverbank, A rock, as terrain.json says), cover.webp (as terrain.py writes it), rivers.webp, region.json.
  python3 tools/game/region.py TERRAIN_OUT_DIR game/public/regions/<name> [--name "Era I valley"]
Browsers decode 16-bit PNG to 8 bits, so the height goes out raw."""
import sys, os, json, shutil
import numpy as np
from PIL import Image
src, dst = sys.argv[1], sys.argv[2]; os.makedirs(dst, exist_ok=True)
tj = json.load(open(os.path.join(src, 'terrain.json')))
h = np.asarray(Image.open(os.path.join(src, 'height.png'))).astype(np.uint16)
h.astype('<u2').tofile(os.path.join(dst, 'height.bin'))
Image.open(os.path.join(src, 'layers.png')).convert('RGBA').save(os.path.join(dst, 'layers.webp'), lossless=True, exact=True)
for n in ('cover', 'rivers'):
    p = os.path.join(src, n + '.png')
    if os.path.exists(p): Image.open(p).convert('RGB' if n == 'cover' else 'L').save(os.path.join(dst, n + '.webp'), lossless=True)
reg = {'res': h.shape[0], 'size_m': tj['size_km'] * 1000, 'cell_m': tj['cell_m'], 'height_min_m': tj['height_min_m'], 'height_max_m': tj['height_max_m'],
       'layers': tj['layers'], 'source': {'lat': tj['lat'], 'lon': tj['lon']}, 'attribution': tj['attribution'], 'terrain_gate': tj.get('gate')}
json.dump(reg, open(os.path.join(dst, 'region.json'), 'w'), indent=1)
print('REGION', dst, reg['res'], reg['size_m'])
