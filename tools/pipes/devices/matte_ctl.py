# Real-photo control for a devices item with no same-kind scan (18 Dec, frame drum: the only scan control was a wooden
# axe). Same method as qa/matte_control.py, for precheck's 3 views: rembg-cut a real ref photo and paste it over our
# item's bbox in each of OUR room views, then score item + these views together (photo_only.sh with a subjects file whose
# renders = ctl views + our views). Pick refs whose cutout keeps the whole object (rembg can hollow a ring-shaped drum).
#   /tmp/clipenv/bin/python matte_ctl.py REF.jpg SHOTS_DIR ID OUT_PREFIX    -> OUT_PREFIX_room.v1..v3.png
import sys, numpy as np
from PIL import Image
from rembg import remove, new_session
S = new_session('u2net'); ref_p, shots, iid, outp = sys.argv[1:5]
ref = Image.open(ref_p).convert('RGB'); ref.thumbnail((1400, 1400)); ca = remove(ref, session=S)
al = np.asarray(ca)[:, :, 3]; yy, xx = np.where(al > 128); cut = ca.crop((xx.min(), yy.min(), xx.max() + 1, yy.max() + 1))
for v in (1, 2, 3):
  bg = Image.open('%s/%s_room.v%d.png' % (shots, iid, v)).convert('RGB')
  m = np.asarray(remove(bg, session=S))[:, :, 3] > 128; ys, xs = np.where(m); bx0, bx1, by1 = xs.min(), xs.max(), ys.max()
  W = bx1 - bx0 + 1; H = int(cut.size[1] * W / cut.size[0]); c2 = cut.resize((W, H), Image.LANCZOS)
  out = bg.copy(); out.paste(c2, (int(bx0), int(by1 - H + 1)), c2); out.save('%s_room.v%d.png' % (outp, v)); print('MATTE_CTL', v, W, H)
