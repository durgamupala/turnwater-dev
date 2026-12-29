import json,struct
p='/home/user/tw/game/public/foot/hero30.glb'; b=open(p,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n])
N=j['nodes']
for a in j['animations']:
    ch=a['channels']; t={}
    for c in ch: t.setdefault(c['target']['path'],set()).add(N[c['target']['node']]['name'])
    print(a['name'],{k:len(v) for k,v in t.items()},'fingers',sum('index' in x for x in t.get('rotation',[])),sorted(t.get('translation',[]))[:8])
print([ (m['name'],[ (j['accessors'][q['attributes']['POSITION']]['count'],len(q.get('targets',[])),list(q['attributes'])) for q in m['primitives']]) for m in j['meshes']]); print([(m['name'],m.get('alphaMode')) for m in j['materials']]); print([(i.get('mimeType'),j['bufferViews'][i['bufferView']]['byteLength']) for i in j['images']])
print(j['scenes'],len(j['skins']),[len(s['joints']) for s in j['skins']])
