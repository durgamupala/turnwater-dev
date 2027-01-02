"""looks at movements as they are in a file: clipsheet.py MOVES.bin OUT.png Butt,Stab [azimuths, from his front] : eight moments each"""
import sys, json, struct, numpy as np
F, OUT, K = sys.argv[1:4]; AZ = [float(a) for a in (sys.argv[4] if len(sys.argv) > 4 else '-.4,.6').split(',')]; sys.argv = [sys.argv[0], F]
import view
b = open(F, 'rb').read(); n = struct.unpack('<I', b[:4])[0]; h = json.loads(b[4:4 + n]); d = np.frombuffer(b[4 + n:], '<f2').astype(float).reshape(h['rows'], 25, 3, 4); S = 270; K = K.split(','); im = view.Image.new('RGB', (S * 8, S * len(K) * len(AZ)))
for i, k in enumerate(K):
    c = h['clips'][k]; W = d[c['at']:c['at'] + c['n']]
    for l, a in enumerate(AZ):
        for j in range(8): im.paste(view.draw(W[j * (c['n'] - 1) // 7], a, S, .05, (0, .95, .1), 2.1), (j * S, (i * len(AZ) + l) * S))
im.save(OUT)
