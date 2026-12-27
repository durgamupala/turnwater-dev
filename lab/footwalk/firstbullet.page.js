window.DIR ??= 'left';
/* first bullet: he runs left/right/on out of the door; largest turn and camera step in one picture during the fight's first 6 s, five times each */
const F=__foot,L=window.__L=[];F.cine.render=()=>{};F.fight.ready(F.SIX);await F.fight.load();const V=window.DIR;let p=null;
F.start1.beat='none';F.start1.onStreet();const o={x:0,y:0,run:false,lx:0,ly:0};F.stick.read=(dt)=>{F.stick.idle+=dt;return {...o}};
for(let k=0;k<3;k++){F.place(F.wx(13),F.wz(-3.4),2.6);F.fight.on=false;await F.shoot({site:F.SIX,seed:11+k});const S=F.fight.S;let my=0,mc=0,ty=0,tc=0,py=F.eye.yaw;p=null;let caught=0;
for(let i=0;i<30*6;i++){const T={right:[.9,0],left:[-.9,0],on:[0,.9]}[V];o.x=T[0];o.y=T[1];S.you.hp=100;F.step(1/30,false);if(S.stat.caught&&!caught)caught=S.t;const c=F.cam.position,v=p?c.distanceTo(p):0,y=Math.abs(Math.atan2(Math.sin(F.eye.yaw-py),Math.cos(F.eye.yaw-py)));if(i>3){if(v>mc){mc=v;tc=S.t}if(y>my){my=y;ty=S.t}}p=(p||c.clone()).copy(c);py=F.eye.yaw;if(i%20===0)await new Promise(r=>setTimeout(r,2))}
L.push(`${V} turn ${(my*57.3).toFixed(1)} deg at ${ty.toFixed(1)} s, camera ${mc.toFixed(2)} m at ${tc.toFixed(1)} s, bullet stopped ${caught.toFixed(1)}`)}
return{pics:[]}
