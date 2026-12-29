# pads the teeth picture (black round each tooth went grey in the distance) and gives the enamel its warm white.  python3 teethfix.py IN.glb OUT.glb
import json,struct,io,sys
import numpy as np
from PIL import Image
b=open(sys.argv[1],'rb').read();n=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+n]);o=28+n;B=b[o:]
m=next(m for m in j['materials'] if 'teeth' in m['name']);t=j['textures'][m['pbrMetallicRoughness']['baseColorTexture']['index']]
s=t.get('source');s=s if s is not None else next(iter(t['extensions'].values()))['source'];im=j['images'][s]
B=B[:j['buffers'][0]['byteLength']]
V=[B[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']] if v.get('buffer',0)==0 else b'' for v in j['bufferViews']]
a=np.asarray(Image.open(io.BytesIO(V[im['bufferView']])).convert('RGB')).astype(np.float32)
have=a.max(2)>14
import scipy.ndimage as N
have=N.binary_erosion(N.binary_opening(have,iterations=1),iterations=2)
i=N.distance_transform_edt(~have,return_distances=False,return_indices=True);a=a[i[0],i[1]]
red=np.clip((a[...,0]-a[...,1]-14)/22,0,1)[...,None]
L=a.mean(2,keepdims=True);e=np.clip(60+L*1.05,0,232)*np.array([1.03,.985,.90]);a=np.clip(a*np.array([1.15,1.,1.])*red+e*(1-red),0,255).astype(np.uint8)
q=io.BytesIO();Image.fromarray(a).save(q,'JPEG',quality=93);V[im['bufferView']]=q.getvalue();im['mimeType']='image/jpeg'
if 'source' not in t:t.clear();t['source']=s
out=B+b'\0'*(-len(B)%4);j['bufferViews'][im['bufferView']]={'buffer':0,'byteOffset':len(out),'byteLength':len(V[im['bufferView']])};out+=V[im['bufferView']]
out+=b'\0'*(-len(out)%4);j['buffers'][0]['byteLength']=len(out);J=json.dumps(j,separators=(',',':')).encode();J+=b' '*(-len(J)%4)
open(sys.argv[2],'wb').write(struct.pack('<4sIII4s',b'glTF',2,28+len(J)+len(out),len(J),b'JSON')+J+struct.pack('<I4s',len(out),b'BIN\0')+out)

