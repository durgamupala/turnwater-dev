# Contact sheet of all HSRD-100 cover images (4 views per scan) so scans can be chosen by eye (pod: LFS CDN).
#   python3 covers.py OUT_DIR
import sys, os, json, urllib.request
from PIL import Image, ImageDraw
O = sys.argv[1]; os.makedirs(O, exist_ok=True)
api = 'https://huggingface.co/api/datasets/digitalrealitylab/HSRD-100/tree/main/preview'
items = json.load(urllib.request.urlopen(api, timeout=60)); ims = []
for it in items:
  p = it['path']; f = os.path.join(O, os.path.basename(p))
  if not os.path.exists(f):
    try: urllib.request.urlretrieve('https://huggingface.co/datasets/digitalrealitylab/HSRD-100/resolve/main/' + p, f)
    except Exception as e: print('COVER_FAIL', p, e); continue
  im = Image.open(f).convert('RGB'); im.thumbnail((480, 480)); ims.append((os.path.basename(p).replace('-Cover.jpg', ''), im))
cols = 5
for k in range(0, len(ims), 20):
  part = ims[k:k + 20]; w = max(i.size[0] for _, i in part); h = max(i.size[1] for _, i in part)
  s = Image.new('RGB', (cols * w, ((len(part) + cols - 1) // cols) * (h + 20)), (30, 30, 30)); d = ImageDraw.Draw(s)
  for j, (n, i) in enumerate(part):
    x, y = (j % cols) * w, (j // cols) * (h + 20); s.paste(i, (x, y + 20)); d.text((x + 4, y + 4), n, fill=(255, 255, 255))
  s.save(os.path.join(O, 'sheet_%d.jpg' % (k // 20)), quality=85)
for f in os.listdir(O):
  if f.endswith('-Cover.jpg'): os.remove(os.path.join(O, f))
print('COVERS', len(ims))
