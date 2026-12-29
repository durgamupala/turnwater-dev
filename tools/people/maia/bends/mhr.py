import torch,numpy as np,json,subprocess
torch.set_num_threads(4); M=torch.jit.load('/tmp/mhrm/mhr_model_lod1.pt').eval(); F=M.character_torch.mesh.faces.numpy().astype('u4')
D=np.pi/180
def pose(**k):   # degrees
    p=np.zeros(136); A=dict(hipL=(61,-1),hipR=(52,-1),hipLs=(60,-1),hipRs=(51,-1),kneeL=(62,1),kneeR=(53,1),ankL=(64,1),ankR=(55,1),elbL=(46,-1),elbR=(36,-1),armLx=(45,1),armLy=(43,1),armLz=(44,1),claL=(41,1),claLy=(42,1),forL=(47,1),wriL=(48,1),wriLs=(49,1),sp0=(10,1),sp1=(16,1),sp2=(20,1),sp3=(23,1),nk=(26,1),hd=(29,1),tw0=(6,1),tw1=(12,1),tw2=(18,1),tw3=(21,1),sd0=(8,1),sd1=(14,1),sd2=(19,1),sd3=(22,1),root=(3,1))
    for a,v in k.items():
        i,s=A[a] if a in A else (int(a[1:]),1); p[i]+=s*v*D
    return p
def run(p,idn=None,sc=None,cor=True):
    p=np.atleast_2d(p); n=len(p); I=torch.zeros(n,45) if idn is None else torch.tensor(np.tile(idn,(n,1)),dtype=torch.float32); S=np.zeros((n,68)) if sc is None else np.tile(sc,(n,1))
    with torch.no_grad(): v,s=M(I,torch.tensor(np.c_[p,S],dtype=torch.float32),torch.zeros(n,72),cor)
    return v.numpy()/100,s.numpy()
def save(v,name,f=F,c=None):
    open(name,'wb').write(np.asarray(v,'f4').tobytes()+np.asarray(f,'u4').tobytes()+(b'' if c is None else np.asarray(c,'f4').tobytes())); return dict(mesh=name,nv=len(v),nf=len(f),col=int(c is not None))
def sheet(items,out,n,w=420,h=420,**k): json.dump(dict(items=items,out=out,n=n,w=w,h=h,**k),open(out+'.json','w')); print(subprocess.run(['node','/tmp/vw/vw.cjs',out+'.json'],capture_output=True,text=True).stdout)
def sheet(*a,**k): pass   # no pictures of the bare fitting body
