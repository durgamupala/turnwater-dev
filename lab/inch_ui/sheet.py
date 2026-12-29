"""sheet.py DIR OUT: the pictures of look.cjs side by side, seven in a row"""
import glob, sys
from PIL import Image
f = sorted(glob.glob(sys.argv[1] + '/*.png')); g = [Image.open(x).convert('RGB') for x in f]; g = [i.resize((402, round(402 * i.height / i.width))) for i in g]
for n in range(0, len(g), 7):
    r = g[n:n + 7]; o = Image.new('RGB', (412 * len(r), max(i.height for i in r))); [o.paste(i, (412 * k, 0)) for k, i in enumerate(r)]; o.save(f'{sys.argv[2]}{n // 7}.jpg', quality=88)
