import rasterio,json,os,re,sys,numpy as np
from rasterio.windows import Window
from PIL import Image
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='100')
T='/tmp/lab/out/f_drone/tmp/';i=int(sys.argv[1]);size=float(sys.argv[2]);H=json.load(open(T+'hunt.json'))[i];s,k,x,y=H
U='/vsicurl/https://kyfromabove.s3.us-west-2.amazonaws.com/'
with rasterio.open(U+k) as d:
    n=int(size/.0762);cx=(x+150)*16;cy=(y+150)*16;c0=int(np.clip(cx-n//2,0,d.width-n));r0=int(np.clip(cy-n//2,0,d.height-n))
    a=d.read([1,2,3],window=Window(c0,r0,n,n)).transpose(1,2,0);b=rasterio.windows.bounds(Window(c0,r0,n,n),d.transform)
    print(k,'px',n,'bounds ft',b,'tags',{q:v for q,v in d.tags().items() if 'DATE' in q})
Image.fromarray(a).save(T+f'src{i}.png');cx,cy=(b[0]+b[2])/2,(b[1]+b[3])/2
from pyproj import Transformer
print('lonlat',Transformer.from_crs(3089,4326,always_xy=True).transform(cx,cy))
t=re.search(r'N\d+E\d+',k)[0]
sys.path.insert(0,T+'scripts');from ls import ls
D=[q for q,_ in ls('elevation/DEM/Phase3/'+t) if q.endswith('.tif')] or [q for q,_ in ls('elevation/DEM/Phase2/'+t) if q.endswith('.tif')];print(D)
with rasterio.open(U+D[0]) as d:
    w=rasterio.windows.from_bounds(*b,d.transform);e=d.read(1,window=w)*.3048;print('dem',e.shape,e.min(),e.max());np.save(T+f'dem{i}.npy',e)
json.dump(dict(key=k,bounds=b,dem=D[0],cx=cx,cy=cy),open(T+f'src{i}.json','w'))
v=Image.fromarray(a);v.resize((1200,1200),Image.LANCZOS).save(T+f'src{i}_s.jpg',quality=92)
m=n//2;v.crop((m-600,m-600,m+600,m+600)).save(T+f'src{i}_c.jpg',quality=92)
