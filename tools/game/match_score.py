#!/usr/bin/env python3
"""Score a render-match pair: python3 tools/game/match_score.py CYCLES.png GAME.png MASK.png
Inside the subject mask (from the game's mask render) compares mean colour, luma spread and per-pixel luma error;
outside it (ground below the horizon) the ground's mean colour. Prints JSON; PASS when the subject's mean colour is within
6% per channel (or 0.015 absolute), its luma contrast within 15% and per-pixel luma error under 0.08 (sRGB 0..1)."""
import sys, json
import numpy as np
from PIL import Image
a = np.asarray(Image.open(sys.argv[1]).convert('RGB'), np.float32) / 255
b = np.asarray(Image.open(sys.argv[2]).convert('RGB').resize(a.shape[1::-1]), np.float32) / 255
m = np.asarray(Image.open(sys.argv[3]).convert('L').resize(a.shape[1::-1]), np.float32) / 255 > 0.5
from scipy import ndimage
core = ndimage.binary_erosion(m, iterations=2)
lum = lambda x: x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
H = a.shape[0]; low = np.zeros_like(m); low[int(H * 0.8):] = True; gnd = low & ~ndimage.binary_dilation(m, iterations=6)
sa, sb = a[core].mean(0), b[core].mean(0); ga, gb = a[gnd].mean(0), b[gnd].mean(0)
ca, cb = lum(a[core]).std(), lum(b[core]).std(); err = float(np.abs(lum(a[core]) - lum(b[core])).mean())
ratio = (sb / np.maximum(sa, 1e-3)).tolist(); gratio = (gb / np.maximum(ga, 1e-3)).tolist()
# a near-black channel is judged absolute, not as a ratio
ok = all(abs(r - 1) < 0.06 or abs(float(sb[i] - sa[i])) < 0.015 for i, r in enumerate(ratio)) and abs(cb / max(ca, 1e-3) - 1) < 0.15 and err < 0.08
print(json.dumps({'subject_cycles': sa.round(3).tolist(), 'subject_game': sb.round(3).tolist(), 'subject_ratio': [round(r, 3) for r in ratio],
                  'contrast_ratio': round(float(cb / max(ca, 1e-3)), 3), 'luma_err': round(err, 4), 'ground_ratio': [round(r, 3) for r in gratio],
                  'mask_px': int(core.sum()), 'verdict': 'PASS' if ok else 'FIX'}))
