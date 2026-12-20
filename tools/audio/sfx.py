import sys; sys.path.insert(0,'/tmp/snd/scripts')
from lib import *
from scipy.signal import resample
R='/tmp/snd/raw/oga/'; O='/tmp/snd/out/sfx/'
def mono(x): return x.mean(1)[:,None]
def env_end(x,maxlen,f=0.3):
    x=x[:int(maxlen*SR)].copy(); k=int(f*SR); x[-k:]*=np.linspace(1,0,k)[:,None]**2; return x
def start_at_onset(x,pre=0.01,rel=-30):
    e=np.abs(x).max(1); pk=e.max(); i=np.argmax(e>pk*db(rel)); return x[max(0,i-int(pre*SR)):]
def reverb(x,t60=2.5,wet=0.3,seed=3):
    rng=np.random.default_rng(seed); n=int(t60*SR); tt=np.arange(n)/SR
    ir=rng.standard_normal((n,2))*np.exp(-6.9*tt/t60)[:,None]; ir=lp(ir,4000); ir/=np.sqrt((ir**2).sum(0))
    from scipy.signal import fftconvolve
    y=np.stack([fftconvolve(x[:,c],ir[:,c]) for c in range(2)],1)
    out=np.zeros_like(y); out[:len(x)]+=x*(1-wet); out+=y*wet*3; return out
# thunder close: rain-thunder strike (19.5 s on) 8 s, crack emphasised
rt=load(R+'rain-long-thunder/rain-thunder.ogg')
x0=seg(rt,17.0,32); e=np.convolve(np.abs(hp(x0,40)).max(1),np.ones(480)/480,'same'); j=np.argmax(e>np.median(e[:SR])*6); tc=x0[max(0,j-int(0.35*SR)):]
print('thunder onset',17+j/SR)
tc=hp(tc,25); crack=hp(tc[:int(0.5*SR)],1500)
tc[:len(crack)]+=crack*0.6
write(O+'thunder_close.wav',peaknorm(env_end(tc,8.0,1.5)))
# thunder far: thunder_01 low-passed + reverb tail
t1=load(R+'100-cc0-sfx-2/z/sfx100v2_thunder_01.ogg')
tf=reverb(lp(hp(t1,25),700),3.0,0.35)
write(O+'thunder_far.wav',peaknorm(env_end(fade(tf,0.3,0.01),8.0,2.0)))
# flint strikes: stones knocks + rock hit (stone on stone) - first hit only, bright
for i in range(3):
    s=load(R+f'100-cc0-sfx-2/z/sfx100v2_stones_0{i+1}.ogg')
    s=start_at_onset(hp(s,400),0.003)
    rh=hp(load(R+'75-cc0-breaking-falling-hit-sfx/z/bfh1_rock_hit_01.ogg'),900)
    n=int(0.22*SR); y=np.zeros((n,2)); y[:min(n,len(s))]+=s[:n]/np.abs(s).max(); y[:min(n,len(rh))]+=0.5*rh[:n]/np.abs(rh).max()
    y=y[:int(0.14*SR)]; y=np.concatenate([y,y[-1:]*0]); 
    k=int(0.09*SR); y[-k:]*=np.linspace(1,0,k)[:,None]**3
    write(O+f'flint_{i+1}.wav',peaknorm(y))
# fire ignite: match/flare flare + catching flame + fire bed swell
ig=load(R+'flare-ignition/ignition.flac'); fl=load(R+'catching-fire/flame.ogg'); fb=hp(load(R+'fireplace-sound-loop/fire.wav'),60)
n=int(3.0*SR); y=np.zeros((n,2))
y[:len(ig)]+=ig/np.abs(ig).max()*0.8
i=int(0.25*SR); y[i:i+len(fl)]+=fl/np.abs(fl).max()*0.9
b=seg(fb,5,8)[:n-i]; ramp=np.clip(np.linspace(0,1.6,len(b)),0,1)[:,None]; y[i:i+len(b)]+=b/np.abs(b).max()*0.7*ramp
write(O+'fire_ignite.wav',peaknorm(env_end(y,3.0,0.8)))
# tram: wheel rolling + motor hum + whine
roll=load(R+'30-cc0-sfx-loops/z/rolling.ogg'); mach=load(R+'100-cc0-sfx-2/z/sfx100v2_loop_machine_01.ogg'); wh=load(R+'30-cc0-sfx-loops/z/machine_03.ogg')
N=int(10*SR)
loop=mix(N,(lufs(lp(roll,3000),-22),0),(lufs(lp(mach,1200),-26),0),(lufs(bp(wh,600,3000),-34),0))
write(O+'tram_loop.wav',peaknorm(fade(loop,0.5,0.5)))
# pass-by: 8 s, distance envelope, doppler pitch drop, pan L->R
n=int(8*SR); t=np.arange(n)/SR; tc0=4.0; v=12.0; d=np.sqrt(4.0**2+(v*(t-tc0))**2)
src=mix(int(9*SR),(lufs(lp(roll,3500),-22),0),(lufs(lp(mach,1500),-26),0),(lufs(bp(wh,600,3000),-32),0))
c=343.0; rate=1/(1+ (v*(t-tc0)/d)*v/c)  # doppler factor
pos=np.cumsum(rate)/1.0; pos=pos-pos[0]; idx=np.clip(pos.astype(int),0,len(src)-1)
y=src[idx]*(4.0/d)[:,None]
y=lp(y,2500)*0.4+y*0.6
pan=np.clip((t-tc0)/3,-1,1); y[:,0]*=np.sqrt((1-pan)/2)*1.2+0.2; y[:,1]*=np.sqrt((1+pan)/2)*1.2+0.2
write(O+'tram_pass.wav',peaknorm(fade(y,0.3,0.6)))
# splash
sp=load(R+'40-cc0-water-splash-slime-sfx/z/splash_01.ogg')
write(O+'splash.wav',peaknorm(env_end(start_at_onset(sp),1.4,0.3)))
# gust: strongest 4 s from storm arwen
st=hp(load(R+'storm-arwen-2022/storm_arwen_2022.flac'),45)
w=int(4*SR); e=np.convolve((st**2).mean(1),np.ones(SR)/SR,'valid'); i=int(np.argmax(e[:len(e)-w]))-int(1.5*SR); i=max(0,i)
g=st[i:i+w]; g=g*np.sin(np.linspace(0,np.pi,w))[:,None]**0.8
write(O+'gust.wav',peaknorm(g))
