import sys; sys.path.insert(0,'/tmp/snd/scripts')
from lib import *
import subprocess, soundfile as sf
R=np.random.default_rng(42); O='/tmp/snd/out2/'
G='/tmp/snd/raw2/oga/greeting-sounds-by-emopreben/greetingsounds_x/GreetingSounds/'
def rb(x,tempo=1.0,pitch=1.0,formant=True):
    sf.write('/tmp/enc/rb_in.wav',x,SR)
    flt=f"rubberband=tempo={tempo}:pitch={pitch}"+(":formant=preserved" if formant else "")
    subprocess.run(['ffmpeg','-y','-v','error','-i','/tmp/enc/rb_in.wav','-af',flt,'/tmp/enc/rb_out.wav'],check=True)
    y,_=sf.read('/tmp/enc/rb_out.wav',always_2d=True); return y[:,0] if x.ndim==1 else y
def voiced(x):
    # keep only periodic, loud frames (vowels): drops consonants -> no words survive
    w=1024; keep=[]
    for i in range(0,len(x)-w,w//2):
        s=x[i:i+w]; e=np.sqrt((s**2).mean())
        if e<0.03: continue
        s0=s-s.mean(); ac=np.correlate(s0,s0,'full')[w-1:]; lo,hi=int(SR/400),int(SR/80); k=lo+np.argmax(ac[lo:hi])
        if ac[k]>0.55*ac[0]: keep.append(i)
    if not keep: return None
    out=np.zeros(len(keep)*w//2+w); win=np.hanning(w)
    for j,i in enumerate(keep): out[j*w//2:j*w//2+w]+=x[i:i+w]*win
    return out
def env_fade(x,a=.03,b=.25):
    x=x.copy(); n=int(a*SR); x[:n]*=np.linspace(0,1,n); n=int(b*SR); x[-n:]*=np.linspace(1,0,n)**2; return x
def outdoor(x,wet=.18):
    n=int(.9*SR); t=np.arange(n)/SR; ir=R.standard_normal(n)*np.exp(-6.9*t/.9); ir=lp(ir[:,None],4000)[:,0]; ir/=np.sqrt((ir**2).sum())
    from scipy.signal import fftconvolve
    y=fftconvolve(x,ir)[:len(x)+n]; o=np.zeros(len(y)); o[:len(x)]=x; return o+y*wet
def norm(x,db=-1.0): return x/np.abs(x).max()*10**(db/20)
def save(n,x,mono=True): sf.write(O+n+'.wav',x,SR,subtype='PCM_16'); print(n,round(len(x)/SR,2))
utt=[]
g8=load(G+'Greeting08.wav',1)[:,0]
for a,b in [(0.16,0.67),(1.01,1.73),(3.01,4.22),(4.5,5.71),(6.01,6.62),(7.03,7.52),(8.02,8.49),(9.0,9.61)]: utt.append(g8[int(a*SR):int(b*SR)])
for k in (5,6,7): utt.append(load(G+f'Greeting0{k}.wav',1)[:,0])
calls=[]
for u in utt:
    v=voiced(u); 
    if v is not None and len(v)>0.15*SR: calls.append(v)
print('voiced utterances',len(calls),[round(len(c)/SR,2) for c in calls])
calls.sort(key=len,reverse=True)
def make_call(v,p1,p2,stretch):
    # two-part call: held vowel then a falling second note ("hey-oo"), outdoors
    a=rb(v,tempo=1/stretch,pitch=p1); b=rb(v[len(v)//3:],tempo=1/(stretch*1.2),pitch=p2)
    a=env_fade(a,.04,.12); b=env_fade(b,.04,.35); g=int(.05*SR)
    x=np.concatenate([a,np.zeros(g),b]); x=hp(x[:,None],110)[:,0]; return norm(outdoor(x,.22))
for i,(c,p1,p2,s) in enumerate([(calls[0],1.0,0.84,1.8),(calls[1],1.12,0.89,2.0),(calls[2],0.94,0.79,1.7)]):
    save(f'sfx/call_man_{i+1}',make_call(c,p1,p2,s))
for i,(c,p1,p2,s) in enumerate([(calls[0],1.68,1.41,1.8),(calls[1],1.78,1.5,1.9),(calls[3 if len(calls)>3 else 2],1.6,1.33,1.7)]):
    save(f'sfx/call_woman_{i+1}',make_call(c,p1,p2,s))
# laughs: real laughs (wordless already), cleaned
la=load('/tmp/snd/raw2/cm/72842_lonemonk_approx-800-laugh-1.wav',1)[:,0][int(.3*SR):int(1.5*SR)]
lb=load('/tmp/snd/raw2/cm/Short_clip_of_girl_laughing.wav',1)[:,0][int(.3*SR):int(1.2*SR)]
save('sfx/laugh_1',norm(outdoor(env_fade(hp(la[:,None],120)[:,0],.01,.2),.15))); save('sfx/laugh_2',norm(outdoor(env_fade(hp(lb[:,None],150)[:,0],.01,.2),.15)))
# tribe murmur bed: crowd recording cut to syllable grains, shuffled, some reversed, 7 overlapping voices, distant
cr=load('/tmp/snd/raw/oga/crowd-shoutingspeaking-ambience/crowd_shouting.ogg',1)[:,0]
T=78; n=T*SR; bed=np.zeros((n,2))
for layer in range(7):
    src=rb(cr,1.0,2**(R.uniform(-2.5,2.5)/12)); pos=0; lay=np.zeros(n)
    while pos<n:
        L=int(R.uniform(.08,.25)*SR); s=R.integers(0,len(src)-L); gr=src[s:s+L]*np.hanning(L)
        if R.random()<.35: gr=gr[::-1]
        if pos+L<n: lay[pos:pos+L]+=gr
        pos+=int(L*R.uniform(.55,.8)) + (int(R.uniform(.3,1.6)*SR) if R.random()<.12 else 0)
    pan=R.uniform(-.7,.7); g=R.uniform(.5,1)
    bed[:,0]+=lay*g*(1-pan)/2; bed[:,1]+=lay*g*(1+pan)/2
bed=lp(bed,1800); bed=hp(bed,140)
# a few laughs and far calls inside the bed
gg=load('/tmp/snd/raw2/oga/group-giggling/group_giggling.ogg',1)[:,0]
for at,x,g in [(9,la,.5),(23,gg[:int(1.8*SR)],.35),(37,lb,.35),(52,gg[int(2*SR):int(4.6*SR)],.3),(66,la,.45)]:
    a=int(at*SR); x=lp(x[:,None],2500)[:,0]; p=R.uniform(-.5,.5); bed[a:a+len(x),0]+=x*g*(1-p)/2*2; bed[a:a+len(x),1]+=x*g*(1+p)/2*2
import soundfile as sf2
for at,k in [(30,1),(59,2)]:
    c,_=sf2.read(O+f'sfx/call_{"man" if k==1 else "woman"}_{k}.wav'); c=lp(c[:,None],2000)[:,0]*.25; a=int(at*SR); bed[a:a+len(c)]+=c[:,None]
# children far: giggling high voices, quieter, more distant
ch=lp(rb(gg,0.9,1.15)[:,None],1500)[:,0]*.18
for at in (16,44,71):
    a=int(at*SR); e=min(n,a+len(ch)); bed[a:e,1]+=ch[:e-a]; bed[a:e,0]+=ch[:e-a]*.5
f=int(2*SR); bed[:f]*=np.linspace(0,1,f)[:,None]; bed[-f:]*=np.linspace(1,0,f)[:,None]
import pyloudnorm as pl; L=pl.Meter(SR).integrated_loudness(bed); bed*=10**((-22-L)/20); pk=np.abs(bed).max()
if pk>10**(-1/20): bed*=10**(-1/20)/pk
sf.write(O+'amb/tribe_murmur.wav',bed,SR,subtype='PCM_16'); print('tribe_murmur',round(pl.Meter(SR).integrated_loudness(bed),1))
