"""python3 armpit.py hero.json poses.json new.json
Under his arms the coat folded through itself and showed its inside when he aimed: from one point of the cloth to the next the bones that move it changed too fast, and the cloth itself
was creased there. Here both are evened out round the armpit, less and less towards the sleeve and the back. It prints how much cloth is turned inside out (square cm) in each pose, before and after.
poses.json: the bones as they stand in the game, written by lab/footwalk/coatposes.js. Not to be run a second time on a mended file."""
import json, sys, numpy as np, scipy.sparse as S
H = json.load(open(sys.argv[1])); D = json.load(open(sys.argv[2])); c = H['hero_coat2:0']; assert c['bones'] == D['bones']; nb = len(c['bones']); B = np.array(D['bind']).reshape(4, 4).T
p = np.array(c['p']).reshape(-1, 3); j = np.array(c['j']).reshape(-1, 4); w4 = np.array(c['w']).reshape(-1, 4); k, first, back = np.unique(np.round(p, 5), axis=0, return_index=True, return_inverse=True); back = back.ravel(); n = len(k)
W = np.zeros((n, nb)); [np.add.at(W, (np.arange(n), j[first][:, q]), w4[first][:, q]) for q in range(4)]; F = back[np.array(c['i']).reshape(-1, 3)]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
M = np.array([np.array(m).reshape(-1, 4, 4).transpose(0, 2, 1) @ B for m in D['out'].values()]); J = [np.linalg.inv(np.array(c['ib']).reshape(-1, 16)[c['bones'].index('upperarm_' + e)].reshape(4, 4).T)[:3, 3] for e in 'lr']
E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); G = S.coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (n, n)).tocsr(); G = ((G + G.T) > 0).astype(float); mean = S.diags(1 / np.maximum(np.asarray(G.sum(1)).ravel(), 1)) @ G
nor = lambda X, f: np.cross(X[f[:, 1]] - X[f[:, 0]], X[f[:, 2]] - X[f[:, 0]])
def four(W): o = np.argsort(-W, axis=1)[:, 4:]; W = W.copy(); np.put_along_axis(W, o, 0, 1); return W / W.sum(1)[:, None]
def bad(P, W, f):
  r = []; n0 = nor(P, f)
  for m in M: R = np.einsum('vb,bij->vij', W, m); x = np.einsum('vij,vj->vi', R, np.c_[P, np.ones(n)])[:, :3]; a = nor(x, f); e = np.einsum('nij,nj->ni', R[f[:, 0], :3, :3], n0); r.append(round(float(np.linalg.norm(a, axis=1)[(a * e).sum(1) < 0].sum() / 2 * 1e4)))
  return r
RAD, SHARES, CLOTH = 0.26, 400, 160; d = np.min([np.linalg.norm(k - (J[s] + [0.05 - 0.1 * s, -0.15, 0]), axis=1) for s in (0, 1)], 0); ease = np.clip((RAD - d) / (RAD / 2), 0, 1)[:, None]; w, P = W.copy(), k.copy()
for _ in range(SHARES): w = w + (mean @ w - w) * ease
for _ in range(CLOTH): P = P + (mean @ P - P) * ease * 0.7
w = np.where(ease > 0, four(w), W)
for s, e in enumerate('lr'): f = F[np.linalg.norm(k[F].mean(1) - J[s], axis=1) < 0.3]; print(e, 'inside out before', bad(k, W, f), 'after', bad(P, w, f))
N = np.zeros_like(P); [np.add.at(N, F[:, q], nor(P, F)) for q in range(3)]; N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12; id = np.where(ease[back, 0] > 0)[0]; v = back[id]; Nv = N[v]; old = np.array(c['n']).reshape(-1, 3)[id]
if (Nv * old).sum() < 0: Nv = -Nv
o = np.argsort(-w, axis=1)[:, :4]; ww = np.take_along_axis(w, o, 1); ww /= ww.sum(1)[:, None]
json.dump({'hero_coat2:0': {'id': id.tolist(), 'p': P[v].ravel().tolist(), 'n': Nv.ravel().tolist(), 'j': o[v].ravel().tolist(), 'w': ww[v].ravel().tolist()}}, open(sys.argv[3], 'w')); print(len(id), 'points')
