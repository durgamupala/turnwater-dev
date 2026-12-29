# gear.py OUT.npz : hands, trousers, boots, cap and scarf on one picture (two pictures: colour and bumps), so that they are drawn in one go
import sys,io,numpy as np; from PIL import Image
P=[('hr2.npz',0,0,1024,512),('tr_lo.npz',0,512,448,512),('bt_lo.npz',448,512,256,512),('cp_lo.npz',704,512,320,288),('sc_lo.npz',704,800,320,224)]; S=1024; col=Image.new('RGB',(S,S)); nrm=Image.new('RGB',(S,S),(128,128,255)); o={k:[] for k in('V','N','uv','F','J','W')}; n=0
fz=np.load('hr.npz')['Bind']; nm=list(np.load('skel.npz')['names']); B=np.load('co2.npz')['Bind'].copy()
for i,a in enumerate(nm):
    if any(f in a for f in('thumb','index','middle','ring','pinky')): B[i]=fz[i]
for f,x,y,w,h in P:
    d=np.load(f); a=np.array
    for k,im in(('col',col),('nrm',nrm)): im.paste(Image.open(io.BytesIO(d[k].tobytes())).convert('RGB').resize((w,h),Image.LANCZOS),(x,y))
    uv=np.clip(d['uv'],.003,.997); print(f,len(d['F']),'uv',d['uv'].min().round(3),d['uv'].max().round(3)); o['uv'].append(a([x,y])/S+uv*a([w,h])/S)
    for k in('V','N','J','W'): o[k].append(d[k])
    o['F'].append(d['F']+n); n+=len(d['V'])
b=lambda im:(lambda s:(im.save(s,'PNG'),np.frombuffer(s.getvalue(),'u1'))[1])(io.BytesIO()); col.save('t2.jpg'); np.savez(sys.argv[1],**{k:np.concatenate(v) for k,v in o.items()},Bind=B,col=b(col),nrm=b(nrm)); print(sum(len(f) for f in o['F']))
