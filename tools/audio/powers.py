# Own synthesis (no third-party audio): time-power sounds + UI sounds for Turnwater.
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
SR=48000; R=np.random.default_rng(11); O='/tmp/snd/own/'
def t_(d): return np.arange(int(d*SR))/SR
def bp(x,lo,hi): return sosfilt(butter(2,[lo,hi],'band',fs=SR,output='sos'),x,axis=0)
def lp(x,f): return sosfilt(butter(2,f,'low',fs=SR,output='sos'),x,axis=0)
def hp(x,f): return sosfilt(butter(2,f,'high',fs=SR,output='sos'),x,axis=0)
def ir(rt=2.2):
    n=int(rt*SR); t=np.arange(n)/SR; w=R.standard_normal((n,2))*np.exp(-6.9*t/rt)[:,None]; w=lp(w,6000); return w/np.sqrt((w**2).sum())
IR=ir()
def verb(x,wet=.35):
    if x.ndim==1: x=np.stack([x,x],1)
    y=np.stack([fftconvolve(x[:,c],IR[:,c]) for c in range(2)],1); out=np.zeros_like(y); out[:len(x)]=x*(1-wet*.3); return out+y*wet
def norm(x,db=-1.5):
    x=x-x.mean(0); n=int(.01*SR); x[-n:]*=np.linspace(1,0,n)[:,None] if x.ndim>1 else np.linspace(1,0,n); return x/abs(x).max()*10**(db/20)
def save(n,x): sf.write(O+n+'.wav',norm(x),SR,subtype='PCM_16'); print(n,round(len(x)/SR,2))
def shimmer(t,f0,f1,gain=1):
    f=f0*(f1/f0)**(t/t[-1]); ph=2*np.pi*np.cumsum(f)/SR; s=0
    for k,a in ((1,1),(2.76,.5),(5.4,.25),(8.93,.12)): s=s+a*np.sin(k*ph+k)  # bell-like inharmonic partials
    return s*gain
# HOLD / FREEZE: air sucked inward (reverse whoosh up), pitch-falling sub "thump", glassy ring that sustains (frozen time)
t=t_(2.6); w=R.standard_normal((len(t),2))
sweep=np.zeros_like(w); seg=SR//40
for i in range(0,len(t),seg):
    x=i/len(t); fc=4000*(1-x)**2+200; sweep[i:i+seg]=bp(w[i:i+seg],fc*.6,min(fc*1.6,20000))
env=np.clip(t/0.45,0,1)**2*np.exp(-np.clip(t-0.45,0,None)*5); whoosh=sweep*env[:,None]*1.2
sub=np.sin(2*np.pi*np.cumsum(90*np.exp(-t*4)+38)/SR)*np.exp(-np.clip(t-.42,0,None)*2.2)*(t>0.42)
ring=shimmer(t,1318,1300)*np.clip((t-.42)/.05,0,1)*np.exp(-np.clip(t-.45,0,None)*1.3)*.22
ring2=shimmer(t,1975,1960)*np.clip((t-.48)/.05,0,1)*np.exp(-np.clip(t-.5,0,None)*1.6)*.12
hold=whoosh+np.stack([sub*.9+ring,sub*.9+ring2],1); save('power_hold',verb(hold,.45))
# HOLD LOOP: frozen-time bed while held (low stretched drone, slow beating, airy ice texture). SUPERSEDED: the shipped
# power_hold_loop is the 20 s periodic version from tools/audio/fix_sound.py hold() (this 8 s one repeated every 6.5 s)
t=t_(8.0); d=sum(np.sin(2*np.pi*f*t+p)*a for f,p,a in ((55,0,1),(55.4,1,1),(82.5,2,.5),(110.3,0,.25)))
ice=hp(R.standard_normal((len(t),2)),5000)*.03*(1+.5*np.sin(2*np.pi*.25*t))[:,None]
tones=np.stack([shimmer(t,1318,1318,.06),shimmer(t,1319.5,1319.5,.06)],1)*(0.6+0.4*np.sin(2*np.pi*.17*t))[:,None]
loop=np.stack([d,d],1)*.35+ice+tones; f=int(1.5*SR); loop[:f]*=np.linspace(0,1,f)[:,None]; loop[-f:]*=np.linspace(1,0,f)[:,None]; save('power_hold_loop',verb(loop,.3)[:len(loop)])
# RELEASE: time snaps back: reversed ring swells into a forward burst + rush
t=t_(1.8); rr=shimmer(t[:int(.6*SR)],1300,1320)[::-1]*np.linspace(0,1,int(.6*SR))**2*.3
burst=R.standard_normal((len(t),2))*np.exp(-np.clip(t-.6,0,None)*6)[:,None]*(t>=.6)[:,None]; burst=lp(burst,2500)*.8
kick=np.sin(2*np.pi*np.cumsum(140*np.exp(-np.clip(t-.6,0,None)*18)+45)/SR)*np.exp(-np.clip(t-.6,0,None)*5)*(t>=.6)
rel=burst+np.stack([kick,kick],1); rel[:len(rr)]+=rr[:,None]; save('power_release',verb(rel,.35))
# REWIND/ECHO: tape-like pull back: descending gliss with comb flutter
t=t_(1.6); f=880*2**(-3*t/t[-1]); ph=2*np.pi*np.cumsum(f)/SR; s=sum(np.sin(k*ph)/k for k in range(1,8))*(1+.3*np.sin(2*np.pi*14*t))*np.exp(-t*1.2)
# (fixed 21 Dec: the dry voice is faded out instead of cut at 1.6 s (click), and delayed by padding, not np.roll (which put
#  the end on sample 0); shipped file from tools/audio/fix_sound.py echo())
a=int(.004*SR); s[:a]*=np.linspace(0,1,a)**2; r=int(.25*SR); s[-r:]*=np.cos(np.pi/2*np.arange(r)/r)**2; s=np.concatenate([s,np.zeros(int(1.7*SR))])
save('power_echo',verb(np.stack([s,np.concatenate([np.zeros(240),s[:-240]])],1)*.5,.5))
# UNMAKING: object dissolves: rising reversed swell, crumbling grains (granular), glass tone falling into sub, air puff
t=t_(3.6); n=len(t); out=np.zeros((n,2))
sw=lp(R.standard_normal((n,2)),3000)*(np.clip(t/1.2,0,1)**3*(t<1.2))[:,None]*.6; out+=sw
for i in range(900):
    at=1.1+R.exponential(.6); 
    if at>3.3: continue
    L=int(R.uniform(.004,.03)*SR); g=np.hanning(L)*R.standard_normal(L)
    g=bp(g,R.uniform(800,3000),R.uniform(4000,12000)) if L>64 else g
    a=int(at*SR); amp=.5*np.exp(-(at-1.1)*1.4)*R.uniform(.2,1); c=R.integers(0,2)
    if a+L<n: out[a:a+L,c]+=g*amp; out[a:a+L,1-c]+=g*amp*.4
tone=shimmer(t,1600,90,.35)*(t>1.1)*np.exp(-np.clip(t-1.1,0,None)*1.1); out+=np.stack([tone,tone],1)
subb=np.sin(2*np.pi*np.cumsum(70*np.exp(-np.clip(t-1.1,0,None)*2)+30)/SR)*(t>1.1)*np.exp(-np.clip(t-1.1,0,None)*1.4)*.8; out+=subb[:,None]
save('unmake',verb(out,.4))
# UI: soft click, confirm (two-note glass), back
def blip(fs,d=.25,gain=.6):
    t=t_(d); s=0
    for i,f in enumerate(fs): tt=np.clip(t-i*.07,0,None); s=s+shimmer(t,f,f,1)*np.exp(-tt*14)*(t>=i*.07)
    return verb(np.stack([s,s],1)*gain,.25)
save('ui_click',blip([2637],.15)); save('ui_confirm',blip([1318,1975],.45)); save('ui_back',blip([1975,1318],.4))
# Lightning crack (close, to layer over recorded thunder): sharp broadband snap + sizzle
t=t_(1.2); snap=R.standard_normal((len(t),2))*np.exp(-t*22)[:,None]; sizz=hp(R.standard_normal((len(t),2)),3000)*np.exp(-t*6)[:,None]*.3*(1+np.sign(np.sin(2*np.pi*31*t)))[:,None]
save('lightning_crack',verb(snap+sizz,.3))
