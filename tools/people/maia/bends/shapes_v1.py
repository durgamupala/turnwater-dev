# shapes.py : all the shapes, named joint_side_way_degrees; each as she must look at exactly that bend, less the skin with helper bones
from bones import *
import sys,time
mir=cKDTree(V).query(V*[-1,1,1])[1]
Rx=lambda a:R.from_euler('x',a,degrees=True); 
def leg(dirv,a): d=nr(Jn[ix['calf_'+a]]-Jn[ix['thigh_'+a]]); return short(d,np.array(dirv,float))
def swing(way,deg,s=1):   # limb direction: hanging, swung so far that way
    t=np.radians(deg); o=dict(fwd=[0,0,1],back=[0,0,-1],side=[s,0,0])[way]; return np.array(o)*np.sin(t)+np.array([0,-1,0])*np.cos(t)
HIP=[61,60,59]; ARM=[43,44,45]
def arm_goal(v):   
    d=nr(Jn[ix['lowerarm_l']]-Jn[ix['upperarm_l']]); return short(d,v)   # roll-free: the same frame as the helper armroll, so that ways can be mixed overhead
JOBS={}
def job(name,dp,extra=None): JOBS[name]=(dp,extra)
def P_(**k): p=np.zeros(136); [p.__setitem__(int(a[1:]),v*D) for a,v in k.items()]; return p
for g in(45,90,120,145): job(f'knee_l_{g}',P_(p62=g),('knee',g))
for g in(45,90,120,145): job(f'elbow_l_{g}',P_(p46=-g),('elbow',g))
job('elbow_l_0',P_(p46=round(39))); job('ankle_l_30',P_(p64=30)); job('ankle_l_up_25',P_(p64=-25))
for w,L in dict(fwd=(45,80,115),back=(20,),side=(35,)).items():
    for g in L: p,e=solve('thigh_l',leg(swing(w,g),'l'),HIP); job(f'hip_l_{w}_{g}',p); print(w,g,'left over deg',round(e,2))
def arm(w,g,cl,roll=0,name=None):
    q=np.zeros(136); q[41]=0; base=q.copy(); base[42]=0
    if cl: pc,e=solve('clavicle_l',R.from_euler('z',cl,degrees=True),[40,41,42]); base=pc
    v=swing(w,g) if isinstance(w,str) else np.array(w,float); p,e=solve('upperarm_l',R.from_rotvec(nr(v)*np.radians(roll))*arm_goal(nr(v)),ARM,base); job(name or f'shoulder_l_{w}_{g}',p); print(name or (w,g),'left over deg',round(e,2))
arm('side',4,-3,0,'shoulder_l_down'); arm('side',90,16); arm('side',130,25); arm('side',165,33); arm('fwd',45,4); arm('fwd',90,10); arm('fwd',130,15); arm('fwd',165,21); arm('back',40,0)
sp=dict(x=(10,16,20,23),y=(6,12,18,21),z=(8,14,19,22))
def waist(name,ax,deg): p=np.zeros(136); [p.__setitem__(i,deg*D*k) for i,k in zip(sp[ax],(1/3,1/3,1/6,1/6))]; job(name,p)
waist('waist_fwd_40','x',40); waist('waist_fwd_80','x',80); waist('waist_back_30','x',-30); waist('waist_side_l_30','z',-30); waist('waist_twist_l_40','y',40)
made={k:np.degrees(np.arccos(np.clip(nr(Jn[ix[b]]-Jn[ix[a]])@nr(Jn[ix[c]]-Jn[ix[b]]),-1,1))) for k,a,b,c in(('knee','thigh_l','calf_l','foot_l'),('elbow','upperarm_l','lowerarm_l','hand_l'))}; dA=nr(Jn[ix['lowerarm_l']]-Jn[ix['upperarm_l']]); made['shoulder']=np.degrees(np.arccos(-dA[1])); print('made pose',made)
if __name__=='__main__':
    OUT={}; NO={}; it=[]; Nr=nrm(V,T)
    Lw_=lambda P,m,n:[P:=P+((Av@P)-P)*(m*.5)[:,None] for _ in range(n)][-1]
    for name,(p,ex) in JOBS.items():
        x,lb,M_,Dd,Vp,sk=target(p)
        if ex: x,_=taut(x,Dd,ex[0],'l',ex[1])
        d=unskin(x,lb,M_); d=Lw_(d,np.ones(n0)*.8,4); mag=np.linalg.norm(d,axis=1); d*=ss(mag,.0004,.0014)[:,None]; OUT[name]=d.astype('f4'); print(name,'most mm',(mag.max()*1000).round(),'points',(mag>.001).sum())
        G,X=rig(Dd); n=name.split('_')[0]; at=dict(knee='calf_l',elbow='lowerarm_l',ankle='foot_l',hip='thigh_l',shoulder='upperarm_l',waist='spine_02')[n]; c=X[ix[at]]; y,M2=skin(Dd,d=d); nn=nr(np.einsum('nji,nj->ni',M2,nrm(y,T))); dn=nn-Nr; NO[name]=dn*ss(mag,.0002,.0010)[:,None]; m=save(y,f'/tmp/vw/{name}.bin',T,C)
        for az in dict(knee=(90,30),elbow=(90,180),ankle=(90,0),hip=(90,200),shoulder=(30,180),waist=(90,200))[n]: it.append(dict(m,az=az,el=8,d=dict(knee=1.1,elbow=.9,ankle=.8,hip=1.7,shoulder=1.6,waist=2.)[n],at=c.tolist()))
    for k in list(OUT):
        if '_l_' in k and not k.startswith('waist') : OUT[k.replace('_l_','_r_',1)]=OUT[k][mir]*[-1,1,1]
        elif k.startswith('waist') and '_l_' in k: OUT[k.replace('_l_','_r_')]=OUT[k][mir]*[-1,1,1]
    
    for k in list(NO):
        r=k.replace('_l_','_r_',1); 
        if r!=k: NO[r]=NO[k][mir]*[-1,1,1]
    for a in 'lr':
        for J in('knee','elbow'):
            for D0 in(OUT,NO):
                for g in(45,90,120,145): D0[f'{J}_{a}_{g}@']=D0.pop(f'{J}_{a}_{g}')
                for g in(45,90,120,145): D0[f'{J}_{a}_{round(g+made[J])}']=D0.pop(f'{J}_{a}_{g}@')
                D0[f'{J}_{a}_{round(made[J])}']=np.zeros((n0,3))
        for D0 in(OUT,NO): D0[f'shoulder_{a}_side_{round(made["shoulder"])}']=np.zeros((n0,3))
    OUT={k:v.astype('f4') for k,v in OUT.items()}; np.savez('shapes.npz',**OUT); np.savez('shapes_n.npz',**{k:v.astype('f4') for k,v in NO.items()}); sheet(it,'/tmp/vw/sh.jpg',10,230,260)
