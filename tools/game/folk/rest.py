"""rest.py WORK NAME : the dumped parts as they stand at rest, merged weights by joint name -> WORK/NAME_rest.json (for simplify.mjs)"""
import json, sys, numpy as np
from who import WHO
W, n = sys.argv[1:3]; d = json.load(open(f'{W}/{n}.json')); out = []; jw = [np.array(m).reshape(4, 4).T for m in d['jw']]
for i, (kind, tris, slot, _) in WHO[n]['parts'].items():
    q = d['parts'][i]; P = np.array(q['P']).reshape(-1, 3); N = np.array(q['N']).reshape(-1, 3) if q['N'] else np.zeros_like(P); bm = np.array(q['bm']).reshape(4, 4).T; P1 = np.c_[P, np.ones(len(P))] @ bm.T
    J = np.array(q['J']).reshape(-1, 4).astype(int); w = np.array(q['W']).reshape(-1, 4); w = w / np.maximum(w.sum(1, keepdims=True), 1e-9); K = np.array([jw[b] @ np.array(o).reshape(4, 4).T for b, o in zip(q['B'], q['own'])])
    M = np.einsum('vk,vkij->vij', w, K[J]); X = np.einsum('vij,vj->vi', M, P1)[:, :3]; Y = np.einsum('vij,vj->vi', M[:, :3, :3], N @ bm[:3, :3].T); Y /= np.maximum(np.linalg.norm(Y, axis=1, keepdims=True), 1e-9)
    print(n, i, q['name'], kind, X.min(0).round(2), X.max(0).round(2)); out.append(dict(part=i, kind=kind, tris=tris, slot=slot, P=X.ravel().tolist(), N=Y.ravel().tolist(), UV=q['UV'], J=np.array(q['B'])[J].ravel().tolist(), W=w.ravel().tolist(), I=q['I'], n=q['name']))
json.dump(out, open(f'{W}/{n}_rest.json', 'w'))
