import json,numpy as np,cv2
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
img=lambda f:cv2.imread('/tmp/rosa/'+f)[...,::-1].copy()
def get(q):
    P=np.array(q['P']).reshape(-1,3);M=np.array(q['M'][0]).reshape(4,4).T;A=M[:3,:3];N=np.array(q['N']).reshape(-1,3)@np.linalg.inv(A);N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9
    return dict(P=P@A.T+M[:3,3],N=N,uv=np.array(q['uv']).reshape(-1,2),J=np.array(q['j']).reshape(-1,4).astype(int),K=np.array(q['w']).reshape(-1,4),F=np.array(q['F']).reshape(-1,3),m={k:np.array(v).reshape(-1,3)@A.T for k,v in q['m'].items() if len(v)},joints=q['joints'],jw=q['jw'],par=q['par'])
def comps(P,I):
    _,w=np.unique(np.round(P*1e4).astype(int),axis=0,return_inverse=True);w=w.ravel();W=w[I];m=w.max()+1
    _,c=cc(coo_matrix((np.ones(len(I)*2),(np.r_[W[:,0],W[:,1]],np.r_[W[:,1],W[:,2]])),(m,m)));return c[W[:,0]],c[w]
her={k.split('|')[1]:get(q) for k,q in json.load(open('/tmp/rosa/her2.json')).items()}
bram={k.split('|')[1]:get(q) for k,q in json.load(open('/tmp/rosa/bram.json')).items() if len(q['uv'])}
