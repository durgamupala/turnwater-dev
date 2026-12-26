"""how fast a boot moves over the ground while it is down, by what he does: slide.cjs first"""
import json, numpy as np
LOW = .055   # the rest height of a boot's points, since the men stand on the stones (stand.py), and 3 cm
R = json.load(open('/tmp/slide.json')); S = {}; ev = []
for id, L in R.items():
    for r, s in zip(L, L[1:]):
        dt = s[0] - r[0]
        if dt < .02: continue
        da = abs((s[4] - r[4] + np.pi) % (2 * np.pi) - np.pi) / dt; run = min(r[1], s[1]) > .6
        for f in (0, 2):
            j = f if s[6 + f][1] < s[7 + f][1] else f + 1
            if s[6 + j][1] < LOW and r[6 + j][1] < LOW:
                v = np.hypot(s[6 + j][0] - r[6 + j][0], s[6 + j][2] - r[6 + j][2]) / dt; k = 'falling' if s[5] == 'dead' else ('run' if run else 'stand') + (' turning' if da > 1 else ''); S.setdefault(k, []).append(v); ev.append((round(float(v), 1), k, id, s[0], s[1], round(float(da), 1), s[5]))
for k, a in sorted(S.items()): print(k, len(a), np.percentile(a, [50, 75, 90, 99]).round(2), max(a).round(1))
ev.sort(reverse=True); print(*ev[:12], sep='\n')
