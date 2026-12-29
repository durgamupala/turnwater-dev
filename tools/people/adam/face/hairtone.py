# hairtone.py IN OUT : the photographs of front and side show his hair lit differently; where they meet a dark patch stood at the temple. One broad tone for all hair, its fine streaks stay; the sprouting edge is a little thinner
import sys,cv2,numpy as np
a=cv2.imread(sys.argv[1]).astype('f4'); T=a.shape[0]; K=T/2048; hm=cv2.resize(np.load('hair_map.npy'),(T,T)); G=lambda x,s:cv2.GaussianBlur(x,(0,0),s*K); ss=lambda x,p,q:(lambda t:t*t*(3-2*t))(np.clip((x-p)/(q-p),0,1))
L=a@np.array([.114,.587,.299],'f4'); m=(ss(hm,.35,.7)*(1-ss(G(L,3),60,95))).astype('f4'); lo=G(L*m,14)/(G(m,14)+1e-3); to=float(np.median(L[m>.8])*1.05); print('tone of hair',to,np.percentile(lo[m>.8],[5,50,95]).round(1)); g=np.clip(to/np.maximum(lo,6),.4,2.6)**.85; g=1+(g-1)*G(m,3)
o=a*g[...,None]; hi=G(o,1.2); o=o+(hi-o)*(.35*G(m,3))[...,None]   # and the bright streaks of the studio lamps calmer
cv2.imwrite(sys.argv[2],o.clip(0,255).astype('u1'))
