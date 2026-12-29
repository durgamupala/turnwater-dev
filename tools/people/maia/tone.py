# tone.py : colour of the same places on her photograph and on the drawn face (blue green red), after pair.sh
import cv2,numpy as np; i=cv2.imread('/tmp/pair.jpg'); pts=dict(forehead=(500,170),foreL=(400,200),foreR=(620,200),cheekL=(330,520),cheekR=(680,520),nose=(510,440),chin=(520,720),jawL=(300,600),jawR=(700,620),neck=(520,840),lip=(515,650),iris=(385,388),plait=(260,700),hair=(260,150))
for n,(x,y) in pts.items():
    g=lambda ox,oy:i[oy+y-9:oy+y+9,ox+x-9:ox+x+9].reshape(-1,3).mean(0).round().astype(int); print('%-9s photo %s figure %s   laugh photo %s figure %s'%(n,g(0,0),g(1000,0),g(0,900),g(1000,900)))
