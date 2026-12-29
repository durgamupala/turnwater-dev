# eyes.py HEAD_M.npz OUT.npz : two real eyeballs behind the lids, each on a bone of its own (eye_l, eye_r), their picture in an unused corner of the head's
import sys,io,numpy as np; from PIL import Image,ImageFilter
R=.012; C={'l':np.array([.0303,1.7120,.1046]),'r':np.array([-.0303,1.7120,.1046])}; X0,Y0,S=.255,.355,.165   # the corner, in uv
def draw(n=512):
    j,i=np.meshgrid((np.arange(n)+.5)/n*2-1,(np.arange(n)+.5)/n*2-1); r=np.hypot(j,i); th=r*np.radians(100); a=np.arctan2(i,j); rng=np.random.default_rng(5); ss=lambda x,p,q:(lambda t:t*t*(3-2*t))(np.clip((x-p)/(q-p),0,1))
    def noise(kx,ky,seed): g=np.random.default_rng(seed).random((ky,kx)); g=np.concatenate([g,g[:,:1]],1); u=(a+np.pi)/2/np.pi*kx; v=np.clip(th/.55,0,.999)*(ky-1); x0=u.astype(int)%kx; y0=v.astype(int); fx=u%1; fy=v%1; return (g[y0,x0]*(1-fx)+g[y0,x0+1]*fx)*(1-fy)+(g[np.minimum(y0+1,ky-1),x0]*(1-fx)+g[np.minimum(y0+1,ky-1),x0+1]*fx)*fy
    ir=np.arcsin(.0061/R); pu=np.arcsin(.0020/R); f=.6*noise(90,4,1)+.4*noise(170,6,2); t=np.clip((th-pu)/(ir-pu),0,1); iris=np.array([58,36,22.])*(.55+.95*f)[...,None]*(1.05-.35*t+.45*np.exp(-((t-.28)/.16)**2))[...,None]
    white=np.array([186,172,163.])*(1-.10*ss(th,.5,1.4))[...,None]+(np.random.default_rng(3).random((n,n,1))-.5)*5; vein=np.clip(noise(46,3,7)-.62,0,1)*2.2*ss(th,.62,1.1); white=white*(1-vein[...,None]*np.array([.12,.42,.42])); white*=1-ss(abs(j)*1.0,.42,.75)[...,None]*np.array([.06,.20,.22])
    k=ss(th,ir-.07,ir+.06)[...,None]; c=iris*(1-ss(th,ir-.16,ir)*.62)[...,None]*(1-k)+white*k; c*=(ss(th,pu-.02,pu+.03))[...,None]*.96+.04
    y=-np.sin(th)*np.sin(a)*R*1000; x=np.sin(th)*np.cos(a)*R*1000; c*=(1-.72*ss(y,-.4,3.4)-.20*ss(-y,2.2,3.8))[...,None]*(1-.38*ss(abs(x),4.5,9.5))[...,None]   # the shade of the lids
    g=np.exp(-(((x+1.7)/.75)**2+((y-1.5)/.6)**2)**1.4)*.62; c=c*(1-g[...,None])+np.array([205,212,222.])*g[...,None]
    return Image.fromarray(c.clip(0,255).astype('u1'))
if __name__=='__main__':
    d=dict(np.load(sys.argv[1])); V,N,UV,F,J,W=[list() for _ in range(6)]; n=len(d['V']); nb=74
    for q,(s,c) in enumerate(C.items()):
        ra,sg=11,20; p=[];u=[]
        for i in range(ra+1):
            for k in range(sg): th=np.radians(100)*i/ra; a=2*np.pi*k/sg; p.append([np.sin(th)*np.cos(a),np.sin(th)*np.sin(a),np.cos(th)]); r=i/ra; u.append([X0+S*(.5+.5*r*np.cos(a)*(-1 if s=='r' else 1)*.985),Y0+S*(.5-.5*r*np.sin(a)*.985)])
        p=np.array(p); b=n+sum(map(len,V)); f=[]
        for i in range(ra):
            for k in range(sg):
                A,B=b+i*sg+k,b+i*sg+(k+1)%sg; D,E=A+sg,B+sg
                if i: f.append([A,D,B])
                f.append([B,D,E])
        F+=f; V.append(c+p*R); N.append(p); UV.append(np.array(u)); J.append(np.tile([nb+q,0,0,0],(len(p),1))); W.append(np.tile([1.,0,0,0],(len(p),1)))
    for k,x in(('V',V),('N',N),('uv',UV),('J',J),('W',W)): d[k]=np.concatenate([d[k]]+x)
    f=np.array(F); v=d['V'][f]; o=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]); w=(o*d['N'][f].mean(1)).sum(1)<0; f[w]=f[w][:,::-1]; d['F']=np.concatenate([d['F'],f]); m=d['morph']; d['morph']=np.concatenate([m,np.zeros((m.shape[0],len(d['V'])-m.shape[1],3),'f4')],1)
    for k in('col','nrm'):
        im=Image.open(io.BytesIO(d[k].tobytes())).convert('RGB'); s=im.size[0]; w=int(S*s)+16; e=draw() if k=='col' else Image.new('RGB',(64,64),(128,128,255)); im.paste(e.resize((w,w),Image.LANCZOS),(int(X0*s)-8,int(Y0*s)-8)) if k=='nrm' else im.paste(e.resize((int(S*s),int(S*s)),Image.LANCZOS),(int(X0*s),int(Y0*s))); o=io.BytesIO(); im.save(o,'PNG'); d[k]=np.frombuffer(o.getvalue(),'u1')
    d['eyes']=np.stack([C['l'],C['r']]); np.savez(sys.argv[2],**d); print('eyes in',len(f),'faces',len(d['F']))
