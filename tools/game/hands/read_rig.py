"""SOMA-X (NVIDIA, Apache 2.0, huggingface.co/nvidia/SOMA-X): SOMA_template_rig.usda -> rig.npz. Run it beside the .usda with usd-core."""
from pxr import Usd,UsdSkel,UsdGeom
import numpy as np
s=Usd.Stage.Open('SOMA_template_rig.usda');out={}
sk=UsdSkel.Skeleton(s.GetPrimAtPath('/OUTPUT/c_skeleton_grp/Root'))
out['joints']=np.array([str(j) for j in sk.GetJointsAttr().Get()]);out['bind']=np.array(sk.GetBindTransformsAttr().Get());out['restT']=np.array(sk.GetRestTransformsAttr().Get())
for n in ['c_skin_mid','c_fullBody_hi']:
    p=s.GetPrimAtPath('/OUTPUT/c_geometry_grp/MainMesh/Meshes/'+n);m=UsdGeom.Mesh(p);b=UsdSkel.BindingAPI(p)
    out[n+'_P']=np.array(m.GetPointsAttr().Get());out[n+'_i']=np.array(m.GetFaceVertexIndicesAttr().Get());out[n+'_c']=np.array(m.GetFaceVertexCountsAttr().Get())
    print(n,[a.GetName() for a in p.GetAttributes()]); 
    if 'hi' not in n:
     J=b.GetJointIndicesPrimvar();W=b.GetJointWeightsPrimvar();print(J.GetElementSize()); out[n+'_J']=np.array(J.Get()).reshape(len(out[n+'_P']),-1);out[n+'_W']=np.array(W.Get()).reshape(len(out[n+'_P']),-1)
     out['wj']=np.array([str(x) for x in b.GetJointsAttr().Get()])
    for pv in UsdGeom.PrimvarsAPI(p).GetPrimvars():
        if pv.GetPrimvarName().startswith('st'): out[n+'_'+pv.GetPrimvarName()]=np.array(pv.Get());out[n+'_'+pv.GetPrimvarName()+'i']=np.array(pv.GetIndices());print(pv.GetPrimvarName(),len(pv.Get()),pv.GetInterpolation())
    print('bounds',out[n+'_P'].min(0),out[n+'_P'].max(0))
np.savez('rig.npz',**out);print(len(out['joints']),out['joints'][10:20])

print(out['wj'][:5],out['joints'][:5])
