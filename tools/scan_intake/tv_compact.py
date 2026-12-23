import json,sys,collections,re
d=json.load(open(sys.argv[1])); print(len(d)); lic=collections.Counter(v['license'] for v in d.values()); print(lic)
f=open(sys.argv[2],'w'); n=0
for u,v in d.items():
    if v['license'] not in('CC Attribution','CC0 Public Domain'): continue
    n+=1; f.write(json.dumps({'uid':u,'name':v['name'],'desc':(v['description'] or '')[:400],'user':v['user'],'disp':v['user_display'],'tags':v['tags'],'cats':v['categories'],'faces':v['faceCount'],'tex':v['max_texture'],'pbr':v['pbrType'],'lic':v['license'],'glb':v['glb_paths'],'rig':v['isRigged']})+'\n')
print('kept',n)
