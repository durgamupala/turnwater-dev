import sys, glob, os, numpy as np
from PIL import Image
a, b = sys.argv[1:3]
for f in sorted(glob.glob(a + '/*.png')):
    x, y = [np.asarray(Image.open(d + '/' + os.path.basename(f)).convert('RGB')).astype(int) for d in (a, b)]; d = np.abs(x - y).max(2); print(os.path.basename(f), 'mean %.2f' % d.mean(), 'points over 24: %.2f %%' % (100 * (d > 24).mean()))
