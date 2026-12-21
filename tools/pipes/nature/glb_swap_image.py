#!/usr/bin/env python3
# Replace the base-colour image of material 0 in a .glb with a new PNG/JPEG; everything else (mesh, skin, clips, extras)
# is copied as is. usage: glb_swap_image.py IN.glb NEW_IMAGE OUT.glb [jpeg_quality]
import json, struct, sys, io
from PIL import Image
src, new, dst = sys.argv[1:4]; q = int(sys.argv[4]) if len(sys.argv) > 4 else 0
d = open(src, 'rb').read(); nj = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + nj])
o = 20 + nj; nb = struct.unpack('<I', d[o:o + 4])[0]; B = d[o + 8:o + 8 + nb]
ti = J['materials'][int(__import__('os').environ.get('MAT', 0))]['pbrMetallicRoughness']['baseColorTexture']['index']; ii = J['textures'][ti]['source']
im = J['images'][ii]; bv = J['bufferViews'][im['bufferView']]
buf = io.BytesIO(); pic = Image.open(new).convert('RGB')
if q: pic.save(buf, 'JPEG', quality=q); im['mimeType'] = 'image/jpeg'
else: pic.save(buf, 'PNG'); im['mimeType'] = 'image/png'
blob = buf.getvalue()
# rebuild the binary chunk: every bufferView keeps its bytes, the image view gets the new blob (4-byte aligned)
views = sorted(range(len(J['bufferViews'])), key=lambda i: J['bufferViews'][i].get('byteOffset', 0)); nbuf = bytearray()
for i in views:
  v = J['bufferViews'][i]; s = v.get('byteOffset', 0); chunk = blob if i == im['bufferView'] else B[s:s + v['byteLength']]
  while len(nbuf) % 4: nbuf += b'\0'
  v['byteOffset'] = len(nbuf); v['byteLength'] = len(chunk); nbuf += chunk
while len(nbuf) % 4: nbuf += b'\0'
J['buffers'][0]['byteLength'] = len(nbuf)
js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * ((4 - len(js) % 4) % 4)
out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(nbuf)) + struct.pack('<I', len(js)) + b'JSON' + js + struct.pack('<I', len(nbuf)) + b'BIN\0' + bytes(nbuf)
open(dst, 'wb').write(out); print('SWAPPED', ii, len(blob), 'bytes ->', dst)
