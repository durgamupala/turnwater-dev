"""python3 fronts.py street.json : from what edges.cjs found standing out of the house fronts (steps, sills, shop windows, pipes) -> game/src/inch/things/fronts.ts. Run with `fronts` empty."""
import json, sys, os
C = .05; D = json.load(open(sys.argv[1]))['street']['cells']; out = []
BACK = {1: [(-7, 0, 0), (0, 7.85, .16), (7.95, 20.05, .7), (22.5, 31.2, 0), (31.2, 38.8, .16), (38.8, 48, .05), (48, 56.2, .22), (56.2, 65, 0), (65, 73.7, .16)], -1: [(-7, 1, 0), (1, 9.3, .16), (9.3, 16.3, 0), (16.3, 27.05, 0), (31.15, 38.6, 0), (38.6, 45.6, .16), (45.6, 53.2, .05), (53.2, 60.45, .22), (64.35, 73.7, 0)]}
for side in (1, -1):
    col = {}
    for x, z, y0, y1, w in D:
        if w.split('_')[0] not in ('near', 'deep', 'home', 'far', 'far2', 'bram', 'house'): continue
        zz = z if side > 0 else -(z + C)
        if not 5.4 < zz < 7.6 or z * side < 0: continue
        c = col.setdefault(round(x / C), [zz, y0, y1]); c[0] = min(c[0], zz); c[1] = min(c[1], y0); c[2] = max(c[2], y1)
    run = None
    def end():
        if run: out.append((side, run[0] * C, (run[1] + 1) * C, run[2], run[3], run[4]))
    for k in sorted(col):
        zz, y0, y1 = col[k]
        if run and k - run[1] <= 2 and max(run[5], zz) - min(run[2], zz) < .085 and max(run[3], y0) - min(run[6], y0) < 9: run[1] = k; run[2] = min(run[2], zz); run[5] = max(run[5], zz); run[3] = min(run[3], y0); run[4] = max(run[4], y1); continue
        end(); run = [k, k, zz, y0, y1, zz, y0]
    end()
L = []
for i, (s, x0, x1, zz, y0, y1) in enumerate(out):
    m = (x0 + x1) / 2; b = next((6.7 + q for a, e, q in BACK[s] if a <= m <= e), 6.7); y0 = 0 if y0 < .55 else round(y0 - .03, 2); z0, z1 = (zz, b) if s > 0 else (-b, -zz)
    if b - zz < .02: continue
    L.append(f"['{'n' if s > 0 else 's'}{i}', {x0:.2f}, {x1:.2f}, {z0:.2f}, {z1:.2f}, {y0}, {min(3, y1 + .05) if y1 < 1.95 else 3:.2f}]")
o = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../game/src/inch/things/fronts.ts')
open(o, 'w').write("import { wall, type Thing } from './list';\n/* What stands out from the house fronts: steps, shop windows, sills, boxes, pipes. Measured from the drawn street by lab/inch_street (edges.cjs, then fronts.py), not written by hand */\nconst F: [string, number, number, number, number, number, number][] = [\n  " + ',\n  '.join(', '.join(L[i:i + 4]) for i in range(0, len(L), 4)) + "\n];\nexport const fronts: Thing[] = F.map(([id, ...b]) => wall('front_' + id, ...b, { kind: 'wall', note: 'part of the house behind it' }));\n"); print(len(L), 'boxes')
