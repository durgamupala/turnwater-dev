# Keep only the fine detail of a GPU repaint (stitches, lacing, cut edges, creases) and drop its blotchy colour:
# ratio = GEN / BASE_USED on cloth texels; detail = ratio / blur(ratio, DO_SIGMA px), clipped; OUT = NEW_BASE x detail.
#   python3 detail_only.py GEN.jpg BASE_USED.jpg NEW_BASE.jpg CLSMAP OUT.jpg   env DO_SIGMA 40, DO_CLIP "0.6,1.4", DO_AMT 1
import sys, os, numpy as np, cv2
G, B0, B1, M, O = sys.argv[1:6]; E = lambda k, d: os.environ.get(k, d)
g = cv2.imread(G).astype(np.float32); b0 = cv2.imread(B0).astype(np.float32); b1 = cv2.imread(B1).astype(np.float32)
cm = cv2.imread(M, 0); cl = np.isin(cm, [4, 5, 6]).astype(np.float32)
r = (g + 6) / (b0 + 6); r = np.where(cl[..., None] > 0, r, 1).astype(np.float32)
s = float(E('DO_SIGMA', '40')); w = cv2.GaussianBlur(cl, (0, 0), s)[..., None]
lo = cv2.GaussianBlur(r * cl[..., None], (0, 0), s) / np.maximum(w, 1e-4)
d = np.clip(r / np.maximum(lo, 1e-3), *map(float, E('DO_CLIP', '0.6,1.4').split(',')))
d = d.mean(-1, keepdims=True) * 0.6 + d * 0.4   # detail mostly as light/dark, little hue swing
d = 1 + float(E('DO_AMT', '1')) * (d - 1)
out = np.where(cl[..., None] > 0, np.clip(b1 * d, 0, 255), b1)
cv2.imwrite(O, out.astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 94]); print('DETAIL_ONLY', O)
