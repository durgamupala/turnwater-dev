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
for g in(45,90,120,133,145): job(f'knee_l_{g}',P_(p62=g),('knee',g))
GS=dict(knee=(45,90,120,133,145),elbow=(20,45,90,115))
for g in GS['elbow']: job(f'elbow_l_{g}',P_(p46=g),('elbow',g))
job('elbow_l_0',P_(p46=-36)); job('ankle_l_30',P_(p64=30)); job('ankle_l_up_25',P_(p64=-25))
for w,L in dict(fwd=(45,80,115),back=(20,),side=(35,)).items():
    for g in L: p,e=solve('thigh_l',leg(swing(w,g),'l'),HIP); job(f'hip_l_{w}_{g}',p); print(w,g,'left over deg',round(e,2))
def arm(w,g,cl,roll=0,name=None):
    q=np.zeros(136); q[41]=0; base=q.copy(); base[42]=0
    if cl: pc,e=solve('clavicle_l',R.from_euler('z',cl,degrees=True),[40,41,42]); base=pc
    v=swing(w,g) if isinstance(w,str) else np.array(w,float); p,e=solve('upperarm_l',R.from_rotvec(nr(v)*np.radians(roll))*arm_goal(nr(v)),ARM,base); job(name or f'shoulder_l_{w}_{g}',p); print(name or (w,g),'left over deg',round(e,2))
arm('side',4,-3,0,'shoulder_l_down'); arm('side',66,10); arm('side',90,16); arm('side',110,21); arm('side',130,26); arm('side',148,32); arm('side',165,34); arm('side',178,36); arm('fwd',45,4); arm('fwd',90,10); arm('fwd',130,17); arm('fwd',165,25); arm('fwd',178,27); arm('back',40,0)
sp=dict(x=(10,16,20,23),y=(6,12,18,21),z=(8,14,19,22))
def waist(name,ax,deg): p=np.zeros(136); [p.__setitem__(i,deg*D*k) for i,k in zip(sp[ax],(1/3,1/3,1/6,1/6))]; job(name,p)
waist('waist_fwd_40','x',40); waist('waist_fwd_80','x',80); waist('waist_back_30','x',-30); waist('waist_side_l_30','z',-30); waist('waist_twist_l_40','y',40)
made={k:np.degrees(np.arccos(np.clip(nr(Jn[ix[b]]-Jn[ix[a]])@nr(Jn[ix[c]]-Jn[ix[b]]),-1,1))) for k,a,b,c in(('knee','thigh_l','calf_l','foot_l'),('elbow','upperarm_l','lowerarm_l','hand_l'))}; dA=nr(Jn[ix['lowerarm_l']]-Jn[ix['upperarm_l']]); made['shoulder']=np.degrees(np.arccos(-dA[1])); print('made pose',made)
if __name__=='__main__':
    fr_=lambda x_,y_:V[np.argmin(np.abs(V[:,0]-x_)+np.abs(V[:,1]-y_)+np.where(nrm(V,T)[:,2]>.3,0,9))]; CH_=[fr_(x_,y_) for x_ in(-.085,0,.085) for y_ in(1.25,1.19,1.13,1.06)]; print('front',np.round(CH_,2).tolist())
    # over chest, belly and back a bend only moves the calm made form as a whole: its change is blurred by true distance, so no small detail can come in
    aT=np.zeros(n0); ta=np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1); [np.add.at(aT,T[:,c],ta) for c in range(3)]; armW=np.maximum(LIMB['elbow','l'],LIMB['elbow','r']); TM=ss(V[:,1],.93,1.0)*(1-ss(V[:,1],1.38,1.43))*(1-ss(armW,.2,.6)); TC=(1-ss(np.abs(V[:,0]),.125,.155))*ss(V[:,2],.03,.07)*ss(V[:,1],1.02,1.06)*(1-ss(V[:,1],1.33,1.38))
    it_=np.where(TM>0)[0]; kt=cKDTree(V[it_]); mm_=kt.sparse_distance_matrix(kt,.10,output_type='coo_matrix'); w_=np.exp(-(mm_.data/.040)**2)*aT[it_][mm_.col]*TM[it_][mm_.col]; TB=coo_matrix((w_,(it_[mm_.row],it_[mm_.col])),shape=(n0,n0)).tocsr(); TB=diags(1/np.maximum(np.asarray(TB.sum(1)).ravel(),1e-12))@TB
    hi_=lambda n_:ss(deg_(n_),90,120)*(1-ss(deg_(n_),140,165)); deg_=lambda n_:int(n_.split('_')[-1]) if n_.split('_')[-1].isdigit() else 0; DEL_=Jn[ix['upperarm_l']]+nr(Jn[ix['lowerarm_l']]-Jn[ix['upperarm_l']])*.055; TOP_=V[np.argmin(np.linalg.norm((V-(Jn[ix['upperarm_l']]+[-.035,.05,0])),axis=1))]
    # groin line, from the hip bone's front down to the middle; distance to it on her front, thigh side positive
    ga,gb=np.array([.135,.985]),np.array([.035,.865]); gu=nr(gb-ga); gq=V[:,:2]-ga; gt=gq@gu; gn=np.array([-gu[1],gu[0]]); gn=gn if gn[0]>0 else -gn; gs=gq@gn; gd=np.abs(gs); gm=ss(gt,.025,.095)*(1-ss(gt,np.linalg.norm(gb-ga)-.035,np.linalg.norm(gb-ga)+.005))*(nrm(V,T)[:,2]>.15)*(V[:,0]>0)
    SP_=spots(); arm_=nr(Jn[ix['lowerarm_l']]-Jn[ix['upperarm_l']]); k_=np.where((np.abs(V[:,2]-Jn[ix['upperarm_l']][2])<.02)&(V[:,0]>.10)&(V[:,0]<.24)&(V[:,1]>1.15)&(V[:,1]<1.40)&(nrm(V,T)[:,1]<-.25))[0]; PIT=V[k_[np.argmax(V[k_,1])]]; print('armpit',PIT.round(3),'joint',Jn[ix['upperarm_l']].round(3))
    OUT={}; NO={}; it=[]; Nr=nrm(V,T)
    Lw_=lambda P,m,n:[P:=P+((Av@P)-P)*(m*.5)[:,None] for _ in range(n)][-1]
    def one(name):
        p,ex=JOBS[name]
        x,lb,M_,Dd,Vp,sk=target(p,shoulder=name.startswith('shoulder'))
        kd=name.split('_')[0]
        if kd in('knee','elbow') and ex: x=relax(press(x,Dd,ex[0],'l',ex[1]),JN[kd,'l'].K,.06,.10,14); x,_=taut(x,Dd,ex[0],'l',ex[1]); x=press(x,Dd,ex[0],'l',ex[1]); J_=JN[kd,'l']; x=relax(x,J_.K-J_.f1*(.022 if kd=='knee' else .012),.028,.060,60)
        if kd=='shoulder': x=relax(x,Jn[ix['upperarm_l']]+[-.01,-.055,0],.055,.10,110); x=fill(x,[PIT,PIT+[0,.014,.030]],.045+.008*hi_(name),.10+.01*hi_(name),4000+2e4*hi_(name))
        if kd=='elbow' and int(name.split('_')[2])<100: x=fill(x,[SP_['crook'],SP_['elb']],.03,.085,400)
        if kd in('knee','elbow') and int(name.split('_')[2])>=100: x=fill(x,SP_[kd+'_sides'],.03,.062 if kd=='knee' else .05,3000)
        if kd=='knee' and int(name.split('_')[2])<100: x=fill(x,[SP_['kneepit']],.03,.075,3000)
        if kd in('knee','elbow') and ex: x=press(bony(x,Dd,ex[0],'l',ex[1]),Dd,ex[0],'l',ex[1]); x=fill(x,SP_[kd+'_sides'],*((.014,.046,4000) if kd=='knee' and ex[1]>130 else (.008,.034,300) if kd=='knee' else (.008,.024,300))) if ex[1]>=100 else x
        if kd=='elbow' and ex:   # the bone at the point of the elbow stands out under the skin, and beside it the skin is a little hollow
            J_=JN[kd,'l']; PT=V[np.argmin(np.linalg.norm(V-(J_.K+J_.f1*J_.front),axis=1))]; r_=np.linalg.norm(V-PT,axis=1); k_=ss(ex[1],-8,24); x=x+nrm(x,T)*((.0075*np.exp(-(r_/.015)**2)-.0022*np.exp(-((r_-.034)/.011)**2))*k_)[:,None]
        if kd=='hip': x=relax(x,Jn[ix['thigh_l']]+[0,0,.03],.09,.14,10)
        if kd=='shoulder' and deg_(name)>=110: x=fill(x,[TOP_],.035,.085,2e4*ss(deg_(name),90,165)+30); x=fill(x,[Jn[ix['upperarm_l']]+[.01,-.035,-.050]],.03,.10,2e4*ss(deg_(name),130,175)+30); x=x+nrm(x,T)*(.014*ss(deg_(name),100,160)*np.exp(-(np.linalg.norm(V-DEL_,axis=1)/.075)**2)*ss(nrm(V,T)@nr(np.array([.55,.8,0.])),-.1,.8))[:,None]
        if name.startswith('hip_l_fwd'):   # the fold where thigh meets belly
            Nx=nrm(x,T); g_=ss(deg_(name),35,95); x=x-Nx*(.017*g_*np.exp(-(gd/.016)**2)*gm)[:,None]+Nx*(.007*g_*np.exp(-((gd-.030)/.020)**2)*gm*(gs>0))[:,None]
        d=unskin(x,lb,M_); d=Lw_(d,np.ones(n0)*.8,3); d=d+(TB@d-d)*TM[:,None] if kd=='waist' else d+(TB@d-d)*TC[:,None]; mag=np.linalg.norm(d,axis=1); d*=ss(mag,.0004,.0014)[:,None]; OUT[name]=d.astype('f4'); print(name,'most mm',(mag.max()*1000).round(),'points',(mag>.001).sum())
        G,X=rig(Dd); n=name.split('_')[0]; at=dict(knee='calf_l',elbow='lowerarm_l',ankle='foot_l',hip='thigh_l',shoulder='upperarm_l',waist='spine_02')[n]; c=X[ix[at]]; y,M2=skin(Dd,d=d); np.savez(f'/tmp/mhr_adam/posed/{name}.npz',y=y.astype('f4'),M=M2.astype('f4')) if kd=='elbow' or kd=='shoulder' and deg_(name)>=90 else None; nn=nr(np.einsum('nji,nj->ni',M2,nrm(y,T))); dn=nn-Nr; NO[name]=dn*(np.linalg.norm(dn,axis=1)>.01)[:,None]; return name,OUT[name],NO[name].astype('f4')
    import torch,multiprocessing as mp; torch.set_num_threads(1)
    with mp.get_context('fork').Pool(4) as po:
        for n_,o_,q_ in po.imap(one,list(JOBS),chunksize=1): OUT[n_]=o_; NO[n_]=q_
    for k in list(OUT):
        if '_l_' in k and not k.startswith('waist') : OUT[k.replace('_l_','_r_',1)]=OUT[k][mir]*[-1,1,1]
        elif k.startswith('waist') and '_l_' in k: OUT[k.replace('_l_','_r_')]=OUT[k][mir]*[-1,1,1]
    
    for k in list(NO):
        r=k.replace('_l_','_r_',1); 
        if r!=k: NO[r]=NO[k][mir]*[-1,1,1]
    for a in 'lr':
        for J in('knee','elbow'):
            for D0 in(OUT,NO):
                for g in GS[J]: D0[f'{J}_{a}_{g}@']=D0.pop(f'{J}_{a}_{g}')
                for g in GS[J]: D0[f'{J}_{a}_{round(g+made[J])}']=D0.pop(f'{J}_{a}_{g}@')
                D0[f'{J}_{a}_{round(made[J])}']=np.zeros((n0,3))
        for D0 in(OUT,NO): D0[f'shoulder_{a}_side_{round(made["shoulder"])}']=np.zeros((n0,3))
    OUT={k:v.astype('f4') for k,v in OUT.items()}; np.savez('/tmp/mhr_adam/shapes.npz',**OUT); np.savez('/tmp/mhr_adam/shapes_n.npz',**{k:v.astype('f4') for k,v in NO.items()})
