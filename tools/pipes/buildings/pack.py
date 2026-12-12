#!/usr/bin/env python3
"""Pack a built building glb for the game WITHOUT losing its door/use nodes (12 Dec).

The old public/models/gen longhouse/hide_tent came through the props path (lod.py joins every mesh into one per LOD), so
the door was merged into the walls and could not open in game. Buildings keep their node tree: textures resized + webp,
meshes meshopt, nothing joined or flattened. Then every node that carried extras (door hinge, use points, slots) must
come out with the same name, extras and parent, and every door node must still own its leaf mesh. Exit 1 otherwise.

  python3 pack.py in.glb out.glb [--tex 1024]     GT env = gltf-transform command (default: npx gltf-transform)
"""
import json, os, shlex, struct, subprocess, sys, tempfile

def load(p):
  b = open(p, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; return json.loads(b[20:20 + n])

def tree(J):
  ns = J.get('nodes', []); par = {}
  for i, n in enumerate(ns):
    for c in n.get('children', []): par[c] = i
  def name(i): return ns[i].get('name') if i is not None else None
  def has_mesh(i): return 'mesh' in ns[i] or any(has_mesh(c) for c in ns[i].get('children', []))
  out = {}
  for i, n in enumerate(ns):
    if n.get('extras'): out[n.get('name')] = {'extras': n['extras'], 'parent': name(par.get(i)), 'leaf': has_mesh(i)}
  return out

def check(src, dst):
  a, b = tree(load(src)), tree(load(dst)); bad = []
  for k, v in a.items():
    w = b.get(k)
    if w is None: bad.append('%s: node lost' % k); continue
    if w['extras'] != v['extras']: bad.append('%s: extras changed' % k)
    if w['parent'] != v['parent']: bad.append('%s: parent %s -> %s' % (k, v['parent'], w['parent']))
    if v['leaf'] and not w['leaf']: bad.append('%s: lost its leaf mesh' % k)
  doors = [k for k, v in b.items() if '"use": "door"' in json.dumps(v['extras']).replace('\\"', '"') and v['leaf']]
  return bad, len(a), doors

def main():
  a = sys.argv[1:]; tex = 1024
  if '--tex' in a: i = a.index('--tex'); tex = int(a[i + 1]); del a[i:i + 2]
  src, dst = a[0], a[1]; GT = shlex.split(os.environ.get('GT', 'npx --yes @gltf-transform/cli@4.2.1'))
  with tempfile.TemporaryDirectory() as d:
    r, w = os.path.join(d, 'r.glb'), os.path.join(d, 'w.glb')
    for cmd in (['resize', src, r, '--width', str(tex), '--height', str(tex)], ['webp', r, w, '--quality', '82'], ['meshopt', w, dst, '--level', 'high']):
      subprocess.run(GT + cmd, check=True, stdout=subprocess.DEVNULL)
  bad, n, doors = check(src, dst); had = check(src, src)[2]   # open things (stalls, stones) have no door: only a door that was there must survive
  v = {'verdict': 'PASS' if not bad and len(doors) >= len(had) else 'FAIL', 'nodes_with_extras': n, 'doors_with_leaf': doors, 'problems': bad,
       'mb_in': round(os.path.getsize(src) / 1e6, 2), 'mb_out': round(os.path.getsize(dst) / 1e6, 2)}
  print('PACK', v['verdict'], json.dumps(v)); sys.exit(0 if v['verdict'] == 'PASS' else 1)

if __name__ == '__main__': main()
