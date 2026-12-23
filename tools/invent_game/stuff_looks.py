#!/usr/bin/env python3
"""The looks of every stuff the engine knows, for the game: one small set of photo scans shared by all inventions.
   python3 stuff_looks.py PIPES_DIR ENGINE_MATERIALS.json...   -> game/public/invent/stuff.json + scans/*.webp (512 px)
From tools/pipes/minds/looks.json (real measured colours; the scan gives only its grain) and the engine's own metal
reflectances. Each scan is stored grey, so the game tints it to the stuff's colour."""
import json, os, sys
import numpy as np
from PIL import Image
pipes, metals = sys.argv[1], {f: json.load(open(f)) for f in sys.argv[2:]}; HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', '..', 'game', 'public', 'invent')
L = json.load(open(os.path.join(pipes, 'tools/pipes/minds/looks.json'))); os.makedirs(os.path.join(OUT, 'scans'), exist_ok=True)
dirs = [os.path.join(pipes, 'tools/pipes/minds', d) for d in L['scan_dirs']] + [os.path.join(HERE, '..', '..', 'game', 'public', 'tex', 'pbr')]
path = lambda n: next(p for p in (os.path.join(d, n) for d in dirs) if os.path.exists(p))
lin = lambda x: np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
def f0(s, o=None):   # the metal's reflectance, wherever the engine's file keeps it
  for k, v in (metals if o is None else o).items():
    if isinstance(v, dict):
      if k == s and 'f0_rgb' in v: return v['f0_rgb']
      r = f0(s, v)
      if r: return r
out, scans = {}, {}
for s, k in L['looks'].items():
  if k.get('clear'): out[s] = {'clear': True, 'rgb': k['albedo'], 'rough': k['rough'], 'ior': k.get('ior', 1.5)}; continue
  n = k['scan']
  if n not in scans:
    im = Image.open(path(n + '_d.webp')).convert('RGB').resize((512, 512), Image.LANCZOS); a = lin(np.asarray(im, np.float32) / 255); g = a @ np.array([0.2126, 0.7152, 0.0722]); mean = a.reshape(-1, 3).mean(0)
    v = np.clip(g / g.mean() * 0.5, 0, 1); Image.fromarray((v * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, 'scans', n + '_g.webp'), quality=80)   # 0.5 = the mean of the scan
    Image.open(path(n + '_n.webp')).convert('RGB').resize((512, 512), Image.LANCZOS).save(os.path.join(OUT, 'scans', n + '_n.webp'), quality=82); scans[n] = [round(float(x), 4) for x in mean]
  rgb = k['albedo']
  if rgb == 'f0': rgb = [round(c * k.get('dim', 1.0), 4) for c in f0(s)]
  if rgb is None: rgb = scans[n]
  out[s] = {'scan': n, 'rgb': rgb, 'contrast': k.get('contrast', 1.0), 'rough': k['rough'], 'metal': k.get('metal', 0.0), 'tile': k.get('tile_m', 0.5)}
json.dump({'source': 'scans: Poly Haven (CC0 1.0)', 'stuff': out}, open(os.path.join(OUT, 'stuff.json'), 'w'), indent=1)
print(len(out), 'stuffs,', len(scans), 'scans,', sum(os.path.getsize(os.path.join(OUT, 'scans', f)) for f in os.listdir(os.path.join(OUT, 'scans'))) // 1000, 'KB')
