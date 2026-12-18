import sys; sys.path.insert(0, '/tmp/twc/tools/pipes/qa')
import numpy as np; from PIL import Image; import photo_ref as pr
T = ['a photo of a modern hatchback car','a photo of a sedan car','a photo of a minivan','a photo of a station wagon','a photo of a sports car','a photo of a concept car','a 3D render of a car','a toy model car','a photo of a car with a long bonnet','a photo of a compact car with a short bonnet','a photo of a car with small wheels','a photo of a car with big wheels','a photo of a plain car with no details','a photo of a car parked on a street']
E = pr.temb(T)
for f in sys.argv[1:]:
  e = pr.emb([Image.open(f).convert('RGB')])[0]; s = E @ e; p = np.exp(100*s)/np.exp(100*s).sum()
  print(f); [print('  %.3f %.2f %s' % (a, b, t)) for a, b, t in sorted(zip(s, p, T), reverse=True)]
