"""Rolls dropped into the basket one after another: python rolls.py basket.glb game/src/foot/rolls.json
Each comes to rest on the basket's own inside and on the rolls below it; nothing hangs in the air, nothing cuts through. [along, up, across, yaw, lean, lean]"""
import sys, json, numpy as np, trimesh
s = trimesh.load(sys.argv[1]); m = [g for n, g in s.geometry.items() if 'basket_near' in n][0]; rng = np.random.default_rng(7); R, H = .047, .054; N = int(sys.argv[3]) if len(sys.argv) > 3 else 26
gx = np.arange(-.26, .261, .008); G = np.stack(np.meshgrid(gx, gx, indexing='ij'), 2); P = trimesh.sample.sample_surface(m, 400000, seed=1)[0]; floor = np.full((len(gx), len(gx)), np.nan); i = np.round((P[:, [0, 2]] + .26) / .008).astype(int).clip(0, len(gx) - 1); np.fmax.at(floor, (i[:, 0], i[:, 1]), P[:, 1]); mid = floor[len(gx) // 2, len(gx) // 2]; print('floor', round(mid, 4)); rim = np.nanmax(np.where(abs(G[..., 0]) < .05, floor, np.nan)); print('rim', round(rim, 3))
out = []; a = np.linspace(0, 2 * np.pi, 12, endpoint=False); ring = np.r_[[[0, 0]], *[np.c_[np.cos(a), np.sin(a)] * R * k for k in (.5, .8, 1)]]; under = np.r_[0, *[np.full(12, H * .5 * (1 - np.sqrt(max(0, 1 - (k * .97) ** 2))) * .8) for k in (.5, .8, 1)]]
def look(q): i = np.clip(np.round((q + .26) / .008).astype(int), 0, len(gx) - 1); return floor[i[..., 0], i[..., 1]]
LIM = [float(v) for v in sys.argv[4:6]] or [.24, .18]; C = rng.uniform([-LIM[0], -LIM[1]], LIM, (6000, 2)); base = look(C[:, None] + ring) ; base = np.where(np.isnan(base), 9, base); wall = base.max(1); rest = (base - under).max(1); ok = wall < mid + .045
C, rest = C[ok], rest[ok]
for k in range(N):
    y = rest.copy()
    for o in out: d = np.hypot(*(C - [o[0], o[2]]).T) / (2 * R * .97); y = np.maximum(y, np.where(d < 1, o[1] + H * .93 * np.sqrt(np.maximum(0, 1 - d ** 2)), -9))
    i = int(np.argmin(y + rng.uniform(0, .004, len(y)) + .02 * np.hypot(*C.T))); out.append([C[i, 0], y[i], C[i, 1], rng.uniform(0, 6.28), rng.uniform(-.12, .12), rng.uniform(-.12, .12)])
top = max(o[1] for o in out) + H; print('highest', round(top, 3)); json.dump([[round(float(v), 4) for v in o] for o in out], open(sys.argv[2], 'w'))
