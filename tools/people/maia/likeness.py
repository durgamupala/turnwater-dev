# likeness.py RENDER.jpg PHOTO.png [OUT.jpg]: how far the drawn face is from the photograph, mark by mark, in mm (eyes 85 mm apart outside)
import sys; sys.path.insert(0,'rc'); import lm,numpy as np,cv2
a,p=[lm.face(x)[:468] for x in sys.argv[1:3]]
rig=[10,109,338,151,9,8,168,6,197,5,1,33,133,362,263,61,291,152,234,454,58,288]
def sim(A,B):
    a0,b0=A.mean(0),B.mean(0); U,S,V=np.linalg.svd((B-b0).T@(A-a0)); D=np.diag([1,np.sign(np.linalg.det(U@V))]); s=(S*np.diag(D)).sum()/((A-a0)**2).sum(); R=U@D@V; return A@R.T*s+(b0-s*R@a0) if A is a_ else None
a_=a[rig,:2]; p_=p[rig,:2]; ma,mp=a_.mean(0),p_.mean(0); U,S,V=np.linalg.svd((p_-mp).T@(a_-ma)); s=S.sum()/((a_-ma)**2).sum(); R=U@V; q=(a[:,:2]-ma)@R.T*s+mp
k=np.linalg.norm(p[33,:2]-p[263,:2])/88; d=(q-p[:,:2])/k; W=lambda X,i,j:np.linalg.norm(X[i,:2]-X[j,:2])
for n,i,j in(('face wide at cheeks',234,454),('jaw wide',58,288),('chin wide',149,378),('forehead to chin',10,152),('eyes outer',33,263),('eyes inner',133,362),('eye R wide',33,133),('eye R open',159,145),('eye L open',386,374),('nose wide',129,358),('nose long',168,2),('mouth wide',61,291),('lips open',13,14),('upper lip',0,13),('lower lip',14,17),('brow over eye',105,159),('nose to lip',2,0),('lip to chin',17,152)): print('%-20s figure %5.1f photo %5.1f'%(n,W(q,i,j)/k,W(p,i,j)/k))
print('mean off mm',np.linalg.norm(d,axis=1).mean().round(2))
if len(sys.argv)>3:
    im=cv2.imread(sys.argv[2]); [cv2.line(im,tuple(int(v) for v in p[i,:2]),tuple(int(v) for v in q[i]),(0,0,255),2) for i in range(468)]; cv2.imwrite(sys.argv[3],im)
