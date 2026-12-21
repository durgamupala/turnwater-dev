# class map raster: N from env, kept classes (skin, hair) drawn LAST so tiny face triangles win over neighbouring cloth islands
import numpy as np, sys, os
from PIL import Image, ImageDraw
d = np.load(sys.argv[1]); N = int(os.environ.get('RAST_N', '4096')); im = Image.new('L', (N, N), 0); dr = ImageDraw.Draw(im)
order = np.argsort(np.isin(d['cls'], [1, 2]), kind='stable')
uv = d['uv'].astype(np.float64); P = np.stack([uv[..., 0] * N, (1 - uv[..., 1]) * N], -1).tolist(); cl = (d['cls'].astype(int) + 1).tolist()
for i in order.tolist():   # plain lists: numpy scalars made PIL take >10 min on 90k faces
  dr.polygon([tuple(p) for p in P[i]], fill=cl[i])
im.save(sys.argv[2]); print('RAST2', sys.argv[2], N)
