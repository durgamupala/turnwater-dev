const F=__foot,T=F.THREE,H=F.hero,w=F.fight,S=w.S,out={};let coat;H.o.traverse(m=>{if(m.isSkinnedMesh&&/coat/.test(m.name+m.material.name)&&(!coat||m.geometry.attributes.position.count>coat.geometry.attributes.position.count))coat=m});
const root=H.o;const grab=n=>{root.updateMatrixWorld(true);coat.skeleton.update();const inv=root.matrixWorld.clone().invert(),a=[];coat.skeleton.bones.forEach((b,i)=>{a.push(new T.Matrix4().copy(inv).multiply(b.matrixWorld).multiply(coat.skeleton.boneInverses[i]).toArray())});out[n]=a};
const go=(n,i)=>{for(let k=0;k<n;k++){w.script=()=>({x:0,y:0,yaw:0,pitch:0,fire:false,...i});F.step(1/60,true)}};
S.pitch=0;go(60,{fire:true});grab('aim');S.pitch=-.5;go(60,{fire:true});grab('low');S.pitch=.6;go(60,{fire:true});grab('high');S.pitch=0;go(90,{});grab('stand');for(let i=0;i<4;i++){go(9,{y:1,run:true});grab('run'+i)}
return{pics:[],bones:coat.skeleton.bones.map(b=>b.name),bind:coat.bindMatrix.toArray(),sc:coat.geometry.attributes.position.normalized,out};
