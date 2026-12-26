"""his open hand with every finger joint, so that grips.py can close it on the rifle: handflat.py s1a.blend out_a/hand.npz"""
import bpy,sys,numpy as np
src=open(__file__.rsplit('/',1)[0]+'/sdress.py').read();src=src[:src.index("REST={k:tuple")];OUT=sys.argv[2];R={}
game=lambda v:np.c_[v[:,0],v[:,2],-v[:,1]]
for WAY in 'shut','flat':
    s=src
    if WAY=='flat': s=s.replace("('01',1.15),('02',1.35),('03',.8)","('01',0),('02',0),('03',0)").replace("('01',.35),('02',.55),('03',.5)","('01',0),('02',0),('03',0)");assert s!=src
    exec(compile(s,'sdress','exec'));q=O['Human']
    for m in q.modifiers: m.show_viewport=not m.name.startswith('Delete')
    dg=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(q.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg);me.transform(q.matrix_world);R[WAY]=game(np.array([v.co[:] for v in me.vertices]))
B=[f'{f}_{j}{s}' for s in ('_l','_r') for f in ('index','middle','ring','pinky','thumb') for j in ('01','02','03')]+['hand_l','hand_r'];G=[g.name for g in q.vertex_groups];W=np.zeros((len(me.vertices),len(B)))
for v in me.vertices:
    for g in v.groups:
        n=G[g.group]
        if n in B: W[v.index,B.index(n)]=g.weight
        elif n.startswith('metacarpal') or n.startswith('palm'): W[v.index,B.index('hand'+n[-2:])]+=g.weight
J=game(np.array([PM[b].translation[:] for b in B]));tail=game(np.array([(PM[b]@rb[b].matrix_local.inverted()@rb[b].tail_local)[:] for b in B]))
F=[];me.calc_loop_triangles();F=np.array([t.vertices[:] for t in me.loop_triangles])
far=np.abs(R['flat'][:,0])>abs(J[-2][0])-.03;new=-np.ones(len(far),int);new[far]=np.arange(far.sum());F=new[F];F=F[(F>=0).all(1)]
print(len(far),far.sum(),W[far].sum(1).min(),G[:4],'hands',J[-2],J[-1]);np.savez(OUT,shut=R['shut'][far],flat=R['flat'][far],W=W[far],F=F,J=J,tail=tail,names=B)
