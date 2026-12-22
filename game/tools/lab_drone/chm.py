import laspy,json,numpy as np
from scipy import ndimage as nd
from PIL import Image
T='/tmp/lab/out/f_drone/tmp/';m=json.load(open(T+'src16.json'));b=m['bounds'];p=laspy.read(T+'ky/pc.laz');x,y,z=np.array(p.x),np.array(p.y),np.array(p.z);cl=np.array(p.classification)
k=(x>b[0])&(x<b[2])&(y>b[1])&(y<b[3]);x,y,z,cl=x[k],y[k],z[k],cl[k];print(k.sum(),'pts, per m2',k.sum()/470**2,'classes',dict(zip(*np.unique(cl,return_counts=True))),'z',z.min(),z.max())
dem=np.load(T+'dem16.npy');n=dem.shape[0];fx=(x-b[0])/(b[2]-b[0]);fy=(b[3]-y)/(b[3]-b[1]);g=nd.map_coordinates(dem,[fy*n-.5,fx*n-.5],order=1,mode='nearest')
zz=z*(.3048 if z.max()>400 else 1);h=zz-g;print('h pct',np.percentile(h,[1,50,90,95,99,99.9]))
N=940;c=np.zeros((N,N),'f4');ok=(cl!=7)&(cl!=18)&(h<30);np.maximum.at(c,((fy[ok]*N).astype(int).clip(0,N-1),(fx[ok]*N).astype(int).clip(0,N-1)),h[ok].astype('f4'));c=nd.grey_closing(c,3)
np.save(T+'chm.npy',c);Image.fromarray(np.uint8(np.clip(c*16,0,255))).save(T+'chm.png')
