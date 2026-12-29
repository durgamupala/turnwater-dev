s=open('/home/user/her/gymbind.py').read(); i=s.index("# light falls anew on a face that moves"); s=s[:i]+'''
P=hd['V'];N=nr(hd['N'].astype(float)); k=(np.abs(P[:,1]-1.612)<.014)&(np.abs(P[:,0])>.012)&(np.abs(P[:,0])<.05)&(P[:,2]>.08); t=cKDTree(P[k])
for sg in(1,-1):
    q=np.where(k&(P[:,0]*sg>0))[0]; d_,j=t.query(P[q],k=8); Nn=nr(N[k][j].mean(1)); a=np.degrees(np.arccos(np.clip((Nn*N[q]).sum(1),-1,1))); o=np.argsort(-a)[:5]; print(sg,len(q),a.mean().round(1),[(a[x].round(0),P[q[x]].round(4).tolist()) for x in o])
raise SystemExit'''
exec(s)
