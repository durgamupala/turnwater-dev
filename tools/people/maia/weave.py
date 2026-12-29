# weave.py : small repeating pictures of her cloth: colour and relief. knit (jumper), linen (pinafore), wool (breeches), rib (socks)
import numpy as np,cv2
def nm(h,k): gx=(np.roll(h,-1,1)-np.roll(h,1,1))*k; gy=(np.roll(h,-1,0)-np.roll(h,1,0))*k; n=np.dstack([np.ones_like(h),gy,-gx]); n/=np.linalg.norm(n,axis=2,keepdims=True); return ((n*.5+.5)*255).clip(0,255).astype('u1')
def noise(S,s,rg): q=cv2.GaussianBlur(np.tile(rg.normal(size=(S,S)).astype('f4'),(3,3)),(0,0),s)[S:2*S,S:2*S]; return q/q.std()
def out(name,h,rgb,var,k,S,rg):
    c=np.array(rgb[::-1],float)[None,None]*(np.exp(var*noise(S,3,rg)*.5+.25*var*noise(S,40,rg))*(.55+.45*h))[...,None]; c*=1+.05*noise(S,1.0,rg)[...,None]*[1,.7,.5]; cv2.imwrite(name+'_col.png',c.clip(0,255).astype('u1')); cv2.imwrite(name+'_nrm.png',nm(h,k))
def knit(S=1024,nx=32,ny=40,seed=1):   # plain knitting: rows of small V
    rg=np.random.default_rng(seed); y,x=np.mgrid[0:S,0:S]/S; u=x*nx; v=y*ny; f=u%1-.5; r=(v+np.abs(f)*1.5*np.sign(1))%1; leg=np.exp(-((np.abs(f)-.25)/.17)**2); h=leg*(.45+.55*np.sin(np.pi*r)**.7); fz=noise(S,1.2,rg)*.07; return np.clip(h+fz,0,1)
def linen(S=1024,n=150,seed=2):
    rg=np.random.default_rng(seed); y,x=np.mgrid[0:S,0:S]/S; wa=1+.35*np.repeat(rg.normal(size=n),np.diff(np.linspace(0,S,n+1).astype(int))); wb=1+.35*np.repeat(rg.normal(size=n),np.diff(np.linspace(0,S,n+1).astype(int))); u,v=x*n,y*n; p=(np.floor(u)+np.floor(v))%2; a=np.sin(np.pi*(u%1))*wa[None]; b=np.sin(np.pi*(v%1))*wb[:,None]; h=np.where(p>0,a*.9,b*.9); return np.clip(h*.7+.08*noise(S,1,rg)+.15,0,1.4)/1.2
def ribs(S=512,n=16,seed=3): rg=np.random.default_rng(seed); y,x=np.mgrid[0:S,0:S]/S; r=np.abs(np.sin(np.pi*x*n))**.8; st=.8+.2*np.sin(np.pi*2*(y*48+np.abs((x*n)%1-.5)*1.2)); return np.clip(r*st+.05*noise(S,1,rg),0,1)
if __name__=='__main__':
    import os; os.makedirs('/home/user/maia/cloth',exist_ok=True); os.chdir('/home/user/maia/cloth'); R=np.random.default_rng
    out('knit',knit(),(104,112,88),.05,2.2,1024,R(1)); out('linen',linen(),(112,126,140),.06,.8,1024,R(2)); out('wool',linen(1024,110,5),(62,60,62),.08,.8,1024,R(3)); out('rib',ribs(),(122,120,116),.06,1.8,512,R(4)); out('knitrib',ribs(512,14,9),(100,108,85),.05,2.,512,R(5))
