s=open('/home/user/her/gymbind.py').read(); i=s.index("# light falls anew on a face that moves"); 
s=s.replace("    m_=offball(m_)\n","    snap.setdefault(nm_,{})['raw']=m_.copy(); m_=offball(m_); snap[nm_]['off']=m_.copy()\n",1); s=s.replace("MIX=[dict(","for kk in mk: snap.setdefault(kk,{})['pre']=mk[kk].copy()\nMIX=[dict(",1); s="snap={}\n"+s; i=s.index("# light falls anew on a face that moves"); s=s[:i]+'''
Q=d['body|Q']; e=np.unique(np.sort(np.r_[Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,3]],Q[:,[3,0]]],1),axis=0); c=eyes[0]; q=body-c; r=np.linalg.norm(q,axis=1); reg=(np.abs(q[:,0])<.012)&(q[:,1]<-.004)&(q[:,1]>-.022)&(q[:,2]>.002)&np.isin(np.arange(len(body)),vh)
S='LR'[0]; nm='squint_'+('L' if np.abs(mk['squint_L'][reg]).max()>np.abs(mk['squint_R'][reg]).max() else 'R')
for st in('raw','off','pre',None):
    m=snap[nm][st] if st else mk[nm]; L=np.linalg.norm(body[e[:,0]]-body[e[:,1]],axis=1)+1e-6; k=reg[e].all(1); g=np.linalg.norm(m[e[:,0]]-m[e[:,1]],axis=1)/L; w=np.where(k)[0][np.argsort(-g[k])[:6]]; print(nm,st,[(g[x].round(2),(q[e[x]].mean(0)*1000).round(1).tolist(),(r[e[x]].mean()*1000).round(1),(m[e[x,0]]*1000).round(1).tolist(),(m[e[x,1]]*1000).round(1).tolist()) for x in w])
raise SystemExit'''
exec(s)
