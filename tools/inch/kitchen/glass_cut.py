# glass_cut.py WORK : cuts the six panes along cracks. Writes shards.json (outlines in the plane of the pane, x and height above the road, and which fly)
import json,sys,numpy as np;from scipy.spatial import Voronoi;from shapely.geometry import Polygon,box
W=sys.argv[1];J=json.load(open(W+'/panes.json'));L=json.load(open(W+'/list.json'));hx,hy,_=L['K']['hole'];r=np.random.default_rng(11);out=[]
def cells(P,B):
    x0,y0,x1,y1=B.bounds;far=np.array([[x0-9,y0-9],[x1+9,y0-9],[x1+9,y1+9],[x0-9,y1+9]]);v=Voronoi(np.vstack([P,far]));o=[]
    for i in range(len(P)):
        g=v.regions[v.point_region[i]]
        if -1 in g or not g: continue
        q=Polygon(v.vertices[g]).intersection(B)
        if q.geom_type=='Polygon' and q.area>2e-6: o.append(q)
    return o
for row,(y0,y1) in enumerate(J['rows']):
    for col,(x0,x1) in enumerate(J['px']):
        B=box(x0-.004,y0-.004,x1+.004,y1+.004);mid=row==1 and col==1
        if mid:
            P=[]
            for R,n in((.012,3),(.035,7),(.07,10),(.125,12),(.21,12),(.33,12),(.5,10)):
                a0=r.random()*6.3
                for k in range(n): a=a0+k*2*np.pi/n+r.normal(0,.13);q=R*(1+r.normal(0,.13));P.append((hx+q*np.cos(a),hy+q*np.sin(a)))
        elif row==1:   # cracked from the side of the blow
            sx=x1 if col==0 else x0;P=[(sx+(x0+x1-2*sx)*abs(r.random()**1.4),y0+(y1-y0)*r.random()) for _ in range(13)]
        elif col==1: P=[(x0+(x1-x0)*r.random(),y1-(y1-y0)*r.random()**1.5) for _ in range(9)]
        else: P=[(x0+(x1-x0)*r.random(),y0+(y1-y0)*r.random()) for _ in range(3 if col==0 else 1)] if col==0 else None
        C=cells(np.array(P),B) if P is not None else [B]
        for q in C:
            c=q.centroid;d=float(np.hypot(c.x-hx,c.y-hy));edge=q.distance(B.exterior)<1e-6 if False else not B.buffer(-.006).contains(q)
            fly=(d<.055 or not edge or r.random()<.62) if mid else (row==1 and((not edge) or r.random()<.3) or row==0 and col==1 and((not edge) or r.random()<.35))
            z=np.array(q.exterior.coords)[:-1];z=z if q.exterior.is_ccw else z[::-1];out.append(dict(p=z.round(5).tolist(),fly=bool(fly),d=d,mid=bool(mid)))
json.dump(dict(z=J['z'],shards=out),open(W+'/shards.json','w'));print(len(out),'pieces,',sum(o['fly'] for o in out),'fly')
