import json,subprocess,sys,time,urllib.parse,os
UA="TurnwaterAudioBot/1.0 (https://turnwater.app)"
def api(q):
    u="https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(dict(action='query',generator='search',gsrnamespace=6,gsrsearch=q+' filetype:audio',gsrlimit=30,prop='imageinfo',iiprop='url|extmetadata|size|mime',format='json'))
    for i in range(4):
        p=subprocess.run(['curl','-s','-w','\n%{http_code}','-A',UA,u],capture_output=True,text=True); body,code=p.stdout.rsplit('\n',1)
        if code=='200': return json.loads(body)
        time.sleep(20*(i+1))
    print('fail',code); return {}
out={}
for q in sys.argv[1:]:
    d=api(q); 
    for pg in d.get('query',{}).get('pages',{}).values():
        ii=pg['imageinfo'][0]; em=ii.get('extmetadata',{})
        lic=em.get('LicenseShortName',{}).get('value',''); 
        if not any(k in lic for k in ('CC0','Public domain','PD','CC BY 4','CC BY 3','CC BY 2','CC BY-SA')): continue
        dur=ii.get('size',0)
        out[pg['title']]=dict(url=ii['url'],lic=lic,artist=em.get('Artist',{}).get('value','')[:80],size=ii['size'],q=q,page='https://commons.wikimedia.org/wiki/'+urllib.parse.quote(pg['title'].replace(' ','_')))
        print(q,'|',pg['title'][:70],'|',lic,'|',ii['size']//1024,'KB')
    time.sleep(8)
f='/tmp/snd/raw2/commons.json'; old=json.load(open(f)) if os.path.exists(f) else {}; old.update(out); json.dump(old,open(f,'w'),indent=1)
