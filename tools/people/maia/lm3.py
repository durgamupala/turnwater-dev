import bpy
import mathutils
# lm3.py GEO.npz LM.npy cx cy size OUT.npy : the 478 marks of a straight-on picture as points on the mesh
import sys,numpy as np; from mathutils.bvhtree import BVHTree
d=np.load(sys.argv[1]); q=np.load(sys.argv[2]); cx,cy,s=map(float,sys.argv[3:6]); B=BVHTree.FromPolygons(d['V'].tolist(),d['F'].tolist()); o=np.full((len(q),3),np.nan)
for i,(x,y,_) in enumerate(q):
    X,Y=cx+(x/1024-.5)*s,cy-(y/1024-.5)*s; h=B.ray_cast((X,Y,9),(0,0,-1))[0]
    if h is not None: o[i]=h
np.save(sys.argv[6],o); print(np.isnan(o[:,0]).sum(),'marks beside it')
