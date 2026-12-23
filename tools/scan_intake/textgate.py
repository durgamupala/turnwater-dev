# textgate.py VIEWDIR rawtex.png painted.png id [view,x,y,rx[,ry] ...]
# Reads the 6 rendered views of an item for writing (OCR at 12 turns), maps hits (and hand-marked spots, in 900 px view pixels) back through
# the UV picture onto the texture and paints them out. Prints the words. It only sees flat dark-on-light style writing: see REPORT.
import sys,json
sys.path.insert(0,'/tmp/lab/out/b_scans/tmp/py')
import numpy as np, cv2
from rapidocr_onnxruntime import RapidOCR
V,ti,to,k=sys.argv[1:5]; marks=[list(map(float,m.split(','))) for m in sys.argv[5:]]
im=cv2.imread(f'{V}/{k}.png'); uv=cv2.imread(f'{V}/{k}_uv.png')[:,:,::-1].astype(int); S=im.shape[0]
ocr=RapidOCR(); ocr.text_score=.3; P=ocr.text_detector.postprocess_op; P.thresh=.2; P.box_thresh=.35; C=cv2.createCLAHE(3,(8,8))
tex=cv2.imread(ti); mask=np.zeros(tex.shape[:2] if tex is not None else (8,8),np.uint8); H,W=mask.shape; words=[]
def lay(i,m):
    q=uv[:,i*S:(i+1)*S][m>0]; q=q[q.sum(1)>0]; x=(q[:,0]*16+q[:,1]//16)/4095*W; y=((q[:,1]%16)*256+q[:,2])/4095*H
    for X,Y in zip(x.astype(int),y.astype(int)): cv2.circle(mask,(min(X,W-1),min(Y,H-1)),max(2,W//500),255,-1)
import os
for i in range(0 if os.environ.get('NOOCR') else 6):
    a=cv2.cvtColor(C.apply(cv2.cvtColor(im[:,i*S:(i+1)*S],6)),8)
    for r in range(0,360,30):
        M=cv2.getRotationMatrix2D((S/2,S/2),r,1); q,_=ocr(cv2.warpAffine(a,M,(S,S),borderValue=(144,141,138)))
        for box,t,c in q or []:
            t=''.join(ch for ch in t if ch.isalnum())
            if float(c)<.5 or len(t)<2: continue
            words.append([i,r,t,round(float(c),2)]); m=np.zeros((S,S),np.uint8); cv2.fillPoly(m,[np.array(box).astype(np.int32)],255)
            lay(i,cv2.warpAffine(cv2.dilate(m,np.ones((9,9))),M,(S,S),flags=cv2.WARP_INVERSE_MAP))
for v,x,y,rx,*ry in marks: m=np.zeros((S,S),np.uint8); cv2.ellipse(m,(int(x),int(y)),(int(rx),int(ry[0] if ry else rx)),0,0,360,255,-1); lay(int(v),m)
if mask.any() and tex is not None: cv2.imwrite(to+'.mask.png',cv2.dilate(mask,np.ones((5,5)))); cv2.imwrite(to,cv2.inpaint(tex,mask,5,cv2.INPAINT_TELEA))
print(json.dumps({'id':k,'words':words[:12],'n':len(words),'marks':len(marks),'painted_share':round(float((mask>0).mean()),4)},ensure_ascii=False))
