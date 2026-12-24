import sys
from PIL import Image, ImageDraw
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); I = []
for f in sys.argv[4:]: i = Image.open(f).convert('RGB'); i.thumbnail((w, 9999)); I.append((f.split('/')[-1][:-4], i))
h = max(i.height for _, i in I) + 15; S = Image.new('RGB', (cols * w, -(-len(I) // cols) * h), 'white'); d = ImageDraw.Draw(S)
for n, (t, i) in enumerate(I): S.paste(i, (n % cols * w, n // cols * h + 15)); d.text((n % cols * w + 3, n // cols * h + 2), t, fill='black')
S.save(out, quality=88)
