# marks.py OUT_DIR name=picture ... : the 478 marks of a face, in dots of the picture
import sys,numpy as np,mediapipe as mp,cv2; from mediapipe.tasks import python as P; from mediapipe.tasks.python import vision as v
D=v.FaceLandmarker.create_from_options(v.FaceLandmarkerOptions(base_options=P.BaseOptions(model_asset_path='/home/user/maia/rc/face_landmarker.task'),num_faces=1,min_face_detection_confidence=.2))
for a in sys.argv[2:]:
    n,p=a.split('='); i=mp.Image.create_from_file(p); r=D.detect(i)
    if not r.face_landmarks: print(n,'no face'); continue
    q=np.array([[x.x*i.width,x.y*i.height,x.z*i.width] for x in r.face_landmarks[0]]); np.save(f'{sys.argv[1]}/{n}.npy',q); im=cv2.imread(p); [cv2.circle(im,(int(x),int(y)),2,(0,255,0),-1) for x,y,_ in q]; cv2.imwrite(f'/tmp/m_{n}.jpg',im); print(n,i.width,q[[1,33,263,61,291,152]].round().tolist())
