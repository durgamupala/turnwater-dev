import sys; sys.path.insert(0,'/tmp/w10')
from pg import *
import pg
F_=(-4.35,.95,-2.3,-5.6,.50,-2.3,62)
js('''(()=>{window.__fl=[];const f=[];__foot.scene.traverse(o=>{if(o.isMesh&&o.material&&o.material.isShaderMaterial&&o.material.blending===T.AdditiveBlending&&o.parent&&/fireplace/.test(o.parent.name+(o.parent.parent?o.parent.parent.name:'')))__fl.push(o)});let F=null;__foot.scene.traverse(o=>{if(o.name==='fireplace_embers')F=o.parent});__fl=[];F.traverse(o=>{if(o.material&&o.material.blending===T.AdditiveBlending)__fl.push(o)});__fl.forEach(o=>o.visible=false);window.__FP=F;return [__fl.length,F.name]})()''')
im=shot(F_); im.save('fp.png'); im.crop((0,480,780,1260)).resize((1024,1024),1).save('fp_in.png'); d,pv,at,H=depth(F_); np.savez('fp.npz',d=d,pv=pv,at=at,H=H); js('__fl.forEach(o=>o.visible=true)'); shot(F_).save('fp_lit.png')
