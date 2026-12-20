import numpy as np, subprocess, soundfile as sf, pyloudnorm as pyln
from scipy.signal import butter, sosfiltfilt
SR=48000
def load(f,ch=2,sr=SR):
    p=subprocess.run(['ffmpeg','-v','error','-i',f,'-ac',str(ch),'-ar',str(sr),'-f','f32le','-'],capture_output=True)
    x=np.frombuffer(p.stdout,np.float32).astype(np.float64)
    return x.reshape(-1,ch)
def seg(x,a,b): return x[int(a*SR):int(b*SR)]
def hp(x,f,o=4): return sosfiltfilt(butter(o,f,'hp',fs=SR,output='sos'),x,axis=0)
def lp(x,f,o=4): return sosfiltfilt(butter(o,f,'lp',fs=SR,output='sos'),x,axis=0)
def bp(x,a,b,o=4): return sosfiltfilt(butter(o,[a,b],'bp',fs=SR,output='sos'),x,axis=0)
def db(g): return 10**(g/20)
def extend(x,dur,xf=3.0,rng=None):
    """loop x with equal-power crossfades (random start offsets) until dur seconds"""
    rng=rng or np.random.default_rng(1)
    n=int(dur*SR); k=int(min(xf*SR,len(x)//3)); out=x[:min(len(x),n)].copy()
    t=np.linspace(0,np.pi/2,k)[:,None]
    while len(out)<n:
        st=rng.integers(0,max(1,len(x)-k-SR*5)) if len(x)>k+SR*6 else 0
        nxt=x[st:]
        out=np.concatenate([out[:-k], out[-k:]*np.cos(t)+nxt[:k]*np.sin(t), nxt[k:]])
    return out[:n]
def fit(x,n):
    return extend(x,n/SR) if len(x)<n else x[:n]
def mix(n,*layers):
    out=np.zeros((n,2))
    for x,g in layers: out+=fit(x,n)*db(g)
    return out
def loopable(x,xf=2.0):
    """make the end crossfade into the start so the file loops seamlessly"""
    k=int(xf*SR); t=np.linspace(0,np.pi/2,k)[:,None]
    head=x[:k]; body=x[k:].copy()
    body[-k:]=body[-k:]*np.cos(t)+head*np.sin(t)
    return body
def lufs(x,target):
    m=pyln.Meter(SR); l=m.integrated_loudness(x if x.shape[1]>1 else x[:,0])
    return x*db(target-l)
def peaknorm(x,p=-1.0): return x*db(p)/(np.abs(x).max()+1e-12)
def fade(x,fi=2.0,fo=2.0):
    x=x.copy(); a=int(fi*SR); b=int(fo*SR)
    if a: x[:a]*=np.linspace(0,1,a)[:,None]
    if b: x[-b:]*=np.linspace(1,0,b)[:,None]
    return x
def write(f,x,ch=None):
    if ch==1 and x.ndim==2: x=x.mean(1)
    pk=np.abs(x).max()
    if pk>db(-1): x=x*db(-1)/pk
    sf.write(f,x.astype(np.float32),SR,subtype='PCM_16')
    print('wrote',f,round(len(x)/SR,2),'s peak',round(20*np.log10(np.abs(x).max()+1e-12),1))
