import sys;sys.argv=['zoo.py',sys.argv[-2],sys.argv[-1]]
from zoo import *
L=load('522c042a')
for o in L: print(o.name,len(o.data.polygons),[m.name for m in o.data.materials])
K=[o for o in L if len(o.data.polygons)>1000];[bpy.data.objects.remove(o) for o in L if o not in K]
for o in K:
    for m in list(o.modifiers): o.modifiers.remove(m)
    o.vertex_groups.clear()
o=join(K);c=co(o);print(c.min(0),c.max(0));fit(o,0,4.3);small(1024);show('giraffe',o)
bones(o,[('root',None,(0,2,-.5),(0,2,0)),('body','root',(0,2.0,-.9),(0,2.1,.35)),('legs','root',(0,1.3,0),(0,0,0)),('neck1','body',(0,2.3,.5),(0,3.0,.8)),('neck2','neck1',(0,3.0,.8),(0,3.75,1.1)),('head','neck2',(0,3.9,1.15),(0,3.8,1.5))]);save('giraffe')
L=load('e3244268');K=[o for o in L if len(o.data.polygons)>1000]
for o in K:
    for m in list(o.modifiers): o.modifiers.remove(m)
    o.vertex_groups.clear()
[bpy.data.objects.remove(o) for o in L if o not in K]
o=join(K);o.data.transform(Matrix.Rotation(math.pi/2,4,'X'));fit(o,0,1.4);weld(o);thin(o,5200);small(1024);show('hippo',o);save('hippo')
