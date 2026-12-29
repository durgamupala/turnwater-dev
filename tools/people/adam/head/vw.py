# vw.py : wrapped head beside the sculpt
import bpy
import sys; A=sys.argv; sys.argv=['x']; exec(open('view.py').read().split("if __name__")[0]); w=np.load(A[1] if len(A)>1 else 'wr.npz'); V=w['V'][w['vi']]; F=w['Q']; F=np.r_[F[:,[0,1,2]],F[:,[0,2,3]]]; r=[]; a=w['a']; 
s,cx,cy=(float(x) for x in (A[2:5] if len(A)>4 else (.34,0,1.56)))
for y in (0,45,90,180):
    r.append(np.vstack([shot(V,F,np.full((len(F),3),190.),cx if y==0 else 0.03 if y<180 else 0,cy,s,500,y),shot(w['SV'],w['SF'],np.full((len(w['SF']),3),190.),cx if y==0 else .03 if y<180 else 0,cy,s,500,y)]))
cv2.imwrite('/tmp/vwa/wr.jpg',np.hstack(r).astype('u1'))
