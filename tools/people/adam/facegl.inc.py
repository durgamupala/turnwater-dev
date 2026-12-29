# facegl.inc.py : brow, nose and cheeks stop at the glasses: in every face movement the skin that comes near a rim or the bridge stays behind it
hp_=[p for p in parts if p['name']=='adam_head'][0]; gs_=GL[0][0]; gs_=gs_[(np.abs(gs_[:,0])<.054)&(gs_[:,2]>eyes_[0][2]+.006)]; tg_=cKDTree(gs_[:,:2]); most=0
for _ in range(2):
    for k_,nme in enumerate(hp_['mnames']):
        if nme not in('frown','worry','brow_up_L','brow_up_R','sneer','cheek_L','cheek_R','smile','squint_L','squint_R'): continue
        D=hp_['morph'][k_]; T_=hp_['V']+D; v_=np.where((np.linalg.norm(D,axis=1)>2e-4)&(T_[:,2]>eyes_[0][2])&(np.abs(T_[:,0])<.06))[0]; dd,i=tg_.query(T_[v_][:,:2],k=6); zf=gs_[i][...,2].min(1)-.0014; w=1-ss(dd[:,0],.0025,.0085); inn=np.maximum(T_[v_,2]-zf,0)*w; most=max(most,inn.max()); D[v_,2]-=inn
print('skin held behind the glasses, most mm',round(most*1000,1))
