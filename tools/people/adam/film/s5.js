run(.4); const V=(x,y,z)=>new T.Vector3(x,y,z); const b=h.bones, c=b.eye_l.getWorldPosition(V(0,0,0)).lerp(b.eye_r.getWorldPosition(V(0,0,0)),.5); const d=c.clone().add(V(0,-.01,-.06));
shot(-90,.32,d); shot(90,.32,d); shot(-140,.32,d); shot(140,.32,d); shot(-60,.35,d); shot(180,.5,d);
