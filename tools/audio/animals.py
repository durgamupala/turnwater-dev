import sys; sys.path.insert(0,'/tmp/snd/scripts'); sys.path.insert(0,'/tmp/snd/scripts2')
from lib import *
import soundfile as sf, subprocess, pyloudnorm as pl
from scipy.signal import fftconvolve
R=np.random.default_rng(7); O='/tmp/snd/out2/'; C='/tmp/snd/raw2/cm/'
def rb(x,tempo=1.0,pitch=1.0):
    sf.write('/tmp/enc/rb_in.wav',x,SR); subprocess.run(['ffmpeg','-y','-v','error','-i','/tmp/enc/rb_in.wav','-af',f'rubberband=tempo={tempo}:pitch={pitch}','/tmp/enc/rb_out.wav'],check=True)
    y,_=sf.read('/tmp/enc/rb_out.wav',always_2d=True); return y[:,0] if x.ndim==1 else y
def cut(x,a,b,pre=.03,post=.25):
    y=x[max(0,int((a-pre)*SR)):int((b+post)*SR)].copy(); n=int(.015*SR); y[:n]*=np.linspace(0,1,n); n=int(post*SR); y[-n:]*=np.linspace(1,0,n)**2; return y
def clean(x,hpf=90): return hp(x[:,None],hpf)[:,0]
def norm(x,db=-1.0): return x/np.abs(x).max()*10**(db/20)
def save(n,x): sf.write(O+n+'.wav',x,SR,subtype='PCM_16'); print(n,round(len(x)/SR,2))
m=lambda f: load(C+f,1)[:,0]
# goats (PD recording)
g=m('Herd_of_goats_bleating.ogg')
for i,(a,b) in enumerate([(2.59,3.45),(0.91,2.07),(13.52,14.51),(24.5,25.48)]): save(f'sfx/goat_{i+1}',norm(clean(cut(g,a,b),150)))
# oxen: the public-domain single moo, lowered and stretched into 4 distinct lows (an ox is bigger/deeper than a cow)
cow=m('Sound_Ideas%2C_COW_-_SINGLE_MOO%2C_ANIMAL_02.wav'); cow=cut(cow,0.51,2.76,.05,.5)
for i,(p,t) in enumerate([(0.82,0.95),(0.74,0.85),(0.89,1.1),(0.78,0.8)]): save(f'sfx/ox_{i+1}',norm(clean(rb(cow,t,p),45)))
# horses: CC BY 4.0 research recordings (PLOS One / Sci Rep) + PD whinny
h1=m('Mares-Prefer-the-Voices-of-Highly-Fertile-Stallions-pone.0118468.s003.oga'); h2=m('Segregation-of-information-about-emotional-arousal-and-valence-in-horse-whinnies-srep09989-s3.oga')
h3=m('Mares-Prefer-the-Voices-of-Highly-Fertile-Stallions-pone.0118468.s004.oga'); h4=m('Wiehern.ogg')
save('sfx/horse_1',norm(clean(cut(h1,0.63,3.1)))); save('sfx/horse_2',norm(clean(cut(h2,0.11,3.3)))); save('sfx/horse_3',norm(clean(cut(h3,0.8,2.65)))); save('sfx/horse_4',norm(clean(cut(h4,0.1,1.6))))
# herd hooves: several trotting animals on soft ground (CC0 trot, layered, detuned, low-passed for turf)
tr=load('/tmp/snd/raw2/oga/horse-trotting/Trot.ogg',1)[:,0]; n=26*SR; hv=np.zeros((n,2))
for k in range(6):
    y=rb(tr,R.uniform(.55,.8),R.uniform(.8,1.1)); y=extend(np.stack([y,y],1),26,1.5,R)[:,0]; y=np.roll(y,R.integers(0,n))
    p=R.uniform(-.8,.8); g=R.uniform(.4,1); hv[:,0]+=y*g*(1-p)/2; hv[:,1]+=y*g*(1+p)/2
hv=lp(hv,1400); hv=hp(hv,50); f=int(1.5*SR); hv[:f]*=np.linspace(0,1,f)[:,None]; hv[-f:]*=np.linspace(1,0,f)[:,None]
hv=hv/np.abs(hv).max()*10**(-1/20); sf.write(O+'sfx/herd_hooves.wav',hv,SR,subtype='PCM_16'); print('herd_hooves',26)
# herd bed: PD sheep field (summer air + flock), distant goats/oxen/horse calls, slow hoof shuffles
T=78; n=T*SR; sh=load(C+'Corner_of_a_sheep_field_in_summer.ogg',2); bed=extend(sh,T,3.0,R)
def far(x,d=1.0): y=lp(x[:,None],2600/d)[:,0]; ir=R.standard_normal(int(.7*SR))*np.exp(-np.arange(int(.7*SR))/SR*9); ir/=np.sqrt((ir**2).sum()); return fftconvolve(y,ir)[:len(y)+len(ir)]*.6+np.pad(y,(0,len(ir)-1))*.5
evs=[(6,'goat_1',.25),(14,'ox_1',.35),(21,'goat_3',.2),(29,'horse_4',.15),(35,'ox_3',.3),(43,'goat_2',.22),(50,'ox_2',.28),(58,'goat_4',.2),(64,'horse_3',.12),(70,'ox_4',.3)]
for at,nm,gn in evs:
    x,_=sf.read(O+'sfx/'+nm+'.wav'); y=far(x); a=int(at*SR); p=R.uniform(-.7,.7); e=min(n,a+len(y))
    bed[a:e,0]+=y[:e-a]*gn*(1-p); bed[a:e,1]+=y[:e-a]*gn*(1+p)
hs=extend(hv,T,1.5,R)*10**(-22/20); bed+=hs
f=2*SR; bed[:f]*=np.linspace(0,1,f)[:,None]; bed[-f:]*=np.linspace(1,0,f)[:,None]
L=pl.Meter(SR).integrated_loudness(bed); bed*=10**((-20-L)/20); pk=np.abs(bed).max()
if pk>10**(-1/20): bed*=10**(-1/20)/pk
sf.write(O+'amb/herd.wav',bed,SR,subtype='PCM_16'); print('herd',round(pl.Meter(SR).integrated_loudness(bed),1))
