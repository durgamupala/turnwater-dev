# keep rotations for every bone + pelvis translation; drop scale and other translations (bone lengths come from each body)
import json, struct, sys
src, dst = sys.argv[1:3]
b = open(src, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20 + n]); rest = b[20 + n:]
nodes = g['nodes']
for a in g['animations']:
  keep = [c for c in a['channels'] if c['target']['path'] == 'rotation' or (c['target']['path'] == 'translation' and nodes[c['target']['node']]['name'] == 'pelvis')]
  used = sorted({c['sampler'] for c in keep}); remap = {o: i for i, o in enumerate(used)}
  a['samplers'] = [a['samplers'][i] for i in used]
  for c in keep: c['sampler'] = remap[c['sampler']]
  a['channels'] = keep
j = json.dumps(g, separators=(',', ':')).encode(); j += b' ' * ((4 - len(j) % 4) % 4)
out = b[:8] + struct.pack('<I', 0) + struct.pack('<I', len(j)) + b'JSON' + j + rest
out = out[:8] + struct.pack('<I', len(out)) + out[12:]
open(dst, 'wb').write(out)
