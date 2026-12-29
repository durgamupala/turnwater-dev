run(.4); const V=(x,y,z)=>new T.Vector3(x,y,z); const b=h.bones, c=b.eye_l.getWorldPosition(V(0,0,0)).lerp(b.eye_r.getWorldPosition(V(0,0,0)),.5); const d=c.clone().add(V(0,-.01,-.03));
shot(0,.55,c); shot(35,.55,c); shot(-35,.55,c); shot(-90,.6,d); shot(90,.6,d); shot(-130,.6,d); shot(-70,.28,c.clone().add(V(-.05,0,-.02))); shot(0,.25,c); shot(150,.45,d);
