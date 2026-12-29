import sys; sys.path.insert(0,'rc'); import lm,numpy as np,cv2
for a in sys.argv[1:]:
    n,p=a.split('='); q=lm.face(p); print(n,None if q is None else q[[1,33,263,61,291,152]].round().tolist())
    if q is None: continue
    np.save('lm_%s.npy'%n,q); im=cv2.imread(p); [cv2.circle(im,(int(a),int(b)),2,(0,255,0),-1) for a,b,_ in q]; cv2.imwrite('/tmp/%s_lm.jpg'%n,im)
