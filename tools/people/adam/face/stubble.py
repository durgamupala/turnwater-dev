# stubble.py IN OUT : taking the studio light out of the photographs had lifted his shaved beard as if it were shade: in the sun it stood pale and dusty over the lip. Its own darkness back, as measured on the photo (cheek 1, moustache .82, jaw .78)
import sys,cv2,numpy as np
a=cv2.imread(sys.argv[1]).astype('f4'); T=a.shape[0]; k=T/667; G=lambda x,s:cv2.GaussianBlur(x,(0,0),s)
def area(p,s): m=np.zeros((T,T),'u1'); cv2.fillPoly(m,[(np.array(p)*k).astype('i4')],255); return G(m.astype('f4')/255,s)
mou=area([(238,402),(256,377),(300,360),(335,354),(370,360),(414,377),(430,402),(412,404),(385,386),(335,373),(285,386),(256,404)],11)
jaw=area([(118,292),(104,400),(110,440),(190,472),(335,478),(470,472),(560,440),(566,400),(546,292),(528,292),(522,340),(485,400),(432,432),(400,452),(335,436),(270,452),(235,432),(186,400),(144,340),(136,292)],26)
L=a.mean(2); cheek=np.median(L[int(300*k):int(340*k),int(190*k):int(250*k)]); o=a
for m,to in((mou,.82),(jaw,.78)): now=np.median(L[m>.85])/cheek; g=np.clip(to/now,.7,1); print('now',now.round(3),'times',g.round(3)); o=o*(1-m[...,None]*(1-g*np.array([1.03,1.0,.975],'f4')))
d=np.clip((G(L,7)-L)/14,0,1)*np.maximum(mou,jaw); o=o*(1-.20*d[...,None]); cv2.imwrite(sys.argv[2],o.clip(0,255).astype('u1')); cv2.imwrite('/tmp/st.jpg',np.hstack([cv2.resize(x,(900,900)) for x in(a,o)]))
