import sys,re,json,subprocess,os,time,html
UA="TurnwaterAudioBot/1.0 (https://turnwater.app)"
def get(u,out=None):
    a=['curl','-s','-L','--max-time','300','-A',UA,u]
    if out: a+=['-o',out]
    return subprocess.run(a,capture_output=True).stdout
meta={}
if os.path.exists(os.environ.get('META','/tmp/snd/raw/oga_meta.json')): meta=json.load(open(os.environ.get('META','/tmp/snd/raw/oga_meta.json')))
for slug in sys.argv[1:]:
    h=get('https://opengameart.org/content/'+slug).decode('utf8','ignore')
    title=html.unescape(re.search(r'<title>(.*?)\|',h).group(1).strip()) if '<title>' in h else slug
    au=re.search(r'Author:.*?<a href="/users/[^"]+">([^<]+)',h,re.S)
    lic=re.findall(r'/licenses/[^"]+|creativecommons.org/[^"]+',h)
    lics=sorted(set(re.findall(r'class=[\'"]license-name[\'"]>([^<]+)',h)))
    files=sorted(set(re.findall(r'https://opengameart.org/sites/default/files/[^"\']+',h)))
    files=[f for f in files if re.search(r'\.(ogg|wav|mp3|flac|zip)$',f,re.I)]
    d=f'/tmp/snd/raw2/oga/{slug}'; os.makedirs(d,exist_ok=True)
    for f in files:
        fn=os.path.join(d,os.path.basename(f))
        if not os.path.exists(fn): get(f,fn)
    meta[slug]=dict(title=title,author=au.group(1) if au else '',licences=lics,files=files,url='https://opengameart.org/content/'+slug)
    print(slug,'|',title,'|',meta[slug]['author'],'|',lics,'|',[os.path.basename(f) for f in files])
    time.sleep(0.5)
json.dump(meta,open(os.environ.get('META','/tmp/snd/raw/oga_meta.json'),'w'),indent=1)
