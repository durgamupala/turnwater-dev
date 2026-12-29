import sys,numpy as np,mediapipe as mp; from mediapipe.tasks import python as P; from mediapipe.tasks.python import vision as v
def face(p):
    d=v.FaceLandmarker.create_from_options(v.FaceLandmarkerOptions(base_options=P.BaseOptions(model_asset_path='/home/user/maia/rc/face_landmarker.task'),num_faces=1)); i=mp.Image.create_from_file(p); r=d.detect(i); return np.array([[q.x*i.width,q.y*i.height,q.z*i.width] for q in r.face_landmarks[0]]) if r.face_landmarks else None
def hand(p):
    d=v.HandLandmarker.create_from_options(v.HandLandmarkerOptions(base_options=P.BaseOptions(model_asset_path='/home/user/her/rc/hand_landmarker.task'),num_hands=1)); i=mp.Image.create_from_file(p); r=d.detect(i); return np.array([[q.x*i.width,q.y*i.height] for q in r.hand_landmarks[0]]) if r.hand_landmarks else None
if __name__=='__main__':
    print(face('pics/head_front.png').shape); print(hand('pics/hand2.png').round())
