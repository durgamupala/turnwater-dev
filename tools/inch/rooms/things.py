# shapes for the halls and shops out of the kitchen: things.py K.blend OUTDIR FIELDS.json -> things.bin, things.json. Each in a box of 0..1; the game puts it into the box of the list
import bpy,sys,json,numpy as np;bpy.ops.wm.open_mainfile(filepath=sys.argv[1]);O=sys.argv[2];B=[];H={};at=0;M=json.load(open(sys.argv[3]))
for n,k in(('boots',900),('potato_basket',800),('picture',420),('milk_can',620),('candlestick',360),('coat',1100)):
    o=bpy.data.objects[n];bpy.context.view_layer.objects.active=o;t=sum(len(p.vertices)-2 for p in o.data.polygons)
    if t>k: m=o.modifiers.new('d','DECIMATE');m.ratio=k/t
    me=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();me.calc_loop_triangles();U=me.uv_layers[0].data;V={};P=[];I=[]
    for q in me.loop_triangles:
        for l,v,nn in zip(q.loops,q.vertices,q.split_normals):
            c=me.vertices[v].co;u=U[l].uv;key=(v,round(u[0],4),round(u[1],4),round(nn[0],1),round(nn[1],1),round(nn[2],1))
            if key not in V: V[key]=len(P);P.append((c.x,c.z,-c.y,nn[0],nn[2],-nn[1],u[0],u[1]))
            I.append(V[key])
    P=np.array(P,'f4');lo,hi=P[:,:3].min(0),P[:,:3].max(0)
    if n=='coat': P[:,6]=np.clip(P[:,6],0,1);P[:,7]=.5+.5*np.clip(P[:,7],0,1)
    else:
        for a,b in M.values(): m=(P[:,6]>=a[0]-1e-4)&(P[:,6]<=a[0]+a[2]+1e-4)&(P[:,7]>=a[1]-1e-4)&(P[:,7]<=a[1]+a[3]+1e-4)&(P[:,6]<5);P[m,6]=10+b[0]+(P[m,6]-a[0])/a[2]*b[2];P[m,7]=b[1]+(P[m,7]-a[1])/a[3]*b[3]
        assert (P[:,6]>5).all(),n;P[:,6]-=10
    a=((P[:,:3]-lo)/(hi-lo)*65535+.5).astype('<u2');P[:,7]=1-P[:,7];b=(P[:,6:8].clip(0,1)*65535+.5).astype('<u2');c=(P[:,3:6]*32767).astype('<i2');d=np.array(I,'<u2')
    H[n]=dict(at=at,n=len(P),i=len(I),size=(hi-lo).round(3).tolist());b_=np.concatenate([a,c,b],1,dtype='<i4').astype('<u2' ,casting='unsafe').tobytes()+d.tobytes();b_+=b'\0'*(-len(b_)%4);B.append(b_);at+=len(b_);print(n,len(P),len(I)//3,H[n]['size'])
open(O+'/things.bin','wb').write(b''.join(B));json.dump(H,open(O+'/things.json','w'))
