# amb.py U.blend LIGHTDIR hour ws wl GAMEDIR : how bright it is where each loose thing stands (from the nearest still faces) and the mean of the room -> light_<hour>.json
import bpy,sys,os,json,numpy as np,mathutils
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1]));h=sys.argv[3];ws,wl=float(sys.argv[4]),float(sys.argv[5]);d=np.load(f'{sys.argv[2]}/{h}.npz');a=d['sky'].astype('f4')*ws+d['lamp'].astype('f4')*wl;m=d['alpha'];n=a.shape[0];P=[];C=[];A=[];N=[]
for o in bpy.data.objects:
    if o.type!='MESH' or o.get('lit')!=1 or o.name=='doorstep': continue
    u=o.data.uv_layers['Light'].data
    for p in o.data.polygons:
        q=np.mean([u[i].uv for i in p.loop_indices],0);x,y=int(q[0]*n),int(q[1]*n)
        if 0<=x<n and 0<=y<n and m[y,x]: P.append(o.matrix_world@p.center);C.append(a[y,x]);A.append(p.area);N.append(p.normal)
P=np.array(P);C=np.array(C);A=np.array(A);amb={}
IN=(P[:,2]>.29)&(P[:,2]<3)&(P[:,0]>10.79)&(P[:,0]<14.81)&(P[:,1]<-7.64)&(P[:,1]>-12.66);P=P[IN];C=C[IN];A=A[IN];IN=np.ones(len(P),bool)
env=np.asarray(json.loads('[0,0,0]'),float)
for o in bpy.data.objects:
    if o.type!='MESH' or o.get('lit')!=0: continue
    c=np.mean([o.matrix_world@mathutils.Vector(v) for v in o.bound_box],0);s=max(o.dimensions)/2;r=np.linalg.norm(P-c,axis=1);w=np.minimum(A,.02)*np.exp(-(r/(s*.6+.12))**2)*(C.sum(1)>1e-4);amb[o.name]=(np.sum(C*w[:,None],0)/w.sum()).round(4).tolist() if w.sum()>1e-9 else [float(v) for v in np.average(C,0,A)]
for i,c in(('curtain_left',(11.6,-12.5,1.9)),('curtain_right',(13.2,-12.5,1.9)),('curtain',(13.4,-8.75,1.3))): r=np.linalg.norm(P-np.array(c),axis=1);w=np.minimum(A,.02)*np.exp(-(r/.5)**2);amb[i]=(np.sum(C*w[:,None],0)/w.sum()).round(4).tolist()
G=sys.argv[6];K=json.load(open(f'{G}/light_{h}.json'))['k'];mean=np.average(C[IN],0,A[IN]).tolist();json.dump(dict(k=K,amb=amb,mean=mean),open(f'{G}/light_{h}.json','w'));print(h,'mean',np.round(mean,3),{k:np.round(v,2).tolist() for k,v in list(amb.items())[:9]})
