# Original printed packaging for household consumables (no brand names, no logos of real companies): generic product
# words, simple graphics, ingredient/nutrition-style small print, a made-up barcode. Printed look: slight ink spread,
# paper/board grain, a few scuffs. Run with system python (PIL) before make.py; make.py reads LABELS/<id>.png.
#   python3 labels.py OUT_DIR
import sys, os, random, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/hh_labels'; os.makedirs(OUT, exist_ok=True); rnd = random.Random(7)
def font(sz, bold=True):
  for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % ('-Bold' if bold else ''), '/usr/share/fonts/truetype/liberation/LiberationSans-%s.ttf' % ('Bold' if bold else 'Regular')):
    if os.path.exists(p): return ImageFont.truetype(p, sz)
  return ImageFont.load_default(size=sz)
def small_print(d, x, y, w, lines, sz=18, col=(60, 60, 60)):
  f = font(sz, False)
  for k in range(lines):
    ln = ' '.join(rnd.choice(['energy', 'fat', 'of which saturates', 'carbohydrate', 'sugars', 'protein', 'salt', 'per 100 ml', 'keep refrigerated', 'once opened use within 3 days', 'best before: see top', 'recyclable carton', 'shake well', 'store in a cool place']) for _ in range(3))
    d.text((x, y + k * (sz + 6)), ln[: int(w / (sz * 0.55))], fill=col, font=f)
def barcode(d, x, y, w, h):
  xx = x
  while xx < x + w:
    bw = rnd.choice((2, 2, 3, 4, 6)); d.rectangle([xx, y, xx + bw - 1, y + h], fill=(20, 20, 20)); xx += bw + rnd.choice((2, 3, 4))
  d.rectangle([x - 6, y + h - 4, x + w + 6, y + h + 26], fill=(255, 255, 255)); d.text((x, y + h), '5 0' + ''.join(str(rnd.randint(0, 9)) for _ in range(10)), fill=(20, 20, 20), font=font(20, False))
def finish(im, name, grain=6, blur=0.6):
  im = im.filter(ImageFilter.GaussianBlur(blur))   # ink spread / print softness
  a = np.asarray(im, np.float32); a += np.random.default_rng(len(name)).normal(0, grain, a.shape[:2])[..., None]
  im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); im.save(os.path.join(OUT, name + '.png')); print('LABEL', name, im.size)
def carton(name, base, band, title, sub, art):
  # four side panels (each 512 wide) + 64 px glue flap; 1024 tall (bottom 900 = body, top 124 = gable)
  W, H = 4 * 512 + 64, 1024; im = Image.new('RGB', (W, H), base); d = ImageDraw.Draw(im)
  for p in range(4):
    x0 = p * 512
    d.rectangle([x0, 560, x0 + 512, 900], fill=band); d.rectangle([x0, 548, x0 + 512, 560], fill=tuple(max(0, c - 40) for c in band))
    if p in (0, 2):   # fronts
      art(d, x0 + 256, 360); d.text((x0 + 40, 600), title, fill=(255, 255, 255), font=font(84))
      d.text((x0 + 40, 710), sub, fill=(255, 255, 255), font=font(40, False)); d.text((x0 + 380, 820), '1 L', fill=(255, 255, 255), font=font(56))
    else:
      d.text((x0 + 30, 80), 'NUTRITION', fill=band, font=font(36)); small_print(d, x0 + 30, 140, 450, 14)
      if p == 3: barcode(d, x0 + 150, 640, 220, 120)
  d.rectangle([0, 0, W, 120], fill=tuple(int(c * 0.96) for c in base)); d.text((60, 30), 'BEST BEFORE  ' + '%02d %s' % (rnd.randint(1, 28), rnd.choice(['JAN', 'FEB', 'MAR'])), fill=(40, 40, 40), font=font(28, False))
  finish(im, name)
def milk_art(d, cx, cy):
  d.ellipse([cx - 170, cy - 120, cx + 170, cy + 120], fill=(232, 240, 250)); d.ellipse([cx - 120, cy - 70, cx + 120, cy + 90], fill=(255, 255, 255))
  for k in range(7): a = k / 7 * 2 * math.pi; d.ellipse([cx + 150 * math.cos(a) - 14, cy - 110 + 40 * math.sin(a) - 14, cx + 150 * math.cos(a) + 14, cy - 110 + 40 * math.sin(a) + 14], fill=(255, 255, 255))
def orange_art(d, cx, cy):
  d.ellipse([cx - 150, cy - 150, cx + 150, cy + 150], fill=(245, 140, 20)); d.ellipse([cx - 132, cy - 132, cx + 132, cy + 132], fill=(255, 200, 80))
  for k in range(10):
    a = k / 10 * 2 * math.pi; d.polygon([(cx, cy), (cx + 120 * math.cos(a + 0.24), cy + 120 * math.sin(a + 0.24)), (cx + 120 * math.cos(a + 0.4), cy + 120 * math.sin(a + 0.4))], fill=(252, 170, 40))
  d.ellipse([cx + 90, cy - 230, cx + 170, cy - 170], fill=(60, 140, 50))
carton('milk_carton', (250, 250, 248), (40, 90, 170), 'MILK', 'whole  fresh', milk_art)
carton('juice_carton', (255, 236, 200), (230, 110, 20), 'ORANGE', 'juice  not from concentrate', orange_art)
# water bottle wrap label: 2048 x 400 (wraps the bottle once)
W, H = 2048, 400; im = Image.new('RGB', (W, H), (232, 244, 252)); d = ImageDraw.Draw(im)
for y in range(H): d.line([(0, y), (W, y)], fill=(int(232 - 60 * y / H), int(244 - 30 * y / H), 252))
for k in range(5):
  pts = [(x, 250 + 22 * k + 18 * math.sin(x / 90 + k)) for x in range(0, W, 8)]; d.line(pts, fill=(255, 255, 255), width=5)
d.text((120, 60), 'SPRING WATER', fill=(20, 70, 140), font=font(96)); d.text((120, 180), 'still  ·  1.5 L', fill=(20, 70, 140), font=font(48, False))
small_print(d, 1150, 60, 700, 6, col=(30, 60, 110)); barcode(d, 1650, 250, 220, 90)
finish(im, 'water_label', grain=4)
# yoghurt pot wrap + foil lid
im = Image.new('RGB', (1024, 300), (250, 248, 240)); d = ImageDraw.Draw(im); d.rectangle([0, 200, 1024, 300], fill=(90, 150, 70))
d.text((60, 40), 'NATURAL', fill=(70, 120, 50), font=font(72)); d.text((60, 125), 'set yoghurt  500 g', fill=(70, 120, 50), font=font(40, False)); small_print(d, 600, 40, 400, 5)
finish(im, 'yoghurt_wrap'); im = Image.new('RGB', (512, 512), (205, 208, 212)); d = ImageDraw.Draw(im); d.ellipse([20, 20, 492, 492], fill=(222, 225, 228))
d.text((110, 200), 'PEEL HERE', fill=(70, 120, 50), font=font(48)); finish(im, 'foil_lid', grain=10)
# egg box: moulded pulp grey with a printed lid panel
a = np.random.default_rng(3).normal(0, 1, (512, 1024)); a = np.asarray(Image.fromarray(((a - a.min()) / np.ptp(a) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5)), np.float32)
pulp = np.dstack([168 + 0.12 * (a - 128), 160 + 0.12 * (a - 128), 148 + 0.12 * (a - 128)]); im = Image.fromarray(np.clip(pulp, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
d.rectangle([300, 140, 724, 370], fill=(235, 225, 200)); d.text((340, 170), '6 FREE RANGE', fill=(120, 70, 30), font=font(44)); d.text((340, 240), 'EGGS  medium', fill=(120, 70, 30), font=font(44, False))
finish(im, 'egg_box', grain=3)

# washing powder box: two fronts (front/back) printed, generic words
im = Image.new('RGB', (1024, 1280), (245, 245, 240)); d = ImageDraw.Draw(im); d.rectangle([0, 700, 1024, 1280], fill=(30, 110, 180))
for k in range(9): d.ellipse([80 + k * 95, 560 + (k % 3) * 40, 150 + k * 95, 630 + (k % 3) * 40], fill=(120, 190, 235))
d.text((70, 120), 'WASHING', fill=(30, 110, 180), font=font(120)); d.text((70, 260), 'POWDER', fill=(30, 110, 180), font=font(120))
d.text((70, 760), 'bio  ·  40 washes', fill=(255, 255, 255), font=font(64, False)); d.text((70, 1080), '2.6 kg', fill=(255, 255, 255), font=font(80))
finish(im, 'detergent_box')

# ---- living room (11 Dec, buildings thread): an ORIGINAL oil landscape for the framed picture, and an original
# flat-woven rug design (stepped diamonds + border bands, natural dyes, row-to-row dye variation "abrash")
def fbm(h, w, seed, oct_=5, base=4):
  g = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); amp = 1.0
  for o in range(oct_):
    n = base * 2 ** o; a = g.normal(0, 1, (n + 1, int(n * w / h) + 2)).astype(np.float32)
    out += amp * np.asarray(Image.fromarray(a).resize((w, h), Image.BICUBIC), np.float32); amp *= 0.5
  return out / 2
def painting():
  W, H = 1200, 900; y = np.arange(H)[:, None] / H; x = np.arange(W)[None, :] / W
  sky = np.dstack([110 + 115 * y ** 0.7 + 0 * x, 145 + 75 * y ** 0.7 + 0 * x, 195 + 5 * y + 0 * x]) + (25 * np.exp(-((x - 0.7) / 0.22) ** 2) * np.exp(-((y - 0.42) / 0.12) ** 2))[..., None] * np.array([1.0, 0.8, 0.4])
  cl = fbm(H, W, 11, 6, 3); cl = np.clip((cl - 0.1) * 1.6, 0, 1) * np.clip((0.42 - y) / 0.2, 0, 1); sky = sky * (1 - 0.8 * cl[..., None]) + 0.8 * cl[..., None] * np.array([245, 240, 232]) - (20 * cl * np.clip(cl - 0.5, 0, 1))[..., None]
  img = sky.astype(np.float32)
  r1 = 0.44 - 0.10 * np.abs(fbm(1, W, 21, 6, 3)[0]) - 0.06 * np.exp(-((x[0] - 0.62) / 0.12) ** 2)                              # far ridge (blue-grey)
  r2 = 0.55 + 0.06 * fbm(1, W, 22, 5, 2)[0] - 0.05 * np.exp(-((x[0] - 0.35) / 0.2) ** 2)   # wooded hills
  lake = (y > 0.66) & (y < 0.76) & (np.abs(x - 0.5) < 0.45 - 0.2 * np.abs(y - 0.71) / 0.05)
  tex = fbm(H, W, 23, 6, 8)[..., None]
  for ridge, col, dk in ((r1, (110, 120, 140), 8), (r2, (70, 92, 55), 25)):
    m = (y > ridge[None, :]); img = np.where(m[..., None], np.array(col, np.float32) + dk * tex, img)
  fg = (y > 0.74 + 0.03 * fbm(1, W, 24, 4, 2)[0][None, :]); img = np.where(fg[..., None], np.array((120, 105, 60), np.float32) + 30 * tex + 20 * (y - 0.74)[..., None], img)
  ref = sky[::-1][:H]; img = np.where(lake[..., None], 0.55 * ref + np.array((30, 45, 60)) + 6 * tex, img)
  im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); g = random.Random(5)
  a = np.asarray(im)
  for _ in range(26000):   # brush strokes: short dabs in the local colour, slightly varied, along the land/sky flow
    px, py = g.randrange(W), g.randrange(H); c = a[py, px].astype(int) + np.array([g.randint(-14, 14)] * 3) + np.array([g.randint(-6, 6) for _ in range(3)])
    L = g.uniform(6, 22); ang = g.uniform(-0.35, 0.35) + (0 if py < H * 0.6 else g.uniform(-0.4, 0.4))
    d.line([px, py, px + L * math.cos(ang), py + L * math.sin(ang)], fill=tuple(int(v) for v in np.clip(c, 0, 255)), width=g.randint(3, 7))
  for _ in range(22):   # dark conifers on the near shore, built from dabs like the rest
    tx, ty = g.randrange(40, W - 40), int(H * g.uniform(0.73, 0.8)); th = g.randint(50, 150)
    for k in range(int(th * 1.2)):
      f_ = g.random(); yy = ty - f_ * th; ww = (1 - f_) * th * 0.22
      c = (30 + g.randint(0, 25), 48 + g.randint(0, 25), 30 + g.randint(0, 12)); d.line([tx + g.uniform(-ww, ww) - 5, yy, tx + g.uniform(-ww, ww) + 5, yy + g.uniform(-3, 3)], fill=c, width=g.randint(3, 6))
  canvas = fbm(H, W, 31, 2, 200)[..., None] * 6; a = np.asarray(im.filter(ImageFilter.GaussianBlur(0.8)), np.float32) + canvas
  Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(os.path.join(OUT, 'painting_landscape.png')); print('LABEL painting_landscape')
def rug():
  W, H = 2000, 1400; img = np.zeros((H, W, 3), np.float32); red, ind, och, cre, brn = (np.array(c, np.float32) for c in ((150, 45, 35), (45, 55, 90), (190, 140, 60), (225, 212, 185), (70, 45, 30)))
  y, x = np.mgrid[0:H, 0:W]; e = np.minimum.reduce([x, W - 1 - x, y, H - 1 - y])
  img[:] = red
  for lo, hi, c in ((0, 70, brn), (70, 95, cre), (95, 190, ind), (190, 210, cre)): img[(e >= lo) & (e < hi)] = c
  bx = (((x // 40) + (y // 40)) % 2 == 0) & (e >= 110) & (e < 175); img[bx] = och          # running checker motif in the border
  cx, cy = W / 2, H / 2
  for k, (sx, c) in enumerate(((520, ind), (420, cre), (330, och), (240, red), (150, ind), (70, cre))):   # stepped central diamond
    dmd = (np.floor(np.abs(x - cx) / 20) * 20 / 1.3 + np.floor(np.abs(y - cy) / 20) * 20) < sx * 0.9; img[dmd & (e >= 210)] = c
  for sx_ in (-1, 1):
    for sy_ in (-1, 1):   # small hooked diamonds in the field corners
      ccx, ccy = cx + sx_ * 640, cy + sy_ * 340; dm = (np.abs(x - ccx) + np.abs(y - ccy)) < 90; img[dm] = ind; img[(np.abs(x - ccx) + np.abs(y - ccy)) < 40] = och
  ab = fbm(H, 1, 41, 4, 6)[:, :1].reshape(H, 1, 1) * 10                     # abrash: dye lots vary row to row
  weave = ((y % 6) < 3) * 6.0 - 3 + ((x % 8) < 4) * 2.0                     # weft rows + warp ribs
  fib = np.random.default_rng(42).normal(0, 7, (H, W)); img = img * (1 + ab / 120) + (weave + fib)[..., None]
  img = img * (0.92 + 0.08 * np.clip(fbm(H, W, 43, 3, 3), -1, 1))[..., None]   # gentle wear / soiling
  Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)).save(os.path.join(OUT, 'rug_weave.png')); print('LABEL rug_weave')
painting(); rug()
def wicker():
  # over-under basket weave of round willow/rattan strands, 1024 px = one tile; strands shaded round, gaps dark
  N = 1024; S = 64; img = np.zeros((N, N, 3), np.float32); y, x = np.mgrid[0:N, 0:N].astype(np.float32)
  base = np.array((176, 140, 92), np.float32); g = np.random.default_rng(9)
  u = (x % S) / S; v = (y % S) / S; cu = (x // S).astype(int); cv = (y // S).astype(int)
  horiz = ((cu + cv) % 2 == 0)                                   # which strand is on top in this cell
  prof_h = np.sin(np.pi * v) ** 0.6; prof_v = np.sin(np.pi * u) ** 0.6
  along_h = 0.85 + 0.15 * np.sin(np.pi * u); along_v = 0.85 + 0.15 * np.sin(np.pi * v)   # strand dips where it goes under
  sh = np.where(horiz, prof_h * along_h, prof_v * along_v)
  gap = np.where(horiz, v < 0.06, u < 0.06) | np.where(horiz, v > 0.94, u > 0.94)
  tone = 1 + 0.12 * np.asarray(Image.fromarray(g.normal(0, 1, (N // S, N // S)).astype(np.float32)).resize((N, N), Image.NEAREST))
  grain = g.normal(0, 1, (N, N)).astype(np.float32); grain = (grain + np.roll(grain, 1, 1) + np.roll(grain, -1, 1) + np.roll(grain, 2, 1)) / 2   # streaks along the strand
  img = base[None, None, :] * (0.35 + 0.65 * sh)[..., None] * tone[..., None] + 8 * grain[..., None]
  img[gap] *= 0.35
  Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)).save(os.path.join(OUT, 'wicker_weave.png')); print('LABEL wicker_weave')
wicker()
def photo_print():
  # 14 Dec: the framed picture is a PHOTOGRAPHIC landscape print (buildings thread: the painted landscape read as a render
  # inside a room, -0.96 vs a scanned frame). assets/print_landscape.jpg = crop of the CC0 Poly Haven alps_field photo;
  # printed look: a touch of paper white lift and soft ink spread.
  im = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'print_landscape.jpg')).convert('RGB').filter(ImageFilter.GaussianBlur(0.6))
  a = np.asarray(im).astype(np.float32); a = a * 0.94 + 10
  Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(os.path.join(OUT, 'photo_landscape.png')); print('LABEL photo_landscape')
photo_print()

BOOKS = [   # 16 Dec (owner review: book stack too clean): ORIGINAL titles/authors (made up), cloth colour
  ('COPPER AND RAIN', 'M. ARDEN', (88, 34, 28)), ('TALES OF THE WEIR', 'J. L. OKAFOR', (32, 44, 70)),
  ('NORTH OF THE MILL', 'E. VARGA', (40, 60, 42)), ('A HANDBOOK OF KNOTS', 'T. LIND', (140, 128, 98)),
  ('THE GLASSMAKER', 'R. QUILL', (150, 140, 120)), ('SMALL HOURS', 'A. NAKASHIMA', (110, 44, 30)),
  ('FIELD NOTES ON MOSS', 'H. BRENNAN', (70, 82, 60)), ('THE SEVENTH LANTERN', 'C. OYELARAN', (30, 30, 34))]
def book_textures():
  # cloth covers with rubbed edges/corners + stains; spines with gilt (or dark ink on pale cloth) titles and bands
  for k, (title, author, base) in enumerate(BOOKS):
    pale = sum(base) > 300; ink = (40, 34, 28) if pale else (196, 160, 82)
    for part, (W, H) in (('cover', (720, 512)), ('spine', (1024, 160))):
      n = fbm(H, W, 40 + k * 7 + (part == 'spine'), base=6); weave = np.random.default_rng(k).normal(0, 1, (H, W)).astype(np.float32)
      a = np.array(base, np.float32)[None, None] * (1 + 0.10 * n[..., None] + 0.05 * weave[..., None])
      yy, xx = np.mgrid[0:H, 0:W]; e = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy)).astype(np.float32)
      rub = np.clip(1 - e / (10 if part == 'cover' else 7), 0, 1) ** 1.5 * (0.6 + 0.4 * (fbm(H, W, 90 + k, base=10) > 0))
      if part == 'cover':   # corners take the most wear: bumped, cloth worn through to grey board
        for cy, cx in ((0, 0), (0, W - 1), (H - 1, 0), (H - 1, W - 1)):
          rub = np.maximum(rub, np.clip(1 - np.hypot(yy - cy, xx - cx) / 26, 0, 1) ** 1.2)
      grey = np.array(base, np.float32) * 1.3 + 14   # rubbed cloth: paler, keeps its hue (neutral grey read as blotches)
      a = a * (1 - 0.55 * rub[..., None]) + grey * 0.55 * rub[..., None]
      g = np.random.default_rng(100 + k)   # a few faint stains / fade patches
      for s in range(3):
        cy, cx, r = g.uniform(0, H), g.uniform(0, W), g.uniform(25, 70)
        a *= (1 - 0.06 * np.clip(1 - np.hypot(yy - cy, xx - cx) / r, 0, 1) ** 2)[..., None]
      im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
      if part == 'spine':
        for x0 in (38, W - 52): d.rectangle([x0, 18, x0 + 14, H - 18], fill=ink); d.rectangle([x0 + 20, 18, x0 + 23, H - 18], fill=ink)
        sz = 50
        while d.textlength(title, font=font(sz)) > W * 0.56: sz -= 2
        f1 = font(sz); f2 = font(28, bold=False)
        tw = d.textlength(title, font=f1); d.text((W * 0.40 - tw / 2, H / 2 - sz * 0.6), title, font=f1, fill=ink)
        aw = d.textlength(author, font=f2); d.text((W - 90 - aw, H / 2 - 16), author, font=f2, fill=ink)
      else:
        d.rectangle([34, 34, W - 35, H - 35], outline=tuple(int(c * 0.8) for c in base), width=3)   # blind-stamped border
      a = np.asarray(im, np.float32); a = a * (1 - 0.35 * rub[..., None]) + grey * 0.35 * rub[..., None]   # rubbing takes the gilt too
      finish(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), 'book_%s_%d' % (part, k), grain=4, blur=0.7)
book_textures()
