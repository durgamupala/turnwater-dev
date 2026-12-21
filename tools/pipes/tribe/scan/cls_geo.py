# geometric class map for a scan rig: Head-weighted faces + hands keep (2 = skin), everything else = 4 (dropped cloth)
import bpy, sys, os, numpy as np
from PIL import Image, ImageDraw
a=sys.argv[sys.argv.index('--')+1:]; RIG,OUT=a[:2]; HW=float(a[2]) if len(a)>2 else 0.5
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=RIG)
so=next(o for o in bpy.data.objects if o.type=='MESH' and o.name.endswith('_scan')); me=so.data
def vw(pred):
    gi={g.index for g in so.vertex_groups if pred(g.name)}; w=np.zeros(len(me.vertices))
    for v in me.vertices: w[v.index]=sum(g.weight for g in v.groups if g.group in gi)
    return w
hd=vw(lambda n:n in('Head',)); nkw=vw(lambda n:n.startswith('neck')); oth=vw(lambda n:not(n=='Head' or n.startswith('neck') or 'hand' in n or any(f in n for f in('thumb','index','middle','ring','pinky')))); hn=vw(lambda n:'hand' in n or any(f in n for f in('thumb','index','middle','ring','pinky')))
import colorsys
img=None
for n in so.active_material.node_tree.nodes if so.active_material else []:
    if n.type=='TEX_IMAGE' and n.image: img=n.image
TW,TH=img.size; tp=np.empty(TW*TH*4,np.float32); img.pixels.foreach_get(tp); tp=tp.reshape(TH,TW,4)
def skinish(u,v):
    r,g,b=tp[int(v%1*TH)%TH,int(u%1*TW)%TW,:3]; h,s,vv=colorsys.rgb_to_hsv(r,g,b)
    return (h<0.12 or h>0.95) and s>0.15 and vv>0.15
NECK=os.environ.get('CLS_NECK','1')=='1'; HANDS=os.environ.get('CLS_HANDS','0')=='1'
W=2048; im=Image.new('L',(W,W),4); dr=ImageDraw.Draw(im); uv=me.uv_layers.active.data; nk=0; kept=[]
for p in me.polygons:
    vs=p.vertices; h=np.mean([hd[v] for v in vs]); k=np.mean([hn[v] for v in vs])
    nw=np.mean([nkw[v] for v in vs])
    ok=h>HW or (HANDS and k>0.5)
    if max(oth[v] for v in vs)>float(os.environ.get('CLS_OTH','0.15')): ok=False; kept_o=1
    if not ok and NECK and nw+h>0.5 and max(oth[v] for v in vs)<=float(os.environ.get('CLS_OTH','0.15')):
        cu=sum(uv[l].uv[0] for l in p.loop_indices)/len(p.loop_indices); cv=sum(uv[l].uv[1] for l in p.loop_indices)/len(p.loop_indices)
        ok=skinish(cu,cv)
    if ok: kept.append(p.index)
# drop small kept islands (scan is unwelded: weld by rounded position); floating neck shreds
co=np.array([v.co[:] for v in me.vertices]); key=np.round(co*2000).astype(np.int64)
_,wid=np.unique(key,axis=0,return_inverse=True); wid=wid.ravel()
par=list(range(len(kept))); 
def f_(i):
    while par[i]!=i: par[i]=par[par[i]]; i=par[i]
    return i
own={}
for qi,pi in enumerate(kept):
    for v in me.polygons[pi].vertices:
        w=wid[v]
        if w in own: a_,b_=f_(qi),f_(own[w]); par[a_]=b_
        else: own[w]=qi
import collections
cnt=collections.Counter(f_(i) for i in range(len(kept))); MINF=int(os.environ.get('CLS_MINF','300'))
for qi,pi in enumerate(kept):
    if cnt[f_(qi)]<MINF: continue
    p=me.polygons[pi]; nk+=1; dr.polygon([(uv[l].uv[0]%1*W,(1-uv[l].uv[1]%1)*W) for l in p.loop_indices],fill=2)
print('CLS islands',sorted(cnt.values())[-5:],sum(1 for c in cnt.values() if c<MINF))
im.save(OUT); print('CLS_GEO',OUT,nk,len(me.polygons))
