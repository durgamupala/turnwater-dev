// Studio check: how often the leather stands behind a leg that should be behind it, and how often its hem flies up, in twelve walks with sharp turns. Both must be 0
const { Apron } = await import('/src/inch/people/apron.ts'); const cut = await (await fetch('/foot/adam_apron.json')).json();
const A = new Apron(h.body.o, h.bones, cut); const DT=globalThis.__dt??1/60; const v=new T.Vector3(), o=new T.Vector3(); let frames=0;
const thru=()=>{ let n=0, worst=0; for(const S of A.solid.slice(1)){ const L=Math.sqrt(S.l2); if(S.d.y/L>-.7) continue; for(let k=0;k<A.fine.length/2;k+=3){ v.set(A.fine[k],A.fine[k+1],A.fine[k+2]).sub(S.a); const t=v.dot(S.d)/S.l2; if(t<.05||t>1)continue; o.copy(v).addScaledVector(S.d,-t); const f=o.dot(S.e1), q=Math.abs(o.dot(S.e2)); const w=S.tops[Math.round(t*8)]*S.s; if(q<.5*w && f<0 && f>-.35){ n++; worst=Math.max(worst,-f*1000);} } } return [n,worst]; };
const stepIt=(m)=>{ for(let i=0;i<m;i++){ run(1/60); A.floor=h.pos.y; if(DT>1/50){ if(frames++%2) A.step(1/30);} else A.step(1/60);} };
const up=[]; stepIt(60); let bad=0,all=0;
for(let k=0;k<12;k++){ const a=[]; const x=h.pos.x,z=h.pos.z, d=k%2?-1:1; h.go([[x+(k%3-1)*2,z+d*4]]); for(let i=0;i<60;i++){ stepIt(3); const [n,w]=thru(); all++; { const M=A.cut.rows*A.cut.cols,C=A.cut.cols; let hi=-9; const P=h.bones.pelvis.getWorldPosition(v).y; for(let c=0;c<C;c++) hi=Math.max(hi,A.fine[(M-C+c)*3+1]-P); if(hi>-.18) up.push(k+"@"+(i*.05).toFixed(2)+":"+hi.toFixed(2)); } if(n>3){bad++; a.push((i*.05).toFixed(2)+':'+n+'/'+w.toFixed(0));} } h.halt?.(); stepIt(30+k*7); log.push('walk '+k+' '+a.length+'  '+a.slice(0,14).join(' ')); }

log.push("behind "+bad+" of "+all+"  hem up high "+up.length+" "+up.slice(0,25).join(" "));
