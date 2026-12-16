# Printed faces and screen pictures for devices: clock dials, radio tuning scales, keyboard legends, phone/laptop/TV
# screen content. ALL ORIGINAL: no brand names, no real logos, no copied UI. Screens show what the game will show on
# them (owner 11 Dec: screens show content); the game swaps in live pictures through the same emitter.
# Run with system python (PIL) before make.py; make.py reads FACES/<name>.png.
#   python3 faces.py OUT_DIR
import sys, os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/dev_faces'; os.makedirs(OUT, exist_ok=True); rnd = random.Random(11)
def font(sz, bold=False, serif=False):
  fam = 'DejaVuSerif' if serif else 'DejaVuSans'
  for p in ('/usr/share/fonts/truetype/dejavu/%s%s.ttf' % (fam, '-Bold' if bold else ''), '/usr/share/fonts/truetype/liberation/Liberation%s-%s.ttf' % ('Serif' if serif else 'Sans', 'Bold' if bold else 'Regular')):
    if os.path.exists(p): return ImageFont.truetype(p, sz)
  return ImageFont.load_default(size=sz)
def ctext(d, xy, s, f, fill, rot=None):
  b = d.textbbox((0, 0), s, font=f); d.text((xy[0] - (b[2] - b[0]) / 2 - b[0], xy[1] - (b[3] - b[1]) / 2 - b[1]), s, font=f, fill=fill)
def save(im, name, grain=3.0, blur=0.4):
  if blur: im = im.filter(ImageFilter.GaussianBlur(blur))
  a = np.asarray(im.convert('RGB'), np.float32); a += np.random.default_rng(len(name)).normal(0, grain, a.shape[:2])[..., None]
  im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); im.save(os.path.join(OUT, name + '.png')); print('FACE', name, im.size)

def clock_dial(n=1024):
  # white enamel dial, aged a little (crazing, warm tone), black Roman hours, minute track, two winding holes
  im = Image.new('RGB', (n, n), (236, 231, 214)); d = ImageDraw.Draw(im); c = n / 2
  a = np.asarray(im, np.float32); yy, xx = np.mgrid[0:n, 0:n]; r = np.hypot(xx - c, yy - c) / c
  a *= (1 - 0.06 * r ** 2)[..., None]; a[..., 2] *= 0.97; im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
  for k in range(60):   # minute track between two rings
    t = math.radians(k * 6); r0, r1 = c * 0.86, c * (0.80 if k % 5 == 0 else 0.835); w = 6 if k % 5 == 0 else 3
    d.line([(c + r0 * math.sin(t), c - r0 * math.cos(t)), (c + r1 * math.sin(t), c - r1 * math.cos(t))], fill=(25, 22, 20), width=w)
  for rr in (0.86, 0.80): d.ellipse([c - c * rr, c - c * rr, c + c * rr, c + c * rr], outline=(25, 22, 20), width=3)
  rom = ['XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']; f = font(int(n * 0.085), serif=True)
  for k, s in enumerate(rom):
    t = math.radians(k * 30); rr = c * 0.66; x, y = c + rr * math.sin(t), c - rr * math.cos(t)
    tile = Image.new('L', (int(n * 0.3), int(n * 0.14)), 0); td = ImageDraw.Draw(tile); ctext(td, (tile.size[0] / 2, tile.size[1] / 2), s, f, 255)
    tile = tile.rotate(-k * 30, expand=True, resample=Image.BICUBIC); im.paste((22, 20, 18), (int(x - tile.size[0] / 2), int(y - tile.size[1] / 2)), tile)
  for sx in (-1, 1):   # winding arbors (going train + strike train)
    x, y, rr = c + sx * c * 0.30, c + c * 0.20, c * 0.045
    d.ellipse([x - rr * 1.5, y - rr * 1.5, x + rr * 1.5, y + rr * 1.5], fill=(180, 150, 90)); d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(30, 25, 20))
  a = np.asarray(im, np.float32)   # fine crazing in the enamel
  g = np.random.default_rng(3)
  for _ in range(90):
    x, y = g.uniform(0, n, 2); L = g.uniform(20, 90); t = g.uniform(0, math.pi)
    ImageDraw.Draw(im).line([(x, y), (x + L * math.cos(t), y + L * math.sin(t))], fill=(210, 204, 186), width=1)
  save(im, 'clock_dial', grain=2.5)

def radio_scale(w=2048, h=512):
  # glass tuning scale of a 1940s valve set: three wavebands, frequencies and invented Veyra station names
  im = Image.new('RGB', (w, h), (214, 196, 150)); d = ImageDraw.Draw(im); f = font(30, serif=True); fs = font(22); fb = font(26, bold=True)
  names = ['Highward', 'Ossen', 'Tellmar', 'Kavri', 'Lune Port', 'Dray', 'Saltmere', 'Ombrik', 'Ferrow', 'Annet', 'Vell', 'Corran', 'Istel', 'Marrow Bay', 'Quill', 'Pelt']
  for b, (lab, f0, f1, y) in enumerate((('LONG', 150, 350, 110), ('MEDIUM', 550, 1600, 250), ('SHORT', 6, 18, 390))):
    d.text((20, y - 16), lab, font=fb, fill=(60, 30, 20)); d.line([(170, y), (w - 30, y)], fill=(40, 30, 25), width=3)
    for k in range(25):
      x = 170 + k * (w - 200) / 24; d.line([(x, y - (14 if k % 4 == 0 else 7)), (x, y + (14 if k % 4 == 0 else 7))], fill=(40, 30, 25), width=2)
      if k % 4 == 0: ctext(d, (x, y + 34), ('%d' % round(f0 + (f1 - f0) * k / 24)) if f1 > 50 else '%g' % round(f0 + (f1 - f0) * k / 24, 1), fs, (50, 35, 25))
    for k in range(5):
      x = 260 + k * (w - 380) / 4 + rnd.uniform(-40, 40); ctext(d, (x, y - 42), names[(b * 5 + k) % len(names)], f, (90, 20, 15))
  d.rectangle([4, 4, w - 5, h - 5], outline=(70, 50, 35), width=6)
  save(im, 'radio_scale', grain=3)

def phone_screen(w=720, h=1560):
  # lock/home screen: original wallpaper (Veyra dusk over water), time, date, a row of plain icon tiles (no real apps)
  yy = np.linspace(0, 1, h)[:, None, None]; top = np.array([28, 40, 92], np.float32); mid = np.array([214, 120, 92], np.float32); low = np.array([20, 28, 44], np.float32)
  a = np.where(yy < 0.55, top + (mid - top) * (yy / 0.55) ** 1.6, mid + (low - mid) * np.clip((yy - 0.55) / 0.2, 0, 1)) * np.ones((1, w, 1))
  im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
  d.ellipse([w * 0.58, h * 0.40, w * 0.78, h * 0.40 + w * 0.2], fill=(255, 196, 140))   # low sun
  for k in range(40):   # glints on the water
    y = h * 0.6 + k * 9; x = w * 0.68 + rnd.uniform(-60, 60) * (1 + k / 20); d.line([(x - 20, y), (x + 20, y)], fill=(250, 170, 120), width=2)
  d.polygon([(0, h * 0.56), (w * 0.2, h * 0.50), (w * 0.42, h * 0.55), (w * 0.55, h * 0.56), (0, h * 0.58)], fill=(24, 22, 36))   # headland
  ctext(d, (w / 2, h * 0.14), '7:20', font(170), (250, 250, 252)); ctext(d, (w / 2, h * 0.23), 'Thursday, Ninth of Thaw', font(40), (240, 240, 245))
  d.text((40, 22), '10:42', font=font(34, bold=True), fill=(255, 255, 255))
  for k in range(3): d.rectangle([w - 150 + k * 14, 46 - k * 9, w - 141 + k * 14, 50], fill=(255, 255, 255))
  d.rounded_rectangle([w - 92, 24, w - 40, 50], 6, outline=(255, 255, 255), width=3); d.rectangle([w - 88, 28, w - 56, 46], fill=(255, 255, 255))
  cols = [(90, 190, 120), (80, 150, 230), (240, 180, 60), (230, 90, 80)]
  for k, cc in enumerate(cols):   # dock: plain rounded tiles with simple glyphs (call, message, camera, music)
    x = 60 + k * (w - 120) / 4 + 8; y = h * 0.86; s = (w - 120) / 4 - 16
    d.rounded_rectangle([x, y, x + s, y + s], 34, fill=cc); g = [(x + s * 0.3, y + s * 0.3), (x + s * 0.7, y + s * 0.7)]
    if k == 0: d.arc([x + s * 0.25, y + s * 0.25, x + s * 0.75, y + s * 0.75], 100, 260, fill=(255, 255, 255), width=12)
    if k == 1: d.rounded_rectangle([x + s * 0.22, y + s * 0.3, x + s * 0.78, y + s * 0.66], 14, fill=(255, 255, 255))
    if k == 2: d.ellipse([x + s * 0.3, y + s * 0.3, x + s * 0.7, y + s * 0.7], outline=(255, 255, 255), width=10)
    if k == 3: d.ellipse([x + s * 0.28, y + s * 0.55, x + s * 0.48, y + s * 0.72], fill=(255, 255, 255)); d.line([(x + s * 0.46, y + s * 0.63), (x + s * 0.46, y + s * 0.28), (x + s * 0.7, y + s * 0.24)], fill=(255, 255, 255), width=9)
  d.rounded_rectangle([w * 0.35, h - 26, w * 0.65, h - 16], 5, fill=(240, 240, 240))
  save(im, 'phone_screen', grain=1.5, blur=0.3)

def laptop_screen(w=1600, h=1000):
  # 16 Dec review ('cartoon UI'): a real working screen like the refs: a spreadsheet-style document app, light grey
  # chrome, dense small text runs and table rules, muted colours, a narrow side panel. Original layout, no brand UI.
  im = Image.new('RGB', (w, h), (246, 246, 244)); d = ImageDraw.Draw(im); g = random.Random(5)
  d.rectangle([0, 0, w, 34], fill=(222, 222, 224)); d.rectangle([0, 34, w, 92], fill=(236, 236, 238))
  for k in range(3): d.ellipse([14 + k * 22, 10, 28 + k * 22, 24], fill=(150, 150, 154))
  d.rounded_rectangle([w * 0.36, 8, w * 0.64, 27], 6, fill=(248, 248, 248))
  for k in range(26):   # toolbar glyphs
    x = 20 + k * 34 + (14 if k > 12 else 0); d.rectangle([x, 52, x + 18, 70], fill=(120, 124, 132) if k % 5 else (60, 110, 170))
  d.rectangle([0, 92, w * 0.15, h], fill=(238, 238, 240)); d.line([(w * 0.15, 92), (w * 0.15, h)], fill=(200, 200, 204), width=2)
  for k in range(22):
    L = g.uniform(0.35, 0.9) * w * 0.11; d.rectangle([16, 116 + k * 34, 16 + L, 124 + k * 34], fill=(120, 120, 126))
  x0, x1 = w * 0.17, w * 0.985; cols = [x0, x0 + 60, x0 + 520, x0 + 820, x1]
  d.rectangle([x0, 110, x1, 150], fill=(214, 224, 236))
  for r in range(24):
    y = 150 + r * 34; d.line([(x0, y), (x1, y)], fill=(205, 205, 210), width=2)
    for c in range(len(cols) - 1):
      if r == 0: continue
      L = g.uniform(0.3, 0.92) * (cols[c + 1] - cols[c] - 24); d.rectangle([cols[c] + 10, y + 12, cols[c] + 10 + L, y + 21], fill=(70, 72, 78) if c else (140, 140, 146))
  for c in cols: d.line([(c, 110), (c, 150 + 23 * 34)], fill=(205, 205, 210), width=2)
  for c in range(len(cols) - 1): d.rectangle([cols[c] + 10, 124, cols[c] + 10 + 90, 134], fill=(50, 60, 80))
  d.rectangle([x0, 150 + 7 * 34, x1, 150 + 8 * 34], outline=(70, 120, 190), width=3)
  d.rectangle([0, h - 26, w, h], fill=(226, 226, 228)); d.text((w - 90, h - 24), '10:42', font=font(18), fill=(80, 80, 86))
  a = np.asarray(im, np.float32); yy, xx = np.mgrid[0:h, 0:w]; a *= (0.86 + 0.14 * (1 - ((xx / w - 0.5) ** 2 + (yy / h - 0.45) ** 2)))[..., None]
  save(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), 'laptop_screen', grain=1.5, blur=1.0)   # a camera never resolves screen text pixel-sharp at room distance

def tv_game(w=1600, h=900):
  # what a console shows: an original third-person scene (figure on a ridge at dusk) and a plain HUD
  yy = np.linspace(0, 1, h)[:, None, None]; a = (np.array([40, 60, 110], np.float32) * (1 - yy) + np.array([240, 150, 90], np.float32) * yy) * np.ones((1, w, 1))
  im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
  d.polygon([(0, h * 0.7), (w * 0.3, h * 0.55), (w * 0.55, h * 0.66), (w * 0.8, h * 0.5), (w, h * 0.6), (w, h), (0, h)], fill=(40, 34, 44))
  d.ellipse([w * 0.47, h * 0.53, w * 0.5, h * 0.58], fill=(20, 18, 22)); d.rectangle([w * 0.475, h * 0.575, w * 0.495, h * 0.66], fill=(20, 18, 22))
  d.rounded_rectangle([40, 40, 420, 66], 8, outline=(255, 255, 255), width=3); d.rounded_rectangle([44, 44, 330, 62], 6, fill=(220, 70, 60))
  save(im, 'tv_game', grain=2, blur=0.3)

def keycaps(w=2048, h=768):
  # legends for a laptop keyboard (white on near-black), laid out on the same grid make.py uses
  im = Image.new('RGB', (w, h), (42, 42, 45)); d = ImageDraw.Draw(im); rows = ['1234567890-=', 'QWERTYUIOP[]', 'ASDFGHJKL;\'', 'ZXCVBNM,./']
  kw = w / 14.5; kh = h / 6
  for r, s in enumerate(rows):
    for k, ch in enumerate(s): ctext(d, ((k + 1.0 + r * 0.5) * kw + kw * 0.3, (r + 1.5) * kh), ch, font(40), (225, 225, 228))
  save(im, 'keycaps', grain=1.0, blur=0.9)   # printed legends are not pixel-sharp (paste focus x1.6)

def camera_view(w=960, h=640):
  # rear screen of a camera: live view of a coast at dusk with plain framing marks and exposure figures (no brand UI)
  yy = np.linspace(0, 1, h)[:, None, None]; a = (np.array([60, 90, 140], np.float32) * (1 - yy) + np.array([235, 170, 120], np.float32) * yy) * np.ones((1, w, 1))
  im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
  d.polygon([(0, h * 0.62), (w * 0.25, h * 0.5), (w * 0.4, h * 0.58), (w * 0.7, h * 0.45), (w, h * 0.55), (w, h), (0, h)], fill=(52, 60, 58))
  d.rectangle([0, h * 0.78, w, h], fill=(40, 60, 80))
  for x, y in ((w * 0.38, h * 0.38), (w * 0.62, h * 0.38), (w * 0.38, h * 0.62), (w * 0.62, h * 0.62)):
    sx = 1 if x < w / 2 else -1; sy = 1 if y < h / 2 else -1; d.line([(x, y), (x + sx * 30, y)], fill=(255, 255, 255), width=3); d.line([(x, y), (x, y + sy * 30)], fill=(255, 255, 255), width=3)
  d.rectangle([0, h - 54, w, h], fill=(0, 0, 0)); f = font(30)
  for k, t in enumerate(('1/250', 'F5.6', 'ISO 200', '+0.3', '[ 742 ]')): d.text((24 + k * 180, h - 44), t, font=f, fill=(240, 240, 240))
  save(im, 'camera_view', grain=2, blur=0.3)

def phone_dial_card(n=512):
  # centre card of a rotary dial: a made-up exchange name and number, typed on cream card
  im = Image.new('RGB', (n, n), (226, 218, 196)); d = ImageDraw.Draw(im)
  ctext(d, (n / 2, n * 0.40), 'OSSEN 4-2071', font(54, serif=True), (40, 30, 25)); ctext(d, (n / 2, n * 0.60), 'EXCHANGE', font(34), (90, 30, 25))
  save(im, 'phone_dial_card', grain=3)

def dial_numbers(n=1024):
  # finger-wheel ring: digits printed around under the holes (1 at top right, clockwise to 0), like every rotary set
  im = Image.new('RGB', (n, n), (42, 42, 45)); d = ImageDraw.Draw(im); c = n / 2
  for k in range(10):
    rr = c * 0.70
    x = c + rr * math.cos(math.radians(60 - k * 30)); y = c - rr * math.sin(math.radians(60 - k * 30))
    d.ellipse([x - 58, y - 58, x + 58, y + 58], fill=(236, 232, 220)); ctext(d, (x, y), str((k + 1) % 10), font(70, bold=True), (25, 25, 25))
  save(im, 'dial_numbers', grain=2)

def extinguisher_label(w=2560, h=1024):
  # wrap label of a dry-powder extinguisher, the whole ring (0.50 m x 0.20 m): printed panel on the front third only
  # (u 0.5 = front), red body colour round the back; plain safety text, class boxes, made-up maker (no brand)
  im = Image.new('RGB', (w, h), (107, 6, 5)); d = ImageDraw.Draw(im); x0, x1 = int(w * 0.33), int(w * 0.67); cx = (x0 + x1) / 2
  d.rectangle([x0, 0, x1, h], fill=(236, 232, 224)); d.rectangle([x0, 0, x1, 170], fill=(150, 12, 10))
  ctext(d, (cx, 85), 'FIRE EXTINGUISHER', font(84, bold=True), (245, 240, 235))
  ctext(d, (cx, 250), 'DRY POWDER  6 kg', font(72, bold=True), (30, 30, 30))
  for k, t in enumerate(('1. PULL PIN', '2. AIM AT BASE OF FIRE', '3. SQUEEZE LEVER', '4. SWEEP SIDE TO SIDE')): d.text((x0 + 50, 350 + k * 62), t, font=font(44), fill=(30, 30, 30))
  for k, (lab, col) in enumerate((('A', (20, 110, 40)), ('B', (170, 20, 20)), ('C', (20, 60, 150)))):
    x = x0 + 120 + k * 190; d.rectangle([x, 640, x + 150, 790], outline=col, width=9); ctext(d, (x + 75, 715), lab, font(96, bold=True), col)
  d.text((x0 + 50, 850), 'Keep upright. Check gauge monthly. Recharge after use.', font=font(30), fill=(60, 60, 60))
  d.text((x0 + 50, 910), 'Harrowvale Safety Works   Lot 4-271', font=font(30), fill=(90, 90, 90))
  save(im, 'extinguisher_label', grain=2.5)

def watch_dial(n=1024):
  # pocket-watch dial: warm white enamel, black Arabic hours, red five-minute figures, minute track, small seconds at 6
  im = Image.new('RGB', (n, n), (240, 236, 224)); d = ImageDraw.Draw(im); c = n / 2
  for k in range(60):
    t = math.radians(k * 6); r0, r1 = c * 0.93, c * (0.87 if k % 5 == 0 else 0.90)
    d.line([(c + r0 * math.sin(t), c - r0 * math.cos(t)), (c + r1 * math.sin(t), c - r1 * math.cos(t))], fill=(20, 20, 20), width=5 if k % 5 == 0 else 2)
  d.ellipse([c - c * 0.93, c - c * 0.93, c + c * 0.93, c + c * 0.93], outline=(20, 20, 20), width=3)
  for h in range(1, 13):
    if h == 6: continue
    t = math.radians(h * 30); rr = c * 0.72; ctext(d, (c + rr * math.sin(t), c - rr * math.cos(t)), str(h), font(110, serif=True), (18, 18, 18))
    rr = c * 0.985; ctext(d, (c + rr * math.sin(t), c - rr * math.cos(t)), '%02d' % (h * 5 % 60), font(30), (150, 25, 20))
  sc = (c, c + c * 0.45); d.ellipse([sc[0] - c * 0.2, sc[1] - c * 0.2, sc[0] + c * 0.2, sc[1] + c * 0.2], outline=(20, 20, 20), width=3)
  for k in range(12):
    t = math.radians(k * 30); d.line([(sc[0] + c * 0.2 * math.sin(t), sc[1] - c * 0.2 * math.cos(t)), (sc[0] + c * 0.17 * math.sin(t), sc[1] - c * 0.17 * math.cos(t))], fill=(20, 20, 20), width=3)
  ctext(d, (c, c * 0.62), 'ARVEN & SONS', font(34, serif=True), (40, 40, 40))
  save(im, 'watch_dial', grain=2)

def compass_card(n=1024):
  # floating compass card: 32 points, degrees every 5, original rose (no maker), N marked by a plain fleur shape
  im = Image.new('RGB', (n, n), (232, 226, 206)); d = ImageDraw.Draw(im); c = n / 2
  for k in range(72):
    t = math.radians(k * 5); r0, r1 = c * 0.97, c * (0.88 if k % 2 == 0 else 0.92)
    d.line([(c + r0 * math.sin(t), c - r0 * math.cos(t)), (c + r1 * math.sin(t), c - r1 * math.cos(t))], fill=(25, 25, 25), width=3)
  for k in range(0, 360, 30):
    t = math.radians(k); rr = c * 0.80; ctext(d, (c + rr * math.sin(t), c - rr * math.cos(t)), str(k), font(34), (25, 25, 25))
  for k in range(32):
    t = math.radians(k * 11.25); L = c * (0.66 if k % 8 == 0 else 0.5 if k % 4 == 0 else 0.4 if k % 2 == 0 else 0.3); w = c * (0.07 if k % 8 == 0 else 0.05 if k % 4 == 0 else 0.035)
    tip = (c + L * math.sin(t), c - L * math.cos(t)); l_ = (c + w * math.sin(t - 1.5708), c - w * math.cos(t - 1.5708)); r_ = (c + w * math.sin(t + 1.5708), c - w * math.cos(t + 1.5708))
    col = (150, 25, 20) if k == 0 else (25, 25, 25) if k % 2 == 0 else (90, 90, 80)
    d.polygon([l_, tip, (c, c)], fill=col); d.polygon([r_, tip, (c, c)], fill=(232, 226, 206) if k else (200, 60, 50), outline=col)
  for k, t_ in enumerate(('N', 'E', 'S', 'W')):
    t = math.radians(k * 90); rr = c * 0.72; ctext(d, (c + rr * math.sin(t), c - rr * math.cos(t)), t_, font(70, bold=True, serif=True), (150, 25, 20) if k == 0 else (25, 25, 25))
  save(im, 'compass_card', grain=2)

def tape_scale(w=2048, h=128):
  # 5 m tape blade, first 160 mm: yellow lacquer, black mm/cm marks, red every 10 cm (plain, no maker)
  im = Image.new('RGB', (w, h), (222, 182, 32)); d = ImageDraw.Draw(im); pxmm = w / 160.0
  for mm in range(0, 161):
    x = mm * pxmm; L = h * (0.5 if mm % 10 == 0 else 0.32 if mm % 5 == 0 else 0.2)
    d.line([(x, 0), (x, L)], fill=(20, 18, 15), width=3 if mm % 10 == 0 else 2)
    if mm % 10 == 0 and mm: ctext(d, (x - 14, h * 0.72), str(mm // 10), font(44, bold=True), (150, 20, 15) if mm % 100 == 0 else (20, 18, 15))
  save(im, 'tape_scale', grain=2, blur=0.6)

def reckoner_register(w=2048, h=256):
  # result register of a pinwheel reckoner: a row of 12 number wheels behind windows, black wheels, white engraved
  # digits, brass window frames drawn as thin lines; a red decimal marker. Shows 000004096128 (a sample sum).
  im = Image.new('RGB', (w, h), (40, 34, 26)); d = ImageDraw.Draw(im); n = 12; cw = w / n; val = '000004096128'
  for k in range(n):
    x0 = k * cw; d.rectangle([x0 + cw * 0.14, h * 0.12, x0 + cw * 0.86, h * 0.88], fill=(14, 13, 12), outline=(150, 118, 58), width=4)
    ctext(d, (x0 + cw * 0.5 - 24, h * 0.22), val[k], font(120, serif=True), (225, 222, 210))
  d.ellipse([w * 0.75 - 9, h * 0.9, w * 0.75 + 9, h * 0.98], fill=(170, 30, 25))
  save(im, 'reckoner_register', grain=3, blur=0.6)

def bulb_carton(w=512, h=896):
  # one side of an era V lamp carton (70 x 120 mm, printed card): cream board, a drawn clear bulb with its filament,
  # plain product words and a made-up maker (no brand); a thin coloured band top and bottom
  im = Image.new('RGB', (w, h), (232, 222, 196)); d = ImageDraw.Draw(im); band = (32, 72, 118)
  d.rectangle([0, 0, w, 64], fill=band); d.rectangle([0, h - 64, w, h], fill=band)
  cx, cy = w // 2, 330
  d.ellipse([cx - 120, cy - 150, cx + 120, cy + 90], outline=(70, 60, 45), width=6); d.rectangle([cx - 46, cy + 70, cx + 46, cy + 170], fill=(176, 140, 70), outline=(70, 60, 45), width=5)
  for x0 in (cx - 60, cx + 46): d.rectangle([x0, cy + 110, x0 + 14, cy + 126], fill=(150, 120, 60), outline=(70, 60, 45), width=3)   # bayonet pins, no thread
  d.line([cx - 22, cy + 70, cx - 30, cy - 20], fill=(70, 60, 45), width=4); d.line([cx + 22, cy + 70, cx + 30, cy - 20], fill=(70, 60, 45), width=4)
  pts = [(cx - 30 + 60 * t / 24, cy - 20 - 14 * math.sin(t * math.pi / 2)) for t in range(25)]; d.line(pts, fill=(200, 120, 30), width=5)
  ctext(d, (cx, 560), 'ELECTRIC LAMP', font(50, bold=True), band)
  ctext(d, (cx, 630), '60 W   230 V', font(46, bold=True), (40, 36, 30))
  ctext(d, (cx, 690), 'clear  \u00b7  bayonet cap', font(34), (60, 54, 44))
  ctext(d, (cx, 760), 'Corlith Lamp Works', font(30, serif=True), (90, 80, 64))
  ctext(d, (cx, 32), 'HANDLE WITH CARE', font(28, bold=True), (236, 230, 214)); ctext(d, (cx, h - 32), 'LONG LIFE  1000 h', font(28, bold=True), (236, 230, 214))
  save(im, 'bulb_carton', grain=4, blur=0.5)

def vitals_screen(w=1280, h=800):
  # bedside patient monitor picture: ECG (green), pleth (cyan), respiration (yellow) traces on black with their numbers
  # on the right, blood pressure and temperature boxes below; plain labels, made-up bed name, no maker marks
  im = Image.new('RGB', (w, h), (4, 6, 8)); d = ImageDraw.Draw(im); X1 = int(w * 0.70)
  d.rectangle([0, 0, w, 44], fill=(20, 26, 34)); d.text((20, 8), 'BED 4   ADULT', font=font(28, bold=True), fill=(200, 210, 220)); d.text((w - 160, 8), '14:32', font=font(28), fill=(200, 210, 220))
  def trace(y0, amp, col, fn, lab):
    d.text((14, y0 - amp - 34), lab, font=font(24, bold=True), fill=col)
    pts = [(x, y0 - amp * fn(x / 140.0)) for x in range(10, X1 - 20, 2)]; d.line(pts, fill=col, width=3)
  def ecg(t):
    f = t % 1.0
    return (0.12 * math.exp(-((f - 0.18) / 0.03) ** 2) - 0.15 * math.exp(-((f - 0.30) / 0.008) ** 2) + 1.0 * math.exp(-((f - 0.32) / 0.010) ** 2)
            - 0.25 * math.exp(-((f - 0.345) / 0.010) ** 2) + 0.25 * math.exp(-((f - 0.55) / 0.05) ** 2))
  def pleth(t):
    f = (t - 0.1) % 1.0
    return 0.9 * math.exp(-((f - 0.25) / 0.09) ** 2) + 0.35 * math.exp(-((f - 0.48) / 0.08) ** 2)
  trace(220, 110, (60, 230, 90), ecg, 'II'); trace(430, 80, (70, 210, 240), pleth, 'Pleth'); trace(600, 40, (240, 220, 70), lambda t: math.sin(t * 2 * math.pi / 3.6), 'Resp')
  d.line([X1, 50, X1, h], fill=(40, 48, 58), width=2)
  for y, lab, val, col, sz in ((90, 'HR', '72', (60, 230, 90), 130), (300, 'SpO2', '98', (70, 210, 240), 120), (500, 'RR', '16', (240, 220, 70), 90)):
    d.text((X1 + 24, y), lab, font=font(30, bold=True), fill=col); d.text((X1 + 70, y + 30), val, font=font(sz, bold=True), fill=col)
  d.rectangle([20, h - 150, X1 - 20, h - 20], outline=(60, 68, 80), width=2)
  d.text((40, h - 140), 'NIBP  mmHg', font=font(26, bold=True), fill=(225, 225, 230)); d.text((40, h - 106), '118/76', font=font(70, bold=True), fill=(240, 240, 245)); d.text((330, h - 80), '(90)', font=font(36), fill=(200, 200, 205))
  d.text((X1 + 24, h - 140), 'Temp', font=font(26, bold=True), fill=(230, 150, 220)); d.text((X1 + 24, h - 106), '36.8', font=font(70, bold=True), fill=(230, 150, 220))
  save(im, 'vitals_screen', grain=1.0, blur=0.5)

def departures_board(s=1.5):
  # airport departures board front (one picture across the whole glass, 2.46 x 0.86 m at 1.5 px/mm): lit header
  # 'Departures' with a plane sign and the clock, two screens of flights (time, destination, flight, gate, remarks).
  # Places are Veyra's own, flight codes made up, no carrier marks; no 13 anywhere (owner rule)
  W, H = int(2460 * s), int(860 * s); im = Image.new('RGB', (W, H), (6, 12, 30)); d = ImageDraw.Draw(im)
  px = lambda mm: int(mm * s)
  d.rectangle([0, 0, W, px(160)], fill=(10, 26, 72))
  cy = px(80); x0 = px(60)   # plane sign: fuselage, swept wings, tail, seen from above, nose up-right
  pl = [(0, -4), (2, -1), (9, 3), (9, 5), (2, 3), (1, 8), (3, 10), (3, 11), (0, 10), (-3, 11), (-3, 10), (-1, 8), (-2, 3), (-9, 5), (-9, 3), (-2, -1)]
  import math as m_; a = m_.radians(45); k = px(6.5)
  d.polygon([(x0 + px(40) + k * (x * m_.cos(a) - y * m_.sin(a)), cy + k * (x * m_.sin(a) + y * m_.cos(a)) - px(5)) for x, y in pl], fill=(245, 245, 240))
  d.text((x0 + px(120), cy - px(52)), 'Departures', font=font(px(92), bold=True), fill=(250, 250, 245))
  ctext(d, (W - px(170), cy), '14:42', font(px(86), bold=True), (255, 205, 60))
  rows = [('14:50', 'Harrowmere', 'TW 2140', 'A4', 'Gate closed', (235, 80, 70)), ('14:55', 'Calder Bay', 'VE 318', 'B9', 'Boarding', (90, 220, 110)),
          ('15:05', 'Oskaro', 'TW 1702', 'A2', 'Boarding', (90, 220, 110)), ('15:10', 'Lune Point', 'KR 45', 'C11', 'Go to gate', (240, 240, 240)),
          ('15:20', 'Saltreach', 'VE 602', 'B4', 'Delayed 16:05', (255, 190, 50)), ('15:25', 'Tamsk', 'TW 980', 'A7', 'On time', (240, 240, 240)),
          ('15:35', 'Greyhaven Intl', 'AO 221', 'C3', 'On time', (240, 240, 240)), ('15:40', 'Vell', 'KR 77', 'C8', 'On time', (240, 240, 240)),
          ('15:50', 'Morrow Fields', 'TW 2266', 'A1', 'On time', (240, 240, 240)),
          ('16:00', 'Ostrand', 'VE 514', 'B2', 'On time', (240, 240, 240)), ('16:10', 'Port Ilen', 'AO 90', 'C6', 'Cancelled', (235, 80, 70)),
          ('16:15', 'Harrowmere', 'TW 2146', 'A5', 'On time', (240, 240, 240)), ('16:25', 'Quillan', 'KR 410', 'C10', 'On time', (240, 240, 240)),
          ('16:35', 'Calder Bay', 'VE 324', 'B7', 'Delayed 17:10', (255, 190, 50)), ('16:45', 'Asterby', 'AO 352', 'C2', 'On time', (240, 240, 240)),
          ('16:50', 'Oskaro', 'TW 1708', 'A8', 'On time', (240, 240, 240)), ('17:00', 'Nimbrel', 'VE 87', 'B1', 'On time', (240, 240, 240)),
          ('17:05', 'Lune Point', 'KR 49', 'C5', 'On time', (240, 240, 240))]
  for k, (sx0, sx1) in enumerate(((0, 1210), (1250, 2460))):
    X0, X1 = px(sx0), px(sx1); Y0 = px(180); rh = px(68)
    d.rectangle([X0, Y0, X1, Y0 + px(56)], fill=(8, 20, 58)); cols = [X0 + px(c) for c in (20, 175, 530, 715, 830)]
    for c, lab in zip(cols, ('Time', 'Destination', 'Flight', 'Gate', 'Remarks')): d.text((c, Y0 + px(10)), lab, font=font(px(34), bold=True), fill=(255, 214, 70))
    for j, r in enumerate(rows[k * 9:(k + 1) * 9]):
      y = Y0 + px(62) + j * rh; d.rectangle([X0, y, X1, y + rh - px(4)], fill=(16, 42, 108) if j % 2 else (24, 58, 140))   # typical flight boards: blue rows, white text, yellow times
      for c, v in zip(cols, r[:4]): d.text((c, y + px(12)), v, font=font(px(40), bold=c == cols[0]), fill=(255, 214, 70) if c == cols[0] else (250, 250, 245))
      d.text((cols[4], y + px(13)), r[4], font=font(px(38), bold=True), fill=r[5])
  assert '13' not in ' '.join(' '.join(r[:5]) for r in rows)
  save(im, 'departures_board', grain=1.0, blur=0.4)

def console_screens(s=2.0):
  # launch control operator console: three screens drawn as one strip (1.72 x 0.30 m at 2 px/mm, gaps unused):
  # left = ascent plan (altitude / downrange curves), centre = countdown clock + go/no-go poll, right = vehicle
  # telemetry (tank pressures, temperatures, battery). Vehicle and pad names are made up; no 13 anywhere
  W, H = int(1720 * s), int(300 * s); im = Image.new('RGB', (W, H), (6, 9, 14)); d = ImageDraw.Draw(im); px = lambda mm: int(mm * s)
  pages = [(-0.86 + 0.02, -0.30), (-0.27, 0.27), (0.30, 0.86 - 0.02)]
  X = [(px((a + 0.86) * 1000), px((b + 0.86) * 1000)) for a, b in pages]
  white, dim, grn, amb, red, cy = (230, 235, 240), (120, 135, 150), (70, 220, 110), (250, 190, 50), (235, 80, 70), (80, 200, 240)
  for x0, x1 in X: d.rectangle([x0, 0, x1, px(22)], fill=(22, 32, 52))
  (a0, a1), (b0, b1), (c0, c1) = X
  d.text((a0 + px(8), px(3)), 'ASCENT PLAN   V-2 / PAD B', font=font(px(14), bold=True), fill=white)
  d.text((b0 + px(8), px(3)), 'COUNT', font=font(px(14), bold=True), fill=white); d.text((b1 - px(120), px(3)), 'UTC 09:42:06', font=font(px(14)), fill=dim)
  d.text((c0 + px(8), px(3)), 'VEHICLE TELEMETRY', font=font(px(14), bold=True), fill=white)
  # left: axes + nominal (dim) and predicted (cyan) altitude curves, downrange in amber
  gx0, gx1, gy0, gy1 = a0 + px(40), a1 - px(14), px(40), px(270)
  d.line([gx0, gy0, gx0, gy1, gx1, gy1], fill=dim, width=2)
  for k in range(1, 6): y = gy1 - (gy1 - gy0) * k / 6; d.line([gx0, y, gx1, y], fill=(30, 40, 56), width=1); d.text((a0 + px(4), y - px(6)), '%d' % (k * 40), font=font(px(11)), fill=dim)
  for col, f, w_ in ((dim, lambda t: 1 - (1 - t) ** 2.2, 2), (cy, lambda t: (1 - (1 - t) ** 2.2) * 0.985, 3), (amb, lambda t: t ** 1.8, 2)):
    d.line([(gx0 + (gx1 - gx0) * i / 200, gy1 - (gy1 - gy0) * 0.92 * f(i / 200)) for i in range(201)], fill=col, width=w_)
  d.text((gx1 - px(150), gy1 - px(40)), 'alt km  downrange', font=font(px(12)), fill=dim)
  # centre: countdown + poll
  ctext(d, ((b0 + b1) // 2, px(68)), 'T- 00:09:42', font(px(52), bold=True), amb)
  ctext(d, ((b0 + b1) // 2, px(108)), 'HOLD POINT T- 00:04:00', font(px(13)), dim)
  poll = [('RANGE', 'GO', grn), ('WEATHER', 'GO', grn), ('PROPULSION', 'GO', grn), ('GUIDANCE', 'GO', grn), ('GROUND POWER', 'GO', grn), ('RECOVERY', 'STANDBY', amb), ('FLIGHT SAFETY', 'GO', grn), ('LAUNCH DIRECTOR', '--', dim)]
  for k, (n, v, c) in enumerate(poll):
    cx = b0 + px(14) + (k // 4) * (b1 - b0) // 2; y = px(128) + (k % 4) * px(40)
    d.rectangle([cx, y, cx + (b1 - b0) // 2 - px(24), y + px(32)], outline=(40, 52, 70), width=2); d.text((cx + px(8), y + px(8)), n, font=font(px(13), bold=True), fill=white)
    d.text((cx + (b1 - b0) // 2 - px(90), y + px(7)), v, font=font(px(15), bold=True), fill=c)
  # right: bar gauges + numbers
  rows = [('LOX TANK', 0.82, '3.4 bar', grn), ('FUEL TANK', 0.78, '3.2 bar', grn), ('HELIUM', 0.64, '276 bar', grn), ('ENGINE BAY', 0.41, '18 C', grn),
          ('LOX TEMP', 0.92, '-182 C', cy), ('BATTERY', 0.88, '29.4 V', grn), ('VENT VALVE', 0.0, 'CLOSED', dim), ('FILL', 0.97, '97 %', amb)]
  for k, (n, f, v, c) in enumerate(rows):
    y = px(34) + k * px(32); d.text((c0 + px(10), y + px(6)), n, font=font(px(13), bold=True), fill=white)
    bx0, bx1 = c0 + px(140), c1 - px(110); d.rectangle([bx0, y + px(6), bx1, y + px(24)], outline=(50, 62, 80), width=2)
    if f: d.rectangle([bx0 + 3, y + px(6) + 3, bx0 + int((bx1 - bx0) * f) - 3, y + px(24) - 3], fill=c)
    d.text((c1 - px(100), y + px(6)), v, font=font(px(14), bold=True), fill=c)
  save(im, 'console_screens', grain=1.0, blur=0.4)

def _barcode(d, x, y, w, h, seed):
  r = random.Random(seed); xx = x
  while xx < x + w - 4:
    bw = r.choice((2, 2, 3, 4, 6)); d.rectangle([xx, y, xx + bw - 1, y + h], fill=(20, 20, 20)); xx += bw + r.choice((2, 3, 4))
def _bin_symbol(d, x, y, s):   # crossed-out wheelie bin (electrical waste), drawn
  d.polygon([(x, y + s * 0.2), (x + s * 0.7, y + s * 0.2), (x + s * 0.62, y + s), (x + s * 0.08, y + s)], outline=(20, 20, 20), width=3)
  d.line([(x - s * 0.1, y + s * 0.15), (x + s * 0.8, y + s * 0.15)], fill=(20, 20, 20), width=3)
  d.line([(x - s * 0.1, y), (x + s * 0.8, y + s * 1.1)], fill=(20, 20, 20), width=4); d.line([(x + s * 0.8, y), (x - s * 0.1, y + s * 1.1)], fill=(20, 20, 20), width=4)
def hardboard_back(w=1110, h=720):
  # valve radio back panel (0.37 x 0.24 m at 3 px/mm): brown hardboard, smooth face with fibre mottle, rows of
  # ventilation holes over the valves (dark inside, a lighter crushed ring at each edge), stamped arrow 'AERIAL / EARTH'
  r = random.Random(5); im = Image.new('RGB', (w, h), (92, 62, 38)); d = ImageDraw.Draw(im)
  for k in range(2600):
    x, y = r.randrange(w), r.randrange(h); c = r.randint(-12, 12); d.ellipse([x, y, x + r.randint(2, 9), y + r.randint(1, 4)], fill=(92 + c, 62 + c, 38 + c // 2))
  for row in range(6):
    for col in range(16):
      cx, cy = 150 + col * 50 + (25 if row % 2 else 0), 70 + row * 50
      d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=(118, 86, 58)); d.ellipse([cx - 13, cy - 13, cx + 13, cy + 13], fill=(12, 9, 7))
  d.text((70, h - 120), 'A  E', font=font(40, bold=True), fill=(40, 26, 16)); d.text((60, h - 70), 'AERIAL  EARTH', font=font(28), fill=(40, 26, 16))
  save(im, 'hardboard_back', grain=4.0, blur=0.6)

def plates():
  # rating plates and service labels, original wording (no maker names, no real certification marks, no 13 anywhere)
  def card(nm, W, H, bg, ink, lines, extra=None, grain=2.0):
    im = Image.new('RGB', (W, H), bg); d = ImageDraw.Draw(im); y = int(H * 0.06)
    for txt, sz, bold in lines:
      d.text((int(W * 0.06), y), txt, font=font(sz, bold=bold), fill=ink); y += int(sz * 1.3)
    if extra: extra(d, W, H)
    assert '13' not in ' '.join(t for t, _, _ in lines)
    save(im, nm, grain=grain, blur=0.5)
  # valve radio back: printed card label, aged cream, with the warning every set carried
  card('plate_radio', 640, 400, (196, 178, 140), (40, 30, 22), [('MODEL R-5  FIVE VALVE SUPERHET', 30, True), ('A.C. MAINS 200-250 V  50 c/s  45 W', 26, False),
       ('WAVEBANDS  LONG  MEDIUM  SHORT', 26, False), ('SERIAL No. 40871', 26, False), ('', 10, False), ('DANGER - HIGH VOLTAGE INSIDE', 30, True),
       ('Disconnect from the mains before', 24, False), ('removing the back.', 24, False)],
       lambda d, W, H: d.rectangle([6, 6, W - 7, H - 7], outline=(60, 45, 30), width=4), grain=5.0)
  # all-in-one computer: white regulatory sticker with barcode and the waste-bin symbol
  card('plate_desktop', 560, 840, (236, 236, 232), (25, 25, 25), [('All-in-one computer', 30, True), ('Model AIO-24', 28, False), ('100-240 V~ 50/60 Hz 2.5 A', 26, False),
       ('S/N 7K42-0918-55', 26, False), ('Made from 40% recycled', 22, False), ('aluminium', 22, False)],
       lambda d, W, H: (_barcode(d, 34, 470, W - 68, 120, 7), _bin_symbol(d, 40, 650, 120), d.text((200, 690), 'Do not dispose of\nwith household waste', font=font(22), fill=(25, 25, 25))))
  # patient monitor: medical equipment label (applied part symbol drawn as a heart in a box), asset + service dates
  def pm(d, W, H):
    d.rectangle([W - 170, 40, W - 50, 160], outline=(20, 20, 20), width=5); d.ellipse([W - 150, 70, W - 112, 108], fill=(20, 20, 20)); d.ellipse([W - 120, 70, W - 82, 108], fill=(20, 20, 20))
    d.polygon([(W - 150, 95), (W - 82, 95), (W - 116, 140)], fill=(20, 20, 20)); _barcode(d, 36, H - 150, W - 72, 100, 11)
  card('plate_monitor', 760, 520, (240, 240, 236), (25, 25, 25), [('Patient monitor PM-12', 32, True), ('100-240 V~ 50/60 Hz 1.2 A', 26, False), ('Battery 14.4 V 6.2 Ah Li-ion', 26, False),
       ('S/N PM12-26-04471', 26, False), ('ASSET WARD 4 / 0072', 26, True), ('Service due 06 / 2027', 26, False)], pm)
  # launch console: engraved-look asset tag, black on brushed aluminium
  def lc(d, W, H): d.rectangle([5, 5, W - 6, H - 6], outline=(30, 30, 30), width=3)
  card('plate_console', 620, 260, (178, 180, 182), (22, 22, 24), [('FIRING ROOM B  -  CONSOLE 3', 30, True), ('ASSET 20-4471   POWER 230 V 650 W', 24, False),
       ('EARTH BOND CHECKED 11/2026', 24, False), ('DO NOT DISCONNECT DURING COUNT', 24, True)], lc, grain=3.0)

if __name__ == '__main__':
  clock_dial(); radio_scale(); phone_screen(); laptop_screen(); tv_game(); keycaps(); camera_view(); phone_dial_card(); dial_numbers(); extinguisher_label(); watch_dial(); compass_card(); tape_scale(); reckoner_register(); bulb_carton(); vitals_screen(); departures_board(); console_screens(); plates(); hardboard_back()
