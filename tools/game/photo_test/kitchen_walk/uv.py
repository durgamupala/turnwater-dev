import numpy as np,json,xatlas,time,sys
J=json.load(open('meta.json')); P=np.fromfile('P.bin','<f4').reshape(-1,3); I=np.fromfile('I.bin','<u4'); vo=io=0; K=[]; t=time.time()
def dens(m,A):
    n=m['name']; lo,hi=m['lo'],m['hi']; big=hi[0]-lo[0]>5
    if m['i']==418: return .22
    if m['i']==419: return .5
    if big: return .42 if m['i'] in (416,) else .3
    per=A/(m['ni']/3)                                   # leaves, stalks, wicker: their triangles are smaller than a dot
    d=1.0
    if per<1.2e-5: d=.35
    if m['i'] in (526,488,592): d=.65
    if n in('fireplace_embers',): d=.2
    if hi[2]<-.6: d*=.55                                # the other half of the room, over there
    return d
area=0
for m in J['meta']:
    p=P[vo:vo+m['nv']]; ix=I[io:io+m['ni']].reshape(-1,3); vo+=m['nv']; io+=m['ni']; m['room']=m['room'] and m['lo'][0]<1.6
    if not m['room']: continue
    q=p[ix]; a=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)/2; d=dens(m,a.sum()); m['d']=d
    big=m['hi'][0]-m['lo'][0]>5; use=np.ones(len(ix),bool)
    if big:                                             # faces inside the walls, over the ceiling, in the other room
        n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]); n/=np.linalg.norm(n,axis=1)[:,None]+1e-12; c=q.mean(1)+n*.004; lo,hi=q.min(1),q.max(1)
        use=(hi[:,0]>-5.99)&((lo[:,0]<1.6)|((n[:,0]<-.9)&(c[:,0]<1.7)))&(c[:,1]>-.001)&(c[:,1]<2.752)&(hi[:,2]>-4.5)&(lo[:,2]<4.5); use&=~((np.abs(n[:,2])>.9)&(np.abs(c[:,2])>4.35)&(n[:,2]*c[:,2]>0)); use&=~((n[:,0]<-.9)&(c[:,0]<-5.8))
    m['use']=int(use.sum()); area+=(a*use).sum()*d*d
    if (a*use).sum()*d*d>2: print(m['i'],m['name'],round((a*use).sum(),1),d)
    if use.sum()==0: continue
    m['g']=0 if big or m['hi'][2]<-.6 else 1; K.append((m,p,ix,use))
print('area',round(area,1),len(K))
out=[]; res={}
for g in (0,1):
    S_=[k for k in K if k[0]['g']==g]; dpm=(2048*2048*.9/sum(1e-9+(np.linalg.norm(np.cross(p[ix[u]][:,1]-p[ix[u]][:,0],p[ix[u]][:,2]-p[ix[u]][:,0]),axis=1)/2).sum()*m['d']**2 for m,p,ix,u in S_))**.5
    for _ in range(12):
        at=xatlas.Atlas(); co=xatlas.ChartOptions(); co.max_iterations=1; co.max_cost=3.0; po=xatlas.PackOptions(); po.resolution=2048; po.padding=2; po.bilinear=True; po.texels_per_unit=dpm
        for m,p,ix,u in S_: at.add_mesh((p*m['d']).astype('f4'),ix[u].astype('u4'))
        at.generate(co,po)
        if at.atlas_count==1: break
        dpm*=.95
    print('group',g,len(S_),'dots a metre',round(dpm),'filled',round(at.utilization if np.isscalar(at.utilization) else at.get_utilization(0),2),at.width,at.height,round(time.time()-t),'s')
    for k,(m,p,ix,u) in enumerate(S_):
        vm,i2,uv=at.get_mesh(k); uv=uv*[at.width/2048,at.height/2048]; uv[:,0]=(uv[:,0]+g)/2; res[m['i']]=(m,vm,i2.ravel(),uv.astype('f4'),u)
VM,IX,U,US=[],[],[],[]
for i in sorted(res):
    m,vm,i2,uv,u=res[i]; out.append(dict(i=i,name=m['name'],nv0=m['nv'],ni0=m['ni'],nv=len(vm),ni=len(i2))); VM.append(vm); IX.append(i2); U.append(uv); US.append(u)
np.savez('uv.npz',vm=np.concatenate(VM),ix=np.concatenate(IX),uv=np.concatenate(U),use=np.concatenate(US)); json.dump(dict(m=out,H=J['H']),open('uv.json','w')); print('verts',sum(o['nv'] for o in out),'was',sum(o['nv0'] for o in out),'tris',sum(o['ni'] for o in out)//3)
