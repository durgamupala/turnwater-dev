# Name every unnamed glTF node after its parent (+ '_mesh'). gltf-transform meshopt/quantize moves a mesh onto a new
# unnamed child node; animation channels (shape-key 'weights') then target that child, and three.js binds unnamed
# nodes by uuid, so a cloned model silently drops the animation (game thread 19 Dec, birch fall crush).
#   python3 name_nodes.py IN.glb [OUT.glb]   (in place when OUT is left out)
import json, struct, sys
src = sys.argv[1]; dst = sys.argv[2] if len(sys.argv) > 2 else src
d = open(src, 'rb').read(); nj = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + nj]); rest = d[20 + nj:]
nodes = J.get('nodes', []); parent = {c: i for i, n in enumerate(nodes) for c in n.get('children', [])}
fixed = 0
for i, n in enumerate(nodes):
  if n.get('name'): continue
  p = parent.get(i); base = nodes[p].get('name') if p is not None else None
  n['name'] = (base or J['meshes'][n['mesh']].get('name', 'node%d' % i) if 'mesh' in n else 'node%d' % i) + ('_mesh' if 'mesh' in n else '')
  fixed += 1
js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
open(dst, 'wb').write(d[:8] + struct.pack('<I', 12 + 8 + len(js) + len(rest)) + struct.pack('<I', len(js)) + b'JSON' + js + rest)
print('NAMED', fixed, 'nodes', dst)
