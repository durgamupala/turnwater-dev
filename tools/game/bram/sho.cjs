require('./bv.cjs')('foot/bram3.glb',async(p,save)=>{const L=[];let i=0;
const S=[['Idle',1,.8,2.1,.9],['Idle',1,.9,2.1,-.7],['Idle',1,-.8,2.1,.9],['Idle',1,-.9,2.1,-.7],['Give_Loaf',2,.8,2.1,.9],['Give_Loaf',2,-.9,2.1,-.7],['Walk',.3,1.2,1.5,.5],['Walk',.8,-1.2,1.5,.5]];
for(const a of S){await p.evaluate(([n,t,x,y,z])=>{pose(n,t);const h=g.scene.getObjectByName('Head').getWorldPosition(new T.Vector3());shot(h.x+x,y,h.z+z,h.x+Math.sign(x)*.1,1.42,h.z,26)},a);await save('h'+i);L.push('h'+i+++'.jpg')}
require('child_process').execSync('ffmpeg -v error -y '+L.map(x=>'-i '+x).join(' ')+` -filter_complex "xstack=inputs=8:layout=${L.map((_,k)=>[k%4*700,Math.floor(k/4)*700].join('_')).join('|')},scale=2000:-1" sho.jpg`)})
