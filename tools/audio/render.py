# Orchestral render of the Turnwater cues: score from /tmp/mus/compose.py (original), instruments = CC0 VSCO-2-CE
# recordings (strings, horns, low brass, piano, timpani) via sampler.py; harp/celesta/flute stay FluidR3_GM (MIT).
import sys, numpy as np, soundfile as sf, os, random
sys.path.insert(0,'/tmp/mus'); sys.path.insert(0,'/tmp/smp')
import compose as C
from sampler import Inst, SR
from scipy.signal import butter, sosfilt
I={k:Inst(k,[]) for k in ('vln','vc','vcspic','hn','tbn','tuba','pno','timp')}
def place(buf,y,at):
    a=int(at*SR); e=min(len(buf),a+len(y)); 
    if a<len(buf): buf[a:e]+=y[:e-a]
def expr(S,stem,total,bpm):
    ev=sorted(S.tr.get(stem+'#cc',[0,0,[]])[2]); env=np.ones(total)
    if not ev: return env
    ts=np.array([t*60/bpm for t,_ in ev]); vs=np.array([v/127 for _,v in ev]); x=np.arange(total)/SR
    return np.interp(x,ts,vs)**1.4
def render_stem(S,stem,inst,total,bpm,shift=0,rel=0.45,legato=1.0,vmul=1.0,lo=None,hi=None,rng=None):
    out=np.zeros((total,2),np.float32); notes=S.tr[stem][2]; bt=60/bpm
    for (t,d,n,v) in notes:
        n=n+shift
        if lo is not None and n<lo: continue
        if hi is not None and n>=hi: continue
        y=I[inst].note(n,d*bt*legato,min(1,v/127*vmul),rel=rel,rng=rng); place(out,y,t*bt+rng.uniform(0,0.012))
    return out*expr(S,stem,total,bpm)[:,None]
def fluid(S,stem,kind):
    S.write(stem,f'/tmp/smp/{kind}_{stem}.mid'); return C.render(f'/tmp/smp/{kind}_{stem}.mid',f'/tmp/smp/{kind}_{stem}.wav')
def arrange(S,kind):
    # violins' counter-line (sustained top chord tones, an octave up) in the theme's A section and the cues' middle
    rng=random.Random(3)
    span={'theme':(8,16),'root':(16,24),'spark':(8,24),'lesson':(16,24),'menu':(16,24)}.get(kind)
    if span:
        for b in range(*span):
            h=C.HARM[b]; top=C.m(C.CH[h][-1])+12; S.ev('counter',48,b*4,4,top,54,0)
            if kind in('theme','spark') and b%2==1: S.ev('counter',48,b*4+2,2,C.m(C.CH[h][-2])+24,50,0)
    # brass chorale in climaxes (trombones on chord tones, tuba on the root)
    for b,h in enumerate(C.HARM):
        if (kind=='theme' and 16<=b<24) or (kind=='spark' and b>=16):
            for nn in C.CH[h][:3]: S.ev('brass',57,b*4,4,C.m(nn),hum(84),0)
            S.ev('tuba',58,b*4,4,C.m(C.ROOT[h]),hum(86),0)
def hum(v): return v+random.uniform(-5,5)
def main(kind):
    random.seed(5); C.TR=0; S=C.build(kind); bpm=S.bpm; arrange(S,kind); rng=np.random.default_rng(1)
    bl=4*60/bpm; total=int(len(C.HARM)*bl*SR)+SR*8; ir=C.hall_ir(3.8 if kind in('theme','spark') else 3.2)
    stems={}
    for st in [k for k in S.tr if not k.endswith('#cc')]:
        if st=='pad': y=render_stem(S,st,'vln',total,bpm,lo=60,rng=rng,vmul=.9)+render_stem(S,st,'vc',total,bpm,hi=60,rng=rng,vmul=.9)
        elif st=='low': y=render_stem(S,st,'vc',total,bpm,rng=rng)+0.8*sosfilt(butter(2,400,'low',fs=SR,output='sos'),render_stem(S,st,'vc',total,bpm,shift=-12 if False else 0,rng=rng),axis=0)
        elif st in('lead','counter'): y=render_stem(S,st,'vln',total,bpm,rng=rng,legato=1.06,rel=.6)
        elif st in('lead2','cello'): y=render_stem(S,st,'vc',total,bpm,rng=rng,legato=1.06,rel=.6)
        elif st=='horn': y=render_stem(S,st,'hn',total,bpm,rng=rng,legato=1.04,rel=.5)
        elif st=='brass': y=render_stem(S,st,'tbn',total,bpm,rng=rng,rel=.6)
        elif st=='tuba': y=render_stem(S,st,'tuba',total,bpm,rng=rng,rel=.6)
        elif st=='ost': y=render_stem(S,st,'vcspic',total,bpm,rng=rng,rel=.12)
        elif st=='piano': y=render_stem(S,st,'pno',total,bpm,rng=rng,rel=1.2,legato=1.5)
        elif st=='timp': y=render_stem(S,st,'timp',total,bpm,rng=rng,rel=1.5,legato=3)
        elif st=='choir': continue
        else: y=fluid(S,st,kind); y=np.pad(y,((0,max(0,total-len(y))),(0,0)))[:total]; y=y*expr(S,st,total,bpm)[:,None]
        stems[st]=y[:total]
    WET={'pad':.42,'low':.32,'lead':.45,'counter':.55,'lead2':.4,'cello':.42,'horn':.5,'brass':.45,'tuba':.35,'ost':.28,'piano':.42,'timp':.4,'arp':.5,'flute':.55}
    # balance: each stem to a target loudness relative to the lead line (measured RMS while it plays)
    TGT={'theme':{'pad':-6,'low':-7,'lead':0,'counter':-9,'lead2':-6,'horn':-1,'brass':-7,'tuba':-9,'ost':-8,'piano':0,'timp':-6,'arp':-9,'flute':-2},
         'menu':{'pad':-7,'low':-9,'piano':0,'flute':-2,'arp':-10,'counter':-10},
         'root':{'pad':-7,'low':-8,'arp':-7,'cello':0,'flute':-1,'counter':-10},
         'lesson':{'pad':-8,'low':-10,'arp':-9,'piano':0,'cello':-1,'counter':-11},
         'spark':{'pad':-6,'low':-6,'ost':-4,'timp':-4,'horn':-1,'lead':0,'counter':-9,'brass':-5,'tuba':-7}}[kind]
    def act_rms(y):
        m=np.abs(y).max(1); on=m>m.max()*0.05; return np.sqrt((y[on]**2).mean()+1e-12)
    ref=0.1; mix=np.zeros((total+len(ir),2))
    for st,y in stems.items():
        g=10**(TGT.get(st,-8)/20)*ref/act_rms(y); v=C.verb(y*g,ir,WET.get(st,.45)); mix[:len(v)]+=v
    ps=C.pad_synth(C.HARM,bpm,0,0.004); ps=C.verb(ps,ir,.5); mix[:min(len(mix),len(ps))]+=ps[:len(mix)]
    if kind=='theme': mix[:total]+=(C.boom(8*bl,total,.15)+C.boom(16*bl,total,.3))
    if kind=='spark': mix[:total]+=C.boom(8*bl,total,.18)+C.boom(16*bl,total,.28)
    loopend=int(len(C.HARM)*bl*SR); tail=mix[loopend:]; mix=mix[:loopend].copy(); mix[:len(tail)]+=tail
    out=C.master(mix,{'theme':-16,'spark':-17}.get(kind,-19)); sf.write(f'/tmp/smp/{kind}.wav',out,SR,subtype='PCM_16')
    print(kind,round(len(out)/SR,1),'s',round(C.lufs(out),1),'LUFS')
if __name__=='__main__': main(sys.argv[1])
