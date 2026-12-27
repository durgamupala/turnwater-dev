import sys,json; sys.path.insert(0,'/tmp/w10'); from pg import *
print(js("""(async()=>{const F=__foot,log=[];const go=async id=>{let done=false,err='';F.act(id).then(()=>done=true,e=>{done=true;err=String(e)});let n=0;for(;n<1500&&!done;n++){F.step(1/30,false);if(n%5==0)await new Promise(r=>setTimeout(r,0))}log.push([id,done,n,err,JSON.stringify(F.home.day)].join(' '))};
F.place(F.HOME.x-1.0,F.HOME.z+.9,0);for(let i=0;i<20;i++)F.step(1/30,false);window.goact=go;window.golog=log;for(const id of ['eggs','cook']){await go(id)}for(let i=0;i<700;i++)F.step(1/30,false);return log.join('\\n')})()"""))
print(js("""(async()=>{golog.length=0;for(const id of ['serve','plate','toast'])await goact(id);for(let i=0;i<260;i++)__foot.step(1/30,false);for(const id of ['taketoast','puttoast','kettle'])await goact(id);for(let i=0;i<330;i++)__foot.step(1/30,false);for(const id of ['kettle','pour','fridge','juice'])await goact(id);return golog.join('\\n')})()"""))

