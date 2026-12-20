# Original Turnwater main theme + menu loop: MIDI per stem (mido) -> FluidSynth (FluidR3_GM, MIT) -> own synth layers + hall reverb -> master.
import mido, numpy as np, subprocess, soundfile as sf, sys, os, random
from scipy.signal import fftconvolve, butter, sosfilt
SR=48000; SF2='/usr/share/sounds/sf2/FluidR3_GM.sf2'
N={'C':0,'C#':1,'Db':1,'D':2,'Eb':3,'E':4,'F':5,'F#':6,'G':7,'Ab':8,'A':9,'Bb':10,'B':11}
TR=0
def m(s):
    s=s.strip(); o=int(s[-1]); return 12*(o+1)+N[s[:-1]]+TR
CH={'Dm':['D3','F3','A3','D4'],'Bb':['D3','F3','Bb3','D4'],'F':['C3','F3','A3','C4'],'C':['C3','E3','G3','C4'],
    'Gm':['D3','G3','Bb3','D4'],'A':['C#3','E3','A3','C#4'],'Asus':['D3','E3','A3','D4']}
ROOT={'Dm':'D2','Bb':'Bb1','F':'F2','C':'C2','Gm':'G1','A':'A1','Asus':'A1'}
ARP={'Dm':['D4','A4','E5','F5','A4','D5','E5','A4'],'Bb':['Bb3','F4','C5','D5','F4','Bb4','C5','F4'],
     'F':['F3','C4','G4','A4','C4','F4','G4','C4'],'C':['C4','G4','D5','E5','G4','C5','D5','G4'],
     'Gm':['G3','D4','A4','Bb4','D4','G4','A4','D4'],'A':['A3','E4','A4','C#5','E4','A4','C#5','E4'],'Asus':['A3','E4','A4','D5','E4','A4','D5','E4']}
HARM=['Dm','Dm','Bb','Bb','F','F','C','C',      'Dm','Bb','F','C','Dm','Bb','Gm','A',
      'Bb','F','C','Dm','Bb','F','Gm','Dm',      'Dm','Bb','F','C','Gm','Bb','Asus','A']
MEL_A=[('D4',2),('A4',2), ('Bb4',1.5),('A4',.5),('G4',1),('F4',1), ('A4',2),('G4',1),('F4',1), ('G4',3),('E4',1),
       ('D4',2),('A4',2), ('D5',1.5),('C5',.5),('Bb4',1),('A4',1), ('G4',1),('Bb4',1),('D5',2), ('C#5',2),('A4',2)]
MEL_B=[('D5',2),('F5',2), ('F5',1.5),('E5',.5),('C5',2), ('E5',1),('G5',1),('E5',1),('C5',1), ('D5',3),('A4',1),
       ('D5',1),('F5',1),('Bb5',2), ('A5',2),('G5',1),('F5',1), ('G5',1),('F5',1),('E5',2), ('D5',4)]
MEL_C=[('D5',2),('A5',2), ('Bb5',1.5),('A5',.5),('G5',1),('F5',1), ('A5',3),('F5',1), ('G5',2),('E5',2),
       ('G4',1),('Bb4',1),('D5',2), ('F5',1.5),('D5',.5),('Bb4',2), ('A4',2),('E5',2), ('C#5',4)]
class Song:
    def __init__(s,bpm,beats_total): s.bpm=bpm; s.tr={}; s.tpq=480
    def ev(s,stem,prog,t,dur,note,vel,ch=0):
        s.tr.setdefault(stem,(prog,ch,[]))[2].append((t,dur,note,vel))
    def cc(s,stem,t,val): s.tr.setdefault(stem+'#cc',[None,None,[]])[2].append((t,val))
    def write(s,stem,path):
        prog,ch,notes=s.tr[stem]; mf=mido.MidiFile(ticks_per_beat=s.tpq); t=mido.MidiTrack(); mf.tracks.append(t)
        t.append(mido.MetaMessage('set_tempo',tempo=mido.bpm2tempo(s.bpm)))
        evs=[(0,mido.Message('program_change',channel=ch,program=prog)),(0,mido.Message('control_change',channel=ch,control=91,value=0)),(0,mido.Message('control_change',channel=ch,control=93,value=0))]
        for (tt,d,n,v) in notes:
            a=int(tt*s.tpq); b=int((tt+d)*s.tpq)
            evs.append((a,mido.Message('note_on',channel=ch,note=n,velocity=max(1,min(127,int(v))))))
            evs.append((b,mido.Message('note_off',channel=ch,note=n,velocity=0)))
        for (tt,val) in s.tr.get(stem+'#cc',[0,0,[]])[2]:
            evs.append((int(tt*s.tpq),mido.Message('control_change',channel=ch,control=11,value=int(val))))
        evs.sort(key=lambda e:(e[0], 0 if e[1].type=='note_off' else 1)); last=0
        for a,msg in evs: msg.time=a-last; last=a; t.append(msg)
        mf.save(path)
def hum(v,r=6): return v+random.uniform(-r,r)
def mel(song,stem,prog,start_bar,line,vel,oct=0,leg=1.0,ch=0):
    t=start_bar*4
    for n,d in line:
        song.ev(stem,prog,t,d*leg,m(n)+12*oct,hum(vel+ (8 if d>=2 else 0)),ch); t+=d
def swell(song,stem,b0,b1,lo,hi,step=0.25):
    T0,T1=b0*4,b1*4; t=T0
    while t<=T1:
        x=(t-T0)/(T1-T0); song.cc(stem,t,lo+(hi-lo)*np.sin(np.pi*x/1.0 if False else x*np.pi/2)); t+=step
CUES={'root':dict(tr=2,bpm=66),'lesson':dict(tr=5,bpm=58),'spark':dict(tr=-2,bpm=84)}
def build_cue(kind):
    global TR; c=CUES[kind]; TR=c['tr']; random.seed(11); S=Song(c['bpm'],0)
    for b,h in enumerate(HARM):
        t=b*4; sec=b//8
        if kind=='root':   # wonder: harp ostinato, low strings, solo cello then flute take the theme, no drums
            S.ev('low',48,t,4,m(ROOT[h]),hum([50,60,70,56][sec]),0)
            if sec>0:
                for n in CH[h]: S.ev('pad',49,t,4,m(n)+12,hum([0,52,62,50][sec]),1)
            for i,n in enumerate(ARP[h]): S.ev('arp',46,t+i*0.5,0.9,m(n),hum(56-(0 if i%4==0 else 8)),2)
        elif kind=='lesson':   # intimacy: celesta + soft strings, piano carries the line
            for n in CH[h]: S.ev('pad',49,t,4,m(n)+12,hum([42,50,56,44][sec]),1)
            S.ev('low',48,t,4,m(ROOT[h])+12,hum(44),0)
            for i,n in enumerate(ARP[h][::2]): S.ev('arp',8,t+i,1.8,m(n)+12,hum(46),2)
        else:   # spark: storm tension: driving cello ostinato, timpani, choir and horns
            for i in range(8): S.ev('ost',42,t+i*.5,.42,m(ROOT[h])+12,hum(92 if i%2==0 else 72),3)
            S.ev('low',48,t,4,m(ROOT[h]),hum([70,82,98,80][sec]),0)
            for n in CH[h]: S.ev('pad',49,t,4,m(n)+12,hum([56,70,92,66][sec]),1)
            tn=m(ROOT[h])+12 if ROOT[h][-1]=='1' else m(ROOT[h])
            S.ev('timp',47,t,1,tn,hum(90 if sec else 70),4); S.ev('timp',47,t+2,1,tn,hum(76),4)
            if sec>=1: S.ev('timp',47,t+3.5,.5,tn,hum(84),4)
            if sec>=2:
                for n in CH[h][1:]: S.ev('choir',52,t,4,m(n)+12,hum(64),10)
    if kind=='root':
        mel(S,'cello',42,8,MEL_A,80,leg=1.0,ch=6); mel(S,'flute',73,16,MEL_B,66,oct=-1,leg=.98,ch=5); mel(S,'flute',73,24,MEL_C,58,oct=-1,leg=.98,ch=5)
    elif kind=='lesson':
        mel(S,'piano',0,0,MEL_A,60,leg=1.0,ch=11); mel(S,'piano',0,16,MEL_B,60,oct=-1,leg=1.0,ch=11); mel(S,'cello',42,24,MEL_C,64,oct=-1,leg=1.0,ch=6)
    else:
        mel(S,'horn',60,8,MEL_A,92,leg=.95,ch=6); mel(S,'lead',48,16,MEL_B,104,leg=1.0,ch=7); mel(S,'horn',60,16,MEL_B,98,oct=-1,leg=.95,ch=6)
    for b0 in (0,8,16,24): swell(S,'pad',b0,b0+2,50,110); swell(S,'low',b0,b0+2,56,112)
    return S
def build(kind):
    if kind in CUES: return build_cue(kind)
    random.seed(7); bpm=72 if kind=='theme' else 62
    S=Song(bpm,len(HARM)*4)
    for b,h in enumerate(HARM):
        t=b*4; sec=b//8
        # low strings (contrabass/cello ens) root
        lv=[60,72,96,62][sec] if kind=='theme' else [55,62,70,55][sec]
        S.ev('low',48,t,4,m(ROOT[h]),hum(lv),0); S.ev('low',48,t,4,m(ROOT[h])+12,hum(lv-10),0)
        # mid string pad
        pv=[50,66,92,58][sec] if kind=='theme' else [48,58,66,52][sec]
        if not(kind=='theme' and sec==0 and b<2):
            for n in CH[h]: S.ev('pad',49,t,4,m(n)+12,hum(pv),1)
        # harp/celesta ostinato
        if kind=='theme' or True:
            av=[58,56,62,48][sec]
            prog=46 if not(kind=='menu' and sec in (1,3)) else 8
            for i,n in enumerate(ARP[h]):
                if kind=='theme' and sec==2 and i%2: continue
                S.ev('arp',prog,t+i*0.5,0.9,m(n),hum(av-(0 if i%4==0 else 8)),2)
        # cello 8th ostinato in climax
        if kind=='theme' and sec==2:
            for i in range(8): S.ev('ost',42,t+i*.5,.42,m(ROOT[h])+12,hum(88 if i%2==0 else 70),3)
        # timpani
        if kind=='theme' and sec in (1,2):
            S.ev('timp',47,t,1.5,m(ROOT[h])+12 if ROOT[h][-1]=='1' else m(ROOT[h]),hum(70 if sec==1 else 100),4)
            if sec==2: S.ev('timp',47,t+2.5,.5,m(ROOT[h])+12 if ROOT[h][-1]=='1' else m(ROOT[h]),hum(80),4); S.ev('timp',47,t+3,.5,m(ROOT[h])+12 if ROOT[h][-1]=='1' else m(ROOT[h]),hum(86),4)
    if kind=='theme':
        # intro fragment on flute bars 4-7
        mel(S,'flute',73,4,[('D5',2),('A5',2),('Bb5',1.5),('A5',.5),('G5',2),('A5',4),('E5',4)],60,leg=.98,ch=5)
        mel(S,'horn',60,8,MEL_A,82,leg=.97,ch=6)
        mel(S,'lead',48,16,MEL_B,100,leg=1.0,ch=7); mel(S,'lead2',40,16,MEL_B,84,oct=-1,leg=1.0,ch=8)
        mel(S,'horn',60,16,MEL_B,92,oct=-1,leg=.97,ch=6)
        mel(S,'choir',52,16,[(n,d) for n,d in MEL_B],70,oct=-1,leg=1.0,ch=9 if False else 10)
        mel(S,'piano',0,24,MEL_C,64,leg=1.0,ch=11)
        for b0,b1 in ((0,8),(8,16),(16,24),(24,32)):
            swell(S,'pad',b0,b0+2,40,110); swell(S,'low',b0,b0+2,50,115)
        swell(S,'lead',16,18,60,127)
        for st in ('pad','low','lead','lead2'): swell(S,st,23,24,118,64)
        swell(S,'pad',24,26,64,96)
    else:
        mel(S,'piano',0,8,MEL_A,62,leg=1.0,ch=11)
        mel(S,'flute',73,16,MEL_B,52,oct=-1,leg=.98,ch=5)
        mel(S,'piano',0,24,MEL_C,58,oct=-1,leg=1.0,ch=11)
        for b0 in (0,8,16,24): swell(S,'pad',b0,b0+3,45,100)
    return S
def render(mid,wav):
    subprocess.run(['fluidsynth','-ni','-q','-g','0.6','-r',str(SR),'-o','synth.reverb.active=0','-o','synth.chorus.active=0','-F',wav,SF2,mid],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    x,_=sf.read(wav,always_2d=True); return x
def hall_ir(rt=3.4,pre=0.025,seed=3):
    r=np.random.default_rng(seed); n=int(SR*rt*1.2); t=np.arange(n)/SR
    ir=np.zeros((n,2))
    for c in range(2):
        w=r.standard_normal(n)*np.exp(-6.9*t/rt)
        # darker with time: split into bands with faster HF decay
        sos=butter(2,3500,'low',fs=SR,output='sos'); lo=sosfilt(sos,w); hi=w-lo
        ir[:,c]=lo+hi*np.exp(-6.9*t/(rt*0.35))
    ir[:int(pre*SR)]=0; ir/=np.sqrt((ir**2).sum()); return ir
def verb(x,ir,wet):
    y=np.stack([fftconvolve(x.mean(1)*0+x[:,c],ir[:,c])[:len(x)+len(ir)] for c in range(2)],1)
    pad=np.zeros((len(y),2)); pad[:len(x)]=x; return pad*(1-wet*0.35)+y*wet
def pad_synth(harm,bpm,secs,level):
    # warm detuned-saw pad (own synthesis) following the harmony
    bl=4*60/bpm; n=int(len(harm)*bl*SR)+SR*6; out=np.zeros((n,2))
    for b,h in enumerate(harm):
        s0=int(b*bl*SR); L=int(bl*SR*1.5); t=np.arange(L)/SR
        env=np.minimum(1,t/(bl*0.5))*np.minimum(1,(L/SR-t)/(bl*0.5))
        for nn in CH[h][1:]:
            f=440*2**((m(nn)+12-69)/12)
            for c,det in enumerate((-0.07,0.07)):
                ph=2*np.pi*f*(1+det/12)*t; sw=np.zeros(L)
                for k in range(1,14): sw+=np.sin(k*ph+0.3*k)/k
                out[s0:s0+L,c]+=sw*env*level
    sos=butter(2,1400,'low',fs=SR,output='sos'); return sosfilt(sos,out,axis=0)
def boom(at,total,gain=0.9):
    out=np.zeros((total,2)); L=int(4.5*SR); t=np.arange(L)/SR
    f=38+30*np.exp(-t*3); ph=2*np.pi*np.cumsum(f)/SR; s=np.sin(ph)*np.exp(-t*1.1)
    nz=np.random.default_rng(1).standard_normal(L)*np.exp(-t*7); nz=sosfilt(butter(2,900,'low',fs=SR,output='sos'),nz)
    v=(s+0.5*nz)*gain; a=int(at*SR); e=min(total,a+L); out[a:e]+= v[:e-a,None]; return out
def riser(end,total,dur=3.2,gain=.25):
    out=np.zeros((total,2)); L=int(dur*SR); t=np.arange(L)/SR; r=np.random.default_rng(5)
    w=r.standard_normal((L,2)); env=(t/dur)**2.5
    # sweep a bandpass up with simple one-pole chain approximations
    y=np.zeros_like(w); seg=SR//20
    for i in range(0,L,seg):
        fc=300+6000*(i/L)**2; sos=butter(2,[fc*0.7,fc*1.4],'band',fs=SR,output='sos'); y[i:i+seg]=sosfilt(sos,w[i:i+seg],axis=0)
    y*=env[:,None]*gain*4; a=int(end*SR)-L; out[a:a+L]+=y; return out
def lufs(x):
    import pyloudnorm as pl; return pl.Meter(SR).integrated_loudness(x)
def master(x,target):
    import pyloudnorm as pl
    x=x-x.mean(0); g=10**((target-lufs(x))/20); x=x*g
    # soft clip limiter to -1 dBTP-ish
    lim=10**(-1.5/20); x=np.tanh(x/lim)*lim; return x
def main(kind):
    os.chdir('/tmp/mus'); S=build(kind); ir=hall_ir(3.6 if kind=='theme' else 3.0)
    stems={}; bl=4*60/S.bpm; total=int(len(HARM)*bl*SR)+SR*7
    WET={'cello':.45,'low':.35,'pad':.45,'arp':.55,'ost':.3,'timp':.4,'flute':.6,'horn':.5,'lead':.5,'lead2':.45,'choir':.65,'piano':.5}
    GAIN={'cello':1.1,'low':1.0,'pad':.75,'arp':.6,'ost':.55,'timp':.9,'flute':.7,'horn':.9,'lead':.85,'lead2':.6,'choir':.55,'piano':2.4}
    if kind=='menu': GAIN.update(arp=.45,pad=.7,piano=2.6,flute=1.1)
    if kind=='lesson': GAIN.update(pad=.45,arp=1.0,piano=2.8,cello=1.3)
    if kind=='root': GAIN.update(pad=.55,flute=.9,cello=1.2)
    mix=np.zeros((total,2))
    for stem in [k for k in S.tr if not k.endswith('#cc')]:
        S.write(stem,f'{kind}_{stem}.mid'); x=render(f'{kind}_{stem}.mid',f'{kind}_{stem}.wav')
        y=verb(x,ir,WET.get(stem,.4)); L=min(total,len(y)); mix[:L]+=y[:L]*GAIN.get(stem,.7)
    ps=pad_synth(HARM,S.bpm,0,0.012 if kind=='theme' else 0.010); ps=verb(ps,ir,.5); L=min(total,len(ps)); mix[:L]+=ps[:L]
    if kind=='spark': mix+=boom(8*bl,total,.6)+boom(16*bl,total,.9)
    if kind=='theme':
        mix+=boom(8*bl,total,.5)+boom(16*bl,total,1.0)+boom(24*bl,total,.35)+riser(16*bl,total,gain=.06)
    loopend=int(len(HARM)*bl*SR)
    # loop: fold the reverb tail past the loop end back onto the start, so the file loops seamlessly at loopend
    tail=mix[loopend:]; mix=mix[:loopend].copy(); mix[:len(tail)]+=tail
    out=master(mix,{'theme':-16,'spark':-17}.get(kind,-19))
    sf.write(f'/tmp/mus/{kind}.wav',out,SR,subtype='PCM_16'); print(kind,len(out)/SR,'s',round(lufs(out),1),'LUFS peak',round(20*np.log10(abs(out).max()),2))
if __name__=='__main__': main(sys.argv[1])
