import sys, json, os, time
sys.path.insert(0, '/tmp/twc/tools/pipes/qa')
import numpy as np; from PIL import Image
import photo_ref as pr
from rembg import remove, new_session
S = new_session('u2net')
s = json.load(open('hb.json'))[0]; s['n'] = 48
pr._deadline[0] = time.time() + 60
g = pr.gather(s)
want = sys.argv[2:]; base = sys.argv[1]
bg = Image.open(base).convert('RGB'); m = np.asarray(remove(bg, session=S))[:, :, 3] > 128
ys, xs = np.where(m); bx0, bx1, by1 = xs.min(), xs.max(), ys.max()
import cv2
md = cv2.dilate(m.astype('uint8')*255, np.ones((15,15),np.uint8))
bg = Image.fromarray(cv2.inpaint(np.asarray(bg), md, 9, cv2.INPAINT_TELEA)); bg.save('mat/_empty.png')
os.makedirs('mat', exist_ok=True)
for im, t in zip(g['ims'], g['used']):
  if not any(w in t for w in want): continue
  ref = im.convert('RGB'); ref.thumbnail((1400, 1400)); ca = remove(ref, session=S)
  al = np.asarray(ca)[:, :, 3]; yy, xx = np.where(al > 128)
  cut = ca.crop((xx.min(), yy.min(), xx.max() + 1, yy.max() + 1)); W = bx1 - bx0 + 1; H = int(cut.size[1] * W / cut.size[0])
  cut = cut.resize((W, H), Image.LANCZOS); out = bg.copy(); out.paste(cut, (int(bx0), int(by1 - H + 1)), cut)
  out.save('mat/%s.png' % t.split()[-1]); print('ok', t)
