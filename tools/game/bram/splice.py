# splice.py file.glb image.ktx2 <number of the picture>: puts another picture into the file
import json,struct,sys
f,kf,no=sys.argv[1],sys.argv[2],int(sys.argv[3]);d=open(f,'rb').read();n=struct.unpack('<I',d[12:16])[0];j=json.loads(d[20:20+n]);B=d[28+n:]
k=open(kf,'rb').read();v=j['bufferViews'][j['images'][no]['bufferView']];a=v.get('byteOffset',0)
parts=lambda:[q for q in j['bufferViews'] if q['buffer']==0]+[q['extensions']['EXT_meshopt_compression'] for q in j['bufferViews'] if 'EXT_meshopt_compression' in q.get('extensions',{})]
e=min([q.get('byteOffset',0) for q in parts() if q.get('byteOffset',0)>a]+[len(B)]);kk=k+b'\0'*(-len(k)%8);kk+=b'\0'*((e-a-len(kk))%8);dl=len(kk)-(e-a)
for q in parts():
  if q.get('byteOffset',0)>a:q['byteOffset']+=dl
v['byteLength']=len(k);B=B[:a]+kk+B[e:];j['buffers'][0]['byteLength']+=dl;B+=b'\0'*(-len(B)%4)
J=json.dumps(j,separators=(',',':')).encode();J+=b' '*(-len(J)%4)
open(f,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(J)+len(B))+struct.pack('<II',len(J),0x4E4F534A)+J+struct.pack('<II',len(B),0x004E4942)+B);print(f,28+len(J)+len(B))
