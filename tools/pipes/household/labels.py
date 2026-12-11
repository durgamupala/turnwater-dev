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
