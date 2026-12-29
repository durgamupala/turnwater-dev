run(.4); const V=(x,y,z)=>new T.Vector3(x,y,z); const b=h.bones; const S=(o)=>h.body.o.traverse(m=>{ if(m.morphTargetDictionary) for(const k in m.morphTargetDictionary){ if(/^(blink|brow|mouth|smile|pucker|worry|frown|squint|sneer|press|cheek)/.test(k)) m.morphTargetInfluences[m.morphTargetDictionary[k]]=o[k]||0; } });
const c=()=>b.eye_l.getWorldPosition(V(0,0,0)).lerp(b.eye_r.getWorldPosition(V(0,0,0)),.5).add(V(0,-.025,-.02));
const F=[{},{blink_L:1,blink_R:1},{blink_L:.5,blink_R:.5},{mouth_open:.5},{mouth_open:1},{smile:1,cheek_L:1,cheek_R:1,squint_L:.4,squint_R:.4},{smile:.6,mouth_open:.35,cheek_L:.6,cheek_R:.6},{frown:1},{brow_up_L:1,brow_up_R:1},{worry:1},{pucker:.8,mouth_open:.2},{squint_L:1,squint_R:1}];
for(const f of F){ S(f); shot(12,.34,c()); }
