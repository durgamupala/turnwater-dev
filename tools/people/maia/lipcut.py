# lipcut.py : cuts through her mouth from the side, at rest and laughing, out of the finished file
import sys,numpy as np,json,struct,cv2
def load(f):
    b=open(f,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; J=json.loads(b[20:20+n]); B=b[28+n:]; T={5126:'f4',5125:'u4',5123:'u2',5121:'u1',5122:'i2',5120:'i1'}; C={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
    def A(i):
        a=J['accessors'][i]; c=C[a['type']]; t=np.dtype(T[a['componentType']]); out=np.zeros((a['count'],c),t)
        if 'bufferView' in a:
            v=J['bufferViews'][a['bufferView']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); s=v.get('byteStride') or c*t.itemsize; out=np.ndarray((a['count'],c),t,B,o,(s,t.itemsize)).copy()
        if 'sparse' in a:
            sp=a['sparse']; vi=J['bufferViews'][sp['indices']['bufferView']]; vv=J['bufferViews'][sp['values']['bufferView']]; k=np.frombuffer(B,T[sp['indices']['componentType']],sp['count'],vi.get('byteOffset',0)+sp['indices'].get('byteOffset',0)); out[k]=np.frombuffer(B,t,sp['count']*c,vv.get('byteOffset',0)+sp['values'].get('byteOffset',0)).reshape(-1,c)
        return out
    return J,A
if __name__=='__main__':
    J,A=load(sys.argv[1] if len(sys.argv)>1 else '/tmp/maia.glb'); S=[]
    for m in J['meshes']:
        for p in m['primitives']:
            nm=m['name']; mat=J['materials'][p['material']]; 
            if not any(k in nm for k in('head','teeth','inlip','tongue')): continue
            V=A(p['attributes']['POSITION']).astype(float); F=A(p['indices']).reshape(-1,3).astype(int); names=m.get('extras',{}).get('targetNames') or []; X={k:A(t['POSITION']).astype(float) for k,t in zip(names,p.get('targets',[]))}
            print(nm,mat['name'],mat.get('doubleSided'),V.shape,F.shape,V.min(0).round(3),V.max(0).round(3),names); S.append((nm,V,F,X))
    np.save('/tmp/S.npy',np.array(S,dtype=object),allow_pickle=True)
    im=[]
    for x0 in(.0005,.012,.02):
        for st in({},{'smile':1,'laugh':1,'mouth_open':.04},{'mouth_open':.6}):
            I=np.full((620,620,3),255,'u1'); hv=[v for v in S if v[0].endswith('head')][0][1]; z0=hv[np.abs(hv[:,0])<.004][:,2].max(); 
            for (nm,V,F,X),c in zip(S,[(0,0,0),(200,0,0),(0,0,220),(0,150,0),(200,0,200)]*2):
                P=V+sum((X[k]*w for k,w in st.items() if k in X),np.zeros_like(V)); T=P[F]; s=T[...,0]-x0; q=(s.min(1)<0)&(s.max(1)>0)&(np.abs(T[...,1].mean(1)-1.18)<.05)
                for t,d in zip(T[q],s[q]):
                    e=[t[i]+(t[j]-t[i])*(d[i]/(d[i]-d[j])) for i,j in((0,1),(1,2),(2,0)) if d[i]*d[j]<0]
                    n=np.cross(t[1]-t[0],t[2]-t[0]); o=lambda p:(int((p[2]-z0+.055)*10500),int((1.205-p[1])*10500))
                    if len(e)==2: cv2.line(I,o(e[0]),o(e[1]),c,1,cv2.LINE_AA); cv2.circle(I,o(e[0]),1,c,-1)
            im.append(I)
    cv2.imwrite('/tmp/cut.png',np.vstack([np.hstack(im[i:i+3]) for i in(0,3,6)]))
