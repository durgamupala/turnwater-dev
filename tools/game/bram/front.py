from geo import *
import cv2
def front(o,sel,x0=-.075,x1=.075,y0=.73,y1=.90,s=.0005,tex=None,ids=False,only=None):
  """what one sees from straight in front: depth, colour, triangle on a grid"""
  X=np.arange(x0,x1,s);Y=np.arange(y0,y1,s);Z=np.full((len(Y),len(X)),-9.);C=np.zeros((len(Y),len(X)),int) if ids else np.zeros((len(Y),len(X),3),np.uint8);p,u=o['p'],o['u']
  k=sel[o['i'][:,0]]
  if only is not None: k=k&only
  for no in np.where(k)[0]:
    a,b,c=o['i'][no]
    A,B,D=p[a],p[b],p[c]
    if max(A[2],B[2],D[2])<.02: continue
    d=(B[0]-A[0])*(D[1]-A[1])-(B[1]-A[1])*(D[0]-A[0])
    if d<=1e-12: continue
    xl,xh=np.searchsorted(X,[min(A[0],B[0],D[0]),max(A[0],B[0],D[0])]);yl,yh=np.searchsorted(Y,[min(A[1],B[1],D[1]),max(A[1],B[1],D[1])])
    if xl==xh or yl==yh: continue
    xx,yy=np.meshgrid(X[xl:xh],Y[yl:yh]);w1=((xx-A[0])*(D[1]-A[1])-(yy-A[1])*(D[0]-A[0]))/d;w2=((B[0]-A[0])*(yy-A[1])-(B[1]-A[1])*(xx-A[0]))/d;w0=1-w1-w2
    z=w0*A[2]+w1*B[2]+w2*D[2];m=(w0>=-1e-6)&(w1>=-1e-6)&(w2>=-1e-6)&(z>Z[yl:yh,xl:xh]);Z[yl:yh,xl:xh][m]=z[m]
    if ids: C[yl:yh,xl:xh][m]=no
    if tex is not None: q=(u[a]*w0[m,None]+u[b]*w1[m,None]+u[c]*w2[m,None])*2047;C[yl:yh,xl:xh][m]=tex[q[:,1].astype(int).clip(0,2047),q[:,0].astype(int).clip(0,2047)]
  return X,Y,Z,C
if __name__=='__main__':
  G=load();h=G['head0'];X,Y,Z,C=front(h,h['c']==1,tex=cv2.imread('head.png'))
  im=cv2.resize(C[::-1],None,fx=4,fy=4)
  for k in range(0,300,20): cv2.putText(im,f'{X[k]:.3f}'[-4:],(k*4,12),0,.35,(0,255,0),1);cv2.line(im,(k*4,0),(k*4,im.shape[0]),(0,160,0),1)
  for k in range(0,len(Y),20): y=im.shape[0]-k*4;cv2.putText(im,f'{Y[k]:.2f}',(0,y),0,.4,(255,255,0),1);cv2.line(im,(0,y),(1200,y),(0,160,0),1)
  cv2.imwrite('front_uv.jpg',im)
  b=G['body0'];t=b['t']['mouth_open'];d=np.linalg.norm(t,axis=1)
  for c in (0,11,19,30): m=(b['c']==c)&(d>1e-3);print(c,m.sum(),b['p'][m].min(0),b['p'][m].max(0),d[m].max())
