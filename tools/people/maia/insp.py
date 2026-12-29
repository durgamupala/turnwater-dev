import numpy as np
z=np.load('rc/skel.npz'); n=[str(x) for x in z['names']]; M=z['M']; p=z['parent']
np.set_printoptions(precision=3,suppress=True)
for i,(a,m) in enumerate(zip(n,M)):
    if any(k in a for k in('leaf','_03','ring','pinky','middle','hem','scarf','_r')) and a not in('spine_03',): continue
    print(a,n[p[i]] if p[i]>=0 else '-',m[:3,3],'s',np.linalg.norm(m[:3,0]).round(3),'X',m[:3,0],'Y',m[:3,1])
for f in('hr.npz','co2.npz','head_q.npz'):
    d=np.load('/mnt/project-files/turnwater/people_engines_28dec/hero_v1/'+f,allow_pickle=True); print(f,{k:d[k].shape for k in d.files}); B=d['Bind']
    for a in('upperarm_l','lowerarm_l','hand_l','Head','thigh_l'): i=n.index(a); print(a,B[i][:3,3],B[i][:3,1])
