# the girl's kite as a real thing: torn cloth on two sticks. make(M) builds it; run alone it draws the page's sprite
import bpy,math,random,sys
from mathutils import *
def make(M,H=.36,torn=True):
    R=random.Random(2);n=22;K=[(0,.42),(.31,.08),(0,-.58),(-.31,.08)];D=bpy.data
    def inside(x,y): return abs(x)/.31+(y-.08)/(.34 if y>.08 else -.66)<=1.0001
    m=D.materials.new('kite');m.use_nodes=True;t=m.node_tree;b=t.nodes['Principled BSDF'];tc=t.nodes.new('ShaderNodeTexCoord');w=t.nodes.new('ShaderNodeTexNoise');w.inputs['Scale'].default_value=9;w.inputs['Detail'].default_value=6;r=t.nodes.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.35;r.color_ramp.elements[0].color=(.36,.012,.008,1);r.color_ramp.elements[1].position=.62;r.color_ramp.elements[1].color=(.72,.035,.018,1);t.links.new(tc.outputs['Object'],w.inputs['Vector']);t.links.new(w.outputs[0],r.inputs[0]);t.links.new(r.outputs[0],b.inputs['Base Color']);b.inputs['Roughness'].default_value=.85
    tr=t.nodes.new('ShaderNodeBsdfTranslucent');t.links.new(r.outputs[0],tr.inputs[0]);mx=t.nodes.new('ShaderNodeMixShader');mx.inputs[0].default_value=.35;t.links.new(b.outputs[0],mx.inputs[1]);t.links.new(tr.outputs[0],mx.inputs[2]);t.links.new(mx.outputs[0],[q for q in t.nodes if q.type=='OUTPUT_MATERIAL'][0].inputs[0])
    wd=D.materials.new('stick');wd.use_nodes=True;wd.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.30,.17,.07,1)
    V=[];F=[]
    for s in(-1,1):                       # each half in rows, bellied by the wind, the lower right edge torn off
        rows=[]
        for i in range(n*2+1):
            y=.42-i/(n*2);W=.31*max(0,1-((y-.08)/.34 if y>.08 else (.08-y)/.66));cut=1
            if torn and s>0 and -.30<y<-.02: cut=1-.42*max(0,1-abs(y+.15)/.15)*(.75+.5*R.random())
            row=[]
            for j in range(9): x=s*W*cut*j/8;V.append(M@(Vector((x,-.045*math.sin(math.pi*j/8*.9)*W/.31-.006*math.sin(y*46+x*30),y))*H));row.append(len(V)-1)
            rows.append(row)
        for a,c in zip(rows,rows[1:]):
            for j in range(8): F.append((a[j],a[j+1],c[j+1],c[j]))
    O=[]
    def ob(n_,v,f,mt): me=D.meshes.new(n_);me.from_pydata(v,[],f);me.materials.append(mt);me.polygons.foreach_set('use_smooth',[True]*len(f));o=D.objects.new(n_,me);bpy.context.scene.collection.objects.link(o);O.append(o);return o
    ob('kite',V,F,m)
    def tube(p,r_,mt,nm):
        v=[];f=[]
        for i,q in enumerate(p):
            d=((p[min(i+1,len(p)-1)]-p[max(i-1,0)])).normalized();a=d.orthogonal().normalized();b_=d.cross(a);v+=[M@((q+(a*math.cos(k*math.pi/3)+b_*math.sin(k*math.pi/3))*r_)*H) for k in range(6)]
        for i in range(len(p)-1): f+=[(i*6+k,i*6+(k+1)%6,(i+1)*6+(k+1)%6,(i+1)*6+k) for k in range(6)]
        ob(nm,v,f,mt)
    tube([Vector((0,-.01,.42)),Vector((0,-.01,-.58))],.011,wd,'k1');tube([Vector((-.31,-.02,.08)),Vector((-.15,-.06,.085)),Vector((0,-.045,.09)),Vector((.15,-.06,.085)),Vector((.31,-.01,.08 if not torn else .02))],.010,wd,'k2')
    tail=[Vector((.03*math.sin(i*.7),-.01,-.58-.030*i)) for i in range(14)];tube(tail,.011,wd,'k3')
    for i in(4,8,12):
        c=tail[i];v=[M@((c+Vector(q))*H) for q in((-.055,-.01,.028),(0,-.01,0),(-.055,-.01,-.028),(.055,-.01,.028),(.055,-.01,-.028))];ob('bow',v,[(0,1,2),(3,4,1)],m)
    return O
if __name__=='__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;make(Matrix(),1.0,len(sys.argv)<2);sc.render.engine='CYCLES';sc.cycles.samples=64
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.75,.88,1,1);w.node_tree.nodes['Background'].inputs[1].default_value=.75
    for e,rot,c in((2.6,(math.radians(-62),0,math.radians(-25)),(1,.86,.66)),(1.1,(math.radians(60),0,.5),(1,.95,.88))): l=bpy.data.lights.new('s','SUN');l.energy=e;l.color=c;o=bpy.data.objects.new('s',l);o.rotation_euler=rot;sc.collection.objects.link(o)
    c=bpy.data.cameras.new('c');c.type='ORTHO';c.ortho_scale=1.5;co=bpy.data.objects.new('c',c);co.location=(0,-4,-.28);co.rotation_euler=(math.pi/2,0,0);sc.collection.objects.link(co);sc.camera=co
    r=sc.render;r.film_transparent=True;r.resolution_x=360;r.resolution_y=720;r.image_settings.file_format='PNG';r.image_settings.color_mode='RGBA';sc.view_settings.view_transform='Standard';r.filepath='/tmp/lab/kitchen/kite%d.png'%(len(sys.argv)<2);print(bpy.ops.render.render(write_still=True))
