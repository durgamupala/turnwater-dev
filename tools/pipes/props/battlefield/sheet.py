#!/usr/bin/env python3
"""Contact sheet of views.mjs captures: python3 sheet.py CAPDIR id OUT.jpg   (far views also shown as a centre crop x3)"""
import sys, os
from PIL import Image, ImageDraw
d, id_, out = sys.argv[1], sys.argv[2], sys.argv[3]; D = os.path.join(d, id_)
names = [n for n in ('far50_a', 'far50_b', 'mid25', 'swoop10', 'low5', 'close', 'end', 'row50', 'row25', 'row10') if os.path.exists(os.path.join(D, n + '.jpg'))]
T = 512; tiles = []
for n in names:
  im = Image.open(os.path.join(D, n + '.jpg')).convert('RGB'); tiles.append((n, im.resize((T, T))))
  if n.startswith('far50') or n == 'row50':
    w, h = im.size; c = im.crop((w // 2 - w // 6, h // 2 - h // 6, w // 2 + w // 6, h // 2 + h // 6)).resize((T, T), Image.NEAREST); tiles.append((n + ' crop x3', c))
cols = 4; rows = (len(tiles) + cols - 1) // cols; S = Image.new('RGB', (cols * T, rows * T + 28), (20, 20, 20)); dr = ImageDraw.Draw(S)
dr.text((8, 6), id_, fill=(255, 255, 255))
for i, (n, im) in enumerate(tiles):
  x, y = (i % cols) * T, (i // cols) * T + 28; S.paste(im, (x, y)); dr.text((x + 6, y + 6), n, fill=(255, 255, 0))
S.save(out, quality=88); print('SHEET', out)
