# finish.py : trousers of the same cloth, black shoes, glasses, hair, face; writes the figure
pq=allD(pt); pq.V=pq.V+belly(pq.V)*.9*ss(pq.V[:,1],.93,1.0)[:,None]; pq.N=nrm(pq.V,pq.F); pt=pq; WO_=WO; exec(take('hy=lambda','loop=lambda'))
exec(take('# --- boots','# --- the apron'))
exec(open(MY+'face.py').read())
write(argv[1],parts,names,BB,parent); loc={}
for i,a in enumerate(nm): L=np.linalg.inv(BB[par[i]])@BB[i] if par[i]>=0 else BB[i]; loc[a]=L[:3,3].tolist()
json.dump({'t':loc},open(argv[2],'w')); print('all',sum(len(p['F']) for p in parts),'faces')
