"""Madam's bones: python rig.py DIR OUT.glb (inside Blender's python module)"""
import bpy,sys,numpy as np,math
from mathutils import Vector
D,OUT=sys.argv[-2:];a=np.load(D+'/low.npz');bpy.ops.wm.read_factory_settings(use_empty=True)
W=lambda p:(p[0],-p[2],p[1])                      # y up to z up
def mat(name,col=None,nor=None,rough=.85,base=(1,1,1,1)):
    m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Roughness'].default_value=rough;b.inputs['Base Color'].default_value=base
    if col:
        t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(col);m.node_tree.links.new(t.outputs[0],b.inputs['Base Color'])
    if nor:
        t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(nor);t.image.colorspace_settings.name='Non-Color';k=m.node_tree.nodes.new('ShaderNodeNormalMap');m.node_tree.links.new(t.outputs[0],k.inputs['Color']);m.node_tree.links.new(k.outputs[0],b.inputs['Normal'])
    return m
V,F,f,uv=a['V'],a['F'],a['f'],a['uv'];me=bpy.data.meshes.new('madam');me.from_pydata([W(p) for p in V],[],[list(map(int,t)) for t in F]);ob=bpy.data.objects.new('madam',me);bpy.context.collection.objects.link(ob)
l=me.uv_layers.new(name='uv');l.data.foreach_set('uv',uv[f.reshape(-1)].astype(np.float32).reshape(-1));me.materials.append(mat('skin',D+'/skin.png',D+'/hair.png'));me.shade_smooth()
S=1.15;hd=lambda p:tuple((np.array(p)-[0,.93,.80])*S+[0,.93,.80])
B=[('root',None,(0,.80,-.50),(0,.80,-.40)),('hips','root',(0,.80,-.40),(0,.80,-.62)),('spine1','root',(0,.80,-.40),(0,.79,-.12)),('spine2','spine1',(0,.79,-.12),(0,.79,.16)),('chest','spine2',(0,.79,.16),(0,.80,.46)),
 ('neck1','chest',(0,.80,.46),(0,.865,.62)),('neck2','neck1',(0,.865,.62),(0,.925,.79)),('head','neck2',(0,.925,.79),hd((0,.96,1.08)))]
T=[(.835,-.66),(.770,-.79),(.640,-.875),(.480,-.920),(.335,-.975),(.235,-1.065),(.200,-1.18),(.225,-1.30),(.285,-1.39)];T=[T[0],T[1],T[2],T[3],T[4],T[6],T[8]]
for i in range(6): B.append((f'tail{i}','hips' if i==0 else f'tail{i-1}',(0,*T[i]),(0,*T[i+1])))
for s,x in(('L',1),('R',-1)):
    g=lambda p:(p[0]*x,p[1],p[2])
    B+=[('ear'+s,'head',g(hd((.086,1.035,.835))),g(hd((.100,1.12,.82)))),
     ('blade'+s,'chest',g((.085,.865,.30)),g((.145,.640,.440))),('arm'+s,'blade'+s,g((.145,.640,.440)),g((.158,.490,.298))),('fore'+s,'arm'+s,g((.158,.490,.298)),g((.134,.155,.350))),('paw'+s,'fore'+s,g((.134,.155,.350)),g((.136,.035,.47))),
     ('thigh'+s,'hips',g((.105,.730,-.500)),g((.155,.475,-.355))),('shank'+s,'thigh'+s,g((.155,.475,-.355)),g((.140,.275,-.625))),('hock'+s,'shank'+s,g((.140,.275,-.625)),g((.137,.075,-.585))),('toe'+s,'hock'+s,g((.137,.075,-.585)),g((.137,.03,-.48)))]
ar=bpy.data.armatures.new('bones');ao=bpy.data.objects.new('bones',ar);bpy.context.collection.objects.link(ao);bpy.context.view_layer.objects.active=ao;bpy.ops.object.mode_set(mode='EDIT')
for n,p,h,t in B:
    b=ar.edit_bones.new(n);b.head=W(h);b.tail=W(t);b.roll=0
    if p:b.parent=ar.edit_bones[p]
ar.edit_bones['root'].use_deform=False;bpy.ops.object.mode_set(mode='OBJECT')
ob.select_set(True);ao.select_set(True);bpy.ops.object.parent_set(type='ARMATURE_AUTO')
none=[v.index for v in me.vertices if not v.groups];print('no bone',len(none))
bpy.context.view_layer.objects.active=ob;bpy.ops.object.mode_set(mode='WEIGHT_PAINT');bpy.ops.object.vertex_group_smooth(group_select_mode='ALL',factor=.5,repeat=2);bpy.ops.object.vertex_group_limit_total(limit=4);bpy.ops.object.vertex_group_normalize_all(lock_active=False);bpy.ops.object.mode_set(mode='OBJECT')
# only the head bone moves the face, or it would bend like rubber
g={q.name:q for q in ob.vertex_groups}
for v in me.vertices:
    z=-v.co.y;y=v.co.z
    if z>.90 or(z>.82 and y>1.06):
        ear=[(q.group,q.weight) for q in v.groups if ob.vertex_groups[q.group].name.startswith('ear')] if y>1.06 else [];e=sum(w for _,w in ear)
        if z>.95: e=0
        for q in ob.vertex_groups:
            if not(q.name.startswith('ear') and e>0): q.remove([v.index])
        g['head'].add([v.index],max(0,1-e),'REPLACE')
# eyes: a ball with its iris painted, and whiskers
from PIL import Image
n=256;yy,xx=np.mgrid[0:n,0:n];im=np.zeros((n,n,3));lat=yy/n*math.pi;r=lat/math.pi;ang=xx/n*2*math.pi;k=.5+.5*np.sin(ang*41+6*np.sin(ang*7));im[:]=(225,218,200);ir=r<.215;im[ir]=(np.array([206,150,38])*(1-(r[ir]/.215)[:,None]*.45)+np.array([60,70,20])*(r[ir]/.215)[:,None]**3*.5)*(.72+.38*k[ir][:,None]);im[(r>.195)&(r<.235)]=(24,18,10);im[r<.085]=(4,4,5);Image.fromarray(im.clip(0,255).astype(np.uint8)).save(D+'/eye.png')
em=mat('eye',D+'/eye.png',None,.06);wm=mat('whisker',None,None,.4,(.85,.84,.80,1));parts=[]
for s in(-1,1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=14,radius=.0205*S,location=(0,0,0));e=bpy.context.object;e.name='eye';e.data.materials.append(em);e.data.shade_smooth();c=hd((.0505*s,.9915,.9765));e.rotation_euler=Vector((math.sin(.24*s),-math.cos(.24),-.02)).to_track_quat('Z','Y').to_euler();e.location=W(c);parts.append(e)
vs,fs=[],[];R=np.random.default_rng(3)
for s in(-1,1):
    for r in range(3):
        for c in range(4):
            p=np.array(hd(((.040+.008*c)*s,.938-.010*r,1.082-.010*c)));L=.10+.07*R.random()+.01*c;d=np.array([s*1.0,.10-.22*r/2+.1*R.random(),.20-.25*c/3]);d/=np.linalg.norm(d);k=len(vs)
            for i in range(5):
                t=i/4;q=p+d*L*t+np.array([0,-.045*t*t,-.05*t*t]);w=.0007*(1-t)+.00012
                for o in((0,w,0),(0,-w*.5,w*.87),(0,-w*.5,-w*.87)): vs.append(W(q+np.array(o)))
            for i in range(4):
                for j in range(3): A=k+i*3+j;Bq=k+i*3+(j+1)%3;fs.append((A,Bq,Bq+3,A+3))
wk=bpy.data.meshes.new('whiskers');wk.from_pydata(vs,[],fs);wk.materials.append(wm);wo=bpy.data.objects.new('whiskers',wk);bpy.context.collection.objects.link(wo);parts.append(wo)
for e in parts:
    bpy.ops.object.select_all(action='DESELECT');e.select_set(True);bpy.context.view_layer.objects.active=e;bpy.ops.object.transform_apply(location=True,rotation=True,scale=True);q=e.vertex_groups.new(name='head');q.add(list(range(len(e.data.vertices))),1,'REPLACE');e.modifiers.new('a','ARMATURE').object=ao;e.parent=ao
bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',export_animations=False,export_skins=True,export_yup=True,export_image_format='WEBP',export_image_quality=84);print('saved')
