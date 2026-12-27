import sys; sys.path[:0]=['/tmp/w10','/tmp/w11']; from pg import *; from v import C as A
A=dict(A,f=(-4.1,1.25,-2.0,-5.6,.55,-2.3,48),h=(-3.2,1.6,-.9,-5.6,.8,-2.35,55)); A['s']=(-.95,1.45,.55,-1.8,.76,.95,56); p=sys.argv[1]; ks=sys.argv[2]
if len(sys.argv)>3: print(js("(async()=>{const F=__foot;F.setMood('%s');await new Promise(r=>setTimeout(r,4000));for(let i=0;i<60;i++)F.step(1/30,false);return 1})()"%sys.argv[3]))
o=Image.new('RGB',(520*len(ks),960))
for i,k in enumerate(ks): a=shot(A[k]); a.save(f'/tmp/w12/{p}_{k}.png'); o.paste(a.resize((520,960)),(520*i,0))
o.save(f'/tmp/w12/{p}.jpg')
