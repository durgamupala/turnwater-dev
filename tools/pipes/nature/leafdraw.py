# Leaf-sprig atlas DRAWN on the CPU for narrow-leaved species whose leaves are simple shapes (karee: three long
# narrow leaflets per leaf, hanging). It is a stand-in for leafgen.py (Z-Image photographs, GPU) with the same
# output contract that grow.py reads: RGBA 2048 atlas, 2x2 cells, straight alpha, sprig stem end at each cell's
# bottom centre, cell height = species grow.sprig_m. At tree distance a leaf is a few pixels, so shape, size,
# angle, colour spread and the light midrib carry the look; per-leaf hue/luma jitter and a soft two-tone shading
# across each blade stop it reading flat.
#   python3 leafdraw.py SPECIES.json ID OUT_DIR [seed]
# species grow.draw: {"leaflets": 3, "leaf_len_m": [0.07, 0.12], "leaf_w_m": [0.006, 0.011], "leaves": 9,
#   "droop_deg": [35, 75], "srgb": [70, 92, 52], "srgb_jitter": 14, "under_srgb": [120, 134, 96], "under_share": 0.3,
#   "twig_srgb": [92, 70, 52], "petiole_m": 0.03}
import json, os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
SPEC, ID, OUT = sys.argv[1:4]; SEED = int(sys.argv[4]) if len(sys.argv) > 4 else 7
S = next(p for p in json.load(open(SPEC))['plants'] if p['id'] == ID); G = S['grow']; D = G['draw']
os.makedirs(OUT, exist_ok=True)
CELL, SS = 1024, 3; W = CELL * SS; PX = W / G.get('sprig_m', 0.35)   # pixels per metre at supersampled size
rng = np.random.default_rng(SEED)
def U(r): return float(rng.uniform(*r)) if isinstance(r, (list, tuple)) else float(r)
def col(c, j):
  c = np.array(c, float); l = rng.normal(0, j); h = rng.normal(0, j * 0.5, 3)
  return tuple(int(x) for x in np.clip(c + l + h, 0, 255)) + (255,)

def blade(dr, base, ang, L, Wd, c_top, c_under):
  # lanceolate blade: widest at 35% length, tapering to a fine point; polygon of 40 points per side
  t = np.linspace(0, 1, 40); prof = np.sin(np.pi * np.clip(t, 0, 1) ** 0.75) ** 0.9 * (1 - t) ** 0.25
  bend = U([-0.06, 0.06]) * L   # gentle curve along the blade
  ca, sa = math.cos(ang), math.sin(ang)
  def P(s, w):
    x = s * L; y = w + bend * (s ** 2)
    return (base[0] + x * ca - y * sa, base[1] + x * sa + y * ca)
  left = [P(s, Wd / 2 * p) for s, p in zip(t, prof)]; right = [P(s, -Wd / 2 * p) for s, p in zip(t, prof)][::-1]
  under = rng.random() < D.get('under_share', 0.3)   # some leaflets show their paler underside
  c = c_under if under else c_top
  dr.polygon(left + right, fill=c)
  # two-tone: one half a little darker (leaf folds along the midrib)
  dk = tuple(int(v * 0.82) for v in c[:3]) + (255,)
  dr.polygon(left + [P(s, 0) for s in t[::-1]], fill=dk)
  mr = tuple(int(min(255, v * 1.25 + 12)) for v in c[:3]) + (255,)
  dr.line([P(s, 0) for s in t[:34]], fill=mr, width=max(1, int(Wd * 0.09)))

def sprig(seed_off):
  im = Image.new('RGBA', (W, W), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
  # twig: from bottom centre upward with a slight lean and wobble
  n = 30; lean = U([-0.12, 0.12]); pts = []
  for i in range(n + 1):
    s = i / n; pts.append((W / 2 + (lean * s + 0.02 * math.sin(s * 7 + seed_off)) * W * 0.5, W - 2 - s * W * 0.62))
  tw = D.get('twig_srgb', [92, 70, 52])
  for i in range(n):
    r = (1 - i / n) * 0.0035 * PX + 2
    dr.line([pts[i], pts[i + 1]], fill=col(tw, 6), width=int(r * 2))
  nl = int(D.get('leaves', 9))
  for k in range(nl):
    s = 0.12 + 0.88 * (k + rng.random() * 0.5) / nl; i = min(n, int(s * n)); node = pts[i]
    side = 1 if k % 2 else -1
    droop = math.radians(U(D.get('droop_deg', [35, 75])))
    # petiole: from the node outward and downward (image y grows down; 'up' the twig is -y)
    pa = math.pi / 2 - side * (math.pi / 2 - droop * 0.6)   # angle in image coords
    pl = U([0.6, 1.2]) * D.get('petiole_m', 0.03) * PX
    tip = (node[0] + side * abs(math.cos(pa)) * pl, node[1] + math.sin(droop * 0.6) * pl * 0.6)
    dr.line([node, tip], fill=col(tw, 8), width=max(2, int(0.0015 * PX)))
    ct = col(D['srgb'], D.get('srgb_jitter', 14)); cu = col(D.get('under_srgb', D['srgb']), D.get('srgb_jitter', 14) * 0.6)
    nlf = int(D.get('leaflets', 3)); base_ang = math.atan2(math.sin(droop), side * math.cos(droop))
    for j in range(nlf):
      off = (j - (nlf - 1) / 2) * math.radians(U([14, 24]))
      L = U(D['leaf_len_m']) * PX * (1.0 if j == (nlf - 1) // 2 else U([0.75, 0.9]))
      blade(dr, tip, base_ang + off, L, U(D['leaf_w_m']) * PX, ct, cu)
  # tip leaves at the twig end
  ct = col(D['srgb'], D.get('srgb_jitter', 14))
  for j in range(3):
    blade(dr, pts[-1], -math.pi / 2 + (j - 1) * 0.35 + U([-0.1, 0.1]), U(D['leaf_len_m']) * PX * 0.8, U(D['leaf_w_m']) * PX, ct, ct)
  im = im.resize((CELL, CELL), Image.LANCZOS)
  # straight alpha: bleed colour into transparent texels so mip-maps don't fringe dark
  a = np.asarray(im).astype(np.float32); rgb, al = a[..., :3], a[..., 3:4] / 255.0
  pim = Image.fromarray((rgb * al).astype(np.uint8)); wim = Image.fromarray((al[..., 0] * 255).astype(np.uint8))
  for _ in range(4): pim = pim.filter(ImageFilter.GaussianBlur(6)); wim = wim.filter(ImageFilter.GaussianBlur(6))
  fill = np.asarray(pim).astype(np.float32) / np.maximum(np.asarray(wim)[..., None].astype(np.float32) / 255.0, 1e-3)
  out = np.where(al > 0.02, rgb, np.clip(fill, 0, 255))
  return Image.fromarray(np.concatenate([out, a[..., 3:4]], -1).astype(np.uint8), 'RGBA')

atlas = Image.new('RGBA', (2 * CELL, 2 * CELL), (0, 0, 0, 0))
cov = []
for c in range(4):
  sp = sprig(c * 1.7); atlas.paste(sp, ((c % 2) * CELL, (c // 2) * CELL)); cov.append(float((np.asarray(sp)[..., 3] > 127).mean()))
atlas.save(os.path.join(OUT, ID + '_atlas.png'))
json.dump({'drawn': True, 'cover': cov, 'seed': SEED}, open(os.path.join(OUT, 'leafgen.json'), 'w'))
print('LEAFDRAW', ID, 'cover', [round(x, 3) for x in cov], flush=True)
