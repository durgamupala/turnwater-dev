import numpy as np,cv2,sys
b=np.load('/tmp/ht_base.npz'); P,N,H=b['P'],b['Nn'],tuple(b['H']); k=b['part'][H]<=2; c=cv2.imread(sys.argv[2] if len(sys.argv)>2 else 'h_col0.png').astype('f4')[H][k]; P,N=P[k],N[k]; n=int(sys.argv[3]) if len(sys.argv)>3 else 800; size=float(sys.argv[4]) if len(sys.argv)>4 else .33; cy=float(sys.argv[5]) if len(sys.argv)>5 else 1.57; o=[]
for v in eval(sys.argv[1] if len(sys.argv)>1 else '(0,40,90,180,-90,"t")'):
    a=np.radians(0 if v=='t' else v); R=np.array([[np.cos(a),0,-np.sin(a)],[0,1,0],[np.sin(a),0,np.cos(a)]]); mid=np.array([0,cy,.03]); 
    if v=='t': R=np.array([[1.,0,0],[0,.35,-.94],[0,.94,.35]])
    X=(P-mid)@R.T; M=N@R.T; q=M[:,2]>.02; X,M_,C=X[q],M[q],c[q]; l=np.clip(M_@np.array([.3,.4,.87]),0,1)*.5+.5; x=np.round(X[:,0]/size*n+n/2).astype(int); y=np.round(n/2-X[:,1]/size*n).astype(int); ok=(x>=0)&(x<n)&(y>=0)&(y<n); x,y,z,C=x[ok],y[ok],X[ok,2],(C*l[:,None])[ok]; Z=np.full(n*n,-9.); np.maximum.at(Z,y*n+x,z); Zd=cv2.dilate(Z.reshape(n,n).astype('f4'),np.ones((3,3))).ravel(); near=z>Zd[y*n+x]-.004; s=np.zeros((n*n,4)); [np.add.at(s[:,i],(y*n+x)[near],C[near,i]) for i in range(3)]; np.add.at(s[:,3],(y*n+x)[near],1); im=(s[:,:3]/np.maximum(s[:,3:],1)).reshape(n,n,3).astype('f4'); e=(s[:,3].reshape(n,n)==0)
    im[e]=205; o.append(im)
cv2.imwrite('/tmp/vwa/vt.jpg',np.vstack([np.hstack(o[i:i+3]) for i in range(0,len(o),3)]).clip(0,255).astype('u1'))
