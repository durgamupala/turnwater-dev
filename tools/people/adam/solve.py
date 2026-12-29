# solve.py : MakeHuman's own shape targets, weighed so that the round measures become those of a real compact man
import subprocess,json,os,re,sys,numpy as np; from concurrent.futures import ThreadPoolExecutor as TP
C=dict(african=.05,asian=.15,caucasian=.8,cupsize=.5,firmness=.5,gender=1.,age=.5,muscle=.64,weight=.66,height=.4,proportions=.45)
KN=json.load(open('knobs.json')); WANT=dict(chest=100,waist=86,neck=39.3,upperarm=32.3,forearm=28.5,wrist=17.3,knee=38,calf=38.2,ankle=23.2)
def run(n,x):
    tx={}
    for (k,(i,d)),v in zip(KN.items(),x):
        for f in(i if v>=0 else d): tx[f]=abs(float(v))
    e=dict(os.environ,CLOTHES='shoes04',HAIR='short01',BROW='eyebrow001',SKIN='young_caucasian_male',MAC=json.dumps(C),TX=json.dumps(tx)); P='/tmp/bpyv/bin/python'; o=f'/tmp/adam/{n}'
    l=subprocess.run([P,'build.py',o+'.blend'],env=e,capture_output=True,text=True).stdout; bad=set(re.findall('NO TARGET (.*)',l)); 
    if bad: print(bad)
    subprocess.run([P,'ex.py',o+'.blend',o+'.npz'],capture_output=True); r=subprocess.run([P,'meas.py',o+'.npz','1.74'],capture_output=True,text=True).stdout; return eval(r[r.index('{'):])
x=np.zeros(len(KN)); W=np.array([1/WANT[k] for k in WANT]); vec=lambda r:np.array([r[k] for k in WANT])
with TP(4) as p:
    R=list(p.map(lambda i:run(f's{i}',x if i<0 else np.eye(len(x))[i]*.5),range(-1,len(x)))); r0=vec(R[0]); A=np.stack([(vec(r)-r0)/.5 for r in R[1:]],1)
    from scipy.optimize import lsq_linear
    x=lsq_linear(np.r_[A*W[:,None],np.eye(len(x))*.006],np.r_[(np.array(list(WANT.values()))-r0)*W,0*x],bounds=(-1,1)).x; r=run('adam0',x); r1=vec(r); dx=lsq_linear(np.r_[A*W[:,None],np.eye(len(x))*.01],np.r_[(np.array(list(WANT.values()))-r1)*W,0*x],bounds=(np.minimum(-1-x,-1e-6),np.maximum(1-x,1e-6))).x; x=x+dx; r=run('adam1',x)
print({k:(r[k],WANT[k]) for k in WANT},{k:v for k,v in r.items() if k not in WANT}); print({k:round(float(v),2) for k,v in zip(KN,x)}); json.dump(dict(mac=C,x=x.tolist()),open('body.json','w'))
