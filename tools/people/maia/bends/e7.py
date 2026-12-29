import shapes as S
from shapes import *
sW=W
c=np.array([.163,1.287,.069]); i=np.argsort(np.linalg.norm(V-c,axis=1))[:14]
print('edge len near',np.linalg.norm(V[E[:,0]]-V[E[:,1]],axis=1)[np.isin(E[:,0],i)].mean().round(4))
for k in i: 
    b=np.argsort(-W[k])[:4]; print(V[k].round(3),{(nm+hn)[q]:round(float(W[k,q]),2) for q in b})
