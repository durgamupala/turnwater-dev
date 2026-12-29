# small shape kit: everything in map metres (x along the street, y up, z to the gorge), turned to Blender's axes only when an object is made
import bpy, numpy as np, math, random
R=random.Random(7)
MAT={}   # name -> dict(size metres per repeat, grain 'u'|'v')
class Part:
    def __init__(s): s.V=[];s.F=[];s.UV=[];s.M=[];s.S=[]
    def add(s,V,F,UV,mat,smooth=False,at=(0,0,0),rot=None):
        V=np.asarray(V,float)
        if rot is not None: V=V@np.asarray(rot).T
        b=len(s.V); s.V+=(V+np.asarray(at,float)).tolist()
        for f,u in zip(F,UV): s.F.append([b+i for i in f]); s.UV.append(u); s.M.append(mat); s.S.append(smooth)
        return s
    def box(s,x0,x1,y0,y1,z0,z1,mat,b=.003,grain=None,at=(0,0,0),rot=None,taper=0):
        lo=np.array([x0,y0,z0],float);hi=np.array([x1,y1,z1],float);d=hi-lo;b=min(b,d.min()*.3)
        g=int(np.argmax(d)) if grain is None else 'xyz'.index(grain)
        V=[];ix={}
        for a in range(3):
            for sg in (0,1):
                o=[i for i in range(3) if i!=a]
                for p in (0,1):
                    for q in (0,1):
                        v=np.zeros(3);v[a]=(lo,hi)[sg][a];v[o[0]]=(lo[o[0]]+b,hi[o[0]]-b)[p];v[o[1]]=(lo[o[1]]+b,hi[o[1]]-b)[q]
                        c=[0]*3;c[a]=sg;c[o[0]]=p;c[o[1]]=q;ix[(a,tuple(c))]=len(V);V.append(v)
        V=np.array(V);F=[]
        def face(l):
            P=V[l];n=np.cross(P[1]-P[0],P[2]-P[0]);c=P.mean(0)-(lo+hi)/2
            F.append(l if n@c>0 else l[::-1])
        for a in range(3):
            o=[i for i in range(3) if i!=a]
            for sg in (0,1):
                k=[]
                for p,q in((0,0),(1,0),(1,1),(0,1)):
                    c=[0]*3;c[a]=sg;c[o[0]]=p;c[o[1]]=q;k.append(ix[(a,tuple(c))])
                face(k)
        if b>0:
            for a in range(3):   # edges along a
                o=[i for i in range(3) if i!=a]
                for p in(0,1):
                    for q in(0,1):
                        c0=[0]*3;c0[o[0]]=p;c0[o[1]]=q;c1=list(c0);c1[a]=1
                        face([ix[(o[0],tuple(c0))],ix[(o[1],tuple(c0))],ix[(o[1],tuple(c1))],ix[(o[0],tuple(c1))]])
            for c in np.ndindex(2,2,2): face([ix[(0,c)],ix[(1,c)],ix[(2,c)]])
        off=(R.random(),R.random());m=MAT.get(mat,{});sz=m.get('size',1);gr=m.get('grain','v');UV=[]
        for f in F:
            P=V[f];n=np.abs(np.cross(P[1]-P[0],P[2]-P[0]));a=int(np.argmax(n+[1e-9,0,0]))
            al=g if g!=a else [i for i in range(3) if i!=a][0];ac=[i for i in range(3) if i not in(a,al)][0]
            u=[(p[ac]/sz+off[0],p[al]/sz+off[1]) for p in P]
            UV.append(u if gr=='v' else [(y,x) for x,y in u])
        if taper:
            t=(V[:,1]-lo[1])/d[1];c=(lo+hi)/2;V[:,0]=c[0]+(V[:,0]-c[0])*(1-taper*(1-t));V[:,2]=c[2]+(V[:,2]-c[2])*(1-taper*(1-t))
        return s.add(V,F,UV,mat,False,at,rot)
    def lathe(s,prof,mat,n=32,at=(0,0,0),rot=None,uvk=None,smooth=True,wob=0):
        P=np.array(prof,float);m=MAT.get(mat,{});sz=m.get('size',1);an=np.linspace(0,2*np.pi,n+1);l=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]
        rm=P[:,0].max();V=[];F=[];UV=[]
        for r,y in P:
            for a in an[:-1]: k=1+wob*math.sin(2*a+1)+wob*.5*math.sin(3*a); V.append((r*math.cos(a)*k,y,-r*math.sin(a)*k))
        for i in range(len(P)-1):
            for j in range(n):
                a,b,c,d=i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j
                u=lambda p,q:((an[q]*rm/sz,l[p]/sz) if not uvk else (an[q]/(2*np.pi)*uvk[0],l[p]/l[-1]*uvk[1]))
                if P[i,0]<1e-6: F.append([a,c,d]);UV.append([u(i,j),u(i+1,j+1),u(i+1,j)])
                elif P[i+1,0]<1e-6: F.append([a,b,c]);UV.append([u(i,j),u(i,j+1),u(i+1,j+1)])
                else: F.append([a,b,c,d]);UV.append([u(i,j),u(i,j+1),u(i+1,j+1),u(i+1,j)])
        return s.add(V,F,UV,mat,smooth,at,rot)
    def tube(s,pts,r,mat,n=10,caps=True):
        P=np.array(pts,float);r=np.broadcast_to(r,len(P)).astype(float);T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1)[:,None];sz=MAT.get(mat,{}).get('size',1)
        u=np.cross(T[0],[0,1,0] if abs(T[0][1])<.9 else [1,0,0]);V=[];L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
        for p,t,q in zip(P,T,r):
            u=u-t*(u@t);u/=np.linalg.norm(u);w=np.cross(t,u)
            for j in range(n): a=2*np.pi*j/n;V.append(p+q*(math.cos(a)*u+math.sin(a)*w))
        F=[];UV=[]
        for i in range(len(P)-1):
            for j in range(n):
                F.append([i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j]);c=2*np.pi*r[i]/sz;UV.append([(j/n*c,L[i]/sz),((j+1)/n*c,L[i]/sz),((j+1)/n*c,L[i+1]/sz),(j/n*c,L[i+1]/sz)])
        if caps:
            F.append(list(range(n))[::-1]);UV.append([(0,0)]*n);k=(len(P)-1)*n;F.append([k+j for j in range(n)]);UV.append([(0,0)]*n)
        return s.add(V,F,UV,mat,True)
    def ball(s,c,r,mat,n=16):
        a=np.linspace(-np.pi/2,np.pi/2,n//2+1);return s.lathe([(max(0,math.cos(t))*r,math.sin(t)*r) for t in a],mat,n,at=c)
    def make(s,name,pivot=(0,0,0),coll=None,**prop):
        V=np.array(s.V)-np.array(pivot);B=np.stack([V[:,0],-V[:,2],V[:,1]],1);me=bpy.data.meshes.new(name);me.from_pydata(B.tolist(),[],s.F)
        ms=[];[ms.append(m) for m in s.M if m not in ms]
        for m in ms: me.materials.append(material(m))
        me.polygons.foreach_set('material_index',[ms.index(m) for m in s.M]);me.polygons.foreach_set('use_smooth',s.S)
        uv=me.uv_layers.new(name='UVMap');uv.data.foreach_set('uv',[c for f in s.UV for p in f for c in p]);me.update();me.validate()
        o=bpy.data.objects.new(name,me);o.location=(pivot[0],-pivot[2],pivot[1]);bpy.context.scene.collection.objects.link(o)
        for k,v in prop.items(): o[k]=v
        return o
def material(n):
    m=bpy.data.materials.get(n)
    if m: return m
    d=MAT.get(n,{});m=bpy.data.materials.new(n);m.use_nodes=True;t=m.node_tree;b=t.nodes['Principled BSDF'];b.inputs['Roughness'].default_value=d.get('rough',.7);b.inputs['Metallic'].default_value=d.get('metal',0)
    tint=d.get('tint',(1,1,1))
    if d.get('col'):
        i=t.nodes.new('ShaderNodeTexImage');i.image=bpy.data.images.load(d['col'],check_existing=True);x=t.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1;x.inputs[7].default_value=(*tint,1)
        t.links.new(i.outputs[0],x.inputs[6]);t.links.new(x.outputs[2],b.inputs['Base Color'])
        if d.get('nor'):
            j=t.nodes.new('ShaderNodeTexImage');j.image=bpy.data.images.load(d['nor'],check_existing=True);j.image.colorspace_settings.name='Non-Color';q=t.nodes.new('ShaderNodeNormalMap');q.inputs[0].default_value=d.get('bump',1);t.links.new(j.outputs[0],q.inputs[1]);t.links.new(q.outputs[0],b.inputs['Normal'])
        if d.get('arm'):
            j=t.nodes.new('ShaderNodeTexImage');j.image=bpy.data.images.load(d['arm'],check_existing=True);j.image.colorspace_settings.name='Non-Color';p=t.nodes.new('ShaderNodeSeparateColor');t.links.new(j.outputs[0],p.inputs[0]);t.links.new(p.outputs[1],b.inputs['Roughness'])
            if d.get('metalmap'): t.links.new(p.outputs[2],b.inputs['Metallic'])
    else: b.inputs['Base Color'].default_value=(*tint,1)
    if d.get('emit'): b.inputs['Emission Color'].default_value=(*d['emit'],1);b.inputs['Emission Strength'].default_value=d.get('power',1)
    return m
