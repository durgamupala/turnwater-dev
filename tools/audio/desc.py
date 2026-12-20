import sys,re,html,subprocess,json
UA="TurnwaterAudioBot/1.0 (https://turnwater.app)"
out={}
for s in sys.argv[1:]:
    h=subprocess.run(['curl','-s','-A',UA,'https://opengameart.org/content/'+s],capture_output=True).stdout.decode('utf8','ignore')
    m=re.search(r'field-name-body.*?<div class="field-item even"[^>]*>(.*?)</div>',h,re.S)
    au=re.search(r'Author:.*?<a href="/users/[^"]+">([^<]+)',h,re.S)
    t=re.search(r'<title>(.*?)\|',h)
    lic=re.findall(r'class=[\'"]license-name[\'"]>([^<]+)',h)
    licurl=re.findall(r"license-icon'><a href='([^']+)'",h)
    d=re.sub(r'\s+',' ',re.sub('<[^>]+>',' ',html.unescape(m.group(1)))).strip() if m else ''
    out[s]=dict(title=html.unescape(t.group(1).strip()) if t else s,author=au.group(1) if au else '',licences=lic,licence_urls=licurl,desc=d[:500],url='https://opengameart.org/content/'+s)
    print(s,'|',out[s]['author'],'|',lic,'|',d[:250])
json.dump(out,open('/tmp/snd/raw/desc.json','w'),indent=1)
