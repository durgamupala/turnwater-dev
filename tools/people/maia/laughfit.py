# laughfit.py [write]: what her laugh still lacks beside the photograph, mark by mark (mm on the face; right, up), after pair.sh; `write` adds it to lmk/laughfix.npy, which photosmile.py lays on the laugh
import sys,os; sys.path.insert(0,'rc'); import lm,numpy as np
f=[lm.face(x)[:468,:2] for x in('ph/pics/close_2.png','/tmp/L_n1.jpg','ph/pics/close_smile.png','/tmp/L_n2.jpg')]
st=[10,151,9,8,168,6,197,195,5,33,133,362,263,127,356,234,454,109,338]
def al(q,r):
    A,B=q[st],r[st]; a,b=A-A.mean(0),B-B.mean(0); U,S,V=np.linalg.svd(a.T@b); return (q-A.mean(0))@(U@V)*(S.sum()/(a*a).sum())+B.mean(0)
mm=lambda q:np.linalg.norm(q[33]-q[263])/88
D=[]
for i in(0,2): D.append((f[i]-al(f[i+1],f[i]))/mm(f[i])*[1,-1])
M=dict(browR=[70,105,66,107],browL=[300,334,296,336],uplip=[61,39,0,269,291],inup=[78,81,13,311,308],inlow=[178,14,402],lowlip=[91,17,321],nose=[48,278,2],chin=[152,176,400,136,365])
for n,ix in M.items(): print('%-7s rest'%n,' '.join('%+.1f,%+.1f'%tuple(D[0][i]) for i in ix),'| laugh',' '.join('%+.1f,%+.1f'%tuple(D[1][i]) for i in ix))
if 'write' in sys.argv: p='lmk/laughfix.npy'; o=np.load(p) if os.path.exists(p) else np.zeros((468,2)); np.save(p,o+D[1]-.35*D[0]); print('written')
