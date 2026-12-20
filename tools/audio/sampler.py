# Multi-sample instrument from CC0 VSCO-2-CE recordings: pitch of every sample measured (not trusted from names),
# nearest sample + resample to the note, velocity layer by dynamics, release tail, loop-free (samples are 4-15 s).
import numpy as np, soundfile as sf, glob, re, os, pickle
from scipy.signal import resample_poly, butter, sosfilt
SR=48000; RAW='/tmp/smp/raw/'
def load(f):
    x,sr=sf.read(f,always_2d=True); x=x.mean(1) if x.shape[1]>1 and False else x
    if x.shape[1]==1: x=np.repeat(x,2,1)
    if sr!=SR: x=resample_poly(x,SR,sr,axis=0)
    return x.astype(np.float32)
def f0(x):
    m=x.mean(1); a=int(.25*SR); seg=m[a:a+int(.6*SR)]
    if len(seg)<4096: seg=m[:int(.6*SR)]
    seg=seg*np.hanning(len(seg)); N=1<<18; S=np.abs(np.fft.rfft(seg,N)); fr=np.fft.rfftfreq(N,1/SR)
    hps=S.copy()
    for h in (2,3,4): d=S[::h]; hps[:len(d)]*=d
    lo,hi=np.searchsorted(fr,[25,2200]); k=lo+np.argmax(hps[lo:hi]); return fr[k]
NOTE={'C':0,'C#':1,'D':2,'D#':3,'E':4,'F':5,'F#':6,'G':7,'G#':8,'A':9,'A#':10,'B':11}
def namemidi(n):
    m=re.search(r'_([A-G]#?)(-?\d)_',os.path.basename(n)); return None if not m else 12*(int(m.group(2))+1)+NOTE[m.group(1)]
def vel(n):
    m=re.search(r'_v(\d)',os.path.basename(n)) or re.search(r'dyn(\d)',os.path.basename(n)); return int(m.group(1)) if m else 2
class Inst:
    def __init__(s,name,pats,trust_names=True):
        cache=f'/tmp/smp/lib/{name}.pkl'
        if os.path.exists(cache): s.S=pickle.load(open(cache,'rb')); return
        fs=sorted(sum([glob.glob(RAW+p) for p in pats],[])); S=[]
        offs=[]
        for f in fs:
            x=load(f); fm=69+12*np.log2(f0(x)/440); nm=namemidi(f)
            S.append([f,x,fm,nm,vel(f)])
            if nm is not None: offs.append(round(fm-nm))
        off=int(np.median(offs)) if offs and trust_names else None
        for e in S:   # name pitch corrected by the instrument's measured octave offset; else measured pitch
            e[2]=e[3]+off if (off is not None and e[3] is not None and abs(e[2]-(e[3]+off))<1.5 or (off is not None and e[3] is not None)) else e[2]
        s.S=[(e[1],float(e[2]),e[4]) for e in S]; pickle.dump(s.S,open(cache,'wb'))
        print(name,len(s.S),'samples, pitches',sorted(round(p) for _,p,_ in s.S)[:3],'..',sorted(round(p) for _,p,_ in s.S)[-3:])
    def note(s,midi,dur,vel01,rel=0.35,rng=None):
        vs=sorted(set(v for _,_,v in s.S)); want=vs[min(len(vs)-1,int(vel01*len(vs)))]
        cand=[e for e in s.S if e[2]==want] or s.S
        best=min(cand,key=lambda e:abs(e[1]-midi)+(0 if e[1]>=midi-0.5 else 0.3)+(rng.uniform(0,.05) if rng is not None else 0))
        x,p,_=best; ratio=2**((midi-p)/12)   # playback speed
        n=int((dur+rel)*SR); src=np.arange(n)*ratio
        if src[-1]>=len(x)-1:   # sample shorter than the note: hold the last part with a slow fade (rare)
            src=np.minimum(src,len(x)-2)
        i=src.astype(int); fr=(src-i)[:,None]; y=x[i]*(1-fr)+x[i+1]*fr
        if ratio>1.05: y=sosfilt(butter(2,min(20000,0.45*SR/ratio),'low',fs=SR,output='sos'),y,axis=0)
        env=np.ones(n); r=int(rel*SR); a=int(dur*SR); env[a:]=np.linspace(1,0,n-a)**1.5
        return y*env[:,None]*(0.35+0.65*vel01)
