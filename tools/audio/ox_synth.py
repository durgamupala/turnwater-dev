# Own synthesis of ox lows (replaces a doubtful-licence recording). Source-filter: harmonic glottal source on a
# rising/falling f0 with jitter + subharmonic roughness, through time-varying formants (closed "m" opening to "oo-aa").
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
SR=48000
def res(f,F,B): return 1/np.sqrt(1+((f**2-F**2)/(f*B+1e-9))**2)
def ox(seed,dur,f0b,openT,vowF1,rough):
    R=np.random.default_rng(seed); n=int(dur*SR); t=np.arange(n)/SR; u=t/dur
    f0=f0b*(0.72+0.4*np.clip(u/0.18,0,1)-0.32*np.clip((u-0.6)/0.4,0,1)**1.5)
    f0*=1+0.012*np.sin(2*np.pi*5.2*t)+0.006*np.convolve(R.standard_normal(n),np.ones(800)/800,'same')*8
    ph=2*np.pi*np.cumsum(f0)/SR; K=int(4200/f0b)
    op=np.clip((t-openT*dur)/(0.25*dur),0,1)   # mouth opening 0..1
    F1=260+(vowF1-260)*op; F2=850+300*op; F3=2300+150*op; nas=1-0.85*op
    hop=64; out=np.zeros(n)
    for k in range(1,K):
        fk=k*f0; idx=np.arange(0,n,hop); f=fk[idx]
        env=(res(f,F1[idx],90)+0.55*res(f,F2[idx],130)+0.25*res(f,F3[idx],200)+nas[idx]*1.6*res(f,240,60))/(k**1.1)
        env=np.interp(np.arange(n),idx,env); out+=env*np.sin(k*ph+R.uniform(0,6.28))
    sub=np.sin(ph/2)*rough*np.clip((u-0.55)/0.2,0,1)*out.std()*2   # creaky end
    out=out*(1+0.35*rough*np.sin(ph/2)*np.clip((u-0.5)/0.2,0,1))+sub*0.3
    br=sosfilt(butter(2,[300,2200],'band',fs=SR,output='sos'),R.standard_normal(n))*out.std()*0.25
    amp=np.clip(t/0.08,0,1)*np.clip((dur-t)/0.35,0,1)**1.3*(0.85+0.15*np.sin(np.pi*u))
    y=(out+br)*amp
    ir=R.standard_normal(int(.5*SR))*np.exp(-np.arange(int(.5*SR))/SR*12); ir[:int(.012*SR)]=0; ir/=np.sqrt((ir**2).sum())
    y=np.concatenate([y,np.zeros(len(ir)-1)])+fftconvolve(y,ir)*0.18
    y=sosfilt(butter(2,55,'high',fs=SR,output='sos'),y); return y/np.abs(y).max()*10**(-1/20)
O='/tmp/snd/out2/sfx/'
for i,(s,d,f,o,v,r) in enumerate([(1,1.9,108,.12,620,.5),(2,2.4,96,.18,560,.7),(3,1.5,118,.1,680,.4),(4,2.1,90,.15,600,.8)]):
    sf.write(O+f'ox_{i+1}.wav',ox(s,d,f,o,v,r),SR,subtype='PCM_16'); print('ox',i+1,d)
