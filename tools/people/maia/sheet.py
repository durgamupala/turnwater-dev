import sys,cv2,numpy as np,glob
r=[]; 
for a in sys.argv[2:]: r.append(np.hstack([cv2.imread(f) for f in sorted(glob.glob(a+'_*.jpg'))]))
w=max(x.shape[1] for x in r); cv2.imwrite(sys.argv[1],np.vstack([np.pad(x,((0,0),(0,w-x.shape[1]),(0,0))) for x in r]))
