# Procedural fur-strand alpha atlas for fur cards (no scan data, safe to commit outputs).
#   python3 fur_atlas.py OUT.png [W H]   4 card variants side by side; v=0 root (bottom row), v=1 tip (top row)
# Roots start at random heights and fade in, so a card's root edge never shows as a straight line.
# FUR_COLS columns (4), FUR_WID px range (1.2,3.0); strands cluster at the column centre so card side edges are wispy.
# FUR_CLUMP 0..1 pulls tips together (fur locks).
# env FUR_ROOT "48,32,22" FUR_TIP "120,86,58" (sRGB), FUR_N strands per variant (260)
import sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFilter
OUT = sys.argv[1]; W = int(sys.argv[2]) if len(sys.argv) > 2 else 1024; H = int(sys.argv[3]) if len(sys.argv) > 3 else 512
rgb = lambda k, d: np.array([float(x) for x in os.environ.get(k, d).split(',')])
R0, T0 = rgb('FUR_ROOT', '48,32,22'), rgb('FUR_TIP', '120,86,58'); N = int(os.environ.get('FUR_N', '260'))
S = 2; w, h = W * S, H * S; col = Image.new('RGB', (w, h)); a = Image.new('L', (w, h)); dc = ImageDraw.Draw(col); da = ImageDraw.Draw(a)
C = int(os.environ.get('FUR_COLS', '4')); WMIN, WMAX = [float(x) for x in os.environ.get('FUR_WID', '1.2,3.0').split(',')]
rng = np.random.default_rng(7); cw = w // C
for v in range(C):
  x0 = v * cw
  for i in range(N):
    rx = x0 + np.clip(rng.normal(0.5, 0.16), 0.1, 0.9) * cw; L = rng.uniform(0.55, 0.98) * h; bend = rng.normal(0, 0.09) * cw
    wid = rng.uniform(WMIN, WMAX) * S; tone = rng.uniform(0.75, 1.2); seg = 14
    y0 = h - 1 - rng.uniform(0, 0.14) * h; L = min(L, y0 - 2)
    cx = x0 + cw * 0.5 + rng.normal(0, 0.06) * cw; CL = float(os.environ.get('FUR_CLUMP', '0'))
    pts = [(rx + (cx - rx) * CL * t ** 1.4 + bend * (t ** 1.6) + rng.normal(0, 0.4), y0 - t * L) for t in np.linspace(0, 1, seg)]
    for k in range(seg - 1):
      t = k / (seg - 1); c = np.clip((R0 * (1 - t ** 1.3) + T0 * t ** 1.3) * tone, 0, 255).astype(int)
      ww = max(1, int(round(wid * (1 - 0.85 * t)))); al = int(255 * (1 - 0.55 * t ** 2) * min(1, (t + 0.02) / float(os.environ.get('FUR_FADE', '0.12'))))
      dc.line([pts[k], pts[k + 1]], fill=tuple(c), width=ww); da.line([pts[k], pts[k + 1]], fill=al, width=ww)
col = col.resize((W, H), Image.LANCZOS); a = a.resize((W, H), Image.LANCZOS)
# bleed colour under transparent texels so mips/clip edges do not go black
c = np.asarray(col).astype(float); al = np.asarray(a).astype(float) / 255
blur = np.asarray(col.filter(ImageFilter.GaussianBlur(6))).astype(float); ab = np.asarray(a.filter(ImageFilter.GaussianBlur(6))).astype(float)[..., None] / 255
fill = np.where(ab > 1e-3, blur / np.maximum(ab, 1e-3), R0 * 0.8); c = np.where(al[..., None] > 0.05, c / np.maximum(al[..., None], 0.05) * np.minimum(al[..., None] / 0.05, 1), fill)
out = np.dstack([np.clip(c, 0, 255), al * 255]).astype(np.uint8); Image.fromarray(out, 'RGBA').save(OUT); print('FUR_ATLAS', OUT, W, H)
