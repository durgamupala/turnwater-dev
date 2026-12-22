import rasterio,json,random,os,re,numpy as np
from scipy import ndimage as nd
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='60')
T='/tmp/lab/out/f_drone/tmp/';L=[]
for s in ['KY_KYAPED_2023_Season1_3IN','KY_KYAPED_2024_Season1_3IN','KY_KYAPED_2023_Season2_3IN']:
    for k,_ in json.load(open(T+'ky/'+s+'.json')):
        m=re.search(r'N(\d+)E(\d+)',k);n,e=int(m[1]),int(m[2])
        if (40<=n<=85 and 305<=e<=356) or (135<=n<=185 and 270<=e<=305) or (e<200):L.append(k)
random.seed(5);print(len(L));L=random.sample(L,460);P=1250;W=300  # px size 1.22 m, window 366 m
def g(k):
    try:
        with rasterio.open('/vsicurl/https://kyfromabove.s3.us-west-2.amazonaws.com/'+k) as d:a=d.read([1,2,3],out_shape=(3,P,P)).transpose(1,2,0).astype('f4')
    except Exception: return []
    Y=a.mean(2);sat=a.max(2)-a.min(2);bright=(Y>205)|((Y>150)&(sat<14));loc=nd.uniform_filter(Y,9);sd=np.sqrt(np.maximum(nd.uniform_filter(Y*Y,9)-loc**2,0));rough=(sd>17)
    G=(a[...,1]-a[...,0]);out=[]
    sm=a[::4,::4]
    for y in range(0,P-W,75):
        for x in range(0,P-W,75):
            b=bright[y:y+W,x:x+W].mean();r=rough[y:y+W,x:x+W].mean()
            if (Y[y:y+W,x:x+W]==0).mean()>.001:continue
            s=nd.uniform_filter(a[y:y+W,x:x+W],(15,15,1))[7::15,7::15].reshape(-1,3);g=s[:,1]-s[:,0]
            sc=min(np.std(g),9)+.35*min(np.std(s.mean(1)),25)-900*b-22*max(0,r-.12)-10*max(0,.03-r)
            out.append((sc,k,x,y,a[y:y+W,x:x+W].astype('u1')))
    out.sort(key=lambda t:-t[0]);return out[:1]
with ThreadPoolExecutor(12) as ex:R=[o for r in ex.map(g,L) for o in r]
R.sort(key=lambda t:-t[0]);json.dump([(float(s),k,x,y) for s,k,x,y,_ in R[:60]],open(T+'hunt.json','w'))
S=Image.new('RGB',(6*300,5*300));D=ImageDraw.Draw(S)
for i,(s,k,x,y,a) in enumerate(R[:30]):
    S.paste(Image.fromarray(a),((i%6)*300,(i//6)*300));D.text(((i%6)*300+4,(i//6)*300+4),f'{i} {s:.0f}',fill='yellow',stroke_width=2,stroke_fill='black')
S.save(T+'hunt.jpg')
