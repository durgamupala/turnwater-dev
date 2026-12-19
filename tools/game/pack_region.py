#!/usr/bin/env python3
"""Pack a region's raw grids for phones: python3 tools/game/pack_region.py game/public/regions/valley
height.bin (uint16) -> height.d16.pack: per-row delta along x (int16, wraps), low-byte plane then high-byte plane, gzip -9
(8.4 MB -> ~2 MB); water.bin / flow.bin -> <name>.pack (gzip; not .gz, which dev servers serve as Content-Encoding). src/world/terrain.ts unpacks (DecompressionStream)."""
import sys, json, gzip, numpy as np
d = sys.argv[1]; r = json.load(open(f'{d}/region.json'))['res']
h = np.fromfile(f'{d}/height.bin', np.uint16).reshape(r, r)
dl = np.diff(h.astype(np.int32), axis=1, prepend=0).astype(np.int16).view(np.uint16)
open(f'{d}/height.d16.pack', 'wb').write(gzip.compress(np.concatenate([(dl & 255).astype(np.uint8).ravel(), (dl >> 8).astype(np.uint8).ravel()]).tobytes(), 9))
for n in ('water', 'flow'):
  try: open(f'{d}/{n}.pack', 'wb').write(gzip.compress(open(f'{d}/{n}.bin', 'rb').read(), 9))
  except FileNotFoundError: pass
print('packed', d)
