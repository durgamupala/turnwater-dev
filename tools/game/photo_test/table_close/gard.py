import sys; sys.path.insert(0,'/tmp/w10')
from pg import *
import pg
cam=(-2.2,1.55,4.75,-2.2,1.30,9.75,96); R='c.rotateZ(Math.PI/2);c.updateMatrixWorld(true);'
im=shot(cam,R).rotate(90,expand=True); print(im.size); im.save('gard.png'); im.resize((1376,768),1).crop((0,0,1376,768)).save('gard_in.png')
pg.CAM=pg.CAM+R; d,pv,at,H=depth(cam); np.savez('gard.npz',d=d,pv=pv,at=at,H=H)
