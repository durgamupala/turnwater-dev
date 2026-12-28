// Is a bent arm an arm or a hose? names 'take:t0:t1:n'. Angles of the joints, then how far the surface stands from the elbow joint, cm, every 15 degrees from the upper arm's back (-90) round the point (0) to the back of the forearm (90).
// At 100 degrees an arm reads about 4.2 4.1 3.8 3.4 3.2 2.8 3.0 3.4 4.0 (corner at -30, flat lines beside it); even numbers are a hose.
const o=[],V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);
for(const s0 of names){const [t,a,b,n]=s0.split(':');w.play(t);w.put(0,0,0,0);let c=0;for(let i=0;i<+n;i++){const tt=+a+(b-a)*i/Math.max(1,n-1);while(c<tt-1e-6){w.step(1/60);c+=1/60}w.o.updateMatrixWorld(true);const N=w.bend.now;
for(const s of ['l','r']){const S=W('upperarm_'+s),E=W('lowerarm_'+s),H=W('hand_'+s),C=W('clavicle_'+s),u=E.clone().sub(S).normalize(),f=H.clone().sub(E).normalize(),cl=S.clone().sub(C);
const line=[t,tt.toFixed(1),s,'elbow',N['elbow_'+s]?.toFixed(0),'shoulder',N['shoulder_'+s]?.toFixed(0),'on',N['shoulder_'+s+'_on']?.toFixed(0),'across',N['shoulder_'+s+'_across']?.toFixed(0),'roll',N['roll_hand_'+s]?.toFixed(0),'wrist',N['wrist_'+s]?.toFixed(0),'collar up',(Math.asin(cl.y/cl.length())*57.3).toFixed(0),'len',(S.distanceTo(E)*100).toFixed(1),(E.distanceTo(H)*100).toFixed(1)];
// outline
const out=u.clone().sub(f).normalize(),nrm=u.clone().cross(f).normalize();let far=0;const P=[];w.o.traverse(m=>{if(!m.isSkinnedMesh||!/./.test(m.name)||/boot|hair|head|teeth|eye|lash|trous|tie|hands/.test(m.name))return;const g=m.geometry.attributes.position,p=V();for(let k=0;k<g.count;k++){m.getVertexPosition(k,p);m.localToWorld(p);const d=p.clone().sub(E);if(d.length()<.16&&Math.abs(d.dot(nrm))<.03){P.push(d);}}});
// at angles round E, from straight against upper arm side to forearm side: greatest distance
const x=out,y=u.clone().add(f).normalize(),prof=[];for(let g=-90;g<=90;g+=15){let best=0;for(const d of P){const X=d.dot(x),Y=d.dot(y),an=Math.atan2(Y,X)*57.3;if(Math.abs(an-g)<5&&X>-0.02){const r=Math.hypot(X,Y);if(r<.13)best=Math.max(best,r)}}prof.push((best*100).toFixed(1))}
o.push(line.join(' ')+'\n    round '+prof.join(' '))}}}return o.join('\n')
