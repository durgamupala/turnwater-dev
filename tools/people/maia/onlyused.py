# onlyused.py IN.glb OUT.glb : in every picture of a figure only what its own parts show is kept, with a small rim; all the rest becomes one even tone. A shipped file never carries a stock skin sheet
import sys,json,struct,numpy as np,cv2
b=open(sys.argv[1],'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); B=b[28+n:]; bv=j['bufferViews']; ext=j.get('extensionsUsed',[])
if any(k in ext for k in('EXT_meshopt_compression','KHR_draco_mesh_compression')): print(sys.argv[1],'PACKED',ext); sys.exit(3)
CT={5120:'i1',5121:'u1',5122:'i2',5123:'u2',5125:'u4',5126:'f4'}; NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def acc(i):
    a=j['accessors'][i]; v=bv[a['bufferView']]; t=np.dtype(CT[a['componentType']]); c=NC[a['type']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); st=v.get('byteStride',t.itemsize*c); r=np.ndarray((a['count'],c),t,B,o,(st,t.itemsize)).astype(float)
    return r/{'i1':127,'u1':255,'i2':32767,'u2':65535}.get(CT[a['componentType']],1) if a.get('normalized') else r
use={}
def img(tex): t=j['textures'][tex['index']]; return t.get('source',t.get('extensions',{}).get('EXT_texture_webp',{}).get('source'))
for m in j['meshes']:
    for p in m['primitives']:
        if 'material' not in p: continue
        M=j['materials'][p['material']]; pb=M.get('pbrMetallicRoughness',{})
        for t in(pb.get('baseColorTexture'),pb.get('metallicRoughnessTexture'),M.get('normalTexture'),M.get('occlusionTexture'),M.get('emissiveTexture')):
            if not t: continue
            at='TEXCOORD_%d'%t.get('texCoord',0)
            if at not in p['attributes']: continue
            uv=acc(p['attributes'][at]); x=t.get('extensions',{}).get('KHR_texture_transform')
            if x: uv=uv*np.array(x.get('scale',[1,1]))+np.array(x.get('offset',[0,0]))
            f=acc(p['indices']).astype(int).reshape(-1,3) if 'indices' in p else np.arange(len(uv)).reshape(-1,3); use.setdefault(img(t),[]).append((uv[f],M.get('name')))
new={}
for i,L in use.items():
    im=j['images'][i]; v=bv[im['bufferView']]; o=v.get('byteOffset',0); raw=B[o:o+v['byteLength']]; A=cv2.imdecode(np.frombuffer(raw,'u1'),cv2.IMREAD_UNCHANGED); h,w=A.shape[:2]; mk=np.zeros((h,w),'u1'); wrap=False
    for T,_ in L:
        if T.min()<-.02 or T.max()>1.02: wrap=True; break
        cv2.fillPoly
        for q in np.round(T*[w,h]).astype(np.int32): cv2.fillConvexPoly(mk,q,1); cv2.polylines(mk,[q],True,1)
    names=sorted({x for _,x in L})
    if wrap: print('  repeats, left',names); continue
    k=cv2.dilate(mk,np.ones((13,13),'u1'))>0; print('  %s %dx%d shown %.2f'%(names,w,h,mk.mean()))
    if k.mean()>.97: continue
    C=A.copy(); md=np.median(A[mk>0].reshape(-1,A.shape[2] if A.ndim>2 else 1),0); C[~k]=md.astype('u1'); mt=im['mimeType']; e={'image/png':'.png','image/jpeg':'.jpg','image/webp':'.webp'}[mt]; new[im['bufferView']]=cv2.imencode(e,C,{'.png':[],'.jpg':[1,92],'.webp':[cv2.IMWRITE_WEBP_QUALITY,90]}[e])[1].tobytes()
out=bytearray()
for i,v in enumerate(bv):
    o=v.get('byteOffset',0); d=new.get(i,B[o:o+v['byteLength']]); out+=b'\0'*(-len(out)%8); v['byteOffset']=len(out); v['byteLength']=len(d); out+=d
out+=b'\0'*(-len(out)%4); j['buffers'][0]['byteLength']=len(out); J=json.dumps(j,separators=(',',':')).encode(); J+=b' '*(-len(J)%4)
open(sys.argv[2],'wb').write(struct.pack('<4sIII4s',b'glTF',2,28+len(J)+len(out),len(J),b'JSON')+J+struct.pack('<I4s',len(out),b'BIN\0')+out); print(sys.argv[2],len(b),'->',28+len(J)+len(out))
