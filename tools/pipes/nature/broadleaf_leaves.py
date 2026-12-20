# Leaf-spray atlas for temperate broadleaf trees (oak, birch, alder), DRAWN on the CPU (no leaf photo on Poly Haven,
# no GPU). Contract read by broadleaf.py: RGBA 2048 atlas, 2x2 cells, straight alpha (colour bled into the cut area so
# mips don't fringe), each cell one spray whose stem enters at the cell's bottom centre; cell = spray_m metres.
# What makes a spray read as a real one at 10-60 m: the real leaf outline (oak lobes + auricles, birch double-toothed
# deltoid, alder notched round), real size against the card, leaves overlapping in 2-3 depths with the back ones darker
# (inner shade), per-leaf hue/value scatter, a pale midrib, and leaves bunched where the species bunches them (oak:
# rosettes at shoot tips; birch: alternate along fine hanging twigs; alder: alternate on stiff shoots).
#   python3 broadleaf_leaves.py SPEC.json ID OUT.png [seed]
import json, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
SPEC, ID, OUT = sys.argv[1:4]; SEED = int(sys.argv[4]) if len(sys.argv) > 4 else 3
S = json.load(open(SPEC))[ID]; L = S['leaf']
CELL, SS = 1024, 2; W = CELL * SS; PX = W / L['spray_m']
rng = np.random.default_rng(SEED)
U = lambda a, b: float(rng.uniform(a, b))

def outline(kind, n=90):
  """leaf outline in leaf units: x along the blade 0 (petiole end) .. 1 (tip), y = half width (left side), y<0 right"""
  s = np.linspace(0, 1, n)
  if kind == 'oak':   # obovate, 4-6 rounded lobes a side, deep sinuses, small ear lobes (auricles) at the base
    nl = int(rng.integers(4, 7)); env = 0.30 * np.sin(np.pi * np.clip(s, 0, 1) ** 0.72) ** 0.8 + 0.04
    ph = U(-0.3, 0.3); lob = 0.5 + 0.5 * np.cos(2 * np.pi * (s * (nl + 0.5) + ph))
    depth = U(0.35, 0.55); w = env * (1 - depth * (1 - lob ** 0.6)) + 0.06 * np.exp(-((s - 0.06) / 0.05) ** 2)
    w[0] = 0.01; w[-1] = 0.0
  elif kind == 'birch':   # deltoid / rhombic, broad truncate base, long tapering tip, double teeth
    w = 0.42 * np.minimum(1, (s / 0.18)) ** 0.6 * (1 - s) ** 1.15
    t1 = (np.mod(s * 14, 1) < 0.5) * 0.025; t2 = (np.mod(s * 42, 1) < 0.5) * 0.008
    w = w + (t1 + t2) * (s > 0.05) * (s < 0.95); w[-1] = 0
  else:   # alder: round obovate with a notched (retuse) tip, wavy fine teeth
    w = 0.45 * np.sin(np.pi * np.clip(s, 0, 1) ** 0.85) ** 0.75 * (1 - 0.25 * np.exp(-((s - 1) / 0.08) ** 2))
    w = w + 0.012 * (np.mod(s * 22, 1) < 0.5); w[-1] = 0
  return s, w

def col(c, j):
  c = np.array(c, float); v = rng.normal(1, j / 100.0); h = rng.normal(0, j * 0.35, 3)
  return np.clip(c * v + h, 0, 255)

def leaf(dr, base, ang, length, kind, c, shade):
  s, w = outline(kind); ca, sa = math.cos(ang), math.sin(ang); curl = U(-0.08, 0.08)
  # foreshortening: some leaves are seen tilted, which narrows them
  tilt = U(0.55, 1.0)
  def P(x, y):
    yy = (y + curl * x * x) * length * tilt; xx = x * length
    return (base[0] + xx * ca - yy * sa, base[1] + xx * sa + yy * ca)
  left = [P(a, b) for a, b in zip(s, w)]; right = [P(a, -b) for a, b in zip(s, w)][::-1]
  cc = c * shade; dark = cc * U(0.78, 0.9)
  dr.polygon(left + right, fill=tuple(int(v) for v in cc) + (255,))
  dr.polygon(left + [P(a, 0) for a in s[::-1]], fill=tuple(int(v) for v in dark) + (255,))   # leaf folded on the midrib
  rib = np.clip(cc * 1.25 + 14, 0, 255)
  dr.line([P(a, 0) for a in s[:int(len(s) * 0.85)]], fill=tuple(int(v) for v in rib) + (255,), width=max(1, int(length * 0.018)))
  nv = 5 if kind != 'oak' else 4
  for k in range(1, nv + 1):   # side veins, faint
    a = k / (nv + 1.5); wv = np.interp(a, s, w) * 0.8
    for sg in (1, -1):
      dr.line([P(a, 0), P(a + 0.12, sg * wv)], fill=tuple(int(v) for v in np.clip(cc * 1.12 + 6, 0, 255)) + (255,), width=max(1, int(length * 0.008)))

def stem(dr, pts, r0, r1, c):
  n = len(pts) - 1
  for i in range(n):
    r = r0 + (r1 - r0) * i / max(1, n - 1)
    dr.line([pts[i], pts[i + 1]], fill=tuple(int(v) for v in col(c, 5)) + (255,), width=max(2, int(r * 2)))

def path(p0, ang, length, n, wob):
  pts = [p0]; a = ang
  for i in range(n):
    a += rng.normal(0, wob); pts.append((pts[-1][0] + math.cos(a) * length / n, pts[-1][1] + math.sin(a) * length / n))
  return pts

def spray(cell):
  im = Image.new('RGBA', (W, W), (0, 0, 0, 0)); dr = ImageDraw.Draw(im); kind = L['kind']
  base_c = np.array(L['srgb'], float); twig = L['twig_srgb']; lm = L['leaf_m']
  items = []   # (depth, fn) drawn back to front
  up = -math.pi / 2
  if kind == 'oak':
    # 2-4 short shoots fanning up from the stem, each ending in a rosette of 4-7 leaves; a few leaves along the way
    sp0 = path((W / 2, W - 1), up + U(-0.2, 0.2), W * 0.22, 6, 0.1); st = sp0[-1]
    items.append((0, lambda: stem(dr, sp0, 0.006 * PX, 0.004 * PX, twig)))
    shoots = []
    for k in range(int(rng.integers(4, 7))):
      a = up + (k - 2.5) * U(0.3, 0.45); ln = W * U(0.2, 0.36); pts = path(st, a, ln, 6, 0.18); shoots.append((a, pts))
      if rng.random() < 0.7:   # a side shoot from the lower half: oak shoots fork, each fork ending in its own rosette
        a2 = a + rng.choice([-1, 1]) * U(0.5, 0.9); shoots.append((a2, path(pts[int(rng.integers(2, 4))], a2, W * U(0.12, 0.2), 4, 0.2)))
    for a, pts in shoots:
      items.append((0, lambda pts=pts: stem(dr, pts, 0.004 * PX, 0.0025 * PX, twig)))
      tip = pts[-1]
      for j in range(int(rng.integers(5, 8))):
        aa = a + rng.normal(0, 0.9); items.append((rng.random(), lambda tip=tip, aa=aa: leaf(dr, tip, aa, U(*lm) * PX, kind, col(base_c, 12), 1.0)))
      for j in range(2):
        p = pts[int(rng.integers(1, 5))]; aa = a + (1 if j else -1) * U(0.6, 1.3)
        items.append((rng.random(), lambda p=p, aa=aa: leaf(dr, p, aa, U(*lm) * PX * 0.8, kind, col(base_c, 12), 1.0)))
  elif L.get('style') == 'cascade':
    # mature silver birch (v3): a short twig from the attachment (bottom centre) splits into 5-9 fine whippy
    # twiglets that splay out and then fall (in the cell 'up' = world down, the card hangs by its stem end), so one
    # card is a broad rounded curtain of leaves, not a single combed streak; leaves alternate at every node on
    # 1-2 cm petioles and hang along the twiglet. Each cell has its own small hue/value shift (crown not one green).
    cshift = np.array([rng.normal(1, 0.06)] * 3) * np.array([1 + rng.normal(0, 0.04), 1, 1 - rng.normal(0, 0.06)])
    base_c = base_c * cshift
    a0 = up + U(-0.12, 0.12); trunk = path((W / 2, W - 1), a0, W * U(0.14, 0.22), 6, 0.05)
    items.append((0, lambda pts=trunk: stem(dr, pts, 0.0035 * PX, 0.0022 * PX, twig)))
    nt = int(rng.integers(*L.get('twiglets', [5, 9]))); fan = L.get('fan', 1.0)
    for k in range(nt):
      st = trunk[int(rng.integers(2, len(trunk)))] if k else trunk[-1]
      side = (k - (nt - 1) / 2) / max(1, (nt - 1) / 2)   # -1 .. 1 across the fan
      a = a0 + side * fan * U(0.7, 1.05) + rng.normal(0, 0.12); ln = W * U(0.5, 0.8) * (1 - 0.2 * abs(side))
      n = L.get('nodes', 16); pts = [st]; aa = a
      for i in range(n):   # splay out, then gravity pulls the whip toward cell 'up' (world down)
        aa += rng.normal(0, 0.05); aa += (up - aa) * L.get('gravity', 0.09)
        pts.append((pts[-1][0] + math.cos(aa) * ln / n, pts[-1][1] + math.sin(aa) * ln / n))
      pts = [(min(W - 8, max(8, x)), min(W - 1, max(8, y))) for x, y in pts]
      items.append((0, lambda sp=pts: stem(dr, sp, 0.0018 * PX, 0.0008 * PX, twig)))
      for i in range(1, len(pts)):
        d = (pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); ta = math.atan2(d[1], d[0])
        for rep in range(1 if rng.random() < L.get('single', 0.6) else 2):   # short spurs carry 2 leaves
          sgn = 1 if (i + rep) % 2 else -1; la = ta + sgn * U(0.5, 1.2); la += (up - la) * 0.25   # leaves hang
          pl = L.get('petiole_m', 0.015) * PX * U(0.7, 1.3); p0 = pts[i]; p1 = (p0[0] + math.cos(la) * pl, p0[1] + math.sin(la) * pl)
          sz = U(*lm) * PX * (1 - 0.35 * i / n)   # young leaves near the whip tip are smaller
          items.append((0.1, lambda p0=p0, p1=p1: dr.line([p0, p1], fill=tuple(twig) + (255,), width=max(2, int(0.0012 * PX)))))
          items.append((rng.random(), lambda p1=p1, la=la, sz=sz: leaf(dr, p1, la + rng.normal(0, 0.3), sz, kind, col(base_c, 14), 1.0)))
  else:
    # birch: fine twig hanging DOWN the card (card is hung by its top: stem end at the bottom centre is the twig's
    # attachment, the spray falls away from it), alternate leaves on 1-2 cm petioles; alder: stiff shoot, upward
    hang = kind == 'birch'
    a0 = up + U(-0.15, 0.15); pts = path((W / 2, W - 1), a0, W * (0.88 if hang else 0.68), 18, 0.06 if hang else 0.04)
    items.append((0, lambda pts=pts: stem(dr, pts, 0.0035 * PX, 0.0012 * PX, twig)))
    for side in range(int(rng.integers(3, 6)) if hang else 2):   # side twiglets
      i0 = int(rng.integers(2, 12)); sp = path(pts[i0], a0 + (1 if side % 2 else -1) * U(0.2, 0.5), W * U(0.25, 0.5), 10, 0.08)
      items.append((0, lambda sp=sp: stem(dr, sp, 0.002 * PX, 0.001 * PX, twig)))
      pts_all = sp
      for i in range(2, len(sp), 1 if hang else 2):
        sgn = 1 if i % 2 else -1; aa = a0 + sgn * U(0.5, 1.1)
        items.append((rng.random(), lambda p=sp[i], aa=aa: leaf(dr, p, aa, U(*lm) * PX * U(0.7, 1.0), kind, col(base_c, 12), 1.0)))
    for i in range(2, len(pts), 1 if hang else 2):
      sgn = 1 if i % 2 else -1; aa = a0 + sgn * U(0.45, 1.1)
      pl = L.get('petiole_m', 0.015) * PX; p0 = pts[i]; p1 = (p0[0] + math.cos(aa) * pl, p0[1] + math.sin(aa) * pl)
      items.append((0.1, lambda p0=p0, p1=p1: dr.line([p0, p1], fill=tuple(twig) + (255,), width=max(2, int(0.0015 * PX)))))
      items.append((rng.random(), lambda p1=p1, aa=aa: leaf(dr, p1, aa + rng.normal(0, 0.25), U(*lm) * PX, kind, col(base_c, 12), 1.0)))
  # back-to-front with inner shade: the deeper the layer, the darker (light comes through gaps less)
  items.sort(key=lambda t: t[0])
  for d, fn in items: fn()
  im = im.resize((CELL, CELL), Image.LANCZOS)
  a = np.asarray(im).astype(np.float32)
  # inner shade: darken toward the spray's dense core (distance to the alpha edge), as overlapping leaves shade each other
  al = a[..., 3] / 255.0; core = np.asarray(Image.fromarray((al * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(28))).astype(np.float32) / 255.0
  a[..., :3] *= (1 - L.get('inner_shade', 0.35) * np.clip(core - 0.3, 0, 1) / 0.7)[..., None]
  rgb = a[..., :3]; al = a[..., 3:4] / 255.0
  pim = Image.fromarray((rgb * al).astype(np.uint8)); wim = Image.fromarray((al[..., 0] * 255).astype(np.uint8))
  for _ in range(5): pim = pim.filter(ImageFilter.GaussianBlur(6)); wim = wim.filter(ImageFilter.GaussianBlur(6))
  fill = np.asarray(pim).astype(np.float32) / np.maximum(np.asarray(wim)[..., None].astype(np.float32) / 255.0, 1e-3)
  out = np.where(al > 0.02, rgb, np.clip(fill, 0, 255))
  return Image.fromarray(np.concatenate([out, a[..., 3:4]], -1).astype(np.uint8), 'RGBA')

atlas = Image.new('RGBA', (2 * CELL, 2 * CELL), (0, 0, 0, 0)); cov = []
for c in range(4):
  sp = spray(c); atlas.paste(sp, ((c % 2) * CELL, (c // 2) * CELL)); cov.append(float((np.asarray(sp)[..., 3] > 127).mean()))
atlas.save(OUT)
A = np.asarray(atlas).astype(np.float32) / 255; m = A[..., 3] > 0.5; lin = np.where(A[..., :3] <= 0.04045, A[..., :3] / 12.92, ((A[..., :3] + 0.055) / 1.055) ** 2.4)
print('LEAFATLAS', ID, 'cover', [round(x, 3) for x in cov], 'lin_luma', round(float((lin[m] @ np.array([0.2126, 0.7152, 0.0722])).mean()), 3))
