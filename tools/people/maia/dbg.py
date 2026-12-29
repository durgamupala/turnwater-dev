s=open('contact.js').read()
i=s.index("const same=")
s=s[:i].replace("cnt++;if(-h>w)","cnt++;(window.__D=window.__D||{});{const b=A.g.v[i][1];const o=__D[b]=__D[b]||[0,0];o[0]++;o[1]=Math.max(o[1],-h)};if(-h>w)")+"""
const out=[];for(const [m,t] of [['talk',3],['walk',.25],['runstop',5.75],['sit',5],['talk',1]]){W.play(m);W.put(...__at);for(let k=0;k<t*20;k++)W.step(.05);W.o.updateMatrixWorld(true);window.__D={};const r=deep(pos(hands),pos(legs,1));out.push(m+t+' '+r+' '+Object.entries(__D).map(([k,v])=>k+':'+v[0]+'/'+(v[1]*1000).toFixed(0)).join(' '))}return out})()"""
open('dbg.js','w').write(s)
