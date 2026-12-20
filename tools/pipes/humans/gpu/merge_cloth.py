# Put the hide clothes from a reclothe/bake texture onto another texture with the same scan UVs (e.g. the face thread's
# newer face/eye texture): cloth texels (class map 4,5,6 + 8 armskin, grown MC_GROW px) come from CLOTH, everything else from BASE.
#   python3 merge_cloth.py BASE CLOTH CLSMAP OUT
import sys, os, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
B, C, M, O = sys.argv[1:5]
b = np.array(Image.open(B).convert('RGB')); c = np.array(Image.open(C).convert('RGB').resize(b.shape[1::-1], Image.BILINEAR))
m = np.isin(np.array(Image.open(M).resize(b.shape[1::-1], Image.NEAREST)), [int(x) for x in os.environ.get('MC_CLS', '4,5,6,8').split(',')])   # top, bottom, shoe, armskin
for _ in range(int(os.environ.get('MC_GROW', '6'))):
  g = m.copy(); g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]; m = g
b[m] = c[m]
(Image.fromarray(b).save(O, quality=94) if O.endswith('.jpg') else Image.fromarray(b).save(O))
print('MERGED', O, int(m.sum()))
