# pictures of one run side by side: python3 lab/inch_s15/sheet.py OUT.jpg WIDE file...
import sys
from PIL import Image
o, w, f = sys.argv[1], int(sys.argv[2]), sys.argv[3:]; m = [Image.open(q) for q in f]; h = m[0].height * w // m[0].width; n = max(1, 1560 // w); s = Image.new('RGB', (n * w, (len(m) + n - 1) // n * h))
for i, k in enumerate(m): s.paste(k.resize((w, h)), (i % n * w, i // n * h))
s.save(o, quality=82)
