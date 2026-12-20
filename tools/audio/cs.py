import sys,json,time,urllib.request,urllib.parse
UA="TurnwaterAudioBot/1.0 (https://turnwater.app)"
def get(url):
    import subprocess
    for i in range(5):
        p=subprocess.run(['curl','-s','-L','--max-time','120','-A',UA,'-w','\n%{http_code}',url],capture_output=True)
        body,_,code=p.stdout.rpartition(b'\n')
        if code==b'200': return body
        time.sleep(8*(i+1))
    raise Exception('fail '+code.decode())
def search(q,n=30):
    p=dict(action='query',generator='search',gsrnamespace=6,gsrsearch=q+' filetype:audio',gsrlimit=n,prop='imageinfo',iiprop='url|extmetadata|size|mime',format='json')
    d=json.loads(get('https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(p)))
    out=[]
    for pg in d.get('query',{}).get('pages',{}).values():
        ii=pg['imageinfo'][0]; m=ii.get('extmetadata',{})
        g=lambda k:m.get(k,{}).get('value','')
        out.append(dict(title=pg['title'],url=ii['url'],size=ii['size'],mime=ii['mime'],lic=g('LicenseShortName'),licurl=g('LicenseUrl'),artist=g('Artist')[:80],desc=g('ImageDescription')[:150],dur=ii.get('duration')))
    return out
if __name__=='__main__':
    for r in search(sys.argv[1]):
        print(f"{r['size']//1024:6d}K {r['lic'][:14]:14s} {r['title'][:70]} | {r['desc'][:80]}")
