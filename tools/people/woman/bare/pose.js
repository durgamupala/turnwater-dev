const t='yawn',o=[];const ms=[];w.o.traverse((m)=>m.isMesh&&ms.push(m));const m=ms.find((x)=>x.name==='woman_skin');const G=m.geometry,N=G.attributes.position.count,v=m.position.clone(),b=v.clone();
const dict=Object.entries(m.morphTargetDictionary||{});const res={idx:Array.from(G.index.array),frames:[]};
w.play(t);w.put(0,0,0,0);let last=0;for(const T of [2.0,2.4,3.2]){while(last<T-1e-4){w.step(1/60);last+=1/60}w.o.updateMatrixWorld(true);const rest=[],pos=[];const inf=dict.map(([k,i])=>[k,m.morphTargetInfluences[i]]).filter((x)=>Math.abs(x[1])>.01);
const S=m.skeleton,W=G.attributes.skinWeight,J=G.attributes.skinIndex,M=v.constructor;const L=[];const mm=S.bones.map((bn,i)=>bn.matrixWorld.clone().multiply(S.boneInverses[i]));
for(let i=0;i<N;i++){m.getVertexPosition(i,v);const e=v.clone().applyMatrix4(m.matrixWorld);pos.push(+e.x.toFixed(6),+e.y.toFixed(6),+e.z.toFixed(6));b.fromBufferAttribute(G.attributes.position,i);rest.push(+b.x.toFixed(6),+b.y.toFixed(6),+b.z.toFixed(6));const A=new Array(9).fill(0);for(let c=0;c<4;c++){const we=W.getComponent(i,c);if(!we)continue;const E=mm[J.getComponent(i,c)].elements;for(let r=0;r<3;r++)for(let q=0;q<3;q++)A[r*3+q]+=we*E[q*4+r]}L.push(...A.map((x)=>+x.toFixed(5)))}
res.frames.push({T,inf,rest,pos,L})}
res.bind=m.bindMatrix.elements;return JSON.stringify(res)
