"""hand_mesh.npz -> hand.bin for the game: python3 pack.py out/hand_mesh.npz game/public/foot/hand.bin
Layout: uint32 length of the header, header (json), then the parts, each at a multiple of 4. Joints: 0 forearm, 1 hand, then thumb, index, middle, ring, pinky x 01 02 03."""
import numpy as np, json, sys
d = np.load(sys.argv[1]); names = [str(n) for n in d['names']]; P, N, UV, T, W, nail, at = (d[k] for k in ('P', 'N', 'UV', 'T', 'W', 'nail', 'at'))
F = ['Thumb', 'Index', 'Middle', 'Ring', 'Pinky']; to = {'ForeArm': 0, 'Hand': 1}
for i, f in enumerate(F):
    c = ['1', '2', '3', 'End'] if f == 'Thumb' else ['2', '3', '4', 'End']
    if f != 'Thumb': to[f + '1'] = 1
    for j, k in enumerate(c): to[f + k] = 2 + i * 3 + min(j, 2)
rim = np.zeros(len(P)); g = np.arange(11 * 13).reshape(11, 13); e = np.zeros((11, 13)); e[0] = 1; e[:, 0] = e[:, -1] = 1; s0 = int((nail == 0).sum())
for f in range(5): rim[s0 + f * 143:s0 + f * 143 + 143] = e.reshape(-1)   # the edge that lies in the fold does not shine
w = np.zeros((len(P), 17))
for i, n in enumerate(names): w[:, to[n]] += W[:, i]
o = np.argsort(-w, 1)[:, :4]; q = np.take_along_axis(w, o, 1); q /= q.sum(1, keepdims=True); q8 = np.floor(q * 255).astype(int); q8[:, 0] += 255 - q8.sum(1); o[q8 == 0] = 0
# strips of skin that lie side by side in the list are faster to draw: sort the points by first use
seen = np.full(len(P), -1); nxt = 0
for i in T.reshape(-1):
    if seen[i] < 0: seen[i] = nxt; nxt += 1
keep = seen >= 0; order = np.argsort(np.where(keep, seen, 1 << 30))[:nxt]; T = seen[T]
lo, hi = P.min(0), P.max(0); joints = {'hand': at[names.index('Hand')].tolist()}
for f in F: joints[f.lower()] = [at[names.index(f + k)].round(6).tolist() for k in (['1', '2', '3', 'End'] if f == 'Thumb' else ['2', '3', '4', 'End'])]
parts = {'p': np.concatenate([((P - lo) / (hi - lo) * 65535).round(), np.zeros((len(P), 1))], 1)[order].astype('<u2'), 'n': np.concatenate([N * 127, np.zeros((len(P), 1))], 1)[order].round().astype('i1'), 'u': (np.clip(np.stack([UV[:, 0], 1 - UV[:, 1]], 1), 0, 1) * 65535).round()[order].astype('<u2'), 'j': o[order].astype('u1'), 'w': q8[order].astype('u1'), 'k': np.stack([nail, rim, nail * 0, nail * 0], 1)[order].astype('u1'), 'i': T.reshape(-1).astype('<u2')}
head = {'lo': lo.tolist(), 'hi': hi.tolist(), 'n': int(nxt), 'tri': len(T), 'joints': joints, 'parts': {}}; body = b''
for k, a in parts.items(): body += b'\0' * (-len(body) % 4); head['parts'][k] = [len(body), a.size]; body += a.tobytes()
h = json.dumps(head).encode(); h += b' ' * (-len(h) % 4); open(sys.argv[2], 'wb').write(len(h).to_bytes(4, 'little') + h + body); print(nxt, 'points', len(T), 'triangles', len(h) + len(body) + 4, 'bytes')
