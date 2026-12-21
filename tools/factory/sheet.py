#!/usr/bin/env python3
"""One review sheet per item from hall_audit.mjs captures: python3 tools/factory/sheet.py OUT [id ...]
Writes OUT/<id>_sheet.jpg (row 1: 8 sides, row 2: 2 high views + 4 close-ups), each tile labelled with its file name."""
import os, sys
from PIL import Image, ImageDraw
V = ['s000', 's045', 's090', 's135', 's180', 's225', 's270', 's315', 'hi045', 'hi225', 'c_base_f', 'c_base_b', 'c_top', 'c_mid']
out = sys.argv[1]; ids = sys.argv[2:] or sorted(d for d in os.listdir(out) if os.path.isdir(os.path.join(out, d)))
W = 360
for i in ids:
    d = os.path.join(out, i)
    if not all(os.path.exists(f'{d}/{v}.jpg') for v in V): print('SKIP', i); continue
    im = Image.new('RGB', (W * 7, W * 2)); dr = ImageDraw.Draw(im)
    for k, v in enumerate(V):
        x, y = (k % 7) * W, (k // 7) * W
        im.paste(Image.open(f'{d}/{v}.jpg').resize((W, W)), (x, y)); dr.rectangle([x, y, x + 70, y + 14], fill=(0, 0, 0)); dr.text((x + 3, y + 2), v, fill=(255, 255, 0))
    im.save(f'{out}/{i}_sheet.jpg', quality=85); print('SHEET', i)
