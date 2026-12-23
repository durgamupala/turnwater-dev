# a quick look at a market.py render: filmic like the game, no haze.  python market_look.py /tmp/mk/m out.jpg
import sys, numpy as np; from PIL import Image
c = np.load(sys.argv[1] + '.npz')['c'] * float(sys.argv[3] if len(sys.argv) > 3 else .95); c = (c * (2.51 * c + .03)) / (c * (2.43 * c + .59) + .14); Image.fromarray((np.clip(c, 0, 1) ** (1 / 2.2) * 255).astype('u1')).save(sys.argv[2], quality=90)
