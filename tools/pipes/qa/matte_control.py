# Real-photo control when no scanned model exists (13 Dec, cars): cut real ref photos out with rembg (u2net) and paste
# them over our object in OUR exact shot (mask.png = rembg mask of our render, refs/NN.jpg = photo_ref refs).
# Score both with qa/precheck.sh: the control says what the shot allows; the gap left is the object itself.
# Hatchback: real cars -2.4..-3.2 vs ours -5.5. Needs: pip install rembg onnxruntime (in /tmp/clipenv).
import sys, numpy as np
from PIL import Image
from rembg import remove, new_session
S = new_session('u2net')
bg = Image.open('h.png').convert('RGB'); m = np.asarray(Image.open('mask.png')) > 128
ys, xs = np.where(m); bx0, bx1, by0, by1 = xs.min(), xs.max(), ys.min(), ys.max()
for k in sys.argv[1:]:
  ref = Image.open('refs/%s.jpg' % k).convert('RGB'); ref.thumbnail((1400, 1400))
  ca = remove(ref, session=S)   # RGBA cutout
  al = np.asarray(ca)[:, :, 3]; yy, xx = np.where(al > 128)
  if len(xx) == 0: print('empty', k); continue
  cut = ca.crop((xx.min(), yy.min(), xx.max() + 1, yy.max() + 1))
  W = bx1 - bx0 + 1; H = int(cut.size[1] * W / cut.size[0])
  cut = cut.resize((W, H), Image.LANCZOS)
  out = bg.copy(); out.paste(cut, (int(bx0), int(by1 - H + 1)), cut)
  out.save('ctl_%s.png' % k); print('ok', k, W, H)
