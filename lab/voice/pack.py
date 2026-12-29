"""the taught ear -> one file of bytes for the phone, in the order ear.c reads it"""
import sys, numpy as np, torch
S = torch.load(sys.argv[1], map_location='cpu'); o = bytearray()
def mat(w, b):
    w = w.float().numpy(); s = np.abs(w).max(1) / 127 + 1e-12; q = np.round(w / s[:, None]).astype(np.int8); n = (-q.shape[1]) % 16
    o.extend(s.astype('<f4').tobytes()); o.extend(b.float().numpy().astype('<f4').tobytes()) if b is not None else 0; o.extend(np.pad(q, ((0, 0), (0, n))).tobytes())
vec = lambda v: o.extend(v.float().numpy().astype('<f4').tobytes())
lin = lambda k: mat(S[k + '.weight'], S.get(k + '.bias')); nrm = lambda k: (vec(S[k + '.weight']), vec(S[k + '.bias']))
for c in ('c1', 'c2'): w = S[c + '.weight']; mat(w.reshape(w.shape[0], -1), S[c + '.bias'])
vec(S['lang.weight']); i = 0
while f'layers.{i}.q.weight' in S:
    p = f'layers.{i}.'; nrm(p + 'n1'); [lin(p + x) for x in 'qkvo']; nrm(p + 'n2'); lin(p + 'a'); lin(p + 'b'); i += 1
nrm('ln'); lin('out'); lin('lid'); open(sys.argv[2], 'wb').write(o); np.load('mel.npz')['mel_80'].astype('<f4').tofile('web/bank.bin'); print(len(o), 'bytes,', i, 'layers')
