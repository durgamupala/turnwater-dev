"""the same hands closed and slack: open.py s1a.blend out_a/open.npz. A dead man's fingers do not hold anything (fitfilm.py stores the way from one to the other)"""
import bpy,sys,numpy as np
src=open(__file__.rsplit('/',1)[0]+'/sdress.py').read();i=src.index("REST={k:tuple");src=src[:i]
OUT=sys.argv[2];ZR={}
for WAY in 'shut','slack':
    s=src
    if WAY=='slack': s=s.replace("('01',1.15),('02',1.35),('03',.8)","('01',.42+.09*('index','middle','ring','pinky').index(f)),('02',.62+.07*('index','middle','ring','pinky').index(f)),('03',.35)").replace("('01',.35),('02',.55),('03',.5)","('01',.1),('02',.2),('03',.2)");assert s!=src
    exec(compile(s,'sdress','exec'));q=O['Human']
    for m in q.modifiers: m.show_viewport=not m.name.startswith('Delete')
    dg=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(q.evaluated_get(dg));me.transform(q.matrix_world);v=np.array([p.co[:] for p in me.vertices]);ZR[WAY]=np.c_[v[:,0],v[:,2],-v[:,1]];ZR['wrist_'+WAY]=np.array(PM['hand_l'].translation)
R=ZR;print({k:v.shape for k,v in R.items()},R['wrist_shut'],R['wrist_slack']);far=np.abs(R['shut'][:,0])>abs(R['wrist_shut'][0])-.02;d=np.linalg.norm(R['slack']-R['shut'],axis=1);print('moves outside the hands',d[~far].max(),'in them',d.max(),far.sum());np.savez(OUT,shut=R['shut'][far],slack=R['slack'][far])
