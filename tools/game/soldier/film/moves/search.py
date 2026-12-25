import sys;sys.path.insert(0,'/home/user/sol/mo');sys.argv=['x']
import io,contextlib,numpy as np,pickle,time,os
import moves as m
with contextlib.redirect_stdout(io.StringIO()): m.aims()
from limp import *
from falls import tones
from multiprocessing import Pool
B=dict(DownFront=dict(a='B',leg_r=(.04,.22),leg_l=(.06,.26),back=(.1,.4),head=(.05,.3),arm=(.12,.3),calf=25,thigh=0,sp=16,sz=0,push=(0,0,.5),spin=0,blow=0,rl=.22,rr=.34),
 DownTurn=dict(a='A',leg_r=(.02,.16),leg_l=(.16,.35),back=(.12,.4),head=(.05,.3),arm=(.1,.3),calf=22,thigh=0,sp=5,sz=12,push=(-.75,0,.15),spin=110,blow=0,rl=.15,rr=.3),
 DownBack=dict(a='A',leg_r=(.05,.3),leg_l=(.08,.35),back=(.3,.5),head=(.1,.35),arm=(.06,.22),calf=26,thigh=4,sp=-12,sz=0,push=(0,0,-1.3),spin=0,blow=-40,rl=.14,rr=.3))
from falls import BEST
def spec(n,r):
    c=dict(BEST[n]); f=1.5
    for k in('leg_r','leg_l','back','head'): a,b=c[k]; c[k]=(float(np.clip(a+r.normal(0,.05*f),.01,.4)),float(np.clip(b*np.exp(r.normal(0,.35*f)),.12,.8)))
    if n=='DownTurn': c['a']=['A','B','C'][r.integers(3)]; c['push']=(-.6,0.,.1); c['calf']=30.; c['thigh']=-15.; c['leg_l']=(.06,.35); c['leg_r']=(.02,.3)
    c['arm']=(float(r.uniform(.01,.08)),float(r.uniform(.12,.3)))
    for k,q in(('calf',14),('thigh',14),('sp',8),('sz',8),('spin',45),('blow',8)): c[k]+=float(r.normal(0,q*f))
    c['push']=tuple(float(x+r.normal(0,.22*f))*(i!=1) for i,x in enumerate(c['push'])); c['rl']=float(r.uniform(.34,.6)); c['rr']=c['rl']+float(r.uniform(-.06,.06)); return c
def spec0(n,r):
    c=dict(B[n])
    for k in('leg_r','leg_l','back','head','arm'): a,b=c[k]; c[k]=(float(np.clip(a+r.normal(0,.05),.01,.4)),float(np.clip(b*np.exp(r.normal(0,.35)),.12,.8)))
    c['calf']=float(np.clip(c['calf']+r.normal(0,14),0,60)); c['thigh']=float(np.clip(c['thigh']+r.normal(0,14),-40,12)); c['sp']+=float(r.normal(0,8)); c['sz']+=float(r.normal(0,8))
    c['push']=tuple(float(x+r.normal(0,.22)) for x in c['push']); c['push']=(c['push'][0],0.,c['push'][2]); c['spin']+=float(r.normal(0,45)); c['blow']+=float(r.normal(0,8))
    c['a']=['A','B','C'][r.integers(3)]; c['rl']=float(r.uniform(.1,.3)); c['rr']=float(r.uniform(.2,.5)); return c
def run(c,dur=2.2):
    t=tones(**{k:(*c[k],.02) for k in('leg_r','leg_l','back','head','arm')})
    return drop_man(m.AIMS[c['a']]['still'],dur,t,dict(calf=(c['calf'],0,0),thigh=(c['thigh'],0,0),spine_01=(c['sp'],0,c['sz']),spine_02=(c['sp']*.8,0,c['sz'])),push=c['push'],spin=c['spin'],blow=(0,0,c['blow']),rl=c['rl'],rr=c['rr'])
def score(n,P):
    e=P[-1]; at=e.at; f=float; s=0; w={}
    H=at('Head');p=at('pelvis');ch=at('spine_03')
    L=[np.linalg.norm(at('foot'+q)-p) for q in('_l','_r')]
    w['legs']=3*max(0,.68-min(L))+4*max(0,.8-max(L)); w['trunk']=6*max(0,.7-np.linalg.norm(H-p))
    ys=[at(q)[1] for q in('hand_l','hand_r','lowerarm_l','lowerarm_r','foot_l','foot_r','calf_l','calf_r','Head','pelvis','spine_03')]
    w['high']=sum(max(0,y-.30) for y in ys)*3; w['low']=4*max(0,.09-H[1])
    fw=e.R['spine_03'][:,2][1]; w['face']=2*max(0,dict(DownFront=.75+fw,DownBack=.8-fw,DownTurn=abs(fw)-.75)[n])
    ax=(ch-p)/np.linalg.norm(ch-p); far=[np.linalg.norm(np.cross(at('hand'+q)-ch,ax)) for q in('_l','_r')]; w['arms']=2*sum(max(0,.28-x) for x in far)
    if n=='DownFront': w['turn']=0
    for i,q in enumerate(P):
        t=i/30
        if t>.5:
            for h in('hand_l','hand_r'): w['up']=w.get('up',0)+max(0,q.at(h)[1]-max(q.at('spine_03')[1],.2)-.12)*.5
        if t>.5: w['ft']=w.get('ft',0)+sum(max(0,q.at('foot'+k)[1]-.38) for k in('_l','_r'))*.4
    dn=next((i/30 for i,q in enumerate(P) if q.at('Head')[1]<.4 and q.at('pelvis')[1]<.35),3); w['time']=1.5*max(0,.7-dn)+1.5*max(0,dn-1.25); w['still']=20*np.linalg.norm(at('Head')-P[-8].at('Head'))
    for i,q in enumerate(P):
        t=i/30; g=q.rifle[:,2]
        if t>.45: w['stand']=w.get('stand',0)+max(0,abs(g[1])-.6)*.25
        c=q.at('spine_03')-q.at('pelvis'); c/=np.linalg.norm(c)
        if n=='DownBack' and .2<t<.8: w['fold']=w.get('fold',0)+max(0,-q.R['spine_03'][:,2][1]-.2)*.15
        if t<1: w['curl']=w.get('curl',0)+max(0,.5-np.linalg.norm(q.at('Head')-q.at('pelvis')))*.6
    if n=='DownTurn':   # his knees must give way before he goes over: the hips come down over the feet
        q=P[14]; ft=(q.at('foot_l')+q.at('foot_r'))/2; hp=q.at('pelvis'); w['plank']=5*max(0,hp[1]-.55)+3*max(0,np.hypot(*(hp-ft)[[0,2]])-.35)
        up=lambda k:np.degrees(np.arccos(np.clip(np.dot((q.at('thigh'+k)-q.at('calf'+k))/np.linalg.norm(q.at('thigh'+k)-q.at('calf'+k)),(q.at('calf'+k)-q.at('foot'+k))/np.linalg.norm(q.at('calf'+k)-q.at('foot'+k))),-1,1)))
        w['knee']=.03*sum(max(0,55-up(k)) for k in('_l','_r'))
    g=e.rifle[:,2]; w['gun']=2*max(0,abs(g[1])-.12)
    return sum(w.values()),w
def one(a):
    n,sd=a; c=spec(n,np.random.default_rng(sd))
    try:
        with contextlib.redirect_stdout(io.StringIO()): P=run(c)
        s,w=score(n,P); return (s if np.isfinite(s) else 99),n,sd,{k:round(float(v),2) for k,v in w.items()}
    except Exception as e: return 99,n,sd,str(e)[:80]
if __name__=='__main__':
    t=time.time(); J=[(n,s) for s in range(2000,2600) for n in ['DownTurn']]; R=[]
    with Pool(os.cpu_count()) as p:
        for r in p.imap_unordered(one,J,4):
            R.append(r)
            if time.time()-t>55: p.terminate(); break
    print(len(R)); top={}
    for n in ['DownTurn']:
        q=sorted([r for r in R if r[1]==n],key=lambda r:r[0])[:6]; top[n]=[r[2] for r in q]
        for r in q[:3]: print(n,round(r[0],2),r[2],r[3])
    from see import pic
    L=[]
    for n in top:
        for sd in top[n]:
            with contextlib.redirect_stdout(io.StringIO()): L.append((f'{n}{sd}',run(spec(n,np.random.default_rng(sd)))))
    pic(L,'/tmp/see4.png')
