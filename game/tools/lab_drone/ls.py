import urllib.request,re,sys,json,urllib.parse
B='https://kyfromabove.s3.us-west-2.amazonaws.com/'
def ls(p,maxn=10**6):
    out=[];tok=None
    while True:
        u=B+'?list-type=2&prefix='+urllib.parse.quote(p)+('&continuation-token='+urllib.parse.quote(tok) if tok else '')
        t=urllib.request.urlopen(u,timeout=60).read().decode();out+=list(zip(re.findall('<Key>([^<]+)',t),map(int,re.findall('<Size>([^<]+)',t))))
        m=re.search('<NextContinuationToken>([^<]+)',t)
        if not m or len(out)>=maxn:return out
        tok=m[1]
if __name__=='__main__':
    for s in ['KY_KYAPED_2022_Season2_3IN','KY_KYAPED_2023_Season1_3IN','KY_KYAPED_2023_Season2_3IN','KY_KYAPED_2024_Season1_3IN']:
        o=[x for x in ls('imagery/orthos/Phase3/'+s+'/') if x[0].endswith('.tif')];json.dump(o,open('/tmp/lab/out/f_drone/tmp/ky/'+s+'.json','w'));print(s,len(o),o[:2])
    for p in ['elevation/DEM/Phase3/','imagery/obliques/Phase3/','imagery/orthos/Phase3/Metadata/']:
        o=ls(p,1000);print(p,len(o),o[:6])
