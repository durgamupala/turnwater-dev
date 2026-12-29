import sys,numpy as np,cv2; sys.path.insert(0,'rc'); from glb import read
V,N,uv,F,g=read(sys.argv[1]); im=cv2.imdecode(np.frombuffer(g['col'],'u1'),1); print(V.min(0),V.max(0),len(F),im.shape); np.savez(sys.argv[2],V=V,F=F,uv=uv,N=N,col=np.frombuffer(cv2.imencode('.png',im,[16,1])[1].tobytes(),'u1'))
