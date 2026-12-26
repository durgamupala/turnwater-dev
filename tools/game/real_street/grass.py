from PIL import Image; import numpy as np
from scipy import ndimage as nd
for f,n in (('gr0','grass_a'),('gr1','grass_b')):
    a=(np.asarray(Image.open(f+'.png').convert('RGB'))/255.)**2.2; l=a@[.3,.6,.1]; low=nd.gaussian_filter(l,90,mode='mirror'); a=a/low[...,None]; m=a.mean((0,1)); r=a/m
    k=r.mean(2,keepdims=True); lum=(r@[.3,.6,.1])[...,None]; r=lum*(1+np.clip((r-lum)/np.maximum(lum,1e-4),-.35,.30)*.6); warm=np.clip((r[...,0]-r[...,1])/np.maximum(r.mean(2),1e-4)/0.25,0,1); warm=nd.gaussian_filter(warm,1.5)[...,None]; g_=r.mean(2,keepdims=True); r=r*(1-warm*.75)+(g_*np.array([1.03,1.0,.94]))*warm*.75; r=r*(1-.22*warm); hi=np.maximum(1,r.max(2,keepdims=True)/2.6); r=r/hi  # the yellow leaves would be seen again and again
    # no seam: the picture laid half a side further is faded in toward the rim
    N=r.shape[0]; y=np.abs(np.linspace(-1,1,N)); e=np.maximum(y[:,None],y[None]); ns=nd.gaussian_filter(np.random.default_rng(3).random((N,N)),12); ns=(ns-ns.mean())/ns.std(); w=np.clip((e+0.05*ns-0.62)/0.22,0,1)*(np.clip((1-e)/0.0001,0,1)*0+1); w=(w*w*(3-2*w))[...,None]; r=r*(1-w)+np.roll(r,(N//2,N//2),(0,1))*w
    print(n,m,np.percentile(r,[1,50,99])); Image.fromarray((np.clip(r/3.2,0,1)**(1/2.2)*255).astype('uint8')).save('/tmp/ptb/game/public/foot/'+n+'.webp',quality=88)
