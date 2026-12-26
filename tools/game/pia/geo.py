import json,numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components as cc
def load(f='/tmp/k/geo.json'):
  G=json.load(open(f));O={}
  for k,g in G.items():
    o=dict(p=np.array(g['p']).reshape(-1,3),n=np.array(g['n']).reshape(-1,3),u=np.array(g['u']).reshape(-1,2),j=np.array(g['j'],int).reshape(-1,4),w=np.array(g['w']).reshape(-1,4),i=np.array(g['i']).reshape(-1,3),t={n:np.array(g['t'][q]).reshape(-1,3) for n,q in (g.get('tn') or {}).items()},tnn={},bones=g['bones'])
    comp(o);O[k]=o
  return O
def comp(o):
  o['wd']=np.unique(np.round(o['p']*5000).astype(int),axis=0,return_inverse=True)[1].ravel();a=o['wd'][o['i']];n=o['wd'].max()+1
  c,l=cc(coo_matrix((np.ones(len(a)*2),(np.r_[a[:,0],a[:,1]],np.r_[a[:,1],a[:,2]])),(n,n)),False);o['c']=l[o['wd']]
