# rest skeleton of the game's hero: names, parents, world matrices (metres, y up), saved to skel.npz
import json,struct,numpy as np,sys
def load(p):
    b=open(p,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; return json.loads(b[20:20+n]),b[28+n:]
def acc(j,B,i):
    a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; t={5126:'f4',5123:'u2',5121:'u1',5125:'u4',5122:'i2',5120:'i1'}[a['componentType']]; c={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
    o=v.get('byteOffset',0)+a.get('byteOffset',0); s=v.get('byteStride',0); d=np.dtype('<'+t)
    if s and s!=d.itemsize*c: return np.stack([np.frombuffer(B,d,c,o+s*k) for k in range(a['count'])])
    return np.frombuffer(B,d,a['count']*c,o).reshape(a['count'],c)
def mat(n):
    if 'matrix' in n: return np.array(n['matrix'],float).reshape(4,4).T
    x,y,z,w=n.get('rotation',[0,0,0,1]); s=n.get('scale',[1,1,1]); t=n.get('translation',[0,0,0])
    R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])*np.array(s)
    M=np.eye(4); M[:3,:3]=R; M[:3,3]=t; return M
if __name__=='__main__':
    j,B=load('g/h24f.glb'); N=j['nodes']; par=[-1]*len(N)
    for i,n in enumerate(N):
        for c in n.get('children',[]): par[c]=i
    W={}
    def w(i):
        if i not in W: W[i]=(w(par[i]) if par[i]>=0 else np.eye(4))@mat(N[i])
        return W[i]
    J=j['skins'][0]['joints']; nm=[N[i]['name'] for i in J]; M=np.stack([w(i) for i in J])
    np.savez('skel.npz',names=nm,M=M,parent=[J.index(par[i]) if par[i] in J else -1 for i in J])
    for a,m in zip(nm,M):
        if not any(k in a for k in('leaf','_02','_03')): print(a,m[:3,3].round(3), 'scale',np.linalg.norm(m[:3,0]).round(3))
    # rest-pose vertices of all meshes in world
    for mi,n in enumerate(N):
        if 'mesh' in n and 'skin' in n:
            sk=j['skins'][n['skin']]; I=acc(j,B,sk['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
            for p in j['meshes'][n['mesh']]['primitives']:
                A=p['attributes']; P=acc(j,B,A['POSITION']).astype(float); G=acc(j,B,A['JOINTS_0']).astype(int); WW=acc(j,B,A['WEIGHTS_0']).astype(float)
                if WW.max()>1.5: WW/=255 if WW.max()<300 else 65535
                WW/=WW.sum(1,keepdims=True); K=np.stack([w(q)@I[k] for k,q in enumerate(sk['joints'])]); H=np.c_[P,np.ones(len(P))]
                V=np.einsum('vk,vkij,vj->vi',WW,K[G],H)[:,:3]; print(n['name'],j['materials'][p['material']]['name'],V.min(0).round(3),V.max(0).round(3))
                np.savez('g/rest_%s_%s.npz'%(n['name'],j['materials'][p['material']]['name']),V=V,F=acc(j,B,p['indices']).reshape(-1,3),J=G,W=WW,uv=acc(j,B,A['TEXCOORD_0']) if 'TEXCOORD_0' in A else 0)
