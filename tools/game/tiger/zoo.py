"""The other animals: python zoo.py DIR_OF_GLBS OUT_DIR. Turned so that they look to +z, stood on 0, sized in metres, thinned, given bones."""
import bpy,sys,numpy as np,math
from mathutils import Vector,Matrix
IN,OUT=sys.argv[-2:]
W=lambda p:(p[0],-p[2],p[1])
def load(f):
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=f'{IN}/{f}.glb')
    L=[o for o in bpy.data.objects if o.type=='MESH'];return L
def join(L):
    bpy.ops.object.select_all(action='DESELECT')
    for o in L: o.select_set(True)
    bpy.context.view_layer.objects.active=L[0]
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    if len(L)>1:bpy.ops.object.join()
    o=bpy.context.object;bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    for q in list(bpy.data.objects):
        if q is not o:bpy.data.objects.remove(q)
    return o
def co(o): a=np.empty(len(o.data.vertices)*3,np.float32);o.data.vertices.foreach_get('co',a);a=a.reshape(-1,3);return np.c_[a[:,0],a[:,2],-a[:,1]]   # back to y up
def fit(o,turn,high):
    c=co(o);o.data.transform(Matrix.Rotation(turn,4,'Z'));c=co(o);s=high/(c[:,1].max()-c[:,1].min());lo=c.min(0);hi=c.max(0)
    o.data.transform(Matrix.Scale(s,4)@Matrix.Translation(Vector(W((-(lo[0]+hi[0])/2,-lo[1],-(lo[2]+hi[2])/2)))));o.data.update()
def thin(o,n):
    t=sum(len(p.vertices)-2 for p in o.data.polygons)
    if t>n:
        m=o.modifiers.new('d','DECIMATE');m.ratio=n/t;bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier='d')
def weld(o):
    bpy.context.view_layer.objects.active=o;bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.remove_doubles(threshold=.0008);bpy.ops.object.mode_set(mode='OBJECT');o.data.shade_smooth()
def bones(o,B):
    ar=bpy.data.armatures.new('bones');ao=bpy.data.objects.new('bones',ar);bpy.context.collection.objects.link(ao);bpy.context.view_layer.objects.active=ao;bpy.ops.object.mode_set(mode='EDIT')
    for n,p,h,t in B:
        b=ar.edit_bones.new(n);b.head=W(h);b.tail=W(t);b.roll=0
        if p:b.parent=ar.edit_bones[p]
    ar.edit_bones[B[0][0]].use_deform=False;bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);ao.select_set(True);bpy.context.view_layer.objects.active=ao
    # by distance to the bones, soft: works on any mesh, closed or not
    c=co(o);seg=[(n,np.array(h,float),np.array(t,float)) for n,p,h,t in B[1:]];D=[]
    for n,h,t in seg:
        d=t-h;u=np.clip(((c-h)@d)/(d@d),0,1);e=np.linalg.norm(c-h-u[:,None]*d,axis=1)
        if n[-1] in 'LR' and n[:-1] in LEGS: e=np.where(c[:,0]*(1 if n[-1]=='L' else -1)<-.004,e+9,e)
        D.append(e)
    D=np.array(D);w=1/(D+.008)**5;k=np.sort(w,0)[-3];w=np.where(w>=k,w,0);w/=w.sum(0)
    for i,(n,h,t) in enumerate(seg):
        g=o.vertex_groups.new(name=n)
        for j in np.nonzero(w[i]>.01)[0]: g.add([int(j)],float(w[i,j]),'REPLACE')
    o.modifiers.new('a','ARMATURE').object=ao;o.parent=ao
LEGS=('blade','arm','fore','paw','thigh','shank','hock','toe','leg','foot')
def small(px):
    for i in bpy.data.images:
        if i.size[0]>px:i.scale(px,int(px*i.size[1]/i.size[0]))
def save(n,anim=False): bpy.ops.export_scene.gltf(filepath=f'{OUT}/{n}.glb',export_format='GLB',export_animations=anim,export_skins=True,export_yup=True,export_image_format='WEBP',export_image_quality=82)
def show(n,o): c=co(o);print(n,len(o.data.polygons),c.min(0).round(2),c.max(0).round(2))
J=sys.argv[1] if len(sys.argv)>3 else 'all'
def legs_at(o,hmax,zs):
    c=co(o)
    for lo,hi in hmax:
        for a,b in zs:
            k=(c[:,1]>lo)&(c[:,1]<hi)&(c[:,2]>a)&(c[:,2]<b)&(c[:,0]>0);print('  y',lo,'z',a,b,c[k].mean(0).round(3) if k.any() else None,k.sum())
if __name__=='__main__':
    o=join(load('b10454cd'));fit(o,0,.66);weld(o);thin(o,3600);small(1024);show('penguin',o);save('penguin')
    o=join(load('b363f8f4'));fit(o,0,1.35);weld(o);thin(o,5200);small(1024);show('flamingo',o)
    bones(o,[('root',None,(0,.80,-.1),(0,.80,0)),('body','root',(0,.82,-.28),(0,.86,.06)),('legs','root',(0,.72,-.05),(0,.0,.0)),('neck1','body',(0,.84,.10),(0,.90,.27)),('neck2','neck1',(0,.90,.27),(0,1.13,.30)),('neck3','neck2',(0,1.13,.30),(0,1.29,.27)),('head','neck3',(0,1.29,.27),(0,1.20,.42))]);save('flamingo')
    o=join(load('ff2875fb'));fit(o,0,1.5);o.data.transform(Matrix.Diagonal((1.22,1,1,1)));weld(o);thin(o,7000);small(1024);show('zebra',o)
    B=[('root',None,(0,1.1,-.5),(0,1.1,-.4)),('hips','root',(0,1.12,-.45),(0,1.08,-.85)),('spine1','root',(0,1.10,-.45),(0,1.08,-.05)),('chest','spine1',(0,1.08,-.05),(0,1.05,.42)),('neck1','chest',(0,1.05,.42),(0,1.20,.64)),('head','neck1',(0,1.26,.72),(0,1.02,1.0)),('tail0','hips',(0,1.15,-.98),(0,.75,-1.05))]
    for s,x in(('L',1),('R',-1)):
        g=lambda a,b,c:(a*x*1.1,b,c)
        B+=[('arm'+s,'chest',g(.12,.92,.30),g(.12,.70,.25)),('fore'+s,'arm'+s,g(.12,.70,.25),g(.11,.40,.09)),('paw'+s,'fore'+s,g(.11,.40,.09),g(.11,.02,.04)),('thigh'+s,'hips',g(.11,1.0,-.66),g(.12,.74,-.60)),('shank'+s,'thigh'+s,g(.12,.74,-.60),g(.108,.50,-.66)),('hock'+s,'shank'+s,g(.108,.50,-.66),g(.109,.02,-.35))]
    bones(o,B);save('zebra')
