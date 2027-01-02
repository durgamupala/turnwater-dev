# hem.py folk_tove.bin : under a coat down to the ground only the feet are left. At a wide step her boots' shafts came through the coat from inside (Raju's rule: nothing goes through anything). Takes out every triangle of the boots above the ankle
import struct,json,sys,numpy as np
p=sys.argv[1];d=bytearray(open(p,'rb').read());n=struct.unpack('<I',d[:4])[0];L=json.loads(bytes(d[4:4+n]));o=4+n
for l in L:
  P=np.frombuffer(bytes(d),'<f4',l['verts']*3,o+l['P']).reshape(-1,3);F=np.frombuffer(bytes(d),'<u2',l['index'],o+l['F']).reshape(-1,3).astype(int)
  k={};w=np.array([k.setdefault(tuple(np.round(q*2000).astype(int)),i) for i,q in enumerate(P)]);par=list(range(len(P)))
  def f(i):
    while par[i]!=i: par[i]=par[par[i]];i=par[i]
    return i
  for t in F:
    a,b,c=(f(w[i]) for i in t);par[b]=a;par[f(c)]=f(a)
  co=np.array([f(w[i]) for i in range(len(P))]);r=np.hypot(P[:,0],P[:,2]);boots={c for c in set(co) if P[co==c][:,1].max()<0.6 and P[co==c][:,1].min()<0.1 and r[co==c].max()<0.36}
  drop=np.array([co[t[0]] in boots and P[t][:,1].max()>0.15 for t in F]);print(l['verts'],[(c,int((co==c).sum()),P[co==c].min(0).round(2).tolist(),P[co==c].max(0).round(2).tolist()) for c in boots],'taken',int(drop.sum()),'of',len(F))
  G=F[~drop].astype('<u2').tobytes();at=o+l['F'];d[at:at+len(G)]=G;l['index']=len(G)//2
j=json.dumps(L,separators=(',',':')).encode();assert len(j)<=n;d[4:4+n]=j+b' '*(n-len(j))
if len(sys.argv)>2: open(p,'wb').write(d)
