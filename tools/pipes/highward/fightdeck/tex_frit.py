#!/usr/bin/env python3
"""Frit map for the glass bridge floor panels (one 1.5 m bay x the clear width): ceramic frit dots 12 mm at 30 mm
pitch (staggered) over the walking field and a solid 60 mm frit border round each pane (hides the setting blocks and
edge seal, as on real structural glass floors). frit_d.png = base colour (clear glass tint / light grey ceramic),
frit_t.png = transmission (1 clear, 0 frit). python3 tex_frit.py OUT_DIR [bay_m clear_w_m]"""
import sys, os, numpy as np
from PIL import Image
OUT = sys.argv[1]; BX = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5; BY = float(sys.argv[3]) if len(sys.argv) > 3 else 3.28
W, H = 512, 1024   # u along the span (BX), v across (BY)
u = (np.arange(W) + 0.5) / W * BX; v = (np.arange(H) + 0.5) / H * BY; uu, vv = np.meshgrid(u, v)
p = 0.03; r = 0.006
row = np.floor(vv / (p * 0.866)); cu = (np.round((uu - (row % 2) * p / 2) / p)) * p + (row % 2) * p / 2; cv = (row + 0.5) * p * 0.866
d = np.hypot(uu - cu, vv - cv); px = BX / W
dots = np.clip((r - d) / px + 0.5, 0, 1)
border = np.clip((0.06 - np.minimum(np.minimum(uu, BX - uu), np.minimum(vv, BY - vv))) / px + 0.5, 0, 1)
frit = np.maximum(dots, border)
clear = np.array([0.86, 0.93, 0.91]); cer = np.array([0.72, 0.73, 0.72])   # sRGB-ish targets, stored as sRGB
col = clear[None, None] * (1 - frit[..., None]) + cer[None, None] * frit[..., None]
os.makedirs(OUT, exist_ok=True)
Image.fromarray((col * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, 'frit_d.png'))
t = 1 - frit; Image.fromarray((np.dstack([t, t, t]) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, 'frit_t.png'))
print('FRIT', W, H, 'coverage %.3f' % frit.mean())
