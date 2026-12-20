import sys,glob; sys.path.insert(0,'/tmp/snd/scripts')
from lib import *
from scipy.signal import resample
R='/tmp/snd/raw/oga/'; O='/tmp/snd/out/sfx/'
def env(x,w=0.005):
    k=int(w*SR); return np.convolve(np.abs(x),np.ones(k)/k,'same')
def tidy(x,maxlen=0.5,thr=-38):
    x=x[:,0] if x.ndim==2 else x
    x=hp(x[:,None],50)[:,0]
    e=env(x); pk=e.max()
    on=np.argmax(e>pk*db(-30)); st=max(0,on-int(0.004*SR))
    x=x[st:]; e=e[st:]
    above=np.where(e>pk*db(thr))[0]; end=min(len(x),(above[-1] if len(above) else len(x))+int(0.05*SR),int(maxlen*SR))
    x=x[:end].copy(); f=min(int(0.06*SR),len(x)//3); x[-f:]*=np.linspace(1,0,f)**2
    x[:int(0.002*SR)]*=np.linspace(0,1,int(0.002*SR))
    return x
def vary(x,rate,tilt_db):
    n=int(len(x)/rate); y=resample(x,n)
    if tilt_db: 
        hi=hp(y[:,None],2500)[:,0]; y=y+hi*(db(tilt_db)-1)
    return y
def onsets(x,min_gap=0.35,rel=-22):
    x=x[:,0] if x.ndim==2 else x
    e=env(hp(x[:,None],100)[:,0],0.01); pk=np.percentile(e,99.5)
    out=[];i=0;g=int(min_gap*SR)
    idx=np.where(e>pk*db(rel))[0]
    last=-g
    for j in idx:
        if j-last>=g: out.append(j); 
        if j-last>=g or True: pass
        last=j if j-last>=g else last
    return out
def cut_seq(x,maxlen=0.5):
    x=x[:,0] if x.ndim==2 else x
    on=onsets(x); res=[]
    for a,b in zip(on,on[1:]+[len(x)]):
        s=x[max(0,a-int(0.03*SR)):min(b-int(0.02*SR),a+int(maxlen*SR))]
        if len(s)>0.12*SR: res.append(tidy(s,maxlen))
    return res
def save(name,steps):
    for i,s in enumerate(steps[:6]): write(f'{O}{name}_{i+1}.wav',peaknorm(s[:,None])[:,0][:,None],ch=1)
def pick6(cands):
    # prefer similar loudness/length: drop extremes
    cands=[c for c in cands if 0.15*SR<len(c)<=0.5*SR+10]
    en=np.array([np.sqrt((c**2).mean())/np.abs(c).max() for c in cands])
    order=np.argsort(np.abs(en-np.median(en)))
    return [cands[i] for i in order[:6]]
var=[(1.0,0),(0.95,-1.5),(1.05,1),(0.97,1.5),(1.03,-1),(0.92,-2.5)]
# stone: Fantozzi
st=[tidy(load(f,1)) for f in sorted(glob.glob(R+'fantozzis-footsteps-grasssand-stone/z/Fantozzi-footsteps/flac/Fantozzi-Stone*.flac'))]
save('fs_stone',st)
# dirt: Fantozzi sand (grass/sand ground)
sd=[tidy(load(f,1)) for f in sorted(glob.glob(R+'fantozzis-footsteps-grasssand-stone/z/Fantozzi-footsteps/flac/Fantozzi-Sand*.flac'))]
save('fs_dirt',[lp(s[:,None],6000)[:,0] for s in sd])
# grass: sand step softened + leaves rustle layer
lv=[tidy(load(R+f'different-steps-on-wood-stone-leaves-gravel-and-mud/z/leaves0{i}.ogg',1)) for i in (1,2)]
gr=[]
for i,s in enumerate(sd):
    l=vary(lv[i%2],var[i][0],var[i][1]); n=max(len(s),len(l)); a=np.zeros(n); a[:len(s)]+=lp(s[:,None],3500)[:,0]/np.abs(s).max(); a[:len(l)]+=0.45*l/np.abs(l).max()
    gr.append(tidy(a))
save('fs_grass',gr)
# wood: 3 originals x 2 variations
wd=[tidy(load(R+f'different-steps-on-wood-stone-leaves-gravel-and-mud/z/wood0{i}.ogg',1)) for i in (1,2,3)]
save('fs_wood',[tidy(vary(wd[i%3],*var[i])) for i in range(6)])
# snow / gravel: Corsica_S
sn=sorted(glob.glob(R+'42-snow-and-gravel-footsteps/z/**/*gravel_[0-9]*.flac',recursive=True))
gi=sorted(glob.glob(R+'42-snow-and-gravel-footsteps/z/**/*gravel_and_ice_*.flac',recursive=True))
save('fs_snow',pick6([tidy(load(f,1)) for f in sn]))
gv=tidy(load(R+'different-steps-on-wood-stone-leaves-gravel-and-mud/z/gravel.ogg',1))
save('fs_gravel',[tidy(vary(gv,*var[0]))]+pick6([tidy(load(f,1)) for f in gi])[:5])
# metal deck: boots-on-concrete steps + resonant plate thud layer
ms=cut_seq(load(R+'metal-footsteps-on-concrete/metal_steps.ogg',1),0.3)
ms=sorted(ms,key=lambda c:-np.sqrt((c**2).mean()))[:8]
print('metal steps',len(ms))
th=[tidy(load(R+f'metal-impact-sounds/{f}',1),0.5,-45) for f in ('thud2.wav','thud3.wav','bong1.wav')]
mt=[]
for i in range(6):
    s=ms[i%len(ms)]; t=vary(th[i%3],*var[i]); n=max(len(s),len(t)); a=np.zeros(n); a[:len(s)]+=s/np.abs(s).max(); a[:len(t)]+=0.35*lp(t[:,None],2500)[:,0]/np.abs(t).max()
    mt.append(tidy(a,0.4))
save('fs_metal',mt)
# glass: stone steps, tighter + brighter + short glassy tick
gl=[]
for i,s in enumerate(st):
    y=hp(s[:,None],180)[:,0]; y=y+hp(y[:,None],3000)[:,0]*1.2
    gl.append(tidy(vary(y,1.04+0.02*(i%3),0),0.35))
save('fs_glass',gl)
