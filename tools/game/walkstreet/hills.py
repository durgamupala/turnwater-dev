"""The real hills behind the town: hills.py PANORAMA.hdr OUT.png, from a photograph all round (autumn_hill_view, 16k, Poly Haven, CC0).
Keeps the hundred degrees with the high ridge and the meadows before it, from 15 degrees above to 6 below the horizon, and cuts the sky away. 4096 x 1024, row 0 = top.
Then: toktx --t2 --genmipmap --encode uastc --uastc_quality 1 --uastc_rdo_l 1.5 --zcmp 18 --assign_oetf srgb game/public/foot/hills/hills.ktx2 OUT.png"""
import sys, cv2, numpy as np
FROM, SPAN = .800, .29  # which part of the round, in turns; grass.ts (view) has the same numbers
im = cv2.imread(sys.argv[1], cv2.IMREAD_UNCHANGED); H, W = im.shape[:2]; pd = W / 360; x = (np.arange(int(SPAN * W)) + int(FROM * W)) % W; c = im[int(H / 2 - 15 * pd):int(H / 2 + 6 * pd)][:, x].copy(); del im
hz = int(15 * pd); land = np.median(c[hz - int(3 * pd):hz + int(3 * pd)].mean(2)); c = c / land * .125; c = np.clip(np.clip(c * (1 + c / 6) / (1 + c), 0, 1) ** (1 / 2.2) * 255, 0, 255).astype('u1')
l = cv2.cvtColor(c, cv2.COLOR_BGR2GRAY).astype('f4'); b = c.astype('f4'); blue = b[..., 0] - b[..., 2]; ref = cv2.GaussianBlur(np.median(l[:80], 0)[None], (0, 0), 80)[0]; print('sky', ref.min(), ref.max(), 'land', np.median(l[hz:]))
sky = (l > ref * .72) & (blue > -14); sky[hz + int(.6 * pd):] = 0
n, lab = cv2.connectedComponents(sky.astype('u1')); m = ~np.isin(lab, np.unique(lab[0][lab[0] > 0])); n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype('u1')); m = lab == 1 + np.argmax(st[1:, 4])
m = np.maximum.accumulate(m, 0).astype('u1')  # no holes under the ridge
a = cv2.GaussianBlur(m.astype('f4'), (0, 0), 1.1); a = np.clip((a - .4) / .55, 0, 1)
row = np.arange(len(m))[:, None]; first = np.argmax(m, 0)[None]; gap = (l > ref * .55) & (row > first) & (row < first + 60) & (blue > -5); gap = cv2.dilate(gap.astype('u1'), np.ones((5, 5), 'u1'))  # sky seen between the stems along the ridge
solid = cv2.erode(m, np.ones((7, 7), 'u1')) * (1 - gap); w = solid.astype('f4'); near, k = cv2.GaussianBlur(b * w[..., None], (0, 0), 7), cv2.GaussianBlur(w, (0, 0), 7)  # behind the edge the colour of the wood itself, or the old sky shines round every tree
f = np.where(solid[..., None] > 0, b, near / np.maximum(k, 1e-4)[..., None])
hsv = cv2.cvtColor(np.clip(f, 0, 255).astype('u1'), cv2.COLOR_BGR2HSV).astype('f4'); red = np.clip((14 - np.minimum(hsv[..., 0], 180 - hsv[..., 0])) / 8, 0, 1); hsv[..., 1] *= .95 - .45 * red; f = cv2.cvtColor(np.clip(hsv, 0, 255).astype('u1'), cv2.COLOR_HSV2BGR)
g = f.max(2, keepdims=True).astype('f4'); f = f * np.minimum(1, (118 + np.maximum(g - 118, 0) * .3) / np.maximum(g, 1))  # white houses in the sun: a little further off
f = cv2.resize(np.dstack([f.astype('u1'), (a * 255).astype('u1')]), (4096, 1024), interpolation=cv2.INTER_AREA); cv2.imwrite(sys.argv[2], f)
