"""unwrap.py WORK NAME : one new sheet for all parts together (UV2), heads and hands with more room -> NAME_0.json again"""
import json, sys, numpy as np, xatlas
from who import FINE
W, n = sys.argv[1:3]; d = json.load(open(f'{W}/{n}_0.json')); a = xatlas.Atlas()
for q in d:
    P = np.array(q['P'], np.float32).reshape(-1, 3) * FINE[q['kind']]; a.add_mesh(np.ascontiguousarray(P, np.float32), np.array(q['I'], np.uint32).reshape(-1, 3), np.array(q['N'], np.float32).reshape(-1, 3))
c = xatlas.ChartOptions(); c.max_iterations = 2; c.max_cost = 3.0; p = xatlas.PackOptions(); p.resolution = 2048; p.padding = 5; p.bilinear = True; a.generate(c, p); S = max(a.width, a.height)
if a.atlas_count > 1: # make it fit one sheet
    k = 1.0
    for t in range(12):
        k *= .93; b = xatlas.Atlas()
        for q in d: b.add_mesh(np.ascontiguousarray(np.array(q['P'], np.float32).reshape(-1, 3) * FINE[q['kind']], np.float32), np.array(q['I'], np.uint32).reshape(-1, 3), np.array(q['N'], np.float32).reshape(-1, 3))
        p.texels_per_unit = a.texels_per_unit * k; b.generate(c, p)
        if b.atlas_count == 1: a = b; break
for i, q in enumerate(d):
    v, F, uv = a[i]; g = lambda k, m: np.array(q[k]).reshape(-1, m)[v].ravel().tolist() if q[k] else []
    q.update(P=g('P', 3), N=g('N', 3), UV=g('UV', 2), J=g('J', 4), W=g('W', 4), I=F.ravel().tolist(), UV2=(uv * [a.width / 2048, a.height / 2048]).ravel().tolist())
print(n, a.atlas_count, a.width, a.height, round(a.utilization, 2) if not hasattr(a.utilization, '__len__') else a.utilization, sum(len(q['P']) // 3 for q in d), 'points', sum(len(q['I']) // 3 for q in d), 'triangles'); json.dump(d, open(f'{W}/{n}_0.json', 'w'))
