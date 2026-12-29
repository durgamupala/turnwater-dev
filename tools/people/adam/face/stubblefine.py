# stubblefine.py IN OUT : sharpening had made one blob out of five or six shaved hairs, which looks painted. The blobs go down to a third, and single short hairs as fine as the picture can hold stand in their place, dense where the blobs were
import sys,cv2,numpy as np
a=cv2.imread(sys.argv[1]).astype('f4'); T=a.shape[0]; k=T/667; G=lambda x,s:cv2.GaussianBlur(x,(0,0),s); r=np.random.default_rng(5)
def area(p,s): m=np.zeros((T,T),'u1'); cv2.fillPoly(m,[(np.array(p)*k).astype('i4')],255); return G(m.astype('f4')/255,s)
mou=area([(238,402),(256,377),(300,360),(335,354),(370,360),(414,377),(430,402),(412,404),(385,386),(335,373),(285,386),(256,404)],7)
jaw=area([(118,292),(104,400),(110,440),(190,472),(335,478),(470,472),(560,440),(566,400),(546,292),(528,292),(522,340),(485,400),(432,424),(400,436),(335,414),(270,436),(235,424),(186,400),(144,340),(136,292)],22)
lip=np.zeros((T,T),'u1'); cv2.ellipse(lip,(int(335*k),int(408*k)),(int(72*k),int(26*k)),0,0,360,255,-1); lip=G(lip.astype('f4')/255,5); m=np.clip(np.maximum(mou*(1-lip),jaw*(1-lip)),0,1); L=a.mean(2); d=np.clip(G(L,8)-L,0,60); far=G(d,14)   # how much beard there is here
h=a-G(a,8); o=G(a,8)+np.where(h<0,h*(1-.68*m[...,None]),h*(1-.35*m[...,None]))
S=3; hairs=np.zeros((T*S,T*S),'f4'); dens=(np.clip(far/7,0,1)*m)**1.5; n=int(.085*T*T); y,x=r.integers(0,T,(2,n)); keep=r.random(n)<dens[y,x]; y,x=y[keep],x[keep]
gx,gy=(cv2.Sobel(G(L,2.5),cv2.CV_32F,1,0,ksize=5),cv2.Sobel(G(L,2.5),cv2.CV_32F,0,1,ksize=5)); J=[G(q,9) for q in(gx*gx,gy*gy,gx*gy)]; an=.5*np.arctan2(2*J[2],J[0]-J[1])+np.pi/2
q=r.random((len(y),4))
for i in range(len(y)):
    t=an[y[i],x[i]]+(q[i,0]-.5)*1.1; l=(1.2+2.2*q[i,1])*S/2; c=((x[i]+q[i,2])*S,(y[i]+q[i,3])*S); cv2.line(hairs,(int(c[0]-np.cos(t)*l),int(c[1]-np.sin(t)*l)),(int(c[0]+np.cos(t)*l),int(c[1]+np.sin(t)*l)),float(.55+.45*q[i,1]),2,cv2.LINE_AA)
hairs=cv2.resize(hairs,(T,T),interpolation=cv2.INTER_AREA); o=o*(1-.50*hairs[...,None]*np.array([.92,.97,1.],'f4')); o=o*(1+(G(L,8)/np.maximum(G(o.mean(2),8),1)-1)*m)[...,None]
print('hairs',len(y)); cv2.imwrite(sys.argv[2],o.clip(0,255).astype('u1'))
