# headpics.py : the mended pictures into head.pkl (colour, relief, shine), nothing else changes
import pickle,cv2,numpy as np
d=pickle.load(open('/home/user/face/head_before_mend.pkl','rb')); h=[q for q in d['parts'] if q['name']=='woman_head'][0]; J=lambda a,s,q:cv2.imencode('.jpg',cv2.resize(a,(s,s),interpolation=cv2.INTER_AREA) if a.shape[0]!=s else a,[1,q])[1].tobytes()
h['col']=J((cv2.imread('/home/user/face/h_col.png')*[.88,.89,.90]).clip(0,255).astype('u1'),2048,95); h['nrm']=J(cv2.imread('/home/user/face/h_nrm.png'),2048,95); h['mr']=J(cv2.imread('/home/user/face/h_ro.png'),1024,93); pickle.dump(d,open('/home/user/face/head.pkl','wb'))
