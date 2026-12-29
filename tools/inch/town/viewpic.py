# viewpic.py IN.npz GAMEDIR name : the picture for the game (cube root / K, bottom row first) and its numbers
import numpy as np,sys,json,subprocess,os;from PIL import Image
d=np.load(sys.argv[1]);a=d['im'].astype('f4');K=float(np.percentile(a,99.9));v=np.clip(a/K,0,1)**(1/3);v+=np.random.default_rng(2).uniform(-.5,.5,v.shape)/255;o=f'{sys.argv[2]}/{sys.argv[3]}'
Image.fromarray((np.clip(v,0,1)*255+.5).astype('u1')[::-1]).save(o+'.png');json.dump(dict(k=round(K,4),eye=d['eye'].tolist(),yaw=float(d['yaw']),lon=float(d['lon']),lat=d['lat'].tolist()),open(o+'.json','w'))
W='/home/user/w';subprocess.run([W+'/ktx/bin/ktx','create','--format','R8G8B8_UNORM','--assign-tf','linear','--generate-mipmap','--encode','uastc','--uastc-quality','2','--uastc-rdo','--zstd','18',o+'.png',o+'.ktx2'],check=True,env={**os.environ,'LD_LIBRARY_PATH':W+'/ktx/lib'});os.remove(o+'.png');print(a.shape,K,os.path.getsize(o+'.ktx2')/1e6)
