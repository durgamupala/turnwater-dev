import json,struct,re
import numpy as np
def quat(q):
    q=q/np.linalg.norm(q,axis=-1,keepdims=True);X,Y,Z,W=np.moveaxis(q,-1,0)
    return np.stack([1-2*(Y*Y+Z*Z),2*(X*Y-Z*W),2*(X*Z+Y*W),2*(X*Y+Z*W),1-2*(X*X+Z*Z),2*(Y*Z-X*W),2*(X*Z-Y*W),2*(Y*Z+X*W),1-2*(X*X+Y*Y)],-1).reshape(q.shape[:-1]+(3,3))
class Glb:
    def __init__(s,f):
        d=open(f,'rb').read();k=struct.unpack('<I',d[12:16])[0];s.j=json.loads(d[20:20+k]);s.d=d[28+k:];s.name=[x.get('name') for x in s.j['nodes']];s.up={c:i for i,x in enumerate(s.j['nodes']) for c in x.get('children',[])}
    def acc(s,i):
        a=s.j['accessors'][i];v=s.j['bufferViews'][a['bufferView']];t={5126:'<f4',5123:'<u2',5121:'u1',5125:'<u4'}[a['componentType']];w={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];size=np.dtype(t).itemsize*w;step=v.get('byteStride',size);at=v.get('byteOffset',0)+a.get('byteOffset',0)
        return np.stack([np.frombuffer(s.d,t,w,at+k*step) for k in range(a['count'])]) if step!=size else np.frombuffer(s.d,t,w*a['count'],at).reshape(-1,w)
    def bind(s): k=s.j['skins'][0];return {s.name[q]:np.linalg.inv(m.reshape(4,4).T) for q,m in zip(k['joints'],s.acc(k['inverseBindMatrices']).astype(float))}
    def world(s,name,T):
        """every named node's world matrix at each of the times T: {name: (len(T),4,4)}"""
        A=next(a for a in s.j['animations'] if name is None or a['name']==name);ch={(c['target']['node'],c['target']['path']):A['samplers'][c['sampler']] for c in A['channels']};n=len(T);L={}
        def tr(i,p,x,d):
            v=np.array(x.get(p,d),float)
            if (i,p) not in ch: return np.repeat(v[None],n,0)
            q=ch[i,p];t=s.acc(q['input'])[:,0].astype(float);V=s.acc(q['output']).astype(float)
            if p=='rotation':
                f=np.sign((V[1:]*V[:-1]).sum(1));f[f==0]=1;V=V*np.r_[1,np.cumprod(f)][:,None]
            return np.stack([np.interp(T,t,V[:,c]) for c in range(V.shape[1])],1)
        for i,x in enumerate(s.j['nodes']):
            M=np.zeros((n,4,4));M[:,3,3]=1;M[:,:3,:3]=quat(tr(i,'rotation',x,[0,0,0,1]))*tr(i,'scale',x,[1,1,1])[:,None,:];M[:,:3,3]=tr(i,'translation',x,[0,0,0]);L[i]=M
        W={}
        def up(i):
            if i not in W: W[i]=up(s.up[i])@L[i] if i in s.up else L[i]
            return W[i]
        return {s.name[i]:up(i) for i in L}
