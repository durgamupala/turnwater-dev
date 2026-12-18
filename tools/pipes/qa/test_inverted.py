#!/usr/bin/env python3
"""Planted faults for qa/inverted.py: an outward cube passes, a wound-inward cube fails, an inward cube under a mirrored
node (det < 0) passes (drawn outward), an open plane is not judged."""
import json, struct, sys, os, tempfile, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import inverted

def cube():
  P = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)], np.float32)
  q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]   # outward (CCW from outside)
  T = np.array([t for a, b, c, d in q for t in ((a, b, c), (a, c, d))], np.uint32); return P, T

def glb(path, P, T, node=None):
  b = P.tobytes() + T.tobytes()
  J = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [dict(node or {}, mesh=0)],
       'meshes': [{'name': 'm', 'primitives': [{'attributes': {'POSITION': 0}, 'indices': 1}]}],
       'buffers': [{'byteLength': len(b)}],
       'bufferViews': [{'buffer': 0, 'byteOffset': 0, 'byteLength': P.nbytes}, {'buffer': 0, 'byteOffset': P.nbytes, 'byteLength': T.nbytes}],
       'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': len(P), 'type': 'VEC3', 'min': P.min(0).tolist(), 'max': P.max(0).tolist()},
                     {'bufferView': 1, 'componentType': 5125, 'count': T.size, 'type': 'SCALAR'}]}
  js = json.dumps(J).encode(); js += b' ' * (-len(js) % 4); b += b'\0' * (-len(b) % 4)
  open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(b)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(b), 0x004E4942) + b)

d = tempfile.mkdtemp(); P, T = cube(); ok = True
cases = [('out', P, T, None, 0), ('in', P, T[:, ::-1].copy(), None, 1), ('mirror_in', P, T[:, ::-1].copy(), {'scale': [-1, 1, 1]}, 0),
         ('open', P, T[2:].copy(), None, 0)]
for n, p, t, nd, want in cases:
  f = os.path.join(d, n + '.glb'); glb(f, p, t, nd); got = len(inverted.find(f))
  print('%-10s want %d got %d %s' % (n, want, got, 'ok' if got == want else 'WRONG')); ok &= got == want
print('test_inverted', 'PASS' if ok else 'FAIL'); sys.exit(0 if ok else 1)
