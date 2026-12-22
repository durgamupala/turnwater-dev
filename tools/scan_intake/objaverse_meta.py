# Objaverse 1.0 metadata -> compact jsonl of CC0 / CC-BY rows only. Gentle: one file at a time, backs off on 429.
import gzip,json,subprocess,sys,time,os,collections
out=sys.argv[1]; a,b=int(sys.argv[2]),int(sys.argv[3]); done=out+'/obja_done'; os.makedirs(done,exist_ok=True)
for i in range(a,b):
    n=f'{i//1000:03d}-{i%1000:03d}'; o=f'{done}/{n}.jsonl'
    if os.path.exists(o): continue
    t=f'{out}/raw_{n}.gz'
    for k in range(8):
        c=subprocess.run(['curl','-sL','-m','120','-o',t,'-w','%{http_code}',f'https://huggingface.co/datasets/allenai/objaverse/resolve/main/metadata/{n}.json.gz'],capture_output=True,text=True).stdout
        if c=='200': break
        time.sleep(20)
    if c!='200': print('FAIL',n,c,flush=True); continue
    d=json.load(gzip.open(t)); lic=collections.Counter(); rows=[]
    for uid,m in d.items():
        l=m.get('license'); lic[l]+=1
        if l not in('cc0','by'): continue
        rows.append(json.dumps({'uid':uid,'name':m.get('name'),'tags':[x['name'] for x in m.get('tags',[])],'cats':[x['name'] for x in m.get('categories',[])],'lic':l,'faces':m.get('faceCount'),'desc':(m.get('description') or '')[:400],'user':(m.get('user') or {}).get('username'),'disp':(m.get('user') or {}).get('displayName'),'likes':m.get('likeCount'),'views':m.get('viewCount'),'thumb':next((x['url'] for x in sorted((m.get('thumbnails') or {}).get('images',[]),key=lambda x:abs((x.get('width') or 0)-400))),None)}))
    open(o+'.t','w').write('\n'.join(rows)+'\n'); os.rename(o+'.t',o); json.dump(lic,open(f'{done}/{n}.lic','w'))
    print(n,os.path.getsize(t),len(d),len(rows),flush=True); os.remove(t); time.sleep(.5)
